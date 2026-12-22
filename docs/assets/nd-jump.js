/* Compact in-page jumps for long product pages: built from the sections that exist, shown only when there are enough of them. */
(() => {
  const buy = document.getElementById('buy');
  const host = buy && buy.closest('.shopify-section');
  if (!host || document.querySelector('.nd-jump')) return;
  const after = (el) => el && (host.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING);
  const first = (sel) => [...document.querySelectorAll(sel)].find(after);
  const items = [
    ['購入', buy],
    ['主な機能', first('main .nd-feature')],
    ['入出力', first('main .nd-numbered')],
    ['比較', first('main :is(.nd-versus, #compare)')],
    ['よくある質問', first('main .nd-faq-section')],
    ['仕様', first('main .nd-specs')]
  ].filter(([, el]) => el);
  if (items.length < 4) return;
  const nav = document.createElement('nav');
  nav.className = 'nd-jump'; nav.setAttribute('aria-label', 'このページ内');
  const inner = document.createElement('div'); inner.className = 'nd-jump__in'; nav.append(inner);
  const links = items.map(([label, el], i) => {
    const sec = el.closest('.shopify-section') || el;
    if (!el.id) el.id = 'jump-' + (i + 1);
    el.classList.add('nd-jump-target');
    const a = document.createElement('a'); a.href = '#' + el.id; a.textContent = label; inner.append(a);
    return [a, sec];
  });
  host.after(nav);
  const mark = () => {
    const y = 140; let cur = null;
    for (const [a, sec] of links) if (sec.getBoundingClientRect().top <= y) cur = a;
    for (const [a] of links) { if (a === cur) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); }
    if (cur) { const r = cur.getBoundingClientRect(), b = inner.getBoundingClientRect(); if (r.left < b.left || r.right > b.right) inner.scrollLeft += r.left - b.left - 24; }
  };
  let raf = 0; addEventListener('scroll', () => { if (!raf) raf = requestAnimationFrame(() => { raf = 0; mark(); }); }, { passive: true }); mark();
})();
