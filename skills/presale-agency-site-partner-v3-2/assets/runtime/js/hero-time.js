'use strict';

(() => {
  const hero = document.querySelector('#s-top[data-hero-night-start]');
  if (!hero) return;

  const image = hero.querySelector('.hero-bg img');
  const mobile = hero.querySelector('.hero-bg source[data-night-srcset]');
  const toggle = hero.querySelector('.hero-time-toggle');
  const mobileMedia = mobile && window.matchMedia(mobile.media);
  const motion = window.matchMedia('(prefers-reduced-motion: no-preference)');
  const sunlight = { layer: hero.querySelector('.hero-sunlight'), period: 22000, spacing: 1250, jitter: 900 };
  const meteors = { layer: hero.querySelector('.hero-meteors'), period: 15000, spacing: 3750, jitter: 1800 };
  const startHour = Number(hero.dataset.heroNightStart);
  const endHour = Number(hero.dataset.heroNightEnd);
  const seoulOffset = 9 * 60 * 60 * 1000;
  let showingNight = false;
  let manualUntil = 0;
  let boundaryTimer;
  let skyTimer;
  let activeSky = null;

  function artwork(element, attribute, alternate) {
    return {
      element,
      attribute,
      day: {
        url: element.getAttribute(attribute),
        width: element.getAttribute('width'),
        height: element.getAttribute('height'),
      },
      night: {
        url: element.getAttribute(alternate),
        width: element.dataset.nightWidth,
        height: element.dataset.nightHeight,
      },
    };
  }

  const desktopArt = artwork(image, 'src', 'data-night-src');
  const mobileArt = mobile && artwork(mobile, 'srcset', 'data-night-srcset');
  const sources = mobileArt ? [mobileArt, desktopArt] : [desktopArt];

  function alignSunlight() {
    const usingMobile = Boolean(mobileMedia?.matches);
    const { width, height } = (usingMobile ? mobileArt : desktopArt).day;
    hero.toggleAttribute('data-sky-mobile', usingMobile);
    if (sunlight.layer) hero.style.setProperty('--sunlight-photo-ratio', width / height);
  }

  function playSkyCycle(effect) {
    if (activeSky !== effect) return;
    const { layer, period, spacing, jitter } = effect;
    const effects = Array.from(layer.children);
    for (let i = effects.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      [effects[i], effects[j]] = [effects[j], effects[i]];
    }

    layer.classList.remove('is-sky-animating');
    // Restart the CSS animations with freshly shuffled delays.
    void layer.offsetWidth;
    effects.forEach((item, index) => {
      const delay = 400 + index * spacing + Math.round(Math.random() * jitter);
      item.style.setProperty('--sky-delay', delay + 'ms');
    });
    layer.classList.add('is-sky-animating');
    skyTimer = window.setTimeout(playSkyCycle, period, effect);
  }

  function stopSkyAnimation() {
    window.clearTimeout(skyTimer);
    activeSky?.layer.classList.remove('is-sky-animating');
    activeSky = null;
  }

  function syncSkyAnimation() {
    const effect = showingNight ? meteors : sunlight;
    const nextSky = effect.layer && !document.hidden && motion.matches ? effect : null;
    if (activeSky === nextSky) return;

    stopSkyAnimation();
    activeSky = nextSky;
    if (activeSky) {
      activeSky.layer.style.setProperty('--sky-period', activeSky.period + 'ms');
      playSkyCycle(activeSky);
    }
  }

  function showNight(night) {
    if (showingNight === night) return;
    showingNight = night;
    for (const { element, attribute, day, night: afterDark } of sources) {
      const { url, width, height } = night ? afterDark : day;
      element.setAttribute('width', width);
      element.setAttribute('height', height);
      element.setAttribute(attribute, url);
    }
    hero.classList.toggle('is-night-hero', night);
    toggle.setAttribute('aria-label', night ? '주간 조감도로 전환' : '야간 조감도로 전환');
    syncSkyAnimation();
  }

  function getSchedule(now) {
    // Use Seoul wall time regardless of the browser's timezone.
    const seoulTime = new Date(now + seoulOffset);
    const hour = seoulTime.getUTCHours();
    const night = startHour < endHour
      ? hour >= startHour && hour < endHour
      : hour >= startHour || hour < endHour;
    let nextHour = night ? endHour : startHour;
    if (nextHour <= hour) nextHour += 24;
    return { night, nextChange: seoulTime.setUTCHours(nextHour, 0, 0, 0) - seoulOffset };
  }

  function syncHeroTime() {
    const now = Date.now();
    const { night, nextChange } = getSchedule(now);
    if (manualUntil !== nextChange) showNight(night);
    window.clearTimeout(boundaryTimer);
    boundaryTimer = window.setTimeout(syncHeroTime, nextChange - now);
    syncSkyAnimation();
  }

  image.addEventListener('error', () => {
    if (showingNight) {
      manualUntil = getSchedule(Date.now()).nextChange;
      showNight(false);
    }
  });
  window.addEventListener('pageshow', syncHeroTime);
  window.addEventListener('pagehide', stopSkyAnimation);
  mobileMedia?.addEventListener('change', alignSunlight);
  motion.addEventListener('change', syncSkyAnimation);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) stopSkyAnimation();
    else syncHeroTime();
  });
  alignSunlight();
  syncHeroTime();

  toggle.hidden = false;
  toggle.addEventListener('click', () => {
    manualUntil = getSchedule(Date.now()).nextChange;
    showNight(!showingNight);
  });
})();
