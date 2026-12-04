// lemon-store library (11-25; entry = store_worker.js). Before-you-buy checklists on lemonindex.com behind an email-link sign-in.
// 12-01 (Elijah): "make checklists free with email signup for now". FREE_FOR_ACCOUNTS = "1" (wrangler.toml) gives every signed-in account
// every car and truck checklist (CATS_ALL) and turns checkout off. The paid model is kept intact behind that switch ("0" or unset brings it
// back): one free checklist per email, $7.99 one car checklist (one generation), $19.99 every car and truck checklist (ones added later too;
// motorcycles, planes and dirt bikes are a separate product later). Signed-out requests get no checklist content either way. Cloudflare Worker + D1 (DB: accounts, purchases, progress) + KV (CONTENT: the paid
// checklists, uploaded by upload_content.py from the private checklist folder; never in the public repo, docs/ or any site bundle).
// Built from the ew-store Worker (elijahwestbrook-site/worker/store_lib.js): same Stripe signature check, form encoding, D1 counters.
//
// The Worker runs on *.workers.dev, a different site from lemonindex.com (GitHub Pages), so a cookie would be third-party and dropped by
// Safari / Chrome. Sign-in therefore gives a bearer token (like ew-store) that the page keeps in localStorage and sends in Authorization.
// Only its SHA-256 is stored; it expires 7 days after it was issued, is rotated (a fresh token) on use after 1 day, every sign-in chain ends
// after 60 days, and sign-out (or "sign out everywhere") deletes it server-side.
//
//   POST /auth/start  {email, next?, ts?}       -> {sent: true}: emails a single-use sign-in link (15 min). Same answer for every email.
//   POST /auth/verify {t, dev?}                  -> {token, exp, me, claimed}: redeems the link; claims the free checklist named at sign-up.
//   POST /auth/signout {all?}          (Bearer)  -> {ok}: deletes this session (all = every session of this account)
//   GET  /me                           (Bearer)  -> {email, free, freeLeft, all, owned, freeAll, progress, rotate?}  (freeAll: FREE_FOR_ACCOUNTS is on)
//   POST /free {gen, dev}              (Bearer)  -> {ok, gen}: the one free checklist (once per email, once per device, soft per-IP limit)
//   POST /checkout {item, gen}         (Bearer)  -> {url}: a Stripe Checkout Session (the live Price ids in wrangler.toml); 409 'free' while FREE_FOR_ACCOUNTS is on
//   GET  /content?gen=                 (Bearer)  -> the paid checklist JSON, only if this account owns it (no price tables: those stay here)
//   POST /answer {gen, s}              (Bearer)  -> step 10 "Your answer": the offer engine (engine.js, private) runs HERE, never in the page
//   GET  /progress?gen= | PUT /progress {gen, data} (Bearer)
//   POST /account/delete {confirm}     (Bearer)  -> {ok}: deletes the account, its sessions and progress
//   GET  /lc/me                        (Bearer)  -> {free, credits, total, paused, rotate?}: 12-02 Listing Check (listing.js): free checks left (5 per account, once), prepaid left
//   POST /lc/read  {text}              (Bearer)  -> 12-02 v2: what we read from pasted text (year, model, miles, price, engine) to pre-fill the form. Code only, free
//   POST /lc/check {text, car?, images?} (Bearer) -> the check: free checks first, then prepaid ones; nothing is used when we have no data for the car.
//                                                   v2: car = the shopper-confirmed fields {year, model, trim, miles, price}; images = 1-3 ad screenshots (need car)
//   POST /lc/share {rid}               (Bearer)  -> round 2: makes the owner's result a read-only link for 90 days ({url})
//   GET  /lc/r?id=<id>                 (public)  -> round 2: a shared result (lc_share), or 404
//   POST /lc/buy                       (Bearer)  -> {url}: Stripe Checkout for a 20-check pack ($5, inline price; credited ONLY by the webhook)
//   POST /webhook                      (Stripe, signed) -> the ONLY place a purchase is granted or revoked (paid / async paid / refund / dispute)
//   GET  /goal                         (public)  -> {month: 'YYYY-MM', raised: whole dollars, n}: this month's donations (+ renewals from the site's
//                                                  goal file; this key never reads invoices),
//                                                  for the goal box on /support/ and /coming-soon/ (cached 5 min; no D1)
//   GET  /feed                         (public)  -> {month, count, feed: [{amount, at, kind, level, name, url?}]}: the latest donations on
//                                                  /support/ (cached 60 s; no D1; names only from the new shout-out field label)
//
// Secrets (wrangler secret put; never in code or logs): STRIPE_SECRET_KEY (restricted: Checkout Sessions write only), STRIPE_WEBHOOK_SECRET,
// TOKEN_KEY (32+ chars, peppers the hashes), RESEND_KEY, TURNSTILE_SECRET. Vars: wrangler.toml. Local only (.dev.vars): DEV_MODE, DEV_ORIGIN.
import { disposable } from './disposable.js';
import { prepCheck, finishCheck, LcError, LC, adFacts, adInjection, normAd, readAd, checkImages, IMG, IMG_B64_MAX, shareCopy } from './listing.js';

