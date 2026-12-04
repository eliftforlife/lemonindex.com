/* 12-01 sitewide redesign, phase 2 (rd1201b.py): the All repairs search + system chips, and the "Your car's miles" box. No data leaves the page. */
(function () {
  if (window.__lemonRd2) return; window.__lemonRd2 = 1;
  function ready(fn) { if (document.readyState !== 'loading') fn(); else document.addEventListener('DOMContentLoaded', fn); }
  ready(function () {
    document.querySelectorAll('.rd2-rf').forEach(function (box) {
      var list = box.nextElementSibling; if (!list || !list.classList.contains('rd2-list')) return;
      var q = box.querySelector('.rd2-q'), chips = box.querySelectorAll('.rd2-chip'), none = list.nextElementSibling, sys = '';
      // 12-04: the priciest few show; "Show all N repairs" opens the rest. A search or a chip always looks through every repair.
      var all = list.parentNode.querySelector('.rd2-all'), open = !all;
      if (all) all.addEventListener('click', function () { open = true; all.hidden = true; run(); });
      function run() {
        var t = (q.value || '').trim().toLowerCase(), shown = 0, f = t || sys;
        list.querySelectorAll('li[data-sys]').forEach(function (li) {
          var ok = (!sys || li.getAttribute('data-sys') === sys) && (!t || li.textContent.toLowerCase().indexOf(t) >= 0) && (f || open || !li.hasAttribute('data-more'));
          li.hidden = !ok; if (ok) shown++;
        });
        if (all && !open) all.hidden = !!f;
        if (none && none.classList.contains('rd2-empty')) none.hidden = shown > 0;
      }
      q.addEventListener('input', run);
      chips.forEach(function (c) { c.addEventListener('click', function () {
        sys = c.getAttribute('data-s') || ''; chips.forEach(function (o) { o.setAttribute('aria-pressed', o === c ? 'true' : 'false'); }); run();
      }); });
    });
    document.querySelectorAll('.rd2-mc').forEach(function (box) {
      var a = +box.getAttribute('data-a'), b = +box.getAttribute('data-b'), inp = box.querySelector('input'), out = box.querySelector('output');
      function say() {
        var v = parseInt(String(inp.value).replace(/[^\d]/g, ''), 10);
        if (!(v >= 0)) { out.textContent = ''; out.className = 'rd2-mo'; return; }
        var k = v < a ? 0 : v <= b ? 1 : 2;
        out.className = 'rd2-mo rd2-m' + k;
        out.textContent = [box.getAttribute('data-t0'), box.getAttribute('data-t1'), box.getAttribute('data-t2')][k];
      }
      inp.addEventListener('input', say);
    });
  });
})();
