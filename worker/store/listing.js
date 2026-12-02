// 12-02 Listing Check (Elijah approved the Claude API for it; Sonnet 5.5, low effort, short output). Routes live in store_lib.js
// (/lc/me, /lc/check, /lc/buy): signed-in accounts only, 5 free checks once, then prepaid 20-check packs.
// This file: read the ad (year, make, model, miles, price) -> our facts for that exact car and year (the site's
// docs/listing-check/d/<model>.json, written by listing_data.py at build time) -> the price check (code, not the model) -> Claude writes
// the explanation as schema-constrained JSON, through the LC_AI service binding: the lemon-lc-ai Worker (worker/lc-ai) holds the API key,
// the model, the prompt and its own spend cap; this Worker never sees the key. Numbers in the answer that aren't in the facts or the ad
// are removed here (scrub) and flagged to the page.
// Safety: the pasted ad is untrusted. lc-ai sends it as one escaped JSON string in its own block (never the system prompt), the model has
// no tools, the output is a fixed JSON schema checked twice, and the page renders every string as text (escaped), never as HTML.

export const LC = { MAX_IN: 4000, MIN_IN: 25, PACK: 20, PACK_CENTS: 500 };   // model, prompt, max_tokens, timeout: worker/lc-ai (the only place with the key)
const SITE = 'https://lemonindex.com';
const TTL = 10 * 60 * 1000, MEM = new Map();     // per Worker copy: the model index + model files, 10 minutes (never per request from the site)

async function siteJson(env, path) {
  const base = (env.LC_DATA_BASE || SITE).replace(/\/$/, ''), key = base + path, c = MEM.get(key), t = Date.now();
  if (c && t - c.at < TTL) return c.v;
  let v = null;
  try { const r = await fetch(key, { cf: { cacheTtl: 600 } }); if (r.ok) v = await r.json(); else if (r.status !== 404) throw new Error('site ' + r.status); }
  catch (e) { if (c) return c.v; throw e; }
  if (MEM.size > 300) MEM.clear();
  MEM.set(key, { v, at: t }); return v;
}
export function clearLcCache() { MEM.clear(); }
export const lcFile = id => String(id).replace(/[^A-Za-z0-9-]/g, '_');   // same as listing_data.py LC_FILE

// ---------------------------------------------------------------- reading the ad
const sq = s => String(s || '').toLowerCase().replace(/[^a-z0-9]/g, '');
const BRAND_ALIAS = { chevrolet: ['chevy'], volkswagen: ['vw'], mercedesbenz: ['mercedes', 'benz', 'mb'], ram: ['dodge', 'dodgeram'], landrover: ['rangerover'],
  mini: ['minicooper'], alfaromeo: ['alfa'], hyundai: [], gmc: [], infiniti: ['infinity'], lexus: [], mazda: [], toyota: ['toyta'], honda: [] };
const MIN_YEAR = 1980, MAX_YEAR = new Date().getUTCFullYear() + 1;

let IDXC = null;
function prepIndex(idx) {
  if (IDXC && IDXC.src === idx) return IDXC;
  const keys = new Map(), brands = new Map();
  const add = (k, m) => { if (k.length < 2) return; if (!keys.has(k)) keys.set(k, []); if (!keys.get(k).includes(m)) keys.get(k).push(m); };
  for (const row of idx.models || []) {
    const [id, name, brand, y0, y1, alt] = row, b = sq(brand), m = { id, name, brand, y0, y1, b };
    const model = name.toLowerCase().startsWith(brand.toLowerCase() + ' ') ? name.slice(brand.length + 1) : name;
    add(sq(model), m); add(sq(name), m);
    for (const a of alt || []) { add(sq(a), m); }
    if (id === 'ford-f-series') for (const a of ['f150', 'f250', 'f350']) add(a, m);
    for (const k of [b, ...(BRAND_ALIAS[b] || [])]) { if (!brands.has(k)) brands.set(k, new Set()); brands.get(k).add(b); }
  }
  return (IDXC = { src: idx, keys, brands });
}

