// 12-03 MOCKUP (owners_box.py): the model page's "Every year." line says "Lower is better" for complaints; on the Owners tab it says the
// opposite. A #owners-years link opens the Owners tab.
// 12-04 (audit step 5): the #owners-years link works on models whose chart heading has no .h2s line too (RAV4): only the label swap needs it.
(function () {
  var T = function (s, a) { var L = window.LI18N, r = (L && L.es && L.tbl[s]) || s; return a ? r.replace(/\{(\d)\}/g, function (_, i) { return a[i]; }) : r; };   // 12-04 Spanish: i18n_js.js loads only on /es/ pages; English falls through unchanged
  function init() {
    document.querySelectorAll('.tg-o[data-v="owners"]').forEach(function (b) {
      var sec = b.closest('section'), s = sec && sec.querySelector('h2 .h2s'), g = b.closest('.tg-b');
      if (s && g) {
        var was = s.textContent;
        g.querySelectorAll('.tg-o').forEach(function (o) {
          o.addEventListener('click', function () { s.textContent = o === b ? T('Higher is better. Tap a year for what owners say.') : was; });
        });
      }
      if (location.hash === '#owners-years') {
        // 12-04: after DOMContentLoaded, so tabs.js (which binds the toggle then) is listening; if the tab still isn't on, switch it here
        var go = function () {
          b.click();
          var t = b.closest('.tg'), v = t && t.querySelector('.tg-v[data-v="owners"]');
          if (t && b.getAttribute('aria-pressed') !== 'true') {
            t.querySelectorAll('.tg-o').forEach(function (o) { o.setAttribute('aria-pressed', o === b ? 'true' : 'false'); });
            t.querySelectorAll('.tg-v').forEach(function (x) { x.classList.toggle('on', x === v); });
          }
          var y = document.getElementById('years'); if (y) y.scrollIntoView({ block: 'start' });
        };
        if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { setTimeout(go, 0); });
        else setTimeout(go, 0);
      }
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
