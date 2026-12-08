/* Small archive adjustments. All content and the Elementor presentation are local. */
document.addEventListener('DOMContentLoaded', () => {
  const map = document.querySelector('[data-archive-spots]');
  if (map) {
    const spots = JSON.parse(map.dataset.archiveSpots);
    const enableKeyboard = () => spots.forEach(spot => {
      const pin = document.getElementById(spot.id);
      if (!pin || pin.dataset.archiveKeyboard) return;
      pin.dataset.archiveKeyboard = 'true';
      pin.setAttribute('role', 'link');
      pin.setAttribute('aria-label', spot.title);
      pin.tabIndex = 0;
      pin.addEventListener('click', event => {
        event.preventDefault();
        event.stopImmediatePropagation();
        location.assign(spot.url);
      }, true);
      pin.addEventListener('keydown', event => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          location.assign(spot.url);
        }
      });
    });
    new MutationObserver(enableKeyboard).observe(map, {childList:true, subtree:true});
    enableKeyboard();
  }
  // Give icon-only buttons descriptive labels using their original link destinations.
  document.querySelectorAll('a.elementor-button').forEach(link => {
    if (!link.textContent.trim() && !link.getAttribute('aria-label')) {
      const href = link.getAttribute('href') || '';
      if (href.startsWith('mailto:')) link.setAttribute('aria-label', 'Send email');
      else if (href.includes('orcid.org')) link.setAttribute('aria-label', 'ORCID profile');
    }
  });
  // Honor reduced motion for the original news carousel as well.
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const stop = () => document.querySelectorAll('.swiper').forEach(el => el.swiper?.autoplay?.stop());
    stop();
    window.addEventListener('load', stop, {once:true});
    setTimeout(stop, 1500);
  }
});
