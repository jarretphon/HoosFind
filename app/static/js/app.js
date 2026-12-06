// Core workflows work without JavaScript; these are visual enhancements only.
function fallback(image) {
  if (image.nextElementSibling?.dataset.fallback) return;
  image.hidden = true;
  const message = document.createElement('div');
  message.className = 'photo-placeholder ' + (image.classList.contains('hero-photo') ? 'hero-photo' : '');
  message.textContent = 'Photo unavailable';
  message.dataset.fallback = 'true';
  image.after(message);
}
document.querySelectorAll('img.report-photo').forEach(image => {
  image.addEventListener('error', () => fallback(image));
  if (image.complete && image.naturalWidth === 0) fallback(image);
});
document.querySelectorAll('[data-image]').forEach(link => {
  link.addEventListener('click', event => {
    const main = document.getElementById('gallery-main');
    if (!main) return;
    event.preventDefault();
    if (main.nextElementSibling?.dataset.fallback) main.nextElementSibling.remove();
    main.hidden = false;
    main.src = link.dataset.image;
  });
});
