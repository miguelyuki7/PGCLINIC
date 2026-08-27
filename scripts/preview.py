#!/usr/bin/env python3
"""
Gera `preview.html`: o site inteiro num único arquivo, navegável.

Para que serve
--------------
Mandar a prévia para alguém (ou abrir no celular) sem precisar de servidor,
hospedagem ou de descompactar nada. As treze páginas viram rotas trocadas
por JavaScript, e todo o CSS, JS e imagens ficam embutidos no arquivo.

Uso:  python3 scripts/preview.py

Isto é só para conferência. O site que vai ao ar são os .html gerados por
build.py — cada um com sua própria URL, título e canônica, como precisa ser
para busca. Não publique preview.html como o site.
"""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import build  # reaproveita config, navegação, rodapé e substituição de tokens

SRC = os.path.join(ROOT, "src")
IMG = os.path.join(ROOT, "assets", "img")


def data_uri(filename: str) -> str:
    path = os.path.join(IMG, filename)
    mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    with open(path, "rb") as fh:
        return f"data:{mime};base64," + base64.b64encode(fh.read()).decode("ascii")


# 1x1 transparente: ocupa o src até o script trocar pela imagem real.
PIXEL = ("data:image/gif;base64,"
         "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")

IMG_ATTR_RE = re.compile(r'src="(?:assets/img/|\.\./img/)([^"]+)"')


def var_name(filename: str) -> str:
    return "--img-" + re.sub(r"[^a-z0-9]+", "-", filename.lower()).strip("-")


def inline_css_images(css: str, uris: dict[str, str]) -> tuple[str, str]:
    """No CSS, cada imagem vira uma variável em :root.

    O CSS usa a máscara do monograma em vários lugares; embutir o data URI em
    cada um multiplicaria o arquivo. Com variável, o dado aparece uma só vez.
    """
    usadas = {}
    for name, uri in uris.items():
        for ref in (f"../img/{name}", f"assets/img/{name}"):
            if ref in css:
                css = css.replace(f"url('{ref}')", f"var({var_name(name)})")
                css = css.replace(f"url(\"{ref}\")", f"var({var_name(name)})")
                css = css.replace(ref, uri)  # qualquer sobra vira o dado mesmo
                usadas[name] = uri
    raiz = "\n".join(f"  {var_name(n)}: url(\"{u}\");" for n, u in usadas.items())
    return css, f":root{{\n{raiz}\n}}\n"


def inline_html_images(html: str) -> tuple[str, set[str]]:
    """No HTML, cada <img> guarda só o nome do arquivo; o script hidrata depois.

    Assim uma foto usada em oito cartões é transportada uma única vez.
    """
    usadas: set[str] = set()

    def troca(m: "re.Match[str]") -> str:
        usadas.add(m.group(1))
        return f'src="{PIXEL}" data-img="{m.group(1)}"'

    return IMG_ATTR_RE.sub(troca, html), usadas


def escape_html_ascii(text: str) -> str:
    """Troca todo caractere não-ASCII por entidade numérica.

    O arquivo da prévia não tem <head> próprio (é embutido por quem o hospeda),
    então não há onde declarar `<meta charset>` — um <meta> no corpo chega tarde
    demais para o parser. Sem declaração, o navegador pode adivinhar Latin-1 e
    "Estética" vira "EstÃ©tica". Saída 100% ASCII elimina a adivinhação.
    """
    return "".join(c if ord(c) < 128 else f"&#{ord(c)};" for c in text)


def escape_js_ascii(code: str) -> str:
    r"""Mesma ideia para JavaScript, onde entidades HTML nao valem: \uXXXX."""
    return "".join(c if ord(c) < 128 else "\\u%04x" % ord(c) for c in code)


