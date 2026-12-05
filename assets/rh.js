/* 12-02 page rehaul (rh1202.py): keeps the repair group ranges in step with the shop-rate box (rest.js rewrites each job's number),
   and lights up the mileage band that holds "Your car's miles". No data leaves the page. */
(function () {
  var T = function (s, a) { var L = window.LI18N, r = (L && L.es && L.tbl[s]) || s; return a ? r.replace(/\{(\d)\}/g, function (_, i) { return a[i]; }) : r; };   // 12-04 Spanish: i18n_js.js loads only on /es/ pages; English falls through unchanged
  if (window.__lemonRh) return; window.__lemonRh = 1;
  function money(v) { v = Math.max(0, v); v = v < 1000 ? Math.round(v / 10) * 10 : Math.round(v / 50) * 50; return '$' + v.toLocaleString('en-US'); }
  function groups() {
    document.querySelectorAll('.rh-rg').forEach(function (g) {
      var lo = Infinity, hi = 0;
      g.querySelectorAll('.rst-e').forEach(function (e) {
        var n = (e.textContent.match(/[\d,]+/g) || []).map(function (s) { return +s.replace(/,/g, ''); });
        if (n.length) { lo = Math.min(lo, n[0]); hi = Math.max(hi, n[n.length - 1]); }
      });
      var em = g.querySelector('.rh-gr'); if (!em || !hi) return;
      // 12-04: a group whose cheapest and dearest jobs are more than 10x apart shows where it starts, not a "$350–$100,000" range
      em.textContent = lo > 0 && hi > lo * 10 ? T('from {0}', [money(lo)]) : money(lo) + '–' + money(hi);
    });
  }
  function ready(fn) { if (document.readyState !== 'loading') fn(); else document.addEventListener('DOMContentLoaded', fn); }
  ready(function () {
    if (document.querySelector('.rh-rg')) {
      setTimeout(groups, 0);
      document.querySelectorAll('.rst-ri').forEach(function (i) { ['input', 'change'].forEach(function (ev) { i.addEventListener(ev, function () { setTimeout(groups, 0); }); }); });
    }
    document.querySelectorAll('.rh-mg').forEach(function (box) {
      var inp = box.querySelector('.rd2-mi'), bands = box.querySelectorAll('[data-hi]'); if (!inp) return;
      inp.addEventListener('input', function () {
        var v = parseInt(String(inp.value).replace(/[^\d]/g, ''), 10);
        bands.forEach(function (b) { b.classList.toggle('rh-on', v >= 0 && v >= +b.getAttribute('data-lo') && v < +b.getAttribute('data-hi')); });
      });
    });
  });
})();
