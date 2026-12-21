/* Product pages: one real product photo per view button (no 3D renders). The caption follows the button;
   while the page scrolls the photo drifts and settles a little (none for reduced motion). */
(function () {
  document.querySelectorAll('[data-shots-stage]').forEach(function (stage) {
    var sec = stage.closest('[data-3d="viewer"]') || stage.parentNode;
    var shots = [].slice.call(stage.querySelectorAll('[data-shot]'));
    var btns = [].slice.call(sec.querySelectorAll('[data-view]'));
    var cap = sec.querySelector('[data-view-caption]');
    function set(i) {
      var k = Math.min(i, shots.length - 1);
      shots.forEach(function (s, j) { s.classList.toggle('is-on', j === k); });
      btns.forEach(function (b, j) { b.setAttribute('aria-pressed', String(j === i)); });
      if (cap) {
        var t = cap.querySelector('[data-view-title]'), x = cap.querySelector('[data-view-text]');
        if (t) t.textContent = (btns[i] && btns[i].dataset.title) || '';
        if (x) x.textContent = (btns[i] && btns[i].dataset.caption) || '';
      }
    }
    btns.forEach(function (b, i) { b.addEventListener('click', function () { set(i); }); });
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    var wrap = stage.closest('.pdp-wrap') || sec, raf = 0;
    function upd() {
      raf = 0;
      var r = wrap.getBoundingClientRect();
      var p = Math.max(0, Math.min(1, -r.top / Math.max(1, r.height - innerHeight)));
      stage.style.setProperty('--sp', p.toFixed(4));
    }
    addEventListener('scroll', function () { if (!raf) raf = requestAnimationFrame(upd); }, { passive: true });
    upd();
  });
})();
