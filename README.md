# Blume — site institucional

Site estático da **Blume — Clínica Odontológica e Estética**, em treze páginas,
sem dependências de servidor: HTML, CSS e JavaScript puros, mais GSAP e
ScrollTrigger servidos do próprio domínio.

Foi construído a partir da landing page original de página única, mantendo a
identidade visual (paleta oliva/dourado, Fraunces + Jost + Space Mono e o
monograma) e reorganizando o conteúdo em uma arquitetura navegável.

---

## 1. Como editar

Há um único lugar para cada coisa:

| Quero mudar… | Edito… |
| --- | --- |
| Telefone, Instagram, horários, dados legais, URL do site | `site.config.json` |
| Menu, rodapé, pop-up de agendamento, botões flutuantes | `src/partials/*.html` |
| `<head>`, SEO, scripts, camada de fundo | `src/layout.html` |
| O conteúdo de uma página | `src/pages/<pagina>.html` |
| Cores, tipografia, espaçamentos, componentes | `assets/css/site.css` |
| Comportamento (menu, modal, animações) | `assets/js/site.js` |

Depois de qualquer alteração em `src/` ou em `site.config.json`, rode:

```bash
python3 build.py          # gera os .html na raiz + sitemap, robots e manifest
python3 build.py --check  # só valida, sem escrever nada
```

Não edite os `.html` da raiz à mão: eles são gerados e serão sobrescritos.

O build falha (com mensagem) se uma página ficar com token `{{...}}` sem
resolver ou sem o bloco `<!--meta ... -->` no topo — é a rede de segurança que
evita publicar página quebrada.

---

## 2. Pendências antes de publicar

O build avisa no terminal enquanto faltar algum destes campos em
`site.config.json`. **Enquanto estiverem vazios, as linhas simplesmente não são
publicadas** — o site nunca exibe CNPJ, CRO ou endereço inventado.

| Campo | Por que importa |
| --- | --- |
| `legal.cnpj` | Identificação do fornecedor, exigida pelo Código de Defesa do Consumidor |
| `legal.responsavelTecnico` e `legal.cro` | A publicidade odontológica no Brasil exige identificar o responsável técnico e o registro no CRO |
| `address.street`, `address.city`, `address.postalCode` | Endereço no rodapé e no JSON-LD (peso alto em busca local) |
| `site.baseUrl` | URLs canônicas, Open Graph e `sitemap.xml`. Trocar para o domínio real antes de publicar |
| `contact.email` | Opcional. Se preenchido, aparece no rodapé e no JSON-LD |
| `legal.creditoDesenvolvimento` | Opcional. Crédito de desenvolvimento no rodapé |

Também opcional: o mapa incorporado na página de contato. As instruções estão
em comentário dentro de `src/pages/contato.html`, com a ressalva de LGPD.

---

## 3. Estrutura

```
site.config.json          dados da clínica (fonte única)
build.py                  gerador estático
src/
  layout.html             casca de todas as páginas
  partials/               header, footer, modal de agendamento, dock flutuante
  pages/                  conteúdo de cada página + bloco <!--meta -->
assets/
  css/site.css            design system completo
  js/gsap.min.js          GSAP 3.13.0 (local, sem CDN)
  js/scrolltrigger.min.js ScrollTrigger 3.13.0
  js/site.js              header, menu, modal, formulário, animações
  img/                    monograma, máscara, retratos, ícones, imagem OG
*.html                    GERADOS — não editar
sitemap.xml robots.txt manifest.webmanifest   GERADOS
```

Páginas: `index`, `sobre`, `equipe`, `tratamentos` e as cinco de tratamento
(`harmonizacao-orofacial`, `lentes-e-facetas`, `ortodontia-estetica`,
`reabilitacao-oral`, `odontologia-preventiva`), `contato`,
`politica-de-privacidade`, `termos-de-uso` e `404`.

---

## 4. Pop-up de agendamento

Qualquer elemento com `data-agendar` abre o pop-up:

