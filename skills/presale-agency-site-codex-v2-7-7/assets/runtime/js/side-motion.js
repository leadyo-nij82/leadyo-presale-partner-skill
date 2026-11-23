/* Desktop side entrances start after the optional Premium splash closes. */
(() => {
  const desktop = matchMedia('(min-width:1180px)');
  const reduced = matchMedia('(prefers-reduced-motion:reduce)');
  let played = false;
  const animations = [];
  function start() {
    if (played) return;
    played = true;
    clearTimeout(window.premiumSideFallback);
    if (!desktop.matches || reduced.matches) {
      document.documentElement.classList.remove('premium-side-pending');
      document.documentElement.dataset.sideMotion='complete';
      return;
    }
    const left = document.querySelector('.pc-left');
    const right = document.querySelector('.kakao-contact');
    const leftItems = left ? [...left.querySelectorAll(':scope > .pc-sub, :scope > .pc-title, :scope > .pc-meta, .pc-nav > a, :scope > .pc-call')] : [];
    const rightItems = right ? [...right.querySelectorAll(':scope > .kakao-contact__hint, :scope > a, :scope > button')] : [];
    function reveal(items, offset, delay, interval) {
      items.forEach((node, i) => {
        const animation = node.animate([
          {opacity:0, transform:`translateX(${offset}px)`},
          {opacity:1, transform:'translateX(0)'}
        ], {duration:800, delay:delay + i * interval, easing:'cubic-bezier(.16,1,.3,1)', fill:'backwards'});
        animations.push(animation);
      });
    }
    document.documentElement.dataset.sideMotion='running';
    reveal(leftItems, -36, 0, 65);
    reveal(rightItems, 36, 140, 100);
    // Remove the CSS gate only after animation backwards-fill owns every item.
    document.documentElement.classList.remove('premium-side-pending');
    Promise.allSettled(animations.map(animation=>animation.finished)).then(()=>{document.documentElement.dataset.sideMotion='complete';});
  }
  function ready() {
    if (document.documentElement.classList.contains('splash-active')) {
      document.addEventListener('presale:splash-closed', start, {once:true});
    } else start();
  }
  // If motion preferences or desktop layout change mid-entrance, show everything.
  function finish() { document.documentElement.classList.remove('premium-side-pending'); animations.forEach(animation => animation.finish()); }
  reduced.addEventListener('change', finish);
  desktop.addEventListener('change', finish);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready, {once:true});
  else ready();
})();
