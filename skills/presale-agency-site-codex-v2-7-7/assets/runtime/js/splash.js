/* Loaded at the start of the home body only; no splash dependency on other pages. */
(() => {
  const c = window.PRESALE_SPLASH;
  if (!c?.enabled || location.hash || !/(?:\/|\/index\.html)$/.test(location.pathname)) return;
  if (performance.getEntriesByType('navigation')[0]?.type === 'back_forward') return;
  const key = `presale-splash:${c.siteId}:${c.designVersion || 'v1'}:${location.pathname.replace(/index\.html$/, '')}`;
  try { if (sessionStorage.getItem(key)) return; sessionStorage.setItem(key, 'seen'); } catch (_) { /* Storage is optional. */ }
  const duration = Math.min(2800, Math.max(0, Number(c.durationMs) || 2800));
  const started = performance.now();
  const el = (tag, className, text) => {
    const node = document.createElement(tag); node.className = className;
    if (text) node.textContent = text; return node;
  };
  const splash = el('section', 'property-splash');
  splash.setAttribute('data-od-id', 'premium-splash-bmw');
  splash.setAttribute('role', 'dialog'); splash.setAttribute('aria-modal', 'true');
  splash.setAttribute('aria-label', `${c.name.replace(/\n/g, ' ')} 인트로`);
  splash.style.setProperty('--splash-bg', c.backgroundColor);
  splash.style.setProperty('--splash-fg', c.textColor);
  splash.style.setProperty('--splash-position', c.positionDesktop);
  splash.style.setProperty('--splash-mobile-position', c.positionMobile);
  splash.style.setProperty('--splash-duration', `${duration}ms`);
  const picture = el('picture', 'property-splash__picture');
  const source = document.createElement('source'); source.width=c.imageWidth;source.height=c.imageHeight;source.media = '(max-width:767px)'; source.srcset = c.imageMobile || c.imageDesktop;
  const img = document.createElement('img'); img.width=c.imageWidth;img.height=c.imageHeight;img.src = c.imageDesktop; img.alt = ''; img.fetchPriority = 'high';
  img.addEventListener('error', () => picture.remove()); picture.append(source, img);
  const content = el('div', 'property-splash__content');
  const logo = el('img', 'property-splash__logo'); logo.width=c.logoWidth;logo.height=c.logoHeight;logo.src = c.logo; logo.alt = c.logoAlt;
  logo.addEventListener('error', () => logo.remove());
  content.append(logo, el('p', 'property-splash__slogan', c.slogan), el('p', 'property-splash__name', c.name), el('p', 'property-splash__english', c.englishName));
  const skip = el('button', 'property-splash__skip', '홈페이지 바로가기'); skip.type = 'button';
  splash.append(picture, el('div', 'property-splash__shade'), content, skip, el('p', 'property-splash__note', c.imageNote), el('div', 'property-splash__progress'));
  document.body.prepend(splash); document.documentElement.classList.add('splash-active');
  let closed = false; const locked = []; const previousFocus = document.activeElement;
  function lock() {
    if (closed) return;
    for (const node of document.body.children) {
      if (node !== splash && !node.inert && node.tagName !== 'SCRIPT') { node.inert = true; locked.push(node); }
    }
    skip.focus({preventScroll:true});
  }
  function close() {
    if (closed) return; closed = true;
    clearTimeout(fadeTimer); clearTimeout(endTimer);
    document.removeEventListener('visibilitychange', checkDeadline);
    document.removeEventListener('keydown', onKey);
    const hadFocus = splash.contains(document.activeElement);
    locked.forEach(node => { node.inert = false; }); splash.remove();
    document.documentElement.classList.remove('splash-active');
    document.dispatchEvent(new Event('presale:splash-closed'));
    if (hadFocus) {
      if (previousFocus && previousFocus !== document.body) previousFocus.focus({preventScroll:true});
      else document.querySelector('.hd-menu-btn')?.focus({preventScroll:true});
    }
  }
  function checkDeadline() { if (performance.now() - started >= duration) close(); }
  function onKey(e) {
    if (e.key === 'Escape') close();
    if (e.key === 'Tab') { e.preventDefault(); skip.focus(); }
  }
  skip.addEventListener('click', close);
  document.addEventListener('keydown', onKey);
  document.addEventListener('visibilitychange', checkDeadline);
  const remaining = Math.max(0, duration - (performance.now() - started));
  const fadeTimer = setTimeout(() => splash.classList.add('is-leaving'), Math.max(0, remaining - 500));
  const endTimer = setTimeout(close, remaining);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', lock, {once:true}); else lock();
})();