def main() -> int:
    cfg = build.load_config()
    uris = {f: data_uri(f) for f in sorted(os.listdir(IMG))}

    # ---- valores compartilhados, idênticos aos do build ----
    shared: dict = {}
    build.flatten("", cfg, shared)
    shared["YEAR"] = str(build.date.today().year)
    shared["WA_LINK"] = build.wa_link(cfg, "Olá! Gostaria de agendar uma avaliação na Blume.")
    shared["FOOTER_HOURS"] = build.footer_hours(cfg)
    shared["LEGAL_IDS"] = build.legal_ids(cfg, [])
    shared["CREDITO"] = build.credito(cfg)
    shared["TEAM_CARDS"] = build.team_cards(cfg, completo=True)
    shared["TEAM_CARDS_SHORT"] = build.team_cards(cfg, completo=False)
    shared["GALLERY"] = build.gallery(cfg)
    shared["AGENDAR_PICKS"] = build.agendar_picks(cfg)
    shared["AGENDAR_DADOS"] = build.agendar_dados(cfg)
    shared["NAV_DESKTOP"] = build.nav_desktop("index.html")
    shared["NAV_MOBILE"] = build.nav_mobile("index.html")

    header = build.render(build.read(SRC, "partials", "header.html"), shared)
    footer = build.render(build.read(SRC, "partials", "footer.html"), shared)
    modal = build.render(build.read(SRC, "partials", "modal.html"), shared)
    float_dock = build.render(build.read(SRC, "partials", "float.html"), shared)

    # ---- rotas ----
    ordem = ["index.html", "sobre.html", "equipe.html", "tratamentos.html",
             "harmonizacao-orofacial.html", "lentes-e-facetas.html", "ortodontia-estetica.html",
             "reabilitacao-oral.html", "odontologia-preventiva.html", "contato.html",
             "politica-de-privacidade.html", "termos-de-uso.html", "404.html"]

    rotas = []
    for slug in ordem:
        raw = build.read(SRC, "pages", slug)
        m = build.META_RE.match(raw)
        meta = json.loads(m.group(1))
        conteudo = build.render(raw[m.end():].strip("\n"), shared)
        oculto = "" if slug == "index.html" else " hidden"
        rotas.append(
            f'<div class="rota" data-rota="{slug}" data-titulo="{meta["title"]}"{oculto}>\n'
            f'{conteudo}\n</div>'
        )

    css, css_root = inline_css_images(build.read(ROOT, "assets", "css", "site.css"), uris)
    gsap_js = escape_js_ascii(build.read(ROOT, "assets", "js", "gsap.min.js"))
    st_js = escape_js_ascii(build.read(ROOT, "assets", "js", "scrolltrigger.min.js"))
    site_js = escape_js_ascii(build.read(ROOT, "assets", "js", "site.js"))

    fonts = ("https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@"
             "0,9..144,300;0,9..144,400;0,9..144,500;0,9..144,600;1,9..144,400;1,9..144,500"
             "&family=Jost:wght@300;400;500;600&family=Space+Mono:wght@400;700&display=swap")

    router = escape_js_ascii(ROUTER.replace("__TRATAMENTOS__", json.dumps([s for s, _ in build.TRATAMENTOS])))

    partes = [header, chr(10).join(rotas), footer, float_dock, modal]
    partes_limpas, usadas = [], set()
    for parte in partes:
        limpa, nomes = inline_html_images(parte)
        partes_limpas.append(limpa)
        usadas |= nomes
    header, rotas_html, footer, float_dock, modal = partes_limpas
    img_json = json.dumps({n: uris[n] for n in sorted(usadas) if n in uris})

    doc = f"""<title>Blume Odontologia &amp; Estética</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>
/* Sem <meta viewport>, o celular assume uma janela de ~980px e desenha o site
   reduzido. A prévia não tem <head> próprio, então garante-se a tag por JS
   caso quem hospeda o arquivo não a tenha incluído. */
(function(){{
  if (document.querySelector('meta[name="viewport"]')) return;
  var m = document.createElement('meta');
  m.name = 'viewport';
  m.content = 'width=device-width, initial-scale=1';
  (document.head || document.documentElement).appendChild(m);
}})();
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{fonts}">
<style>
{css_root}
{css}

/* --- só na prévia de arquivo único --- */
.rota{{ display:block; }}
</style>
<script>
(function(){{
  var d=document.documentElement;
  var m=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)');
  if(m&&m.matches) return;
  d.classList.add('has-motion');
  window.setTimeout(function(){{
    if(!d.classList.contains('motion-ready')) d.classList.remove('has-motion');
  }},2500);
}})();
</script>

<a class="skip-link" href="#conteudo">Ir para o conteúdo</a>

<div class="bg-stage" aria-hidden="true">
  <span class="bg-orb bg-orb--1"></span>
  <span class="bg-orb bg-orb--2"></span>
  <span class="bg-orb bg-orb--3"></span>
  <span class="bg-mark bg-mark--a"></span>
  <span class="bg-mark bg-mark--b"></span>
  <span class="bg-mark bg-mark--c"></span>
  <span class="bg-grain"></span>
</div>

<div class="scroll-progress" aria-hidden="true"><span class="scroll-progress__bar"></span></div>

{header}

<main id="conteudo">
{rotas_html}
</main>

{footer}

{float_dock}

{modal}

<script>{gsap_js}</script>
<script>{st_js}</script>
<script>{site_js}</script>
<script type="application/json" id="blume-imgs">{img_json}</script>
<script>
/* Hidrata as imagens a partir do mapa acima: cada arquivo viaja uma vez, mesmo
   aparecendo em vários cartões. */
(function(){{
  var fonte = document.getElementById('blume-imgs');
  if (!fonte) return;
  var mapa;
  try {{ mapa = JSON.parse(fonte.textContent); }} catch (e) {{ return; }}
  Array.prototype.forEach.call(document.querySelectorAll('img[data-img]'), function (img) {{
    var uri = mapa[img.getAttribute('data-img')];
    if (uri) img.src = uri;
  }});
}})();
</script>
<script>{router}</script>
"""

    # O HTML e o CSS passam por entidades; os <script> já vieram escapados,
    # então protege-se cada um com um marcador antes de escapar o resto.
    scripts: list[str] = []

    def guardar(m: "re.Match[str]") -> str:
        # escape_js_ascii é idempotente: blocos já escapados passam intactos,
        # e qualquer script escrito à mão aqui também sai ASCII.
        scripts.append(escape_js_ascii(m.group(0)))
        return f"@@SCRIPT{len(scripts) - 1}@@"

    doc = re.sub(r"<script>.*?</script>", guardar, doc, flags=re.S)
    doc = escape_html_ascii(doc)
    for i, bloco in enumerate(scripts):
        doc = doc.replace(f"@@SCRIPT{i}@@", bloco)

    # Mesma rede de segurança do build.py: um token {{...}} sem resolver não
    # pode passar calado — foi assim que {{AGENDAR_DADOS}} chegou publicado uma vez.
    pendentes = sorted(set(build.TOKEN_RE.findall(doc)))
    if pendentes:
        print(f"ERRO: tokens não resolvidos na prévia: {', '.join(pendentes)}")
        return 1

    nao_ascii = [(i, c) for i, c in enumerate(doc) if ord(c) > 127]
    if nao_ascii:
        print(f"ERRO: sobraram {len(nao_ascii)} caracteres não-ASCII na prévia.")
        return 1

    out = os.path.join(ROOT, "preview.html")
    with open(out, "w", encoding="ascii") as fh:
        fh.write(doc)
    print(f"preview.html gerado — {len(doc)/1024:.0f} KB, {len(rotas)} rotas, 100% ASCII")
    return 0


