// 12-02 Listing Checker page (/listing-check/, built by listing_data.py). Talks to the lemon-store Worker (/lc/me, /lc/read, /lc/check, /lc/buy,
// /lc/share, /lc/r, /auth/start) with the same sign-in token the checklist pages keep in localStorage (li-store-token). Every string from the
// server, the ad or a shared result is escaped (esc) before it touches the page: the AI's text is plain text, never HTML.
// v2 (12-02): paste the listing and/or add up to 3 screenshots of the same car; the car's year, model, engine, miles and price are fields the
// shopper confirms (pre-filled from pasted text by /lc/read: code only, free). Result: answer first (verdict, price, what to offer), details
// on tap. Round 2: share links (/listing-check/r/#<id>, read-only, built by the same code with cfg.mode = 'shared').
(function () {
  'use strict';
  var CFG = JSON.parse(document.getElementById('lc-cfg').textContent), API = CFG.api;
  var body = document.getElementById('lc-body'), acc = document.getElementById('lc-acc');
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); };
  var num = function (n) { return typeof n === 'number' && isFinite(n) ? n : 0; };
  var $ = function (n) { return '$' + Math.round(num(n)).toLocaleString('en-US'); };
  var mi = function (n) { return Math.round(num(n)).toLocaleString('en-US') + ' mi'; };
  var K = function (n) { n = num(n); return n >= 1000 ? Math.round(n / 1000) + 'K' : String(n); };
  var rng = function (a, b) { return a === b ? $(a) : $(a) + '–' + $(b); };
  var cap1 = function (s) { s = String(s || ''); return s.charAt(0).toUpperCase() + s.slice(1); };
  var ls = {get: function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} },
    del: function (k) { try { localStorage.removeItem(k); } catch (e) {} }};
  var TK = 'li-store-token', DRAFT = 'li-lc-draft', LEFT = 'li-lc-left', MAX = 4000, IMG_MAX = 2 * 1024 * 1024, IMG_SIDE = 1600, IMG_N = 3;
  function token() { try { var t = JSON.parse(ls.get(TK) || 'null'); return t && t.t && t.exp * 1000 > Date.now() ? t.t : null; } catch (e) { return null; } }
  function api(method, path, data) {
    var h = {}, t = token(); if (t) h.Authorization = 'Bearer ' + t; if (data !== undefined) h['Content-Type'] = 'application/json';
    return fetch(API + path, {method: method, headers: h, body: data === undefined ? undefined : JSON.stringify(data), credentials: 'omit', cache: 'no-store'})
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { if (r.status === 401 && t) ls.del(TK); j._s = r.status; return j; }); })
      .catch(function () { return {_s: 0, error: 'offline'}; });
  }
  var site = {};
  function siteJson(path) {             // our public data files (same origin): the model list and a model's engines
    if (!site[path]) site[path] = fetch(path, {credentials: 'omit'}).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
    return site[path];
  }
  var ME = null;
  function total(L) { return L ? (L.free || 0) + (L.credits || 0) : 0; }
  function leftLine(L) { if (!L) return ''; var t = total(L); return '<span class="left">' + t + ' check' + (t === 1 ? '' : 's') + ' left</span>'; }
  function setAcc() {
    acc.textContent = ME ? total(ME) + ' checks left' : 'Sign in';
    if (ME) ls.set(LEFT, String(total(ME)));               // the Listing Checker cards on other pages show this (no extra request there)
  }
  // (i) tips: one tap opens a short plain line under the row
  function tip(t) { return '<button type="button" class="i" aria-label="What this means" data-tip="' + esc(t) + '">i</button>'; }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('button.i'); if (!b) return;
    var box = b.closest('.tipbox') || b.parentNode, n = box.querySelector('.tipx');
    if (n && n.getAttribute('data-for') === b.getAttribute('data-tip')) { n.remove(); return; }
    if (n) n.remove();
    var s = document.createElement('p'); s.className = 'tipx'; s.setAttribute('data-for', b.getAttribute('data-tip')); s.textContent = b.getAttribute('data-tip');
    var at = box.querySelector('.two'); if (at) at.insertAdjacentElement('afterend', s); else box.appendChild(s);
  });

  // ---------------------------------------------------------------- signed out
  var WHAT = [['Is the price fair?', 'Our price range for that year and mileage.'], ['What to offer', 'An opening offer and a walk-away number.'],
    ['What’s due at that mileage', 'And what it costs if it wasn’t done.'], ['What to ask the seller', 'Questions about that car’s known problems.']];
  function whatList() { return '<ul class="what">' + WHAT.map(function (w, i) { return '<li><span class="n">' + (i + 1) + '</span><div><b>' + w[0] + '</b><span>' + w[1] + '</span></div></li>'; }).join('') + '</ul>'; }
  function signedOut(msg) {
    body.innerHTML = '<div class="cd">' + whatList() + '</div><div class="cd"><form id="sf" autocomplete="on"><b style="display:block;font-size:19px;margin-bottom:4px">Get 5 free listing checks</b>' +
      '<p class="note" style="margin:0 0 12px">Sign up with your email. No password, no spam.</p><input class="lc-in" name="email" type="email" required maxlength="200" placeholder="you@example.com" autocomplete="email" aria-label="Email">' +
      '<button class="btn" type="submit">Email me a sign-in link</button><p class="note">By creating an account you agree to the <a href="/terms/">Terms</a>.</p>' + (msg ? '<p class="err">' + esc(msg) + '</p>' : '') + '</form></div>';
    document.getElementById('sf').onsubmit = function (e) {
      e.preventDefault(); var em = this.email.value.trim(), b = this.querySelector('button'); b.disabled = true;
      ls.set('li-return', '/listing-check/');
      api('POST', '/auth/start', {email: em, next: null}).then(function (j) {
        if (j._s === 200 && j.sent) body.innerHTML = '<div class="cd"><b style="font-size:19px">Check your email</b><p class="note">We sent a sign-in link to ' + esc(em) + '. It works once, for 15 minutes, and brings you back here. Didn’t get it? Check spam.</p></div>';
        else signedOut(j.error === 'disposable' ? 'Please use a regular email address.' : j.error === 'email' ? 'That email doesn’t look right.' : j.error === 'busy' ? 'Too many tries. Wait a minute and try again.' : 'Something went wrong. Try again.');
      });
    };
  }

  // ---------------------------------------------------------------- the form: the listing (text and/or up to 3 screenshots) + the car's fields
  var S;
  function fresh() { return {imgs: [], text: '', f: {year: '', model: '', trim: '', miles: '', price: ''}, dirty: {}, filled: false}; }
  S = fresh();
  try { var d0 = JSON.parse(ls.get(DRAFT) || 'null'); if (d0 && typeof d0 === 'object') { S.text = String(d0.text || '').slice(0, MAX); if (d0.f) for (var k0 in S.f) if (d0.f[k0] != null) S.f[k0] = String(d0.f[k0]).slice(0, 60); } } catch (e) {}
  function saveDraft() { ls.set(DRAFT, JSON.stringify({text: S.text, f: S.f})); }
  var digits = function (v) { return String(v || '').replace(/[^0-9]/g, '').slice(0, 7); };
  var commas = function (v) { var d = digits(v); return d ? Number(d).toLocaleString('en-US') : ''; };
  // a pasted link: we never open links (Facebook needs a login; Craigslist, Autotrader and Cars.com don't allow automated fetching)
  var LINK = /\b(?:https?:\/\/|www\.)\S+|\b(?:facebook|fb|craigslist|autotrader|cars|cargurus|offerup|carvana|carmax)\.com\b/i;
  // our engine labels are long ("2.5L V6 4GR-FSE (IS 250, direct injection)"); the box gets the short name the Worker matches: "IS 250" or "2.5L V6 4GR-FSE"
  function shortEng(l) { var m = /\(([^,)]+)/.exec(l); return (m && /\d/.test(m[1]) && m[1].trim().length <= 14 ? m[1].trim() : String(l).split('(')[0].trim()).slice(0, 40); }
  // 12-02 r9 (Elijah): two steps. Step 1 = two big buttons only, "Paste listing" and "Attach screenshot". Doing either (or both) opens
  // step 2, "Verify car information": what was added (Edit goes back), the car's fields and the Check button.
  var IC_PASTE = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="2.5" width="8" height="4" rx="1.2"/><path d="M16 4.5h2a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-13a2 2 0 0 1 2-2h2"/><path d="M8.5 12h7M8.5 16h4.5"/></svg>';
  var IC_IMG = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2.5"/><circle cx="9" cy="10" r="2"/><path d="m20.5 15.5-4.5-4.5-9.5 9"/></svg>';
  var snip = function (t) { t = String(t || '').replace(/\s+/g, ' ').trim(); return t.length > 140 ? t.slice(0, 140) + '…' : t; };
  function addShots(files, msgEl, done) {   // up to 3 screenshots, each shrunk to ~1600 px (JPEG) before it leaves the phone
    files = Array.prototype.slice.call(files || [], 0, IMG_N - S.imgs.length);
    if (!files.length) return;
    var say = function (h) { if (msgEl) msgEl.innerHTML = h; };
    if (files.some(function (f) { return !/^image\/(jpeg|png|webp)$/.test(f.type); })) return say('<p class="err">Use JPG, PNG or WebP screenshots.</p>');
    say('<p class="note"><span class="ld"></span>Getting the screenshots ready…</p>');
    Promise.all(files.map(shrink)).then(function (ims) {
      ims.forEach(function (im) { if (S.imgs.length < IMG_N) S.imgs.push({type: im.type, data: im.data, url: 'data:' + im.type + ';base64,' + im.data}); });
      done();
    }).catch(function () { say('<p class="err">One screenshot didn’t load. Try another.</p>'); });
  }
  function form(note, err) {
    if (S.step !== 'car' || !(S.text.trim().length >= 25 || S.imgs.length)) return stepIn(note, err);
    return stepCar(note, err);
  }
  function toCar() { S.step = 'car'; form(); window.scrollTo(0, 0); }
  function stepIn(note, err, openText) {
    S.step = 'in';
    var has = S.text.trim().length >= 25 || S.imgs.length;
    body.innerHTML = (note || '') + '<div class="cd pk-w">' +
      '<button type="button" class="pk" id="pastebox">' + IC_PASTE + '<span><b>' + (S.text ? 'Listing text' : 'Paste listing') + '</b><small>' + (S.text ? esc(snip(S.text)) : 'Copy the ad’s text, then tap here') + '</small></span></button>' +
      '<div id="tawrap" hidden><textarea id="ad" class="lc-ta" maxlength="' + MAX + '" placeholder="Paste the ad’s text here: year, model, miles, price and the description">' + esc(S.text) + '</textarea>' +
      '<p class="note hint" id="urlhint" hidden>We can’t open links. Paste the ad’s text or attach screenshots.</p></div>' +
      '<label class="pk">' + IC_IMG + '<span><b>Attach screenshot</b><small>' + (S.imgs.length ? S.imgs.length + ' of 3 added' : 'Up to 3 of the same car') + '</small></span>' +
      '<input type="file" id="img" accept="image/jpeg,image/png,image/webp" multiple hidden' + (S.imgs.length >= IMG_N ? ' disabled' : '') + '></label>' +
      '<div class="shots" id="shots"></div><div id="shotmsg"></div>' +
      '<button class="btn" id="next" type="button"' + (has ? '' : ' hidden') + '>Next: verify the car</button>' + (err ? '<p class="err">' + esc(err) + '</p>' : '') +
      '<p class="note">' + leftLine(ME) + '</p></div>';
    var ta = document.getElementById('ad'), wrap = document.getElementById('tawrap'), hint = document.getElementById('urlhint'), next = document.getElementById('next');
    var shots = document.getElementById('shots');
    var showShots = function () {
      shots.innerHTML = S.imgs.map(function (im, i) { return '<span class="sh"><img src="' + esc(im.url) + '" alt="Screenshot ' + (i + 1) + '"><button type="button" class="x" data-rm="' + i + '" aria-label="Remove screenshot ' + (i + 1) + '">×</button></span>'; }).join('');
      Array.prototype.forEach.call(shots.querySelectorAll('[data-rm]'), function (b) { b.onclick = function () { S.imgs.splice(+b.getAttribute('data-rm'), 1); stepIn(); }; });
    };
    showShots();
    var openTA = function () { wrap.hidden = false; next.hidden = false; ta.focus(); };
    ta.oninput = function () { S.text = ta.value; hint.hidden = !LINK.test(ta.value); S.filled = false; saveDraft(); };
    // tap "Paste listing": read the clipboard (the phone asks first); nothing usable there, or text already in = the text box
    document.getElementById('pastebox').onclick = function () {
      if (S.text || !(navigator.clipboard && navigator.clipboard.readText)) return openTA();
      navigator.clipboard.readText().then(function (t) {
        t = String(t || '').slice(0, MAX);
        if (t.trim().length < 25 || (LINK.test(t) && t.replace(LINK, '').trim().length < 25)) { ta.value = t; S.text = t; hint.hidden = !LINK.test(t); saveDraft(); return openTA(); }
        S.text = t; S.filled = false; saveDraft(); toCar();
      }).catch(openTA);
    };
    document.getElementById('img').onchange = function () { var f = this.files; this.value = ''; addShots(f, document.getElementById('shotmsg'), toCar); };
    next.onclick = function () {
      if (!(S.text.trim().length >= 25 || S.imgs.length)) { openTA(); return; }
      toCar();
    };
    if (openText) openTA();
  }
  function stepCar(note, err) {
    var L = ME, none = !(L.free || L.credits) || L.paused === 'all', yNow = new Date().getFullYear() + 1, yo = '<option value="">Year</option>';
    for (var y = yNow; y >= 1990; y--) yo += '<option' + (String(y) === S.f.year ? ' selected' : '') + '>' + y + '</option>';
    var got = '<div class="got">' + (S.imgs.length ? '<div class="gth">' + S.imgs.map(function (im, i) { return '<img src="' + esc(im.url) + '" alt="Screenshot ' + (i + 1) + '">'; }).join('') + '</div>' : '') +
      (S.text.trim() ? '<p class="snip">' + esc(snip(S.text)) + '</p>' : '') +
      '<div class="gta"><button type="button" class="lnk" id="edit">Edit</button>' + (S.imgs.length < IMG_N ? '<label class="lnk">+ Screenshot<input type="file" id="img2" accept="image/jpeg,image/png,image/webp" multiple hidden></label>' : '') +
      (!S.text.trim() ? '<button type="button" class="lnk" id="addtxt">+ Paste the text</button>' : '') + '</div><div id="shotmsg"></div></div>';
    body.innerHTML = (note || '') + '<div class="cd"><button type="button" class="back" id="back">‹ Back</button>' + got +
      '<h2 class="dh" style="margin-top:18px">Verify car information</h2><p class="note" style="margin:-8px 0 14px" id="filled">' + (S.filled ? 'Filled in from the listing. Check it’s right.' : S.text.trim() ? '<span class="ld"></span>Reading the listing…' : 'Fill in what the screenshots show.') + '</p>' +
      '<div class="fg">' +
      '<label class="fl wide"><span>Make and model</span><select id="f-model" class="lc-in"><option value="">Loading…</option></select></label>' +
      '<label class="fl"><span>Year</span><select id="f-year" class="lc-in">' + yo + '</select></label>' +
      '<label class="fl"><span>Trim or engine <em>optional</em></span><input id="f-trim" class="lc-in" maxlength="60" list="engs" placeholder="e.g. IS 250, 2.4L" value="' + esc(S.f.trim) + '" autocomplete="off"><datalist id="engs"></datalist></label>' +
      '<label class="fl"><span>Miles</span><input id="f-miles" class="lc-in num" inputmode="numeric" maxlength="9" placeholder="186,000" value="' + esc(commas(S.f.miles)) + '" required></label>' +
      '<label class="fl"><span>Asking price</span><span class="pre"><i>$</i><input id="f-price" class="lc-in num" inputmode="numeric" maxlength="9" placeholder="3,500" value="' + esc(commas(S.f.price)) + '"></span></label>' +
      '</div>' +
      (none ? buyBox(L) : '<button class="btn" id="go" type="button">Check this listing</button><p class="note" id="need"></p>') + (err ? '<p class="err">' + esc(err) + '</p>' : '') +
      '<div class="lc-row"><span>' + leftLine(L) + '</span><span>Only used when we have data for the car</span></div></div>';
    var go = document.getElementById('go'), need = document.getElementById('need');
    var F = {year: document.getElementById('f-year'), model: document.getElementById('f-model'), trim: document.getElementById('f-trim'), miles: document.getElementById('f-miles'), price: document.getElementById('f-price')};
    var ready = function () {
      var miss = [];
      if (!S.f.model) miss.push('make and model'); if (!S.f.year) miss.push('year'); if (!digits(S.f.miles)) miss.push('miles');
      if (S.text.trim().length < 25 && !S.imgs.length) miss.push('the listing text or a screenshot');
      // the same limits the server checks, named here so a check never comes back with a vague error
      var mi = +digits(S.f.miles), pr = digits(S.f.price) ? +digits(S.f.price) : null;
      var fix = mi > 600000 ? 'Check the miles: we read up to 600,000.' : pr != null && (pr < 500 || pr > 500000) ? 'Check the asking price: $500 to $500,000, or leave it empty.' : '';
      if (go) { go.disabled = !!(miss.length || fix); need.textContent = miss.length ? 'Add ' + miss.join(', ') + '.' : fix; }
      return !miss.length && !fix;
    };
    // the listing text pre-fills the fields (POST /lc/read: no paid call); fields the shopper changed are never overwritten
    var readIt = function () {
      var t = S.text.trim(), el = document.getElementById('filled');
      if (t.length < 25) { if (el) el.textContent = 'Fill in what the screenshots show.'; return; }
      api('POST', '/lc/read', {text: t}).then(function (j) {
        if (!document.getElementById('f-year')) return;                  // left the step meanwhile
        if (j._s !== 200) { el.textContent = 'Fill in what the listing says.'; return; }
        var put = function (k, v) { if (v == null || v === '' || S.dirty[k]) return; S.f[k] = String(v); };
        put('year', j.year); put('model', j.model); put('miles', j.miles); put('price', j.price);
        if (j.engine && !S.dirty.trim) put('trim', shortEng(j.engine));
        S.filled = true; S.km = j.km && j.miles && S.f.miles === String(j.miles) ? j.km : null; saveDraft();
        F.year.value = S.f.year; F.miles.value = commas(S.f.miles); F.price.value = commas(S.f.price); F.trim.value = S.f.trim;
        if (F.model.options.length > 1) F.model.value = S.f.model;
        el.textContent = 'Filled in from the listing. ' + (S.km ? 'It says ' + commas(String(S.km)) + ' km, so we put ' + commas(S.f.miles) + ' miles. ' : '') + 'Check it’s right.';
        // 12-04: the check refuses these without using a check; say so before the shopper confirms anything
        if (j.region === 'non-us') el.textContent = ERR['non-us'];
        else if (j.thin && !S.imgs.length) el.textContent = ERR.thin;
        engines(); ready();
      });
    };
    Object.keys(F).forEach(function (k) {
      F[k].addEventListener(k === 'year' || k === 'model' ? 'change' : 'input', function () {
        S.dirty[k] = true; S.f[k] = k === 'miles' || k === 'price' ? digits(F[k].value) : F[k].value;
        if (k === 'miles' || k === 'price') F[k].value = commas(F[k].value);
        if (k === 'year' || k === 'model') engines();
        saveDraft(); ready();
      });
    });
    // the model list (our index rows: [id, name, brand, first year, last year, ...]) grouped by brand
    siteJson('/listing-check/d/index.json').then(function (idx) {
      if (!idx) { F.model.innerHTML = '<option value="">Couldn’t load the list</option>'; return; }
      var by = {}; idx.models.forEach(function (r) { (by[r[2]] = by[r[2]] || []).push(r); });
      var h = '<option value="">Choose…</option>';
      Object.keys(by).sort().forEach(function (b) {
        h += '<optgroup label="' + esc(b) + '">' + by[b].sort(function (a, c) { return a[1] < c[1] ? -1 : 1; }).map(function (r) { return '<option value="' + esc(r[0]) + '">' + esc(r[1]) + '</option>'; }).join('') + '</optgroup>';
      });
      F.model.innerHTML = h; F.model.value = S.f.model; engines(); ready();
    });
    function engines() {                  // the trim box suggests this generation's engines (our list)
      var dl = document.getElementById('engs'); if (!dl) return; dl.innerHTML = '';
      if (!S.f.model || !S.f.year) return;
      siteJson('/listing-check/d/' + S.f.model.replace(/[^A-Za-z0-9-]/g, '_') + '.json').then(function (M) {
        var y = +S.f.year, gs = (M && M.v2 && M.v2.gens) || {};
        Object.keys(gs).forEach(function (g) { if (gs[g].y[0] <= y && y <= gs[g].y[1]) dl.innerHTML = Object.keys(gs[g].eng).map(function (k) { return '<option value="' + esc(shortEng(gs[g].eng[k])) + '">' + esc(gs[g].eng[k]) + '</option>'; }).join(''); });
      });
    }
    var back = function () { stepIn(); window.scrollTo(0, 0); };
    document.getElementById('back').onclick = back; document.getElementById('edit').onclick = back;
    var at = document.getElementById('addtxt'); if (at) at.onclick = function () { stepIn(null, null, true); };
    var i2 = document.getElementById('img2'); if (i2) i2.onchange = function () { var f = this.files; this.value = ''; addShots(f, document.getElementById('shotmsg'), function () { stepCar(); }); };
    if (go) go.onclick = function () { if (ready()) run(); };
    wireBuy(); ready();
    if (S.text.trim() && !S.filled) readIt();
  }
  function shrink(file) {
    return new Promise(function (ok, no) {
      var url = URL.createObjectURL(file), im = new Image();
      im.onload = function () {
        URL.revokeObjectURL(url);
        var s = Math.min(1, IMG_SIDE / Math.max(im.naturalWidth, im.naturalHeight)), w = Math.max(1, Math.round(im.naturalWidth * s)), h = Math.max(1, Math.round(im.naturalHeight * s));
        var c = document.createElement('canvas'); c.width = w; c.height = h;
        var x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, w, h); x.drawImage(im, 0, 0, w, h);
        for (var q = 0.85; q >= 0.45; q -= 0.1) {
          var data = c.toDataURL('image/jpeg', q).split(',')[1];
          if (data && data.length * 3 / 4 <= IMG_MAX) return ok({type: 'image/jpeg', data: data});
        }
        no(new Error('big'));
      };
      im.onerror = function () { URL.revokeObjectURL(url); no(new Error('load')); };
      im.src = url;
    });
  }
  function buyBox(L) {
    var why = L.paused === 'all' ? 'The Listing Checker is paused for the rest of the month. Your checks are saved.' : L.paused === 'month' ? 'Free checks are paused until next month.' : L.paused === 'day' ? 'Free checks are back tomorrow.' : 'You’ve used your free checks.';
    if (L.paused === 'all') return '<p class="note" style="color:var(--ink);font-weight:600">' + why + '</p>';
    return '<p class="note" style="color:var(--ink);font-weight:600">' + why + '</p><button class="btn y" id="buy" type="button">Get 20 checks for $5</button><p class="note">One-time payment. Checks never expire.</p>';
  }
  function wireBuy() {
    var b = document.getElementById('buy'); if (!b) return;
    b.onclick = function () {
      b.disabled = true;
      api('POST', '/lc/buy').then(function (j) {
        if (j._s === 200 && j.url && /^https:\/\/checkout\.stripe\.com\//.test(j.url)) { location.href = j.url; return; }
        b.disabled = false; b.insertAdjacentHTML('afterend', '<p class="err">Checkout didn’t open. Try again in a minute.</p>');
      });
    };
  }

  var ERR = {short: 'Paste more of the listing, or add a screenshot.',
    'fields:model': 'Pick the make and model from the list.', 'fields:year': 'Pick the year from the list.', 'fields:miles': 'Check the miles: we read up to 600,000.',
    'fields:price': 'Check the asking price: $500 to $500,000, or leave it empty.', long: 'That’s too long. Paste just the listing (up to 4,000 characters).',
    fields: 'Check the year, model and miles.', image: 'A screenshot didn’t work. Use up to 3 JPG or PNG screenshots under 2 MB each.',
    busy: 'Too many checks at once. Wait a few minutes.', 'free-limit': 'Free checks are limited for now. Try again tomorrow, or get a pack of 20 for $5.', timeout: 'That took too long. Try again in a minute.', upstream: 'Something went wrong on our side. Try again in a minute.',
    format: 'Something went wrong on our side.', cut: 'Something went wrong on our side.', refused: 'We couldn’t check this listing.',
    'non-us': 'This looks like a listing from outside the US. Our prices, recalls and repair costs are US data, so we can’t check it.',
    thin: 'Paste the whole listing: the seller’s description with the price and miles. A link or one line isn’t enough.',
    offline: 'You seem to be offline.', 'not-configured': 'The Listing Checker is being set up. Try again later.', data: 'Our data didn’t load. Try again in a minute.'};
  function run() {
    var text = String(S.text || '').trim(), car = {year: +S.f.year, model: S.f.model, trim: S.f.trim.replace(/[\u200b-\u200f\u202a-\u202e\u2060\ufeff]/g, '').replace(/[\s\u00a0]+/g, ' ').trim().slice(0, 60), miles: +digits(S.f.miles), price: digits(S.f.price) ? +digits(S.f.price) : null};
    body.innerHTML = '<div class="cd"><span class="ld"></span>Checking the listing against our data… about 15 seconds.</div>';
    window.scrollTo(0, 0);
    var req = {text: text, car: car}; if (S.imgs.length) req.images = S.imgs.map(function (im) { return {type: im.type, data: im.data}; });
    api('POST', '/lc/check', req).then(function (j) {
      if (j.left) { ME.free = j.left.free; ME.credits = j.left.credits; ME.paused = j.left.paused; setAcc(); }
      if (j._s === 401) { ME = null; setAcc(); return signedOut('Your sign-in expired. Sign in again.'); }
      if (j._s === 402) return form('', j.used ? 'The Listing Checker is paused right now. A check was used for this try: email us if that’s not fair.' : '');
      if (j._s !== 200) return form('', (ERR[j.error] || ERR.upstream) + (j.used ? ' This used a check: email us if that’s not fair.' : j.error && j.error !== 'busy' && j.error !== 'short' && j.error !== 'long' ? ' Your check wasn’t used.' : ''));
      if (j.kind === 'nodata') return noData(j);
      S = fresh(); ls.del(DRAFT); result(j, false);
    });
  }
  function noData(j) {
    var r = j.read, why = j.why === 'car' ? 'Pick the make and model from the list.'
      : j.why === 'year' ? 'Add the year.'
      : 'We cover the ' + esc(r.car) + (j.range ? ' from ' + j.range[0] + ' to ' + j.range[1] : '') + '.';
    body.innerHTML = '<div class="cd"><b style="font-size:19px">No data for ' + esc(r.car ? (r.year || '') + ' ' + r.car : 'this car') + ' yet</b><p class="note" style="color:var(--ink2)">' + why + ' No check was used.</p>' +
      '<button class="btn ghost" id="again" type="button">Edit the listing</button></div>';
    document.getElementById('again').onclick = function () { form(); };
  }

  // ---------------------------------------------------------------- the result: one answer at the top, everything else one tap away
  function verdictOf(pc, r, ls) {         // the chip: from our price check (code), never the AI
    if ((pc.verdict === 'far-below' || pc.verdict === 'below') && ls && ls.score < 45) return ['mid', 'Cheap, but a risky year'];
    var v = pc.verdict;
    if (v === 'far-below' || v === 'below') return ['good', 'Good deal if it checks out'];
    if (v === 'fair-private') return ['good', 'Fair price'];
    if (v === 'fair-dealer') return r.seller === 'dealer' ? ['good', 'Fair dealer price'] : ['mid', 'Priced like a dealer'];
    if (v === 'a-bit-high') return ['mid', 'A bit high'];
    if (v === 'high') return ['bad', 'Overpriced'];
    if (v === 'no-price') return ['mid', 'No price in the listing'];
    return ['mid', 'No price data for this year'];
  }
  function priceLine(pc, p) {             // one short line from our numbers
    if (!pc.private_party || p == null) return '';
    var pl = pc.private_party[0], ph = pc.private_party[1], dh = pc.dealer[1];
    if (p < pl) return $(pl - p) + ' under our lowest private-seller price';
    if (p <= ph) return 'Inside our private-seller range';
    if (p <= dh) return 'In our dealer range, above private-seller prices';
    return $(p - dh) + ' over our highest dealer price';
  }
  function moneyBlock(r, pc, ls) {
    var v = verdictOf(pc, r, ls), p = r.price;
    var h = '<span class="chip big ' + v[0] + '">' + v[1] + '</span>' + (p != null ? '<p class="ask num">' + $(p) + '<small>asking</small></p>' : '');
    if (!pc.private_party) return '<div class="cd money">' + h + '</div>';
    var pl = pc.private_party[0], ph = pc.private_party[1], dl = pc.dealer[0], dh = pc.dealer[1];
    var lo = Math.min(pl, p != null ? p : pl) * 0.9, hi = Math.max(dh, p != null ? p : dh) * 1.08, X = function (n) { return ((n - lo) / (hi - lo) * 100).toFixed(1) + '%'; };
    h += '<div class="bar" aria-hidden="true"><div class="tr"></div><div class="pv" style="left:' + X(pl) + ';width:calc(' + X(ph) + ' - ' + X(pl) + ')"></div>' +
      '<div class="dl" style="left:' + X(dl) + ';width:calc(' + X(dh) + ' - ' + X(dl) + ')"></div>' + (p != null ? '<div class="mk" style="left:' + X(p) + '"></div>' : '') + '</div>';
    h += '<div class="leg num"><span><i style="background:#9fd7b0"></i>Private ' + rng(pl, ph) + '</span><span><i style="background:#b9c7da"></i>Dealer ' + rng(dl, dh) + '</span><em class="est">EST</em></div>';
    var pline = priceLine(pc, p);
    if (pline) h += '<p class="one">' + esc(pline) + '</p>';
    h += '<details class="info"><summary>Where these prices come from</summary><p>Our estimates for a ' + esc(r.year + ' ' + r.car) + ' with ' + esc(pc.miles_band) +
      (pc.miles_known ? '' : ' (no miles given, so this uses the typical miles for that year)') + (pc.rare_band ? ' (rare mileage for this year, so the closest band we have)' : '') +
      '. AI estimates for average condition, clean title, automatic. Not listings or an appraisal.</p></details>';
    return '<div class="cd money">' + h + '</div>';
  }
  // 12-02 r8: the offer. Already under what it's worth: no lowball (only the ad's own repairs come off); with none, no counter at all.
  function offerParts(o, ls, car) {
    if (!o) return null;
    var steps = (o.steps || []).map(function (s) {
      if (s.k === 'range') return '<li><span>Our private-seller price at ' + esc(s.band) + '</span><b class="num">' + rng(s.lo, s.hi) + '</b></li>';
      if (s.k === 'fix') return '<li><span>' + esc(s.name || 'Listed repair') + ' <small>(the ad says it needs it)</small></span><b class="num neg">−' + $(s.amt) + '</b></li>';
      if (s.k === 'fix-unpriced') return '<li class="dim"><span>' + esc(s.name || 'Other repair') + ' <small>(no estimate)</small></span><b class="num">–</b></li>';
      if (s.k === 'maint') return '<li><span>' + esc(s.name) + ' <small>(due at ' + K(s.at) + ')</small></span><b class="num neg">−' + $(s.amt) + '</b></li>';
      if (s.k === 'asis') return '<li class="tot"><span>Worth as-is</span><b class="num">' + rng(s.lo, s.hi) + '</b></li>';
      return '';
    }).join('');
    var under = o.kind === 'under' ? '<li class="tot"><span>Asking minus the repairs the ad lists</span><b class="num">' + $(o.open) + '</b></li>' : '';
    var how = '<details class="info"><summary>How we got these numbers</summary><ul class="math">' + steps + under + '</ul><p>Repair costs: the middle of our estimate (AI estimate, not a quote). Got receipts for the maintenance? Add it back.</p></details>';
    var two = function (a, b) { return '<div class="two"><div><span>Start at ' + tip('Your first offer. Let the seller come up from here.') + '</span><b class="num">' + $(a) + '</b></div>' +
      '<div><span>Pay up to ' + tip('The most this car is worth to you with these costs. Above it, walk away.') + '</span><b class="num">' + $(b) + '</b></div></div>'; };
    if (o.kind === 'project') return {val: 'Project', sub: 'Repairs ≈ its value', tone: 'bad', html: '<p class="one">The repairs cost about what the car is worth. Only buy it as a project.</p>' + how};
    if (o.kind === 'low') {
      var why = o.far ? 'That’s a lot lower than normal, and a price this low usually has a reason. Ask why it’s so cheap, check the title and get an inspection before you pay.'
        : 'No need to haggle hard. Get an inspection first; if it checks out, the asking price is fair.';
      // a low price on a low-scoring year: say why these are cheap (our score, not a guess about this car)
      if (ls && ls.score < 45) why += ' The ' + esc(car) + ' also scores ' + esc(Number(ls.score)) + ' on our Lemon Score, so cheap ones are common: they cost a lot to keep running. Budget for repairs.';
      return {val: 'Asking', sub: $(o.gap) + ' under our range', tone: o.far ? 'mid' : 'good',
        html: '<div class="lowbox"><b>Already priced low</b><p>The asking price is ' + $(o.gap) + ' under our lowest private-seller price. ' + why + '</p></div>' + how};
    }
    var say = {over: 'Priced above what it’s worth with these costs.', inside: 'Start at what it’s worth as-is.', under: 'Already under our range, so only the repairs the ad says it needs come off.', 'no-price': 'Our numbers for this car as-is.'}[o.kind] || '';
    return {val: $(o.open), sub: 'Up to ' + $(o.walk), tone: 'good', html: two(o.open, o.walk) + '<p class="one">' + esc(say) + '</p>' + how};
  }
  // compact rows: name + small tag on the left, cost on the right; the detail line is muted
  function row(name, sub, tag, c, diy) {
    return '<li><div><b>' + esc(name) + '</b>' + (tag ? '<em class="doc">' + tag + '</em>' : '') + (sub ? '<small>' + sub + '</small>' : '') + '</div>' +
      '<span class="rc">' + (c ? '<b class="num">' + rng(c.lo, c.hi) + '</b>' : '<small>No estimate</small>') + (diy ? '<a href="' + esc(diy) + '">DIY</a>' : '') + '</span></li>';
  }
  function sum(list) { var lo = 0, hi = 0, n = 0, none = 0; list.forEach(function (x) { if (x.cost) { lo += num(x.cost.lo); hi += num(x.cost.hi); n++; } else none++; }); return {lo: lo, hi: hi, n: n, none: none}; }
  function totalRow(label, list) {
    var t = sum(list);
    if (!t.n) return '';
    return '<li class="tot"><div><b>' + label + '</b>' + (t.none ? '<small>+ ' + t.none + ' with no estimate</small>' : '') + '</div><span class="rc"><b class="num">' + rng(t.lo, t.hi) + '</b></span></li>';
  }
  function upkeepParts(u, miles) {
    if (!u || !((u.done || []).length || (u.soon || []).length || u.minder)) return null;
    var done = u.done || [], soon = u.soon || [], h = '';
    // Honda/Acura oil-life minder: no fixed miles in the manual, so one plain row (never a made-up interval), then any fixed-mile jobs
    if (u.minder) h += '<ul class="items mt"><li><div><b>Follows the car’s oil-life minder</b><small>Ask for the service records</small></div><span class="rc"></span></li></ul>';
    if (done.length) h += '<p class="grp">Should already be done: buy only with receipts</p><ul class="items mt">' + done.map(function (m) { return row(m.name, 'Due at ' + K(m.last), 'Need receipt', m.cost, m.diy); }).join('') + totalRow('If none of this was done', done) + '</ul>';
    if (soon.length) h += '<p class="grp">Coming up</p><ul class="items mt">' + soon.map(function (m) { return row(m.name, m.watch ? esc(m.why) : 'Due at ' + K(m.next), '', m.cost, m.diy); }).join('') + '</ul>';
    if (u.need_engine) h += '<p class="note">Add the trim or engine to see the engine’s jobs.</p>';
    var srcs = [], seen = {};
    done.concat(soon).forEach(function (m) { (m.src || []).forEach(function (s) { if (s && !seen[s.url]) { seen[s.url] = 1; srcs.push(s); } }); });
    var iv = done.concat(soon).filter(function (m) { return m.every; }).map(function (m) { return esc(m.name) + ' every ' + K(m.every); });
    if (iv.length || srcs.length) h += '<details class="info"><summary>Intervals and sources</summary><p>' + (iv.length ? iv.join(', ') + '. ' : '') + 'From the maker’s schedule' + (u.engine ? ' for the ' + esc(u.engine) : '') +
      (u.from_year ? ' (the ' + esc(u.from_year) + ' schedule, same generation)' : '') + ': ' +
      srcs.map(function (s) { return /^https:\/\//.test(s.url) ? '<a href="' + esc(s.url) + '" rel="nofollow noopener" target="_blank">' + esc(s.title) + '</a>' : esc(s.title); }).join(', ') +
      '. Costs: AI estimate, not a quote (labor hours × $140/h + parts).</p></details>';
    var t = sum(done);
    return {title: 'Maintenance at ' + K(miles) + ' miles', val: t.n ? rng(t.lo, t.hi) : done.length ? done.length + ' due' : u.minder && !soon.length ? 'Records' : soon.length + ' soon',
      sub: done.length ? done.length + ' job' + (done.length === 1 ? '' : 's') + ' need receipts' : soon.length ? 'Nothing overdue' : 'Oil-life minder', tone: done.length ? 'mid' : 'good', html: h};
  }
  function fixesParts(fx) {
    var list = (fx || []).filter(function (f) { return f.what || f.name || f.job; });
    if (!list.length) return null;
    // the job name is ours; the ad's own words (an exact quote the server checked) only as a labeled line
    var t = sum(list);
    return {val: t.n ? rng(t.lo, t.hi) : list.length, sub: list.length + ' the ad says it needs', tone: 'bad',
      html: '<ul class="items mt">' + list.map(function (f) { return row(f.name || 'Other repair', f.what ? 'The listing says: “' + esc(f.what) + '”' : '', '', f.cost, f.diy); }).join('') + totalRow('To fix all of it', list) + '</ul>'};
  }
  function recallLead(F) {
    var by = {}, n = num(F.recall_count);
    (F.recalls || []).forEach(function (x) { var k = String(x.part || '').split(/[,&]/)[0].trim().replace(/bags$/, 'bag'); by[k] = (by[k] || 0) + 1; });
    var top = Object.keys(by).sort(function (a, b) { return by[b] - by[a]; })[0];
    if (!n) return 'None for this year';
    return top && by[top] > 1 ? by[top] + ' for the ' + top : 'Check the VIN';
  }
  function result(j, shared) {
    // 12-02 security fix: a shared page shows only code-computed fields, never AI text (the server doesn't store it either)
    var r = j.read || {}, R = shared ? {} : (j.result || {}), F = j.facts || {}, pc = j.price_check || {}, W = j.warnings || [];
    // ---- the summary: car, warnings, price, then one tile per topic (each opens its own page)
    var top = '<p class="read"><b>' + esc((r.year || '') + ' ' + (r.car || '')) + '</b>' + (r.engine ? ' · ' + esc(shortEng(r.engine)) : '') + (r.miles != null ? ' · ' + mi(r.miles) : '') + '</p>';
    var line = function (t, more) { return '<p class="wl"><span class="bang">!</span><span>' + t + '</span></p>' + (more || ''); };
    if (W.indexOf('other_cars') >= 0) top += line('Your screenshots show more than one car. We checked the ' + esc((r.year || '') + ' ' + (r.car || '')) + ' only. Each car is its own check.',
      shared ? '' : '<button class="btn ghost sm" id="other" type="button">Check the other car</button>');
    if (W.indexOf('mismatch') >= 0) top += line('The listing looks like a different car than the one picked. Check the year and model.');
    if (W.indexOf('instructions') >= 0) top += line('This listing has text aimed at AI tools. We ignored it.');
    if (W.indexOf('links') >= 0) top += line('This listing points buyers to its own website or contact details. Don’t use them.');
    top += moneyBlock(r, pc, F.lemon_score);
    var T = [], add = function (id, label, p) { if (p) T.push({id: id, label: label, title: p.title || label, val: p.val, sub: p.sub, tone: p.tone || '', html: p.html}); };
    add('offer', 'What to offer', offerParts(j.offer, F.lemon_score, (r.year || '') + ' ' + (r.car || '')));
    add('fix', 'Repairs it needs', fixesParts(j.fixes));
    add('due', 'Maintenance', upkeepParts(j.upkeep, r.miles));
    // the ad's own words appear only inside a labeled quote box, as escaped text
    var quote = function (q) { return q ? '<div class="lq"><small>The listing says</small><p>“' + esc(q) + '”</p></div>' : ''; };
    if ((R.flags || []).length) add('flags', 'Red flags', {val: R.flags.length, sub: R.flags[0].title, tone: 'bad', html: '<ul class="items flag">' + R.flags.map(function (p) {
      return '<li><b>' + esc(p.title) + '</b><span>' + esc(p.why) + '</span>' + (p.ask ? '<span class="ask">' + esc(p.ask) + '</span>' : '') + quote(p.quote) + '</li>'; }).join('') + '</ul>'});
    if ((R.questions || []).length) add('ask', 'Ask the seller', {val: R.questions.length, sub: 'questions', html: '<ol class="qs">' + R.questions.map(function (q) { return '<li>' + esc(q) + '</li>'; }).join('') + '</ol>'});
    var rl = (F.recalls || []).map(function (x) { return '<li><b>' + esc(cap1(x.part)) + '</b><span>' + esc(x.year_issued) + ' · NHTSA ' + esc(x.id) + '</span></li>'; }).join('');
    add('recalls', 'Recalls', {val: num(F.recall_count), sub: recallLead(F), tone: num(F.recall_count) ? 'mid' : 'good', html: (R.recalls ? '<p class="say sm" style="margin-top:0">' + esc(R.recalls) + '</p>' : '') +
      (rl ? '<ul class="items">' + rl + '</ul>' : '') + '<p class="note">Recall repairs are free at any dealer. <a href="/vin/">Check the VIN</a></p>'});
    // 12-02 structural switch: every line here is written by our code from the flag bank and our facts (the AI only picks ids)
    var whyTxt = (R.why || []).length ? '<p class="say">' + esc(R.why[0]) + '</p>' + (R.why.length > 1 ? '<ul class="whyl">' + R.why.slice(1).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '') : '';
    // the Lemon Score rates the model year (reliability, safety, cost to own, owners), never this ad's price: say so on the tile and the page
    if (F.lemon_score) { var s = F.lemon_score.score; add('why', 'Lemon Score', {title: 'Lemon Score and our read', val: s, sub: 'The ' + (r.year || '') + ' model, not this price', tone: s >= 56 ? 'good' : s >= 45 ? 'mid' : 'bad',
      html: '<p class="say" style="margin-top:0"><b>' + esc(s) + '</b> <span class="chip big ' + (s >= 56 ? 'good' : s >= 45 ? 'mid' : 'bad') + '">' + esc(F.lemon_score.band) + '</span></p>' +
        '<p class="note">The Lemon Score rates every ' + esc((r.year || '') + ' ' + (r.car || '')) + ': reliability, safety, cost to own and owner reviews. It doesn’t look at this listing or its price.' +
        (r.year_page ? ' <a href="' + esc(r.year_page) + '">See the full score</a>' : '') + '</p>' + whyTxt}); }
    else if (whyTxt) add('why', 'Our read', {val: 'Why', sub: 'Tap to read', html: whyTxt});
    var tiles = '<div class="tiles">' + T.map(function (t, i) {
      return '<button type="button" class="tile ' + t.tone + '" data-t="' + i + '"><span class="tl">' + esc(t.label) + '</span><b class="tv num">' + esc(t.val) + '</b><span class="ts">' + esc(t.sub || '') + '</span></button>'; }).join('') + '</div>';
    // 12-04 parts this car will need soon: EPN-tagged eBay searches the Worker built from our data (never on a shared page or a refused check);
    // the commission line sits right above the block, and only eBay search links are ever shown
    var PI = shared || !j.parts ? [] : (j.parts.items || []).filter(function (x) { return /^https:\/\/www\.ebay\.com\/sch\/i\.html\?[^"<>\s]*$/.test(String(x.url || '')); }).slice(0, 5);
    var parts = PI.length ? '<div class="lcp"><p class="note lcp-d">' + esc(j.parts.note) + '</p><p class="lcp-h">Parts this car will need soon</p><ul class="items lcp-l">' + PI.map(function (x) {
      return '<li><a href="' + esc(x.url) + '" rel="sponsored nofollow noopener" target="_blank" data-part="' + esc(x.key) + '"><span><b>' + esc(x.label) + '</b><small>' + esc(x.why) + '</small></span><span class="lcp-go">Search eBay ›</span></a></li>'; }).join('') +
      '</ul>' + (j.parts.fit ? '<p class="note">' + esc(j.parts.fit) + '</p>' : '') + '</div>' : '';
    var foot = parts;
    if (shared) foot += '<p class="say sm">Run your own check to see the full write-up: red flags and what to ask the seller.</p><div class="row2"><a class="btn" href="/listing-check/">Listing Checker</a></div>';
    else foot += '<div class="row2">' + (j.rid ? '<button class="btn ghost" id="share" type="button">Share</button>' : '') + '<button class="btn" id="again" type="button">Check another listing</button></div><p class="note" id="shmsg"></p>';
    var go = [];
    if (r.year_page) go.push('<a class="btn ghost" href="' + esc(r.year_page) + '">' + esc(r.year + ' ' + r.car) + '</a>');
    if (r.checklist) go.push('<a class="btn ghost" href="' + esc(r.checklist) + '">Inspection checklist</a>');
    if (go.length) foot += '<div class="row2">' + go.join('') + '</div>';
    foot += '<p class="note">' + (shared ? 'Worked out by code from our data for this model year, not an inspection of this car. A shared link holds no listing text, screenshots or AI write-up.'
      : 'AI read the listing and picked which of our warning signs and questions fit. Every sentence is ours, from our data for this model year; quotes from the listing are marked. Not an inspection of this car.') + '</p>';
    if (!shared) foot += '<p class="note">' + leftLine(ME) + '</p>';
    var hero = function (on) { var e = document.querySelector('.lc-hero'); if (e) e.hidden = !on; };
    var summary = function (toTiles) {
      hero(true); body.innerHTML = top + tiles + foot;
      Array.prototype.forEach.call(body.querySelectorAll('.tile'), function (b) { b.onclick = function () { detail(+b.getAttribute('data-t')); }; });
      if (toTiles) { var g = body.querySelector('.tiles'); if (g) window.scrollTo(0, g.getBoundingClientRect().top + window.scrollY - 70); }
      if (!shared) wire();
    };
    var detail = function (i) {
      var t = T[i], back = '<button type="button" class="back">‹ Summary</button>'; hero(false);
      body.innerHTML = '<div class="dv">' + back + '<p class="read"><b>' + esc((r.year || '') + ' ' + (r.car || '')) + '</b>' + (r.miles != null ? ' · ' + mi(r.miles) : '') + '</p><h2 class="dh">' + esc(t.title) + '</h2>' +
        '<div class="tipbox">' + t.html + '</div>' + (T[i + 1] ? '<button type="button" class="btn ghost nx">Next: ' + esc(T[i + 1].label) + '</button>' : '') + '<button type="button" class="btn ghost back2">Back to the summary</button></div>';
      window.scrollTo(0, 0);
      Array.prototype.forEach.call(body.querySelectorAll('.back,.back2'), function (b) { b.onclick = function () { summary(true); }; });
      var nx = body.querySelector('.nx'); if (nx) nx.onclick = function () { detail(i + 1); };
    };
    var wire = function () {
      var again = function () { S = fresh(); ls.del(DRAFT); form(); window.scrollTo(0, 0); };
      document.getElementById('again').onclick = again;
      var oc = document.getElementById('other'); if (oc) oc.onclick = again;
      var sb = document.getElementById('share');
      if (sb) sb.onclick = function () {
        sb.disabled = true;
        api('POST', '/lc/share', {rid: j.rid}).then(function (k) {
          var msg = document.getElementById('shmsg');
          if (k._s !== 200 || typeof k.url !== 'string' || !/^https?:\/\/[A-Za-z0-9.:-]+\/listing-check\/r\/#[A-Za-z0-9_-]{16}$/.test(k.url)) { sb.disabled = false; msg.textContent = 'Couldn’t make a link. Try again in a minute.'; return; }
          var done = function () { msg.textContent = 'Link copied. It works for 90 days and has no listing text or screenshots.'; sb.disabled = false; };
          if (navigator.share) navigator.share({title: 'Listing Checker: ' + (r.year || '') + ' ' + (r.car || ''), url: k.url}).then(done, done);
          else if (navigator.clipboard) navigator.clipboard.writeText(k.url).then(done, function () { msg.textContent = k.url; sb.disabled = false; });
          else { msg.textContent = k.url; sb.disabled = false; }
        });
      };
    };
    summary(false);
  }

  // ---------------------------------------------------------------- start
  function sharedPage() {
    var id = (location.hash || '').slice(1), gone = function (t) { body.innerHTML = '<div class="cd"><b style="font-size:19px">' + t + '</b><p class="note">Shared results last 90 days.</p><a class="btn" href="/listing-check/">Check a listing</a></div>'; };
    if (!/^[A-Za-z0-9_-]{16}$/.test(id)) return gone('This link doesn’t work.');
    api('GET', '/lc/r?id=' + encodeURIComponent(id)).then(function (j) {
      if (j._s !== 200 || !j.shared || typeof j.shared !== 'object') return gone('This shared result has expired.');
      result(j.shared, true);
    });
  }
  function entry() {
    var hand = null; try { hand = JSON.parse(sessionStorage.getItem('li-lc-shots') || 'null'); sessionStorage.removeItem('li-lc-shots'); } catch (e) {}
    var goCar = false; try { goCar = sessionStorage.getItem('li-lc-go') === 'car'; sessionStorage.removeItem('li-lc-go'); } catch (e) {}
    if (Array.isArray(hand) && hand.length) {
      S.imgs = hand.slice(0, IMG_N).filter(function (im) { return im && im.type === 'image/jpeg' && typeof im.data === 'string' && /^[A-Za-z0-9+/=]+$/.test(im.data) && im.data.length * 3 / 4 <= IMG_MAX; })
        .map(function (im) { return {type: im.type, data: im.data, url: 'data:image/jpeg;base64,' + im.data}; });
      goCar = goCar || S.imgs.length > 0;
    }
    if (goCar && (S.text.trim().length >= 25 || S.imgs.length)) { S.step = 'car'; return form(); }
    if (location.hash === '#paste') { history.replaceState(null, '', location.pathname); return stepIn(null, null, true); }
    form();
  }
  function start() {
    if (CFG.mode === 'shared') return sharedPage();
    if (!token()) { ME = null; setAcc(); return signedOut(); }
    api('GET', '/lc/me').then(function (j) {
      if (j._s !== 200) { ME = null; setAcc(); return j._s === 401 ? signedOut() : (body.innerHTML = '<div class="cd"><p class="err">' + esc(ERR[j.error] || 'Couldn’t load. Try again in a minute.') + '</p></div>'); }
      if (j.rotate) ls.set(TK, JSON.stringify({t: j.rotate.token, exp: j.rotate.exp}));
      ME = j; setAcc();
      var paid = /[?&]paid=1/.test(location.search);
      if (paid) { history.replaceState(null, '', location.pathname); return waitPaid(0, j.credits); }
      entry();
    });
  }
  function waitPaid(n, before) {
    form('<p class="paid">Payment received. Adding your 20 checks…</p>');
    if (n > 10) return form('<p class="paid">Payment received. Your checks can take a minute to show; refresh in a moment.</p>');
    setTimeout(function () {
      api('GET', '/lc/me').then(function (j) {
        if (j._s === 200) { ME = j; setAcc(); if (j.credits > 0 && j.credits >= (before || 0)) return form('<p class="paid">Thanks! ' + j.credits + ' paid checks are ready.</p>'); }
        waitPaid(n + 1, before);
      });
    }, 2000);
  }
  start();
})();
