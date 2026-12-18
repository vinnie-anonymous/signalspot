/* SignalSpot special effects: speed gauge, signal bars, success celebration. */
(function () {
  'use strict';

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* 1. LIVE SPEED GAUGE (report form) ---------------------------------------
     A semicircle that sweeps as the user types a download speed. */
  const gauge = document.getElementById('speed-gauge');
  const input = document.getElementById('id_download_mbps');
  if (gauge && input) {
    const ARC = 251.33;          // length of the semicircle path (pi * radius 80)
    const MAX = 100;             // the gauge is full at 100 Mbps
    const fill = gauge.querySelector('.gauge-fill');
    const valueEl = gauge.querySelector('.gauge-value');
    const labelEl = document.getElementById('gauge-label');
    const warnEl = document.getElementById('gauge-warning');
    let shown = 0;

    const tier = v => v < 10 ? ['#dc2626', 'Poor: video calls will struggle']
                   : v < 30 ? ['#f59e0b', 'Fair: fine for browsing and chat']
                   : v < 50 ? ['#0284c7', 'Good: works well for HD video']
                   :          ['#16a34a', 'Excellent: great for calls and downloads'];

    function tweenNumber(from, to) {
      const start = performance.now(), duration = reduceMotion ? 0 : 500;
      (function step(now) {
        const t = duration ? Math.min((now - start) / duration, 1) : 1;
        valueEl.textContent = Math.round((from + (to - from) * t) * 10) / 10;
        if (t < 1) requestAnimationFrame(step);
      })(start);
    }

    function update() {
      const raw = parseFloat(input.value);
      if (!(raw > 0)) {
        fill.style.strokeDashoffset = ARC;
        fill.style.stroke = '#94a3b8';
        labelEl.textContent = 'Type your download speed below';
        labelEl.style.color = '';
        warnEl.hidden = true;
        tweenNumber(shown, 0); shown = 0;
        return;
      }
      const [color, text] = tier(raw);
      fill.style.strokeDashoffset = ARC * (1 - Math.min(raw / MAX, 1));
      fill.style.stroke = color;
      labelEl.textContent = text;
      labelEl.style.color = color;
      tweenNumber(shown, raw); shown = raw;

      // Typo guard: this is advice only, the server still enforces the real limit (1000 Mbps).
      if (raw > 1000) { warnEl.textContent = '⚠ The maximum accepted speed is 1000 Mbps.'; warnEl.hidden = false; }
      else if (raw > 300) { warnEl.textContent = '⚠ That is unusually fast for public WiFi. Please double-check the number.'; warnEl.hidden = false; }
      else { warnEl.hidden = true; }
    }

    input.addEventListener('input', update);
    update();   // also handles a form re-shown with an earlier value
  }

  /* 2. SIGNAL BARS ----------------------------------------------------------
     Bars light up one after another when they scroll into view (CSS does the animation). */
  const bars = Array.from(document.querySelectorAll('.signal-bars'));
  if (bars.length) {
    if (!('IntersectionObserver' in window)) {
      bars.forEach(b => b.classList.add('live'));
    } else {
      const io = new IntersectionObserver(entries => {
        entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add('live'); io.unobserve(e.target); } });
      }, { threshold: 0.4 });
      bars.forEach(b => io.observe(b));
    }
  }

  /* 3. SUCCESS CELEBRATION (after submitting a report) ---------------------- */
  function confetti() {
    if (reduceMotion) return;
    const canvas = document.createElement('canvas');
    canvas.className = 'confetti-canvas';
    document.body.appendChild(canvas);
    const ctx = canvas.getContext('2d');
    const dpr = window.devicePixelRatio || 1;
    canvas.width = window.innerWidth * dpr;
    canvas.height = window.innerHeight * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const colors = ['#2dd4bf', '#0f766e', '#f59e0b', '#16a34a', '#0284c7', '#f472b6'];
    const pieces = Array.from({ length: 140 }, () => ({
      x: window.innerWidth / 2 + (Math.random() - 0.5) * 140,
      y: window.innerHeight * 0.45,
      vx: (Math.random() - 0.5) * 14,
      vy: Math.random() * -14 - 4,
      size: 6 + Math.random() * 6,
      rot: Math.random() * Math.PI * 2,
      vr: (Math.random() - 0.5) * 0.3,
      round: Math.random() < 0.4,
      color: colors[Math.floor(Math.random() * colors.length)]
    }));
    const DURATION = 2800, start = performance.now();

    (function frame(now) {
      const elapsed = now - start;
      ctx.clearRect(0, 0, window.innerWidth, window.innerHeight);
      pieces.forEach(p => {
        p.vy += 0.35; p.vx *= 0.99; p.x += p.vx; p.y += p.vy; p.rot += p.vr;
        ctx.save();
        ctx.globalAlpha = Math.max(0, 1 - elapsed / DURATION);
        ctx.translate(p.x, p.y); ctx.rotate(p.rot); ctx.fillStyle = p.color;
        if (p.round) { ctx.beginPath(); ctx.arc(0, 0, p.size / 2, 0, Math.PI * 2); ctx.fill(); }
        else { ctx.fillRect(-p.size / 2, -p.size / 4, p.size, p.size / 2); }
        ctx.restore();
      });
      if (elapsed < DURATION) requestAnimationFrame(frame); else canvas.remove();
    })(start);
  }

  const celebrate = document.querySelector('[data-celebrate]');
  if (celebrate) {
    const pop = document.createElement('div');
    pop.className = 'celebrate-pop';
    pop.setAttribute('role', 'status');
    pop.innerHTML = '<svg viewBox="0 0 52 52" class="check-svg" aria-hidden="true">' +
      '<circle class="check-circle" cx="26" cy="26" r="24" fill="none"/>' +
      '<path class="check-mark" fill="none" d="M14 27l8 8 16-17"/></svg><div class="celebrate-text"></div>';
    pop.querySelector('.celebrate-text').textContent = celebrate.dataset.message || 'Done!';
    document.body.appendChild(pop);
    const close = () => { pop.classList.add('hide'); setTimeout(() => pop.remove(), 400); };
    pop.addEventListener('click', close);
    setTimeout(close, 2400);
    confetti();
  }

  const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;

  /* 4. STAR RATING ----------------------------------------------------------
     The <select> stays in the page (it is what Django reads, and the fallback without JS).
     We hide it and show five clickable stars that set its value. */
  const ratingSelect = document.getElementById('id_rating');
  if (ratingSelect) {
    const words = { 1: 'Unreliable', 2: 'Poor', 3: 'OK', 4: 'Good', 5: 'Excellent' };
    const group = document.createElement('div');
    group.className = 'star-rating';
    group.setAttribute('role', 'radiogroup');
    group.setAttribute('aria-label', 'Overall reliability rating');
    const caption = document.createElement('div');
    caption.className = 'star-caption text-body-secondary small';
    const stars = [];
    for (let i = 1; i <= 5; i++) {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'star';
      b.setAttribute('role', 'radio');
      b.setAttribute('aria-label', i + ' out of 5: ' + words[i]);
      b.textContent = '★';
      stars.push(b);
      group.appendChild(b);
    }
    const selected = () => parseInt(ratingSelect.value, 10) || 0;
    function render(preview) {
      const n = preview || selected();
      stars.forEach((s, idx) => {
        s.classList.toggle('on', idx < n);
        s.setAttribute('aria-checked', String(idx + 1 === selected()));
      });
      caption.textContent = n ? n + ' / 5 · ' + words[n] : 'Tap a star to rate';
    }
    function choose(n) {
      ratingSelect.value = String(n);
      ratingSelect.dispatchEvent(new Event('change', { bubbles: true }));
      const s = stars[n - 1];
      s.classList.remove('pop'); void s.offsetWidth; s.classList.add('pop');   // restart the pop animation
      render();
    }
    stars.forEach((s, idx) => {
      s.addEventListener('mouseenter', () => render(idx + 1));
      s.addEventListener('click', () => choose(idx + 1));
    });
    group.addEventListener('mouseleave', () => render());
    group.addEventListener('keydown', e => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { e.preventDefault(); choose(Math.min(selected() + 1, 5)); stars[selected() - 1].focus(); }
      if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { e.preventDefault(); choose(Math.max(selected() - 1, 1)); stars[selected() - 1].focus(); }
    });
    ratingSelect.classList.add('d-none');
    ratingSelect.insertAdjacentElement('afterend', caption);
    ratingSelect.insertAdjacentElement('afterend', group);
    render();
  }

  /* 5. CARD TILT: spot cards lean toward the mouse (mouse devices only) ---- */
  if (finePointer && !reduceMotion) {
    document.querySelectorAll('.spot-card').forEach(card => {
      card.addEventListener('pointermove', e => {
        const r = card.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height;
        card.classList.add('tilting');
        card.style.transform = 'perspective(700px) rotateX(' + ((0.5 - py) * 10) + 'deg) rotateY(' + ((px - 0.5) * 12) +
                               'deg) translateY(-4px) scale(1.02)';
      });
      card.addEventListener('pointerleave', () => { card.classList.remove('tilting'); card.style.transform = ''; });
    });
  }

  /* 6. HERO GLOW: a soft light that follows the cursor with a little lag ---- */
  const hero = document.querySelector('.hero');
  const glow = hero && hero.querySelector('.hero-glow');
  if (hero && glow && finePointer && !reduceMotion) {
    let tx = 0, ty = 0, cx = 0, cy = 0, running = false;
    function loop() {
      cx += (tx - cx) * 0.12; cy += (ty - cy) * 0.12;       // ease toward the pointer
      glow.style.setProperty('--mx', cx + 'px');
      glow.style.setProperty('--my', cy + 'px');
      if (Math.abs(tx - cx) > 0.5 || Math.abs(ty - cy) > 0.5) requestAnimationFrame(loop); else running = false;
    }
    hero.addEventListener('pointermove', e => {
      const r = hero.getBoundingClientRect();
      tx = e.clientX - r.left; ty = e.clientY - r.top;
      if (!running) {
        if (cx === 0 && cy === 0) { cx = tx; cy = ty; }
        running = true; requestAnimationFrame(loop);
      }
    });
  }

  /* 7. NAVBAR hides when scrolling down and comes back when scrolling up --- */
  const siteNav = document.querySelector('.site-nav');
  if (siteNav) {
    let lastY = window.scrollY, ticking = false;
    window.addEventListener('scroll', () => {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(() => {
        const y = window.scrollY, delta = y - lastY;
        const menu = document.getElementById('nav');
        const keepVisible = y < 80 || (menu && menu.classList.contains('show')) || siteNav.contains(document.activeElement);
        if (keepVisible) { siteNav.classList.remove('nav-hidden'); lastY = y; }
        else if (delta > 6) { siteNav.classList.add('nav-hidden'); lastY = y; }
        else if (delta < -6) { siteNav.classList.remove('nav-hidden'); lastY = y; }
        ticking = false;
      });
    }, { passive: true });
  }

  /* 8. HERO BACKGROUND VIDEO ------------------------------------------------
     The <video> starts with only a poster image. We attach the real video file here, and only if:
       - the visitor has not asked for reduced motion, and
       - they are not in "data saver" mode.
     It plays only while the hero is on screen, which saves battery and data. */
  const heroVideo = document.getElementById('hero-video');
  if (heroVideo && !reduceMotion && !(navigator.connection && navigator.connection.saveData)) {
    const source = document.createElement('source');
    source.src = heroVideo.dataset.src;
    source.type = 'video/mp4';
    heroVideo.appendChild(source);
    heroVideo.load();
    const play = () => { const p = heroVideo.play(); if (p && p.catch) p.catch(() => {}); };
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(entries => {
        entries.forEach(e => { if (e.isIntersecting) play(); else heroVideo.pause(); });
      }, { threshold: 0.1 }).observe(heroVideo);
    } else {
      play();
    }
  }
})();
