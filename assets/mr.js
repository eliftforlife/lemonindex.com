// 12-01 model page redesign (mr1201.py): "What brings you here?" groups, Reader opinions (2-line quotes + "more", the would-buy count after
// opinions.js loads the newest), #eng-<id> links open the Engines tab, and tap tracking (GA4 events, when gtag is on the page).
(function () {
  var T = function (s, a) { var L = window.LI18N, r = (L && L.es && L.tbl[s]) || s; return a ? r.replace(/\{(\d)\}/g, function (_, i) { return a[i]; }) : r; };   // 12-04 Spanish: i18n_js.js loads only on /es/ pages; English falls through unchanged
  function track(name, p) { try { if (window.gtag) window.gtag('event', name, p); } catch (e) {} }

  // ---- "What brings you here?": a group card opens its list in place; "‹ All" goes back
  document.querySelectorAll('.mr-who').forEach(function (box) {
    function show(key) {
      box.classList.toggle('on', !!key);
      box.querySelectorAll('.mr-gp').forEach(function (p) { p.hidden = p.dataset.g !== key; });
      box.querySelectorAll('.mr-c').forEach(function (c) { c.setAttribute('aria-expanded', c.dataset.g === key ? 'true' : 'false'); });
      var top = box.getBoundingClientRect().top;
      if (top < 0) box.scrollIntoView({ block: 'start' });
    }
    box.addEventListener('click', function (e) {
      var c = e.target.closest('.mr-c');
      if (c) { show(c.dataset.g); var h = box.querySelector('#mr-g-' + c.dataset.g + ' h3'); if (h) h.focus({ preventScroll: true }); track('model_group', { group: c.dataset.g }); return; }
      var b = e.target.closest('.mr-back');
      if (b) { var k = b.closest('.mr-gp').dataset.g; show(null); var o = box.querySelector('.mr-c[data-g="' + k + '"]'); if (o) o.focus({ preventScroll: true }); }
    });
  });
  // every tracked link on the page (tiles, the year to skip, group sub-cards, engines, rivals, the CSV)
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('[data-mr]'); if (!a) return;
    var k = a.getAttribute('data-mr').split(':');
    track('model_card', { group: k[0], card: k[1] || '', link: a.getAttribute('href') || '' });
  });

  // ---- Reader opinions
  var op = document.querySelector('.mr-op');
  if (op) {
    var list = op.querySelector('.opn-l');
    var fix = function () {
      var arts = op.querySelectorAll('.opn-i'), yes = 0, no = 0;
      arts.forEach(function (a) {
        var m = a.querySelector('.opn-m'), t = m ? m.textContent : '';
        if (/Would buy again|Lo volvería a comprar/.test(t)) yes++; else if (/Wouldn.t buy again|No lo volvería a comprar/.test(t)) no++;
        if (a.querySelector('.mr-more') || a.classList.contains('mr-open')) return;
        var ps = a.querySelectorAll('p'), p = ps[0]; if (!p) return;
        if (ps.length > 1 || p.scrollHeight > p.clientHeight + 2) {
          var b = document.createElement('button'); b.type = 'button'; b.className = 'mr-more'; b.textContent = T('more');
          b.addEventListener('click', function () { a.classList.add('mr-open'); b.remove(); });
          a.appendChild(b);
        }
      });
      var ob = op.querySelector('.mr-ob'), oe = op.querySelector('.mr-oe');
      if (oe) oe.hidden = arts.length > 0;
      if (ob && yes + no) {
        ob.hidden = false;
        ob.innerHTML = '<span><b class="' + (yes * 2 >= yes + no ? 'good' : 'bad') + '">' + yes + '</b>' + T(' of {0}', [yes + no]) + '</span><em>' + T('would buy it again') + '</em>';
      }
    };
    var go = function () { requestAnimationFrame(fix); };
    if (list && window.MutationObserver) new MutationObserver(go).observe(list, { childList: true });
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
  }

  // ---- #eng-<id> (the engines page links here): open the Engines tab, unfold the older engines, land under the sticky header
  function eng() {
    var h = decodeURIComponent((location.hash || '').slice(1));
    if (!/^eng-/.test(h)) return;
    var el = document.getElementById(h); if (!el) return;
    var v = el.closest('.tg-v');
    if (v && !v.classList.contains('on')) {
      var b = document.querySelector('.tg-o[data-v="' + v.dataset.v + '"]'); if (b) b.click();
      if (!v.classList.contains('on')) {   // no toggle script: switch it here
        v.parentNode.querySelectorAll('.tg-v').forEach(function (x) { x.classList.toggle('on', x === v); });
        document.querySelectorAll('.tg-o').forEach(function (x) { x.setAttribute('aria-pressed', x.dataset.v === v.dataset.v ? 'true' : 'false'); });
      }
    }
    var d = el.closest('details'); if (d) d.open = true;
    setTimeout(function () {
      var hd = document.querySelector('header.gh'), off = (hd ? Math.max(0, hd.getBoundingClientRect().bottom) : 0) + 16;
      window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - off) });
      el.classList.add('mr-flash');
    }, 60);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', eng); else eng();
  window.addEventListener('hashchange', eng);
})();
