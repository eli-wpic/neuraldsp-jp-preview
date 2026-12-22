/* Manuals: mark the section being read in the contents; open diagrams larger on tap. */
(() => {
  const links = [...document.querySelectorAll('.man-toc a[href^="#"]')];
  const pairs = links.map((a) => [a, document.getElementById(decodeURIComponent(a.hash.slice(1)))]).filter(([, h]) => h);
  if (pairs.length) {
    let raf = 0;
    const mark = () => {
      raf = 0; let cur = null;
      for (const [a, h] of pairs) { if (h.getBoundingClientRect().top <= 120) cur = a; else break; }
      for (const [a] of pairs) { if (a === cur) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); }
      const box = cur && cur.closest('.man-toc');
      if (cur && box && box.scrollHeight > box.clientHeight) { const r = cur.getBoundingClientRect(), b = box.getBoundingClientRect(); if (r.top < b.top || r.bottom > b.bottom) box.scrollTop += r.top - b.top - b.height / 3; }
    };
    addEventListener('scroll', () => { if (!raf) raf = requestAnimationFrame(mark); }, { passive: true }); mark();
  }
  document.querySelectorAll('.man-body img').forEach((img) => img.addEventListener('click', () => {
    if (img.closest('a')) return;
    const z = document.createElement('div'); z.className = 'nd-zoom'; z.setAttribute('role', 'dialog'); z.setAttribute('aria-label', img.alt || '拡大表示'); z.tabIndex = -1;
    const big = new Image(); big.src = img.currentSrc || img.src; big.alt = img.alt; z.append(big);
    const close = () => { z.remove(); document.removeEventListener('keydown', esc); img.focus?.(); };
    const esc = (e) => { if (e.key === 'Escape') close(); };
    z.addEventListener('click', close); document.addEventListener('keydown', esc);
    document.body.append(z); z.focus();
  }));
})();
