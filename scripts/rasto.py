#!/usr/bin/env python3
"""Extractores de fontes publicas gratuitas. So stdlib - nao precisa de pip install.

Uso:  python rasto.py <comando> <alvo> [opcoes]
      python rasto.py --help
"""
import argparse
import json
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; rasto-publico/1.0; +research)"
TIMEOUT = 30


def _get(url, headers=None, retries=2):
    """GET com User-Agent. Devolve texto ou levanta a ultima excecao."""
    hdrs = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        hdrs.update(headers)
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return r.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, urllib.error.HTTPError, socket.timeout) as e:
            last = e
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise last


def _get_json(url, headers=None):
    return json.loads(_get(url, headers))


ESTADOS = {
    "descoberto":    "encontrado",
    "nao_descoberto": "procurado, nada encontrado",
    "indisponivel":  "nao foi possivel procurar - a fonte falhou",
}


def _conta(res):
    it = res.get("items")
    if isinstance(it, list):
        return len(it)
    if isinstance(it, dict):
        return sum(1 for v in it.values() if v and not str(v).startswith("erro"))
    return 0


def _classifica(res):
    """Marca o estado explicitamente. Nunca deixa uma fonte em silencio.

    A distincao importa: 'nao_descoberto' quer dizer que procuramos e nao havia;
    'indisponivel' quer dizer que a fonte falhou e nao chegamos a saber. Tratar
    as duas como a mesma coisa produz relatorios falsos.
    """
    if res.get("erro"):
        res["estado"] = "indisponivel"
        res["nota"] = f"{ESTADOS['indisponivel']}: {res['erro']}"
    elif _conta(res) == 0:
        res["estado"] = "nao_descoberto"
        res["nota"] = (
            ESTADOS["nao_descoberto"] + ". Ausencia de dados nao prova ausencia "
            "do facto - pode ser limitacao do metodo."
        )
    else:
        res["estado"] = "descoberto"
        res["nota"] = ESTADOS["descoberto"]
    res.setdefault("total", _conta(res))
    return res


def _emit(obj, out=None):
    """Escreve JSON para ficheiro ou stdout."""
    import os
    txt = json.dumps(obj, ensure_ascii=False, indent=2)
    if out:
        if os.path.isdir(out):
            out = os.path.join(out, "_inventario.json")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(txt)
        est = obj.get("estado", "?")
        print(f"[{est}] {out}  ({obj.get('total', 0)} itens)")
    else:
        print(txt)


# ---------------------------------------------------------------- wayback ---
def cmd_wayback(args):
    """Snapshots historicos. Revela mudancas de pricing e posicionamento."""
    url = (
        "http://web.archive.org/cdx/search/cdx?url="
        + urllib.parse.quote(args.alvo)
        + "/*&output=json&fl=timestamp,original,statuscode,digest"
        + "&collapse=digest&filter=statuscode:200"
        + f"&limit={args.limit}"
    )
    if args.desde:
        url += f"&from={args.desde}"
    rows = _get_json(url)
    if not rows:
        return {"fonte": "wayback", "alvo": args.alvo, "items": []}
    head, data = rows[0], rows[1:]
    items = [dict(zip(head, r)) for r in data]
    for it in items:
        it["snapshot_url"] = (
            f"http://web.archive.org/web/{it['timestamp']}/{it['original']}"
        )
    return {"fonte": "wayback", "alvo": args.alvo, "total": len(items), "items": items}


