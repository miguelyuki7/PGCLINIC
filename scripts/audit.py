# -*- coding: utf-8 -*-
"""Varredura estática do site gerado: links, arquivos, IDs, tags, SEO, JSON-LD."""
import json, os, re, sys
from html.parser import HTMLParser
from collections import Counter, defaultdict

ROOT = '/home/user/PGCLINIC'
os.chdir(ROOT)
paginas = sorted(f for f in os.listdir('.') if f.endswith('.html') and f != 'preview.html')
falhas, avisos = [], []
def erro(p, m): falhas.append(f'{p}: {m}')
def aviso(p, m): avisos.append(f'{p}: {m}')

VAZIAS = {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}

class Analisa(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pilha, self.ids, self.desbalanceadas = [], [], []
        self.imgs, self.links, self.h = [], [], []
        self.em_script = 0
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'script': self.em_script += 1
        if 'id' in a: self.ids.append(a['id'])
        if tag == 'img': self.imgs.append(a)
        if tag == 'a' and 'href' in a: self.links.append(a['href'])
        if tag in ('link','source') and a.get('href'): self.links.append(a['href'])
        if tag in ('h1','h2','h3','h4','h5','h6'): self.h.append(int(tag[1]))
        if tag not in VAZIAS: self.pilha.append(tag)
    def handle_endtag(self, tag):
        if tag == 'script': self.em_script = max(0, self.em_script - 1)
        if tag in VAZIAS: return
        if self.pilha and self.pilha[-1] == tag: self.pilha.pop()
        elif tag in self.pilha:
            while self.pilha and self.pilha.pop() != tag: pass
            self.desbalanceadas.append(tag)
        else:
            self.desbalanceadas.append('</%s> sem abertura' % tag)

cfg = json.load(open('site.config.json', encoding='utf-8'))
base = cfg['site']['baseUrl']
titulos, descricoes = {}, {}
tratamentos_validos = {op['tratamento'] for op in cfg['agendar']}

for pg in paginas:
    html = open(pg, encoding='utf-8').read()
    a = Analisa(); a.feed(html)

    # --- tags ---
    if a.pilha: erro(pg, f'tags abertas sem fechar: {a.pilha[:6]}')
    if a.desbalanceadas: erro(pg, f'tags desbalanceadas: {a.desbalanceadas[:6]}')

    # --- ids duplicados ---
    dup = [i for i, n in Counter(a.ids).items() if n > 1]
    if dup: erro(pg, f'IDs duplicados: {dup}')

    # --- imagens ---
    for img in a.imgs:
        src = img.get('src', '')
        if src.startswith('assets/') and not os.path.exists(src):
            erro(pg, f'imagem inexistente: {src}')
        if 'alt' not in img:
            erro(pg, f'<img> sem alt: {src}')
        if img.get('alt') and img.get('aria-hidden') == 'true':
            aviso(pg, f'img decorativa com alt preenchido: {src}')
        if not img.get('width') or not img.get('height'):
            aviso(pg, f'img sem width/height (causa deslocamento ao carregar): {src}')

    # --- links internos ---
    for href in a.links:
        if re.match(r'^(https?:|mailto:|tel:|#|data:)', href): continue
        alvo = href.split('#')[0].split('?')[0]
        if alvo and not os.path.exists(alvo):
            erro(pg, f'link quebrado: {href}')

    # --- títulos ---
    h1 = a.h.count(1)
    if h1 != 1: erro(pg, f'{h1} elementos <h1> (deve ser exatamente 1)')
    anterior = 0
    for n in a.h:
        if anterior and n > anterior + 1:
            aviso(pg, f'salto de nível de título: h{anterior} -> h{n}')
        anterior = n

    # --- SEO ---
    t = re.search(r'<title>(.*?)</title>', html, re.S)
    d = re.search(r'<meta name="description" content="(.*?)">', html, re.S)
    c = re.search(r'<link rel="canonical" href="(.*?)">', html)
    if not t: erro(pg, 'sem <title>')
    else:
        titulos.setdefault(t.group(1), []).append(pg)
        if len(t.group(1)) > 70: aviso(pg, f'title com {len(t.group(1))} caracteres (>70 é truncado na busca)')
    if not d: erro(pg, 'sem meta description')
    else:
        descricoes.setdefault(d.group(1), []).append(pg)
        n = len(d.group(1))
        if n > 165: aviso(pg, f'description com {n} caracteres (>165 é truncada)')
    esperado = base + ('/' if pg == 'index.html' else '/' + pg)
    if c and c.group(1) != esperado: erro(pg, f'canonical {c.group(1)} != {esperado}')

    # --- JSON-LD ---
    for bloco in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try: json.loads(bloco)
        except Exception as e: erro(pg, f'JSON-LD inválido: {e}')

    # --- pop-up ---
    for v in re.findall(r'data-agendar="([^"]+)"', html):
        if v not in tratamentos_validos:
            erro(pg, f'data-agendar="{v}" não existe na lista `agendar` do config')
    mapa = re.search(r"data-especialistas='(.*?)'", html, re.S)
    if not mapa: erro(pg, 'modal sem o mapa de especialistas')
    else:
        try:
            m = json.loads(mapa.group(1).replace('&quot;','"').replace('&amp;','&'))
            for k, v in m.items():
                if v['foto'] and not os.path.exists(v['foto']):
                    erro(pg, f'foto de especialista inexistente: {v["foto"]}')
                if v['pagina'] and not os.path.exists(v['pagina']):
                    erro(pg, f'página de tratamento inexistente: {v["pagina"]}')
        except Exception as e:
            erro(pg, f'mapa de especialistas inválido: {e}')

    # --- sobras de desenvolvimento ---
    for marca in ('TODO', 'FIXME', 'lorem ipsum', 'COLE_AQUI', '{{'):
        if marca in html and marca != 'COLE_AQUI':
            erro(pg, f'sobra no HTML publicado: {marca}')

# --- títulos/descrições repetidos ---
for t, pgs in titulos.items():
    if len(pgs) > 1: erro(', '.join(pgs), f'title repetido: "{t[:50]}"')
for d, pgs in descricoes.items():
    if len(pgs) > 1: erro(', '.join(pgs), f'description repetida: "{d[:50]}"')

# --- CSS: arquivos referenciados ---
css = open('assets/css/site.css', encoding='utf-8').read()
for u in set(re.findall(r"url\('([^']+)'\)", css)):
    caminho = os.path.normpath(os.path.join('assets/css', u))
    if not os.path.exists(caminho): erro('site.css', f'arquivo inexistente: {u}')

# --- sitemap ---
sm = open('sitemap.xml', encoding='utf-8').read()
locs = re.findall(r'<loc>(.*?)</loc>', sm)
for loc in locs:
    arquivo = loc.replace(base + '/', '') or 'index.html'
    if not os.path.exists(arquivo): erro('sitemap.xml', f'URL sem arquivo: {loc}')
    if 'noindex' in open(arquivo, encoding='utf-8').read().split('</head>')[0]:
        erro('sitemap.xml', f'página noindex listada: {loc}')
indexaveis = [p for p in paginas if 'noindex' not in open(p, encoding='utf-8').read().split('</head>')[0]]
faltando = set(indexaveis) - {l.replace(base + '/', '') or 'index.html' for l in locs}
if faltando: erro('sitemap.xml', f'páginas indexáveis fora do sitemap: {sorted(faltando)}')

# --- manifest ---
mf = json.load(open('manifest.webmanifest', encoding='utf-8'))
for icone in mf['icons']:
    if not os.path.exists(icone['src']): erro('manifest', f'ícone inexistente: {icone["src"]}')

# --- assets órfãos ---
todo_html = ''.join(open(p, encoding='utf-8').read() for p in paginas) + css
orfaos = [f for f in sorted(os.listdir('assets/img')) if f not in todo_html]
if orfaos: avisos.append(f'assets/img: arquivos não referenciados: {orfaos}')

print(f'{len(paginas)} páginas analisadas\n')
if falhas:
    print(f'BUGS ({len(falhas)}):')
    for f in falhas: print('  ✗', f)
else:
    print('BUGS: nenhum')
if avisos:
    print(f'\nAVISOS ({len(avisos)}):')
    for a_ in avisos: print('  ·', a_)
sys.exit(1 if falhas else 0)
