(() => {
  const section = document.getElementById('s-video');
  const media = section?.querySelector('.video-media');
  if (!media) return;

  let visibility;

  function observeYouTube() {
    visibility?.disconnect();
    const template = media.querySelector('template.video-embed');
    if (!template || media.querySelector('iframe')) return;

    // Wait until more than half of the YouTube player is visible.
    visibility = new IntersectionObserver(([entry], observer) => {
      if (entry.intersectionRatio <= 0.5 || !template.isConnected) return;
      media.append(template.content.cloneNode(true));
      observer.disconnect();
    }, {threshold: 0.51});
    visibility.observe(media);
  }

  observeYouTube();
  section.addEventListener('video-source-changed', observeYouTube);
})();
