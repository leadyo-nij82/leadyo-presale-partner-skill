(() => {
  // Set the advertiser's confirmed Kakao channel chat URL before enabling live use.
  const settings = { channelUrl: '', preview: true };
  const contact = document.querySelector('.kakao-contact');
  if (!contact) return;
  const button = contact.querySelector('button');
  const dialog = document.querySelector('#kakao-preview');
  if (!settings.channelUrl && !settings.preview) { contact.hidden = true; return; }
  button.addEventListener('click', () => {
    if (settings.channelUrl) { window.open(settings.channelUrl, '_blank', 'noopener,noreferrer'); return; }
    dialog.showModal();
  });
  dialog.addEventListener('close', () => button.focus());
})();
