// 12-02 Listing Check page (/listing-check/, built by listing_data.py). Talks to the lemon-store Worker (/lc/me, /lc/check, /lc/buy,
// /auth/start) with the same sign-in token the checklist pages keep in localStorage (li-store-token). Every string from the server or the
// ad is escaped (esc) before it touches the page: the AI's text is plain text, never HTML.
(function () {
  'use strict';
  var CFG = JSON.parse(document.getElementById('lc-cfg').textContent), API = CFG.api;
  var body = document.getElementById('lc-body'), acc = document.getElementById('lc-acc');
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); };
  var $ = function (n) { return '$' + Math.round(n).toLocaleString('en-US'); };
  var mi = function (n) { return Math.round(n).toLocaleString('en-US') + ' mi'; };
  var ls = {get: function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} },
    del: function (k) { try { localStorage.removeItem(k); } catch (e) {} }};
  var TK = 'li-store-token', DRAFT = 'li-lc-draft', MAX = 4000;
  function token() { try { var t = JSON.parse(ls.get(TK) || 'null'); return t && t.t && t.exp * 1000 > Date.now() ? t.t : null; } catch (e) { return null; } }
  function api(method, path, data) {
    var h = {}, t = token(); if (t) h.Authorization = 'Bearer ' + t; if (data !== undefined) h['Content-Type'] = 'application/json';
    return fetch(API + path, {method: method, headers: h, body: data === undefined ? undefined : JSON.stringify(data), credentials: 'omit', cache: 'no-store'})
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { if (r.status === 401 && t) ls.del(TK); j._s = r.status; return j; }); })
      .catch(function () { return {_s: 0, error: 'offline'}; });
  }
  var ME = null;
  function leftLine(L) {
    if (!L) return '';
    var t = (L.free || 0) + (L.credits || 0);
    return '<span class="left">' + t + ' check' + (t === 1 ? '' : 's') + ' left</span>' + (L.free && L.credits ? ' <span>(' + L.free + ' free)</span>' : '');
  }
  function setAcc() { acc.textContent = ME ? ((ME.free || 0) + (ME.credits || 0)) + ' checks left' : 'Sign in'; }

  // ---------------------------------------------------------------- screens
  var WHAT = [['Is the price fair?', 'Compared with our price ranges for that year and mileage.'], ['What breaks at this mileage', 'The parts owners report failing, and what the fix costs.'],
    ['Recalls', 'Every recall for that model year.'], ['What to ask the seller', 'Questions about that car’s known problems, plus red flags in the ad.']];
  function whatList() { return '<ul class="what">' + WHAT.map(function (w, i) { return '<li><span class="n">' + (i + 1) + '</span><div><b>' + w[0] + '</b><span>' + w[1] + '</span></div></li>'; }).join('') + '</ul>'; }

  function signedOut(msg) {
    body.innerHTML = '<div class="cd">' + whatList() + '</div><div class="cd"><form id="sf" autocomplete="on"><b style="display:block;font-size:19px;margin-bottom:4px">Sign up free to run 5 checks</b>' +
      '<p class="note" style="margin:0 0 12px">We email you a sign-in link. No password, no spam.</p><input class="lc-in" name="email" type="email" required maxlength="200" placeholder="you@example.com" autocomplete="email" aria-label="Email">' +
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

  function form(note, err) {
    var L = ME, none = !(L.free || L.credits) || L.paused === 'all';
    var draft = ls.get(DRAFT) || '';
    body.innerHTML = (note || '') + '<div class="cd"><label for="ad" style="display:block;font-weight:700;margin-bottom:8px">Paste the whole ad</label>' +
      '<textarea id="ad" class="lc-ta" maxlength="' + MAX + '" placeholder="2016 Honda Accord EX, 98,000 miles, $13,500. One owner, runs great…">' + esc(draft) + '</textarea>' +
      '<p class="note keep">We keep the year, miles and price (never names, phone numbers or VINs) to improve price estimates. <a href="/privacy/#listing-checks">Privacy</a></p>' +
      '<div class="lc-row"><span>' + leftLine(L) + '</span><span id="cnt" class="num"></span></div>' +
      (none ? buyBox(L) : '<button class="btn" id="go" type="button">Check this ad</button>') + (err ? '<p class="err">' + esc(err) + '</p>' : '') + '</div>' +
      (none ? '' : '<p class="note">Include the year, make, model, miles and price. A check is only used when we have data for the car.</p>');
    var ta = document.getElementById('ad'), cnt = document.getElementById('cnt');
    var upd = function () { cnt.textContent = ta.value.length > MAX - 500 ? ta.value.length + ' / ' + MAX : ''; ls.set(DRAFT, ta.value); };
    ta.oninput = upd; upd();
    var go = document.getElementById('go'); if (go) go.onclick = function () { run(ta.value); };
    wireBuy();
  }
  function buyBox(L) {
    var why = L.paused === 'all' ? 'Listing Check is paused for the rest of the month. Your checks are saved.' : L.paused === 'month' ? 'Free checks are paused until next month.' : L.paused === 'day' ? 'Free checks are back tomorrow.' : 'You’ve used your free checks.';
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

  var ERR = {short: 'Paste more of the ad: the year, make, model, miles and price.', long: 'That’s too long. Paste just the ad (up to 4,000 characters).',
    busy: 'Too many checks at once. Wait a few minutes.', 'free-limit': 'Free checks are limited for now. Try again tomorrow, or get a pack of 20 for $5.', timeout: 'That took too long. Try again in a minute.', upstream: 'Something went wrong on our side. Try again in a minute.',
    format: 'Something went wrong on our side.', cut: 'Something went wrong on our side.', refused: 'We couldn’t check this ad.',
    offline: 'You seem to be offline.', 'not-configured': 'Listing Check is being set up. Try again later.', data: 'Our data didn’t load. Try again in a minute.'};
  function run(text) {
    text = String(text || '').trim();
    body.innerHTML = '<div class="cd"><span class="ld"></span>Checking the ad against our data… about 15 seconds.</div>';
    window.scrollTo(0, 0);
    api('POST', '/lc/check', {text: text}).then(function (j) {
      if (j.left) { ME.free = j.left.free; ME.credits = j.left.credits; ME.paused = j.left.paused; setAcc(); }
      if (j._s === 401) { ME = null; setAcc(); return signedOut('Your sign-in expired. Sign in again.'); }
      if (j._s === 402) return form('', j.used ? 'Listing Check is paused right now. A check was used for this try: email us if that’s not fair.' : '');
      if (j._s !== 200) return form('', (ERR[j.error] || ERR.upstream) + (j.used ? ' This used a check: email us if that’s not fair.' : j.error && j.error !== 'busy' && j.error !== 'short' && j.error !== 'long' ? ' Your check wasn’t used.' : ''));
      if (j.kind === 'nodata') return noData(j);
      ls.del(DRAFT); result(j);
    });
  }

  function readLine(r) {
    var bits = [r.car ? '<b>' + esc((r.year || '') + ' ' + r.car) + '</b>' : '<b>No car found</b>'];
    if (r.miles != null) bits.push(mi(r.miles)); if (r.price != null) bits.push($(r.price)); if (r.seller) bits.push(r.seller === 'dealer' ? 'dealer' : 'private seller');
    return '<p class="read">We read: ' + bits.join(' · ') + '</p>';
  }
  function noData(j) {
    var r = j.read, why = j.why === 'car' ? 'We couldn’t match this ad to a car we cover. Make sure it has the year, make and model.'
      : j.why === 'year' ? 'We found the ' + esc(r.car) + ' but no model year. Add the year to the ad.'
      : 'We don’t have data for the ' + esc((r.year || '') + ' ' + r.car) + (j.range ? ' (we cover ' + j.range[0] + '–' + j.range[1] + ')' : '') + '.';
    body.innerHTML = readLine(r) + '<div class="cd"><b style="font-size:19px">We don’t have data for this car yet</b><p class="note" style="color:var(--ink2)">' + why + ' No check was used.</p>' +
      '<button class="btn ghost" id="again" type="button">Edit the ad</button></div>';
    document.getElementById('again').onclick = function () { form(); };
  }

  var VERD = {'far-below': ['bad', 'Far below our price range'], below: ['mid', 'Below our price range'], 'fair-private': ['good', 'Fair price'], 'fair-dealer': ['good', 'Fair dealer price'],
    'a-bit-high': ['mid', 'A bit high'], high: ['bad', 'Priced high'], 'no-price': ['mid', 'No price in the ad'], 'no-data': ['mid', 'No price data for this year']};
  // 12-02: asking prices in other ads people checked for this car and mileage band (the Worker sends them only at 10+ ads). Asking, not sold.
  function asksLine(a, r) {
    if (!a || !(a.n >= 10)) return '';
    var h = '<div class="asks"><p class="num">Asking prices in ' + esc(a.n) + ' ads people checked (' + esc(a.band) + '): ' + $(a.q1) + '–' + $(a.q3) + ' for the middle half, ' + $(a.median) + ' typical. Asking prices, not what the cars sold for.</p>';
    if (a.pct != null && r.price != null) {
      var p = Math.round(a.pct);
      h += '<p class="cmp">' + (Math.abs(p) < 2 ? 'This ask is about the same as other ads we’ve seen for this car and mileage.' : 'This ask is ' + Math.abs(p) + '% ' + (p > 0 ? 'above' : 'below') + ' other ads we’ve seen for this car and mileage.') + '</p>';
    }
    return h + '</div>';
  }
  function moneyBlock(r, pc, a) {
    var v = pc.verdict === 'fair-dealer' && r.seller !== 'dealer' ? ['mid', 'Priced like a dealer'] : VERD[pc.verdict] || VERD['no-data'];   // a private seller asking dealer money
    var head = '<p class="vw ' + v[0] + '">' + v[1] + '</p>' + (r.price != null ? '<p class="ask num">' + $(r.price) + '<small>asking</small></p>' : '');
    if (!pc.private_party) return '<div class="cd money">' + head + asksLine(a, r) + '</div>';
    var pl = pc.private_party[0], ph = pc.private_party[1], dl = pc.dealer[0], dh = pc.dealer[1], p = r.price;
    var lo = Math.min(pl, p != null ? p : pl) * 0.9, hi = Math.max(dh, p != null ? p : dh) * 1.08, X = function (n) { return ((n - lo) / (hi - lo) * 100).toFixed(1) + '%'; };
    var bar = '<div class="bar" aria-hidden="true"><div class="tr"></div><div class="pv" style="left:' + X(pl) + ';width:calc(' + X(ph) + ' - ' + X(pl) + ')"></div>' +
      '<div class="dl" style="left:' + X(dl) + ';width:calc(' + X(dh) + ' - ' + X(dl) + ')"></div>' + (p != null ? '<div class="mk" style="left:' + X(p) + '"></div>' : '') + '</div>';
    var leg = '<div class="leg num"><span><i style="background:#9fd7b0"></i>Private seller ' + $(pl) + '–' + $(ph) + '<em class="est">EST</em></span><span><i style="background:#b9c7da"></i>Dealer ' + $(dl) + '–' + $(dh) + '<em class="est">EST</em></span></div>';
    var info = '<details class="info"><summary>Where these prices come from</summary><p>Lemon Index estimates for a ' + esc(r.year + ' ' + r.car) + ' with ' + esc(pc.miles_band) +
      (pc.miles_known ? '' : ' (the ad had no miles, so this uses the typical miles for that year)') + (pc.rare_band ? ' (that mileage is rare for this year, so this is the closest band we have)' : '') +
      '. AI estimates for average condition, clean title, automatic: not listings or an appraisal. Check local listings and get an inspection.</p></details>';
    return '<div class="cd money">' + head + bar + leg + asksLine(a, r) + info + '</div>';
  }
  function sec(title, count, inner, open) {
    return '<details class="sec"' + (open ? ' open' : '') + '><summary>' + esc(title) + (count != null ? '<span class="c">' + esc(count) + '</span>' : '') + '</summary><div class="in">' + inner + '</div></details>';
  }
  function result(j) {
    var r = j.read, R = j.result, F = j.facts || {}, pc = j.price_check || {};
    var lsB = F.lemon_score ? '<div class="ls"><span>Lemon Score</span><b class="num">' + esc(F.lemon_score.score) + '</b><span class="chip ' + (F.lemon_score.score >= 56 ? 'good' : F.lemon_score.score >= 45 ? 'mid' : 'bad') + '">' + esc(F.lemon_score.band) + '</span></div>' : '';
    var W = {instructions: 'This ad has text aimed at AI tools. We ignored it. Treat the ad with care.', numbers: 'We left out a few numbers we couldn’t check against our data.'};
    var warn = (j.warnings || []).filter(function (w) { return W[w]; }).map(function (w) { return '<p class="note warn">' + W[w] + '</p>'; }).join('');
    var h = readLine(r) + warn + moneyBlock(r, pc, j.asks) + '<div class="cd">' + lsB + '<p class="say" style="margin-top:0;font-weight:600">' + esc(R.verdict) + '</p>' + (R.price ? '<p class="say" style="color:var(--ink2);font-size:16px">' + esc(R.price) + '</p>' : '') + '</div>';
    if (R.problems && R.problems.length) h += sec('What breaks around this mileage', null, '<ul class="items">' + R.problems.map(function (p) { return '<li><b>' + esc(p.part) + '</b><span>' + esc(p.why) + '</span></li>'; }).join('') + '</ul>', true);
    if (R.red_flags && R.red_flags.length) h += sec('Red flags in the ad', R.red_flags.length, '<ul class="items flag">' + R.red_flags.map(function (p) { return '<li><b>' + esc(p.flag) + '</b><span>' + esc(p.why) + '</span></li>'; }).join('') + '</ul>', true);
    if (R.questions && R.questions.length) h += sec('Ask the seller', R.questions.length, '<ol class="qs">' + R.questions.map(function (q) { return '<li>' + esc(q) + '</li>'; }).join('') + '</ol>');
    var rl = (F.recalls || []).map(function (x) { return '<li><b>' + esc(x.part.charAt(0).toUpperCase() + x.part.slice(1)) + '</b><span>Issued ' + esc(x.year_issued) + ' · NHTSA ' + esc(x.id) + '</span></li>'; }).join('');
    h += sec('Recalls', F.recall_count != null ? F.recall_count : null, '<p style="margin:0 0 8px">' + esc(R.recalls) + '</p>' + (rl ? '<ul class="items">' + rl + '</ul>' : '') + '<p class="note">Recall repairs are free at any dealer. Check this car’s VIN at <a href="/vin/">our VIN check</a>.</p>');
    var go = [];
    if (r.year_page) go.push('<a class="btn ghost" href="' + esc(r.year_page) + '">' + esc(r.year + ' ' + r.car) + ' page</a>');
    if (r.checklist) go.push('<a class="btn ghost" href="' + esc(r.checklist) + '">Before-you-buy checklist</a>');
    if (go.length) h += '<div class="go">' + go.join('') + '</div>';
    h += '<p class="note">Written by AI from our data for this model year, not an inspection of this car. Have it inspected before you buy.</p>';
    h += '<div class="lc-row" style="margin-top:18px"><span>' + leftLine(ME) + '</span></div><button class="btn" id="again" type="button">Check another ad</button>';
    body.innerHTML = h;
    document.getElementById('again').onclick = function () { form(); window.scrollTo(0, 0); };
  }

  // ---------------------------------------------------------------- start
  function start() {
    if (!token()) { ME = null; setAcc(); return signedOut(); }
    api('GET', '/lc/me').then(function (j) {
      if (j._s !== 200) { ME = null; setAcc(); return j._s === 401 ? signedOut() : (body.innerHTML = '<div class="cd"><p class="err">' + esc(ERR[j.error] || 'Couldn’t load. Try again in a minute.') + '</p></div>'); }
      if (j.rotate) ls.set(TK, JSON.stringify({t: j.rotate.token, exp: j.rotate.exp}));
      ME = j; setAcc();
      var paid = /[?&]paid=1/.test(location.search);
      if (paid) { history.replaceState(null, '', location.pathname); return waitPaid(0, j.credits); }
      form();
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
