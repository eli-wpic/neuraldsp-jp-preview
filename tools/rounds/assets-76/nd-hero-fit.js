/* Homepage hero (3D and 2D): keep the buy bar (bottom left, fixed) and the product dock (bottom centre) from overlapping
   on mid-size screens. Step 1: the bar drops the product name (the dock already shows it). Step 2: if they still meet,
   the dock moves right, next to the bar. Phones are untouched (the bar sits at the top there). */
(() => {
  const dock = document.querySelector('.qc3d__dock');
  if (!dock) return;
  const barNow = () => document.querySelector('.qc3d__copy:not([hidden]) .qc3d__buybar'); // each product has its own bar
  const hit = () => { const bar = barNow(); if (!bar) return false; const a = bar.getBoundingClientRect(), b = dock.getBoundingClientRect(); return a.width && b.width && a.right + 12 > b.left && b.right > a.left && a.bottom > b.top && b.bottom > a.top; };
  let busy = false;
  const fit = () => {
    if (busy) return; busy = true;
    document.body.classList.remove('nd-bar-tight'); dock.style.left = ''; dock.style.translate = '';
    if (document.body.classList.contains('show-buy') && hit()) {
      document.body.classList.add('nd-bar-tight');
      if (hit()) { const a = barNow().getBoundingClientRect(); dock.style.left = Math.round(a.right + 12) + 'px'; dock.style.translate = '0 0'; }
    }
    busy = false;
  };
  // re-fit only when the bar appears/disappears (fit() itself toggles a body class, so watching every change would loop)
  let shown = null;
  new MutationObserver(() => { const s = document.body.classList.contains('show-buy'); if (s !== shown) { shown = s; fit(); } }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
  // and when the product changes (a different bar, a different width)
  document.querySelectorAll('.qc3d__copy').forEach((c) => new MutationObserver(() => { if (!c.hidden) fit(); }).observe(c, { attributes: true, attributeFilter: ['hidden'] }));
  addEventListener('resize', fit); fit();
})();
