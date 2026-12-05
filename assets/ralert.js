// Recall alert signup (11-14, growth plan 4a: "Get an email if your car gets a recall"). Talks to the lemon-alerts Worker.
// Mounts every [data-ra] box: year pages {y, n, f, l}, model pages {m, f, ys: {year: names}, y0}, the VIN page {y, n, f, l} (vin.js adds it
// after a lookup and calls LXRA.scan()). n = the NHTSA make/model names the site's recall list uses. Never sends a VIN.
// Also runs the /alerts/ page: #c=<token> confirms (one tap on a button), #u=<token> unsubscribes (one click, deletes the address).
// Turnstile loads only once someone starts typing; the Worker checks it when its TURNSTILE_SECRET is set.
(() => {
  const T = (s, a) => { const L = window.LI18N, r = (L && L.es && L.tbl[s]) || s; return a ? r.replace(/\{(\d)\}/g, (_, i) => a[i]) : r; };   // 12-04 Spanish: i18n_js.js loads only on /es/ pages; English falls through unchanged
  const API = 'https://lemon-alerts.elift08.workers.dev', TS = '0x4AAAAAAFyhvovKDo2j0cLa';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const post = (path, body) => fetch(API + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
    .then(async r => ({ status: r.status, j: await r.json().catch(() => ({})) }));
  let n = 0, tsLoad = null;
  const loadTS = () => tsLoad || (tsLoad = new Promise(res => {
    window.lxraTS = () => res(window.turnstile);
    const s = document.createElement('script'); s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=lxraTS'; s.async = true;
    s.onerror = () => res(null); document.head.appendChild(s);
  }));

  const ERR = { email: T('That email doesn&#39;t look right.'), max: T('That email already has alerts for 5 cars, the most we allow.'), human: T('Please finish the quick human check above, then tap Email me again.'),
    car: T('We couldn&#39;t match this car in NHTSA&#39;s list, so we can&#39;t watch it yet.'), busy: T('We&#39;ve hit today&#39;s email limit. Please try again tomorrow.') };
  const FINE = '<p class="rla-fine">' + T('Free. We check NHTSA&#39;s recall list every week and email you only when a new recall is added. You confirm by email first; every email has a one-tap unsubscribe. ') + '<a href="/privacy/#recall-alerts">' + T('Privacy') + '</a></p>';
  const and = a => a.length < 2 ? (a[0] || '') : a.slice(0, -1).join(', ') + T(' and ') + a[a.length - 1];
  // Turnstile for one form: loads when someone first focuses it; get() waits up to 6 s for the token (the Worker decides when it's off)
  function human(f, box) {
    let tok = '', wid = null, ts = null;
    f.addEventListener('focusin', () => {
      if (ts !== null) return; ts = false;
      loadTS().then(T => { if (!T) return; ts = T; try { wid = T.render(box, { sitekey: TS, appearance: 'interaction-only', size: 'flexible', callback: t => { tok = t; }, 'expired-callback': () => { tok = ''; }, 'error-callback': () => { tok = ''; } }); } catch (e) { /* the Worker decides */ } });
    });
    return { get: async () => { for (let i = 0; i < 30 && ts && !tok; i++) await new Promise(r => setTimeout(r, 200)); return tok; },
      reset: () => { if (ts && wid !== null) { try { ts.reset(wid); } catch (x) { /* ignore */ } tok = ''; } } };
  }

  // 11-15 growth 4d: several cars in one signup (the /saved/ "My cars" page). <div data-ra='{"multi":1}'>, then LXRA.cars(el, list) with
  // list = [{k key, l name, y year, n NHTSA names, f page id} | {k, l, ys: [years], n, f} (pick a year) | {k, l, x: 1} (not covered)].
  // Up to 5 ticked (the Worker's limit per address); one request, one confirm email for all of them.
  const MAXC = 5;
  function mountMulti(el) {
    const id = 'rla' + (++n);
    el.innerHTML = `<form class="rla-f rla-mf" novalidate aria-labelledby="${id}h"><div class="rla-ic" aria-hidden="true"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/></svg></div>
<div class="rla-b"><p class="rla-h" id="${id}h">${T('Get an email if one of your saved cars gets a new recall.')}</p>
<div class="rla-in"><fieldset class="rla-cs"><legend class="vh">${T('Cars to watch (up to {0})', [MAXC])}</legend><div class="rla-cl"></div><p class="rla-nc" hidden></p></fieldset>
<div class="rla-row"><label class="vh" for="${id}e">${T('Your email')}</label><input id="${id}e" class="rla-e" type="email" name="email" maxlength="200" autocomplete="email" inputmode="email" placeholder="${T('Your email')}" required>
<button class="rla-go" type="submit">${T('Email me')}</button></div>
<div class="rla-hpw" aria-hidden="true"><label for="${id}w">${T('Leave this empty')}</label><input id="${id}w" class="rla-hp" name="website" tabindex="-1" autocomplete="off"></div><div class="rla-ts"></div>${FINE}</div>
<p class="rla-st" role="status" aria-live="polite" tabindex="-1"></p></div></form>`;
    const f = el.querySelector('form'), em = f.querySelector('.rla-e'), btn = f.querySelector('.rla-go'), st = f.querySelector('.rla-st'), cl = f.querySelector('.rla-cl'), nc = f.querySelector('.rla-nc');
    const say = (t, bad) => { st.innerHTML = t; st.classList.toggle('bad', !!bad); };
    const H = human(f, f.querySelector('.rla-ts'));
    let L = [], tick = null;
    const yr = {};
    el.lxraCars = list => {
      L = list || [];
      const ok = L.filter(c => !c.x);
      if (tick === null) tick = new Set(ok.slice(0, MAXC).map(c => c.k));   // the first 5 start ticked
      [...tick].forEach(k => { if (!ok.some(c => c.k === k)) tick.delete(k); });
      cl.innerHTML = ok.length ? ok.map((c, i) => {
        const ys = c.ys ? `<label class="vh" for="${id}y${i}">${T('Model year of the {0}', [esc(c.l)])}</label><select id="${id}y${i}" class="rla-y rla-cy" data-k="${esc(c.k)}">${c.ys.map(y => `<option${+y === +(yr[c.k] || c.ys[0]) ? ' selected' : ''}>${esc(y)}</option>`).join('')}</select>` : '';
        return `<div class="rla-c"><label class="rla-ck"><input type="checkbox" data-k="${esc(c.k)}"${tick.has(c.k) ? ' checked' : ''}> <span>${c.ys ? '' : esc(c.y) + ' '}${esc(c.l)}</span></label>${ys}</div>`;
      }).join('') : '<p class="rla-none">' + T('None of your saved cars can get recall emails yet.') + '</p>';
      const no = L.filter(c => c.x);
      nc.hidden = !no.length;
      nc.textContent = no.length ? T('Recall emails don’t cover {0} yet: {1}.', [no.length === 1 ? T('this one') : T('these'), and(no.map(c => c.l))]) : '';
      btn.disabled = !ok.length;
    };
    cl.addEventListener('change', e => {
      const t = e.target, k = t.dataset.k; if (!k) return;
      if (t.type === 'checkbox') {
        if (t.checked && tick.size >= MAXC) { t.checked = false; say(T('Up to {0} cars per email address. Untick one first.', [MAXC]), true); return; }
        t.checked ? tick.add(k) : tick.delete(k); say('');
      } else yr[k] = t.value;
      f.classList.remove('sent');
    });
    f.addEventListener('submit', async e => {
      e.preventDefault();
      const mail = em.value.trim(), pick = L.filter(c => !c.x && tick && tick.has(c.k)).map(c => ({ ...c, y: c.ys ? +(yr[c.k] || c.ys[0]) : +c.y }));
      if (!pick.length) { say(T('Tick at least one car.'), true); return; }
      if (!mail || !(em.checkValidity && em.checkValidity())) { say(T('Type your email address first.'), true); em.focus(); return; }
      btn.disabled = true; say(T('Sending…'));
      try {
        const { status, j } = await post('/signup', { email: mail, cars: pick.map(c => ({ y: c.y, n: c.n, f: c.f || '' })), hp: f.querySelector('.rla-hp').value, t: await H.get() });
        H.reset();
        const res = j.cars || [], lab = c => `${c.y} ${c.l}`;
        const good = pick.filter((c, i) => res[i] && res[i].ok), bad = pick.map((c, i) => [c, res[i] && res[i].error]).filter(x => x[1]);
        const why = { max: T('that email already has alerts for 5 cars, the most we allow'), car: T('we couldn&#39;t match it in NHTSA&#39;s list'), bad: T('we can&#39;t watch it') };
        const miss = bad.length ? ' <span class="rla-miss">' + T('Not added: {0}.', [bad.map(([c, er]) => T('the {0} ({1})', [esc(lab(c)), why[er] || T('it didn&#39;t go through')])).join('; ')]) + '</span>' : '';
        if (j.ok && good.length) {
          const names = esc(and(good.map(lab)));
          f.classList.add('sent');
          say((j.queued ? T('<b>Saved.</b> Alerts for the {0} start in a few days. We&#39;ll email {1} a link to confirm first, and nothing else is sent until you tap it.', [names, esc(mail)])
            : T('<b>Check your inbox.</b> Tap the link we sent to {1} to start alerts for the {0}. Not there? Look in spam or promotions.', [names, esc(mail)])) + miss);
          st.focus(); btn.disabled = false; return;
        }
        say((ERR[j.error] || (status === 429 ? T('Too many tries. Please wait a minute.') : T('That didn&#39;t send. Please try again.'))) + (j.error === 'max' ? '' : miss), true);
      } catch (x) { say(T('That didn&#39;t send. Check your connection and try again.'), true); }
      btn.disabled = false;
    });
    if (el.lxraPending) { el.lxraCars(el.lxraPending); delete el.lxraPending; }
  }

  function mount(el) {
    if (el.dataset.raOn) return;
    let d; try { d = JSON.parse(el.dataset.ra); } catch (e) { return; }
    el.dataset.raOn = '1';
    if (d.multi) { mountMulti(el); return; }
    // 11-15 (growth 4c): make pages (/recalls/<make>/) send {mk, ms: [{m, f, n, ys: [years], x: {year: names}, y0}]}: a model picker first.
    // n = the NHTSA names most years use, x = the years that differ (keeps the page small).
    const MS = Array.isArray(d.ms) && d.ms.length ? d.ms : null;
    const useM = o => { const ys = {}; (o.ys || []).forEach(y => { ys[y] = (o.x && o.x[y]) || o.n; }); Object.assign(d, { m: o.m, f: o.f, ys, y0: o.y0 }); };
    if (MS) useM(MS[0]);
    const yopts = () => Object.keys(d.ys).sort((a, b) => b - a).map(y => `<option${+y === +d.y0 ? ' selected' : ''}>${esc(y)}</option>`).join('');
    const id = 'rla' + (++n), ys = d.ys ? Object.keys(d.ys).sort((a, b) => b - a) : null;
    el.innerHTML = `<form class="rla-f" novalidate aria-labelledby="${id}h"><div class="rla-ic" aria-hidden="true"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/></svg></div>
<div class="rla-b"><p class="rla-h" id="${id}h">${MS ? T('Get an email if your {0} gets a recall.', [esc(d.mk)]) : ys ? T('Get an email if your {0} gets a recall.', [esc(d.m)]) : T('Get an email if the {0} gets a new recall.', [esc(d.l)])}</p>
<div class="rla-in"><div class="rla-row">${MS ? `<label class="vh" for="${id}m">${T('Model')}</label><select id="${id}m" class="rla-y rla-m">${MS.map((o, i) => `<option value="${i}">${esc(o.m)}</option>`).join('')}</select>` : ''}${ys ? `<label class="vh" for="${id}y">${T('Model year')}</label><select id="${id}y" class="rla-y">${yopts()}</select>` : ''}
<label class="vh" for="${id}e">${T('Your email')}</label><input id="${id}e" class="rla-e" type="email" name="email" maxlength="200" autocomplete="email" inputmode="email" placeholder="${T('Your email')}" required>
<button class="rla-go" type="submit">${T('Email me')}</button></div>
<div class="rla-hpw" aria-hidden="true"><label for="${id}w">${T('Leave this empty')}</label><input id="${id}w" class="rla-hp" name="website" tabindex="-1" autocomplete="off"></div><div class="rla-ts"></div>
${FINE}</div>
<p class="rla-st" role="status" aria-live="polite" tabindex="-1"></p></div></form>`;
    // 11-18 (Elijah): on car pages the box starts as one small button (AI bell, the line, an arrow); a tap drops the form down
    if (!el.closest('.rla-page')) {
      const hh = el.querySelector('.rla-h'), tg = document.createElement('button');
      tg.type = 'button'; tg.className = 'rla-tg'; tg.setAttribute('aria-expanded', 'false');
      // 11-24 (Elijah: "some of them don't even have an exit"): a model page names the row (data-rla-lab, model_hero.py); while open the
      // chevron becomes a close x (assets/agrp.css), and the whole row stays the toggle
      const lab = el.closest('[data-rla-lab]'), fid = id + 'f';
      tg.innerHTML = `<svg class="cpl-i" width="24" height="24" aria-hidden="true" focusable="false"><use href="/assets/ic.svg?v=1#bell"></use></svg><span>${lab ? esc(lab.dataset.rlaLab) : hh.innerHTML}</span><svg class="rla-ar" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg><svg class="act-xi" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>`;
      el.querySelector('form').id = fid; tg.setAttribute('aria-controls', fid);
      el.prepend(tg); el.classList.add('rla-col');
      tg.addEventListener('click', () => { const on = !el.classList.contains('rla-open'); el.classList.toggle('rla-open', on); tg.setAttribute('aria-expanded', String(on));
        if (on) { const e1 = el.querySelector('.rla-e'); if (e1) e1.focus({ preventScroll: true }); } });
    }
    const f = el.querySelector('form'), em = f.querySelector('.rla-e'), btn = f.querySelector('.rla-go'), st = f.querySelector('.rla-st'), sel = f.querySelector('.rla-y:not(.rla-m)'), msel = f.querySelector('.rla-m'), tsBox = f.querySelector('.rla-ts');
    const say = (t, bad) => { st.innerHTML = t; st.classList.toggle('bad', !!bad); };
    let tok = '', wid = null, ts = null;
    f.addEventListener('focusin', () => {
      if (ts !== null) return; ts = false;
      loadTS().then(T => { if (!T) return; ts = T; try { wid = T.render(tsBox, { sitekey: TS, appearance: 'interaction-only', size: 'flexible', callback: t => { tok = t; }, 'expired-callback': () => { tok = ''; }, 'error-callback': () => { tok = ''; } }); } catch (e) { /* the Worker decides */ } });
    }, { once: false });
    const waitTok = async () => { for (let i = 0; i < 30 && ts && !tok; i++) await new Promise(r => setTimeout(r, 200)); return tok; };
    f.addEventListener('submit', async e => {
      e.preventDefault();
      const mail = em.value.trim();
      if (!mail || !(em.checkValidity && em.checkValidity())) { say(T('Type your email address first.'), true); em.focus(); return; }
      const y = sel ? +sel.value : +d.y, names = sel ? d.ys[sel.value] : d.n, label = sel ? `${y} ${d.m}` : d.l;
      btn.disabled = true; say(T('Sending…'));
      try {
        const { status, j } = await post('/signup', { email: mail, y, n: names, f: d.f || '', hp: f.querySelector('.rla-hp').value, t: await waitTok() });
        if (ts && wid !== null) { try { ts.reset(wid); } catch (x) { /* ignore */ } tok = ''; }
        if (j.ok) {
          f.classList.add('sent');
          say(j.queued ? T('<b>Saved.</b> Alerts for the {0} start in a few days. We&#39;ll email {1} a link to confirm first, and nothing else is sent until you tap it.', [esc(label), esc(mail)])
            : T('<b>Check your inbox.</b> Tap the link we sent to {1} to start alerts for the {0}. Not there? Look in spam or promotions.', [esc(label), esc(mail)]));
          st.focus(); return;
        }
        say(ERR[j.error]
          || (status === 429 ? T('Too many tries. Please wait a minute.') : T('That didn&#39;t send. Please try again.')), true);
      } catch (x) { say(T('That didn&#39;t send. Check your connection and try again.'), true); }
      btn.disabled = false;
    });
    sel && sel.addEventListener('change', () => { f.classList.remove('sent'); say(''); });
    msel && msel.addEventListener('change', () => { useM(MS[+msel.value] || MS[0]); sel.innerHTML = yopts(); f.classList.remove('sent'); say(''); });
  }
  const scan = () => document.querySelectorAll('[data-ra]').forEach(mount);
  // 11-15: set the car list of a multi box (mounts it first if needed)
  const cars = (el, list) => { if (!el.dataset.raOn) mount(el); if (el.lxraCars) el.lxraCars(list); else el.lxraPending = list; };
  window.LXRA = { scan, cars };
  scan();

  // ---- /alerts/: confirm or unsubscribe from the link in an email. The token rides in the #hash (never sent to our host or analytics)
  // and is cleared from the address bar right away.
  const pg = document.getElementById('rla-page'); if (!pg) return;
  const m = location.hash.match(/^#([cu])=([A-Za-z0-9_-]{32})$/);
  if (location.hash) history.replaceState(null, '', location.pathname);
  const out = pg.querySelector('.rla-out'), set = h => { out.innerHTML = h; out.hidden = false; };
  if (!m) return;
  pg.querySelector('.rla-intro').hidden = true;
  const gone = '<h2>This link has expired or was already used.</h2><p>Confirm links work for 7 days. Sign up again from your car&#39;s page or the <a href="/vin/">VIN check</a>.</p>';
  if (m[1] === 'u') {
    set('<p>Unsubscribing…</p>');
    post('/unsub', { u: m[2] }).then(({ j }) => set(j.ok
      ? (j.n ? '<h2>You&#39;re unsubscribed.</h2><p>We deleted your email address and every recall alert on it. You won&#39;t get any more emails from us.</p>'
        : '<h2>You&#39;re already unsubscribed.</h2><p>Your email address isn&#39;t on our list.</p>')
      : '<h2>That didn&#39;t work.</h2><p>Please try the link again in a minute, or email <a href="mailto:hello@elijahwestbrook.com">hello@elijahwestbrook.com</a> and we&#39;ll remove you by hand.</p>'))
      .catch(() => set('<h2>That didn&#39;t work.</h2><p>Check your connection and open the link again.</p>'));
    return;
  }
  set('<p>Checking your link…</p>');
  post('/info', { c: m[2] }).then(({ j }) => {
    if (!j.name) { set(gone); return; }
    set(`<h2>Start recall alerts for the ${esc(j.name)}?</h2><p>We&#39;ll check NHTSA&#39;s recall list every week and email you only when a new recall is added.</p><p><button class="btn rla-yes" type="button">Yes, email me new recalls</button></p>`);
    const b = out.querySelector('.rla-yes');
    b.onclick = () => {
      b.disabled = true; b.textContent = 'Starting…';
      post('/confirm', { c: m[2] }).then(({ j: k }) => (k.ok && window.LI_TRACK && window.LI_TRACK('signup', { where: window.LI_PT, kind: 'recall_alert' }), set(k.ok
        ? `<h2>You&#39;re set.</h2><p>We&#39;ll email you when NHTSA adds a recall for the ${esc(k.name)}.${k.n != null ? ` Right now it has ${k.n} recall${k.n === 1 ? '' : 's'} on record.` : ''} Every email has a one-click unsubscribe.</p>${k.cars > 1 ? '' : `<p><a class="btn" href="${esc(k.url)}">See its recalls and problems</a></p>`}`
        : gone))).catch(() => { b.disabled = false; b.textContent = 'Yes, email me new recalls'; });
    };
  }).catch(() => set('<h2>That didn&#39;t load.</h2><p>Check your connection and open the link again.</p>'));
})();