const NUM = s => Number(String(s).replace(/,/g, ''));
export function readNumbers(text) {
  const t = text.replace(/ /g, ' ');
  let miles = null, price = null;
  const mi = [/(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(k|K)?\s*(?:miles|mi\b|mile\b|mls\b)/, /(?:mileage|odometer|miles)\s*[:\-–]?\s*(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(k|K)?/i];
  for (const re of mi) {
    const m = re.exec(t); if (!m) continue;
    let v = NUM(m[1]) * (m[2] ? 1000 : 1);
    if (!m[2] && v < 1000 && /\.\d/.test(m[1])) v *= 1000;          // "98.5 miles" is never meant
    if (v >= 50 && v <= 600000) { miles = Math.round(v); break; }
  }
  const cands = [];
  const pr = /(\$\s*(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(\s*[kK]\b)?)|(?:asking|price|obo|firm|cash)\s*[:\-–]?\s*\$?\s*(\d{1,3}(?:,\d{3})+|\d{4,6})/gi;
  for (let m; (m = pr.exec(t));) {
    const raw = m[2] || m[4], v = NUM(raw) * (m[3] ? 1000 : 1);
    if (!(v >= 500 && v <= 500000)) continue;
    const near = t.slice(Math.max(0, m.index - 30), m.index + m[0].length + 30).toLowerCase();
    const strong = /asking|price|obo|firm|cash|negotiable|o\.b\.o|listed at/.test(near) || !m[2];
    const weak = /repair|spent|replaced|new |worth|receipts|invested|paid|book|kbb|msrp/.test(near);
    cands.push({ v: Math.round(v), at: m.index, s: (strong ? 2 : 0) - (weak ? 3 : 0) });
  }
  if (cands.length) price = cands.sort((a, b) => b.s - a.s || a.at - b.at)[0].v;
  const dealer = /\bdealer(ship)?\b|\bwe finance\b|financing available|stock\s*#|\bdoc(ument)? fee\b|\bcertified pre-owned\b/i.test(t);
  const privat = /\bprivate (seller|party|sale)\b|\bby owner\b|\bmy (car|truck)\b|\bi('ve| have) (owned|had)\b/i.test(t);
  return { miles, price, seller: dealer && !privat ? 'dealer' : privat && !dealer ? 'private' : null };
}

export function readCar(text, idx) {
  const I = prepIndex(idx), low = text.toLowerCase(), toks = [];
  for (let m, re = /[a-z0-9]+/g; (m = re.exec(low));) toks.push({ w: m[0], at: m.index });
  const years = toks.map((t, i) => ({ i, y: /^\d{4}$/.test(t.w) ? +t.w : /^\d{2}$/.test(t.w) && /['’]/.test(low[t.at - 1] || '') ? 2000 + +t.w : null }))
    .filter(x => x.y && x.y >= MIN_YEAR && x.y <= MAX_YEAR);
  const brandAt = new Map();                                       // token index -> brand keys mentioned there
  for (let i = 0; i < toks.length; i++) for (let k = 1; k <= 2 && i + k <= toks.length; k++) {
    const s = toks.slice(i, i + k).map(t => t.w).join(''); const b = I.brands.get(s);
    if (b) for (const x of b) { if (!brandAt.has(i)) brandAt.set(i, new Set()); brandAt.get(i).add(x); }
  }
  const anyBrand = new Set([...brandAt.values()].flatMap(s => [...s]));
  let best = null;
  for (let i = 0; i < toks.length; i++) {
    let s = '';
    for (let k = 1; k <= 4 && i + k <= toks.length; k++) {
      s += toks[i + k - 1].w; const ms = I.keys.get(s); if (!ms) continue;
      for (const m of ms) {
        const nearB = [...brandAt.entries()].some(([j, b]) => j < i && i - j <= 4 && b.has(m.b)), sameB = anyBrand.has(m.b);
        const yNear = years.filter(y => Math.abs(y.i - i) <= 5).sort((a, b) => Math.abs(a.i - i) - Math.abs(b.i - i))[0];
        const yRight = yNear && yNear.i < i && i - yNear.i <= 2;                     // "2016 Accord"
        if (!sameB && !yRight && !(s.length >= 4 && /\d/.test(s))) continue;        // a bare common word ("edge", "fit") needs its brand, or the year right before it
        if (anyBrand.size && !sameB && s.length < 6) continue;
        let sc = s.length * 2 + (nearB ? 25 : sameB ? 12 : 0) + (yNear ? 15 : 0) - i * 0.02;
        if (yNear && (yNear.y < m.y0 || yNear.y > m.y1)) sc -= 10;
        if (!best || sc > best.sc) best = { sc, m, i, yNear };
      }
    }
  }
  if (!best) return { year: years[0] ? years[0].y : null, car: null };
  const y = best.yNear ? best.yNear.y : (years.find(x => x.y >= best.m.y0 && x.y <= best.m.y1) || years[0] || {}).y || null;
  return { year: y, car: best.m };
}

// ---------------------------------------------------------------- the price check (code, so every number in it is ours)
const BR_LABEL = ['0–50K', '50–100K', '100–150K', '150K+'];
export function priceCheck(price, miles, P) {
  if (!P) return { verdict: 'no-data' };
  const BR = P.brackets;
  const want = miles != null ? BR.reduce((k, b, i) => (miles >= b[0] ? i : k), 0) : BR.reduce((k, b, i) => (P.typ_mi >= b[0] ? i : k), 0);
  let i = want, rare = false;
  if (!BR[i][2]) { rare = true; const ok = BR.map((b, j) => b[2] ? j : null).filter(j => j != null); if (!ok.length) return { verdict: 'no-data' }; i = ok.sort((a, b) => Math.abs(a - want) - Math.abs(b - want))[0]; }
  const [, , pl, ph, dl, dh] = BR[i];
  const out = { miles_band: BR_LABEL[i] + ' miles', private_party: [pl, ph], dealer: [dl, dh], typical_miles_for_year: P.typ_mi, rare_band: rare || undefined, miles_known: miles != null };
  if (price == null) return { ...out, verdict: 'no-price' };
  const pct = x => Math.round((price - x) / x * 100);
  if (price < pl * 0.7) return { ...out, verdict: 'far-below', below_private_low_by: pl - price, below_private_low_pct: -pct(pl) };
  if (price < pl) return { ...out, verdict: 'below', below_private_low_by: pl - price, below_private_low_pct: -pct(pl) };
  if (price <= ph) return { ...out, verdict: 'fair-private' };
  if (price <= dh) return { ...out, verdict: 'fair-dealer' };
  if (price <= dh * 1.1) return { ...out, verdict: 'a-bit-high', above_dealer_high_by: price - dh, above_dealer_high_pct: pct(dh) };
  return { ...out, verdict: 'high', above_dealer_high_by: price - dh, above_dealer_high_pct: pct(dh) };
}



export function factsFor(read, nums, M) {
  const yd = M && read.year && M.years[String(read.year)];
  const pc = yd ? priceCheck(nums.price, nums.miles, yd.price) : { verdict: 'no-data' };
  return {
    read_from_ad: { year: read.year, car: read.car ? read.car.name : null, miles: nums.miles, asking_price: nums.price, seller_type_guess: nums.seller },
    price_check: pc,
    model_lemon_score: M ? M.model_lemon_score : null,
    year_data: yd || null,
  };
}

// every number a reader could see in the facts or the ad, for the "did it invent a number?" check
function allowedNumbers(facts, text) {
  const out = new Set();
  const walk = v => { if (typeof v === 'number') out.add(Math.round(v)); else if (typeof v === 'string') numsIn(v).forEach(n => out.add(n)); else if (v && typeof v === 'object') Object.values(v).forEach(walk); };
  walk(facts); numsIn(text).forEach(n => out.add(n));
  return out;
}
function numsIn(s) {
  const out = [];
  for (let m, re = /\$?\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?([kK])?(?![a-zA-Z])/g; (m = re.exec(String(s)));) out.push(Math.round(NUM(m[1]) * (m[2] ? 1000 : 1)));
  return out;
}
function badIn(s, ok) {                                                     // numbers in s that aren't in the facts or the ad (light rounding allowed)
  const bad = [];
  for (const n of numsIn(s)) {
    if (n < 10) continue;                                                   // counts like "3 recalls" are too common to judge
    const near = ok.some(a => a === n || (a >= 1000 && Math.abs(a - n) / a <= 0.03) || (a >= 100 && Math.round(a / 1000) * 1000 === n) || Math.round(a / 100) * 100 === n);
    if (!near && !ok.some(a => Math.abs(a - n) <= 1)) bad.push(n);
  }
  return bad;
}
export function unverified(result, facts, text) {
  const ok = [...allowedNumbers(facts, text)];
  const strs = [result.verdict, result.price, result.recalls, ...(result.problems || []).flatMap(p => [p.part, p.why]), ...(result.red_flags || []).flatMap(p => [p.flag, p.why]), ...(result.questions || [])];
  return [...new Set(strs.flatMap(s => badIn(s, ok)))];
}

// 12-02 security review: a number we can't trace to our facts or the ad never reaches the shopper. Sentences that carry one are swapped
// for plain text built in code from our facts; list items that carry one are dropped. warnings: 'numbers' (something was removed),
// 'instructions' (the ad had text aimed at AI tools): the page shows a one-line plain note for each.
const usd = n => '$' + Math.round(n).toLocaleString('en-US');
export function scrub(result, facts, text) {
  const ok = [...allowedNumbers(facts, text)], has = s => badIn(s, ok).length > 0, pc = facts.price_check || {}, yd = facts.year_data || {};
  const r = { ...result }, cut = [];
  if (has(r.verdict)) { r.verdict = 'Here is what our data says about this car and this ad.'; cut.push('verdict'); }
  if (has(r.price)) {
    r.price = pc.private_party ? `Our estimate for ${pc.miles_band}: ${usd(pc.private_party[0])} to ${usd(pc.private_party[1])} from a private seller, ${usd(pc.dealer[0])} to ${usd(pc.dealer[1])} at a dealer.`
      : 'We don\u2019t have a price estimate for this year.';
    cut.push('price');
  }
  if (has(r.recalls)) {
    const n = yd.recalls ? yd.recalls.count : 0;
    r.recalls = n ? `We list ${n} recall${n === 1 ? '' : 's'} for this model year. We can\u2019t tell which were done on this car, so run the VIN.` : 'We list no recalls for this model year.';
    cut.push('recalls');
  }
  const keep = (arr, f) => arr.filter(x => { const bad = f(x).some(has); if (bad) cut.push('item'); return !bad; });
  r.problems = keep(r.problems || [], p => [p.part, p.why]); r.red_flags = keep(r.red_flags || [], p => [p.flag, p.why]); r.questions = keep(r.questions || [], q => [q]);
  const warnings = [];
  if (cut.length) warnings.push('numbers');
  if (r.ad_has_instructions) warnings.push('instructions');
  return { result: r, warnings, cut };
}



export class LcError extends Error { constructor(code, status) { super(code); this.code = code; this.status = status; } }

// The whole check. Returns {kind: 'nodata', read} without calling Claude (nothing is charged), or {kind: 'ok', read, facts, result, cost, usage, unverified}.
export async function runCheck(env, text) {
  const idx = await siteJson(env, '/listing-check/d/index.json');
  if (!idx) throw new LcError('data', 503);
  const read = readCar(text, idx), nums = readNumbers(text);
  const M = read.car ? await siteJson(env, `/listing-check/d/${lcFile(read.car.id)}.json`) : null;
  const yd = M && read.year && M.years[String(read.year)];
  const shown = { year: read.year, car: read.car ? read.car.name : null, miles: nums.miles, price: nums.price, seller: nums.seller,
    year_page: yd ? yd.year_page : null, model_page: M ? M.model_page : null, checklist: yd ? yd.checklist : null };
  if (!yd) return { kind: 'nodata', read: shown, why: !read.car ? 'car' : !read.year ? 'year' : 'year-range', range: read.car ? [read.car.y0, read.car.y1] : null };
  const facts = factsFor(read, nums, M);
  if (!env.LC_AI) throw new LcError('not-configured', 503);
  let res, j;
  try {
    res = await env.LC_AI.fetch('https://lc-ai.internal/check', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ facts, ad_text: text }) });
    j = await res.json();
  } catch (err) { console.log('lc: ai binding failed', err && err.name); throw new LcError('upstream', 502); }
  if (!j || !j.ok) {
    const code = { busy: 'busy', timeout: 'timeout', refused: 'refused', cut: 'cut', format: 'format', cap: 'paused' }[j && j.error] || 'upstream';
    const x = new LcError(code, code === 'paused' ? 402 : code === 'refused' ? 422 : code === 'timeout' ? 504 : code === 'busy' ? 503 : 502);
    x.billed = !!(j && j.billed); x.cost = (j && Number(j.cost)) || 0; throw x;
  }
  const u = j.usage || {}, cost = Number(j.cost) || 0;
  const raw = j.result, bad = unverified(raw, facts, text), { result, warnings } = scrub(raw, facts, text);
  if (bad.length) console.log('lc: unverified numbers removed', bad.slice(0, 8).join(','));
  return { kind: 'ok', read: shown, price_check: facts.price_check, facts: { lemon_score: yd.lemon_score || null, recalls: yd.recalls ? yd.recalls.list.map(x => ({ id: x.id, part: x.part, year_issued: x.year_issued })) : [], recall_count: yd.recalls ? yd.recalls.count : null,
    generation: yd.generation || null }, result, warnings, cost, usage: { in: u.in, out: u.out, model: u.model, fallback: !!u.fallback }, unverified: bad };
}
