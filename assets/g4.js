// 12-01 Accord pilot (groups4.py): generation chips, the model-year select, click-to-play videos (youtube-nocookie, loaded only on tap),
// copy-for-your-ad, state chips on /guides/state-fees/, and GA4 taps (when gtag is on the page).
(function () {
  var T = function (s, a) { var L = window.LI18N, r = (L && L.es && L.tbl[s]) || s; return a ? r.replace(/\{(\d)\}/g, function (_, i) { return a[i]; }) : r; };   // 12-04 Spanish: i18n_js.js loads only on /es/ pages; English falls through unchanged
  function track(name, p) { try { if (window.gtag) window.gtag('event', name, p); } catch (e) {} }
  function pick(scope, t) {
    var pre = t.replace(/-[^-]+$/, '-');
    scope.querySelectorAll('.g4-p').forEach(function (p) { if (p.dataset.t.indexOf(pre) === 0) p.hidden = p.dataset.t !== t; });
    scope.querySelectorAll('.g4-t').forEach(function (b) { if (b.dataset.t.indexOf(pre) === 0) { var on = b.dataset.t === t; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); } });
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest('.g4-t');
    if (t) { pick(t.closest('.g4-b, .g4g') || document, t.dataset.t); track('g4_gen', { tab: t.dataset.t }); return; }
    var v = e.target.closest('.g4-vid');
    if (v && v.dataset.yt && !v.querySelector('iframe')) {
      var f = document.createElement('iframe');
      f.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(v.dataset.yt) + '?autoplay=1&rel=0';
      f.title = v.getAttribute('aria-label') || T('How-to video');
      f.allow = 'autoplay; encrypted-media; picture-in-picture'; f.allowFullscreen = true;
      v.appendChild(f); track('g4_video', { id: v.dataset.yt }); return;
    }
    var c = e.target.closest('.g4-copy');
    if (c) {
      var done = function () { var o = c.textContent; c.textContent = T('Copied'); setTimeout(function () { c.textContent = o; }, 1600); };
      try { navigator.clipboard.writeText(c.dataset.copy).then(done, function () {}); } catch (err) {}
      track('g4_copy', {}); return;
    }
  });
  document.addEventListener('change', function (e) {
    var s = e.target.closest('[data-g4sel]'); if (!s) return;
    pick(s.closest('.g4-b, .g4g') || document, s.dataset.g4sel + '-' + s.value);
  });
  document.addEventListener('toggle', function (e) {
    var d = e.target; if (!d.matches || !d.open) return;
    if (d.matches('details.g4')) track('g4_open', { id: d.id });
    else if (d.matches('details.g4-job')) track('g4_diy', { id: d.id });
  }, true);
  // a link straight to a job (#diy-spark-plugs) opens its card
  function hash() {
    var h = (location.hash || '').slice(1); if (!/^diy-|^g4-/.test(h)) return;
    var el = document.getElementById(h); if (!el) return;
    var p = el.closest('details.mhx'); if (p) p.open = true;
    if (el.tagName === 'DETAILS') el.open = true;
    setTimeout(function () { el.scrollIntoView({ block: 'start' }); }, 60);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hash); else hash();
  window.addEventListener('hashchange', hash);
  // /guides/negotiate/?c=honda-cr-v&y=2016 picks that car and year (?y= alone: the first car)
  var q = location.search, y = (q.match(/[?&]y=(\d{4})/) || [])[1], c = (q.match(/[?&]c=([a-z0-9-]+)/) || [])[1], sel = document.querySelector('.g4g [data-g4sel]');
  if (y && sel) {
    var o = c ? sel.querySelector('option[value="' + c.replace(/-/g, '_') + '_' + y + '"]') : null;
    if (!o) { var all = sel.querySelectorAll('option'); for (var i = 0; i < all.length; i++) if (!c && all[i].value.slice(-5) === '_' + y) { o = all[i]; break; } }
    if (o) { sel.value = o.value; sel.dispatchEvent(new Event('change', { bubbles: true })); }
  }
})();
