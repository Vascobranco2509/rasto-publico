---
name: rasto-publico
description: Recolhe tudo o que uma empresa deixa publicamente na internet — histórico do site e de preços, subdomínios, filings da SEC, GitHub, App Store, menções no Hacker News, sitemap completo — e, quando pedido, posts e comentários de Instagram, YouTube e TikTok via Apify. Usar quando alguém quer investigar, analisar ou monitorizar um concorrente, uma empresa ou uma marca, pede inteligência competitiva, ou fala em rasto público, due diligence, análise de concorrência ou espreitar a concorrência.
---

# Rasto Público

Recolhe o rasto público de uma empresa e grava-o em ficheiros citáveis. Os dados
brutos ficam congelados em disco: verificáveis meses depois e comparáveis entre
snapshots para detetar o que mudou.

## Ordem de trabalho

**Sempre as fontes gratuitas primeiro.** São dois terços do valor e não gastam
créditos. Só depois de as esgotar é que se toca no Apify — e nunca sem dizer ao
utilizador quanto vai custar.

## Estrutura de saída

```
concorrentes/<empresa>/
  raw/          # JSON bruto, um ficheiro por fonte, nunca editado à mão
  notas.md      # síntese com ligação a cada facto no raw/
```

## Fontes gratuitas — `scripts/rasto.py`

Só stdlib do Python. Não precisa de instalar nada.

```bash
python scripts/rasto.py <comando> <alvo> [--limit N] [--desde AAAA] [--out ficheiro.json]
```

| Comando | Alvo | O que dá |
|---|---|---|
| `wayback` | domínio | Snapshots históricos do site |
| `pricing` | domínio | Só os snapshots das páginas de preços — o diff mais revelador |
| `crtsh` | domínio | Subdomínios via certificate transparency; sinaliza staging e admin |
| `sitemap` | domínio | Todas as páginas declaradas (milhares, tipicamente) |
| `dns` | domínio | Registos A e subdomínios comuns ativos |
| `edgar` | ticker ou nome | Filings da SEC: 10-K, 10-Q, 8-K |
| `github` | org ou utilizador | Repos, stars, cadência de commits |
| `apps` | nome | App Store: versões, ratings, changelog |
| `hn` | termo | Menções no Hacker News com pontuação e comentários |
| `inventario` | domínio | Corre as nove acima e reporta todas, mesmo as vazias |

`inventario` corre as nove de uma vez e grava um ficheiro por fonte mais um
`_inventario.json` com a cobertura.

O `crtsh` tenta o crt.sh e cai para o certspotter quando aquele está em baixo,
o que acontece com frequência. O campo `fonte` diz qual foi usada.

## Nada fica em silêncio

Cada comando devolve `{fonte, alvo, estado, total, items, nota}`. O campo
`estado` é sempre um de três, e a diferença entre os dois últimos é essencial:

| Estado | Significa | Saída |
|---|---|---|
| `descoberto` | Encontrou dados | 0 |
| `nao_descoberto` | Procurou e não havia nada | 0 |
| `indisponivel` | A fonte falhou, não se chegou a saber | 2 |

**Nunca omitir uma fonte do relatório.** Uma fonte sem resultados aparece como
`nao_descoberto`, com essa palavra escrita. Deixar uma fonte de fora faz o leitor
assumir que não foi relevante, quando na verdade não foi verificada.

**Nunca confundir os dois.** `nao_descoberto` no `edgar` significa quase sempre
empresa privada — é um facto sobre a empresa. `indisponivel` significa que o
crt.sh deu 502 — é um facto sobre a nossa recolha. Reportar o segundo como se
fosse o primeiro produz conclusões falsas.

**Ausência de dados não prova ausência do facto.** Pode ser limitação do método.
Escrever sempre "não descoberto", nunca "não existe" nem "não tem".

Quando uma fonte fica `indisponivel`, dizê-lo ao utilizador e propor voltar a
tentar mais tarde — não deixar passar em silêncio nem preencher com inferência.

Uma nota sobre o `apps`: a pesquisa do iTunes é difusa e devolve aproximações.
Confirmar sempre o campo `vendedor` antes de dar um resultado como sendo da
empresa certa.

## Fontes pagas — Apify

Instagram, YouTube e TikTok correm pelos actors do Apify, através das
ferramentas MCP na sessão principal. Ver `references/apify.md` para os IDs dos
actors, campos de entrada e preços por item.

**Antes de correr qualquer actor:** estimar o custo e apresentá-lo ao
utilizador. Nunca lançar uma recolha grande sem o dizer.

## Fontes gratuitas sem script

Estas fazem-se por WebFetch ou navegador, não têm API aberta:

- **Meta Ad Library** — todos os anúncios ativos de qualquer anunciante, por
  imposição legal. Na UE inclui alcance e segmentação.
- **Google Ads Transparency**, **TikTok** e **LinkedIn Ad Library**
- **Glassdoor / Indeed** — sentimento interno e salários
- **Vagas abertas** — revelam a estratégia antes de ser anunciada, e a stack
  técnica nas descrições
- **TED**, **Base.gov**, **USAspending** — contratos públicos com valores exatos
- **EUIPO**, **INPI**, **USPTO** — marcas e patentes; nomes de produtos por lançar

O `inventario` lista estas em `por_verificar_manualmente` precisamente para não
desaparecerem do relatório. Cada uma leva o seu estado explícito quando for
verificada; enquanto não for, fica marcada como por verificar.

## Regras

**Inferência declarada como inferência.** Headcount e ritmo de contratação dão
ordem de grandeza de receita; reviews datadas dão sinal de churn. Isso são
estimativas com margem de erro, nunca factos. Dizê-lo sempre.

**A fronteira não se contorna.** Receita real, CAC, churn, margens, roadmap
interno, comunicação interna e analytics privados não existem fora da empresa.
Não tentar obtê-los por credenciais, engenharia social ou dados de terceiros.

**Nunca usar as contas do utilizador.** Todos os actors escolhidos funcionam sem
cookies nem sessão. Extração ligada à identidade do utilizador arrisca ban e
contamina a recolha.
