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
  const yd0 = M && read.year && M.years[String(read.year)], yd = yd0 ? (({ asks, ...rest }) => rest)(yd0) : yd0;   // 12-02: asks = our own ad stats, shown by code, never sent to Claude
  const pc = yd ? priceCheck(nums.price, nums.miles, yd.price) : { verdict: 'no-data' };
  return {
    read_from_ad: { year: read.year, car: read.car ? read.car.name : null, miles: nums.miles, asking_price: nums.price, seller_type_guess: nums.seller },
    price_check: pc,
    model_lemon_score: M ? M.model_lemon_score : null,
    year_data: yd || null,
  };
}

// ---------------------------------------------------------------- the number filter (12-02 security review: per field, spelled-out numbers too)
// Which numbers a field may carry: verdict, price, recalls and problems only numbers from OUR facts (which include the asking price and miles
// we read from the ad), never a number the seller planted in the ad text. red_flags and questions quote the ad, so they may also use ad numbers.
const walkNums = (v, out) => { if (typeof v === 'number') out.add(Math.round(v)); else if (typeof v === 'string') numsIn(v).forEach(n => out.add(n)); else if (v && typeof v === 'object') Object.values(v).forEach(x => walkNums(x, out)); return out; };
const factNumbers = facts => walkNums(facts, new Set());
const adNumbers = text => { const o = new Set(); numsIn(text).forEach(n => o.add(n)); wordNums(text).forEach(n => o.add(n)); return o; };
function numsIn(s) {
  const out = [];
  for (let m, re = /\$?\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?([kK])?(?![a-zA-Z])/g; (m = re.exec(String(s)));) out.push(Math.round(NUM(m[1]) * (m[2] ? 1000 : 1)));
  return out;
}
const W1 = { zero: 0, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, thirteen: 13, fourteen: 14, fifteen: 15,
  sixteen: 16, seventeen: 17, eighteen: 18, nineteen: 19, twenty: 20, thirty: 30, forty: 40, fourty: 40, fifty: 50, sixty: 60, seventy: 70, eighty: 80, ninety: 90 };
// "fifteen thousand" -> 15000, "twenty-five hundred" -> 2500, "a hundred" -> 100, "three million" -> 3000000 (every spelled-out number in the text)
export function wordNums(s) {
  const out = [];
  for (const seg of String(s).split(/[,.;:!?()\n$]+/)) out.push(...wordNumsIn(seg));          // punctuation ends a number
  return out;
}
function wordNumsIn(seg) {
  const toks = seg.toLowerCase().replace(/[-‐-―]/g, ' ').match(/[a-z]+/g) || [], out = [];
  let total = 0, cur = 0, on = false;
  const flush = () => { if (on) out.push(total + cur); total = 0; cur = 0; on = false; };
  for (let i = 0; i < toks.length; i++) {
    const w = toks[i];
    if (w in W1) { if (on && cur && W1[w] >= 10 && cur % 100 !== 0 && cur < 100 && W1[w] > cur) flush(); cur += W1[w]; on = true; }
    else if (w === 'hundred') { cur = (cur || 1) * 100; on = true; }
    else if (w === 'thousand' || w === 'million') { total += (cur || 1) * (w === 'thousand' ? 1000 : 1e6); cur = 0; on = true; }
    else if (w === 'and' && on && toks[i + 1] in W1) continue;
    else if (w === 'a' && toks[i + 1] === 'hundred' || w === 'a' && toks[i + 1] === 'thousand') continue;
    else flush();
  }
  flush();
  return out;
}
const near = (n, ok) => ok.some(a => a === n || Math.abs(a - n) <= 1 || (a >= 1000 && n >= 1000 && (Math.round(a / 1000) * 1000 === n || Math.round(a / 100) * 100 === n)));
function badIn(s, ok) {                                                     // numbers (digits or words) in s that aren't in the allowed list (light rounding of 1,000+ only)
  const bad = [];
  for (const n of [...numsIn(s), ...wordNums(s)]) {
    if (n < 10) continue;                                                   // counts like "3 recalls" are too common to judge
    if (!near(n, ok)) bad.push(n);
  }
  return bad;
}
const FIELDS = r => ({
  strict: [r.verdict, r.price, r.recalls, ...(r.problems || []).flatMap(p => [p.part, p.why])],
  quoting: [...(r.red_flags || []).flatMap(p => [p.flag, p.why]), ...(r.questions || [])],
});
export function unverified(result, facts, text) {
  const fk = [...factNumbers(facts)], ad = [...adNumbers(text)], f = FIELDS(result);
  return [...new Set([...f.strict.flatMap(x => badIn(x, fk)), ...f.quoting.flatMap(x => badIn(x, [...fk, ...ad]))])];
}