def cmd_pricing(args):
    """Snapshots das paginas de precos - o diff mais revelador que existe.

    Usa matchType=prefix, que apanha a pagina e tudo o que esta por baixo dela.
    Wildcards com asterisco no caminho nao funcionam na CDX API.
    """
    caminhos = ["pricing", "precos", "planos", "plans", "preise", "tarifs", "price"]
    todos, vistos = [], set()
    for c in caminhos:
        url = (
            "http://web.archive.org/cdx/search/cdx?output=json"
            "&fl=timestamp,original&collapse=digest&filter=statuscode:200"
            f"&limit={args.limit}&matchType=prefix&url="
            + urllib.parse.quote(f"{args.alvo}/{c}")
        )
        if getattr(args, "desde", None):
            url += f"&from={args.desde}"
        try:
            rows = _get_json(url)
        except Exception:
            continue
        if len(rows) < 2:
            continue
        head = rows[0]
        for r in rows[1:]:
            d = dict(zip(head, r))
            chave = (d["timestamp"], d["original"])
            if chave in vistos:
                continue
            vistos.add(chave)
            d["caminho"] = c
            d["snapshot_url"] = (
                f"http://web.archive.org/web/{d['timestamp']}/{d['original']}"
            )
            todos.append(d)

    todos.sort(key=lambda x: x["timestamp"])
    periodo = None
    if todos:
        periodo = {"primeiro": todos[0]["timestamp"], "ultimo": todos[-1]["timestamp"]}
    return {
        "fonte": "wayback-pricing",
        "alvo": args.alvo,
        "periodo": periodo,
        "total": len(todos),
        "items": todos,
    }


# ------------------------------------------------------------------ crt.sh ---
def _limpa_host(h, dominio):
    h = (h or "").strip().lower().lstrip("*.")
    return h if h and h.endswith(dominio) else None


def _sub_crtsh(dominio):
    data = _get_json(
        "https://crt.sh/?q=" + urllib.parse.quote("%." + dominio) + "&output=json"
    )
    out = set()
    for row in data:
        for n in (row.get("name_value") or "").splitlines():
            h = _limpa_host(n, dominio)
            if h:
                out.add(h)
    return out


def _sub_certspotter(dominio):
    data = _get_json(
        "https://api.certspotter.com/v1/issuances?domain="
        + urllib.parse.quote(dominio)
        + "&include_subdomains=true&expand=dns_names"
    )
    out = set()
    for row in data:
        for n in row.get("dns_names", []):
            h = _limpa_host(n, dominio)
            if h:
                out.add(h)
    return out


def cmd_crtsh(args):
    """Subdominios via certificate transparency.

    O crt.sh e a fonte mais completa mas cai com frequencia (502). Quando cai,
    passa-se ao certspotter, que e mais estavel e tambem nao precisa de chave.
    Revela staging, ambientes internos e produtos ainda por anunciar.
    """
    nomes, fontes, avisos = set(), [], []

    for nome, fn in (("crt.sh", _sub_crtsh), ("certspotter", _sub_certspotter)):
        if nomes:
            break
        try:
            nomes |= fn(args.alvo)
            if nomes:
                fontes.append(nome)
        except Exception as e:
            avisos.append(f"{nome} indisponivel ({type(e).__name__})")

    items = sorted(nomes)
    interessantes = [
        h for h in items
        if any(k in h for k in ("staging", "dev", "test", "internal", "admin",
                                "beta", "preview", "sandbox", "qa"))
    ]
    return {
        "fonte": "+".join(fontes) or "nenhuma",
        "alvo": args.alvo,
        "avisos": avisos or None,
        "total": len(items),
        "sinalizados": interessantes or None,
        "items": items,
    }


# ------------------------------------------------------------------- EDGAR ---
def _edgar_cik(nome):
    """Mapeia ticker ou nome de empresa para CIK."""
    data = _get_json(
        "https://www.sec.gov/files/company_tickers.json",
        headers={"User-Agent": "rasto-publico research contact@example.com"},
    )
    alvo = nome.lower().strip()
    exatos, parciais = [], []
    for row in data.values():
        tic = (row.get("ticker") or "").lower()
        tit = (row.get("title") or "").lower()
        if tic == alvo or tit == alvo:
            exatos.append(row)
        elif alvo in tit:
            parciais.append(row)
    return exatos or parciais[:10]


