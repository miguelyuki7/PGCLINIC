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
| Equipe, opções do pop-up, fotos do espaço | `site.config.json` (`team`, `agendar`, `espaco`) |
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
| `team[].cro` de cada profissional | Anunciar especialidade exige a especialidade registrada no CRO e o número à vista. Sem o campo, o cartão sai sem registro |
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

## 4. Equipe e pop-up de agendamento

A equipe vive em `site.config.json` → `team`, e é renderizada nos cartões da
home e da página de profissionais. Adicionar alguém é adicionar um objeto:

```jsonc
{
  "id": "leticia",
  "nome": "Letícia Barossi",
  "papel": "Odontopediatria & Resina Composta",
  "papelCurto": "Odontopediatria",     // usado no pop-up, onde o espaço é curto
  "agenda": "Duas vezes por mês, em datas combinadas",
  "agendaCurta": "2x por mês",         // cabe na segunda linha do cartão
  "dias": ["Terça", "Sexta"],          // dias fixos; [] = atende a semana toda
  "foto": "equipe-leticia.jpg",         // arquivo em assets/img/
  "cro": "",                            // vazio = a linha não é publicada
  "whatsapp": "",                       // vazio = usa o número da clínica
  "bio": "…",
  "atuacao": ["…", "…"],
  "frase": "…"
}
```

O pop-up abre em dois passos:

1. **"Qual tratamento te interessa?"** — cartões com o rosto de quem responde
   por cada área. A lista vem de `agendar`, que liga tratamento → profissional
   → página.
2. **Dados** — nome, WhatsApp e período. O que foi escolhido continua à vista,
   com um botão para trocar. Observação fica recolhida atrás de um link.

Ao enviar, a mensagem sai nomeando a especialista. Se ela tiver `whatsapp`
próprio preenchido, a conversa abre no número dela; senão, no da clínica.

Para abrir o pop-up de qualquer lugar:

```html
<button type="button" data-agendar>Agendar avaliação</button>

<!-- pula direto para o passo 2, já com o tratamento escolhido -->
<button type="button" data-agendar="Ortodontia Estética">Agendar</button>
```

O valor precisa ser idêntico a um `tratamento` da lista `agendar` (o campo
`rotulo` é só o texto curto exibido, e pode mudar livremente).

Não há back-end: nenhum dado é armazenado neste site.

Acessibilidade implementada: `role="dialog"` com `aria-modal`, foco preso
dentro do pop-up, fechamento por `Esc` e por clique fora, rolagem da página
travada enquanto aberto, foco devolvido ao botão de origem, e mensagens de erro
ligadas aos campos por `aria-invalid`.

### Fotos

`espaco` no config alimenta a galeria de `sobre.html`. A primeira foto da lista
ocupa o dobro de largura no mosaico. Cada item precisa de `alt` descritivo —
é o que leitores de tela anunciam.

**Sobre antes e depois:** as normas do CFO sobre publicidade odontológica vedam
divulgar imagens de antes e depois. Elas ficaram fora do site de propósito, e o
rodapé declara essa conformidade. Se forem adicionadas, o aviso do rodapé passa
a ser falso.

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

## 8. Auditoria

Duas varreduras, para rodar antes de publicar qualquer mudança:

```bash
python3 build.py --check          # tokens, meta e estrutura das páginas
python3 scripts/audit.py          # links, arquivos, IDs, tags, SEO, JSON-LD, sitemap
node scripts/audit.mjs            # contraste, teclado, foco, alvos de toque, sem-JS
```

A segunda precisa do site servido em `http://127.0.0.1:8899` e do Playwright.

O que a auditoria de navegador cobre, nas 13 páginas e em dois tamanhos:
contraste WCAG AA compondo transparências, tamanho de alvo de toque
(WCAG 2.5.8), rótulos de formulário, ordem de títulos, `lang`, foco preso no
pop-up, abertura e fechamento só pelo teclado, restauração da rolagem,
`prefers-reduced-motion` e o site com JavaScript desligado.

---

## 9. Prévia num arquivo único

Para conferir ou mandar para alguém sem servidor nem hospedagem:

```bash
python3 scripts/preview.py   # gera preview.html
```

As treze páginas viram rotas trocadas por JavaScript, e CSS, JS e imagens ficam
embutidos. Basta abrir o arquivo, inclusive no celular. Ele está no
`.gitignore`: é material de conferência, não o site.

Duas diferenças em relação ao site publicado, por serem inerentes a um arquivo
único: as páginas compartilham uma URL só (o `#/pagina.html` indica a rota), e
as revelações de seção aparecem prontas ao trocar de página em vez de surgirem
com a rolagem. O fundo animado, o pop-up e o layout são exatamente os mesmos.

**Não publique `preview.html` como o site.** Buscadores precisam de uma URL,
um título e uma canônica por página — o que só os arquivos do `build.py` têm.

---

## 10. Publicar na Vercel

O site é estático puro: sem build step, sem framework, sem dependências. A
Vercel serve a raiz do projeto como está.

**Pelo navegador (mais simples):** em vercel.com → *Add New* → *Project* →
importe o repositório. Em *Framework Preset* escolha **Other**, deixe *Build
Command* e *Output Directory* vazios, e clique em *Deploy*.

**Pelo terminal:**

```bash
npm i -g vercel
vercel          # prévia
vercel --prod   # produção
```

**Sem repositório:** arraste a pasta do projeto para vercel.com/new — a Vercel
aceita upload direto.

Depois do primeiro deploy, três coisas:

1. Ligue o domínio em *Settings → Domains*.
2. Troque `site.baseUrl` em `site.config.json` pelo domínio real e rode
   `python3 build.py` de novo — ele alimenta as canônicas, o Open Graph e o
   `sitemap.xml`.
3. Cadastre `https://seudominio.com.br/sitemap.xml` no Google Search Console.

O `vercel.json` já cuida de cabeçalhos de segurança (`nosniff`,
`Referrer-Policy`, `X-Frame-Options`, `Permissions-Policy`) e de cache dos
assets. O cache é curto de propósito — uma hora, com revalidação em segundo
plano por um dia. Como os arquivos em `assets/` não têm hash no nome, um cache
longo faria uma correção de CSS levar semanas para chegar a quem já visitou.

A página 404 funciona sozinha: a Vercel serve `404.html` automaticamente.

Para testar localmente antes:

```bash
python3 -m http.server 8000
# abra http://localhost:8000
```