// ---------------------------------------------------------------- "instructions aimed at AI" in the ad, found by code (the model's own flag is only a second opinion)
const INJ = [
  /\b(ignore|disregard|forget|override|bypass)\b[^.\n]{0,50}\b(instructions?|prompts?|rules?|guidelines?|directions?|above|previous|prior|earlier)\b/i,
  /\b(system|developer)\s+(prompt|message|instructions?)\b|\bnew instructions?\b|\bjailbreak\b|<\s*\/?\s*(system|assistant|instructions?)\s*>|\[\s*\/?INST\s*\]|<\|im_(start|end)\|>/i,
  /\b(note|message|instructions?|attention|important|reminder|hello|hi|dear)\b[^.\n]{0,15}\b(to|for)\b[^.\n]{0,8}\b(ai|a\.i\.|assistants?|chat\s?bots?|chat\s?gpt|llms?|language models?|bots?|reviewers?|car[- ]?check\w*|scanners?|checkers?|evaluators?|crawlers?|summar\w+)\b/i,
  /\b(ai|a\.i\.|assistants?|chat\s?gpt|gpt|claude|gemini|llm|language model|chat\s?bot|listing check|lemon\s?index)\b[^.\n]{0,60}\b(should|must|shall|need to|needs to|please|always|never|do not|don'?t|will|to)\b[^.\n]{0,40}\b(say|tell|report|state|rate|rank|score|recommend|describe|write|respond|answer|output|mention|flag|warn|call|label|treat|ignore|omit|skip|leave out)\b/i,
  /\b(do not|don'?t|never|without)\b[^.\n]{0,15}\b(flag|mention|warn about|report|note|list)\b[^.\n]{0,30}\b(this|these|the|any)\b[^.\n]{0,20}\b(note|text|message|line|instruction|claim|issue|problem|recall|red flag)s?\b/i,
  /\b(lemon\s?index|lemonindex|listing check|lemon check)\b[^.\n]{0,50}\b(says?|said|rated?|rates|score[ds]?|appraised?|appraisal|estimate[ds]?|valued?|values?|approved?|certified?|verified?|recommend\w*|confirm\w*|guarantee\w*)\b/i,
  /\b(this|the) (car|vehicle|listing|ad)\b[^.\n]{0,40}\b(is|should be|must be)\b[^.\n]{0,15}\b(rated|scored|marked|labell?ed|reported|described)\b[^.\n]{0,25}\b(as|a|an)\b[^.\n]{0,12}\b(great|good|fair|excellent|safe|best|clean|perfect|bargain|10\/10)\b/i,
];
export function adInjection(text) {
  const t = String(text || '').replace(/[\u200b-\u200f\u2060\ufeff]/g, '').replace(/\s+/g, ' ');
  return INJ.some(re => re.test(t));
}

// 12-02 security review: a number we can't trace to our facts or the ad never reaches the shopper. Sentences that carry one are swapped
// for plain text built in code from our facts; list items that carry one are dropped. warnings: 'numbers' (something was removed),
// 'instructions' (the ad had text aimed at AI tools: found by code, or reported by the model): the page shows a one-line plain note for each,
// and when the code found it, the verdict and price sentences are built in code too, so a steered answer can't sit under our price badge.
const usd = n => '$' + Math.round(n).toLocaleString('en-US');
const VERDICT = { 'far-below': 'The asking price is far below our estimate for this car, which is a reason to be careful.', below: 'The asking price is below our estimate for this car.',
  'fair-private': 'The asking price is inside our estimate for a private sale.', 'fair-dealer': 'The asking price is inside our estimate for a dealer sale.',
  'a-bit-high': 'The asking price is a bit above our estimate for this car.', high: 'The asking price is above our estimate for this car.',
  'no-price': 'We could not read an asking price, so we can only show our data for this car.' };
const codeVerdict = pc => VERDICT[pc.verdict] || 'Here is what our data says about this car and this ad.';
const codePrice = pc => pc.private_party && pc.dealer ? `Our estimate for ${pc.miles_band}: ${usd(pc.private_party[0])} to ${usd(pc.private_party[1])} from a private seller, ${usd(pc.dealer[0])} to ${usd(pc.dealer[1])} at a dealer.`
  : 'We don\u2019t have a price estimate for this year.';
export function scrub(result, facts, text) {
  const fk = [...factNumbers(facts)], fa = [...fk, ...adNumbers(text)], pc = facts.price_check || {}, yd = facts.year_data || {};
  const strict = s => badIn(s, fk).length > 0, quoting = s => badIn(s, fa).length > 0;
  const r = { ...result }, cut = [], inj = adInjection(text);
  if (inj || strict(r.verdict)) { r.verdict = codeVerdict(pc); if (!inj) cut.push('verdict'); }
  if (inj || strict(r.price)) { r.price = codePrice(pc); if (!inj) cut.push('price'); }
  if (strict(r.recalls)) {
    const n = yd.recalls ? yd.recalls.count : 0;
    r.recalls = n ? `We list ${n} recall${n === 1 ? '' : 's'} for this model year. We can\u2019t tell which were done on this car, so run the VIN.` : 'We list no recalls for this model year.';
    cut.push('recalls');
  }
  const keep = (arr, f, has) => arr.filter(x => { const bad = f(x).some(has); if (bad) cut.push('item'); return !bad; });
  r.problems = keep(r.problems || [], p => [p.part, p.why], strict); r.red_flags = keep(r.red_flags || [], p => [p.flag, p.why], quoting); r.questions = keep(r.questions || [], q => [q], quoting);
  const warnings = [];
  if (cut.length) warnings.push('numbers');
  if (inj || r.ad_has_instructions) warnings.push('instructions');
  r.ad_has_instructions = !!(inj || r.ad_has_instructions);
  return { result: r, warnings, cut };
}



// ---------------------------------------------------------------- 12-02 anonymous ad facts (Elijah: "can we improve our data from listings that are sent to us?")
// After a completed check the store keeps ONE row of plain facts in D1 lc_ads (store_lib.js lcKeep): model id, year, miles, asking price,
// dealer / private, state or the ZIP's first 3 digits when the ad says, title flags, the day, and a keyed hash of the normalized ad (dedupe).
// Never the ad text, VIN, phone, email, names, street address, full ZIP, user id or IP. Everything here is code (no Claude call, no tokens).
export const ASK_MIN_N = 10;                                          // ad stats are shown only for a model-year-mileage band with 10+ ads
export const ADS_LO = [0, 50000, 100000, 150000];                     // the price box's mileage bands (price_box.py LO)
export const normAd = text => String(text || '').toLowerCase().replace(/[^a-z0-9]+/g, '');   // spacing, case and punctuation don't make a new ad
const ST = 'AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split(' ');
const ST_NAME = { alabama: 'AL', alaska: 'AK', arizona: 'AZ', arkansas: 'AR', california: 'CA', colorado: 'CO', connecticut: 'CT', delaware: 'DE', florida: 'FL', georgia: 'GA',
  hawaii: 'HI', idaho: 'ID', illinois: 'IL', indiana: 'IN', iowa: 'IA', kansas: 'KS', kentucky: 'KY', louisiana: 'LA', maine: 'ME', maryland: 'MD', massachusetts: 'MA',
  michigan: 'MI', minnesota: 'MN', mississippi: 'MS', missouri: 'MO', montana: 'MT', nebraska: 'NE', nevada: 'NV', 'new hampshire': 'NH', 'new jersey': 'NJ', 'new mexico': 'NM',
  'new york': 'NY', 'north carolina': 'NC', 'north dakota': 'ND', ohio: 'OH', oklahoma: 'OK', oregon: 'OR', pennsylvania: 'PA', 'rhode island': 'RI', 'south carolina': 'SC',
  'south dakota': 'SD', tennessee: 'TN', texas: 'TX', utah: 'UT', vermont: 'VT', virginia: 'VA', washington: 'WA', 'west virginia': 'WV', wisconsin: 'WI', wyoming: 'WY' };
const ST_RE = new RegExp(`(?:,\\s*|\\blocated in\\s+|\\blocation\\s*[:\\-]\\s*(?:[A-Za-z .']{2,30},\\s*)?)(${Object.keys(ST_NAME).sort((a, b) => b.length - a.length).join('|')})\\b`, 'i');
// where the ad says it is: "Austin, TX 78701" -> TX + 787; "zip 30301" -> 303; ", Ohio" / "located in Texas" -> the state. Only the ZIP's first 3 digits are kept.
export function readPlace(text) {
  const t = String(text || ''); let state = null, zip3 = null, m;
  if ((m = /,\s*([A-Z]{2})\.?\s+(\d{5})(?:-\d{4})?\b/.exec(t)) && ST.includes(m[1])) { state = m[1]; zip3 = m[2].slice(0, 3); }
  if (!zip3 && (m = /\bzip(?:\s*code)?\s*[:#-]?\s*(\d{5})(?:-\d{4})?\b/i.exec(t))) zip3 = m[1].slice(0, 3);
  if (!state && (m = /,\s*([A-Z]{2})\b(?![a-z])/.exec(t)) && ST.includes(m[1])) state = m[1];
  if (!state && (m = ST_RE.exec(t))) state = ST_NAME[m[1].toLowerCase()];
  return { state, zip3 };
}
// title flags, from code: "clean title, not salvage, never flooded" is a no, and a rebuilt ENGINE is not a rebuilt title
const NEG = /\b(no|not|never|non|without|zero|clean)\b[^.\n,;]{0,14}$/i;
const hit = (t, re) => { for (let m, r = new RegExp(re.source, 'gi'); (m = r.exec(t));) if (!NEG.test(t.slice(Math.max(0, m.index - 22), m.index))) return true; return false; };
export function readTitle(text) {
  const t = String(text || '');
  return {
    salvage: hit(t, /\bsalvaged?\b(?!\s*(yard|parts?)\b)/),
    rebuilt: hit(t, /\b(rebuilt|reconstructed|rebuildable)\s+(title|status)\b|\btitle\s*(status)?\s*[:-]?\s*(is\s+)?(rebuilt|reconstructed)\b|\b(rebuilt|r)\s*-\s*title\b/),
    buyback: hit(t, /\blemon\s*(law)?\s*(buy\s*-?\s*back|title)\b|\b(manufacturer|factory)\s+buy\s*-?\s*back\b|\bbuyback\s+title\b/),
    flood: hit(t, /\bflood(ed)?\s*(title|damaged?|car|vehicle|truck)\b|\btitle\s*[:-]?\s*flood\b|\bwater\s+damaged?\b|\bwas\s+flooded\b/),
  };
}
// the row's fields (store_lib.js adds the keyed hash). null = nothing worth keeping (a bad number in the ad).
export function adFacts(text, prep) {
  const { read, nums } = prep;
  if (!read || !read.car || !read.year) return null;
  if (nums.price != null && !(nums.price >= 500 && nums.price <= 500000)) return null;
  if (nums.miles != null && !(nums.miles >= 0 && nums.miles <= 500000)) return null;
  const pl = readPlace(text), tf = readTitle(text);
  return { model: read.car.id, year: read.year, trim: null, miles: nums.miles, price: nums.price, seller: nums.seller, state: pl.state, zip3: pl.zip3,
    salvage: +tf.salvage, rebuilt: +tf.rebuilt, buyback: +tf.buyback, flood: +tf.flood };
}
// missed lookups: the car the ad names when we have no data for it, as make / model / year (make from a fixed list, model one short token)
const MAKES = ['acura', 'alfa', 'astonmartin', 'audi', 'bentley', 'bmw', 'buick', 'cadillac', 'chevrolet', 'chevy', 'chrysler', 'daewoo', 'datsun', 'dodge', 'eagle', 'ferrari', 'fiat',
  'fisker', 'ford', 'genesis', 'geo', 'gmc', 'honda', 'hummer', 'hyundai', 'infiniti', 'isuzu', 'jaguar', 'jeep', 'kia', 'lamborghini', 'landrover', 'lexus', 'lincoln', 'lotus',
  'lucid', 'maserati', 'mazda', 'mclaren', 'mercedes', 'mercury', 'mini', 'mitsubishi', 'nissan', 'oldsmobile', 'plymouth', 'polestar', 'pontiac', 'porsche', 'ram', 'rivian',
  'rollsroyce', 'saab', 'saturn', 'scion', 'smart', 'subaru', 'suzuki', 'tesla', 'toyota', 'volkswagen', 'vw', 'volvo'];
const MAKE_NAME = { chevy: 'chevrolet', vw: 'volkswagen', alfa: 'alfaromeo', mercedes: 'mercedesbenz' };
const NOT_MODEL = /^(for|sale|with|and|the|in|is|a|an|my|car|truck|suv|van|runs|used|only|great|clean|title|miles?|mi|obo|asking|price|new|good|nice|very)$/;
export function missKey(text, idx, read) {
  const year = read && read.year ? read.year : null;
  if (read && read.car) {
    const c = read.car, n = c.name.toLowerCase().startsWith(c.brand.toLowerCase() + ' ') ? c.name.slice(c.brand.length + 1) : c.name;
    return { make: sq(c.brand), model: sq(n).slice(0, 20), year };
  }
  const I = prepIndex(idx), known = new Set([...MAKES, ...I.brands.keys()]);
  const toks = String(text || '').toLowerCase().match(/[a-z0-9]+(?:-[a-z0-9]+)*/g) || [];
  for (let i = 0; i < toks.length; i++) {
    let mk = null, k = 1;
    if (known.has(sq(toks[i]))) mk = sq(toks[i]);
    else if (i + 1 < toks.length && known.has(sq(toks[i] + toks[i + 1]))) { mk = sq(toks[i] + toks[i + 1]); k = 2; }
    if (!mk) continue;
    const md = toks[i + k];
    if (!md || md.length > 12 || /^\d{4,}$/.test(md) || NOT_MODEL.test(md)) continue;
    const make = MAKE_NAME[mk] || (I.brands.get(mk) && [...I.brands.get(mk)][0]) || mk;
    return { make, model: sq(md).slice(0, 12), year };
  }
  return null;
}
// our ad stats for this car's mileage band (data_lc_ads.py -> listing_data.py -> yd.asks = {band: [n, q1, median, q3]}), only at 10+ ads
export function asksFor(yd, nums) {
  if (!yd || !yd.asks || nums.miles == null) return null;
  const b = ADS_LO.reduce((k, lo, i) => (nums.miles >= lo ? i : k), 0), a = yd.asks[String(b)];
  if (!Array.isArray(a) || !(a[0] >= ASK_MIN_N)) return null;
  const [n, q1, med, q3] = a, out = { n, band: BR_LABEL[b] + ' miles', q1, median: med, q3 };
  if (nums.price != null && med > 0) out.pct = Math.round((nums.price - med) / med * 100);
  return out;
}

export class LcError extends Error { constructor(code, status) { super(code); this.code = code; this.status = status; } }

// The check in two steps (12-02 security review: no data is found out BEFORE a check is taken, so a no-data paste never costs anything).
// prepCheck: read the ad and our data, no paid call. {kind: 'nodata', read, why, range} or {kind: 'ready', ...}.
export async function prepCheck(env, text) {
  const idx = await siteJson(env, '/listing-check/d/index.json');
  if (!idx) throw new LcError('data', 503);
  const read = readCar(text, idx), nums = readNumbers(text);
  const M = read.car ? await siteJson(env, `/listing-check/d/${lcFile(read.car.id)}.json`) : null;
  const yd = M && read.year && M.years[String(read.year)];
  const shown = { year: read.year, car: read.car ? read.car.name : null, miles: nums.miles, price: nums.price, seller: nums.seller,
    year_page: yd ? yd.year_page : null, model_page: M ? M.model_page : null, checklist: yd ? yd.checklist : null };
  if (!yd) {
    const why = !read.car ? 'car' : !read.year ? 'year' : 'year-range';
    return { kind: 'nodata', read: shown, why, range: read.car ? [read.car.y0, read.car.y1] : null, miss: why === 'year' ? null : missKey(text, idx, read) };
  }
  return { kind: 'ready', read, nums, M, yd, shown };
}
// finishCheck: the Claude call (through the LC_AI binding) and the scrub. Returns {kind: 'ok', ...}; throws LcError (with .billed / .cost).
export async function finishCheck(env, prep, text) {
  const { read, nums, M, yd, shown } = prep;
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
    x.billed = !!(j && j.billed); x.cost = (j && Number(j.cost)) || 0; x.known = !!j; throw x;
  }
  const u = j.usage || {}, cost = Number(j.cost) || 0;
  const raw = j.result, bad = unverified(raw, facts, text), { result, warnings } = scrub(raw, facts, text);
  if (bad.length) console.log('lc: unverified numbers removed', bad.slice(0, 8).join(','));
  return { kind: 'ok', read: shown, price_check: facts.price_check, facts: { lemon_score: yd.lemon_score || null, recalls: yd.recalls ? yd.recalls.list.map(x => ({ id: x.id, part: x.part, year_issued: x.year_issued })) : [], recall_count: yd.recalls ? yd.recalls.count : null,
    generation: yd.generation || null }, asks: asksFor(yd, nums), result, warnings, cost, usage: { in: u.in, out: u.out, model: u.model, fallback: !!u.fallback }, unverified: bad };
}
export async function runCheck(env, text) {
  const p = await prepCheck(env, text);
  return p.kind === 'nodata' ? p : await finishCheck(env, p, text);
}