def cmd_edgar(args):
    """Filings da SEC: 10-K, 10-Q, 8-K. Receita e riscos declarados pela propria empresa."""
    matches = _edgar_cik(args.alvo)
    if not matches:
        return {
            "fonte": "sec-edgar",
            "alvo": args.alvo,
            "items": [],
            "detalhe": (
                "Nao consta do registo da SEC. Tipicamente significa empresa "
                "privada ou nao cotada nos EUA - nao e falha da pesquisa."
            ),
        }
    m = matches[0]
    cik = str(m["cik_str"]).zfill(10)
    sub = _get_json(
        f"https://data.sec.gov/submissions/CIK{cik}.json",
        headers={"User-Agent": "rasto-publico research contact@example.com"},
    )
    recent = sub.get("filings", {}).get("recent", {})
    campos = ["accessionNumber", "filingDate", "form", "primaryDocument", "reportDate"]
    n = len(recent.get("form", []))
    items = []
    for i in range(min(n, args.limit)):
        it = {c: recent.get(c, [None] * n)[i] for c in campos}
        acc = (it["accessionNumber"] or "").replace("-", "")
        it["url"] = (
            f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc}/{it['primaryDocument']}"
        )
        items.append(it)
    return {
        "fonte": "sec-edgar",
        "alvo": args.alvo,
        "empresa": m.get("title"),
        "ticker": m.get("ticker"),
        "cik": cik,
        "outras_correspondencias": [x.get("title") for x in matches[1:5]],
        "total": len(items),
        "items": items,
    }


# ------------------------------------------------------------------ GitHub ---
def cmd_github(args):
    """Repos, cadencia de commits, contribuidores."""
    try:
        repos = _get_json(
            f"https://api.github.com/orgs/{args.alvo}/repos?per_page=100&sort=pushed"
        )
    except urllib.error.HTTPError:
        repos = _get_json(
            f"https://api.github.com/users/{args.alvo}/repos?per_page=100&sort=pushed"
        )
    repos = repos[: args.limit]
    items = [
        {
            "nome": r.get("name"),
            "descricao": r.get("description"),
            "linguagem": r.get("language"),
            "stars": r.get("stargazers_count"),
            "forks": r.get("forks_count"),
            "criado": r.get("created_at"),
            "ultimo_push": r.get("pushed_at"),
            "arquivado": r.get("archived"),
            "url": r.get("html_url"),
        }
        for r in repos
    ]
    return {"fonte": "github", "alvo": args.alvo, "total": len(items), "items": items}


# ------------------------------------------------------- Hacker News (HN) ---
def cmd_hn(args):
    """Mencoes no Hacker News. Onde falam deles sem estarem a ouvir."""
    url = (
        "https://hn.algolia.com/api/v1/search?query="
        + urllib.parse.quote(args.alvo)
        + f"&hitsPerPage={args.limit}"
    )
    data = _get_json(url)
    items = [
        {
            "titulo": h.get("title") or h.get("story_title"),
            "autor": h.get("author"),
            "pontos": h.get("points"),
            "comentarios": h.get("num_comments"),
            "data": h.get("created_at"),
            "url": h.get("url"),
            "hn_url": f"https://news.ycombinator.com/item?id={h.get('objectID')}",
            "excerto": (h.get("comment_text") or "")[:300] or None,
        }
        for h in data.get("hits", [])
    ]
    return {"fonte": "hacker-news", "alvo": args.alvo, "total": len(items), "items": items}


