(function () {
var id = (document.currentScript && document.currentScript.dataset.ga) || '';
if (!/^G-[A-Z0-9]{6,12}$/.test(id)) id = 'G-3352CDDC5E';
window.dataLayer = window.dataLayer || [];
window.gtag = function () { dataLayer.push(arguments); };
gtag('js', new Date());
gtag('config', id);
var done = false, EV = ['pointerdown', 'keydown', 'touchstart', 'scroll', 'mousemove', 'wheel'];
function go() {
if (done) return; done = true;
EV.forEach(function (e) { removeEventListener(e, go, true); });
var s = document.createElement('script'); s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=' + id; document.head.appendChild(s);
}
EV.forEach(function (e) { addEventListener(e, go, { capture: true, passive: true, once: true }); });
function idle() { setTimeout(function () { if (window.requestIdleCallback) requestIdleCallback(go, { timeout: 2000 }); else go(); }, 3500); }
if (document.readyState === 'complete') idle(); else addEventListener('load', idle);
document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden') go(); });
})();