ROUTER = r"""
/* Roteador da prévia de arquivo único.
   As treze páginas estão todas no documento; os links internos trocam qual
   delas está visível em vez de navegar. No site real cada página é um arquivo
   próprio e nada disto existe. */
(function () {
  'use strict';
  var TRATAMENTOS = __TRATAMENTOS__;
  var rotas = {};
  Array.prototype.forEach.call(document.querySelectorAll('.rota'), function (el) {
    rotas[el.getAttribute('data-rota')] = el;
  });

  function marcarNav(slug) {
    var alvos = [slug];
    if (TRATAMENTOS.indexOf(slug) !== -1) alvos.push('tratamentos.html');

    Array.prototype.forEach.call(
      document.querySelectorAll('.nav a[href], .nav-drawer a[href]'), function (a) {
        var href = a.getAttribute('href');
        var ativo = alvos.indexOf(href) !== -1;
        if (ativo) a.setAttribute('aria-current', 'page');
        else a.removeAttribute('aria-current');
        var item = a.closest('.nav__item, .nav-drawer__item, .nav-drawer__sub');
        if (item) item.classList.toggle('is-active', href === slug || (ativo && item.classList.contains('nav__item')));
      });
  }

  function ir(slug, doHash) {
    var alvo = rotas[slug] || rotas['404.html'];
    if (!alvo) return;
    Object.keys(rotas).forEach(function (k) { rotas[k].hidden = rotas[k] !== alvo; });
    document.title = alvo.getAttribute('data-titulo') || document.title;
    marcarNav(alvo.getAttribute('data-rota'));
    window.scrollTo({ top: 0, behavior: 'instant' });

    // A página que acabou de aparecer nunca deve ficar invisível esperando
    // uma rolagem que já aconteceu.
    if (window.gsap) {
      var itens = alvo.querySelectorAll('.reveal, .reveal-up, .reveal-stagger > *');
      if (itens.length) window.gsap.set(itens, { opacity: 1, y: 0, clearProps: 'transform' });
    }
    if (window.ScrollTrigger) window.ScrollTrigger.refresh();
    if (doHash !== false) {
      try { history.replaceState(null, '', '#/' + slug); } catch (e) { location.hash = '#/' + slug; }
    }
  }

  document.addEventListener('click', function (evt) {
    var a = evt.target.closest && evt.target.closest('a[href]');
    if (!a) return;
    var href = a.getAttribute('href');
    if (!href || !/^[\w.-]+\.html$/.test(href)) return;   // só links internos do site
    evt.preventDefault();
    ir(href);
  });

  window.addEventListener('hashchange', function () {
    var slug = (location.hash || '').replace(/^#\//, '');
    if (slug && rotas[slug]) ir(slug, false);
  });

  var inicial = (location.hash || '').replace(/^#\//, '');
  if (inicial && rotas[inicial]) ir(inicial, false);
  else marcarNav('index.html');
})();
"""


if __name__ == "__main__":
    sys.exit(main())
