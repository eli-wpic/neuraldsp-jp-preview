/* Newsletter button: never on top of buying controls, policy notes, dialogs or the footer.
   Phones show it in the page instead (CSS), so this only runs where the button floats. */
(() => {
  const fab = document.querySelector('.nd-nl-fab'); if (!fab) return;
  const busy = 'footer, [data-buy-now], .btn--primary:not(.nd-nl-fab), .product-form, form[action*="/cart"], .nd-bundle__note, .bundle-note, select, input, .sticky-buy.is-in';
  let raf = 0;
  const check = () => {
    raf = 0;
    if (getComputedStyle(fab).position !== 'fixed') { fab.classList.remove('is-tucked'); return; }
    const f = fab.getBoundingClientRect(); const pad = 32;
    const near = document.querySelector('dialog[open]') || [...document.querySelectorAll(busy)].some((el) => {
      if (el === fab || fab.contains(el)) return false;
      const r = el.getBoundingClientRect(); if (!r.width || !r.height) return false;
      return r.left < f.right + pad && r.right > f.left - pad && r.top < f.bottom + pad && r.bottom > f.top - pad;
    });
    fab.classList.toggle('is-tucked', !!near);
  };
  const queue = () => { if (!raf) raf = requestAnimationFrame(check); };
  addEventListener('scroll', queue, { passive: true }); addEventListener('resize', queue); queue();
})();
