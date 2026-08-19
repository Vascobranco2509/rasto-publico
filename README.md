# Rasto Público

Recolhe o rasto que uma empresa deixa publicamente na internet e grava-o em
ficheiros citáveis. Nove extractores gratuitos, sem chaves de API e sem
dependências — só a biblioteca padrão do Python.

Feito para investigação de concorrência: os dados brutos ficam congelados em
disco, verificáveis meses depois e comparáveis entre snapshots para detetar o
que mudou.

## Instalação

Não há instalação. Precisas de Python 3.8+ e do ficheiro:

```bash
git clone https://github.com/Vascobranco2509/rasto-publico.git
cd rasto-publico
python scripts/rasto.py inventario stripe.com
```

Como skill de agente, copia a pasta para onde a tua plataforma as procura
(`~/.claude/skills/` no Claude Code, `.agent/skills/` no Antigravity).

## Comandos

```bash
python scripts/rasto.py <comando> <alvo> [--limit N] [--desde AAAA] [--out ficheiro]
```

| Comando | Alvo | O que dá |
|---|---|---|
| `wayback` | domínio | Snapshots históricos do site |
| `pricing` | domínio | Só os snapshots das páginas de preços |
| `crtsh` | domínio | Subdomínios via certificate transparency |
| `sitemap` | domínio | Todas as páginas declaradas |
| `dns` | domínio | Registos A e subdomínios comuns ativos |
| `edgar` | ticker ou nome | Filings da SEC: 10-K, 10-Q, 8-K |
| `github` | org | Repos, stars, cadência de commits |
| `apps` | nome | App Store: versões, ratings, changelog |
| `hn` | termo | Menções no Hacker News |
| `inventario` | domínio | Corre as nove e reporta todas, mesmo as vazias |

O `--desde` aplica-se ao `wayback` e ao `pricing`. O `--limit` aplica-se a
todos exceto `dns`, `crtsh` e `sitemap`, que devolvem sempre o conjunto completo.

## Nada fica em silêncio

Cada resultado traz um `estado`, e a distinção entre os dois últimos é o ponto
central deste projeto:

| Estado | Significa | Código de saída |
|---|---|---|
| `descoberto` | Encontrou dados | 0 |
| `nao_descoberto` | Procurou e não havia nada | 0 |
| `indisponivel` | A fonte falhou — não se chegou a saber | 2 |

`nao_descoberto` no `edgar` é um facto **sobre a empresa** (é privada, não tem
filings). `indisponivel` no `crtsh` é um facto **sobre a recolha** (o crt.sh
devolveu 502). Reportar o segundo como se fosse o primeiro produz conclusões
falsas — é o erro que esta ferramenta existe para não cometer.

Nenhuma fonte é omitida do relatório. Ausência de dados não prova ausência do
facto.

```
$ python scripts/rasto.py inventario basecamp.com
  [+] wayback   descoberto           5 itens
  [+] pricing   descoberto           5 itens
  [+] crtsh     descoberto          14 itens
  [+] sitemap   descoberto         171 itens
  [+] dns       descoberto           2 itens
  [+] github    descoberto         100 itens
  [.] edgar     nao_descoberto       0 itens
  [+] apps      descoberto           9 itens
  [+] hn        descoberto           5 itens
```

## Notas de robustez

O **crt.sh** devolve 502 com frequência. O comando `crtsh` cai automaticamente
para o [certspotter](https://sslmate.com/certspotter/), que também não precisa
de chave. O campo `fonte` diz sempre qual foi usada.

A **CDX API do Wayback** não aceita wildcards com asterisco no caminho:
`vercel.com/*pricing*` devolve zero resultados silenciosamente. A forma correta
é `matchType=prefix`, que é o que o `pricing` usa.

A pesquisa do **iTunes** é difusa e devolve aproximações. Confirmar sempre o
campo `vendedor` antes de dar um resultado como sendo da empresa certa.

## Fontes pagas

`references/apify.md` documenta os actors do [Apify](https://apify.com) para
Instagram, YouTube e TikTok, com IDs e preços por item. Nenhum deles precisa de
cookies ou da conta do utilizador. Requer uma ligação MCP ao Apify.

Detalhe que muda a fatura: o `streamers/youtube-scraper` inclui as legendas no
preço do vídeo, enquanto no TikTok e Instagram a transcrição custa $0.048/min e
passa a dominar o custo.

## A fronteira

Receita real, CAC, churn, margens, roadmap interno, comunicação interna e
analytics privados não existem fora da empresa. Esta ferramenta não tenta
obtê-los, e não deve ser usada para isso.

Muito disso infere-se com margem de erro honesta — headcount e ritmo de
contratação dão ordem de grandeza de receita; reviews datadas dão sinal de
churn. Inferência declarada como inferência, nunca apresentada como facto.

## Licença

MIT
