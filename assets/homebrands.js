// 12-05 (Elijah): the home page listed every car of every brand (about 66,000 px on a phone). Now each brand is one button with a small
// picture of one of its cars (no brand logos: trademarks); tapping it opens that brand's cards right under its row, tapping again closes.
// The HTML still holds every card (what search engines read): this only folds the list. A #b-<brand> link opens that brand.
(function () {
  var mbs = document.querySelector('.pg-home .mbs'); if (!mbs) return;
  var blocks = [].filter.call(mbs.children, function (m) { return m.classList.contains('mb') && !m.classList.contains('pf-top') && m.id; });
  if (blocks.length < 6) return;
  var css = document.createElement('style');
  css.textContent = '.bb{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px;max-width:1100px;margin:12px auto}'
    + '.bb-b{display:flex;align-items:center;gap:8px;min-height:52px;padding:10px 14px;border:0;border-radius:14px;background:#f2f2f4;color:#1d1d1f;'
    + 'font-family:inherit;font-size:16px;font-weight:600;line-height:1.2;text-align:left;cursor:pointer}'
    + '.bb-b img{flex:0 0 34px;width:34px;height:22px;object-fit:contain}.bb-b span{flex:1;min-width:0}.bb-b small{color:#6e6e73;font-size:13px;font-weight:500}'
    + '.bb-b[aria-expanded=true]{background:#1d1d1f;color:#fff}.bb-b[aria-expanded=true] small{color:#c7c7cc}'
    + '.bb>.mb{grid-column:1/-1;margin:4px 0 10px}.bb>.mb>h3{display:none}.mbs.mbs-f{display:none}.bjump.bj-f{display:none}';
  document.head.appendChild(css);
  var bb = document.createElement('div'); bb.className = 'bb'; bb.setAttribute('role', 'group'); bb.setAttribute('aria-label', 'Car brands');
  var home = {};   // where each brand block lives when closed
  blocks.forEach(function (m) {
    var n = m.querySelectorAll('a.mc:not([hidden]), div.mc:not([hidden])').length;
    var im = m.querySelector('.mc img'), src = '';
    if (im) { var ss = (im.getAttribute('srcset') || '').split(',')[0].trim().split(' ')[0]; src = ss || im.getAttribute('src') || ''; }
    var b = document.createElement('button'); b.type = 'button'; b.className = 'bb-b'; b.dataset.id = m.id;
    b.setAttribute('aria-expanded', 'false'); b.setAttribute('aria-controls', m.id);
    if (src) { var pic = document.createElement('img'); pic.src = src; pic.alt = ''; pic.loading = 'lazy'; pic.decoding = 'async'; b.appendChild(pic); }
    var nm = document.createElement('span'); nm.textContent = (m.querySelector('h3') || {}).textContent || m.id.replace(/^b-/, ''); b.appendChild(nm);
    var ct = document.createElement('small'); ct.textContent = n; b.appendChild(ct);
    bb.appendChild(b);
    home[m.id] = document.createComment(m.id); m.parentNode.insertBefore(home[m.id], m);
  });
  mbs.parentNode.insertBefore(bb, mbs); mbs.classList.add('mbs-f');
  var jump = document.querySelector('.pg-home .bjump'); if (jump) jump.classList.add('bj-f');
  var open = null;
  function close() {
    if (!open) return;
    var m = document.getElementById(open); home[open].parentNode.insertBefore(m, home[open].nextSibling);
    bb.querySelector('.bb-b[data-id="' + open + '"]').setAttribute('aria-expanded', 'false'); open = null;
  }
  function show(id, scroll) {
    var b = bb.querySelector('.bb-b[data-id="' + id + '"]'), m = document.getElementById(id); if (!b || !m) return;
    close();
    var btns = [].slice.call(bb.querySelectorAll('.bb-b')), cols = getComputedStyle(bb).gridTemplateColumns.split(' ').length || 1;
    var end = btns[Math.min(btns.length, Math.floor(btns.indexOf(b) / cols) * cols + cols) - 1];
    end.parentNode.insertBefore(m, end.nextSibling);
    m.querySelectorAll('.mc.rv').forEach(function (c) { c.classList.remove('rv'); });
    m.querySelectorAll('img[loading=lazy]').forEach(function (i) { i.loading = 'eager'; });
    b.setAttribute('aria-expanded', 'true'); open = id;
    if (scroll && b.getBoundingClientRect().top < 60) b.scrollIntoView({ block: 'start' });
  }
  bb.addEventListener('click', function (e) {
    var b = e.target.closest('.bb-b'); if (!b) return;
    if (open === b.dataset.id) close(); else show(b.dataset.id, true);
  });
  var t; addEventListener('resize', function () { clearTimeout(t); t = setTimeout(function () { if (open) show(open, false); }, 200); });
  function hash() { var h = decodeURIComponent((location.hash || '').slice(1)); if (h && home[h]) { show(h, false); document.getElementById(h).scrollIntoView({ block: 'start' }); } }
  hash(); addEventListener('hashchange', hash);
})();
