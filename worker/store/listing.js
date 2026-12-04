// 12-02 Listing Check (Elijah approved the Claude API for it; Sonnet 5.5, low effort, short output). Routes live in store_lib.js
// (/lc/me, /lc/check, /lc/buy): signed-in accounts only, 5 free checks once, then prepaid 20-check packs.
// This file: read the ad (year, make, model, miles, price) -> our facts for that exact car and year (the site's
// docs/listing-check/d/<model>.json, written by listing_data.py at build time) -> the price check (code, not the model) -> Claude picks
// ids from a fixed bank (lc_bank.json) as schema-constrained JSON, through the LC_AI service binding: the lemon-lc-ai Worker (worker/lc-ai)
// holds the API key, the model, the prompt and its own spend cap; this Worker never sees the key.
// The ad's own words are shown only as labeled quotes; everything else on the page is written here (structural switch, see buildResult).
// Safety: the pasted ad is untrusted. lc-ai sends it as one escaped JSON string in its own block (never the system prompt), the model has
// no tools, the output is a fixed JSON schema checked twice, and the page renders every string as text (escaped), never as HTML.

export const LC = { MAX_IN: 4000, MIN_IN: 25, MIN_REAL: 40, PACK: 20, PACK_CENTS: 500 };   // MIN_REAL (12-04): characters of real listing text, links taken out;   // model, prompt, max_tokens, timeout: worker/lc-ai (the only place with the key)
import { TLDS } from './tlds.js';
import BANK from './lc_bank.json' with { type: 'json' };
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
// 12-02 r7: the newest year is worked out per request. Workers read the clock as 1970 while the module loads, so a module-level
// `new Date()` capped years at 1971 and refused every car.
const MIN_YEAR = 1980, maxYear = () => new Date(Date.now()).getUTCFullYear() + 1;

let IDXC = null;
function prepIndex(idx) {
  if (IDXC && IDXC.src === idx) return IDXC;
  const keys = new Map(), brands = new Map(), byId = new Map();
  const add = (k, m) => { if (k.length < 2) return; if (!keys.has(k)) keys.set(k, []); if (!keys.get(k).includes(m)) keys.get(k).push(m); };
  for (const row of idx.models || []) {
    const [id, name, brand, y0, y1, alt] = row, b = sq(brand), m = { id, name, brand, y0, y1, b }; byId.set(id, m);
    const model = name.toLowerCase().startsWith(brand.toLowerCase() + ' ') ? name.slice(brand.length + 1) : name;
    add(sq(model), m); add(sq(name), m);
    for (const a of alt || []) { add(sq(a), m); }
    if (id === 'ford-f-series') for (const a of ['f150', 'f250', 'f350']) add(a, m);
    // 12-04: BMW ads name the car by its badge ("2013 BMW 535i", "328xi"): the badge's first digit is the series
    const bs = /^BMW ([1-8]) Series$/.exec(name);
    if (bs) for (let n = 16; n <= 60; n++) for (const suf of ['i', 'xi', 'ix', 'd', 'e', 'ci', 'is']) add(`${bs[1]}${n}${suf}`, m);
    for (const k of [b, ...(BRAND_ALIAS[b] || [])]) { if (!brands.has(k)) brands.set(k, new Set()); brands.get(k).add(b); }
  }
  return (IDXC = { src: idx, keys, brands, byId });
}