export const SITE = 'https://lemonindex.com';
const MIN = 60, HOUR = 3600, DAY = 86400;
export const LINK_TTL = 15 * MIN, SESSION_TTL = 7 * DAY, ROTATE_AFTER = DAY, CHAIN_MAX = 60 * DAY, GRACE = 2 * MIN;
const TOK = /^lss_[A-Za-z0-9_-]{43}$/, LINK = /^lsl_[A-Za-z0-9_-]{43}$/, GEN = /^[a-z0-9]+(?:-[a-z0-9]+){0,6}-g\d{1,2}$/, DEV = /^[A-Za-z0-9_-]{16,64}$/;
const EMAIL = /^[^@\s"<>(),;:\\[\]]{1,64}@[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?)*\.[a-z]{2,24}$/;
const CATS_ALL = new Set(['car']);            // what 'all' (paid $19.99, or free for accounts) covers: index entries with cat 'car' (cars, SUVs, vans and pickups)
// THE switch (12-01): "1" = every signed-in account opens every CATS_ALL checklist, no claim, no checkout. Anything else = the paid model.
export const freeForAccounts = env => env.FREE_FOR_ACCOUNTS === '1';
const MAX_PROGRESS = 16000;

const enc = s => new TextEncoder().encode(s);
const hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('');
const b64u = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const now = () => Math.floor(Date.now() / 1000);
const rand = (pre, n = 32) => { const r = new Uint8Array(n); crypto.getRandomValues(r); return pre + b64u(r); };
export const sha256 = async s => hex(await crypto.subtle.digest('SHA-256', enc(s)));
async function hmac(key, msg) { const k = await crypto.subtle.importKey('raw', enc(key), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']); return crypto.subtle.sign('HMAC', k, enc(msg)); }
const pep = async (env, s) => hex(await hmac(env.TOKEN_KEY, s));   // peppered hash: tokens, device ids, IPs, emails in tombstones
export function safeEqual(a, b) {
  if (typeof a !== 'string' || typeof b !== 'string' || a.length !== b.length) return false;
  let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i); return d === 0;
}

// Stripe-Signature: "t=<unix>,v1=<hex hmac of `${t}.${raw body}`>[,v1=...]". 5 minute tolerance. (ew-store, unchanged)
export async function verifyStripe(raw, header, secret, at = now(), tolerance = 300) {
  if (!header || !secret) return false;
  let t = ''; const v1 = [];
  for (const part of String(header).split(',')) {
    const i = part.indexOf('='); if (i < 1) continue;
    const k = part.slice(0, i).trim(), v = part.slice(i + 1).trim();
    if (k === 't') t = v; else if (k === 'v1') v1.push(v);
  }
  if (!/^\d{1,12}$/.test(t) || !v1.length || Math.abs(at - Number(t)) > tolerance) return false;
  const want = hex(await hmac(secret, `${t}.${raw}`));
  let ok = false; for (const s of v1) if (safeEqual(want, s)) ok = true;
  return ok;
}

// Two keys (security fix 11-25):
//  ekey = the ACCOUNT. The exact lowercased address, except Gmail, where Google itself delivers dots and +tags to one inbox.
//         On any other domain alice+x@corp.com may be a different person's mailbox, so it must never open alice@corp.com's account.
//  fkey = only for "one free checklist per inbox" and the per-address rate limit. Also drops +tags on the big providers that
//         deliver +tags to the base inbox. A wrong merge here only costs someone a free checklist, never access.
const GMAIL = new Set(['gmail.com', 'googlemail.com']);
const PLUS = new Set(['gmail.com', 'outlook.com', 'hotmail.com', 'live.com', 'msn.com', 'icloud.com', 'me.com', 'mac.com',
  'fastmail.com', 'proton.me', 'protonmail.com', 'pm.me', 'zoho.com']);
export function normEmail(raw) {
  const e = String(raw || '').trim().toLowerCase();
  if (e.length > 254 || !EMAIL.test(e)) return null;
  const at = e.lastIndexOf('@'), local = e.slice(0, at);
  let domain = e.slice(at + 1);
  if (!local) return null;
  let ekey = e;
  if (GMAIL.has(domain)) {
    domain = 'gmail.com';
    const g = local.split('+')[0].replace(/\./g, '');
    if (!g) return null;
    ekey = `${g}@gmail.com`;
  }
  let fkey = ekey;
  if (PLUS.has(domain)) { const b = ekey.slice(0, ekey.lastIndexOf('@')).split('+')[0]; if (b) fkey = `${b}@${domain}`; }
  // rkey = only for the per-address sign-in email limit: +tags dropped on EVERY domain, so alice+1@, alice+2@ ... can't flood one inbox
  const rb = ekey.slice(0, ekey.lastIndexOf('@')).split('+')[0];
  const rkey = rb ? `${rb}@${domain}` : ekey;
  return { email: e, ekey, fkey, rkey, domain };
}
const freeKey = (email) => { const n = normEmail(email); return n ? n.fkey : String(email || '').toLowerCase(); };

// ---- dev mode: only from .dev.vars AND only when the Worker itself is reached on localhost (a stray DEV_MODE on workers.dev does nothing)
const devOn = (env, url) => env.DEV_MODE === '1' && ['localhost', '127.0.0.1'].includes(url.hostname);
const origins = (env, url) => devOn(env, url) && env.DEV_ORIGIN ? [SITE, env.DEV_ORIGIN] : [SITE];
const cors = (env, url, o) => ({ 'Access-Control-Allow-Origin': origins(env, url).includes(o) ? o : SITE, 'Access-Control-Allow-Methods': 'GET, POST, PUT, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, Authorization', 'Access-Control-Max-Age': '600', 'Vary': 'Origin' });
const HDR = { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store, private', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer' };
function json(ctx, body, status = 200) {
  return new Response(typeof body === 'string' ? body : JSON.stringify(body), { status, headers: { ...HDR, ...cors(ctx.env, ctx.url, ctx.o) } });
}

class StripeError extends Error { constructor(status, type, code) { super('stripe'); this.status = status; this.type = type; this.code = code; } }
export function form(obj, pre = '', out = []) {                    // {a: {b: [{c: 1}]}} -> a[b][0][c]=1 (Stripe's form encoding)
  for (const [k, v] of Object.entries(obj)) {
    if (v === undefined || v === null) continue;
    const key = pre ? `${pre}[${k}]` : k;
    if (Array.isArray(v)) v.forEach((x, i) => typeof x === 'object' ? form(x, `${key}[${i}]`, out) : out.push([`${key}[]`, String(x)]));
    else if (typeof v === 'object') form(v, key, out);
    else out.push([key, String(v)]);
  }
  return out;
}
async function stripe(env, method, path, params) {
  const q = params ? new URLSearchParams(form(params)).toString() : '';
  const r = await fetch(`https://api.stripe.com/v1/${path}`, { method,
    headers: { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}`, 'Content-Type': 'application/x-www-form-urlencoded' }, body: method === 'GET' ? undefined : q });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new StripeError(r.status, j.error && j.error.type, j.error && j.error.code);
  return j;
}

// ---- rate limits: the Workers Rate Limiting binding for bursts (per 60 s, nothing stored), D1 counters for hour / day windows
async function burst(env, binding, key) {
  const rl = env[binding]; if (!rl || typeof rl.limit !== 'function') return false;
  try { const { success } = await rl.limit({ key }); return !success; } catch { return false; }
}
async function limited(env, key, max, win) {
  const t = now(), b = Math.floor(t / win), k = (await pep(env, `rl|${key}|${win}|${b}`)).slice(0, 32);
  const r = await env.DB.prepare('INSERT INTO hits (k, n, exp) VALUES (?, 1, ?) ON CONFLICT(k) DO UPDATE SET n = n + 1 RETURNING n').bind(k, (b + 1) * win).first();
  return r.n > max;
}
async function sweep(env) {                                         // ~1 in 50 writes: drop expired rows (all indexed on exp)
  if (Math.random() >= 0.02) return;
  const t = now();
  await env.DB.batch([env.DB.prepare('DELETE FROM hits WHERE exp < ?').bind(t), env.DB.prepare('DELETE FROM links WHERE exp < ?').bind(t - DAY),
    env.DB.prepare('DELETE FROM sessions WHERE exp < ?').bind(t), env.DB.prepare('DELETE FROM lc_res WHERE at < ?').bind(t - 2 * DAY),
    env.DB.prepare('DELETE FROM lc_share WHERE exp < ?').bind(t)]);
  try { await env.DB.prepare('DELETE FROM lc_notes WHERE day < ?').bind(new Date(Date.now() - 180 * 864e5).toISOString().slice(0, 10)).run(); }   // own try: a D1 without the table yet never fails a write
  catch (e) { console.log('lc: note sweep failed', e && e.name); }
  try { await env.DB.prepare('DELETE FROM lc_fail WHERE day < ?').bind(new Date(Date.now() - 180 * 864e5).toISOString().slice(0, 10)).run(); }
  catch (e) { console.log('lc: fail sweep failed', e && e.name); }
}
const ipOf = req => req.headers.get('CF-Connecting-IP') || 'none';
const bearer = req => { const m = /^Bearer (lss_[A-Za-z0-9_-]{43})$/.exec(req.headers.get('Authorization') || ''); return m ? m[1] : null; };
async function body(req, max = 2000) {
  const len = Number(req.headers.get('Content-Length') || 0); if (len > max) return null;
  const t = await req.text(); if (t.length > max) return null;
  try { const j = JSON.parse(t || '{}'); return j && typeof j === 'object' && !Array.isArray(j) ? j : null; } catch { return null; }
}

// ---- the checklist catalog (KV "index": {gens: {id: {cat, name}}}), cached in this Worker copy: KV is never read per page view
const MEM = new Map();
async function kvGet(env, key, ttl = 300) {
  const c = MEM.get(key), t = Date.now();
  if (c && t - c.at < ttl * 1000) return c.v;
  const v = await env.CONTENT.get(key);
  if (MEM.size > 200) MEM.clear();
  MEM.set(key, { v, at: t });
  return v;
}
export function clearCache() { MEM.clear(); }
// one checklist, parsed once per Worker copy. `pub` is what the page gets: everything but the price tables (the engine's inputs)
async function genDoc(env, gen) {
  const k = 'doc:' + gen, c = MEM.get(k), t = Date.now();
  if (c && t - c.at < 600 * 1000) return c.v;
  const raw = await env.CONTENT.get('gen:' + gen); let v = null;
  if (raw) { try { const doc = JSON.parse(raw); v = { doc, pub: JSON.stringify({ ...doc, money: { fees: (doc.money || {}).fees || null } }) }; } catch { v = null; } }
  if (MEM.size > 200) MEM.clear();
  MEM.set(k, { v, at: t });
  return v;
}
// the offer engine is private (worker/store/engine.js, gitignored, copied from the private checklist folder by build_content.py)
let ENGINE = null;
export function setEngine(fn) { ENGINE = typeof fn === 'function' ? fn : null; }
const ONE = (v, set) => set.includes(v) ? v : null;
const txt = (v, n) => typeof v === 'string' && v.length <= n ? v : null;
const int = (v, lo, hi) => { if (v == null || v === '' || typeof v === 'boolean') return null; const x = Number(v); return Number.isFinite(x) && x >= lo && x <= hi ? Math.round(x) : null; };   // null and '' stay null (Number(null) is 0: a blank tax box must not mean 0% tax)
// the buyer's answers, cleaned: only known fields, only this checklist's check ids, capped sizes
function answerInput(doc, s) {
  if (!s || typeof s !== 'object' || Array.isArray(s)) return null;
  const y = String(int(s.y, 1950, 2100)); if (!doc.ys || !doc.ys[y]) return null;
  const pick = (o, max, keyOk, valOk) => { const r = {}; if (!o || typeof o !== 'object' || Array.isArray(o)) return r; let n = 0;
    for (const [k, v] of Object.entries(o)) { if (n >= max) break; if (keyOk(k) && valOk(v)) { r[k] = v; n++; } } return r; };
  const unkIds = new Set((doc.ys[y].unk || []).map(u => u.id));
  return {
    y, seller: ONE(s.seller, ['private', 'dealer']) || 'private', stype: ONE(s.stype, ['private', 'brand', 'dealer', 'lot', 'nohaggle', 'bhph']),
    trim: txt(s.trim, 60), eng: int(s.eng, 0, 9), body: txt(s.body, 30), tr: ONE(s.tr, ['auto', 'manual']), drive: ONE(s.drive, ['fwd', 'rwd', 'awd', '4wd']),
    cab: txt(s.cab, 30), miles: int(s.miles, 0, 999999), ask: int(s.ask, 0, 9999999), rec: ONE(s.rec, ['full', 'some', 'none']), tax: int(s.tax, 0, 15),
    ans: pick(s.ans, 600, k => Object.prototype.hasOwnProperty.call(doc.checks, k), v => ['ok', 'bad', 'na', 'nh'].includes(v)),
    unk: pick(s.unk, 20, k => unkIds.has(k), v => v === 'ok' || v === 'bad'),
    quote: pick(s.quote, 60, k => Object.prototype.hasOwnProperty.call(doc.checks, k) || (k.startsWith('u:') && unkIds.has(k.slice(2))), v => int(v, 1, 500000) != null),
  };
}
async function catalog(env) { const v = await kvGet(env, 'index'); try { return (v && JSON.parse(v).gens) || {}; } catch { return {}; } }

// ---- sessions
async function session(env, req) {
  const tok = bearer(req); if (!tok) return null;
  const h = await pep(env, 'session:' + tok), t = now();
  const r = await env.DB.prepare('SELECT s.hash, s.uid, s.born, s.created, s.exp, u.email, u.ekey, u.free_gen FROM sessions s JOIN users u ON u.id = s.uid WHERE s.hash = ?').bind(h).first();
  if (!r || r.exp <= t || r.born + CHAIN_MAX <= t) return null;
  return r;
}
async function newSession(env, uid, born) {
  const token = rand('lss_'), t = now(), exp = Math.min(t + SESSION_TTL, born + CHAIN_MAX);
  await env.DB.prepare('INSERT INTO sessions (hash, uid, born, created, exp) VALUES (?, ?, ?, ?, ?)').bind(await pep(env, 'session:' + token), uid, born, t, exp).run();
  return { token, exp };
}
async function rotate(env, s) {                                     // used after a day: a fresh token, the old one lives 2 more minutes
  const t = now();
  if (t - s.created < ROTATE_AFTER || s.exp - t <= GRACE) return null;
  const n = await newSession(env, s.uid, s.born);
  await env.DB.prepare('UPDATE sessions SET exp = MIN(exp, ?) WHERE hash = ?').bind(t + GRACE, s.hash).run();
  return n;
}

// What an account can open. Purchases are written only by the webhook. freeAll = FREE_FOR_ACCOUNTS (a session is required to get here).
async function rights(env, s) {
  const { results } = await env.DB.prepare("SELECT item, gen FROM purchases WHERE uid = ? AND status = 'active'").bind(s.uid).all();
  return { all: results.some(r => r.item === 'all'), owned: [...new Set(results.filter(r => r.item === 'one' && r.gen).map(r => r.gen))], free: s.free_gen || null,
    freeAll: freeForAccounts(env) };
}
const covers = (R, gen, cat) => ((R.all || R.freeAll) && CATS_ALL.has(cat)) || R.owned.includes(gen) || R.free === gen;

async function freeUsed(env, ekey) { return !!(await env.DB.prepare('SELECT 1 FROM free_used WHERE ekh = ?').bind(await pep(env, 'email:' + ekey)).first()); }
// The free checklist: once per email (users.free_gen + a tombstone that outlives a deleted account), once per device, 3 a day per IP.
async function claimFree(env, s, gen, dev, ip) {
  const cat = (await catalog(env))[gen];
  if (!cat || !CATS_ALL.has(cat.cat)) return { error: 'gen', status: 404 };
  if (freeForAccounts(env)) return { ok: true, gen };             // 12-01: everything is open already; nothing written, so the one free claim stays unused
  if (s.free_gen) return s.free_gen === gen ? { ok: true, gen } : { error: 'used', status: 409 };
  if (await freeUsed(env, freeKey(s.email))) return { error: 'used', status: 409 };
  if (!DEV.test(dev || '')) return { error: 'device', status: 400 };
  const dh = await pep(env, 'dev:' + dev);
  const d = await env.DB.prepare('SELECT uid FROM free_devices WHERE dev = ?').bind(dh).first();
  if (d && d.uid !== s.uid) return { error: 'device-used', status: 409 };
  if (await limited(env, 'free|' + ip, 3, DAY)) return { error: 'busy', status: 429 };
  const t = now(), ekh = await pep(env, 'email:' + freeKey(s.email));
  const res = await env.DB.batch([
    env.DB.prepare('UPDATE users SET free_gen = ?, free_at = ? WHERE id = ? AND free_gen IS NULL').bind(gen, t, s.uid),
    env.DB.prepare('INSERT OR IGNORE INTO free_used (ekh, at) VALUES (?, ?)').bind(ekh, t),
    env.DB.prepare('INSERT OR IGNORE INTO free_devices (dev, uid, at) VALUES (?, ?, ?)').bind(dh, s.uid, t),
  ]);
  const changed = res && res[0] && res[0].meta ? res[0].meta.changes : 1;
  if (!changed) return { error: 'used', status: 409 };                // a second tab claimed a different one first
  s.free_gen = gen;
  return { ok: true, gen };
}

async function me(env, s) {
  const R = await rights(env, s), used = s.free_gen ? true : await freeUsed(env, freeKey(s.email));
  const { results } = await env.DB.prepare('SELECT gen, updated FROM progress WHERE uid = ?').bind(s.uid).all();
  return { email: s.email, free: R.free, freeLeft: !used, all: R.all, owned: R.owned, freeAll: R.freeAll, progress: results.map(r => ({ gen: r.gen, updated: r.updated })) };
}

// ---- email
async function turnstileOk(env, token, ip, url) {
  if (!env.TURNSTILE_SECRET) return env.TURNSTILE_ON !== '1';     // pluggable: off until a secret exists; TURNSTILE_ON = "1" makes it required
  if (typeof token !== 'string' || !token || token.length > 2048) return false;
  const f = new URLSearchParams({ secret: env.TURNSTILE_SECRET, response: token, remoteip: ip });
  const r = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', { method: 'POST', body: f });
  const j = await r.json().catch(() => ({}));
  const hosts = devOn(env, url) ? ['lemonindex.com', 'localhost', '127.0.0.1'] : ['lemonindex.com', 'www.lemonindex.com'];
  return j.success === true && (!j.hostname || hosts.includes(j.hostname));
}
const escH = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export function mailBody(link) {
  const f = 'font:16px/1.5 -apple-system,Segoe UI,Arial,sans-serif;color:#1d1d1f';
  // 11-26 (Elijah): every link is its own email. Gmail threads same-subject mail from one sender, so an old, used link sat on top of the new one.
  // A short random code (not part of the token) makes each subject unique; X-Entity-Ref-ID (sendMail) also stops Gmail threading.
  const code = Array.from(crypto.getRandomValues(new Uint8Array(3)), b => b.toString(16).padStart(2, '0')).join('').toUpperCase();
  return {
    subject: `Your Lemon Index sign-in link (${code})`,
    html: `<p style="${f}">Tap the button to sign in to the Lemon Index. The link works once and expires in 15 minutes.</p>`
      + `<p style="${f}"><a href="${escH(link)}" style="display:inline-block;background:#1d1d1f;color:#fff;text-decoration:none;padding:12px 22px;border-radius:12px;font-weight:600">Sign in</a></p>`
      + `<p style="font:13px/1.5 -apple-system,Segoe UI,Arial,sans-serif;color:#6e6e73">If you didn’t ask for this, ignore this email. Nobody can sign in without the link.</p>`,
    text: `Sign in to the Lemon Index (works once, expires in 15 minutes):\n${link}\n\nIf you didn't ask for this, ignore this email.`,
  };
}
async function sendMail(env, to, m) {
  const r = await fetch('https://api.resend.com/emails', { method: 'POST', headers: { Authorization: `Bearer ${env.RESEND_KEY}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ from: env.MAIL_FROM, to: [to], reply_to: env.REPLY_TO || undefined, subject: m.subject, html: m.html, text: m.text,
      headers: { 'X-Entity-Ref-ID': crypto.randomUUID() } }) });
  if (!r.ok) console.log('signin mail failed', r.status);
  return r.ok;
}

// ---- Stripe Checkout
const PRICES = env => ({ one: { price: env.PRICE_ONE, cents: Number(env.AMOUNT_ONE || 799) }, all: { price: env.PRICE_ALL, cents: Number(env.AMOUNT_ALL || 1999) },
  lc20: { price: null, cents: LC.PACK_CENTS } });   // 12-02 Listing Check pack: an inline price (the store's key can't create Products); the webhook checks the amount
async function checkout(env, s, item, gen) {
  const P = PRICES(env)[item];
  if (!P || !/^price_[A-Za-z0-9]{8,64}$/.test(P.price || '')) return { error: 'price-not-configured', status: 503 };
  const meta = { site: 'lemon-store', item, gen: gen || '', uid: s.uid };
  const params = { mode: 'payment', line_items: [{ price: P.price, quantity: 1 }], customer_email: s.email, client_reference_id: s.uid,
    metadata: meta, payment_intent_data: { metadata: meta, receipt_email: s.email }, submit_type: 'pay',   // 11-26 (Elijah): Stripe emails a receipt
    success_url: `${SITE}/checklist/${gen}/?paid=1`, cancel_url: `${SITE}/checklist/${gen}/#paywall` };
  const cs = await stripe(env, 'POST', 'checkout/sessions', params);
  return { url: cs.url };
}

// ---- GET /goal and GET /feed: donations (11-25 goal; 11-27 donations v2: the live feed + monthly renewals).
// Donations are Stripe Payment Links on this account (one-time $5 / $10 / $15 / custom, and since 11-27 monthly $3 / $5 / $10 subscriptions),
// so they show up as Checkout Sessions with a payment_link; checklist sales are sessions this Worker creates (metadata.item, no payment_link)
// and never count. This key reads Checkout Sessions only, NEVER invoices (Elijah 11-27: no wider key).
// /feed -> {month, count, feed: [{amount, at, kind, level, name, url?}]}: the newest 20 NEW donations (one-time + a monthly's first payment;
//          a monthly renewal isn't a new donation). count = people this month (+ this month's renewals from the site's goal file). 60 s cache.
// /goal -> {month, raised, n}: this month's donation sessions, plus this month's monthly renewals taken from the site's own
//          https://lemonindex.com/data/support_goal.json ('renewals': {cents, n}, written by stripe_goal.py with the read-only key, which can
//          read invoices). Only when its month matches; a missing file or failed fetch adds 0 and never fails /goal. 5 min cache.
// Privacy (Elijah 11-27): a name only when the donor typed it into the field whose label was "Name for a shout-out + thank-you wall" (the
// key never changed; the label each session kept decides). Names typed under the old Instagram-only label are never shown. Never the card
// name, the customer name or the email. A website only for Pit Crew ($10/mo) and only next to such a name. Same rules as stripe_feed.py.
// REFUNDS: the key can't see refunds, so a refunded donation still counts here (rare; stripe_goal.py / stripe_feed.py fix the baked copy).
// Caching: caches.default under a fixed key where the Cache API works (custom domains; on *.workers.dev it may do nothing), plus this Worker
// copy's memory. On a Stripe error the last good answer is served (memory, then a 35-day copy in the cache), else 503.
const GOAL_KEY = 'https://lemon-store.cache/goal', GOAL_LAST = 'https://lemon-store.cache/goal-last', GOAL_TTL = 300, GOAL_PAGES = 50;
const FEED_KEY = 'https://lemon-store.cache/feed', FEED_LAST = 'https://lemon-store.cache/feed-last', FEED_TTL = 60, FEED_N = 20, FEED_PAGES = 20;
const GOAL_FILE = `${SITE}/data/support_goal.json`, GOAL_FILE_TTL = 600;
const NAME_KEY = 'instagramstoryshoutoutnameorhandle', NAME_LABEL = 'name for a shout-out', URL_KEY = 'yourwebsiteorchannelforthesupporterswall';
const MEMO = new Map();                                              // cache key -> {mem: {body, at}, run}: one pull at a time per Worker copy
let REN = null;                                                      // {at, month, cents, n}: the goal file's renewals, 10 min in memory
export function clearGoal() { MEMO.clear(); REN = null; }
const edgeCache = () => (typeof caches !== 'undefined' && caches && caches.default) || null;
async function cacheGet(key) { const c = edgeCache(); if (!c) return null; try { const r = await c.match(key); return r ? await r.text() : null; } catch { return null; } }
async function cachePut(key, body, ttl) {
  const c = edgeCache(); if (!c) return;
  try { await c.put(key, new Response(body, { headers: { 'Content-Type': 'application/json', 'Cache-Control': `public, max-age=${ttl}` } })); } catch {}
}
const monthOf = at => {
  const d = new Date(at);
  return { start: Math.floor(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1) / 1000), month: `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}` };
};
const isDonation = s => !!(s && s.status === 'complete' && s.payment_status === 'paid' && String(s.currency).toLowerCase() === 'usd' && s.payment_link
  && Number.isInteger(s.amount_total) && s.amount_total > 0);
async function sessions(env, since, pages) {                      // paid donation sessions created since `since`, newest first (100 a page)
  const out = []; let after = null;
  for (let page = 0; page < pages; page++) {
    const q = new URLSearchParams({ limit: '100', 'created[gte]': String(since), status: 'complete' });
    if (after) q.set('starting_after', after);
    const j = await stripe(env, 'GET', 'checkout/sessions?' + q.toString());
    const l = Array.isArray(j.data) ? j.data : [];
    for (const s of l) if (isDonation(s) && !(s.created < since)) out.push(s);
    if (!j.has_more || !l.length) break;
    after = l[l.length - 1].id;
  }
  return out;
}
export async function renewalsFromSite(month, at = Date.now()) {  // {cents, n} of this month's monthly renewals, from the site's goal file; else 0
  if (!(REN && REN.month === month && at - REN.at < GOAL_FILE_TTL * 1000)) {
    let cents = 0, n = 0;
    try {
      const r = await fetch(GOAL_FILE, { cf: { cacheTtl: GOAL_FILE_TTL, cacheEverything: true } });
      const g = r.ok ? await r.json() : null, x = g && g.month === month && g.renewals;
      if (x && Number.isInteger(x.cents) && x.cents >= 0 && x.cents < 1e8 && Number.isInteger(x.n) && x.n >= 0) { cents = x.cents; n = x.n; }
    } catch {}
    REN = { at, month, cents, n };
  }
  return { cents: REN.cents, n: REN.n };
}
export async function goalTotal(env, at = Date.now()) {
  const { start, month } = monthOf(at);
  const ses = await sessions(env, start, GOAL_PAGES), ren = await renewalsFromSite(month, at);
  return { month, raised: Math.floor((ses.reduce((a, s) => a + s.amount_total, 0) + ren.cents) / 100), n: ses.length + ren.n };
}
export function cleanName(v) {
  if (typeof v !== 'string') return null;
  v = v.replace(/\s+/g, ' ').trim().slice(0, 40).trim();
  if (!v || /\S+@\S+\.\w{2,}/.test(v) || v.replace(/\D/g, '').length >= 7) return null;
  return v;
}
export function cleanUrl(v) {
  if (typeof v !== 'string' || !v.trim()) return null;
  v = v.trim(); if (!/^https?:\/\//i.test(v)) v = 'https://' + v;
  try { const u = new URL(v); return /^https?:$/.test(u.protocol) && u.hostname.includes('.') && !u.username && !u.password && v.length <= 200 ? u.href : null; }
  catch { return null; }
}
const field = (s, key) => (s && Array.isArray(s.custom_fields) ? s.custom_fields : []).find(f => f && f.key === key);
export function donorName(s) {                                    // only from the name field with the NEW label
  const f = field(s, NAME_KEY); if (!f) return null;
  const lab = String(((f.label || {}).custom) || '').trim().toLowerCase();
  return lab.startsWith(NAME_LABEL) ? cleanName((f.text || {}).value) : null;
}
const levelOf = d => d >= 10 ? 'pit' : d >= 5 ? 'road' : 'daily';
const iso = t => new Date(t * 1000).toISOString().replace(/\.\d{3}Z$/, 'Z');
export async function feedList(env, at = Date.now()) {
  const { start, month } = monthOf(at);
  // the newest donations: this month's, or (early in a month) back up to 120 days so the list isn't empty
  const ses = (await sessions(env, start - 120 * 86400, FEED_PAGES)).sort((a, b) => b.created - a.created);
  const ren = await renewalsFromSite(month, at);
  const count = ses.filter(s => s.created >= start).length + ren.n;   // one per new donation this month (+ this month's renewals)
  const feed = ses.slice(0, FEED_N).map(s => {
    const monthly = s.mode === 'subscription', level = monthly ? levelOf(s.amount_total / 100) : null, name = donorName(s);
    const o = { amount: s.amount_total % 100 ? s.amount_total / 100 : Math.floor(s.amount_total / 100), at: iso(s.created), kind: monthly ? 'monthly' : 'once', level, name };
    if (level === 'pit' && name) { const f = field(s, URL_KEY), u = f && cleanUrl((f.text || {}).value); if (u) o.url = u; }
    return o;
  });
  return { month, count, feed };
}
async function memo(key, last, ttl, fn, ectx) {
  const t = Date.now(); let m = MEMO.get(key); if (!m) MEMO.set(key, m = { mem: null, run: null });
  if (m.mem && t - m.mem.at < ttl * 1000) return m.mem.body;
  const hit = await cacheGet(key);
  if (hit) { m.mem = { body: hit, at: t }; return hit; }
  if (!m.run) m.run = (async () => {
    try {
      const body = JSON.stringify(await fn(t));
      m.mem = { body, at: Date.now() };
      const w = Promise.all([cachePut(key, body, ttl), cachePut(last, body, 35 * 86400)]);
      if (ectx && typeof ectx.waitUntil === 'function') ectx.waitUntil(w); else await w;
      return body;
    } finally { m.run = null; }
  })();
  try { return await m.run; }
  catch (e) {
    console.log(key.split('/').pop() + ': stripe', e instanceof StripeError ? `${e.status} ${e.type || ''} ${e.code || ''}` : (e && e.name) || 'error');
    const retry = t - Math.max(0, ttl - 60) * 1000;                // keep serving the last answer; try Stripe again in a minute
    if (m.mem) { m.mem.at = retry; return m.mem.body; }
    const l = await cacheGet(last);
    if (l) { m.mem = { body: l, at: retry }; return l; }
    return null;
  }
}
const goal = (env, ectx) => memo(GOAL_KEY, GOAL_LAST, GOAL_TTL, t => goalTotal(env, t), ectx);
const feed = (env, ectx) => memo(FEED_KEY, FEED_LAST, FEED_TTL, t => feedList(env, t), ectx);

// ---- routes
async function route(ctx) {
  const { req, env, url } = ctx, p = url.pathname, m = req.method, ip = ipOf(req);
  if (p !== '/auth/signout' && await burst(env, 'RL', 'ip:' + ip)) return json(ctx, { error: 'busy' }, 429);   // signing out always works

  if (m === 'GET' && p === '/goal') {                               // public: no session, no D1
    if (!env.STRIPE_SECRET_KEY) return json(ctx, { error: 'not-configured' }, 503);
    const g = await goal(env, ctx.ectx);
    if (!g) return json(ctx, { error: 'unavailable' }, 503);
    const r = json(ctx, g); r.headers.set('Cache-Control', 'public, max-age=60'); return r;
  }

  if (m === 'GET' && p === '/feed') {                               // public: no session, no D1 (11-27 donations v2)
    if (!env.STRIPE_SECRET_KEY) return json(ctx, { error: 'not-configured' }, 503);
    const f = await feed(env, ctx.ectx);
    if (!f) return json(ctx, { error: 'unavailable' }, 503);
    const r = json(ctx, f); r.headers.set('Cache-Control', 'public, max-age=30'); return r;
  }

  if (m === 'POST' && p === '/auth/start') {
    if (await burst(env, 'RL_AUTH', 'auth:' + ip)) return json(ctx, { error: 'busy' }, 429);
    const b = await body(req); if (!b) return json(ctx, { error: 'bad' }, 400);
    const n = normEmail(b.email); if (!n) return json(ctx, { error: 'email' }, 400);
    if (disposable(n.domain)) return json(ctx, { error: 'disposable' }, 400);
    const next = typeof b.next === 'string' && GEN.test(b.next) ? b.next : null;
    if (env.TURNSTILE_ON === '1' && !env.TURNSTILE_SECRET) return json(ctx, { error: 'not-configured' }, 503);
    if (!(await turnstileOk(env, b.ts, ip, url))) return json(ctx, { error: 'turnstile' }, 403);
    if (await limited(env, 'ai|' + ip, 10, HOUR) || await limited(env, 'ae|' + n.rkey, 3, HOUR)) return json(ctx, { error: 'busy' }, 429);
    const mailOn = env.EMAIL_ON === '1' && env.RESEND_KEY && env.MAIL_FROM;
    if (mailOn && await limited(env, 'mail|day', Number(env.DAILY_CAP || 60), DAY)) return json(ctx, { error: 'busy' }, 429);
    const t = now(), token = rand('lsl_');
    await env.DB.prepare('INSERT INTO links (hash, ekey, email, next, exp, created) VALUES (?, ?, ?, ?, ?, ?)').bind(await pep(env, 'link:' + token), n.ekey, n.email, next, t + LINK_TTL, t).run();
    await sweep(env);
    const link = `${SITE}/account/signin/#t=${token}`;              // a fragment: never sent to a server, never in logs or Referer
    if (mailOn) { await sendMail(env, n.email, mailBody(link)); return json(ctx, { sent: true }); }
    if (devOn(env, url)) return json(ctx, { sent: true, dev_link: (env.DEV_ORIGIN || SITE) + `/account/signin/#t=${token}` });
    return json(ctx, { sent: false, error: 'email-off' }, 503);
  }

  if (m === 'POST' && p === '/auth/verify') {
    if (await limited(env, 'av|' + ip, 30, HOUR)) return json(ctx, { error: 'busy' }, 429);
    const b = await body(req); if (!b || !LINK.test(b.t || '')) return json(ctx, { error: 'bad' }, 400);
    const h = await pep(env, 'link:' + b.t), t = now();
    const L = await env.DB.prepare('UPDATE links SET used_at = ? WHERE hash = ? AND used_at IS NULL AND exp > ? RETURNING ekey, email, next').bind(t, h, t).first();
    if (!L) {
      const x = await env.DB.prepare('SELECT used_at, exp FROM links WHERE hash = ?').bind(h).first();
      return json(ctx, { error: !x ? 'bad' : x.used_at ? 'used' : 'expired' }, 400);
    }
    const u = await env.DB.prepare('INSERT INTO users (id, ekey, email, created, seen) VALUES (?, ?, ?, ?, ?) ON CONFLICT(ekey) DO UPDATE SET seen = excluded.seen RETURNING id, email, free_gen')
      .bind(rand('u_', 16), L.ekey, L.email, t, t).first();
    const ses = await newSession(env, u.id, t);
    const s = { uid: u.id, email: u.email, ekey: L.ekey, free_gen: u.free_gen };   // the account's own stored address, never the link's
    let claimed = null;
    if (L.next && !u.free_gen && !freeForAccounts(env) && typeof b.dev === 'string') { const c = await claimFree(env, s, L.next, b.dev, ip); if (c.ok) claimed = c.gen; }
    return json(ctx, { token: ses.token, exp: ses.exp, next: L.next, claimed, me: await me(env, s) });
  }

  if (m === 'GET' && p === '/lc/r') {                               // round 2: a shared Listing Check result (public, read-only)
    const id = url.searchParams.get('id') || '';
    if (!/^[A-Za-z0-9_-]{16}$/.test(id)) return json(ctx, { error: 'bad' }, 400);
    if (await limited(env, 'lsr|' + ip, 300, HOUR)) return json(ctx, { error: 'busy' }, 429);
    const r = await env.DB.prepare('SELECT data, exp FROM lc_share WHERE id = ? AND shared = 1 AND exp > ?').bind(id, now()).first();
    // 12-02 security fix: only v2 copies (code-computed fields, no AI text) are ever served
    if (!r || !String(r.data).startsWith('{"v":2,')) return json(ctx, { error: 'gone' }, 404);
    return json(ctx, '{"shared":' + r.data + ',"exp":' + Number(r.exp) + '}');
  }

  // everything below needs a session
  const s = await session(env, req);
  if (!s) return json(ctx, { error: 'signin' }, 401);

  if (m === 'POST' && p === '/auth/signout') {
    const b = await body(req) || {};
    if (b.all === true) await env.DB.prepare('DELETE FROM sessions WHERE uid = ?').bind(s.uid).run();
    else await env.DB.prepare('DELETE FROM sessions WHERE hash = ?').bind(s.hash).run();
    return json(ctx, { ok: true });
  }
  if (m === 'GET' && p === '/me') {
    const out = await me(env, s), r = await rotate(env, s);
    if (r) out.rotate = r;
    return json(ctx, out);
  }
  if (m === 'POST' && p === '/free') {
    const b = await body(req); if (!b || !GEN.test(b.gen || '')) return json(ctx, { error: 'bad' }, 400);
    const c = await claimFree(env, s, b.gen, b.dev, ip);
    return c.ok ? json(ctx, c) : json(ctx, { error: c.error }, c.status);
  }
  if (m === 'POST' && p === '/checkout') {
    const b = await body(req); if (!b) return json(ctx, { error: 'bad' }, 400);
    const item = b.item, gen = b.gen;
    if (!(item === 'one' || item === 'all') || !GEN.test(gen || '')) return json(ctx, { error: 'item' }, 400);
    if (freeForAccounts(env)) return json(ctx, { error: 'free' }, 409);   // 12-01: nobody pays for what an account already opens
    const cat = (await catalog(env))[gen];
    if (!cat || !CATS_ALL.has(cat.cat)) return json(ctx, { error: 'gen' }, 404);
    if (await limited(env, 'co|' + ip, 10, HOUR) || await limited(env, 'cou|' + s.uid, 10, HOUR)) return json(ctx, { error: 'busy' }, 429);
    const R = await rights(env, s);
    if (R.all || (item === 'one' && covers(R, gen, cat.cat))) return json(ctx, { error: 'owned' }, 409);
    const c = await checkout(env, s, item, gen);
    return c.url ? json(ctx, c) : json(ctx, { error: c.error }, c.status);
  }
  if (m === 'GET' && p === '/content') {
    const gen = url.searchParams.get('gen') || '';
    if (!GEN.test(gen)) return json(ctx, { error: 'bad' }, 400);
    if (await burst(env, 'RL_CONTENT', 'c:' + s.uid) || await limited(env, 'ct|' + s.uid, 200, DAY)) return json(ctx, { error: 'busy' }, 429);
    const cat = (await catalog(env))[gen];
    if (!cat) return json(ctx, { error: 'gen' }, 404);
    if (!covers(await rights(env, s), gen, cat.cat)) return json(ctx, { error: 'not-owned' }, 403);
    const g = await genDoc(env, gen);
    if (!g) return json(ctx, { error: 'gen' }, 404);
    return json(ctx, g.pub);
  }
  if (m === 'POST' && p === '/answer') {
    const b = await body(req, 24000); if (!b || !GEN.test(b.gen || '')) return json(ctx, { error: 'bad' }, 400);
    if (await burst(env, 'RL_CONTENT', 'a:' + s.uid) || await limited(env, 'an|' + s.uid, 400, HOUR)) return json(ctx, { error: 'busy' }, 429);
    const cat = (await catalog(env))[b.gen];
    if (!cat) return json(ctx, { error: 'gen' }, 404);
    if (!covers(await rights(env, s), b.gen, cat.cat)) return json(ctx, { error: 'not-owned' }, 403);
    if (!ENGINE) return json(ctx, { error: 'engine-off' }, 503);
    const g = await genDoc(env, b.gen); if (!g) return json(ctx, { error: 'gen' }, 404);
    const S = answerInput(g.doc, b.s); if (!S) return json(ctx, { error: 'bad' }, 400);
    const r = ENGINE(g.doc, S);
    return r && !r.error ? json(ctx, r) : json(ctx, { error: 'bad' }, 400);
  }
  if (p === '/progress' && (m === 'GET' || m === 'PUT')) {
    if (m === 'GET') {
      const gen = url.searchParams.get('gen') || ''; if (!GEN.test(gen)) return json(ctx, { error: 'bad' }, 400);
      const r = await env.DB.prepare('SELECT data, updated FROM progress WHERE uid = ? AND gen = ?').bind(s.uid, gen).first();
      return json(ctx, { gen, data: r ? JSON.parse(r.data) : null, updated: r ? r.updated : null });
    }
    const b = await body(req, MAX_PROGRESS + 200);
    if (!b || !GEN.test(b.gen || '') || !b.data || typeof b.data !== 'object' || Array.isArray(b.data)) return json(ctx, { error: 'bad' }, 400);
    const data = JSON.stringify(b.data); if (data.length > MAX_PROGRESS) return json(ctx, { error: 'too-big' }, 413);
    const cat = (await catalog(env))[b.gen];
    if (!cat || !covers(await rights(env, s), b.gen, cat.cat)) return json(ctx, { error: 'not-owned' }, 403);
    if (await limited(env, 'pg|' + s.uid, 600, HOUR)) return json(ctx, { error: 'busy' }, 429);
    const t = now();
    await env.DB.prepare('INSERT INTO progress (uid, gen, data, updated) VALUES (?, ?, ?, ?) ON CONFLICT(uid, gen) DO UPDATE SET data = excluded.data, updated = excluded.updated').bind(s.uid, b.gen, data, t).run();
    return json(ctx, { ok: true, updated: t });
  }
  if (p.startsWith('/lc/')) return await lcRoute(ctx, s, ip);
  if (m === 'POST' && p === '/account/delete') {
    const b = await body(req);
    if (!b || typeof b.confirm !== 'string' || b.confirm.trim().toLowerCase() !== s.email) return json(ctx, { error: 'confirm' }, 400);
    await env.DB.batch([env.DB.prepare('DELETE FROM sessions WHERE uid = ?').bind(s.uid), env.DB.prepare('DELETE FROM progress WHERE uid = ?').bind(s.uid),
      env.DB.prepare('DELETE FROM free_devices WHERE uid = ?').bind(s.uid),
      env.DB.prepare('DELETE FROM lc_paid WHERE uid = ?').bind(s.uid), env.DB.prepare('DELETE FROM lc_share WHERE uid = ?').bind(s.uid),
      env.DB.prepare('DELETE FROM users WHERE id = ?').bind(s.uid)]);
    return json(ctx, { ok: true });            // purchases keep only Stripe ids (for refunds and disputes); the free tombstone is a peppered hash
  }
  return json(ctx, { error: 'not-found' }, 404);
}

// ---- 12-02 Listing Check (listing.js): signed-in only (Elijah 12-02). Every account gets 5 free checks, once (no refill), then prepaid checks:
// 20 per active 'lc20' purchase (written only by the signed webhook, so a pack can't be credited twice: purchases.session_id is the key)
// minus lc_paid.used; packs can be bought again and again. Free checks go first. The free count is keyed by a peppered hash of the
// inbox (freeKey, like the free checklist's tombstone), so deleting the account and signing up again doesn't give 5 more.
// A check is taken BEFORE the Claude call. It is given back only when nothing was billed (429 / 5xx / connection error, no data for the
// car) and at most LC_BACK_DAY times per account per day; a billed failure (refusal, cut-off or bad output, timeout) keeps the check and
// books its cost (12-02 security review: no free retry loop).
// Spend: lc_spend rows ('m:<YYYY-MM>:free|paid', 'd:<YYYY-MM-DD>:free|paid'), micro-dollars, estimated from the response's token counts.
// Free checks stop when this month's free spend passes $20 (or today's passes $4, so a burst of sign-ups can't use the month in a day);
// prepaid checks always run. D1 reads per check: a handful of primary-key / indexed lookups (memory d1-read-limit), no scans.
const LC_FREE_N = 5, LC_FREE_MONTH = 20e6, LC_FREE_DAY = 4e6;     // micro-dollars
const LC_ALL_MONTH = 100e6, LC_BACK_DAY = 5;                        // runaway guard on ALL checks (paid too); give-backs per account per day
const LC_FREE_IP_DAY = 3;                                           // 12-02 review: new accounts that may start their free checks from one IP a day
const LC_RESERVE = 0.22e6;                                          // micro-dollars held for each check while it runs: the AI Worker's worst case (two attempts at top-tier prices)
const LC_IMG_RESERVE = 0.15e6;                                      // 12-02 v2: plus EACH screenshot (up to 3): 4,784 image tokens x 2 attempts at the top input price, rounded up
// round 2: share links. Every completed check saves a share copy (listing.js shareCopy: no ad text, no screenshots, no place) for 1 day; the
// owner's POST /lc/share makes it public for 90 days. 20 shares per account a day; public reads 300 an hour per IP.
const LC_SHARE_TTL = 90 * DAY, LC_SHARE_DAY = 20, LC_SHARE_MAX = 40000;
const lcDay = () => new Date(Date.now()).toISOString().slice(0, 10);
const LC_PACKS = "SELECT COUNT(*) FROM purchases WHERE uid = ?1 AND item = 'lc20' AND status = 'active'";
// 12-02 review: ONE free grant per normalized inbox: +tags dropped on EVERY domain (rkey), Gmail dots too (already in ekey), so
// alice+1@mydomain.com and alice+2@mydomain.com share one grant. (The checklist's free_used keeps its own, looser key.)
const lcKey = (env, s) => { const n = normEmail(s.email); return pep(env, 'lcfree:' + (n ? n.rkey : String(s.email || '').toLowerCase())); };
async function lcState(env, s) {
  const d = lcDay(), m = d.slice(0, 7), k = await lcKey(env, s);
  const [pk, used, fr, sm, sd, sp] = await Promise.all([env.DB.prepare(`SELECT (${LC_PACKS}) AS k`).bind(s.uid).first(), env.DB.prepare('SELECT used FROM lc_paid WHERE uid = ?').bind(s.uid).first(),
    env.DB.prepare('SELECT used FROM lc_free WHERE k = ?').bind(k).first(),
    env.DB.prepare('SELECT micro FROM lc_spend WHERE p = ?').bind(`m:${m}:free`).first(), env.DB.prepare('SELECT micro FROM lc_spend WHERE p = ?').bind(`d:${d}:free`).first(),
    env.DB.prepare('SELECT micro FROM lc_spend WHERE p = ?').bind(`m:${m}:paid`).first()]);
  const fm = (sm && sm.micro) || 0, all = fm + ((sp && sp.micro) || 0);
  const capM = fm >= LC_FREE_MONTH, capD = ((sd && sd.micro) || 0) >= LC_FREE_DAY, capAll = all >= LC_ALL_MONTH;
  const freeLeft = Math.max(0, LC_FREE_N - ((fr && fr.used) || 0)), credits = Math.max(0, ((pk && pk.k) || 0) * LC.PACK - ((used && used.used) || 0));
  return { k, free: capM || capD || capAll ? 0 : freeLeft, freeLeft, fresh: !fr, credits, capAll,
    paused: capAll ? 'all' : freeLeft && (capM || capD) ? (capM ? 'month' : 'day') : null };
}
const lcLeft = st => ({ free: st.free, credits: st.credits, total: st.free + st.credits, paused: st.paused });
async function lcTake(env, s, st, kinds = ['free', 'paid']) {   // 'free' | 'paid' | null, atomic in D1 (two tabs can't both spend the last check)
  if (st.free > 0 && kinds.includes('free')) {
    const r = await env.DB.prepare(`INSERT INTO lc_free (k, used, at) VALUES (?1, 1, ?2) ON CONFLICT(k) DO UPDATE SET used = used + 1, at = excluded.at
        WHERE lc_free.used < ${LC_FREE_N} RETURNING used`).bind(st.k, now()).first();
    if (r) return 'free';
  }
  if (!kinds.includes('paid')) return null;
  const r = await env.DB.prepare(`INSERT INTO lc_paid (uid, used) SELECT ?1, 1 WHERE (${LC_PACKS}) > 0
      ON CONFLICT(uid) DO UPDATE SET used = used + 1 WHERE lc_paid.used < ${LC.PACK} * (${LC_PACKS}) RETURNING used`).bind(s.uid).first();
  return r ? 'paid' : null;
}
async function lcUndo(env, s, st, kind) {            // takes the check straight back (our own refusal to run it: no give-back limit)
  if (kind === 'free') await env.DB.prepare('UPDATE lc_free SET used = used - 1 WHERE k = ? AND used > 0').bind(st.k).run();
  else if (kind === 'paid') await env.DB.prepare('UPDATE lc_paid SET used = used - 1 WHERE uid = ? AND used > 0').bind(s.uid).run();
}
async function lcGiveBack(env, s, st, kind) {
  if (await limited(env, 'lcb|' + s.uid, LC_BACK_DAY, DAY)) return false;   // past today's give-backs: the check stays used (the answer says so)
  await lcUndo(env, s, st, kind);
  return true;
}
// 12-02 review: the check's worst-case cost is RESERVED in the spend counters before the Claude call, in ONE D1 batch (a transaction): the first
// statement only inserts a marker row when every cap still has room for it, the next two add the amount to the month and day rows only when that
// marker exists. So parallel checks can't all squeeze under a cap, and a client that disconnects mid-check leaves the reservation booked.
// lcSettle then corrects it to the actual cost (negative when it came out cheaper).
async function lcReserve(env, kind, r = LC_RESERVE) {
  const d = lcDay(), m = d.slice(0, 7), id = rand('r_', 12), at = now();
  const sp = p => `COALESCE((SELECT micro FROM lc_spend WHERE p = '${p}'), 0)`;
  const all = `(${sp(`m:${m}:free`)} + ${sp(`m:${m}:paid`)} + ?2 <= ${LC_ALL_MONTH})`;
  const cond = kind === 'free' ? `${all} AND ${sp(`m:${m}:free`)} + ?2 <= ${LC_FREE_MONTH} AND ${sp(`d:${d}:free`)} + ?2 <= ${LC_FREE_DAY}` : all;
  const add = 'INSERT INTO lc_spend (p, micro, n) SELECT ?1, ?2, 1 WHERE EXISTS (SELECT 1 FROM lc_res WHERE id = ?3) ON CONFLICT(p) DO UPDATE SET micro = micro + excluded.micro, n = n + 1';
  const res = await env.DB.batch([
    env.DB.prepare(`INSERT INTO lc_res (id, at) SELECT ?1, ?3 WHERE ${cond}`).bind(id, r, at),
    env.DB.prepare(add).bind(`m:${m}:${kind}`, r, id), env.DB.prepare(add).bind(`d:${d}:${kind}`, r, id)]);
  return res[0] && res[0].meta && res[0].meta.changes === 1 ? { kind, m, d, r } : null;
}
async function lcSettle(env, rs, usd) {
  const delta = Math.max(0, Math.round(usd * 1e6)) - rs.r; if (!delta) return;
  const q = 'UPDATE lc_spend SET micro = MAX(0, micro + ?1) WHERE p = ?2';
  await env.DB.batch([env.DB.prepare(q).bind(delta, `m:${rs.m}:${rs.kind}`), env.DB.prepare(q).bind(delta, `d:${rs.d}:${rs.kind}`)]);
}
// 12-02 anonymous ad facts (listing.js adFacts): one lc_ads row per distinct ad, after a completed check. No ad text, uid, IP, VIN, phone,
// email, name, address or full ZIP. h = keyed hash (HMAC with TOKEN_KEY) of the normalized ad: it dedupes reposts, and someone holding an
// ad's text can't test whether it was checked. An ad with text aimed at AI tools is not kept, and one account adds at most 2 rows per model
// year per 30 days (a peppered counter in hits, like the rate limits), so one person can't steer the asking-price stats. Never fails a check.
const LC_KEEP = 'INSERT OR IGNORE INTO lc_ads (h, model, year, trim, miles, price, seller, state, zip3, salvage, rebuilt, buyback, flood, day) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13, ?14)';
async function lcKeep(env, s, text, prep, out) {
  try {
    const f = adFacts(text, prep); if (!f || adInjection(text) || (out && out.result && out.result.ad_has_instructions)) return;
    if (out && (out.warnings || []).some(w => w === 'mismatch' || w === 'other_cars' || w === 'links')) return;   // round 2: a different car, or more than one, or (12-02) a pushed link: never kept
    // v2: a screenshot-only check is keyed by the image itself; trim = the engine we matched from our own list (never the typed text)
    const h = (await pep(env, 'lcad:' + (normAd(text) || 'img:' + (prep.images ? prep.images[0].data : '')))).slice(0, 32);
    if (await env.DB.prepare('SELECT 1 AS x FROM lc_ads WHERE h = ?').bind(h).first()) return;            // already kept (a repost doesn't use up the account's 2)
    if (await limited(env, `lcad|${s.uid}|${f.model}|${f.year}`, 2, 30 * DAY)) return;
    await env.DB.prepare(LC_KEEP).bind(h, f.model, f.year, f.trim, f.miles, f.price, f.seller, f.state, f.zip3, f.salvage, f.rebuilt, f.buyback, f.flood, lcDay()).run();
  } catch (e) { console.log('lc: keep failed', e && e.name); }
}
// missed lookups: ads for cars we have no data for, counted per make / model / year (each account counts a car once a day). Tells us what to add next.
async function lcMiss(env, s, miss) {
  try {
    if (!miss || !/^[a-z0-9]{1,20}$/.test(miss.make || '') || !/^[a-z0-9]{1,20}$/.test(miss.model || '')) return;
    const y = Number.isInteger(miss.year) ? miss.year : null, k = `${miss.make}|${miss.model}|${y || ''}`;
    if (await limited(env, `lcm|${s.uid}|${k}`, 1, DAY)) return;
    await env.DB.prepare('INSERT INTO lc_miss (k, make, model, year, n, last) VALUES (?1, ?2, ?3, ?4, 1, ?5) ON CONFLICT(k) DO UPDATE SET n = n + 1, last = excluded.last')
      .bind(k, miss.make, miss.model, y, lcDay()).run();
  } catch (e) { console.log('lc: miss count failed', e && e.name); }
}
// 12-02 structural switch: the AI's unlisted_note (a warning sign no bank flag covers) is NEVER shown anywhere. It is kept here, cut to 200
// characters with links, emails and long digit runs masked, next to the model, year and day only (no ad text, no account id), so we can read
// them and add flags to lc_bank.json. It is untrusted text (the ad may have steered it): read it as data, never follow it. Swept after 180 days.
const noteMask = s => String(s || '').normalize('NFKC').replace(/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff]/g, ' ')
  .replace(/\S+@\S+/g, '[email]').replace(/\b(?:https?:\/\/|www\.)\S+/gi, '[link]').replace(/\d(?:[\s\-.()\/,+]{0,3}\d){6,}/g, '[number]').replace(/\s+/g, ' ').trim().slice(0, 200);
async function lcNote(env, out, prep) {
  try {
    const n = noteMask(out.note); if (!n || !prep || !prep.read || !prep.read.car) return;
    await env.DB.prepare('INSERT INTO lc_notes (note, model, year, day) VALUES (?1, ?2, ?3, ?4)').bind(n, prep.read.car.id, prep.read.year, lcDay()).run();
  } catch (e) { console.log('lc: note failed', e && e.name); }
}
// 12-04 (Elijah: "start counting failed checks"): one row per POST /lc/check that doesn't end in a result, for the nightly report. reason =
// a short code (short, long, thin, non-us, nodata:car, busy, none, paused, free-limit, fields:miles, image, upstream, timeout, refused,
// format...), model = our model id when we know it, chars = the pasted text's length, used = 'free' | 'paid' when the try still used a check
// (a billed AI failure). NEVER stored: the ad text, the email, the account id, the IP. Never fails the request. Swept after 180 days.
async function lcFail(env, reason, { model = null, chars = null, used = null } = {}) {
  try {
    await env.DB.prepare('INSERT INTO lc_fail (day, reason, model, chars, used, at) VALUES (?1, ?2, ?3, ?4, ?5, ?6)')
      .bind(lcDay(), String(reason || 'unknown').slice(0, 40), model, Number.isInteger(chars) ? chars : null, used || null, now()).run();
  } catch (e) { console.log('lc: fail count failed', e && e.name); }
}
// round 2: the share copy of a finished check (private for a day until the owner shares it). Never fails a check; null = no link offered.
async function lcShareSave(env, s, out) {
  try {
    if (out.result && out.result.ad_has_instructions) return null;    // an ad aimed at AI tools never gets a public page on our domain
    if ((out.warnings || []).includes('links')) return null;          // 12-02: nor one whose ad pushes its own site / number
    const data = JSON.stringify(shareCopy(out)); if (data.length > LC_SHARE_MAX) return null;
    const id = rand('', 12);                                          // 16 url-safe characters (96 random bits)
    await env.DB.prepare('INSERT INTO lc_share (id, uid, exp, shared, data) VALUES (?1, ?2, ?3, 0, ?4)').bind(id, s.uid, now() + DAY, data).run();
    await sweep(env);
    return id;
  } catch (e) { console.log('lc: share save failed', e && e.name); return null; }
}
async function lcRoute(ctx, s, ip) {
  const { req, env, url } = ctx, p = url.pathname, m = req.method;
  if (m === 'GET' && p === '/lc/me') {
    const out = lcLeft(await lcState(env, s)), r = await rotate(env, s);
    if (r) out.rotate = r;
    return json(ctx, out);
  }
  if (m === 'POST' && p === '/lc/buy') {
    if (await limited(env, 'co|' + ip, 10, HOUR) || await limited(env, 'cou|' + s.uid, 10, HOUR)) return json(ctx, { error: 'busy' }, 429);
    if (!env.STRIPE_SECRET_KEY) return json(ctx, { error: 'not-configured' }, 503);
    if ((await lcState(env, s)).capAll) return json(ctx, { error: 'paused' }, 409);     // 12-02 review: no new packs while every check is paused for the month
    const meta = { site: 'lemon-store', item: 'lc20', gen: '', uid: s.uid };
    const cs = await stripe(env, 'POST', 'checkout/sessions', { mode: 'payment', customer_email: s.email, client_reference_id: s.uid, metadata: meta,
      line_items: [{ quantity: 1, price_data: { currency: 'usd', unit_amount: LC.PACK_CENTS, product_data: { name: 'Lemon Index Listing Checks, 20 pack', description: '20 listing checks on lemonindex.com. Unused checks never expire.' } } }],
      payment_intent_data: { metadata: meta, receipt_email: s.email }, submit_type: 'pay',
      success_url: `${SITE}/listing-check/?paid=1`, cancel_url: `${SITE}/listing-check/` });
    return json(ctx, { url: cs.url });
  }
  if (m === 'POST' && p === '/lc/read') {                       // 12-02 v2: pre-fill the form from pasted text (code only, no paid call, nothing used)
    const b = await body(req, 9000); if (!b || typeof b.text !== 'string') return json(ctx, { error: 'bad' }, 400);
    const text = b.text.replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, ' ').trim().slice(0, LC.MAX_IN);
    if (await burst(env, 'RL_CONTENT', 'lr:' + s.uid)) return json(ctx, { error: 'busy' }, 429);
    try { return json(ctx, await readAd(env, text)); }
    catch (e) { if (e instanceof LcError) return json(ctx, { error: e.code }, e.status); throw e; }
  }
  if (m === 'POST' && p === '/lc/share') {                      // round 2: the owner makes a result public for 90 days
    const b = await body(req); if (!b || typeof b.rid !== 'string' || !/^[A-Za-z0-9_-]{16}$/.test(b.rid)) return json(ctx, { error: 'bad' }, 400);
    if (await burst(env, 'RL_CONTENT', 'sh:' + s.uid) || await limited(env, 'lsh|' + s.uid, LC_SHARE_DAY, DAY)) return json(ctx, { error: 'busy' }, 429);
    const t = now();
    const r = await env.DB.prepare('UPDATE lc_share SET shared = 1, exp = ?1 WHERE id = ?2 AND uid = ?3 AND exp > ?4 RETURNING id').bind(t + LC_SHARE_TTL, b.rid, s.uid, t).first();
    if (!r) return json(ctx, { error: 'gone' }, 404);                // not this account's, or older than a day without being shared
    return json(ctx, { url: `${SITE}/listing-check/r/#${r.id}`, exp: t + LC_SHARE_TTL });
  }
  if (m === 'POST' && p === '/lc/check') {
    // 12-04: every way out that isn't a result is counted in lc_fail (no ad text, no account); no() = that answer + its row
    let chars = null, model = null;
    const no = async (reason, o, status, used = null) => { await lcFail(env, reason, { model, chars, used }); return json(ctx, o, status); };
    const b = await body(req, IMG_B64_MAX * IMG.MAX_N + 12000); if (!b || typeof (b.text == null ? '' : b.text) !== 'string') return no('bad', { error: 'bad' }, 400);
    const text = String(b.text || '').replace(/\r\n?/g, '\n').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, ' ').trim();
    chars = text.length; if (b.car && typeof b.car.model === 'string' && /^[a-z0-9-]{1,60}$/.test(b.car.model)) model = b.car.model;
    let images = null, car = b.car == null ? null : b.car;
    try { images = checkImages(b.images != null ? b.images : b.image != null ? [b.image] : null); } catch (e) { return no('image', { error: 'image' }, 400); }
    if (images && !car) return no('fields', { error: 'fields' }, 400);                 // screenshots need the confirmed car: we look it up before any paid call
    if (!images && text.length < LC.MIN_IN) return no('short', { error: 'short' }, 400);
    if (text.length > LC.MAX_IN) return no('long', { error: 'long', max: LC.MAX_IN }, 413);
    if (await limited(env, 'lcu|' + s.uid, 30, HOUR) || await limited(env, 'lci|' + ip, 60, DAY)) return no('busy', { error: 'busy' }, 429);
    if (!env.LC_AI) return no('not-configured', { error: 'not-configured' }, 503);           // the AI Worker binding (worker/lc-ai); this Worker never holds the API key
    const st = await lcState(env, s);
    if (st.capAll) { console.log('lc: ALL-checks monthly cap reached'); return no('paused', { error: 'paused', left: lcLeft(st) }, 402); }
    if (!st.free && !st.credits) return no(st.paused ? 'paused' : 'none', { error: st.paused ? 'paused' : 'none', left: lcLeft(st) }, 402);
    // read the ad and look up our data FIRST (no paid call, nothing taken): no data for the car = nothing is used, nothing to give back
    let prep;
    try { prep = await prepCheck(env, text, car, images); }
    catch (e) { if (e instanceof LcError) return no(e.code, { error: e.code, used: null, left: lcLeft(st) }, e.status); throw e; }
    model = (prep.shown && prep.shown.model) || (prep.read && prep.read.model) || model;
    // 12-04: a listing from outside the US, or one line / a bare link: refused before a check is taken (the free check is never touched)
    if (prep.kind === 'refuse') return no(prep.why, { error: prep.why, used: null, left: lcLeft(st) }, 422);
    if (prep.kind === 'nodata') await lcMiss(env, s, prep.miss);
    if (prep.kind === 'nodata') return no('nodata:' + prep.why, { kind: 'nodata', read: prep.read, why: prep.why, range: prep.range, used: null, left: lcLeft(st) }, 200);
    // free-check farming: at most LC_FREE_IP_DAY accounts per IP a day may start their free checks
    let ipCapped = false;
    if (st.fresh && st.free > 0 && await limited(env, 'lcfg|' + ip, LC_FREE_IP_DAY, DAY)) { st.free = 0; ipCapped = true; }
    if (!st.free && !st.credits) return no('free-limit', { error: 'free-limit', left: lcLeft(st) }, 429);
    // take a check, then reserve its worst-case cost; if the caps have no room for a free one, try a paid one (a paid check only needs the all-checks cap)
    let kind = await lcTake(env, s, st), rs = null;
    if (!kind) return no('none', { error: 'none', left: lcLeft(await lcState(env, s)) }, 402);
    const hold = LC_RESERVE + (images ? images.length : 0) * LC_IMG_RESERVE;
    rs = await lcReserve(env, kind, hold);
    if (!rs && kind === 'free') {
      await lcUndo(env, s, st, kind); st.free = 0;
      kind = await lcTake(env, s, st, ['paid']); rs = kind ? await lcReserve(env, kind, hold) : null;
    }
    if (!rs) { if (kind) await lcUndo(env, s, st, kind); const l = await lcState(env, s); console.log('lc: no room under the spend caps'); return no('paused', { error: 'paused', left: lcLeft(l) }, 402); }
    let out;
    try { out = await finishCheck(env, prep, text); }
    catch (e) {
      // the AI Worker's own answer says what it cost (billed or not); with no answer at all we can't know, so the reservation stays booked
      if (e && e.known) await lcSettle(env, rs, e.cost || 0);
      const back = e && e.billed ? false : await lcGiveBack(env, s, st, kind);   // billed (refusal, cut, format, timeout): the check is used
      await lcFail(env, e instanceof LcError ? e.code : 'error', { model, chars, used: back ? null : kind });
      if (e instanceof LcError) return json(ctx, { error: e.code, used: back ? null : kind, left: lcLeft(await lcState(env, s)) }, e.status);
      throw e;
    }
    await lcSettle(env, rs, out.cost); await lcKeep(env, s, text, prep, out); await lcNote(env, out, prep);
    const rid = await lcShareSave(env, s, out); console.log('lc: check', kind, out.usage.model, out.usage.in, out.usage.out, out.cost.toFixed(4), out.result.flags.length);
    const { cost, usage, note, ...pub } = out;                                // the note never leaves the Worker
    return json(ctx, { ...pub, rid, used: kind, left: lcLeft(await lcState(env, s)) });
  }
  return json(ctx, { error: 'not-found' }, 404);
}

// ---- webhook: verified, idempotent per event id, the only writer of purchases
const idOf = x => typeof x === 'string' ? x : (x && x.id) || null;
function grantStmts(env, o, at) {
  const meta = o.metadata || {}, P = PRICES(env)[meta.item];
  if (meta.site !== 'lemon-store' || !P || !/^cs_(test|live)_[A-Za-z0-9]{10,200}$/.test(o.id || '')) return [];
  if (o.mode !== 'payment' || o.payment_status !== 'paid' || String(o.currency).toLowerCase() !== 'usd' || o.amount_total !== P.cents) {
    if (o.payment_status === 'paid') console.log('webhook: paid session that does not match the price', meta.item);
    return [];
  }
  const uid = String(meta.uid || o.client_reference_id || ''); if (!/^u_[A-Za-z0-9_-]{10,40}$/.test(uid)) return [];
  const gen = meta.item === 'one' ? String(meta.gen || '') : null; if (meta.item === 'one' && !GEN.test(gen)) return [];
  const pi = idOf(o.payment_intent), t = now();
  return [env.DB.prepare(`INSERT OR IGNORE INTO purchases (session_id, uid, item, gen, payment_intent, amount, currency, status, created, updated, ev_at)
      VALUES (?1, ?2, ?3, ?4, ?5, ?6, 'usd', COALESCE((SELECT status FROM pi_state WHERE pi = ?5), 'active'), ?7, ?7, ?8)`).bind(o.id, uid, meta.item, gen, pi, o.amount_total, t, at)];
}
function stateStmts(env, pi, status, at, onlyFrom) {
  if (!pi) return [];
  const t = now(), w = onlyFrom ? ` AND status = '${onlyFrom}'` : '';
  return [
    env.DB.prepare(`INSERT INTO pi_state (pi, status, ev_at) VALUES (?1, ?2, ?3) ON CONFLICT(pi) DO UPDATE SET status = excluded.status, ev_at = excluded.ev_at
      WHERE excluded.ev_at >= pi_state.ev_at${onlyFrom ? ` AND pi_state.status = '${onlyFrom}'` : ''}`).bind(pi, status, at),
    env.DB.prepare(`UPDATE purchases SET status = ?1, updated = ?2, ev_at = ?3 WHERE payment_intent = ?4 AND (ev_at IS NULL OR ev_at <= ?3)${w}`).bind(status, t, at, pi),
  ];
}
// 12-02 review: after a listing-check pack is refunded, the checks used from it must not eat the NEXT pack: lc_paid.used is cut back to what the
// packs still active can hold (20 each). Runs in the same batch as the status change, so it sees the refunded status.
function lcClampStmts(env, pi) {
  if (!pi) return [];
  return [env.DB.prepare(`UPDATE lc_paid SET used = MIN(used, ${LC.PACK} * (SELECT COUNT(*) FROM purchases WHERE uid = lc_paid.uid AND item = 'lc20' AND status = 'active'))
    WHERE uid IN (SELECT uid FROM purchases WHERE payment_intent = ?1 AND item = 'lc20')`).bind(pi)];
}
async function webhook(req, env) {
  const raw = await req.text();
  if (raw.length > 512 * 1024 || !(await verifyStripe(raw, req.headers.get('Stripe-Signature'), env.STRIPE_WEBHOOK_SECRET))) return new Response('bad signature', { status: 400 });
  let ev; try { ev = JSON.parse(raw); } catch { return new Response('bad json', { status: 400 }); }
  if (!ev || typeof ev.id !== 'string' || !/^evt_[A-Za-z0-9_]{6,80}$/.test(ev.id)) return new Response('bad event', { status: 400 });
  const ok = (x = {}) => new Response(JSON.stringify({ received: true, ...x }), { headers: { 'Content-Type': 'application/json' } });
  if (await env.DB.prepare('SELECT 1 FROM events WHERE id = ?').bind(ev.id).first()) return ok({ duplicate: true });
  const o = (ev.data && ev.data.object) || {}, at = Number(ev.created) || now();
  let st = [];
  if (ev.type === 'checkout.session.completed' || ev.type === 'checkout.session.async_payment_succeeded') st = grantStmts(env, o, at);
  else if (ev.type === 'charge.refunded') {
    if (o.refunded === true) st = [...stateStmts(env, idOf(o.payment_intent), 'refunded', at), ...lcClampStmts(env, idOf(o.payment_intent))];   // full refunds
    else if (o.amount_refunded > 0 && idOf(o.payment_intent))   // 12-02: a partial refund of a listing-check pack ("refund my unused checks") takes that pack's checks away
      st = [env.DB.prepare("UPDATE purchases SET status = 'refunded', updated = ?1, ev_at = ?2 WHERE payment_intent = ?3 AND item = 'lc20' AND (ev_at IS NULL OR ev_at <= ?2)").bind(now(), at, idOf(o.payment_intent)), ...lcClampStmts(env, idOf(o.payment_intent))];
  }
  else if (ev.type === 'charge.dispute.created') st = stateStmts(env, idOf(o.payment_intent), 'disputed', at);
  else if (ev.type === 'charge.dispute.closed') {
    if (o.status === 'won' || o.status === 'warning_closed') st = stateStmts(env, idOf(o.payment_intent), 'active', at, 'disputed');   // back on only if the dispute took it
    else st = [...stateStmts(env, idOf(o.payment_intent), 'disputed', at), ...lcClampStmts(env, idOf(o.payment_intent))];                // lost: stays off
  }
  st.push(env.DB.prepare('INSERT INTO events (id, type, at) VALUES (?, ?, ?)').bind(ev.id, String(ev.type || '').slice(0, 80), now()));
  try { await env.DB.batch(st); }
  catch (e) { if (/UNIQUE|constraint/i.test(String(e && e.message))) return ok({ duplicate: true }); throw e; }   // the same event, delivered twice at once
  clearCache();
  return ok();
}

export const handler = {
  async fetch(req, env, ectx) {
    const url = new URL(req.url), o = req.headers.get('Origin') || '', ctx = { req, env, url, o, ectx };
    try {
      if (url.pathname === '/webhook' && req.method === 'POST') return await webhook(req, env);   // server to server: no Origin, signature instead
      if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors(env, url, o) });
      if (!origins(env, url).includes(o)) return json(ctx, { error: 'origin' }, 403);
      if (!env.TOKEN_KEY || env.TOKEN_KEY.length < 32 || !env.DB || !env.CONTENT) return json(ctx, { error: 'not-configured' }, 503);
      if ((url.pathname === '/checkout') && !env.STRIPE_SECRET_KEY) return json(ctx, { error: 'not-configured' }, 503);
      return await route(ctx);
    } catch (e) {
      console.log('error', url.pathname, e instanceof StripeError ? `stripe ${e.status} ${e.type || ''} ${e.code || ''}` : (e && e.name) || 'error');
      if (url.pathname === '/webhook') return new Response('retry', { status: 500 });
      return json(ctx, { error: 'server' }, e instanceof StripeError && e.status < 500 ? 400 : 502);
    }
  },
};
