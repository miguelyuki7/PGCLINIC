/* =============================================================================
   Blume — comportamento do site
   -----------------------------------------------------------------------------
   Módulos, na ordem em que são iniciados:
     1. header      cabeçalho fixo: estado ao rolar e recolher ao descer
     2. drawer      menu lateral no mobile (foco preso, ESC, trava de rolagem)
     3. modal       pop-up de agendamento (mesma mecânica de acessibilidade)
     4. form        validação + montagem da mensagem de WhatsApp
     5. motion      fundo animado e revelações com GSAP + ScrollTrigger
     6. misc        ano do rodapé, ancoragens

   Nada aqui é obrigatório para o site funcionar: sem JS o conteúdo, os links e
   os botões de WhatsApp continuam acessíveis.
   ========================================================================== */
(function () {
  'use strict';

  var doc = document;
  var root = doc.documentElement;
  var WHATSAPP = (doc.querySelector('.float-btn--wa') || {}).href || '';
  var prefersReduced = window.matchMedia
    ? window.matchMedia('(prefers-reduced-motion: reduce)').matches
    : false;

  /* ---------------------------------------------------------------- helpers */
  function on(el, evt, fn, opts) { if (el) el.addEventListener(evt, fn, opts); }
  function all(sel, ctx) { return Array.prototype.slice.call((ctx || doc).querySelectorAll(sel)); }

  var FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),' +
                  'textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';

  var scrollLock = (function () {
    var depth = 0;
    var offset = 0;
    return {
      lock: function () {
        if (depth++ > 0) return;
        offset = window.scrollY;
        doc.body.style.top = -offset + 'px';
        doc.body.style.position = 'fixed';
        doc.body.style.width = '100%';
        doc.body.classList.add('is-locked');
      },
      unlock: function () {
        if (--depth > 0) return;
        depth = 0;
        doc.body.style.position = '';
        doc.body.style.top = '';
        doc.body.style.width = '';
        doc.body.classList.remove('is-locked');
        window.scrollTo(0, offset);
      }
    };
  })();

  /** Camada modal reutilizável: abre/fecha, prende o foco e devolve ao gatilho. */
  function overlay(el, options) {
    if (!el) return null;
    var opts = options || {};
    var lastFocus = null;
    var open = false;

    function keydown(evt) {
      if (evt.key === 'Escape') { evt.preventDefault(); api.close(); return; }
      if (evt.key !== 'Tab') return;
      var items = all(FOCUSABLE, el).filter(function (n) {
        return n.offsetParent !== null || n === doc.activeElement;
      });
      if (!items.length) return;
      var first = items[0];
      var last = items[items.length - 1];
      if (evt.shiftKey && doc.activeElement === first) { evt.preventDefault(); last.focus(); }
      else if (!evt.shiftKey && doc.activeElement === last) { evt.preventDefault(); first.focus(); }
    }

    var api = {
      get isOpen() { return open; },
      open: function (trigger) {
        if (open) return;
        open = true;
        lastFocus = trigger || doc.activeElement;
        el.hidden = false;
        scrollLock.lock();
        // um frame para o navegador registrar o estado inicial e animar a entrada
        window.requestAnimationFrame(function () { el.classList.add('is-open'); });
        doc.addEventListener('keydown', keydown);
        var target = opts.initialFocus && el.querySelector(opts.initialFocus);
        (target || el.querySelector(FOCUSABLE) || el).focus({ preventScroll: true });
        if (opts.onOpen) opts.onOpen();
      },
      close: function () {
        if (!open) return;
        open = false;
        el.classList.remove('is-open');
        doc.removeEventListener('keydown', keydown);
        var done = function () {
          el.hidden = true;
          scrollLock.unlock();
          if (lastFocus && lastFocus.focus) lastFocus.focus({ preventScroll: true });
          if (opts.onClose) opts.onClose();
        };
        if (prefersReduced) done(); else window.setTimeout(done, 380);
      }
    };
    return api;
  }

  /* ------------------------------------------------------------- 1. header */
  (function header() {
    var el = doc.getElementById('siteHeader');
    if (!el) return;
    var lastY = window.scrollY;
    var scrolled = null;
    var ticking = false;

    function update() {
      var y = window.scrollY;
      var isScrolled = y > 40;
      if (isScrolled !== scrolled) {
        el.classList.toggle('is-scrolled', isScrolled);
        scrolled = isScrolled;
      }
      // Recolhe ao descer bem abaixo da dobra; volta a aparecer ao subir.
      var goingDown = y > lastY + 4;
      var goingUp = y < lastY - 4;
      if (goingDown && y > 380) el.classList.add('is-hidden');
      else if (goingUp) el.classList.remove('is-hidden');
      lastY = y;
      ticking = false;
    }

    on(window, 'scroll', function () {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(update);
    }, { passive: true });
    update();
  })();

  /* ------------------------------------------------------------- 2. drawer */
  var drawer = (function () {
    var el = doc.getElementById('navDrawer');
    var toggle = doc.getElementById('navToggle');
    if (!el || !toggle) return null;

    var ov = overlay(el, {
      onOpen: function () { toggle.setAttribute('aria-expanded', 'true'); toggle.setAttribute('aria-label', 'Fechar menu'); },
      onClose: function () { toggle.setAttribute('aria-expanded', 'false'); toggle.setAttribute('aria-label', 'Abrir menu'); }
    });

    on(toggle, 'click', function () { ov.isOpen ? ov.close() : ov.open(toggle); });
    all('[data-drawer-close]', el).forEach(function (n) { on(n, 'click', function () { ov.close(); }); });
    // Navegar para outra página fecha a gaveta (e devolve a rolagem) antes de sair.
    all('a[href]', el).forEach(function (a) { on(a, 'click', function () { ov.close(); }); });
    on(window, 'resize', function () { if (window.innerWidth >= 1000 && ov.isOpen) ov.close(); });
    return ov;
  })();

  /* -------------------------------------------------------------- 3. modal */
  /* Pop-up em três painéis: escolher o tratamento, preencher, e a confirmação.
     O passo 1 já diz quem responde por cada área — o mapa vem do
     site.config.json, entregue no atributo data-especialistas. */
  var agendar = (function () {
    var el = doc.getElementById('agendarModal');
    if (!el) return null;

    var paineis = all('.step-panel', el);
    var form = doc.getElementById('agendarForm');
    var campoTratamento = doc.getElementById('agTratamento');
    var rotuloTratamento = doc.getElementById('agendarTratamentoLabel');
    var rotuloEspecialista = doc.getElementById('agendarEspecialistaLabel');
    var face = doc.getElementById('agendarFace');

    var mapa = {};
    try { mapa = JSON.parse(el.getAttribute('data-especialistas') || '{}'); }
    catch (e) { mapa = {}; }

    function mostrar(n) {
      paineis.forEach(function (painel) {
        painel.hidden = painel.getAttribute('data-step') !== String(n);
      });
      el.setAttribute('data-passo', String(n));
    }

    function escolher(tratamento) {
      var info = mapa[tratamento] || {};
      campoTratamento.value = tratamento;
      rotuloTratamento.textContent = info.rotulo || tratamento;
      if (info.nome) {
        rotuloEspecialista.textContent = 'com ' + info.nome + ' · ' + info.papel;
      } else {
        rotuloEspecialista.textContent = 'A equipe indica o caminho';
      }
      if (face) {
        face.src = info.foto || 'assets/img/blume-monograma.png';
        face.classList.toggle('chosen__face--mark', !info.foto);
      }
      mostrar(2);
      var nome = doc.getElementById('agNome');
      if (nome) nome.focus({ preventScroll: true });
    }

    var ov = overlay(el, {
      onClose: function () {
        // Próxima abertura começa do zero, no passo 1.
        if (form) { form.hidden = false; }
        mostrar(1);
      }
    });

    all('[data-modal-close]', el).forEach(function (n) { on(n, 'click', function () { ov.close(); }); });
    all('.pick', el).forEach(function (btn) {
      on(btn, 'click', function () { escolher(btn.getAttribute('data-pick')); });
    });
    all('[data-step-back]', el).forEach(function (btn) {
      on(btn, 'click', function () {
        mostrar(1);
        var primeiro = el.querySelector('.pick');
        if (primeiro) primeiro.focus({ preventScroll: true });
      });
    });

    // Qualquer [data-agendar] abre o pop-up. Com um tratamento no atributo,
    // pula direto para o formulário já preenchido — é o caso dos botões nas
    // páginas de tratamento.
    all('[data-agendar]').forEach(function (btn) {
      on(btn, 'click', function (evt) {
        evt.preventDefault();
        if (drawer && drawer.isOpen) drawer.close();
        var desejado = btn.getAttribute('data-agendar');
        if (desejado && mapa[desejado]) escolher(desejado);
        else mostrar(1);
        ov.open(btn);
      });
    });

    return { overlay: ov, form: form, mostrar: mostrar, mapa: mapa };
  })();

  /* --------------------------------------------------- 4. formulário/WhatsApp */
  (function bookingForm() {
    if (!agendar || !agendar.form) return;
    var form = agendar.form;
    var fallback = doc.getElementById('agendarFallback');
    var telefone = doc.getElementById('agTelefone');

    // Número da clínica, lido do botão flutuante — fica só num lugar (o config).
    var numeroClinica = WHATSAPP.replace(/^.*wa\.me\//, '').split('?')[0];

    if (telefone) {
      on(telefone, 'input', function () {
        var d = telefone.value.replace(/\D/g, '').slice(0, 11);
        var out = d;
        if (d.length > 2) out = '(' + d.slice(0, 2) + ') ' + d.slice(2);
        if (d.length > 6) {
          var cut = d.length > 10 ? 7 : 6;
          out = '(' + d.slice(0, 2) + ') ' + d.slice(2, cut) + '-' + d.slice(cut);
        }
        telefone.value = out;
      });
    }

    function setError(field, message) {
      var box = form.querySelector('[data-error-for="' + field.id + '"]');
      var invalid = Boolean(message);
      field.setAttribute('aria-invalid', invalid ? 'true' : 'false');
      if (box) {
        box.hidden = !invalid;
        if (invalid) box.textContent = message;
      }
      return !invalid;
    }

    function validate() {
      var nome = doc.getElementById('agNome');
      var consent = doc.getElementById('agConsent');
      var ok = true;
      var primeiro = null;

      if (nome.value.trim().length < 2) {
        setError(nome, 'Informe o seu nome.'); ok = false; primeiro = nome;
      } else setError(nome, '');

      var digitos = telefone.value.replace(/\D/g, '');
      if (digitos.length < 10 || digitos.length > 11) {
        setError(telefone, 'Informe um número com DDD, ex.: (48) 99126-2663.');
        ok = false; primeiro = primeiro || telefone;
      } else setError(telefone, '');

      if (!consent.checked) {
        setError(consent, 'Precisamos do seu consentimento para seguir.');
        ok = false; primeiro = primeiro || consent;
      } else setError(consent, '');

      if (primeiro) primeiro.focus();
      return ok;
    }

    function marcado(name) {
      var el = form.querySelector('input[name="' + name + '"]:checked');
      return el ? el.value : '';
    }

    function montarMensagem(info) {
      var tratamento = doc.getElementById('agTratamento').value;
      var mensagem = doc.getElementById('agMensagem').value.trim();
      var linhas = ['Olá! Gostaria de agendar uma avaliação na Blume.', ''];
      if (info && info.nome) linhas.push('Para: ' + info.nome + ' — ' + info.papel);
      linhas.push(
        'Interesse: ' + tratamento,
        'Nome: ' + doc.getElementById('agNome').value.trim(),
        'WhatsApp: ' + telefone.value,
        'Melhor período: ' + marcado('periodo')
      );
      if (mensagem) linhas.push('Observação: ' + mensagem);
      linhas.push('', 'Enviado pelo site da Blume.');
      return linhas.join('\n');
    }

    on(form, 'submit', function (evt) {
      evt.preventDefault();
      if (!validate()) return;

      var info = agendar.mapa[doc.getElementById('agTratamento').value] || {};
      // Número próprio da especialista quando cadastrado; senão, o da clínica.
      var destino = (info.whatsapp || '').replace(/\D/g, '') || numeroClinica;
      var link = 'https://wa.me/' + destino + '?text=' + encodeURIComponent(montarMensagem(info));

      if (fallback) fallback.href = link;
      window.open(link, '_blank', 'noopener');

      agendar.mostrar(3);
      var h = doc.querySelector('[data-step="3"] .modal__title');
      if (h) h.focus({ preventScroll: true });
    });

    all('input,select,textarea', form).forEach(function (field) {
      ['input', 'change'].forEach(function (evt) {
        on(field, evt, function () {
          if (field.getAttribute('aria-invalid') === 'true') setError(field, '');
        });
      });
    });
  })();

  /* -------------------------------------------------------------- 5. motion */
  (function motion() {
    if (prefersReduced || !window.gsap) return;
    var gsap = window.gsap;
    var ST = window.ScrollTrigger;
    if (ST) gsap.registerPlugin(ST);

    root.classList.add('motion-ready');

    var wide = window.matchMedia('(min-width: 760px)').matches;
    var reveals = all('.reveal, .reveal-up');
    var staggers = all('.reveal-stagger');

    /* --- fundo: respiração contínua dos halos ------------------------------ */
    var orbs = all('.bg-orb');
    orbs.forEach(function (orb, i) {
      var amp = wide ? 1 : 0.6;
      gsap.to(orb, {
        xPercent: (i % 2 ? -9 : 11) * amp,
        yPercent: (i === 1 ? 8 : -7) * amp,
        scale: 1 + 0.06 * amp,
        duration: 16 + i * 5,
        ease: 'sine.inOut',
        repeat: -1,
        yoyo: true,
        delay: i * 1.4
      });
    });

    /* --- fundo: monogramas girando devagar -------------------------------- */
    all('.bg-mark').forEach(function (mark, i) {
      gsap.to(mark, {
        rotation: i % 2 ? -16 : 14,
        duration: 34 + i * 8,
        ease: 'sine.inOut',
        repeat: -1,
        yoyo: true
      });
    });

    /* --- fundo: paralaxe ligada à rolagem da página ----------------------- */
    if (ST) {
      var depths = [-0.10, 0.16, -0.20, 0.28, -0.14, 0.22];
      all('.bg-orb, .bg-mark').forEach(function (layer, i) {
        gsap.to(layer, {
          y: function () { return window.innerHeight * depths[i % depths.length] * (wide ? 1 : 0.5); },
          ease: 'none',
          scrollTrigger: {
            trigger: doc.body,
            start: 'top top',
            end: 'bottom bottom',
            scrub: 1.1,
            invalidateOnRefresh: true
          }
        });
      });

      /* --- barra de progresso da leitura --------------------------------- */
      var bar = doc.querySelector('.scroll-progress__bar');
      if (bar) {
        gsap.to(bar, {
          scaleX: 1,
          ease: 'none',
          scrollTrigger: { trigger: doc.body, start: 'top top', end: 'bottom bottom', scrub: 0.25 }
        });
      }

      /* --- marca d'água do hero ----------------------------------------- */
      var watermark = doc.querySelector('.hero__watermark');
      if (watermark) {
        gsap.to(watermark, {
          rotation: 12, scale: 1.1, y: -46, ease: 'none',
          scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true }
        });
      }
      var heroContent = doc.querySelector('.hero__content');
      if (heroContent && wide) {
        gsap.to(heroContent, {
          y: -26, ease: 'none',
          scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true }
        });
      }

      /* --- revelações ---------------------------------------------------- */
      reveals.forEach(function (el) {
        gsap.to(el, {
          opacity: 1, y: 0, duration: 0.85, ease: 'power2.out',
          scrollTrigger: { trigger: el, start: 'top 88%', once: true }
        });
      });

      staggers.forEach(function (group) {
        gsap.to(group.children, {
          opacity: 1, y: 0, duration: 0.75, ease: 'power2.out', stagger: 0.09,
          scrollTrigger: { trigger: group, start: 'top 86%', once: true }
        });
      });

      // Imagens que chegam depois podem mudar a altura da página.
      on(window, 'load', function () { ST.refresh(); });
    } else {
      // Sem ScrollTrigger: mostra tudo de uma vez, sem depender da rolagem.
      gsap.to(reveals, { opacity: 1, y: 0, duration: 0.6, stagger: 0.04 });
      staggers.forEach(function (g) { gsap.to(g.children, { opacity: 1, y: 0, duration: 0.6, stagger: 0.06 }); });
    }

    /* --- entrada do hero (uma vez, no carregamento) ----------------------- */
    var hero = doc.querySelector('.hero__content, .page-hero__inner');
    if (hero) {
      var pieces = all(':scope > *', hero);
      if (pieces.length) {
        gsap.from(pieces, {
          opacity: 0, y: 20, duration: 0.9, ease: 'power3.out', stagger: 0.08, delay: 0.08,
          clearProps: 'transform,opacity'
        });
      }
    }
  })();

  /* ---------------------------------------------------------------- 6. misc */
  all('[data-year]').forEach(function (el) { el.textContent = String(new Date().getFullYear()); });
})();
