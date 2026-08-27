import { chromium } from '/opt/node22/lib/node_modules/playwright/index.mjs';
const BASE='http://127.0.0.1:8899/';
const paginas=['index.html','sobre.html','equipe.html','tratamentos.html','harmonizacao-orofacial.html',
 'lentes-e-facetas.html','ortodontia-estetica.html','reabilitacao-oral.html','odontologia-preventiva.html',
 'contato.html','politica-de-privacidade.html','termos-de-uso.html','404.html'];
const b=await chromium.launch({executablePath:'/opt/pw-browsers/chromium-1194/chrome-linux/chrome'});
const bugs=[], avisos=[];
const bug=(c,m)=>bugs.push(`[${c}] ${m}`), aviso=(c,m)=>avisos.push(`[${c}] ${m}`);

/* ---------- contraste WCAG ---------- */
const CONTRASTE = `(() => {
  const lum = c => { const [r,g,b]=c.map(v=>{v/=255; return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);}); return 0.2126*r+0.7152*g+0.0722*b; };
  const parse = s => { const n=(s.match(/[\d.]+/g)||[]).map(Number); return { rgb:n.slice(0,3), a: n.length>3 ? n[3] : 1 }; };
  const sobre = (fg, a, bg) => fg.map((v,i)=>a*v+(1-a)*bg[i]);
  const razao=(a,b)=>{const l1=lum(a),l2=lum(b);return (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05);};

  // Empilha as camadas de fundo de baixo para cima, compondo a transparência.
  const fundo = el => {
    const camadas=[]; let n=el, foto=false;
    while (n && n!==document.documentElement){
      const cs=getComputedStyle(n);
      if (cs.backgroundImage && cs.backgroundImage!=='none') foto=true;
      const { rgb, a } = parse(cs.backgroundColor);
      if (a>0) camadas.push({rgb,a});
      if (a>=1) break;
      n=n.parentElement;
    }
    let cor=[250,246,238];
    for (let i=camadas.length-1;i>=0;i--) cor = sobre(camadas[i].rgb, camadas[i].a, cor);
    return { cor, foto };
  };

  const ruins=[], sobreFoto=[];
  for (const el of document.querySelectorAll('p,span,li,a,strong,em,h1,h2,h3,label,legend,cite,figcaption,summary,button')){
    const cs=getComputedStyle(el);
    if (!el.offsetParent && cs.position!=='fixed') continue;
    if (cs.visibility==='hidden'||parseFloat(cs.opacity)<0.5) continue;
    const txt=[...el.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent.trim()).join('');
    if (txt.length<3) continue;

    const { cor: bg, foto } = fundo(el);
    const { rgb: fgBase, a: fgA } = parse(cs.color);
    const fg = fgA<1 ? sobre(fgBase, fgA, bg) : fgBase;   // texto translúcido composto sobre o fundo real

    const tam=parseFloat(cs.fontSize), peso=parseInt(cs.fontWeight)||400;
    const min = (tam>=24 || (tam>=18.66 && peso>=700)) ? 3 : 4.5;
    const r = Math.round(razao(fg,bg)*100)/100;
    if (r < min) {
      const item={ texto: txt.slice(0,42), cor: cs.color, tam: Math.round(tam), razao:r, min };
      (foto ? sobreFoto : ruins).push(item);   // sobre foto o cálculo não vale: conferir na tela
    }
  }
  return { ruins, sobreFoto };
})()`;

