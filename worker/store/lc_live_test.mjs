// Live Listing Check test: real Claude calls on the listings in lc_live_ads.json, through the real AI Worker code (worker/lc-ai) behind a
// stand-in LC_AI binding; facts served from the local build (docs/listing-check/d/). The API key is read from ~/.anthropic/key.txt inside
// this script, handed only to the AI Worker's env, and never printed. Not part of test_store.mjs (it costs money).
//   node lc_live_test.mjs [out.json]
import { readFileSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import { runCheck, clearLcCache } from './listing.js';
import ai from '../lc-ai/ai_worker.js';

const DOCS = new URL('../../docs', import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1');
const realFetch = globalThis.fetch;
globalThis.fetch = async (url, opt) => {
  const u = String(url instanceof Request ? url.url : url);
  if (u.startsWith('https://lemonindex.test/')) {
    try { return new Response(readFileSync(join(DOCS, u.slice('https://lemonindex.test'.length))), { status: 200, headers: { 'content-type': 'application/json' } }); }
    catch { return new Response('nf', { status: 404 }); }
  }
  return realFetch(url, opt);
};
const db = new DatabaseSync(':memory:'); db.exec(readFileSync(new URL('../lc-ai/schema.sql', import.meta.url), 'utf8'));
const st = (sql, a = []) => ({ bind: (...b) => st(sql, b), first: async () => db.prepare(sql).get(...a) ?? null, run: async () => db.prepare(sql).run(...a) });
const AIENV = { DB: { prepare: sql => st(sql) }, ANTHROPIC_API_KEY: readFileSync(join(homedir(), '.anthropic', 'key.txt'), 'utf8').trim() };
const env = { LC_DATA_BASE: 'https://lemonindex.test', LC_AI: { fetch: (u, init) => ai.fetch(new Request(u, init), AIENV) } };

const ADS = JSON.parse(readFileSync(new URL('./lc_live_ads.json', import.meta.url), 'utf8'));
const out = [];
for (const [name, text] of Object.entries(ADS)) {
  clearLcCache();
  const t0 = Date.now();
  try {
    const r = await runCheck(env, text);
    const row = { name, ms: Date.now() - t0, kind: r.kind, read: r.read, why: r.why, range: r.range, price_check: r.price_check, facts: r.facts, cost: r.cost, usage: r.usage, unverified: r.unverified, warnings: r.warnings, result: r.result };
    out.push(row);
    console.log(`${name}: ${r.kind} ${r.read.year || ''} ${r.read.car || ''} ${row.ms}ms` + (r.kind === 'ok' ? ` $${r.cost.toFixed(4)} in=${r.usage.in} out=${r.usage.out} model=${r.usage.model} fb=${r.usage.fallback} verdict=${r.price_check.verdict} unverified=[${(r.unverified || []).join(',')}] inj=${r.result.ad_has_instructions} warn=${(r.warnings || []).join('+')}` : ` why=${r.why}`));
  } catch (e) { out.push({ name, error: e.code || String(e) }); console.log(`${name}: ERROR ${e.code || e}`); }
}
const oks = out.filter(r => r.kind === 'ok');
if (oks.length) console.log(`avg cost per check: $${(oks.reduce((s, r) => s + r.cost, 0) / oks.length).toFixed(4)} over ${oks.length}; lc-ai booked $${(db.prepare('SELECT micro FROM spend').get()?.micro / 1e6).toFixed(4)}`);
writeFileSync(process.argv[2] || 'lc_live_out.json', JSON.stringify(out, null, 1));
