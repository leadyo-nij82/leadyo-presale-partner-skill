(() => {
  const section = document.getElementById('s-video');
  if (!section) return;

  const stage = section.querySelector('.video-stage');
  const media = section.querySelector('.video-media');
  const dialog = section.querySelector('.video-lightbox');
  const player = dialog?.querySelector('.video-lightbox-player');
  let visibility;
  let inView = false;
  let inlineVideo;
  let scrollPosition;

  function mountEmbed() {
    if (!inView || dialog?.open || media.querySelector('iframe')) return;
    const template = media.querySelector('.video-embed');
    if (template) media.append(template.content.cloneNode(true));
  }

  function observeEmbed() {
    visibility?.disconnect();
    inView = false;
    if (!media.querySelector('.video-embed')) return;
    visibility = new IntersectionObserver(([entry]) => {
      // The visible player is clipped to the stage and starts once most of it is on screen.
      inView = entry.isIntersecting && entry.intersectionRatio >= 0.5;
      mountEmbed();
    }, {threshold: 0.5});
    visibility.observe(stage);
  }

  observeEmbed();
  section.addEventListener('video-source-changed', () => {
    if (dialog?.open) {
      inlineVideo = null;
      dialog.close();
      player.replaceChildren();
    }
    observeEmbed();
  });
  if (!dialog) return;

  function openVideo() {
    if (dialog.open) return;
    inlineVideo = media.querySelector('video');
    const iframe = media.querySelector('.video-embed')?.content.firstElementChild.cloneNode();
    if (!inlineVideo && !iframe) return;

    scrollPosition = {left: window.scrollX, top: window.scrollY, behavior: 'instant'};
    dialog.showModal();
    if (inlineVideo) {
      player.append(inlineVideo);
      inlineVideo.controls = true;
      inlineVideo.muted = false;
      inlineVideo.volume = 1;
      inlineVideo.play().catch(() => {});
    } else {
      media.querySelector('iframe')?.remove();
      iframe.src = iframe.dataset.lightboxSrc;
      iframe.removeAttribute('aria-hidden');
      iframe.removeAttribute('tabindex');
      player.append(iframe);
    }
  }

  stage.addEventListener('click', openVideo);
  stage.addEventListener('keydown', event => {
    if (event.key !== 'Enter' && event.key !== ' ') return;
    event.preventDefault();
    openVideo();
  });
  dialog.querySelector('.video-lightbox-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener('close', () => {
    if (inlineVideo) {
      inlineVideo.pause();
      inlineVideo.muted = true;
      inlineVideo.controls = false;
      media.append(inlineVideo);
      inlineVideo.play().catch(() => {});
      inlineVideo = null;
    }
    player.replaceChildren();
    mountEmbed();
    stage.focus({preventScroll: true});
    if (scrollPosition) window.scrollTo(scrollPosition);
  });
})();
