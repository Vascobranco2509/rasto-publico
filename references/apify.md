# Actors do Apify — Instagram, YouTube, TikTok

Chamar pelas ferramentas MCP `mcp__Apify__*` na sessão principal. Nenhum destes
actors precisa de cookies ou conta do utilizador.

Preços indicados para o tier **FREE**. Tiers pagos são mais baratos — confirmar
com `fetch-actor-details` antes de recolhas grandes.

## Instagram

| Actor | Para quê | Preço |
|---|---|---|
| `apify/instagram-scraper` | Posts, reels, perfis, hashtags, comentários | $0.0027/resultado |
| `apify/instagram-profile-scraper` | Só o perfil: seguidores, bio, data de criação | $0.0026/perfil |
| `apify/instagram-post-scraper` | Só posts de um utilizador | $0.0017/post |
| `apify/instagram-reel-scraper` | Reels, com transcrição opcional | $0.0026 + $0.048/min transcrito |

Campos úteis do `instagram-scraper`: `resultsType`, `directUrls`, `resultsLimit`,
`onlyPostsNewerThan`, `search`, `searchType`.

## YouTube

| Actor | Para quê | Preço |
|---|---|---|
| `streamers/youtube-scraper` | Vídeos de canal ou pesquisa, **com legendas** | $0.004/vídeo |
| `streamers/youtube-comments-scraper` | Comentários | $0.002/comentário |

O `youtube-scraper` tem `downloadSubtitles: true` — as transcrições vêm no preço
do vídeo, sem custo adicional. Usar sempre que se queira o conteúdo falado.

Campos úteis: `searchQueries`, `startUrls`, `maxResults`, `downloadSubtitles`,
`subtitlesLanguage`, `dateFilter`, `sortingOrder`.

## TikTok

| Actor | Para quê | Preço |
|---|---|---|
| `clockworks/tiktok-scraper` | Vídeos por perfil, hashtag ou pesquisa | $0.0037/resultado |
| `clockworks/tiktok-profile-scraper` | Só perfis e os seus vídeos | $0.003/resultado |
| `clockworks/tiktok-comments-scraper` | Comentários | $0.00125/comentário |

Add-ons do `tiktok-scraper` que custam à parte: transcrição $0.048/min,
comentários $0.00125, seguidores $0.004, filtro de data $0.0013.

Campos úteis: `profiles`, `hashtags`, `searchQueries`, `resultsPerPage`,
`oldestPostDateUnified`, `newestPostDate`, `excludePinnedPosts`.

## Estimar antes de correr

Multiplicar itens pretendidos pelo preço unitário e apresentar ao utilizador.
Exemplo: 500 posts de Instagram + 200 vídeos de TikTok com transcrição de 2 min
cada ≈ `500 × 0.0027 + 200 × 0.0037 + 400 × 0.048` ≈ **$21.3** — dominado pelas
transcrições, que são o item caro. Sem transcrições, ≈ $2.1.

Transcrições e downloads de vídeo são sempre o que dispara o custo. Ligar só
quando o conteúdo falado importa mesmo.

## Outros actors já validados

| Plataforma | Actor | Preço |
|---|---|---|
| LinkedIn posts + reações + comentários | `harvestapi/linkedin-profile-posts` | $0.002/item |
| LinkedIn funcionários | `harvestapi/linkedin-company-employees` | $0.003–0.008/perfil |
| X / Twitter | `kaitoeasyapi/twitter-x-data-tweet-scraper-pay-per-result-cheapest` | $0.18/1000 |
| Trustpilot (modo incremental) | `memo23/trustpilot-scraper-ppe` | $0.50/1000 |
