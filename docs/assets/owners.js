// 12-03 MOCKUP (owners_box.py): the model page's "Every year." line says "Lower is better" for complaints; on the Owners tab it says the
// opposite. A #owners-years link opens the Owners tab.
// 12-04 (audit step 5): the #owners-years link works on models whose chart heading has no .h2s line too (RAV4): only the label swap needs it.
(function () {
  function init() {
    document.querySelectorAll('.tg-o[data-v="owners"]').forEach(function (b) {
      var sec = b.closest('section'), s = sec && sec.querySelector('h2 .h2s'), g = b.closest('.tg-b');
      if (s && g) {
        var was = s.textContent;
        g.querySelectorAll('.tg-o').forEach(function (o) {
          o.addEventListener('click', function () { s.textContent = o === b ? 'Higher is better. Tap a year for what owners say.' : was; });
        });
      }
      if (location.hash === '#owners-years') setTimeout(function () { b.click(); var y = document.getElementById('years'); if (y) y.scrollIntoView({ block: 'start' }); }, 0);
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
