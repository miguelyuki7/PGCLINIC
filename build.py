#!/usr/bin/env python3
"""
Gerador estático do site da Blume.

Uso:  python3 build.py            # gera as páginas na raiz do projeto
      python3 build.py --check    # só valida, não escreve

Como funciona
-------------
* `site.config.json`  -> dados da clínica (telefone, horários, dados legais…).
* `src/layout.html`    -> casca única de todas as páginas (<head>, fundo, scripts).
* `src/partials/*.html`-> header, footer, pop-up de agendamento, botões flutuantes.
* `src/pages/*.html`   -> apenas o conteúdo de cada página, com um bloco de meta
                          no topo:  <!--meta { "title": "...", ... } -->

Tudo o que é repetido (menu, rodapé, modal, SEO) vive num só lugar. Editar o
rodapé é editar um arquivo, não treze.
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
CHECK_ONLY = "--check" in sys.argv

# --------------------------------------------------------------------------- #
# Menu do site — fonte única da navegação (topo, gaveta mobile e sitemap)
# --------------------------------------------------------------------------- #
TRATAMENTOS = [
    ("harmonizacao-orofacial.html", "Harmonização Orofacial"),
    ("lentes-e-facetas.html", "Lentes de Contato e Facetas"),
    ("ortodontia-estetica.html", "Ortodontia Estética"),
    ("reabilitacao-oral.html", "Reabilitação Oral"),
    ("odontologia-preventiva.html", "Odontologia Preventiva"),
]

NAV = [
    ("index.html", "Início", None),
    ("sobre.html", "A Blume", None),
    ("equipe.html", "Profissionais", None),
    ("tratamentos.html", "Tratamentos", TRATAMENTOS),
    ("contato.html", "Contato", None),
]


def read(*parts: str) -> str:
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


def load_config() -> dict:
    cfg = json.loads(read(ROOT, "site.config.json"))
    cfg.pop("_comment", None)
    cfg["site"]["baseUrl"] = cfg["site"]["baseUrl"].rstrip("/")
    return cfg


def flatten(prefix: str, value, out: dict) -> None:
    """{'contact': {'whatsapp': 'x'}} -> {'contact.whatsapp': 'x'}"""
    if isinstance(value, dict):
        for k, v in value.items():
            flatten(f"{prefix}.{k}" if prefix else k, v, out)
    elif isinstance(value, (str, int, float)):
        out[prefix] = str(value)


def wa_link(cfg: dict, text: str) -> str:
    from urllib.parse import quote

    return f"https://wa.me/{cfg['contact']['whatsapp']}?text={quote(text)}"


# --------------------------------------------------------------------------- #
# Navegação
# --------------------------------------------------------------------------- #
def _attr(active: bool) -> str:
    return ' aria-current="page"' if active else ""


def nav_desktop(current: str) -> str:
    caret = (
        '<svg class="nav__caret" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M6 9l6 6 6-6"/></svg>'
    )
    rows = []
    for href, label, children in NAV:
        in_sub = bool(children) and current in dict(children)
        active = href == current or in_sub
        cls = " is-active" if active else ""
        if children:
            items = "\n".join(
                '            <li><a href="' + c_href + '"' + _attr(c_href == current) + ">"
                + c_label + "</a></li>"
                for c_href, c_label in children
            )
            rows.append(
                '        <li class="nav__item nav__item--has-sub' + cls + '">\n'
                '          <a href="' + href + '"' + _attr(active) + ' aria-haspopup="true">'
                + label + caret + "</a>\n"
                '          <ul class="nav__sub">\n' + items + "\n          </ul>\n"
                "        </li>"
            )
        else:
            rows.append(
                '        <li class="nav__item"><a href="' + href + '"'
                + _attr(active) + ' class="nav__link' + cls + '">' + label + "</a></li>"
            )
    return "\n".join(rows)


def nav_mobile(current: str) -> str:
    rows = []
    for href, label, children in NAV:
        in_sub = bool(children) and current in dict(children)
        active = href == current or in_sub
        rows.append(
            '        <li class="nav-drawer__item' + (" is-active" if active else "") + '">'
            '<a href="' + href + '"' + _attr(active) + ">" + label + "</a></li>"
        )
        if children:
            for c_href, c_label in children:
                on = c_href == current
                rows.append(
                    '        <li class="nav-drawer__sub' + (" is-active" if on else "") + '">'
                    '<a href="' + c_href + '"' + _attr(on) + ">" + c_label + "</a></li>"
                )
    return "\n".join(rows)


# --------------------------------------------------------------------------- #
# Equipe, galeria do espaço e cartões do pop-up — todos saem de site.config.json
# --------------------------------------------------------------------------- #
ARROW = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M5 12h14M13 6l6 6-6 6"/></svg>'
)


def _foto_pessoa(p: dict, largura: int, classe: str, lazy: bool) -> str:
    return (
        f'<img class="{classe}" src="assets/img/{p["foto"]}" '
        f'alt="{p["nome"]}, {p["papel"].replace("&", "e")} na Blume" '
        f'width="{largura}" height="{largura}"' + (' loading="lazy"' if lazy else "") + ">"
    )


def team_cards(cfg: dict, completo: bool, missing: list[str] | None = None) -> str:
    """Cartões da equipe. `completo` inclui áreas de atuação (página de equipe)."""
    blocos = []
    for p in cfg["team"]:
        atende = ""
        if p["agenda"]:
            atende = (
                '          <span class="pro__atende">'
                '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
                'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/>'
                '<path d="M8 3v4M16 3v4M3.5 10h17"/></svg>'
                f'{p["agenda"]}</span>\n'
            )

        registro = ""
        if p["cro"]:
            registro = f'          <span class="pro__cro">CRO/{cfg["address"]["state"]} {p["cro"]}</span>\n'
        elif missing is not None:
            missing.append(f'team[{p["id"]}].cro')

        atuacao = ""
        if completo and p["atuacao"]:
            itens = "\n".join(f'            <li>{i}</li>' for i in p["atuacao"])
            atuacao = f'          <ul class="pro__list">\n{itens}\n          </ul>\n'

        blocos.append(
            '        <article class="pro">\n'
            f'          {_foto_pessoa(p, 640, "pro__photo", not completo)}\n'
            '          <div>\n'
            f'            <h3>{p["nome"]}</h3>\n'
            f'            <span class="pro__role">{p["papel"]}</span>\n'
            "          </div>\n"
            + atende
            + registro
            + f'          <p class="pro__bio">{p["bio"]}</p>\n'
            + atuacao
            + f'          <p class="pro__quote">"{p["frase"]}"</p>\n'
            "        </article>"
        )
    return "\n".join(blocos)


def gallery(cfg: dict) -> str:
    blocos = []
    for i, f in enumerate(cfg["espaco"]):
        destaque = ' gallery__item--wide' if i == 0 else ""
        blocos.append(
            f'        <figure class="gallery__item{destaque}">\n'
            f'          <img src="assets/img/{f["foto"]}" alt="{f["alt"]}" '
            f'width="1000" height="1000" loading="lazy">\n'
            f'          <figcaption>{f["legenda"]}</figcaption>\n'
            "        </figure>"
        )
    return "\n".join(blocos)


def agendar_picks(cfg: dict) -> str:
    """Os cartões do primeiro passo do pop-up: tratamento + quem responde."""
    pessoas = {p["id"]: p for p in cfg["team"]}
    blocos = []
    for op in cfg["agendar"]:
        pessoa = pessoas.get(op["especialista"])
        if pessoa:
            visual = (
                f'<img class="pick__face" src="assets/img/{pessoa["foto"]}" alt="" '
                f'width="640" height="640" aria-hidden="true">'
            )
            # Quando há agenda restrita ela pesa mais que o cargo: evita que
            # alguém escolha e só descubra depois que a profissional vem 2x por mês.
            complemento = pessoa["agendaCurta"] or pessoa["papelCurto"]
            quem = f'<span class="pick__who">{pessoa["nome"]} · {complemento}</span>'
        else:
            visual = '<span class="pick__face pick__face--mark" aria-hidden="true"></span>'
            quem = '<span class="pick__who">A equipe indica o caminho</span>'
        blocos.append(
            f'          <button type="button" class="pick" data-pick="{op["tratamento"]}">\n'
            f'            {visual}\n'
            '            <span class="pick__text">\n'
            f'              <strong>{op.get("rotulo") or op["tratamento"]}</strong>\n'
            f'              {quem}\n'
            "            </span>\n"
            f'            <span class="pick__go" aria-hidden="true">{ARROW}</span>\n'
            "          </button>"
        )
    return "\n".join(blocos)


def agendar_dados(cfg: dict) -> str:
    """Mesmo mapa entregue ao JavaScript, para montar a mensagem do WhatsApp."""
    pessoas = {p["id"]: p for p in cfg["team"]}
    mapa = {}
    for op in cfg["agendar"]:
        pessoa = pessoas.get(op["especialista"])
        mapa[op["tratamento"]] = {
            "nome": pessoa["nome"] if pessoa else "",
            "papel": pessoa["papelCurto"] if pessoa else "",
            "rotulo": op.get("rotulo") or op["tratamento"],
            "agenda": pessoa["agenda"] if pessoa else "",
            "dias": pessoa["dias"] if pessoa else [],
            "foto": f'assets/img/{pessoa["foto"]}' if pessoa else "",
            # Número próprio da especialista quando houver; senão, o da clínica.
            "whatsapp": (pessoa.get("whatsapp") or "") if pessoa else "",
            "pagina": op["pagina"],
        }
    return json.dumps(mapa, ensure_ascii=False)


# --------------------------------------------------------------------------- #
# Rodapé: horários, identificação legal e crédito
# --------------------------------------------------------------------------- #
def footer_hours(cfg: dict) -> str:
    return "\n".join(
        f'          <li><span>{h["days"]}</span><span>{h["time"]}</span></li>'
        for h in cfg["hours"]
    )


def legal_ids(cfg: dict, missing: list[str]) -> str:
    legal, addr = cfg["legal"], cfg["address"]
    items: list[str] = [f'<li>{cfg["site"]["legalName"]}</li>']

    if legal["cnpj"]:
        items.append(f'<li>CNPJ {legal["cnpj"]}</li>')
    else:
        missing.append("legal.cnpj")

    if legal["responsavelTecnico"] and legal["cro"]:
        items.append(
            f'<li>Responsável Técnico: {legal["responsavelTecnico"]} — CRO/{addr["state"] or "SC"} {legal["cro"]}</li>'
        )
    else:
        missing.extend(
            n for n in ("legal.responsavelTecnico", "legal.cro") if not legal[n.split(".")[1]]
        )

    # O endereço só é publicado quando há rua ou cidade — "SC" sozinho não é endereço.
    if addr["street"] or addr["city"]:
        line = ", ".join(p for p in (addr["street"], addr["district"]) if p)
        city = " · ".join(p for p in (addr["city"], addr["state"]) if p)
        items.append(f'<li>{" — ".join(p for p in (line, city, addr["postalCode"]) if p)}</li>')
    else:
        missing.append("address.street / address.city")

    if cfg["contact"]["email"]:
        items.append(f'<li><a href="mailto:{cfg["contact"]["email"]}">{cfg["contact"]["email"]}</a></li>')

    return "\n".join(f"          {i}" for i in items)


def credito(cfg: dict) -> str:
    nome = cfg["legal"]["creditoDesenvolvimento"]
    if not nome:
        return ""
    url = cfg["legal"]["creditoDesenvolvimentoUrl"]
    alvo = f'<a href="{url}" target="_blank" rel="noopener">{nome}</a>' if url else nome
    return f'          <p class="footer-legal__credit">Site desenvolvido por {alvo}.</p>'


# --------------------------------------------------------------------------- #
# JSON-LD
# --------------------------------------------------------------------------- #
def opening_hours(cfg: dict) -> list[dict]:
    spec = []
    for h in cfg["hours"]:
        if h["schemaDays"] and h["opens"]:
            spec.append(
                {
                    "@type": "OpeningHoursSpecification",
                    "dayOfWeek": h["schemaDays"],
                    "opens": h["opens"],
                    "closes": h["closes"],
                }
            )
    return spec


def clinic_node(cfg: dict) -> dict:
    base = cfg["site"]["baseUrl"]
    node = {
        "@type": "Dentist",
        "@id": f"{base}/#clinica",
        "name": cfg["site"]["legalName"],
        "alternateName": cfg["site"]["name"],
        "url": f"{base}/",
        "description": cfg["site"]["shortDescription"],
        "image": f"{base}/assets/img/og-blume.jpg",
        "logo": f"{base}/assets/img/icon-512.png",
        "telephone": f"+{cfg['contact']['whatsapp']}",
        "priceRange": "$$",
        "sameAs": [u for u in (cfg["contact"]["instagram"], cfg["contact"]["mapsUrl"]) if u],
        "availableService": [
            {"@type": "MedicalProcedure", "name": label} for _, label in TRATAMENTOS
        ],
    }
    if cfg["contact"]["email"]:
        node["email"] = cfg["contact"]["email"]
    hours = opening_hours(cfg)
    if hours:
        node["openingHoursSpecification"] = hours
    addr = cfg["address"]
    if addr["street"] or addr["city"]:
        node["address"] = {
            "@type": "PostalAddress",
            "streetAddress": addr["street"],
            "addressLocality": addr["city"],
            "addressRegion": addr["state"],
            "postalCode": addr["postalCode"],
            "addressCountry": addr["country"],
        }
    return node


def jsonld(cfg: dict, page: dict, slug: str) -> str:
    base = cfg["site"]["baseUrl"]
    url = f"{base}/" if slug == "index.html" else f"{base}/{slug}"
    graph = [
        clinic_node(cfg),
        {
            "@type": "WebSite",
            "@id": f"{base}/#site",
            "url": f"{base}/",
            "name": cfg["site"]["legalName"],
            "inLanguage": "pt-BR",
            "publisher": {"@id": f"{base}/#clinica"},
        },
        {
            "@type": page.get("schemaType", "WebPage"),
            "@id": f"{url}#pagina",
            "url": url,
            "name": page["title"],
            "description": page["description"],
            "isPartOf": {"@id": f"{base}/#site"},
            "about": {"@id": f"{base}/#clinica"},
            "inLanguage": "pt-BR",
        },
    ]

    trail = page.get("breadcrumb")
    if trail:
        graph.append(
            {
                "@type": "BreadcrumbList",
                "@id": f"{url}#trilha",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": i + 1,
                        "name": name,
                        "item": f"{base}/" if href == "index.html" else f"{base}/{href}",
                    }
                    for i, (name, href) in enumerate(trail)
                ],
            }
        )

    if page.get("procedure"):
        graph.append(
            {
                "@type": "MedicalProcedure",
                "@id": f"{url}#procedimento",
                "name": page["procedure"],
                "description": page["description"],
                "howPerformed": page.get("procedureHow", ""),
                "provider": {"@id": f"{base}/#clinica"},
            }
        )

    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=2)


# --------------------------------------------------------------------------- #
# Montagem das páginas
# --------------------------------------------------------------------------- #
META_RE = re.compile(r"^\s*<!--meta\s*(\{.*?\})\s*-->", re.S)
TOKEN_RE = re.compile(r"\{\{([A-Za-z0-9_.]+)\}\}")


def render(text: str, values: dict) -> str:
    return TOKEN_RE.sub(lambda m: values.get(m.group(1), m.group(0)), text)


def main() -> int:
    cfg = load_config()
    layout = read(SRC, "layout.html")
    header_tpl = read(SRC, "partials", "header.html")
    footer_tpl = read(SRC, "partials", "footer.html")
    modal_tpl = read(SRC, "partials", "modal.html")
    float_tpl = read(SRC, "partials", "float.html")

    missing: list[str] = []
    year = str(date.today().year)

    shared: dict = {}
    flatten("", cfg, shared)
    shared["YEAR"] = year
    shared["WA_LINK"] = wa_link(
        cfg, "Olá! Gostaria de agendar uma avaliação na Blume."
    )
    shared["FOOTER_HOURS"] = footer_hours(cfg)
    shared["LEGAL_IDS"] = legal_ids(cfg, missing)
    shared["CREDITO"] = credito(cfg)
    shared["TEAM_CARDS"] = team_cards(cfg, completo=True, missing=missing)
    shared["TEAM_CARDS_SHORT"] = team_cards(cfg, completo=False)
    shared["GALLERY"] = gallery(cfg)
    shared["AGENDAR_PICKS"] = agendar_picks(cfg)
    shared["AGENDAR_DADOS"] = agendar_dados(cfg)

    pages = sorted(f for f in os.listdir(os.path.join(SRC, "pages")) if f.endswith(".html"))
    written, indexable = [], []

    for filename in pages:
        raw = read(SRC, "pages", filename)
        match = META_RE.match(raw)
        if not match:
            print(f"ERRO: {filename} não tem o bloco <!--meta {{...}} --> no topo.")
            return 1
        meta = json.loads(match.group(1))
        content = raw[match.end():].strip("\n")

        slug = meta.get("slug", filename)
        canonical = cfg["site"]["baseUrl"] + ("/" if slug == "index.html" else f"/{slug}")

        values = dict(shared)
        values.update(
            {
                "TITLE": meta["title"],
                "OG_TITLE": meta.get("ogTitle", meta["title"]),
                "DESCRIPTION": meta["description"],
                "CANONICAL": canonical,
                "ROBOTS": meta.get("robots", "index, follow"),
                "OG_TYPE": meta.get("ogType", "website"),
                "BODY_CLASS": meta.get("bodyClass", ""),
                "SLUG": slug,
                "JSONLD": jsonld(cfg, meta, slug),
                "NAV_DESKTOP": nav_desktop(slug),
                "NAV_MOBILE": nav_mobile(slug),
            }
        )
        values["HEADER"] = render(header_tpl, values)
        values["FOOTER"] = render(footer_tpl, values)
        values["MODAL"] = render(modal_tpl, values)
        values["FLOAT"] = render(float_tpl, values)
        values["CONTENT"] = render(content, values)

        html = render(layout, values)

        leftovers = sorted(set(TOKEN_RE.findall(html)))
        if leftovers:
            print(f"ERRO: {slug} ficou com tokens não resolvidos: {', '.join(leftovers)}")
            return 1

        if not CHECK_ONLY:
            with open(os.path.join(ROOT, slug), "w", encoding="utf-8") as fh:
                fh.write(html)
        written.append(slug)
        if "noindex" not in values["ROBOTS"]:
            indexable.append((slug, meta.get("priority", "0.6"), meta.get("changefreq", "monthly")))

    if not CHECK_ONLY:
        write_sitemap(cfg, indexable)
        write_robots(cfg)
        write_manifest(cfg)

    print(f"{'Validadas' if CHECK_ONLY else 'Geradas'} {len(written)} páginas: {', '.join(written)}")
    if missing:
        print()
        print("AVISO — dados ainda não preenchidos em site.config.json:")
        for field in dict.fromkeys(missing):
            print(f"  · {field}")
        print("  Enquanto estiverem vazios, essas linhas não são publicadas — nem no")
        print("  rodapé, nem nos cartões da equipe. Preferimos omitir a inventar CNPJ,")
        print("  CRO ou endereço. Anunciar especialidade exige o registro no CRO.")
    return 0


def write_sitemap(cfg: dict, pages: list[tuple[str, str, str]]) -> None:
    base = cfg["site"]["baseUrl"]
    today = date.today().isoformat()
    body = "\n".join(
        "  <url>\n"
        f"    <loc>{base}/{'' if slug == 'index.html' else slug}</loc>\n"
        f"    <lastmod>{today}</lastmod>\n"
        f"    <changefreq>{freq}</changefreq>\n"
        f"    <priority>{prio}</priority>\n"
        "  </url>"
        for slug, prio, freq in pages
    )
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{body}\n</urlset>\n"
        )


def write_robots(cfg: dict) -> None:
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as fh:
        fh.write(
            "User-agent: *\n"
            "Allow: /\n\n"
            f"Sitemap: {cfg['site']['baseUrl']}/sitemap.xml\n"
        )


def write_manifest(cfg: dict) -> None:
    manifest = {
        "name": cfg["site"]["legalName"],
        "short_name": cfg["site"]["name"],
        "description": cfg["site"]["shortDescription"],
        "start_url": "/index.html",
        "display": "standalone",
        "background_color": "#FAF6EE",
        "theme_color": "#363725",
        "lang": "pt-BR",
        "icons": [
            {"src": "assets/img/favicon-32.png", "sizes": "32x32", "type": "image/png"},
            {"src": "assets/img/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"},
            {"src": "assets/img/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
    with open(os.path.join(ROOT, "manifest.webmanifest"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


if __name__ == "__main__":
    sys.exit(main())
