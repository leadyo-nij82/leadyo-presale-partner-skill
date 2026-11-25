(() => {
  const hero = document.querySelector('[data-hero-carousel]');
  if (!hero) return;
  const slides = [...hero.querySelectorAll('[data-hero-slide]')];
  const choices = [...hero.querySelectorAll('[data-hero-slide-to]')];
  const controls = hero.querySelector('.hero-carousel-controls');
  const footer = document.querySelector('.bar');
  const header = document.getElementById('site-header');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let index = 0;
  let paused = reducedMotion.matches;
  let visible = false;
  let timer;
  let gesture;
  let animations = [];

  function updateHeight() {
    const headerInFlow = header && !['absolute', 'fixed'].includes(getComputedStyle(header).position);
    const footerFixed = footer && getComputedStyle(footer).position === 'fixed';
    const chromeHeight = (headerInFlow ? header.getBoundingClientRect().height : 0)
      + (footerFixed ? footer.getBoundingClientRect().height : 0);
    hero.style.setProperty('--carousel-chrome', chromeHeight + 'px');
  }
  updateHeight();
  const chromeObserver = new ResizeObserver(updateHeight);
  if (header) chromeObserver.observe(header);
  if (footer) chromeObserver.observe(footer);
  window.addEventListener('resize', updateHeight);

  function schedule() {
    clearTimeout(timer);
    if (!paused && visible && !document.hidden && !gesture) {
      timer = setTimeout(() => {
        move(index + 1, 1);
        schedule();
      }, Number(hero.dataset.heroInterval));
    }
  }

  function setPaused(value) {
    paused = value;
    schedule();
  }

  function stopAnimations() {
    animations.forEach(animation => animation.cancel());
    animations = [];
    slides.forEach(slide => slide.removeAttribute('data-leaving'));
  }

  function move(target, direction) {
    const next = (target + slides.length) % slides.length;
    if (index === next) return;
    stopAnimations();
    const outgoing = slides[index];
    const incoming = slides[next];
    outgoing.removeAttribute('data-active');
    outgoing.setAttribute('aria-hidden', 'true');
    choices[index].removeAttribute('aria-current');
    incoming.setAttribute('data-active', '');
    incoming.setAttribute('aria-hidden', 'false');
    choices[next].setAttribute('aria-current', 'true');
    index = next;

    if (reducedMotion.matches) return;
    outgoing.setAttribute('data-leaving', '');
    const position = amount => ({transform: 'translateX(' + amount + '%)'});
    const options = {duration: 640, easing: 'cubic-bezier(.24,.64,.25,1)'};
    animations = [
      outgoing.animate([position(0), position(-direction * 100)], options),
      incoming.animate([position(direction * 100), position(0)], options),
    ];
    animations[1].finished.then(
      () => outgoing.removeAttribute('data-leaving'),
      () => {} // The next manual action can interrupt the transition.
    );
  }

  controls.addEventListener('click', event => {
    const choice = event.target.closest('[data-hero-slide-to]');
    if (!choice) return;
    const selected = Number(choice.dataset.heroSlideTo);
    setPaused(true);
    move(selected, Math.sign(selected - index));
  });
  controls.addEventListener('focusin', () => setPaused(true));
  controls.addEventListener('keydown', event => {
    if (!event.target.matches('[data-hero-slide-to]')) return;
    const direction = {'ArrowLeft': -1, 'ArrowRight': 1}[event.key];
    if (!direction) return;
    event.preventDefault();
    setPaused(true);
    move(index + direction, direction);
    choices[index].focus({preventScroll: true});
  });

  hero.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0 || !event.target.closest('.hero-bg')) return;
    const desktopThumbnails = hero.dataset.heroCarousel === 'hero-carousel-thumbnails'
      && document.body.dataset.layout === 'desktop-expanded' && matchMedia('(min-width: 1001px)').matches;
    if (desktopThumbnails && event.pointerType === 'mouse') return;
    gesture = {id: event.pointerId, x: event.clientX, y: event.clientY};
    hero.setPointerCapture(event.pointerId);
    schedule();
  });
  hero.addEventListener('pointerup', event => {
    if (gesture?.id !== event.pointerId) return;
    const dx = event.clientX - gesture.x;
    const dy = event.clientY - gesture.y;
    gesture = undefined;
    if (Math.abs(dx) >= 38 && Math.abs(dx) > Math.abs(dy)) {
      const direction = dx < 0 ? 1 : -1;
      setPaused(true);
      move(index + direction, direction);
    } else schedule();
  });
  hero.addEventListener('lostpointercapture', () => {
    gesture = undefined;
    schedule();
  });
  reducedMotion.addEventListener('change', () => {
    if (reducedMotion.matches) {
      stopAnimations();
      setPaused(true);
    }
  });
  document.addEventListener('visibilitychange', schedule);
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.intersectionRatio >= .35;
    schedule();
  }, {threshold: .35});
  observer.observe(hero);
  hero.setAttribute('data-hero-carousel-ready', '');
  controls.hidden = false;
  setPaused(paused);
})();