for (const [nome, viewport, isMobile] of [['desktop',{width:1440,height:900},false],['mobile',{width:390,height:844},true]]) {
  const ctx=await b.newContext({viewport,isMobile,hasTouch:isMobile});
  for (const pg of paginas){
    const p=await ctx.newPage();
    p.on('pageerror',e=>bug(nome+' '+pg,'pageerror: '+e.message));
    p.on('console',m=>{if(m.type()==='error'&&!m.location().url.includes('fonts.g'))bug(nome+' '+pg,'console: '+m.text());});
    await p.goto(BASE+pg,{waitUntil:'load'}); await p.waitForTimeout(900);

    const c = await p.evaluate(CONTRASTE);
    for (const r of c.ruins) bug(nome+' '+pg, `contraste ${r.razao}:1 (mínimo ${r.min}) em "${r.texto}" — ${r.cor}, ${r.tam}px`);
    for (const r of c.sobreFoto) aviso(nome+' '+pg, `texto sobre foto, conferir na tela: "${r.texto}" (${r.cor})`);

    if (isMobile) {
      const pequenos = await p.evaluate(() => [...document.querySelectorAll('a[href],button')]
        .filter(el => el.offsetParent && !el.closest('.footer-legal, .breadcrumb, .prose'))
        .map(el => ({ t:(el.textContent||el.getAttribute('aria-label')||'').trim().slice(0,30), w:Math.round(el.getBoundingClientRect().width), h:Math.round(el.getBoundingClientRect().height) }))
        .filter(x => x.h > 0 && x.h < 24));
      for (const x of pequenos) aviso(nome+' '+pg, `alvo de toque ${x.w}x${x.h}px (<24px, WCAG 2.5.8) em "${x.t}"`);
    }

    // labels de formulário e landmarks
    const a11y = await p.evaluate(() => ({
      semLabel: [...document.querySelectorAll('input:not([type=hidden]),select,textarea')]
        .filter(f => !f.labels?.length && !f.getAttribute('aria-label') && !f.getAttribute('aria-labelledby'))
        .map(f => f.id || f.name),
      main: document.querySelectorAll('main').length,
      lang: document.documentElement.lang,
      titulo: document.title,
    }));
    if (a11y.semLabel.length) bug(nome+' '+pg, 'campos sem rótulo: '+a11y.semLabel.join(', '));
    if (a11y.main !== 1) bug(nome+' '+pg, `${a11y.main} elementos <main>`);
    if (a11y.lang !== 'pt-BR') bug(nome+' '+pg, 'lang='+a11y.lang);
    await p.close();
  }

  /* ---------- teclado: chegar ao pop-up e sair sem mouse ---------- */
  const p=await ctx.newPage();
  p.on('pageerror',e=>bug(nome+' teclado','pageerror: '+e.message));
  await p.goto(BASE+'index.html',{waitUntil:'load'}); await p.waitForTimeout(900);
  await p.evaluate(()=>window.scrollTo({top:600,behavior:'instant'}));
  const rolagemAntes = await p.evaluate(()=>window.scrollY);

  // abre pelo teclado
  await p.evaluate(()=>document.querySelector('.hero__ctas [data-agendar]').focus());
  await p.keyboard.press('Enter');
  await p.waitForTimeout(600);
  let st = await p.evaluate(()=>({aberto:!document.getElementById('agendarModal').hidden, foco:document.activeElement?.className}));
  if(!st.aberto) bug(nome+' teclado','Enter não abriu o pop-up');

  // Tab dá a volta dentro do pop-up e não escapa
  let escapou=false;
  for(let i=0;i<40;i++){
    await p.keyboard.press('Tab');
    const dentro = await p.evaluate(()=>!!document.activeElement?.closest('#agendarModal'));
    if(!dentro){escapou=true;break;}
  }
  if(escapou) bug(nome+' teclado','foco escapou do pop-up ao tabular');

  // seleciona um tratamento pelo teclado
  await p.evaluate(()=>document.querySelector('.pick[data-pick="Odontopediatria"]').focus());
  await p.keyboard.press('Enter'); await p.waitForTimeout(400);
  st = await p.evaluate(()=>({passo:document.getElementById('agendarModal').getAttribute('data-passo'), foco:document.activeElement?.id}));
  if(st.passo!=='2') bug(nome+' teclado','Enter no cartão não avançou');
  if(st.foco!=='agNome') bug(nome+' teclado','foco não foi para o nome: '+st.foco);

  // Esc fecha, devolve o foco e a rolagem
  await p.keyboard.press('Escape'); await p.waitForTimeout(700);
  const depois = await p.evaluate(()=>({
    fechado: document.getElementById('agendarModal').hidden,
    travado: document.body.classList.contains('is-locked'),
    y: window.scrollY,
    foco: document.activeElement?.textContent?.trim().slice(0,24),
  }));
  if(!depois.fechado) bug(nome+' teclado','Esc não fechou');
  if(depois.travado) bug(nome+' teclado','rolagem continuou travada');
  if(Math.abs(depois.y - rolagemAntes) > 3) bug(nome+' teclado',`rolagem pulou: ${rolagemAntes} -> ${depois.y}`);
  if(!depois.foco?.includes('Agendar')) bug(nome+' teclado','foco não voltou ao botão: '+depois.foco);
  await p.close();

  /* ---------- movimento reduzido: nada some ---------- */
  const ctx2=await b.newContext({viewport,isMobile,reducedMotion:'reduce'});
  const p2=await ctx2.newPage();
  await p2.goto(BASE+'sobre.html',{waitUntil:'load'}); await p2.waitForTimeout(1200);
  const rm = await p2.evaluate(()=>({
    invisiveis:[...document.querySelectorAll('.reveal,.reveal-up,.reveal-stagger > *')].filter(e=>getComputedStyle(e).opacity==='0').length,
    temMotion: document.documentElement.classList.contains('has-motion'),
  }));
  if(rm.invisiveis) bug(nome+' movimento reduzido', rm.invisiveis+' elementos invisíveis');
  if(rm.temMotion) bug(nome+' movimento reduzido','classe has-motion aplicada mesmo assim');
  await ctx2.close();

  /* ---------- sem JavaScript: conteúdo e links continuam ---------- */
  const ctx3=await b.newContext({viewport,isMobile,javaScriptEnabled:false});
  const p3=await ctx3.newPage();
  await p3.goto(BASE+'index.html',{waitUntil:'load'}); await p3.waitForTimeout(400);
  const semJs = await p3.evaluate(()=>({
    invisiveis:[...document.querySelectorAll('.reveal,.reveal-up,.reveal-stagger > *')].filter(e=>getComputedStyle(e).opacity==='0').length,
    links: document.querySelectorAll('a[href]').length,
    textoVisivel: document.body.innerText.trim().length,
  }));
  if(semJs.invisiveis) bug(nome+' sem JS', semJs.invisiveis+' elementos invisíveis');
  if(semJs.textoVisivel < 2000) bug(nome+' sem JS','pouco texto visível: '+semJs.textoVisivel);
  await ctx3.close();
  await ctx.close();
}
console.log(bugs.length ? `BUGS (${bugs.length}):\n` + bugs.map(x=>'  ✗ '+x).join('\n') : 'BUGS: nenhum');
if (avisos.length) console.log(`\nAVISOS (${avisos.length}):\n` + [...new Set(avisos)].map(x=>'  · '+x).join('\n'));
await b.close();
