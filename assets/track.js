// 12-05 analytics (Elijah OK): extra GA4 events. Needs window.gtag from assets/ga.js (it queues in dataLayer until gtag.js loads). No cookies, no storage.
// Events: page_info, page_404, site_search, search_none, scroll_depth, web_vitals, home_video, home_brand; lck_step / vin_step come from lc.js / vin.js via LI_TRACK.
(function () {
  'use strict';
  try {
    var W = window, D = document, P = location.pathname;
    function pt() {
      if (D.querySelector('.lxs-404')) return '404';
      var s = P.split('/').filter(Boolean), a = s[0] || '';
      if (!a) return 'home';
      if (a === 'uk' || a === 'es') return a;
      if (a === 'cars') return s.length === 2 ? 'model' : s.length === 3 && /^\d{4}$/.test(s[2]) ? 'year' : s.length > 2 ? 'model_sub' : 'other';
      var m = { compare: 'compare', engines: 'engine', recalls: 'recall', symptoms: 'symptom', 'check-engine-light': 'symptom', vin: 'vin', 'listing-check': 'listing', checklist: 'checklist', checklists: 'checklist', brands: 'brand', guides: 'guide' };
      return m[a] || 'other';
    }
    var PT = W.LI_PT = pt();
    function send(name, p, beacon) {
      try {
        p = p || {}; p.page_type = PT; if (beacon) p.transport_type = 'beacon';
        if (W.gtag) W.gtag('event', name, p);
      } catch (e) {}
    }
    W.LI_TRACK = function (name, p) { send(name, p); };
    send('page_info', {});
    if (PT === '404') {
      var rh = ''; try { rh = D.referrer ? new URL(D.referrer).host : ''; } catch (e) {}
      send('page_404', { missing_path: P.slice(0, 100), ref_host: rh });
    }

    // scroll depth 25 / 50 / 75 (GA's own scroll event only fires at 90)
    var sd = { 25: 0, 50: 0, 75: 0 }, st = 0;
    addEventListener('scroll', function () {
      if (st) return;
      st = setTimeout(function () {
        st = 0;
        try {
          var h = Math.max(D.documentElement.scrollHeight, D.body ? D.body.scrollHeight : 0), pc = (W.pageYOffset + W.innerHeight) / h * 100;
          [25, 50, 75].forEach(function (n) { if (!sd[n] && pc >= n) { sd[n] = 1; send('scroll_depth', { percent: n }); } });
        } catch (e) {}
      }, 150);
    }, { passive: true });

    // real-user speed: one web_vitals event when the page is hidden or closed
    var lcp = 0, cls = 0, inp = 0, sent = 0;
    function obs(type, fn, extra) {
      try { var o = new PerformanceObserver(function (l) { l.getEntries().forEach(fn); }); o.observe(Object.assign({ type: type, buffered: true }, extra || {})); } catch (e) {}
    }
    obs('largest-contentful-paint', function (e) { lcp = e.startTime; });
    obs('layout-shift', function (e) { if (!e.hadRecentInput) cls += e.value; });
    obs('event', function (e) { if (e.duration > inp) inp = e.duration; }, { durationThreshold: 40 });
    function vitals() {
      if (sent) return; sent = 1;
      send('web_vitals', { lcp_ms: Math.round(lcp), cls_x1000: Math.round(cls * 1000), inp_ms: Math.round(inp) }, true);
    }
    addEventListener('pagehide', vitals);
    D.addEventListener('visibilitychange', function () { if (D.visibilityState === 'hidden') vitals(); });

    // home page (branch home-1205): "From our videos" row and brand buttons, delegated so they work whenever they appear
    D.addEventListener('click', function (e) {
      try {
        var t = e.target; if (!t || !t.closest) return;
        var b = t.closest('.bb-b');
        if (b) { send('home_brand', { brand: String(b.dataset.id || '').slice(0, 60) }, true); return; }
        var a = t.closest('section.fv a[href]');
        if (a) send('home_video', { link: String(a.getAttribute('href') || '').slice(0, 100) }, true);
      } catch (x) {}
    }, true);

    // site search (assets/lookup.js boxes: menu #ghq, bar #ghd, finder #fq, 404 #lxq, category #ckq; their lists are the sibling ids below)
    var SB = { ghq: 'ghqs', ghd: 'ghds', fq: 'fsug', lxq: 'lxqs', ckq: 'ckqs' }, last = null, lastAt = 0, tm = 0;
    function box(el) { return el && el.id && SB[el.id] ? el : null; }
    function shown(el) {
      var s = D.getElementById(SB[el.id]), n = 0, none = false;
      if (s) { n = s.querySelectorAll('a[role=option]').length || s.querySelectorAll('[data-b]').length; var h = s.querySelector('.fhint'); none = !!(h && /^No match/i.test(h.textContent)); }
      return { n: none ? 0 : n, none: none };
    }
    function term(el) { return String(el.value || '').trim().toLowerCase().slice(0, 60); }
    function ok() { var n = Date.now(); if (n - lastAt < 1200) return false; lastAt = n; return true; }
    function picked(el) {
      var q = term(el); if (!q) return;
      if (ok()) send('site_search', { search_term: q, results: shown(el).n }, true);
    }
    D.addEventListener('input', function (e) {
      var el = box(e.target); if (!el) return; last = el; clearTimeout(tm);
      tm = setTimeout(function () {
        try { var q = term(el); if (q.length >= 3 && shown(el).none && ok()) send('search_none', { search_term: q }); } catch (x) {}
      }, 1200);
    }, true);
    D.addEventListener('focusin', function (e) { var el = box(e.target); if (el) last = el; }, true);
    D.addEventListener('keydown', function (e) { try { var el = box(e.target); if (el && e.key === 'Enter') picked(el); } catch (x) {} }, true);
    D.addEventListener('submit', function (e) {
      try { var el = e.target && e.target.querySelector && e.target.querySelector('input[type=search],input[id]'); el = box(el); if (el) picked(el); } catch (x) {}
    }, true);
    D.addEventListener('click', function (e) {
      try { var a = e.target && e.target.closest && e.target.closest('a[role=option]'); if (a && last && a.closest('.fsug')) picked(last); } catch (x) {}
    }, true);
  } catch (e) {}
})();