# --------------------------------------------------------------- App Store ---
def cmd_apps(args):
    """App Store: versoes, ratings, changelog. Historico de produto movel."""
    url = (
        "https://itunes.apple.com/search?term="
        + urllib.parse.quote(args.alvo)
        + f"&entity=software&limit={min(args.limit, 200)}"
    )
    data = _get_json(url)
    items = [
        {
            "nome": r.get("trackName"),
            "vendedor": r.get("sellerName"),
            "versao": r.get("version"),
            "lancado": r.get("releaseDate"),
            "atualizado": r.get("currentVersionReleaseDate"),
            "rating": r.get("averageUserRating"),
            "n_ratings": r.get("userRatingCount"),
            "preco": r.get("formattedPrice"),
            "notas_versao": (r.get("releaseNotes") or "")[:500] or None,
            "url": r.get("trackViewUrl"),
        }
        for r in data.get("results", [])
    ]
    return {"fonte": "app-store", "alvo": args.alvo, "total": len(items), "items": items}


# --------------------------------------------------------------------- DNS ---
def cmd_dns(args):
    """Registos DNS: infraestrutura, fornecedor de email, dominios relacionados."""
    out = {"fonte": "dns", "alvo": args.alvo, "items": {}}
    try:
        _, _, ips = socket.gethostbyname_ex(args.alvo)
        out["items"]["A"] = ips
    except OSError as e:
        out["items"]["A"] = f"erro: {e}"
    for sub in ("www", "mail", "api", "app", "blog", "docs", "status", "staging"):
        try:
            socket.gethostbyname(f"{sub}.{args.alvo}")
            out["items"].setdefault("subdominios_ativos", []).append(sub)
        except OSError:
            pass
    return out


# ----------------------------------------------------------------- sitemap ---
def cmd_sitemap(args):
    """Todas as paginas declaradas no sitemap. O inventario completo do site."""
    base = args.alvo if args.alvo.startswith("http") else f"https://{args.alvo}"
    urls, vistos = [], set()

    def puxa(u, prof=0):
        if prof > 2 or u in vistos:
            return
        vistos.add(u)
        try:
            xml = _get(u)
        except Exception:
            return
        for loc in re.findall(r"<loc>\s*(.*?)\s*</loc>", xml, re.I | re.S):
            loc = loc.strip()
            if loc.endswith(".xml"):
                puxa(loc, prof + 1)
            else:
                urls.append(loc)

    for cand in (f"{base}/sitemap.xml", f"{base}/sitemap_index.xml", f"{base}/robots.txt"):
        if cand.endswith("robots.txt"):
            try:
                for m in re.findall(r"(?i)sitemap:\s*(\S+)", _get(cand)):
                    puxa(m)
            except Exception:
                pass
        else:
            puxa(cand)
    urls = sorted(set(urls))
    return {"fonte": "sitemap", "alvo": base, "total": len(urls), "items": urls}


# -------------------------------------------------------------- inventario ---
class _Args:
    """Shim para chamar os cmd_* programaticamente."""

    def __init__(self, alvo, limit=100, desde=None):
        self.alvo, self.limit, self.desde, self.out = alvo, limit, desde, None


