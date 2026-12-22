/* Homepage plugins: show the featured rows first; the button or any filter other than "all" shows the rest. */
document.querySelectorAll('.plugins[data-limit]').forEach((sec) => {
  const open = () => sec.classList.add('is-all');
  sec.querySelector('[data-plugins-all]')?.addEventListener('click', open);
  sec.querySelector('[data-tone-filter]')?.addEventListener('click', (e) => { const t = e.target.closest('[role="tab"], button'); if (t && t !== t.parentElement.firstElementChild) open(); });
});
