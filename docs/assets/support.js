(() => {
const T = (s, a) => { const L = window.LI18N, r = (L && L.es && L.tbl[s]) || s; return a ? r.replace(/\{(\d)\}/g, (_, i) => a[i]) : r; };
const ES = document.documentElement.lang === 'es', LOC = ES ? 'es-US' : 'en-US';
const LINKS = { 5: 'https://buy.stripe.com/eVqdR84Z25u7gtC5l9gA800', 10: 'https://buy.stripe.com/8x27sK6362hV6T2fZNgA801', 15: 'https://buy.stripe.com/9B68wO636cWz6T2bJxgA802', custom: 'https://buy.stripe.com/00w28q1MQ8Gjb9ifZNgA803' };
const MONTHLY = { 3: 'https://donate.stripe.com/8x23cucru9Kn91a4h5gA804', 5: 'https://donate.stripe.com/6oU3cu77ae0D1yI3d1gA805', 10: 'https://donate.stripe.com/5kQaEWgHK3lZ5OY00PgA806' };
const MONTHLY_NAMES = { 3: 'Daily Driver', 5: 'Road Trip', 10: 'Pit Crew' };
const PORTAL = 'https://billing.stripe.com/p/login/eVqdR84Z25u7gtC5l9gA800';
const KEY = 'li-support-seen', DAYS = 14, PAID = 'li-support-paid', PAID_DAYS = 60;
const RKEY = 'li-read', NUDGE_MS = 3 * 60e3, NUDGES_PER_DAY = 1;
const ready = Object.values(LINKS).every(Boolean);
const isReport = /^\/(cars|electric|compare)\//.test(location.pathname) && location.pathname.split('/').filter(Boolean).length >= 2;
const qs = new URLSearchParams(location.search);
if (qs.has('monthly-preview')) Object.keys(MONTHLY).forEach(k => { MONTHLY[k] = MONTHLY[k] || '#'; });
if (qs.get('levels') === 'alt') Object.assign(MONTHLY_NAMES, { 3: 'Supporter', 5: 'Gold', 10: 'Lemon Club' });
const monthlyOn = Object.values(MONTHLY).every(Boolean);
if (!(ready || qs.has('support-preview'))) { document.querySelectorAll('.supl, .hask').forEach(b => b.hidden = true); const _db = document.querySelector('.donbar'); if (_db) _db.remove(); return; }
if (!document.querySelector('link[href^="/assets/donate.css"]')) {
const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = '/assets/donate.css?v=1127b'; document.head.appendChild(l);
}
const get = k => { try { return localStorage.getItem(k); } catch { return null; } }, set = (k, v) => { try { localStorage.setItem(k, v); } catch {} };
const ga4 = (n, p, k = 0) => { try { if (window.gtag) gtag('event', n, p); else if (k < 40) setTimeout(() => ga4(n, p, k + 1), 250); } catch {} };
const JK = 'li-visit', DK = 'li-donate-from';
let J = null; try { J = JSON.parse(get(JK) || 'null'); } catch {}
const now = Date.now();
if (!J || now - (J.t || 0) > 30 * 60e3) {
let rh = ''; try { rh = document.referrer ? new URL(document.referrer).hostname : ''; } catch {}
if (rh === location.hostname) rh = '';
J = { s: now, ref: rh || '(direct)', land: location.pathname, utm: qs.get('utm_source') || '', n: 0, p: [] };
}
if (!location.pathname.startsWith('/thanks/')) { J.n++; J.p = J.p.concat(location.pathname).slice(-12); }
J.t = now; set(JK, JSON.stringify(J));
document.addEventListener('click', e => {
const a = e.target.closest && e.target.closest('a[href^="https://buy.stripe.com/"], a[href^="https://donate.stripe.com/"]'); if (!a) return;
const id = 'li' + now.toString(36) + Math.random().toString(36).slice(2, 8);
const amt = (Object.entries(LINKS).find(([, u]) => a.href.startsWith(u))
|| Object.entries(MONTHLY).filter(([, u]) => u.startsWith('https://')).map(([k, u]) => ['m' + k, u]).find(([, u]) => a.href.startsWith(u)) || ['?'])[0];
const spot = a.closest('.hask') ? 'home' : a.closest('.sup') ? 'sheet' : a.closest('.spg') ? 'page' : a.closest('.donbar') ? 'bar' : a.closest('.supl, [class^="supc"]') ? 'card' : 'other';
try { const u = new URL(a.href); u.searchParams.set('client_reference_id', id); a.href = u.toString(); } catch {}
const d = { id, amt, spot, page: location.pathname, t: Date.now(), ref: J.ref, land: J.land, utm: J.utm, n: J.n, mins: Math.round((Date.now() - J.s) / 6e4), p: J.p };
set(DK, JSON.stringify(d));
ga4('donate_click', { donate_ref: id, donate_amount: amt, donate_spot: spot, donate_page: location.pathname, visit_source: J.ref, visit_landing: J.land, visit_pages: J.n });
}, true);
if (location.pathname.startsWith('/thanks/')) {
let d = null; try { d = JSON.parse(get(DK) || 'null'); } catch {}
if (d && !d.done) {
ga4('donation_complete', { donate_ref: d.id, donate_amount: d.amt, donate_spot: d.spot, donate_page: d.page, visit_source: d.ref, visit_landing: d.land,
visit_pages: d.n, visit_minutes: d.mins, visit_path: d.p.join(' > ').slice(0, 99), utm_source: d.utm });
d.done = 1; set(DK, JSON.stringify(d));
} else if (!d) ga4('donation_complete', { donate_ref: '(unknown)' });
}
if (location.pathname.startsWith('/thanks/')) { set(PAID, String(Date.now())); document.querySelectorAll('.supl').forEach(b => b.hidden = true); return; }
const ONCE = [5, 10, 15, 'custom'], MON = [3, 5, 10];
const amtBtn = (k, a, on) => `<button type="button" role="radio" data-a="${a}" aria-checked="${on}">${a === 'custom' ? T('Other') : '$' + a}${k === 'monthly' ? `<small>${MONTHLY_NAMES[a]}</small>` : ''}</button>`;
function widget(el, onGo) {
const st = { k: 'once', a: 5 };
el.classList.add('dw'); el.classList.remove('dw-ph'); el.classList.toggle('dw-m', monthlyOn);
el.innerHTML = (monthlyOn ? `<div class="dw-tog" role="radiogroup" aria-label="${T('How often')}"><button type="button" role="radio" data-k="monthly" aria-checked="false">${T('Monthly')}</button><button type="button" role="radio" data-k="once" aria-checked="true">${T('One-time')}</button></div>` : '')
+ `<div class="dw-amts" role="radiogroup" aria-label="${T('Amount')}"></div><a class="btn dw-go" href="#" rel="noopener">${T('Donate ${0}', [5])}</a>`
+ (monthlyOn ? `<a class="dw-mng" href="${PORTAL}" rel="noopener" hidden>${T('Manage or cancel your monthly donation')}</a>` : '');
const amts = el.querySelector('.dw-amts'), go = el.querySelector('.dw-go');
const draw = () => {
el.querySelectorAll('[data-k]').forEach(b => b.setAttribute('aria-checked', String(b.dataset.k === st.k)));
el.dataset.mode = st.k;
const mng = el.querySelector('.dw-mng'); if (mng) mng.hidden = st.k !== 'monthly';
amts.innerHTML = (st.k === 'monthly' ? MON : ONCE).map(a => amtBtn(st.k, a, String(a) === String(st.a))).join('');
go.href = (st.k === 'monthly' ? MONTHLY : LINKS)[st.a] || '#';
go.textContent = st.a === 'custom' ? T('Choose your amount') : st.k === 'monthly' ? T('Donate ${0} a month', [st.a]) : T('Donate ${0}', [st.a]);
};
el.addEventListener('click', e => {
const t = e.target.closest('button'); if (!t || !el.contains(t)) return;
if (t.dataset.k) { if (t.dataset.k !== st.k) { st.k = t.dataset.k; st.a = 5; draw(); } }
else if (t.dataset.a) { st.a = t.dataset.a === 'custom' ? 'custom' : +t.dataset.a; draw(); }
});
go.addEventListener('click', e => { if (go.getAttribute('href') === '#') { e.preventDefault(); return; } set(PAID, String(Date.now())); if (onGo) onGo(); });
el.pick = (k, a) => { if (k === 'monthly' && !monthlyOn) return; st.k = k; st.a = a; draw(); };
draw();
return el;
}
const paid = () => Date.now() - (+get(PAID) || 0) < PAID_DAYS * 864e5;
const seen = () => Date.now() - (+get(KEY) || 0) < DAYS * 864e5 || paid();
const mark = () => set(KEY, String(Date.now()));
const day = new Date().toISOString().slice(0, 10);
const H1 = ( ((document.querySelector('h1') || {}).textContent || '').replace(/\s+/g, ' ').replace(/[.]\s*$/, '').trim())
.replace(/^Is (?:the |a |an )?/i, '').replace(/\s+(?:reliable|a good car|worth it)\??$/i, '');
const P = location.pathname;
const CTX = (() => {
if (/^\/cars\/[^/]+\/\d{4}\//.test(P)) return { q: `Looking at a used ${H1}?`, a: 'This report is free. Help keep it that way.', why: [`Every year of the ${H1.replace(/^\d{4} /, '')} stays free`, 'No paywall, no account, no dealer spin', 'Pays for new car data and tools'] };
if (/^\/cars\/[^/]+\/transmission\//.test(P)) return { q: 'Checking the transmission?', a: 'Every transmission report is free.', why: ['Every model and year stays free', 'No paywall, no account', 'Pays for new car data and tools'] };
if (/^\/cars\/[^/]+\//.test(P)) return { q: `Shopping for a ${H1}?`, a: 'Every year of it is free to check.', why: ['Every car report stays free for everyone', 'No paywall, no account needed', 'Pays for new studies, tools and videos'] };
if (/^\/planes\/.+/.test(P)) return { q: `Researching the ${H1}?`, a: 'Plane accident data, free for everyone.', why: ['Every plane report stays free', 'Straight from NTSB records, no paywall', 'Pays for more aviation data'] };
if (/^\/planes\//.test(P)) return { q: 'Into planes?', a: 'Every accident report here is free.', why: ['Every plane report stays free', 'Straight from NTSB records, no paywall', 'Pays for more aviation data'] };
if (/^\/motorcycles\/.+/.test(P)) return { q: `Riding or buying a ${H1}?`, a: 'Its problems and recalls are free to check.', why: ['Every bike report stays free', 'No paywall, no account needed', 'Pays for more motorcycle data'] };
if (/^\/motorcycles\//.test(P)) return { q: 'Shopping for a bike?', a: 'Every motorcycle report is free.', why: ['Every bike report stays free', 'No paywall, no account needed', 'Pays for more motorcycle data'] };
if (/^\/supercars\/.+/.test(P)) return { q: `Dreaming about the ${H1}?`, a: 'Supercar specs and recalls, free.', why: ['Every supercar page stays free', 'Real recalls and EPA numbers', 'Pays for more data and videos'] };
if (/^\/supercars\//.test(P)) return { q: 'Supercar fan?', a: 'Every spec sheet here is free.', why: ['Every supercar page stays free', 'Real recalls and EPA numbers', 'Pays for more data and videos'] };
if (/^\/vin\//.test(P)) return { q: 'Checked a VIN?', a: 'Keep the VIN checks free.', why: ['Free VIN checks for everyone', 'No account, we don&#39;t store your VIN', 'Pays for new tools'] };
if (/^\/car-loan-rates\//.test(P)) return { q: 'Did this save you on your loan?', a: 'Keep the rate check free.', why: ['Free tools for every car buyer', 'No account, no dealer spin', 'Pays for new tools'] };
if (/^\/compare\//.test(P)) return { q: 'Comparing cars?', a: 'Every head-to-head is free.', why: ['Every comparison stays free', 'No paywall, no account', 'Pays for new car data and tools'] };
if (/^\/electric\//.test(P)) return { q: 'Thinking about an EV?', a: 'Every EV report is free.', why: ['Every EV report stays free', 'No paywall, no account', 'Pays for new studies'] };
if (/^\/brands\//.test(P)) return { q: 'Picking a brand?', a: 'Every brand report is free.', why: ['Every brand and model stays free', 'No paywall, no account', 'Pays for new studies'] };
return { q: 'Enjoying the Lemon Index?', a: 'Help keep it free for everyone.', why: ['Every car report stays free for everyone', 'No paywall, no account needed', 'Pays for new studies, tools and videos'] };
})();
const esc = t => String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const box = document.createElement('div');
box.className = 'sup'; box.hidden = true; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-labelledby', 'sup-h');
box.innerHTML = `<div class="sup-card">
  <button class="sup-x" aria-label="${T('Close')}">×</button>
  <div class="sup-ic"><img src="/assets/icon-64.png" alt="" width="52" height="52"></div>
  <h2 id="sup-h">${T('Support Lemon Index')}</h2>
  <p class="sup-lede">${T('Every score, chart and image here is free. A few dollars keeps it that way.')}</p>
  <div class="sup-dw"></div>
  <details class="sup-next"><summary>${T('What it pays for')}</summary><ul><li>${T('More cars and years')}</li><li>${T('Car images and year sliders')}</li><li>${T('Engine pages for more brands')}</li><li>${T('VIN reports and recall alerts')}</li></ul></details>
  <button type="button" class="sup-later">${T('Maybe later')}</button>
  <p class="sup-fine">${T('Secure checkout by Stripe · Not tax-deductible')}</p>
</div>`;
document.body.appendChild(box);
const sdw = widget(box.querySelector('.sup-dw'), () => { mark(); hideNudge(); });
const go = sdw.querySelector('.dw-go');
const close = () => { box.classList.remove('on'); setTimeout(() => (box.hidden = true), 250); mark(); };
box.querySelector('.sup-x').onclick = close; box.querySelector('.sup-later').onclick = close;
box.addEventListener('click', e => { if (e.target === box) close(); });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && !box.hidden) close(); });
const ghClose = () => {
const h = document.querySelector('header.gh.open'); if (!h) return;
const m = h.querySelector('.gh-menu'); (m && m.offsetParent ? m : h.querySelector('.gh-more') || m).click();
};
const show = () => { ghClose(); box.hidden = false; requestAnimationFrame(() => box.classList.add('on')); go.focus({ preventScroll: true }); };
const open = () => { if (box.hidden && !seen()) show(); };
window.liSupport = show;
document.querySelectorAll('.supl').forEach(b => b.addEventListener('click', show));
const main = document.querySelector('main');
const spot = main && [...main.children].filter((e) => !/^(SCRIPT|STYLE|LINK)$/.test(e.tagName) && e.offsetHeight > 0).pop();
const hask = document.querySelector('.hask'), haskOn = hask && !hask.hidden && getComputedStyle(hask).display !== 'none';
if (spot && !paid() && !haskOn && !document.querySelector('.spg [data-dw]')) {
const card = document.createElement('aside');
card.className = 'supc supc3'; card.setAttribute('aria-label', T('Support the Lemon Index'));
const row = k => k === 'monthly' ? MON.map(a => `<a href="${MONTHLY[a]}" rel="noopener">${T('${0}/mo', [a])}</a>`).join('')
: `${[5, 10, 15].map(a => `<a href="${LINKS[a]}" rel="noopener">$${a}</a>`).join('')}<a href="${LINKS.custom}" rel="noopener">${T('Custom')}</a>`;
card.innerHTML = `<div class="supc3-t"><b>${T('Support Lemon Index')}</b><small>${T('Secure checkout by Stripe')}</small></div>`
+ (monthlyOn ? `<div class="dw-tog supc3-k" role="radiogroup" aria-label="${T('How often')}"><button type="button" role="radio" data-k="monthly" aria-checked="false">${T('Monthly')}</button><button type="button" role="radio" data-k="once" aria-checked="true">${T('One-time')}</button></div>` : '')
+ `<div class="supc3-a">${row('once')}</div>`;
spot.insertAdjacentElement('afterend', card);
card.addEventListener('click', e => {
const k = e.target.closest('[data-k]');
if (k) { card.querySelectorAll('[data-k]').forEach(b => b.setAttribute('aria-checked', String(b === k))); card.querySelector('.supc3-a').innerHTML = row(k.dataset.k); return; }
const a = e.target.closest('.supc3-a a'); if (!a) return;
if (a.getAttribute('href') === '#') { e.preventDefault(); return; }
mark(); set(PAID, String(Date.now()));
});
}
if (hask) {
if (!haskOn || paid()) hask.remove();
else {
const d = new Date(), y = d.getFullYear();
const tg = new Date(y, 10, 1); tg.setDate(1 + (4 - tg.getDay() + 7) % 7 + 21 + 5);
const giving = d.getMonth() === tg.getMonth() && d.getDate() === tg.getDate();
hask.querySelector('.hask-d').textContent = d.toLocaleDateString(LOC, { month: 'long', day: 'numeric' }) + ':';
if (giving) hask.querySelector('.hask-t').textContent = T('Help keep Lemon free.');
widget(hask.querySelector('[data-dw]'));
const bye = () => { hask.classList.add('hask-bye'); setTimeout(() => hask.remove(), 260); };
hask.querySelector('.hask-paid').addEventListener('click', () => { set(PAID, String(Date.now())); ga4('donate_already', { donate_page: '/' }); bye(); });
hask.querySelector('.hask-later').addEventListener('click', () => { set('li-donbar-x', String(Date.now())); ga4('donate_later', { donate_page: '/' }); bye(); });
}
}
document.querySelectorAll('.spg [data-dw]').forEach(el => widget(el));
const ago = t => { const s = Math.max(0, (Date.now() - t) / 1e3); return s < 60 ? T('{0}s ago', [Math.round(s)]) : s < 3600 ? T('{0}m ago', [Math.floor(s / 60)]) : s < 86400 ? T('{0}h ago', [Math.floor(s / 3600)]) : s < 30 * 86400 ? T('{0}d ago', [Math.floor(s / 86400)]) : null; };
document.querySelectorAll('.spf time[datetime]').forEach(el => { const a = ago(Date.parse(el.getAttribute('datetime'))); if (a) el.textContent = a; });
document.querySelectorAll('.spf-n[data-month]').forEach(el => { if (el.dataset.month !== new Date().toISOString().slice(0, 7)) el.hidden = true; });
const spf = document.querySelector('.spf');
if (spf && window.fetch) fetch('https://lemon-store.elift08.workers.dev/feed', { credentials: 'omit', referrerPolicy: 'no-referrer' })
.then(r => r.ok ? r.json() : null).then(d => {
if (!d || !Array.isArray(d.feed) || !d.feed.length || typeof d.month !== 'string') return;
const usd = a => '$' + (a % 1 ? a.toFixed(2) : String(a));
const row = f => {
const li = document.createElement('li'), h = document.createElement('i'), sp = document.createElement('span'), tm = document.createElement('time');
h.setAttribute('aria-hidden', 'true'); h.textContent = '♡';
if (f.name) { const b = document.createElement('b'); b.textContent = String(f.name).slice(0, 40); sp.appendChild(b); } else sp.appendChild(document.createTextNode(T('Someone')));
sp.appendChild(document.createTextNode(T(' chipped in {0}', [usd(+f.amount || 0)]) + (f.kind === 'monthly' ? T(' a month') : '')));
const t = Date.parse(f.at); tm.setAttribute('datetime', String(f.at)); tm.textContent = ago(t) || new Date(t).toLocaleDateString(LOC, { month: 'short', day: 'numeric' });
li.append(h, sp, tm); return li;
};
const list = d.feed.filter(f => f && isFinite(+f.amount) && !isNaN(Date.parse(f.at))).slice(0, 20); if (!list.length) return;
const ul = document.createElement('ul'); ul.className = 'spf-l'; list.slice(0, 5).forEach(f => ul.appendChild(row(f)));
const out = [ul];
if (list.length > 5) {
const det = document.createElement('details'), sum = document.createElement('summary'), u2 = document.createElement('ul');
det.className = 'spf-more'; sum.textContent = T('See all'); u2.className = 'spf-l'; list.slice(5).forEach(f => u2.appendChild(row(f)));
det.append(sum, u2); out.push(det);
}
let n = spf.querySelector('.spf-n');
const cnt = d.month === new Date().toISOString().slice(0, 7) ? Math.max(0, Math.floor(+d.count || 0)) : 0;
if (cnt) {
if (!n) { n = document.createElement('p'); n.className = 'spf-n'; }
const b = document.createElement('b'); b.textContent = cnt.toLocaleString('en-US');
n.replaceChildren(b, document.createTextNode((cnt === 1 ? T('person chipped in this month') : T('people chipped in this month')))); n.hidden = false; n.dataset.month = d.month;
out.unshift(n);
} else if (n) n.hidden = true;
spf.replaceChildren(...out); spf.dataset.live = '1';
const sec = spf.closest('[hidden]'); if (sec) sec.hidden = false;
})['catch'](() => {});
document.querySelectorAll('[data-pick]').forEach(a => a.addEventListener('click', () => {
const w = document.querySelector('.spg .dw'), m = /^(m?)(\d+)$/.exec(a.dataset.pick); if (w && w.pick && m) w.pick(m[1] ? 'monthly' : 'once', +m[2]);
}));
if (monthlyOn) document.querySelectorAll('.spw-m[hidden]').forEach(el => { el.hidden = false; });
let away = 0;
document.addEventListener('click', e => { if (e.target.closest('a.yf-v, a.yg, a.yc-h')) away = Date.now(); }, true);
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible' && away && Date.now() - away > 8000) { away = 0; setTimeout(open, 700); } });
const bar = document.createElement('div');
bar.className = 'nud'; bar.hidden = true; bar.setAttribute('role', 'status');
bar.className = 'nud nud2';
bar.innerHTML = `<p>${T('Like the Lemon Index?')}</p><button type="button" class="btn nud-go">${T('Donate')}</button><button type="button" class="nud-x" aria-label="${T('Not today')}">×</button>`;
document.body.appendChild(bar);
let nudgeT;
function hideNudge() { clearTimeout(nudgeT); bar.classList.remove('on'); setTimeout(() => (bar.hidden = true), 300); }
const nudge = () => { bar.hidden = false; requestAnimationFrame(() => bar.classList.add('on')); nudgeT = setTimeout(hideNudge, 14000); };
bar.querySelector('.nud-go').onclick = () => { hideNudge(); show(); };
bar.querySelector('.nud-x').onclick = () => { hideNudge(); const r = state(); r.snooze = day; save(r); };
const state = () => { let r; try { r = JSON.parse(get(RKEY) || '{}'); } catch { r = {}; } if (r.day !== day) r = { day, ms: 0, n: 0, snooze: r.snooze }; return r; };
const save = r => set(RKEY, JSON.stringify(r));
const DKEY = 'li-donbar-x', DBAR_DAYS = 7, db = document.querySelector('.donbar');
if (db) {
if (paid() || Date.now() - (+get(DKEY) || 0) < DBAR_DAYS * 864e5) db.remove();
else {
const ga = name => { try { if (window.gtag) gtag('event', name, { page_path: location.pathname }); } catch {} };
db.querySelector('.donbar-go').addEventListener('click', () => ga('coming_bar_click'));
db.querySelector('.donbar-x').addEventListener('click', () => { ga('coming_bar_close'); set(DKEY, String(Date.now())); db.remove(); });
}
}
if (qs.has('support-preview')) return show();
if (qs.has('nudge-preview')) return nudge();
let last = Date.now(), r = state(), lastSave = 0;
setInterval(() => {
const now = Date.now(), dt = document.visibilityState === 'visible' ? now - last : 0; last = now; if (!dt) return;
r.ms += dt;
if (!paid() && r.snooze !== day && r.n < NUDGES_PER_DAY && r.ms >= NUDGE_MS * (r.n + 1) && box.hidden && bar.hidden) { r.n++; save(r); nudge(); }
if (now - lastSave > 5000) { save(r); lastSave = now; }
}, 500);
addEventListener('pagehide', () => save(r));
})();
