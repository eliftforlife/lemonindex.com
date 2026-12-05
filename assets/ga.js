// Google Analytics 4 for lemonindex.com (added 11-08 for the Mediavine Journey application, which reads GA4 sessions).
// 11-09 phone speed: gtag.js is ~180 KB, so it now loads once the page has finished loading instead of competing with the car photos.
// Page views are still sent (gtag replays the queued commands); only a visit that closes the tab before the page loads goes uncounted.
(function () {
  // 11-24: only trust data-ga if it looks like a GA4 ID (a build bug once put car data there on 7.4K pages).
  var id = (document.currentScript && document.currentScript.dataset.ga) || '';
  if (!/^G-[A-Z0-9]{6,12}$/.test(id)) id = 'G-3352CDDC5E';
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { dataLayer.push(arguments); };
  gtag('js', new Date());
  gtag('config', id);
  // 12-05: year-page card test (hub.js): the visitor opened a year-page card, then went on to another page
  try {
    var yc = JSON.parse(sessionStorage.getItem('li_yc') || 'null');
    if (yc && yc.p !== location.pathname) { sessionStorage.removeItem('li_yc'); gtag('event', yc.b === 's' ? 'year_card_next_s' : 'year_card_next', { card: yc.c + '@' + yc.p }); }
  } catch (e) {}
  // 12-04 speed (Lighthouse: gtag.js was the biggest file on every page): it now loads on the visitor's first tap, click, key, scroll or
  // mouse move, or once the browser is idle 3.5 s after the page loaded, whichever comes first. The page_view above is queued
  // either way and sent as soon as gtag.js arrives.
  var done = false, EV = ['pointerdown', 'keydown', 'touchstart', 'scroll', 'mousemove', 'wheel'];
  function go() {
    if (done) return; done = true;
    EV.forEach(function (e) { removeEventListener(e, go, true); });
    var s = document.createElement('script'); s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=' + id; document.head.appendChild(s);
  }
  EV.forEach(function (e) { addEventListener(e, go, { capture: true, passive: true, once: true }); });
  function idle() { setTimeout(function () { if (window.requestIdleCallback) requestIdleCallback(go, { timeout: 2000 }); else go(); }, 3500); }
  if (document.readyState === 'complete') idle(); else addEventListener('load', idle);
  // switching to another tab before that also loads it (the page view goes out while the tab is still open)
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden') go(); });
})();
