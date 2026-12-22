/* Homepage hero, 2D mode (Theme settings → 3D models → Homepage hero = 2D photos).
   Same story as the 3D hero (sections/nd-qc3d.liquid): the stage stays pinned while the page scrolls through
   chapters 00–04, the dock switches products/campaigns, and 購入する stays one tap away. Instead of a real-time
   model, each chapter cross-fades to a retail photo of the part it talks about. No three.js is loaded.
   Switching the setting back to 3D restores nd-3d.js with no content changes. */
(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  // phones / portrait: no pinning. Every chapter sits in the page under its own photo (CSS); the script only keeps
  // the selector, deep links and the floating buy button in step.
  const flowMQ = matchMedia('(max-width: 860px), (max-aspect-ratio: 1/1), (prefers-reduced-motion: reduce)');
  document.querySelectorAll('[data-qc3d][data-3d="scroll"]').forEach((sec) => {
    const stage = sec.querySelector('[data-3d-stage]');
    const sticky = sec.querySelector('.qc3d__sticky') || sec;
    const items = [...sec.querySelectorAll('[data-item]')];
    const docks = [...sec.querySelectorAll('[data-dock-item]')];
    const medias = [...sec.querySelectorAll('[data-media]')];
    const sets = [...sec.querySelectorAll('[data-shots-for]')];
    let cur = items.find((x) => !x.hidden) || items[0] || sec;
    let chapters = [], pills = [], shots = [], n = 0;
    const collect = () => {
      chapters = [...cur.querySelectorAll('[data-chapter]')];
      pills = [...cur.querySelectorAll('[data-goto]')];
      // 00–04: each button names its chapter (screen readers, and a label on hover/focus)
      pills.forEach((b, i) => { const c = chapters[i]; const name = (c?.querySelector('.chapter__num span, h1, h2')?.textContent || '').trim(); if (name) { b.setAttribute('aria-label', `${b.textContent.trim()} ${name}`); b.dataset.label = name; } });
      n = Math.max(0, chapters.length - 1);
      sets.forEach((s) => { s.hidden = s.dataset.shotsFor !== cur.dataset.item; });
      const set = sets.find((s) => s.dataset.shotsFor === cur.dataset.item);
      shots = set ? [...set.querySelectorAll('[data-shot]')] : [];
    };
    const HOLD = 0.8;
    const progress = () => { if (!n) return 0; const r = sec.getBoundingClientRect(); return Math.max(0, Math.min(1, -r.top / Math.max(1, (r.height - innerHeight) * HOLD))) * n; };
    let lastY = scrollY, held = false, jumpUntil = 0;
    const update = () => {
      if (flowMQ.matches) {
        chapters.forEach((c) => { c.style.opacity = ''; c.style.transform = ''; c.inert = false; c.classList.add('is-active'); });
        shots.forEach((s) => s.classList.add('is-on')); sec.dataset.chapter = 0; return;
      }
      // before the stage pins, the colour strip above the header pushes it down: lift the bottom controls by that much
      sec.style.setProperty('--lift', Math.max(0, Math.round(sticky.getBoundingClientRect().top)) + 'px');
      const raw = progress(), dy = scrollY - lastY; lastY = scrollY;
      if (performance.now() > jumpUntil && dy < -1 && raw > 0.02 && !held) held = true;
      if (held && raw <= 0.001) held = false;
      const p = held ? n : raw;
      const active = Math.round(p);
      chapters.forEach((c, i) => {
        c.style.opacity = Math.max(0, Math.min(1, (0.5 - Math.abs(p - i)) / 0.18));
        c.style.transform = `translateY(${(i - p) * 24}px)`;
        c.inert = i !== active; c.classList.toggle('is-active', i === active);
      });
      shots.forEach((s, i) => s.classList.toggle('is-on', i === Math.min(active, shots.length - 1)));
      pills.forEach((b, i) => b.setAttribute('aria-current', String(i === active)));
      sec.dataset.chapter = active;
      sec.style.setProperty('--p', n ? p / n : 0);
    };
    const goto = (i, behavior) => {
      if (flowMQ.matches) { const c = chapters[i]; if (c) scrollTo({ top: scrollY + c.getBoundingClientRect().top - 140, behavior }); return; }
      jumpUntil = performance.now() + 1500; held = false; const r = sec.getBoundingClientRect(); scrollTo({ top: scrollY + r.top + (n ? (i / n) * (r.height - innerHeight) * HOLD : 0) + (i ? 2 : 0), behavior }); };
    // the 00–04 buttons jump straight to that chapter (no smooth scroll through the chapters in between, which flashed
    // every photo on the way); the photo and copy then cross-fade in place
    sec.addEventListener('click', (e) => {
      const b = e.target.closest('[data-goto]'); if (!b) return;
      sec.classList.add('is-jumping'); goto(+b.dataset.goto, 'instant'); update(); requestAnimationFrame(() => { update(); buyToggle(); });
      setTimeout(() => sec.classList.remove('is-jumping'), 700);
    });
    const showMedia = (id) => {
      medias.forEach((m) => { const on = m.dataset.media === id; m.hidden = !on; m.querySelectorAll('video').forEach((v) => (on ? v.play().catch(() => {}) : v.pause())); });
      stage.classList.toggle('is-media', medias.some((m) => m.dataset.media === id));
    };
    // decode the next product's opening photo before switching, so name, photo, price and tab change together
    // (never new copy beside an empty stage); a newer tap cancels an older one
    let ticket = 0;
    const select = async (id, focus) => {
      const next = items.find((x) => x.dataset.item === id);
      if (!next || next === cur) return;
      const t = ++ticket;
      const img = sets.find((s) => s.dataset.shotsFor === id)?.querySelector('[data-shot="0"]');
      if (img && !img.complete) { img.loading = 'eager'; await Promise.race([img.decode().catch(() => {}), new Promise((r) => setTimeout(r, 800))]); }
      if (t !== ticket) return;
      const top = scrollY + sec.getBoundingClientRect().top;
      if (scrollY > top + 2) { jumpUntil = performance.now() + 600; scrollTo({ top, behavior: 'instant' }); } // instant: the site's smooth scroll would run back through every chapter
      cur.hidden = true; next.hidden = false; cur = next;
      docks.forEach((d) => { const on = d.dataset.dockItem === id; d.setAttribute('aria-selected', String(on)); d.tabIndex = on ? 0 : -1; });
      sec.classList.toggle('is-single', next.dataset.kind === 'campaign');
      showMedia(id); collect(); update();
      if (focus) next.querySelector('.btn, a, h1')?.focus?.({ preventScroll: true });
    };
    docks.forEach((d, i) => {
      d.addEventListener('click', () => select(d.dataset.dockItem));
      d.addEventListener('keydown', (e) => {
        const k = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
        if (!k) return;
        const t = docks[(i + k + docks.length) % docks.length]; t.focus(); select(t.dataset.dockItem);
      });
    });
    // the floating 購入する only shows while no inline 購入する is on screen (never two purchase buttons at once)
    const inlineBuyVisible = () => [...cur.querySelectorAll('.chapter [data-buy-now]')].some((b) => { const r = b.getBoundingClientRect(); return r.height && r.bottom > 0 && r.top < innerHeight && parseFloat(b.closest('.chapter')?.style.opacity || 1) > 0.4; });
    const buyToggle = () => document.body.classList.toggle('show-buy', scrollY > innerHeight * 0.45 && sec.getBoundingClientRect().bottom > innerHeight * 0.75 && cur.dataset.kind !== 'campaign' && !inlineBuyVisible());
    docks.forEach((d) => { d.tabIndex = d.dataset.dockItem === cur.dataset.item ? 0 : -1; });
    collect(); showMedia(cur.dataset.item);
    addEventListener('scroll', () => { update(); buyToggle(); }, { passive: true }); addEventListener('resize', () => { if (!flowMQ.matches) shots.forEach((s, i) => s.classList.toggle('is-on', i === 0)); update(); }); update(); buyToggle();
    const q = new URLSearchParams(location.search);
    if (q.get('hero')) { const d = docks.find((x) => x.querySelector('b')?.textContent.trim() === q.get('hero') || x.dataset.dockItem === q.get('hero')); if (d) select(d.dataset.dockItem); }
    const deep = parseInt(q.get('chapter'), 10);
    if (deep >= 0 && deep <= n) { goto(deep, 'instant'); update(); }
    stage.classList.add('is-ready');
  });
})();
