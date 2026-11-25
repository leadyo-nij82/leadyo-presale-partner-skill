/* Premium pages only: run in <head>, before the first body paint. */
(() => {
  if (!matchMedia('(min-width:1180px)').matches || matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  document.documentElement.classList.add('premium-side-pending');
  // Keep content usable if the main entrance script fails to load.
  window.premiumSideFallback = setTimeout(() => document.documentElement.classList.remove('premium-side-pending'), 6000);
})();
