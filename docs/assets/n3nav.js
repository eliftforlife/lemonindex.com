(function () {
function go() {
var h = decodeURIComponent((location.hash || '').slice(1)); if (h.indexOf('eng-') !== 0) return;
var el = document.getElementById(h); if (!el) return;
var v = el.closest('.tg-v'), tg = v && v.closest('.tg');
if (tg && !v.classList.contains('on')) { var b = tg.querySelector('.tg-o[data-v="' + v.getAttribute('data-v') + '"]'); if (b) b.click(); }
setTimeout(function () { el.scrollIntoView({ block: 'start' }); window.scrollBy(0, -90); }, 80);
}
window.addEventListener('hashchange', go);
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { setTimeout(go, 60); }); else setTimeout(go, 60);
})();