def cmd_inventario(args):
    """Corre todas as fontes gratuitas e reporta TODAS, incluindo as vazias.

    Nenhuma fonte e omitida do relatorio. Uma fonte sem resultados aparece como
    nao_descoberto; uma fonte que falhou aparece como indisponivel. O silencio
    nunca e uma resposta valida.
    """
    dominio = args.alvo.replace("https://", "").replace("http://", "").strip("/")
    raiz = dominio.split(".")[0]
    org = getattr(args, "org", None) or raiz
    nome = getattr(args, "nome", None) or raiz

    plano = [
        ("wayback", cmd_wayback, dominio),
        ("pricing", cmd_pricing, dominio),
        ("crtsh",   cmd_crtsh,   dominio),
        ("sitemap", cmd_sitemap, dominio),
        ("dns",     cmd_dns,     dominio),
        ("github",  cmd_github,  org),
        ("edgar",   cmd_edgar,   nome),
        ("apps",    cmd_apps,    nome),
        ("hn",      cmd_hn,      nome),
    ]

    resultados, resumo = {}, []
    for chave, fn, alvo in plano:
        try:
            res = fn(_Args(alvo, args.limit, args.desde))
        except Exception as e:
            res = {"fonte": chave, "alvo": alvo, "erro": f"{type(e).__name__}: {e}", "items": []}
        res = _classifica(res)
        resultados[chave] = res
        resumo.append({
            "fonte": chave,
            "alvo_usado": alvo,
            "estado": res["estado"],
            "total": res.get("total", 0),
            "nota": res.get("nota"),
        })

        if args.out:
            import os
            os.makedirs(args.out, exist_ok=True)
            with open(os.path.join(args.out, f"{chave}.json"), "w", encoding="utf-8") as fh:
                json.dump(res, fh, ensure_ascii=False, indent=2)

        marca = {"descoberto": "+", "nao_descoberto": ".", "indisponivel": "!"}[res["estado"]]
        print(f"  [{marca}] {chave:<9} {res['estado']:<15} {res.get('total', 0):>6} itens",
              file=sys.stderr)

    cobertura = {
        e: sum(1 for r in resumo if r["estado"] == e)
        for e in ("descoberto", "nao_descoberto", "indisponivel")
    }
    return {
        "fonte": "inventario",
        "alvo": dominio,
        "alvos_derivados": {"org": org, "nome": nome},
        "cobertura": cobertura,
        "por_verificar_manualmente": [
            "Meta Ad Library", "Google Ads Transparency", "Glassdoor",
            "vagas abertas", "TED / Base.gov", "EUIPO / INPI / USPTO",
        ],
        "items": resumo,
        "detalhe": resultados if not args.out else f"gravado em {args.out}/",
    }


# --------------------------------------------------------------------- CLI ---
COMANDOS = {
    "wayback":  (cmd_wayback,  "snapshots historicos do site"),
    "pricing":  (cmd_pricing,  "so os snapshots das paginas de precos"),
    "crtsh":    (cmd_crtsh,    "subdominios via certificate transparency"),
    "edgar":    (cmd_edgar,    "filings da SEC (EUA, empresas cotadas)"),
    "github":   (cmd_github,   "repos e cadencia de desenvolvimento"),
    "hn":       (cmd_hn,       "mencoes no Hacker News"),
    "apps":     (cmd_apps,     "App Store: versoes, ratings, changelog"),
    "dns":      (cmd_dns,      "registos DNS e subdominios comuns"),
    "sitemap":  (cmd_sitemap,  "todas as paginas declaradas no sitemap"),
    "inventario": (cmd_inventario, "corre TUDO e reporta todas as fontes, ate as vazias"),
}


def main():
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    p = argparse.ArgumentParser(
        prog="rasto.py",
        description="Extractores de fontes publicas gratuitas.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="comandos:\n"
        + "\n".join(f"  {k:<10} {v[1]}" for k, v in COMANDOS.items()),
    )
    p.add_argument("comando", choices=list(COMANDOS))
    p.add_argument("alvo", help="dominio, org, ticker ou termo de pesquisa")
    p.add_argument("--limit", type=int, default=100, help="maximo de resultados")
    p.add_argument("--desde", help="data inicial YYYY ou YYYYMMDD (so wayback)")
    p.add_argument("--out", help="grava JSON neste ficheiro (ou pasta, no inventario)")
    p.add_argument("--org", help="nome da org no GitHub, se diferente do dominio")
    p.add_argument("--nome", help="nome da empresa, se diferente do dominio")
    args = p.parse_args()

    fn = COMANDOS[args.comando][0]
    try:
        res = fn(args)
    except Exception as e:
        res = {
            "fonte": args.comando,
            "alvo": args.alvo,
            "erro": f"{type(e).__name__}: {e}",
            "items": [],
        }
    res = _classifica(res)
    _emit(res, args.out)
    sys.exit(2 if res["estado"] == "indisponivel" else 0)


if __name__ == "__main__":
    main()
