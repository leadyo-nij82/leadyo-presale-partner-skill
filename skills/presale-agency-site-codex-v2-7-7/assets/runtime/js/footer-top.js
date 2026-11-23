/* Footer-local TOP control shared across every layout/product. */
(() => {
  document.addEventListener('click', (event) => {
    const button = event.target.closest('[data-footer-top]');
    if (!button) return;
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    window.scrollTo({top: 0, behavior: reduceMotion ? 'instant' : 'smooth'});
    const firstLink = document.querySelector('header a[href], .header a[href], .brand-logo a[href]');
    if (firstLink) firstLink.focus({preventScroll: true});
  });
})();