```html
<button type="button" data-agendar>Agendar avaliação</button>

<!-- já com o tratamento pré-selecionado -->
<button type="button" data-agendar="Ortodontia Estética">Agendar</button>
```

O valor precisa ser idêntico a uma das `<option>` do select em
`src/partials/modal.html`.

Ao enviar, o formulário valida os campos, monta uma mensagem organizada e abre
o WhatsApp da clínica com o texto pronto — a pessoa só confirma o envio. Não há
back-end, então nenhum dado é armazenado neste site.

Acessibilidade implementada: `role="dialog"` com `aria-modal`, foco preso dentro
do pop-up, fechamento por `Esc` e por clique fora, rolagem da página travada
enquanto aberto, foco devolvido ao botão de origem e mensagens de erro ligadas
aos campos por `aria-invalid`.

---

## 5. Animação de fundo (GSAP)

A camada `.bg-stage` fica fixa atrás de todo o conteúdo, em todas as páginas, e
é puramente decorativa (`aria-hidden`). São três halos de gradiente e três
monogramas que:

* respiram continuamente, em ciclos longos e dessincronizados (`sine.inOut`);
* deslizam em paralaxe conforme a rolagem, cada camada em uma profundidade
  diferente, via **ScrollTrigger** com `scrub`;
* têm amplitude reduzida no mobile, para não custar bateria.

Além do fundo, o GSAP cuida da barra de progresso de leitura, da marca d'água do
hero, da entrada do topo e das revelações de seção.

**Se o movimento falhar, o conteúdo aparece.** Os elementos só recebem
`opacity: 0` quando um script no `<head>` confirma que há JavaScript e que o
visitante não pediu menos movimento; e um cronômetro de 2,5 s revela tudo caso o
GSAP não inicie. Com `prefers-reduced-motion: reduce`, nenhuma animação roda.

---

## 6. Mobile e desktop

* Layout mobile-first, com pontos de quebra em 560, 620, 700, 760, 880, 1000 e 1020 px.
* Menu em gaveta lateral abaixo de 1000 px; barra horizontal com submenu de
  tratamentos acima disso.
* Cabeçalho recolhe ao descer e reaparece ao subir, liberando altura no celular.
* Dock flutuante com dois destinos: agendar e WhatsApp.
* Áreas de toque de 44 px, `100dvh` no modal (evita o corte da barra do
  navegador no iOS) e nenhuma rolagem horizontal em nenhuma página.
* Verificado em Chromium a 390 px e 1440 px, nas treze páginas.

---

## 7. SEO e conformidade

* Título, descrição, canônica e Open Graph próprios por página.
* JSON-LD `@graph` com `Dentist`, `WebSite`, a página, `BreadcrumbList` e
  `MedicalProcedure` nas páginas de tratamento.
* `sitemap.xml`, `robots.txt` e `manifest.webmanifest` gerados no build.
* Rodapé com aviso de caráter informativo, ausência de promessa de resultado
  (Código de Ética Odontológica, Resolução CFO-118/2012), aviso de não
  atendimento de urgência e informação de tratamento de dados (LGPD).
* Política de Privacidade e Termos de Uso completos, incluindo a divulgação de
  que WhatsApp/Meta, Google Fonts e Google Maps são terceiros acionados pelo
  site.

Sobre as fontes: elas vêm do Google Fonts, o que expõe o IP do visitante ao
Google e está declarado na Política de Privacidade. Para evitar isso, baixe os
arquivos `.woff2`, coloque em `assets/fonts/`, troque o `<link>` de
`src/layout.html` por `@font-face` e ajuste o item 5 da política.

---

## 8. Publicar

Não há etapa de compilação além do `build.py`. Suba a raiz do projeto para
qualquer hospedagem estática (GitHub Pages, Netlify, Vercel, Cloudflare Pages,
Hostinger, S3). Se o servidor permitir, aponte a página de erro 404 para
`404.html`.

Para testar localmente:

```bash
python3 -m http.server 8000
# abra http://localhost:8000
```
