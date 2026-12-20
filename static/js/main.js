/* Signal Spot front-end behaviour: theme toggle, animations, small UX helpers. */
(function () {
  'use strict';

  const root = document.documentElement;
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Run onUpdate(progress 0..1) with an ease-out curve over `duration` ms.
  function animate(duration, onUpdate) {
    if (reduceMotion) { onUpdate(1); return; }
    const start = performance.now();
    (function step(now) {
      const t = Math.min((now - start) / duration, 1);
      onUpdate(1 - Math.pow(1 - t, 3));
      if (t < 1) requestAnimationFrame(step);
    })(start);
  }

  // Call fn(el) once each element scrolls into view.
  function whenVisible(elements, fn, threshold) {
    if (!('IntersectionObserver' in window)) { elements.forEach(fn); return; }
    const io = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) { io.unobserve(entry.target); fn(entry.target); }
      });
    }, { threshold: threshold || 0.2 });
    elements.forEach(el => io.observe(el));
  }

  /* 1. Dark / light theme toggle (remembered in localStorage) */
  const toggle = document.getElementById('theme-toggle');
  const currentTheme = () => root.getAttribute('data-bs-theme') || 'light';
  function paintToggle() {
    if (!toggle) return;
    const dark = currentTheme() === 'dark';
    toggle.textContent = dark ? '☀️' : '🌙';
    toggle.setAttribute('aria-label', dark ? 'Switch to light mode' : 'Switch to dark mode');
  }
  if (toggle) {
    paintToggle();
    toggle.addEventListener('click', () => {
      const next = currentTheme() === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-bs-theme', next);
      try { localStorage.setItem('theme', next); } catch (e) { /* storage blocked: ignore */ }
      paintToggle();
      window.dispatchEvent(new CustomEvent('themechange', { detail: next }));
    });
  }

  /* 2. Navbar gets a shadow once the page scrolls */
  const nav = document.querySelector('.site-nav');
  function onScroll() { if (nav) nav.classList.toggle('scrolled', window.scrollY > 8); }
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  /* 3. Cards and sections fade in as they scroll into view */
  const revealEls = Array.from(document.querySelectorAll('.reveal'));
  if (reduceMotion || !('IntersectionObserver' in window)) {
    revealEls.forEach(el => el.classList.add('in'));
  } else {
    revealEls.forEach((el, i) => { el.style.transitionDelay = ((i % 9) * 60) + 'ms'; });
    whenVisible(revealEls, el => el.classList.add('in'), 0.1);
  }

  /* 4. Count-up numbers: <div data-count="42">42</div> */
  whenVisible(Array.from(document.querySelectorAll('[data-count]')), el => {
    const target = parseInt(el.dataset.count, 10) || 0;
    animate(1100, p => { el.textContent = Math.round(target * p); });
  }, 0.4);

  /* 5. Score rings fill up: <div class="score-circle" data-score="87"><span>87</span></div> */
  whenVisible(Array.from(document.querySelectorAll('.score-circle[data-score]')), el => {
    const target = parseInt(el.dataset.score, 10) || 0;
    const label = el.querySelector('span');
    animate(900, p => {
      el.style.setProperty('--p', target * p);
      if (label) label.textContent = Math.round(target * p);
    });
  }, 0.3);

  /* 6. Hero: rotating word (cafes -> libraries -> campuses ...) */
  const rotator = document.getElementById('rotator');
  if (rotator && !reduceMotion) {
    const words = (rotator.dataset.words || '').split(',').map(w => w.trim()).filter(Boolean);
    let i = 0;
    if (words.length > 1) {
      setInterval(() => {
        rotator.classList.add('out');
        setTimeout(() => {
          i = (i + 1) % words.length;
          rotator.textContent = words[i];
          rotator.classList.remove('out');
        }, 320);
      }, 2400);
    }
  }

  /* 7. Flash messages close themselves after 6 seconds */
  document.querySelectorAll('.alert-dismissible').forEach(alertEl => {
    setTimeout(() => {
      if (window.bootstrap && document.body.contains(alertEl)) {
        bootstrap.Alert.getOrCreateInstance(alertEl).close();
      }
    }, 6000);
  });

  /* 8. Filter forms apply themselves when a dropdown/checkbox/field changes */
  document.querySelectorAll('form[data-autosubmit]').forEach(form => {
    form.addEventListener('change', e => {
      if (e.target.matches('select, input[type="checkbox"], input[type="number"], input[type="search"]')) {
        form.requestSubmit();
      }
    });
  });
})();