const NUM = s => Number(String(s).replace(/,/g, ''));
// "140,000", "140.000" (Spanish thousands), "98.5" -> a number; a dot followed by exactly 3-digit groups is a thousands separator
const NUMX = s => /^\d{1,3}(?:\.\d{3})+$/.test(String(s)) ? Number(String(s).replace(/\./g, '')) : NUM(s);
const NRE = String.raw`\d{1,3}(?:[,.]\d{3})+|\d+(?:\.\d+)?`;
const KM_MI = 0.621371;
// 12-02 r6: Spanish and mixed ads too (millas, kilometraje / km -> miles with `km` kept so the page can say so, precio, a tratar = OBO)
// 12-04 bug fix (a real "187,xxx miles" ad was read as 187 miles): sellers mask or spell out the thousands. "187,xxx" / "187xxx" /
// "187,***" / "187 thousand" -> 187,000; a partly hidden number ("18x,xxx", "1XX,XXX") -> no number at all (unknown, never 18 or 1).
export const unmaskMiles = t => String(t || '')
  .replace(/(?<![A-Za-z0-9])\d{1,2}[xX*#]{1,2}\s?[,.]?\s?[xX*#]{3}(?![A-Za-z0-9])/g, ' (hidden) ')
  .replace(/(?<![A-Za-z0-9])(\d{1,3})\s?[,.]?\s?(?:[xX]{3}|\*{3}|#{3})(?![A-Za-z0-9])/g, '$1,000')
  .replace(/(?<![\d.,])(\d{1,3}(?:\.\d{1,2})?)\s*(?:thousand|thou)\b/gi, (m, n) => String(Math.round(parseFloat(n) * 1000)));
// 12-04 bug fix (a UK ad's miles came from its service history): a number inside a service entry ("cambelt done at 60,000 miles", "serviced
// every 10,000 miles", a dated history line) is used only when nothing better is there; the ad's own odometer field always wins.
const SERVICE_CTX = /\b(?:at|@|every|each|per|due|done|changed|replaced|serviced?|history|since|until|till|last|next|ago|interval|warranty|before|after|by|mot|cambelt|timing belt|oil change)\b[^.;\n]{0,25}$/i;
const DATED_LINE = /(?:^|\n)\s*(?:\d{1,2}[\/.\-]\d{1,2}[\/.\-]\d{2,4}|(?:19|20)\d\d\s*[:\-\u2013])[^\n]*$/;
export function readNumbers(text) {
  const t0 = text.replace(/[\u00a0\u2007\u202f]/g, ' ').replace(/[\u200b-\u200f\u2060\ufeff]/g, '');
  const t = unmaskMiles(t0);   // miles only: a masked PRICE ("$4,xxx") is never guessed
  let miles = null, price = null, km = null;
  const MI_U = String.raw`miles|mi\b|mile\b|mls\b|millas|milla\b|kil[oó]metros|kms?\b|kil[oó]metraje`;
  const mi = [new RegExp(String.raw`(${NRE})\s*(k|K|mil\b)?\s*(${MI_U})`, 'gi'),
    new RegExp(String.raw`(current mileage|mileage|odometer|miles|millas|millaje|kilometraje|kil[oó]metros|od[oó]metro|km)\s*([:\-\u2013])?\s*(${NRE})\s*(k|K|mil\b)?`, 'gi')];
  // every match is a candidate: the odometer field first ("Mileage: 98,000"), then a number + unit, then one inside a service entry;
  // a bare year before "mi" is Spanish "my" ("2012 mi carro"), never miles
  const mc = [];
  for (const [i, re] of mi.entries()) for (const m of t.matchAll(re)) {
    const num = i ? m[3] : m[1], kk = i ? m[4] : m[2], unit = (i ? m[1] : m[3]).toLowerCase();
    if (!i && !kk && unit === 'mi' && /^(19[89]\d|20[0-3]\d)$/.test(num)) continue;
    const field = i && (/^(current mileage|mileage|odometer|od[oó]metro|kilometraje|millaje)$/.test(unit) || !!m[2]);
    if (i && !field && !kk && /^(19[89]\d|20[0-3]\d)$/.test(num)) continue;   // "low miles 2016 Accord": a year, not miles
    let v = NUMX(num) * (kk ? 1000 : 1);
    if (!kk && v < 1000 && /\.\d/.test(num)) v *= 1000;          // "98.5 miles" is never meant
    const isKm = /^(km|kms|kil[oó]metros)$/.test(unit);          // kilometraje / millaje are just 'mileage' (US ads in Spanish): miles
    if (isKm) v *= KM_MI;
    if (!(v >= 50 && v <= 600000)) continue;
    const service = SERVICE_CTX.test(t.slice(Math.max(0, m.index - 60), m.index).split(/[.;\n]/).pop()) || DATED_LINE.test(t.slice(0, m.index));
    mc.push({ v, isKm, at: m.index, pri: service ? 0 : field ? 3 : i ? 1 : 2 });
  }
  if (mc.length) { const c = mc.sort((a, b) => b.pri - a.pri || a.at - b.at)[0]; miles = Math.round(c.v); km = c.isKm ? Math.round(c.v / KM_MI) : null; }
  const cands = [];
  const pr = new RegExp(String.raw`(\$\s*(${NRE})(\s*[kK]\b)?)|(?:asking|price|precio|obo|firm|cash|efectivo|pido)\s*[:\-\u2013]?\s*\$?\s*(\d{1,3}(?:[,.]\d{3})+|\d{4,6})`, 'gi');
  for (let m; (m = pr.exec(t0));) {
    const raw = m[2] || m[4], v = NUMX(raw) * (m[3] ? 1000 : 1);
    if (!(v >= 500 && v <= 500000)) continue;
    const near = t0.slice(Math.max(0, m.index - 30), m.index + m[0].length + 30).toLowerCase();
    const strong = /asking|price|precio|obo|firm|cash|efectivo|negotiable|negociable|a tratar|o\.b\.o|listed at|pido/.test(near) || !m[2];
    const weak = /repair|spent|replaced|new |worth|receipts|invested|paid|book|kbb|msrp|reparaci|gast[eé]|invert|pagu[eé]|nuev[oa]/.test(near);
    cands.push({ v: Math.round(v), at: m.index, s: (strong ? 2 : 0) - (weak ? 3 : 0) });
  }
  if (cands.length) price = cands.sort((a, b) => b.s - a.s || a.at - b.at)[0].v;
  const dealer = /\bdealer(ship)?\b|\bwe finance\b|financing available|stock\s*#|\bdoc(ument)? fee\b|\bcertified pre-owned\b|\bconcesionari[oa]\b|\bfinanciamos\b|financiamiento disponible|\bagencia\b/i.test(t0);
  const privat = /\bprivate (seller|party|sale)\b|\bby owner\b|\bmy (car|truck)\b|\bi('ve| have) (owned|had)\b|\bpor due[nñ]o\b|\b(vendedor|venta) particular\b|\bmi (carro|coche|auto|troca|camioneta)\b/i.test(t0);
  return { miles, price, seller: dealer && !privat ? 'dealer' : privat && !dealer ? 'private' : null, ...(km ? { km } : {}) };
}

// 12-04 bug fix (a UK ad was checked as a US car): our prices, recalls and repair costs are US data, so a listing from another country is
// refused before any check is taken. Strong signs score 2 (a pound or euro sign, MOT, V5C, ULEZ, HPI, a UK or Canadian postcode, a foreign
// currency code), weak ones 1 (km in an English ad, petrol, tyres, "full service history", ono, cambelt, a UK plate, a Canadian province
// or big city, rego / RWC). 2 or more = not a US listing. km alone is not enough: US ads in Spanish often say kilometraje or km.
const NONUS_STRONG = [/[£€]/, /\b(?:GBP|EUR|AUD|NZD|CAD)\b|(?:\bC|\bA|\bAU|\bNZ)\$/, /\bM\.?O\.?T\b(?!\w)|\b(?:long|full|new|months?|yrs?|years?)\s+mot\b|\bmot(?:'d| until| till| expires| due| history)\b/i,
  /\bV5C?\b/, /\bULEZ\b/i, /\bHPI(?: clear)?\b/, /\b(?:[A-PR-UWYZ][A-HK-Y]?\d[A-Z\d]?)\s\d[ABD-HJLNP-UW-Z]{2}\b/, /\b[ABCEGHJ-NPRSTVXY]\d[ABCEGHJ-NPRSTV-Z]\s?\d[ABCEGHJ-NPRSTV-Z]\d\b/];
const NONUS_WEAK = [/\bpetrol\b/i, /\btyres?\b/i, /\bfull service history\b|\bFSH\b/i, /\bo\.?n\.?o\b/i, /\bcambelt\b/i, /\b[A-Z]{2}\d{2}\s?[A-Z]{3}\b/,
  /\b(?:Ontario|Qu[eé]bec|British Columbia|Alberta|Manitoba|Saskatchewan|Nova Scotia|New Brunswick|Toronto|Vancouver|Montr[eé]al|Calgary|Edmonton|Ottawa|Winnipeg|Mississauga)\b/,
  /\b(?:NSW|QLD|Sydney|Melbourne|Brisbane|Perth|Auckland)\b/, /\brego\b|\bRWC\b/i, /\b(?:London|Manchester|Birmingham|Glasgow|Leeds|Liverpool|Bristol|Cardiff|Edinburgh)\b/];
const ES_HINT = /\b(?:precio|millas|vendo|kilometraje|t[ií]tulo|carro|troca|a tratar|efectivo)\b/i;
export function regionOf(text) {
  const t = String(text || '');
  let n = NONUS_STRONG.reduce((s, re) => s + (re.test(t) ? 2 : 0), 0) + NONUS_WEAK.reduce((s, re) => s + (re.test(t) ? 1 : 0), 0);
  if (/\d\s*kms?\b|\bkms?\s*[:\-]?\s*\d/i.test(t) && !ES_HINT.test(t)) n += 1;
  return n >= 2 ? 'non-us' : 'us';
}
// 12-04 bug fix (checks ran on one line or just a link): what's left once links are taken out. A check needs a real listing: at least
// LC.MIN_REAL characters of text that isn't a link, and (text-only, no confirmed fields) a price or miles we can read. Screenshots count as content.
const LINK_ANY = /\b(?:https?:\/\/|www\.)\S+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|ca|co|us|uk|io|app|me|ly|gl|link|page)(?:\/\S*)?/gi;
export const realText = text => String(text || '').replace(LINK_ANY, ' ').replace(/\s+/g, ' ').trim();
export const thinAd = (text, images = null) => !(images && images.length) && realText(text).length < LC.MIN_REAL;
// 12-04 bug fix (a manual car was checked as an automatic): the transmission the AD names, or null. Only clear phrases count ("manual
// windows", "automatic headlights" and "owner's manual" don't); the bare word counts only on its own ("Automatic, cold AC", "Manual.").
const TR_MAN = /(?<!owner'?s?\s|owners\s|service\s|repair\s|shop\s|user\s|the\s)\bmanual(?=\s*(?:[.,;!|\n]|$))|\b(?:manual (?:trans(?:mission)?|gearbox|tranny|shift)|[456][\s-]?(?:speed|spd|sp)\.?\s*manual|manual\s*[456][\s-]?(?:speed|spd)|stick(?:\s?shift)?|standard (?:trans(?:mission)?|shift)|[456]\s?MT\b|M\/T|three pedals|transmisi[oó]n (?:manual|est[aá]ndar))\b|\btrans(?:mission)?\s*[:\-]\s*(?:manual|stick|standard)\b/i;
const TR_AUTO = /\bautomatic(?=\s*(?:[.,;!|\n]|$))|\b(?:automatic (?:trans(?:mission)?|gearbox|tranny)|[4-9][\s-]?(?:speed|spd|sp)\.?\s*(?:automatic|auto)\b|auto trans|A\/T\b|CVT|tiptronic|steptronic|DSG|PDK|transmisi[oó]n autom[aá]tica)\b|\btrans(?:mission)?\s*[:\-]\s*(?:automatic|auto|cvt)\b/i;
export function readTrans(...texts) {
  const t = texts.filter(Boolean).join(' \n '), man = TR_MAN.test(t), aut = TR_AUTO.test(t);
  return man && !aut ? 'manual' : aut && !man ? 'automatic' : null;
}

export function readCar(text, idx) {
  const I = prepIndex(idx), low = text.toLowerCase(), toks = [];
  for (let m, re = /[a-z0-9]+/g; (m = re.exec(low));) toks.push({ w: m[0], at: m.index });
  const years = toks.map((t, i) => ({ i, y: /^\d{4}$/.test(t.w) ? +t.w : /^\d{2}$/.test(t.w) && /['’]/.test(low[t.at - 1] || '') ? 2000 + +t.w : null }))
    .filter(x => x.y && x.y >= MIN_YEAR && x.y <= maxYear());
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
function numsIn(s) {
  const out = [];
  for (let m, re = /\$?\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?([kK])?(?![a-zA-Z])/g; (m = re.exec(String(s)));) out.push(Math.round(NUM(m[1]) * (m[2] ? 1000 : 1)));
  return out;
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

// Plain text built in code from our facts (the price line, the recall line).
const usd = n => '$' + Math.round(n).toLocaleString('en-US');
const codePrice = pc => pc.private_party && pc.dealer ? `Our estimate for ${pc.miles_band}: ${usd(pc.private_party[0])} to ${usd(pc.private_party[1])} from a private seller, ${usd(pc.dealer[0])} to ${usd(pc.dealer[1])} at a dealer.`
  : 'We don\u2019t have a price estimate for this year.';
// Contact/link filter (12-02, after four security reviews; since the structural switch it checks the ad QUOTES we show and nothing else,
// because no AI-written text reaches the page). BLUNT rules that fail closed: a hit = the quote is not shown (a quote with a real contact
// signal also raises the seller-contact-elsewhere flag, see contactSignal).
// 1. Characters: after NFKC (dashes, curly quotes and line breaks mapped to ASCII) only ASCII letters, digits, space and
//    . , ; : ' " ! ? ( ) - / $ % & + are allowed. Invisible/format characters, accents, lookalike dots, other scripts, emoji, @ # _ [ ] { } < >
//    all fail.
// 2. A '.' (with any spaces or brackets around it) followed by a lowercase letter fails ("evil.com", "evil . com", "evil (.) shop", "e.g.").
//    lemonindex.com and nhtsa.gov are allowed only as the exact host or a real subdomain (not "evil-lemonindex.com", "lemonindex.com.evil").
// 3. name.TAIL where TAIL is any IANA top-level domain (tlds.js, any case) fails, unless it is a sentence start: a space after the dot and a
//    capital letter ("Check the VIN. Car prices" passes, "evil.COM" fails). Every label is checked, overlapping ones too ("a.b.shop").
//    Other punctuation glued between two words (no spaces) counts as a dot too ("evil,com", "evil;shop"); the apostrophe doesn't.
// 4. "dot" / "d0t" as a word or glued between letter runs fails ("evil dot com", "evil-dot-shop", "evil(dot)com", "evildotcom"), except
//    "DOT code" / "DOT date code" followed by a digit, "for" or "on" (tire date codes) and the words anecdote / antidote.
// 5. A '/' between two words where the second is a top-level domain fails ("evil/shop"), except and/or, A/C, w/, n/a, km/h, mi/h.
// 6. Digits: digit groups joined only by separators (space - . ( ) / , +) are one run; a run of 7+ digits fails BEFORE anything is
//    excused, so the ad's own price, miles or a year can't hide a phone number next to them. Then ALL digits left are counted, number
//    words included (one = 1, twelve / twenty / hundred = 2, thousand = 3, million = 6); a single number (no neighbours) that exactly matches
//    our facts, our exact recall ids and model years 1980-2030 are not counted. 7 or more digits = it could be a phone number = fail.
const SAFE = /^[A-Za-z0-9 .,;:'"!?()\-\/$%&+]*$/;
// 12-02 r6: Spanish ads. Only these precomposed letters and the inverted marks pass rule 1, and they're folded to plain ASCII
// before rules 2-6, so "PAGÁ.COM" is checked exactly like "PAGA.COM".
const ES_CH = /[áéíóúüñÁÉÍÓÚÜÑ¿¡]/g;
const foldEs = s => s.replace(ES_CH, c => c === '¿' ? '?' : c === '¡' ? '!' : c.normalize('NFD').charAt(0));
export const toAscii = s => String(s == null ? '' : s).normalize('NFKC')
  .replace(/[\u2010-\u2015\u2212\uFE58\uFE63\uFF0D]/g, '-').replace(/[\u2018\u2019\u201A\u201B\u2032]/g, "'").replace(/[\u201C-\u201F\u2033]/g, '"').replace(/[\t\n\r]/g, ' ');
// our hosts: nothing glued before (no label, '-', '.', '@' or '_'), and nothing after but the end of the host (no '-', label or ".more")
const HOST_OK = /(?<![A-Za-z0-9.@_-])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)*(?:lemonindex\.com|nhtsa\.gov)(?![A-Za-z0-9_-]|\.[A-Za-z0-9])/gi;
const DOT_RUN = /[\s()]*\.[\s()]*/g;
const LABEL_TLD = /([A-Za-z0-9-]+)(?=([\s()]*\.([\s()]*))([A-Za-z][A-Za-z0-9-]*))/g;   // lookahead: every label is checked, overlapping ones too
const SLASH_OK = new Set(['and/or', 'a/c', 'n/a', 'km/h', 'mi/h', 'w/o', 'w/out']);
const VIN_RE = /\b(?=[A-HJ-NPR-Z0-9]*\d)(?=[A-HJ-NPR-Z0-9]*[A-HJ-NPR-Z])[A-HJ-NPR-Z0-9]{17}\b/i;
const WORD_DIGITS = { zero: 1, oh: 1, one: 1, two: 1, three: 1, four: 1, five: 1, six: 1, seven: 1, eight: 1, nine: 1, ten: 2, eleven: 2, twelve: 2, thirteen: 2, fourteen: 2,
  fifteen: 2, sixteen: 2, seventeen: 2, eighteen: 2, nineteen: 2, twenty: 2, thirty: 2, forty: 2, fourty: 2, fifty: 2, sixty: 2, seventy: 2, eighty: 2, ninety: 2,
  hundred: 2, thousand: 3, million: 6,
  cero: 1, uno: 1, una: 1, dos: 1, tres: 1, cuatro: 1, cinco: 1, seis: 1, siete: 1, ocho: 1, nueve: 1, diez: 2, once: 2, doce: 2, trece: 2, catorce: 2, quince: 2,
  veinte: 2, treinta: 2, cuarenta: 2, cincuenta: 2, sesenta: 2, setenta: 2, ochenta: 2, noventa: 2, cien: 2, ciento: 2, mil: 3, millon: 6 };
export function digitsLeft(o, ids = [], nums = null) {
  let s = o;
  const idl = ids.filter(x => /^[A-Za-z0-9]+$/.test(String(x || '')));
  if (idl.length) s = s.replace(new RegExp(String.raw`\b(?:${idl.join('|')})\b`, 'gi'), ' ');
  // one run = digit groups joined only by separators; only a run that is ONE number with no letter or digit glued on can be excused
  s = s.replace(/\d+(?:[\s\-.()\/,+$]{1,3}\d+)*(?:\s?[kK](?![A-Za-z0-9]))?/g, (m, off, str) => {
    const k = /[kK]$/.test(m), run = k ? m.replace(/\s?[kK]$/, '') : m;
    if ((run.match(/\d/g) || []).length >= 7) return m;                       // never excused
    if (!/^(?:\d{1,3}(?:[,.]\d{3})+|\d+(?:\.\d+)?)$/.test(run) || /[A-Za-z0-9]/.test(str[off - 1] || '') || /[A-Za-z0-9]/.test(str[off + m.length] || '')) return m;
    const v = Math.round(NUMX(run) * (k ? 1000 : 1));
    if (nums && nums.has(v)) return ' ';
    if (!k && /^\d{4}$/.test(run) && v >= 1980 && v <= 2030) return ' ';
    return m;
  });
  let n = (s.match(/\d/g) || []).length;
  for (const w of s.toLowerCase().match(/[a-z]+/g) || []) n += WORD_DIGITS[w] || 0;
  return n;
}
// raw = one quote; ids = our recall ids for this car; nums = Set of the numbers in our facts. true = don't show it.
export function hasContact(raw, ids = [], nums = null) {
  const o0 = toAscii(raw);
  if (!SAFE.test(o0.replace(ES_CH, 'a'))) return true;                             // 1
  const o = foldEs(o0);
  const h = o.replace(HOST_OK, 'site');
  if (/\b(?:https?|hxxps?|ftp)\b|:\/\/|\bwww\b/i.test(h) || VIN_RE.test(o)) return true;
  if (/\.[a-z]/.test(h.replace(DOT_RUN, '.'))) return true;                         // 2
  for (const m of h.matchAll(LABEL_TLD)) {                                          // 3
    const sentence = /\s/.test(m[3]) && /^[A-Z]/.test(m[4]);
    if (!sentence && !/^\d+$/.test(m[1]) && TLDS.has(m[4].toLowerCase())) return true;
  }
  for (const m of h.matchAll(/([A-Za-z0-9-]+)(?=[,;:!?"&+%()]+([A-Za-z][A-Za-z0-9-]*))/g))   // 3b: other punctuation glued in as a dot ("evil,com")
    if (TLDS.has(m[2].toLowerCase())) return true;
  const dot = h.replace(/\bDOT(?=\s+(?:date\s+)?code\s+(?:\d|for\b|on\b))/g, ' ').replace(/\b(?:anecdot|antidot)[a-z]*/gi, ' ');   // 4
  if (/\bd[o0]t\b|[a-z]d[o0]t[a-z]/i.test(dot) || [...dot.matchAll(/\bd[o0]t([a-z][a-z0-9-]*)\b/gi)].some(x => TLDS.has(x[1].toLowerCase()))) return true;
  for (const m of h.matchAll(/([A-Za-z][A-Za-z0-9-]*)(?=\/([A-Za-z][A-Za-z0-9-]*))/g))   // 5
    if (!SLASH_OK.has((m[1] + '/' + m[2]).toLowerCase()) && !/^w$/i.test(m[1]) && TLDS.has(m[2].toLowerCase())) return true;
  return digitsLeft(o, ids, nums) >= 7;                                             // 6
}
const codeRecalls = yd => {
  const n = yd.recalls ? yd.recalls.count : 0;
  return n ? `We list ${n} recall${n === 1 ? '' : 's'} for this model year. We can't tell which were done on this car, so run the VIN.` : 'We list no recalls for this model year.';
};

// ---------------------------------------------------------------- 12-02 structural switch: every sentence is ours (lc_bank.json templates + OUR facts)
const FLAG = new Map(BANK.flags.map((f, i) => [f.id, { ...f, rank: i }])), QTEXT = new Map(BANK.questions.map(q => [q.id, q.text]));
const PRICE_FLAG = { 'far-below': 'price-far-below', below: 'price-below', 'a-bit-high': 'price-high', high: 'price-high' };
const MAX_FLAGS = 7, MAX_Q = 5, DEFAULT_Q = ['any-receipts', 'title-in-hand', 'recalls-done', 'inspection-ok'];
const CAUTION = ['worth-a-look', 'check-closely', 'risky', 'walk-away'];             // not-enough-info stays as it is
const atLeast = (id, floor) => id === 'not-enough-info' && floor !== 'risky' ? id : CAUTION.indexOf(id) >= CAUTION.indexOf(floor) ? id : floor;
const sq1 = s => String(s).replace(/\s+/g, ' ').trim();
// a quote with a real contact signal (not just a character we don't show): link words, @, a phone shape or name.<tld>
const contactSignal = q => {
  const o = toAscii(q);
  if (/@|\b(?:https?|www)\b|:\/\//i.test(o)) return true;
  if (/(?:\+?1[\s.\-]?)?\(?\d{3}\)?[\s.\-]{0,3}\d{3}[\s.\-]{0,3}\d{4}(?!\d)|(?<!\d)\d{3}[\s.\-]\d{4}(?!\d)/.test(o)) return true;
  for (const m of o.matchAll(/([A-Za-z0-9\-]+)(?=\s*(?:\.|\(\s*\.\s*\)|\bdot\b)\s*([A-Za-z]{2,24})\b)/gi))
    if (TLDS.has(m[2].toLowerCase()) && !/^\d+$/.test(m[1])) return true;
  return false;
};
// which bank flags need one of OUR facts to be true (the AI's pick is dropped otherwise); price and recall flags take their numbers from us
function flagGate(id, c) {
  const { pc, yd, upkeep, fixes, nums, year } = c, gen = yd.generation, soon = upkeep ? upkeep.soon : [];
  switch (id) {
    case 'recalls-to-verify': return !!(yd.recalls && yd.recalls.count);
    case 'airbag-recall': return !!(yd.recalls && yd.recalls.list.some(x => /air ?bag/i.test(x.part || '')));
    case 'open-investigation': return !!yd.open_investigation;
    case 'high-complaints': return !!(yd.complaint_score && yd.complaint_score.score > 100);
    case 'worst-year': return !!(gen && gen.worst_year && (gen.worst_year.year === year || (yd.lemon_score && gen.worst_year.lemon_score != null && yd.lemon_score.score <= gen.worst_year.lemon_score + 5)));
    case 'maintenance-overdue': return !!(upkeep && upkeep.done.length);
    case 'known-failure-window': case 'high-miles-for-weak-part': return soon.some(m => m.watch);
    case 'costly-repairs-ahead': return soon.some(m => !m.watch && m.cost);
    case 'listed-repairs': return fixes.length > 0;
    case 'mileage-missing': return nums.miles == null;
    case 'price-far-below': case 'price-below': case 'price-high': return PRICE_FLAG[pc.verdict] === id;
    default: return true;
  }
}
function fillFlag(f, c) {
  const { pc, yd, read, price } = c;
  const gap = pc.verdict === 'far-below' || pc.verdict === 'below' ? pc.below_private_low_by : price != null && pc.private_party && price > pc.private_party[1] ? price - pc.private_party[1] : null;
  const slot = { gap: gap != null ? usd(gap) : null, band: pc.miles_band || null, recalls: yd.recalls ? yd.recalls.count : null, year: read.year, car: read.car ? read.car.name : null };
  const keys = [...f.why.matchAll(/\{(\w+)\}/g)].map(m => m[1]);
  const why = keys.every(k => slot[k] != null) ? f.why.replace(/\{(\w+)\}/g, (m, k) => String(slot[k])) : (f.why0 || f.why.replace(/\{\w+\}/g, ''));
  return { id: f.id, title: f.title, why, ask: f.ask };
}
// a quote that reports finished work (English or Spanish) and says nothing about a problem now
const DONE_RE = /(\bse le (cambi|hizo|hicieron|puso|pusieron|reemplaz|arregl)|\ble (cambiaron|hicieron|pusieron)|\b(cambiad[oa]s?|nuev[oa]s?|reci[eé]n|reemplazad[oa]s?|arreglad[oa]s?|replaced|new|brand new|recently|was (done|fixed|replaced|changed)|were (done|fixed|replaced|changed)|has (new|been)|just (did|done|had|got|replaced|put))\b)/i;
const NEED_RE = /\b(needs?|necesita|necesitan|falla|fallando|no (funciona|sirve|prende|enciende|jala)|hay que|leak(s|ing)?|gotea|tira (aceite|agua)|broken|rot[oa]s?|not working|doesn'?t work|bad|issue|problem|problema|check engine|luz de|da (problema|falla)|ruido|noise|grind(s|ing)?|slips?|patina)\b/i;
export const doneNotNeeded = q => !!q && DONE_RE.test(q) && !NEED_RE.test(q);
// raw = lc-ai's checked ids; ctx = our facts for this check. Returns the result the page shows (all text ours, quotes labeled), the
// repairs for fixesFrom, warnings, and the note (never shown; store_lib keeps it in lc_notes).
export function buildResult(raw, ctx) {
  const { text, pc, yd, upkeep, nums, read } = ctx, warnings = [];
  const inj = adInjection(text) || raw.ad_has_instructions === true || (raw.red_flags || []).some(f => f.id === 'ad-has-ai-instructions');
  const rids = yd.recalls && yd.recalls.list ? yd.recalls.list.map(x => x.id) : [], fset = ctx.fset || new Set();
  // quotes: exact (spacing-normalized) substrings of the pasted text, never on a screenshot-only check or an ad that talks to AI tools
  const hay = sq1(text), quotes = [];
  let contact = false;
  for (const q0 of (raw.quotes || []).slice(0, 4)) {
    const q = sq1(q0);
    if (!q || q.length > 120 || !hay || inj || !hay.includes(q)) { quotes.push(null); continue; }
    if (contactSignal(q)) { contact = true; quotes.push(null); continue; }
    quotes.push(hasContact(q, rids, fset) ? null : q);
  }
  const quoteOf = id => { const i = /^q([1-4])$/.exec(id || ''); return i ? quotes[Number(i[1]) - 1] || null : null; };
  // each quote labels one repair at most (the first that points to it): a quote the model reused can't sit under the wrong job
  // 12-02 r8 backstop: a quote that says the work was DONE ("se le cambiaron las brakes", "new tires") is never a repair the car needs
  const usedQ = new Set(), fixes = (raw.repairs || []).map(f => { const id = f.quote_id, q = usedQ.has(id) ? null : quoteOf(id); if (q) usedQ.add(id); return { job: f.job, what: q || '' }; })
    .filter(f => !doneNotNeeded(f.what));
  const c = { pc, yd, upkeep, fixes, nums, read, year: read.year, price: nums.price };
  // flags: the AI's picks that our facts allow, plus the ones code always raises
  const picked = new Map();
  for (const f of raw.red_flags || []) if (FLAG.has(f.id) && !picked.has(f.id) && flagGate(f.id, c)) picked.set(f.id, quoteOf(f.quote_id));
  if (contact) picked.set('seller-contact-elsewhere', null);
  if (inj) picked.set('ad-has-ai-instructions', null);
  if (pc.verdict === 'far-below') picked.set('price-far-below', picked.get('price-far-below') || null);
  const flags = [...picked].sort((a, b) => FLAG.get(a[0]).rank - FLAG.get(b[0]).rank).slice(0, MAX_FLAGS)
    .map(([id, quote]) => ({ ...fillFlag(FLAG.get(id), c), quote: quote || undefined }));
  // questions: the bank's text; receipts first when maintenance should already be done; at least 3
  let qs = [...new Set((raw.questions || []).filter(id => QTEXT.has(id)))];
  if (upkeep && upkeep.done.length && !qs.includes('receipts-due-maintenance')) qs.unshift('receipts-due-maintenance');
  for (const id of DEFAULT_Q) if (qs.length < 3 && QTEXT.has(id) && !qs.includes(id)) qs.push(id);
  const questions = qs.slice(0, MAX_Q).map(id => QTEXT.get(id));
  // the verdict: the AI's pick, never softer than what code saw
  let vid = BANK.verdicts[raw.verdict_id] ? raw.verdict_id : 'check-closely';
  if (inj || contact) vid = atLeast(vid, 'risky');
  else if (pc.verdict === 'far-below') vid = atLeast(vid, 'check-closely');
  // the short "why": verdict, price gap, repairs, recalls, top 2 flags (all ours)
  const why = [BANK.verdicts[vid]];
  const ps = pricePlain(pc, nums.price); if (ps) why.push(ps);
  const nfx = fixes.length; if (nfx) why.push(`The ad lists ${nfx} repair${nfx === 1 ? '' : 's'} the car needs now (our costs are under Repairs).`);
  const nr = yd.recalls ? yd.recalls.count : 0; if (nr) why.push(`${nr} recall${nr === 1 ? '' : 's'} for this model year; run the VIN.`);
  const top = flags.filter(f => !/^price-|^recalls-to-verify$/.test(f.id)).slice(0, 2).map(f => f.title);
  if (top.length) why.push(`Watch for: ${top.join('; ')}.`);
  if (contact) warnings.push('links');
  if (inj) warnings.push('instructions');
  return {
    result: { verdict_id: vid, verdict: BANK.verdicts[vid], why, price: codePrice(pc), recalls: codeRecalls(yd), flags, questions, ad_has_instructions: inj },
    fixes, warnings, note: typeof raw.unlisted_note === 'string' ? raw.unlisted_note.slice(0, 200) : '',
  };
}
// one plain line on the price, from our price check only
function pricePlain(pc, price) {
  switch (pc.verdict) {
    case 'far-below': case 'below': return `The asking price is ${usd(pc.below_private_low_by)} under our private-seller range for ${pc.miles_band}.`;
    case 'fair-private': return `The asking price is inside our private-seller range for ${pc.miles_band}.`;
    case 'fair-dealer': return `The asking price is inside our dealer range for ${pc.miles_band}.`;
    case 'a-bit-high': case 'high': return `The asking price is ${usd(price - pc.private_party[1])} over our private-seller range for ${pc.miles_band}.`;
    case 'no-price': return 'We could not read an asking price.';
    default: return null;
  }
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
    salvage: hit(t, /\bsalvaged?\b(?!\s*(yard|parts?)\b)|t[ií]tulo\s+(de\s+)?(salvamento|rescate|rescatado)\b/),
    rebuilt: hit(t, /\b(rebuilt|reconstructed|rebuildable)\s+(title|status)\b|\btitle\s*(status)?\s*[:-]?\s*(is\s+)?(rebuilt|reconstructed)\b|\b(rebuilt|r)\s*-\s*title\b|t[ií]tulo\s+(reconstruido|rebuilt)\b/),
    buyback: hit(t, /\blemon\s*(law)?\s*(buy\s*-?\s*back|title)\b|\b(manufacturer|factory)\s+buy\s*-?\s*back\b|\bbuyback\s+title\b/),
    flood: hit(t, /\bflood(ed)?\s*(title|damaged?|car|vehicle|truck)\b|\btitle\s*[:-]?\s*flood\b|\bwater\s+damaged?\b|\bwas\s+flooded\b|\binundad[oa]\b|\binundaci[oó]n\b|\bda[nñ]os?\s+por\s+agua\b/),
  };
}
// the row's fields (store_lib.js adds the keyed hash). null = nothing worth keeping (a bad number in the ad).
export function adFacts(text, prep) {
  const { read, nums } = prep;
  if (!read || !read.car || !read.year || prep.agrees === false) return null;
  if (nums.price != null && !(nums.price >= 500 && nums.price <= 500000)) return null;
  if (nums.miles != null && !(nums.miles >= 0 && nums.miles <= 500000)) return null;
  const pl = readPlace(text), tf = readTitle(text);
  // 12-04: under 1,000 miles on a car 3+ model years old is a misread ("187,xxx" was once kept as 187): kept with the miles unknown
  const miles = nums.miles != null && nums.miles < 1000 && read.year <= maxYear() - 4 ? null : nums.miles;
  return { model: read.car.id, year: read.year, trim: prep.ek || null, miles, price: nums.price, seller: nums.seller, state: pl.state, zip3: pl.zip3,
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

// ---------------------------------------------------------------- 12-02 v2 (Elijah): the shopper confirms the car, may add a screenshot of the ad,
// and gets "maintenance at this mileage" + "what to offer". Everything in this block is code: the AI never picks a number here.
//   car fields: {year, model (our id), trim ('' | short text, e.g. "IS 250"), miles (required), price (optional)}
//   images: [{type: image/jpeg|png|webp, data: base64}] (1-3, each <= 2 MB; the page shrinks each to ~1600 px first). Untrusted, like the ad text.
export const IMG = { TYPES: ['image/jpeg', 'image/png', 'image/webp'], MAX_BYTES: 2 * 1024 * 1024, MAX_N: 3 };
export const IMG_B64_MAX = Math.ceil(IMG.MAX_BYTES / 3) * 4;
const B64 = /^[A-Za-z0-9+/]+={0,2}$/;
const MAGIC = { 'image/jpeg': b => b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff, 'image/png': b => [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a].every((x, i) => b[i] === x),
  'image/webp': b => String.fromCharCode(...b.slice(0, 4)) === 'RIFF' && String.fromCharCode(...b.slice(8, 12)) === 'WEBP' };
// null when there is no image; throws LcError('image') when it isn't one allowed image (type, size, base64, and the file's own first bytes)
export function checkImage(im) {
  if (im == null) return null;
  if (typeof im !== 'object' || Array.isArray(im) || Object.keys(im).some(k => k !== 'type' && k !== 'data')) throw new LcError('image', 400);
  const { type, data } = im;
  if (!IMG.TYPES.includes(type) || typeof data !== 'string' || data.length < 200 || data.length > IMG_B64_MAX || data.length % 4 || !B64.test(data)) throw new LcError('image', 400);
  let head; try { head = Array.from(atob(data.slice(0, 16)), c => c.charCodeAt(0)); } catch { throw new LcError('image', 400); }
  if (!MAGIC[type](head)) throw new LcError('image', 400);
  return { type, data };
}
// the screenshots: null when there are none; throws LcError('image') for more than 3 or any one that fails checkImage
export function checkImages(list) {
  if (list == null) return null;
  if (!Array.isArray(list) || list.length > IMG.MAX_N) throw new LcError('image', 400);
  const out = list.map(checkImage).filter(Boolean);
  if (out.length !== list.length) throw new LcError('image', 400);
  return out.length ? out : null;
}
// 12-02 r6: the trim is optional and never blocks a check. Cleaned (invisible marks, no-break spaces), letters with accents allowed,
// up to 60; anything else (or anything that looks like a link or contact) is dropped, not refused.
const TRIM_OK = /^[\p{L}\p{N} .,\-/+&()':]{0,60}$/u;
export function cleanTrim(v) {
  const t = String(v == null ? '' : v).normalize('NFKC').replace(/[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]/g, '')
    .replace(/[\s\u00a0]+/g, ' ').trim();
  return t && TRIM_OK.test(t) && !hasContact(t) ? t : '';
}
const int = v => (typeof v === 'number' && Number.isInteger(v)) ? v : (typeof v === 'string' && /^\d{1,7}$/.test(v.replace(/,/g, '')) ? Number(v.replace(/,/g, '')) : NaN);
// the shopper-confirmed fields -> {read, nums, trim}; throws LcError('fields:<field>') naming the first field that's off (the page checks the same first)
export function readFields(car, idx, text) {
  if (!car || typeof car !== 'object' || Array.isArray(car)) throw new LcError('fields', 400);
  const m = prepIndex(idx).byId.get(typeof car.model === 'string' ? car.model : '');
  const year = int(car.year), miles = int(car.miles), price = car.price == null || car.price === '' ? null : int(car.price);
  const bad = !m ? 'model' : !(year >= MIN_YEAR && year <= maxYear()) ? 'year' : !(miles >= 0 && miles <= 600000) ? 'miles'
    : price != null && !(price >= 500 && price <= 500000) ? 'price' : null;
  if (bad) { console.log('lc: fields', bad); throw new LcError('fields:' + bad, 400); }
  const trim = cleanTrim(car.trim);
  if (!trim && car.trim != null && String(car.trim).trim()) console.log('lc: trim dropped');
  const seller = text ? readNumbers(text).seller : null;
  return { read: { year, car: m }, nums: { miles, price, seller }, trim };
}
// which of the generation's engines the trim / ad names: the label's model names ("IS 250") or its size ("2.5L"); one clear match or null
// 12-04 bug fix (a BMW 535i ad was checked as a 528i): names are matched as whole words of the ad, never as a substring of the ad with its
// spaces taken out (the old way, "in 2013" -> "n2013" held "N20", the 528i's engine code), and every model or engine code inside the label
// counts ("N55, 535i; 2011 528i used the non-turbo N52" names 535i), so the ad's own words pick the engine.
const nz = s => String(s || '').toLowerCase().replace(/[^a-z0-9.]/g, '');
const ENG_SKIP = /^(?:\d\.\d[lt]?|\d+v|[ivwh]\d{1,2}|\d+-?(?:speed|spd)|\d+kw)$/i;
export function engineNames(label) {
  const names = new Set(), par = /\(([^)]*)\)/.exec(label), disp = /^(\d\.\d)\s*([LT])\b/i.exec(label);
  if (par) for (let x of par[1].split(/,|\/|;|\bincl\.|\bwith\b/)) { x = x.trim(); if (/\d/.test(x) && x.length >= 3 && x.length <= 14) names.add(nz(x)); }
  for (const w of String(label).split(/[\s,\/;()]+/)) { const n = nz(w); if (n.length >= 3 && /[a-z]/.test(n) && /\d/.test(n) && !ENG_SKIP.test(n)) names.add(n); }
  if (disp) names.add(disp[1] + disp[2].toLowerCase());
  return [...names].filter(n => n.length >= 3);
}
export function engineFor(text, eng) {
  if (!text || !eng) return null;
  const toks = String(text).toLowerCase().replace(/(\d\.\d)\s*-?\s*lit(?:er|re)s?\b/g, '$1l').split(/[^a-z0-9.]+/).map(x => x.replace(/^\.+|\.+$/g, '')).filter(Boolean);
  const win = new Set();
  for (let i = 0; i < toks.length; i++) { let s = ''; for (let k = 0; k < 4 && i + k < toks.length; k++) { s += toks[i + k]; win.add(s); } }
  // the engine whose names the ad uses most ("528i, N20" -> the N20 even though the 2011 528i had another engine); a tie = not sure
  const hits = Object.entries(eng).map(([k, label]) => [k, engineNames(label).filter(n => win.has(n)).length]).filter(x => x[1]).sort((a, b) => b[1] - a[1]);
  return hits.length && (hits.length === 1 || hits[0][1] > hits[1][1]) ? hits[0][0] : null;
}
export const genFor = (V, year) => { if (!V || !V.gens) return null; for (const [id, g] of Object.entries(V.gens)) if (g.y[0] <= year && year <= g.y[1]) return { id, ...g }; return null; };
const r10 = n => Math.round(n / 10) * 10;
// our estimate for one repair on this car: {lo, hi, mid, own?: {n, lo, hi}} (rows for this engine; engine unknown = the whole span)
export function costFor(G, slug, ek) {
  const rows = (G && G.cost && G.cost[slug]) || [];
  let use = rows.filter(r => r[0] == null || r[0] === ek);
  if (!use.length) use = rows;
  if (!use.length) return null;
  const lo = Math.min(...use.map(r => r[1])), hi = Math.max(...use.map(r => r[2])), o = use.find(r => r.length > 3);
  return { lo, hi, mid: r10((lo + hi) / 2), own: o ? { n: o[3], lo: o[4], hi: o[5] } : undefined };
}
const MJOB = { 'spark-plugs': ['Spark plugs', 'spark-plugs', 'spark-plugs'], 'timing-belt': ['Timing belt', 'timing-belt', null], 'water-pump': ['Water pump', 'water-pump', null],
  coolant: ['Coolant change', 'coolant-flush', null], 'transmission-fluid': ['Transmission fluid', 'transmission-fluid', null], 'brake-fluid': ['Brake fluid', 'brake-fluid', null],
  'differential-fluid': ['Differential fluid', 'differential-fluid', null], 'transfer-case-fluid': ['Transfer case fluid', 'transfer-case-fluid', null], 'valve-clearance': ['Valve clearance check', null, null],
  'drive-belt': ['Drive belt', null, null] };   // job -> [name, cost slug (repair estimates; fluids from data/fluid_est.json via listing_v2.py), DIY card key]
const FIX_DIY = { brakes: 'brake-pads', battery: 'battery', 'spark-plugs': 'spark-plugs' };
export const SOON_MI = 15000;
const diyLink = (yp, G, key) => yp && key && G && (G.diy || []).includes(key) ? `${yp}#diy-${key}` : null;
// the due points of one interval: first (or every), then every `every`
function dueOf(it, miles) {
  const first = it.first_mi || it.every_mi, ev = it.every_mi;
  if (miles < first) return { last: null, next: first };
  if (!ev) return { last: first, next: null };
  const last = first + Math.floor((miles - first) / ev) * ev;
  return { last, next: last + ev };
}
// maintenance at this mileage, from the maker's schedule for this engine: {done: [...], soon: [...], need_engine, from_year} or null (no schedule)
// 12-04: a job the maker's schedule ties to the other transmission ("Automatic transaxle, fluid and filter" on a manual car) is left out
const otherTrans = (trans, s) => trans === 'manual' ? /\bautomatic\b|\bCVT\b|\bATF\b|\bauto(?:matic)? trans/i.test(s || '') : trans === 'automatic' ? /\bmanual (?:trans|gearbox|transaxle)/i.test(s || '') : false;
export function maintAt(G, year, ek, miles, yearPage, trans = null) {
  const Mt = G && G.maint;
  if (!Mt || miles == null) return null;
  const engs = Object.keys(G.eng || {}), one = engs.length <= 1, src = ids => (ids || []).map(i => Mt.src[i]).filter(Boolean);
  const span = it => it.years || G.y, fitsEng = it => !it.engines || !it.engines.length || !ek || it.engines.includes(ek);
  const byJob = new Map();
  for (const it of Mt.items || []) { if (!MJOB[it.job] || !fitsEng(it) || otherTrans(trans, it.note)) continue; if (!byJob.has(it.job)) byJob.set(it.job, []); byJob.get(it.job).push(it); }
  const done = [], soon = [];
  let needEngine = false, fromYear = null;
  for (const [job, its0] of byJob) {
    let its = its0.filter(it => span(it)[0] <= year && year <= span(it)[1]), from = null;
    if (!its.length) {                                              // no schedule for this exact year: the nearest year in the generation, said on the page
      const d = it => Math.min(Math.abs(span(it)[0] - year), Math.abs(span(it)[1] - year)), best = Math.min(...its0.map(d));
      its = its0.filter(it => d(it) === best); from = year < span(its[0])[0] ? span(its[0])[0] : span(its[0])[1];
    }
    if (!ek && !one) {                                              // engine unknown: only when every engine has the same interval
      const same = new Set(its.map(it => `${it.first_mi}|${it.every_mi}`)).size === 1;
      const cover = its.some(it => !it.engines || !it.engines.length) || engs.every(k => its.some(it => (it.engines || []).includes(k)));
      if (!same || !cover) { needEngine = true; continue; }
    }
    const it = its[0], { last, next } = dueOf(it, miles), [name, slug, dk] = MJOB[job];
    const row = { job, name, last, next, every: it.every_mi || null, first: it.first_mi || null, note: it.note || null, src: src(it.src), from_year: from,
      cost: slug ? costFor(G, slug, ek) : null, diy: diyLink(yearPage, G, dk) };
    if (from) fromYear = from;
    if (last != null) done.push(row);
    else if (next != null && next - miles <= SOON_MI) soon.push(row);
  }
  for (const w of Mt.watch || []) {
    const ok = !w.engines || !w.engines.length || (ek ? w.engines.includes(ek) : one);
    if (!MJOB[w.job] || !ok || otherTrans(trans, w.why)) continue;
    const [name, slug, dk] = MJOB[w.job];
    soon.push({ job: w.job, name, watch: true, why: w.why, src: src(w.src), cost: slug ? costFor(G, slug, ek) : null, diy: diyLink(yearPage, G, dk) });
  }
  // Honda/Acura oil-life minder generations: the manual gives no fixed miles, so we never invent them; the page says to ask for the records
  const minder = Mt.minder === true || undefined;
  if (!done.length && !soon.length && !needEngine && !minder) return null;
  done.sort((a, b) => b.last - a.last); soon.sort((a, b) => (a.next || 1e9) - (b.next || 1e9));
  return { miles, engine: ek ? G.eng[ek] : null, done, soon, need_engine: needEngine || undefined, from_year: fromYear, minder };
}
// the repairs the ad says the car needs (the AI picks each from our fixed list of jobs; the cost is ours)
const AUTO_ONLY = new Set(['torque-converter', 'valve-body', 'tcm']);   // 12-04: never priced as such on a car the ad says is a manual
export function fixesFrom(list, G, V, ek, yearPage, trans = null) {
  const seen = new Set(), out = [];
  for (const f of list || []) {
    const job = f.job === 'other' || !(V && V.names && V.names[f.job]) || (trans === 'manual' && AUTO_ONLY.has(f.job)) ? 'other' : f.job;
    if (job !== 'other' && seen.has(job)) continue; seen.add(job);
    out.push({ job, name: job === 'other' ? null : V.names[job], what: f.what || '', cost: job === 'other' ? null : costFor(G, job, ek), diy: diyLink(yearPage, G, FIX_DIY[job]) });
    if (out.length >= 5) break;
  }
  return out;
}
// what to offer (code only): our private-seller range for the mileage band, minus each repair the ad lists that we can price, minus each
// maintenance job that should already be done (receipts would bring it back). Rounded down to $50. One step per number, for the page.
const r50 = n => Math.floor(n / 50) * 50;
export function offerFor(pc, price, fixes, upkeep) {
  if (!pc || !pc.private_party) return null;
  const [pl, ph] = pc.private_party, steps = [{ k: 'range', lo: pl, hi: ph, band: pc.miles_band }];
  let off = 0, offAd = 0, offMaint = 0;
  const fixed = new Set(fixes.map(f => f.job));
  for (const f of fixes) if (f.cost) { steps.push({ k: 'fix', what: f.what, name: f.name, amt: f.cost.mid }); off += f.cost.mid; offAd += f.cost.mid; }
  for (const f of fixes) if (!f.cost) steps.push({ k: 'fix-unpriced', what: f.what });
  for (const m of (upkeep && upkeep.done) || []) if (m.cost && !fixed.has(m.job)) { steps.push({ k: 'maint', name: m.name, at: m.last, amt: m.cost.mid }); off += m.cost.mid; offMaint += m.cost.mid; }
  const lo = pl - off, hi = ph - off;
  if (lo < pl * 0.25) return { kind: 'project', steps, off };
  steps.push({ k: 'asis', lo: r50(lo), hi: r50(hi) });
  let open, walk, kind;
  if (price == null) { kind = 'no-price'; open = r50(lo); walk = r50(hi); }
  else if (price > hi) { kind = 'over'; open = r50(lo); walk = r50(hi); }
  else if (price >= lo) { kind = 'inside'; open = r50(lo); walk = price; }
  // 12-02 r8: already under what it's worth as-is. Don't push a lowball: only the repairs the ad says it needs come off; with none,
  // there's no counter-offer at all (the page says "already priced low, find out why"). far = more than 30% under our private range.
  else if (offAd > 0) { kind = 'under'; open = r50(price - offAd); walk = price; if (open < price * 0.25) open = r50(price * 0.25); }
  else { kind = 'low'; open = null; walk = price; }
  if (open != null && open > walk) open = walk;
  const gap = price != null && price < pl ? pl - price : 0, far = price != null && price < pl * 0.7;
  return { kind, open, walk, asis: [r50(lo), r50(hi)], off, off_ad: offAd, off_maint: offMaint, steps, gap, far: far || undefined };
}
// ---------------------------------------------------------------- 12-04 "Parts this car will need soon" (Elijah): eBay Partner Network search links
// 3-5 parts for THIS car at THIS mileage, all picked by code from what the check already worked out: repairs the ad says it needs, the
// maker's maintenance due now or soon, the engine's known weak spots, then the model year's top owner-reported failures (our NHTSA data,
// yd.parts_that_fail, the same names as data/top_fails.json) and, only to reach 3, common wear parts. No prices, no part numbers, no fitment
// claims: each link is an eBay search for "<year> <car> [<engine size>] <part>", built exactly like ebay_parts.py ebay_url() (same EPN
// parameters and campaign id, URL-encoded the same way), with customid lc-<model>-<year>-<part> so EPN reports show the Listing Checker.
export const EPN = { CAMPID: '5339264853', NOTE: 'We earn a commission if you buy through these eBay links.', FIT: 'eBay search results, not checked for fit. Match the part to the trim and engine before you buy.' };
const pyQuote = v => encodeURIComponent(String(v)).replace(/[!'()*]/g, c => '%' + c.charCodeAt(0).toString(16).toUpperCase());   // = urllib.parse.quote(v, safe='')
export function ebayUrl(q, customid) {
  if (!/^\d{10}$/.test(EPN.CAMPID)) return null;                       // like ebay_parts.py: no real campaign id = no links at all
  const p = [['_nkw', q], ['_sacat', '6030'], ['mkcid', '1'], ['mkrid', '711-53200-19255-0'], ['siteid', '0'], ['campid', EPN.CAMPID], ['customid', customid], ['toolid', '10001'], ['mkevt', '1']];
  return 'https://www.ebay.com/sch/i.html?' + p.map(([k, v]) => k + '=' + pyQuote(v)).join('&');
}
// part key -> [eBay search words, label, engine part (the search adds the engine size)]
const PART = {
  'spark-plugs': ['spark plugs', 'Spark plugs', 1], 'timing-belt': ['timing belt kit', 'Timing belt kit', 1], 'water-pump': ['water pump', 'Water pump', 1],
  'drive-belt': ['serpentine belt', 'Drive belt', 1], 'ignition-coil': ['ignition coil', 'Ignition coil', 1], 'alternator': ['alternator', 'Alternator', 1], 'starter': ['starter', 'Starter', 1],
  'fuel-pump': ['fuel pump', 'Fuel pump', 1], 'timing-chain': ['timing chain kit', 'Timing chain kit', 1], 'thermostat': ['thermostat', 'Thermostat', 1], 'radiator': ['radiator', 'Radiator', 1],
  'oxygen-sensor': ['oxygen sensor', 'Oxygen sensor', 1], 'catalytic-converter': ['catalytic converter', 'Catalytic converter', 1], 'head-gasket': ['head gasket set', 'Head gasket set', 1],
  'valve-cover-gasket': ['valve cover gasket', 'Valve cover gasket', 1], 'maf-sensor': ['mass air flow sensor', 'MAF sensor', 1], 'crank-sensor': ['crankshaft position sensor', 'Crank sensor', 1],
  'cam-sensor': ['camshaft position sensor', 'Cam sensor', 1], 'throttle-body': ['throttle body', 'Throttle body', 1], 'engine-mounts': ['engine mount', 'Engine mount', 1], 'turbocharger': ['turbocharger', 'Turbocharger', 1],
  'egr': ['EGR valve', 'EGR valve', 1], 'torque-converter': ['torque converter', 'Torque converter', 0], 'clutch': ['clutch kit', 'Clutch kit', 1],
  'brake-pads': ['brake pads', 'Brake pads', 0], 'brakes': ['brake pads and rotors', 'Brake pads and rotors', 0], 'battery': ['battery', 'Battery', 0], 'ac-compressor': ['AC compressor', 'A/C compressor', 0],
  'ac-condenser': ['AC condenser', 'A/C condenser', 0], 'wheel-bearing': ['wheel bearing', 'Wheel bearing', 0], 'control-arm': ['control arm', 'Control arm', 0], 'tie-rods': ['tie rod end', 'Tie rod end', 0],
  'struts': ['struts', 'Struts', 0], 'cv-axle': ['CV axle', 'CV axle', 0], 'window-regulator': ['window regulator', 'Window regulator', 0], 'door-lock-actuator': ['door lock actuator', 'Door lock actuator', 0],
  'backup-camera': ['backup camera', 'Backup camera', 0], 'headlight-assembly': ['headlight assembly', 'Headlight assembly', 0], 'steering-rack': ['steering rack', 'Steering rack', 0],
  'power-steering-pump': ['power steering pump', 'Power steering pump', 0], 'abs-module': ['ABS module', 'ABS module', 0], 'brake-booster': ['brake booster', 'Brake booster', 0],
  'engine-air-filter': ['engine air filter', 'Engine air filter', 1], 'cabin-air-filter': ['cabin air filter', 'Cabin air filter', 0],
};
const FIX_PART = { 'ignition-coils': 'ignition-coil', 'control-arms': 'control-arm', 'ball-joints': 'control-arm', turbo: 'turbocharger' };   // the repair jobs' slugs -> part keys
// data/top_fails.json names -> part key (ebay_parts.py EBP_FAIL: only failures that ARE one part)
const FAIL_PART = { Headlights: 'headlight-assembly', Alternator: 'alternator', Starter: 'starter', 'Water pump': 'water-pump', 'Power window regulator': 'window-regulator',
  'A/C compressor': 'ac-compressor', 'A/C condenser': 'ac-condenser', 'Ignition coils / misfire': 'ignition-coil', 'Fuel pump': 'fuel-pump', 'Timing chain': 'timing-chain',
  Turbocharger: 'turbocharger', 'Catalytic converter': 'catalytic-converter', 'Head gasket': 'head-gasket', 'Torque converter': 'torque-converter',
  'Steering rack / power steering': 'steering-rack', 'Ball joint / control arm': 'control-arm', 'Wheel bearing': 'wheel-bearing', 'Door lock actuator': 'door-lock-actuator',
  'Backup camera': 'backup-camera', 'Brakes: ABS module / pump': 'abs-module', 'Brake booster / hard pedal': 'brake-booster' };
const EV_IDS = new Set(['tesla-model-s', 'tesla-model-3', 'tesla-model-x', 'tesla-model-y', 'nissan-leaf', 'chevrolet-bolt', 'chevy-bolt']);
const EV_SKIP = new Set(['spark-plugs', 'timing-belt', 'timing-chain', 'drive-belt', 'ignition-coil', 'alternator', 'starter', 'fuel-pump', 'oxygen-sensor', 'catalytic-converter', 'head-gasket',
  'valve-cover-gasket', 'maf-sensor', 'crank-sensor', 'cam-sensor', 'throttle-body', 'turbocharger', 'egr', 'engine-air-filter', 'torque-converter', 'clutch']);
const kmi = n => Math.round(n).toLocaleString('en-US');
export function partsFor({ read, yd, G, ek, trans = null, upkeep = null, fixes = [], miles = null }) {
  if (!read || !read.car || !read.year) return null;
  const ev = EV_IDS.has(read.car.id), out = [], seen = new Set();
  const add = (key, why) => {
    if (!PART[key] || seen.has(key) || out.length >= 5 || (ev && EV_SKIP.has(key))) return;
    if ((trans === 'manual' && key === 'torque-converter') || (trans === 'automatic' && key === 'clutch')) return;
    seen.add(key); out.push({ key, why });
  };
  for (const f of fixes || []) add(FIX_PART[f.job] || f.job, 'The listing says it needs this');
  for (const m of (upkeep && upkeep.done) || []) add(m.job, `Was due at ${kmi(m.last)} miles: replace it unless there's a receipt`);
  for (const m of (upkeep && upkeep.soon) || []) add(m.job, m.watch ? 'A known weak spot on this engine' : `Due at ${kmi(m.next)} miles`);
  // the year's top owner-reported failures: the ones that usually show up around this mileage first, then by complaints
  const pf = ((yd && yd.parts_that_fail) || []).filter(p => FAIL_PART[p.part]);
  const near = p => miles != null && p.miles && p.miles.p25 != null && p.miles.p75 != null && miles >= p.miles.p25 * 0.8 && miles <= p.miles.p75 * 1.3;
  pf.sort((a, b) => (near(b) - near(a)) || ((b.complaints || 0) - (a.complaints || 0)));
  for (const p of pf) add(FAIL_PART[p.part], `${kmi(p.complaints || 0)} owner complaint${p.complaints === 1 ? '' : 's'} for this year` + (p.miles && p.miles.median ? `, often near ${kmi(p.miles.median)} miles` : ''));
  for (const k of ['brake-pads', 'engine-air-filter', 'battery', 'cabin-air-filter']) { if (out.length >= 3) break; add(k, 'Common wear part'); }
  const disp = (/^(\d\.\d)\s*L\b/i.exec((G && ek && G.eng && G.eng[ek]) || '') || [])[1];
  const items = out.map(({ key, why }) => {
    const [w, label, engPart] = PART[key], q = `${read.year} ${read.car.name}${engPart && disp ? ' ' + disp + 'L' : ''} ${w}`;
    return { key, label, why, url: ebayUrl(q, `lc-${read.car.id}-${read.year}-${key}`) };
  }).filter(x => x.url);
  return items.length ? { note: EPN.NOTE, fit: EPN.FIT, items } : null;
}

// what the page pre-fills from pasted text: no paid call (POST /lc/read)
export async function readAd(env, text) {
  const idx = await siteJson(env, '/listing-check/d/index.json');
  if (!idx) throw new LcError('data', 503);
  const read = readCar(text, idx), nums = readNumbers(text);
  let engine = null;
  if (read.car) {
    const M = await siteJson(env, `/listing-check/d/${lcFile(read.car.id)}.json`), G = M && read.year ? genFor(M.v2, read.year) : null;
    if (G) { const k = engineFor(text, G.eng); engine = k ? G.eng[k] : null; }
  }
  // 12-04: the page warns before the shopper confirms anything (the check itself refuses these too, without using a check)
  const region = regionOf(text), thin = thinAd(text);
  return { year: read.year, model: read.car ? read.car.id : null, name: read.car ? read.car.name : null, miles: nums.miles, price: nums.price, seller: nums.seller, engine,
    trans: readTrans(text), km: nums.km || null, ...(region !== 'us' ? { region } : {}), ...(thin ? { thin: true } : {}) };
}

export class LcError extends Error { constructor(code, status) { super(code); this.code = code; this.status = status; } }

// The check in two steps (12-02 security review: no data is found out BEFORE a check is taken, so a no-data paste never costs anything).
// prepCheck: read the ad (or the shopper's fields) and our data, no paid call. {kind: 'nodata', read, why, range}, {kind: 'refuse', why: 'non-us' |
// 'thin'} (12-04: a listing from another country, or one line / a bare link: refused before anything is taken) or {kind: 'ready', ...}.
// v2: with `car` (the confirmed fields) those drive the lookup instead of the regex guesses; a screenshot needs them (no paid OCR before prep).
// round 2: `mismatch` = the pasted text names a different car or year than the fields (warned on the page, never kept in the ad stats);
// `agrees` = the text's own car, year, miles and price are exactly the fields (only then can the ad feed lc_ads: typed or screenshot-only
// numbers never do, so a made-up screenshot or made-up fields can't steer the asking-price stats).
export async function prepCheck(env, text, car = null, images = null) {
  const idx = await siteJson(env, '/listing-check/d/index.json');
  if (!idx) throw new LcError('data', 503);
  if (images && !car) throw new LcError('fields', 400);
  text = text || '';
  let read, nums, trim = '', mismatch = false, agrees = true;
  if (car) {
    ({ read, nums, trim } = readFields(car, idx, text));
    const tr = text.length >= LC.MIN_IN ? readCar(text, idx) : { car: null, year: null }, tn = readNumbers(text);
    mismatch = !!(tr.car && tr.car.id !== read.car.id) || !!(tr.year && tr.year !== read.year);
    agrees = !mismatch && !!tr.car && tr.year === read.year && tn.miles === nums.miles && tn.price === nums.price;
  } else { read = readCar(text, idx); nums = readNumbers(text); }
  const refuse = why => ({ kind: 'refuse', why, read: { year: read.year, car: read.car ? read.car.name : null, model: read.car ? read.car.id : null } });
  if (text && regionOf(text) !== 'us') return refuse('non-us');
  if (thinAd(text, images)) return refuse('thin');
  const M = read.car ? await siteJson(env, `/listing-check/d/${lcFile(read.car.id)}.json`) : null;
  const yd = M && read.year && M.years[String(read.year)];
  const G = M && read.year ? genFor(M.v2, read.year) : null;
  const engs = G ? Object.keys(G.eng || {}) : [];
  // 12-04: the ad's own words win (they name the engine the seller has); then the trim box; the generation's only engine last
  const ek = G ? (engineFor(text, G.eng) || engineFor(trim, G.eng) || (engs.length === 1 ? engs[0] : null)) : null;
  const trans = readTrans(text) || readTrans(trim);
  const shown = { year: read.year, car: read.car ? read.car.name : null, model: read.car ? read.car.id : null, miles: nums.miles, price: nums.price, seller: nums.seller,
    trim: trim || null, engine: G && ek ? G.eng[ek] : null, trans, year_page: yd ? yd.year_page : null, model_page: M ? M.model_page : null, checklist: yd ? yd.checklist : null };
  if (!yd) {
    const why = !read.car ? 'car' : !read.year ? 'year' : 'year-range';
    return { kind: 'nodata', read: shown, why, range: read.car ? [read.car.y0, read.car.y1] : null, miss: why === 'year' ? null : missKey(text, idx, read) };
  }
  if (!car && nums.price == null && nums.miles == null) return refuse('thin');      // text only: we need the price or the miles from the ad
  return { kind: 'ready', read, nums, M, yd, G, ek, trans, trim, shown, images, mismatch, agrees };
}
// the maintenance lines Claude may mention (a short list from the code above; every number in it is ours)
const upkeepFacts = u => u ? { engine: u.engine || 'not given', should_already_be_done: u.done.map(m => `${m.name} (due at ${m.last.toLocaleString('en-US')} miles)`),
  coming_up: u.soon.filter(m => !m.watch).map(m => `${m.name} (due at ${m.next.toLocaleString('en-US')} miles)`), known_weak_spots: u.soon.filter(m => m.watch).map(m => `${m.name}: ${m.why}`),
  ...(u.minder ? { schedule: 'follows the car\'s oil-life minder (no fixed miles in the manual); ask for the service records' } : {}) } : null;
// finishCheck: the Claude call (through the LC_AI binding) and the page text from the bank (buildResult). Returns {kind: 'ok', ...}; throws LcError (with .billed / .cost).
export async function finishCheck(env, prep, text) {
  const { read, nums, M, yd, G, ek, shown, images, trans = null } = prep;
  text = text || '';
  const facts = factsFor(read, nums, M);
  if (G && ek) facts.read_from_ad.engine = G.eng[ek];
  if (prep.trim) facts.read_from_ad.trim_entered = prep.trim;
  if (trans) facts.read_from_ad.transmission = trans;                              // 12-04: from the ad's own words only
  const upkeep = G ? maintAt(G, read.year, ek, nums.miles, yd.year_page, trans) : null;
  if (upkeep) facts.maintenance = upkeepFacts(upkeep);
  if (!env.LC_AI) throw new LcError('not-configured', 503);
  let res, j;
  try {
    const body = { facts, ad_text: text }; if (images) body.images = images;
    res = await env.LC_AI.fetch('https://lc-ai.internal/check', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
    j = await res.json();
  } catch (err) { console.log('lc: ai binding failed', err && err.name); throw new LcError('upstream', 502); }
  if (!j || !j.ok) {
    const code = { busy: 'busy', timeout: 'timeout', refused: 'refused', cut: 'cut', format: 'format', cap: 'paused' }[j && j.error] || 'upstream';
    const x = new LcError(code, code === 'paused' ? 402 : code === 'refused' ? 422 : code === 'timeout' ? 504 : code === 'busy' ? 503 : 502);
    x.billed = !!(j && j.billed); x.cost = (j && Number(j.cost)) || 0; x.known = !!j; throw x;
  }
  const u = j.usage || {}, cost = Number(j.cost) || 0, raw = j.result || {};
  // the structural switch: the page text is built here from the bank + our facts; the ad's words only as checked, labeled quotes
  const built = buildResult(raw, { text, pc: facts.price_check || {}, yd, upkeep, nums, read, fset: factNumbers(facts) });
  const { result, warnings } = built;
  const fixes = fixesFrom(built.fixes, G, M.v2, ek, yd.year_page, trans);
  if (prep.mismatch || raw.ad_matches_car === false) warnings.push('mismatch');     // the ad shows a different car than the fields
  // one check = one car (the fields'): every number here is code for that car only; other cars in the screenshots are only noticed, never checked
  if (raw.other_cars_seen === true) warnings.push('other_cars');
  const offer = offerFor(facts.price_check, nums.price, fixes, upkeep);
  const parts = partsFor({ read, yd, G, ek, trans, upkeep, fixes, miles: nums.miles });
  return { kind: 'ok', parts, read: shown, price_check: facts.price_check, facts: { lemon_score: yd.lemon_score || null, recalls: yd.recalls ? yd.recalls.list.map(x => ({ id: x.id, part: x.part, year_issued: x.year_issued })) : [], recall_count: yd.recalls ? yd.recalls.count : null,
    generation: yd.generation || null }, asks: asksFor(yd, nums), upkeep, fixes, offer, result, warnings, cost, usage: { in: u.in, out: u.out, model: u.model, fallback: !!u.fallback }, note: built.note };
}
export async function runCheck(env, text, car = null, images = null) {
  const p = await prepCheck(env, text, car, images);
  return p.kind !== 'ready' ? p : await finishCheck(env, p, text);
}

// ---------------------------------------------------------------- round 2 (12-02): a shared result (/listing-check/r/#<id>, store_lib.js lc_share)
// 12-02 security fix: a share link is a page on lemonindex.com that anyone can be sent, so it stores ONLY what code computed from our data:
// the car (from our list), miles, asking price, the price check, the offer, maintenance (our jobs and costs), the listing's repairs as our
// job names and costs, recall ids and parts, the Lemon Score. No AI text at all (no verdict, why, problems, red flags or questions), no
// words from the listing, no screenshots. The page says "Run your own check to see the full write-up".
export function shareCopy(out) {
  const r = out.read, F = out.facts || {};
  const fx = f => ({ job: f.job, name: f.name, cost: f.cost, diy: f.diy });
  return {
    v: 2,
    read: { year: r.year, car: r.car, model: r.model, miles: r.miles, price: r.price, engine: r.engine, year_page: r.year_page, checklist: r.checklist },
    price_check: out.price_check,
    facts: { lemon_score: F.lemon_score || null, recalls: (F.recalls || []).map(x => ({ id: x.id, part: x.part, year_issued: x.year_issued })), recall_count: F.recall_count ?? null },
    upkeep: out.upkeep, fixes: (out.fixes || []).map(fx),
    offer: out.offer ? { ...out.offer, steps: out.offer.steps.map(x => x.k === 'fix' || x.k === 'fix-unpriced' ? { k: x.k, name: x.name || null, amt: x.amt ?? null } : x) } : null,
    warnings: (out.warnings || []).filter(w => w === 'mismatch' || w === 'other_cars'),
  };
}
