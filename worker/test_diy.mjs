// Tests for the DIY owner tips (POST /diy, GET /diy_all, the cron retry) without Cloudflare (12-02):
//   py worker/make_worker.py && node worker/test_diy.mjs
//   node worker/test_diy.mjs --write <file>   also writes the seeded /diy_all answer to <file> (local screenshots only: DIY_OWNER_FILE=<file>)
// D1 = an in-memory SQLite database (node:sqlite); Workers AI = a fake that approves unless the text says "OFFTOPIC" (or throws when told to).
// Nothing leaves the machine and nothing touches the live D1.
import { DatabaseSync } from 'node:sqlite';
import { writeFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import worker from './survey_worker.dist.js';
import { diyAgg, diyRules, DIY_TABLE } from './diy_lib.js';

function d1() {
  const db = new DatabaseSync(':memory:');
  const stmt = (sql, a = []) => ({ bind: (...b) => stmt(sql, b), first: async k => { const r = db.prepare(sql).get(...a) ?? null; return k && r ? r[k] : r; },
    all: async () => ({ results: db.prepare(sql).all(...a) }),
    run: async () => { const r = db.prepare(sql).run(...a); return { success: true, meta: { changes: Number(r.changes), last_row_id: Number(r.lastInsertRowid) } }; },
    _x: () => /^\s*SELECT/i.test(sql) ? { results: db.prepare(sql).all(...a) } : (db.prepare(sql).run(...a), { results: [] }) });
  return { raw: db, prepare: sql => stmt(sql), batch: async list => list.map(s => s._x()) };
}
const ai = { down: false, calls: 0, async run(model, inp) {
  this.calls++; if (this.down) throw new Error('AI down');
  const t = inp.messages[inp.messages.length - 1].content;
  if (model.includes('guard')) return { response: /KILL/.test(t) ? 'unsafe\nS1' : 'safe' };
  return { response: /OFFTOPIC/.test(t) ? '{"ok": false, "reason": "Not about this job."}' : '{"ok": true, "reason": ""}' };
} };
const env = { DB: d1(), AI: ai, BUILD_KEY: 'test-build-key', SALT: 'test-salt' };
let ipN = 0;
const post = async (b, ip) => {
  const r = await worker.fetch(new Request('https://w.test/diy', { method: 'POST', body: JSON.stringify(b),
    headers: { 'Origin': 'https://lemonindex.com', 'Content-Type': 'application/json', 'CF-Connecting-IP': ip || `10.0.0.${++ipN}` } }), env, {});
  return { code: r.status, j: await r.json() };
};
const tip = (o = {}) => ({ fid: 'honda-civic', gen: 'g10', job: 'brake-pads', year: 2016, diff: 3, mins: '30-60', again: 'yes', text: '', ...o });
let pass = 0; const ok = (name, fn) => fn().then(() => { pass++; console.log('ok  ', name); });

// ---- rules alone
await ok('rules: torque values are caught (any job)', async () => {
  for (const t of ['Torque the caliper bolts to 80 and you are good', 'caliper bracket is 80 ft-lbs', 'about 25 Nm on the plugs', 'Lug nuts 76 lb-ft in a star pattern',
                   'tighten it at 18 foot pounds', 'plugs take 13 ft lbs', '18 N·m is plenty', 'I torqued them to 13 because the manual said so'])
    assert.equal(diyRules(t, 'spark-plugs', /x^/, /x^/)?.status, 'rejected', t);
});
await ok('rules: safety specs caught on brake jobs only, socket sizes allowed', async () => {
  assert.equal(diyRules('Rotor minimum thickness is 23 so measure first', 'brake-pads', /x^/, /x^/)?.status, 'rejected');
  assert.equal(diyRules('Bleed it until 35 psi shows on the gauge', 'brake-pads', /x^/, /x^/)?.status, 'rejected');
  assert.equal(diyRules('Caliper bolts are 12mm and the bracket bolts 17mm, get a breaker bar', 'brake-pads', /x^/, /x^/), null);
  assert.equal(diyRules('Took me 2 hours, the 4 clips fight you', 'brake-pads', /x^/, /x^/), null);
  assert.equal(diyRules('Use a torque wrench, took 20 minutes', 'brake-pads', /x^/, /x^/), null);
});

// ---- through the Worker
await ok('spam is rejected (link, swearing, gibberish)', async () => {
  for (const t of ['Cheap pads at www.pads4u.com best deal', 'Get pads at bestpads.net today', 'This f***ing shit job took forever', 'aaaaaaaaaaaaaaaa', '1234567890 1234'])
    assert.equal((await post(tip({ text: t }))).j.status, 'rejected', t);
});
await ok('personal info is rejected (email, phone, VIN)', async () => {
  for (const t of ['Email me at joe.smith@gmail.com for help', 'Call me 555-123-4567 and I will walk you through', 'Mine is 1HGCM82633A004352 and it went fine'])
    assert.equal((await post(tip({ text: t }))).j.status, 'rejected', t);
});
await ok('torque numbers are rejected, with a "take it out" reason', async () => {
  const r = await post(tip({ text: 'Caliper bracket bolts go back at 80 ft-lbs, do not guess' }));
  assert.equal(r.j.status, 'rejected'); assert.match(r.j.reason, /torque/i);
  assert.equal((await post(tip({ job: 'spark-plugs', text: 'Plugs only need 13 lb-ft, they strip easily' }))).j.status, 'rejected');
});
await ok('AI: off-topic and unsafe are rejected', async () => {
  assert.equal((await post(tip({ text: 'OFFTOPIC my favorite movie is great' }))).j.status, 'rejected');
  assert.equal((await post(tip({ text: 'KILL KILL KILL everyone here' }))).j.status, 'rejected');
});
await ok('a normal tip is approved and comes back for the page', async () => {
  const r = await post(tip({ text: 'Push the caliper piston back before you take the old pads out, it is way easier.' }));
  assert.equal(r.code, 200); assert.equal(r.j.status, 'approved'); assert.equal(r.j.tip.text.slice(0, 8), 'Push the');
});
await ok('a normal tip is held (pending) when the AI is down, and the cron approves it later', async () => {
  ai.down = true; const r = await post(tip({ job: 'battery', text: 'Remember the radio code before you pull the battery.' })); ai.down = false;
  assert.equal(r.j.status, 'pending'); assert.equal(r.j.tip, null);
  await worker.scheduled({}, env, {});
  assert.equal(env.DB.raw.prepare("SELECT status FROM diy_tips WHERE job = 'battery'").get().status, 'approved');
});
await ok('taps only (no text) count without review', async () => {
  const c = ai.calls; const r = await post(tip({ text: '' })); assert.equal(r.j.status, 'approved'); assert.equal(r.j.tip, null); assert.equal(ai.calls, c);
});
await ok('bad input is refused (taps missing, bad chip, long text, bad ids)', async () => {
  assert.equal((await post(tip({ diff: 0 }))).j.error, 'taps'); assert.equal((await post(tip({ diff: 6 }))).j.error, 'taps');
  assert.equal((await post(tip({ mins: '3h' }))).j.error, 'taps'); assert.equal((await post(tip({ again: 'maybe' }))).j.error, 'taps');
  assert.equal((await post(tip({ text: 'x'.repeat(281) }))).j.error, 'length'); assert.equal((await post(tip({ text: 'short' }))).j.error, 'length');
  assert.equal((await post(tip({ fid: 'm/honda-cbr' }))).j.error, 'bad'); assert.equal((await post(tip({ gen: "g10'--" }))).j.error, 'bad');
  assert.equal((await post(tip({ job: '../x' }))).j.error, 'bad');
});
await ok('honeypot: a bot gets "ok" and nothing is stored', async () => {
  const n0 = env.DB.raw.prepare('SELECT COUNT(*) n FROM diy_tips').get().n;
  const r = await post({ ...tip({ text: 'buy cheap pads now please' }), hp: 'http://spam' }); assert.equal(r.j.ok, true);
  assert.equal(env.DB.raw.prepare('SELECT COUNT(*) n FROM diy_tips').get().n, n0);
});
await ok('rate limits: one per job per visitor, 10 a day per visitor, VPN refused', async () => {
  assert.equal((await post(tip({ job: 'wiper-blades' }), '10.9.9.9')).j.status, 'approved');
  assert.equal((await post(tip({ job: 'wiper-blades' }), '10.9.9.9')).j.error, 'job');
  for (let i = 0; i < 9; i++) await post(tip({ job: 'job-' + i }), '10.9.9.9');
  assert.equal((await post(tip({ job: 'oil-filter' }), '10.9.9.9')).j.error, 'day');
  const vpn = new Request('https://w.test/diy', { method: 'POST', body: JSON.stringify(tip({ job: 'struts' })), headers: { Origin: 'https://lemonindex.com', 'CF-Connecting-IP': '10.8.8.8' } });
  Object.defineProperty(vpn, 'cf', { value: { asOrganization: 'DigitalOcean, LLC', asn: 14061 } });
  assert.equal((await (await worker.fetch(vpn, env, {})).json()).error, 'vpn');
  const bad = new Request('https://w.test/diy', { method: 'POST', body: JSON.stringify(tip()), headers: { Origin: 'https://evil.example' } });
  assert.equal((await worker.fetch(bad, env, {})).status, 403);
});
await ok('/diy_all needs the build key', async () => {
  assert.equal((await worker.fetch(new Request('https://w.test/diy_all'), env, {})).status, 404);
  assert.equal((await worker.fetch(new Request('https://w.test/diy_all', { headers: { 'X-Build-Key': 'nope' } }), env, {})).status, 404);
});

// ---- aggregates
await ok('aggregates are correct (diyAgg on fixed rows)', async () => {
  const rows = [
    { id: 1, ts: 1, fid: 'f', gen: 'g1', job: 'j', diff: 2, mins: 'u30', again: 'yes', text: 'old tip text' },
    { id: 2, ts: 2, fid: 'f', gen: 'g1', job: 'j', diff: 3, mins: '30-60', again: 'yes', text: '' },
    { id: 3, ts: 3, fid: 'f', gen: 'g1', job: 'j', diff: 4, mins: '30-60', again: 'no', text: 'new tip text' },
    { id: 4, ts: 4, fid: 'f', gen: 'g1', job: 'j', diff: 2, mins: '1-2', again: 'yes', text: '' },
    { id: 5, ts: 5, fid: 'f', gen: 'g2', job: 'j', diff: 5, mins: '2+', again: 'no', text: '' }];
  const a = diyAgg(rows);
  assert.deepEqual(a.f.g1.j, { n: 4, diff: 2.8, mins: { u30: 1, '30-60': 2, '1-2': 1 }, top: '30-60', again: 75,
    tips: [{ id: 3, ts: 3, diff: 4, mins: '30-60', again: 'no', text: 'new tip text' }, { id: 1, ts: 1, diff: 2, mins: 'u30', again: 'yes', text: 'old tip text' }] });
  assert.deepEqual(a.f.g2.j, { n: 1, diff: 5, mins: { '2+': 1 }, top: '2+', again: 0, tips: [] });
  assert.equal(diyAgg([{ fid: 'f', gen: 'g', job: 'j', diff: 1, mins: 'u30', again: 'yes' }, { fid: 'f', gen: 'g', job: 'j', diff: 1, mins: '1-2', again: 'yes' }]).f.g.j.top, '1-2');   // a tie goes to the longer chip
});
await ok('/diy_all counts only approved tips, per model + generation + job', async () => {
  const r = await worker.fetch(new Request('https://w.test/diy_all', { headers: { 'X-Build-Key': 'test-build-key' } }), env, {});
  const a = (await r.json())['honda-civic'].g10['brake-pads'];
  // brake-pads approved: the normal tip + the taps-only one (all the rejected ones are left out)
  assert.equal(a.n, 2); assert.equal(a.diff, 3); assert.equal(a.again, 100); assert.equal(a.top, '30-60'); assert.equal(a.tips.length, 1);
});

// ---- optional: seed sample tips for local screenshots (never the live D1)
const wi = process.argv.indexOf('--write');
if (wi > 0) {
  env.DB = d1(); env.DB.raw.exec(DIY_TABLE);   // a fresh database (the Worker made its table once already)
  const S = [
    ['honda-civic', 'g10', 'brake-pads', 2, '30-60', 'yes', 'Push the caliper piston back with an old pad and a C-clamp before you pull the old pads. Saves a lot of fighting.'],
    ['honda-civic', 'g10', 'brake-pads', 3, '1-2', 'yes', 'The slide pins on mine were dry and sticky. Clean and grease them while you are in there.'],
    ['honda-civic', 'g10', 'brake-pads', 3, '30-60', 'yes', 'Pump the brake pedal a few times before you drive off. First press goes to the floor.'],
    ['honda-civic', 'g10', 'brake-pads', 2, '30-60', 'yes', 'Bring the new pads to the car before you start. The shims from the old pads clip onto the new ones.'],
    ['honda-civic', 'g10', 'brake-pads', 4, '2+', 'no', 'Rear caliper on mine needed the screw-in tool, not a clamp. Buy or borrow one first.'],
    ['honda-civic', 'g10', 'brake-pads', 3, '30-60', 'yes', ''], ['honda-civic', 'g10', 'brake-pads', 2, '30-60', 'yes', ''],
    ['honda-civic', 'g10', 'brake-pads', 3, '1-2', 'yes', ''], ['honda-civic', 'g10', 'brake-pads', 3, '30-60', 'yes', ''],
    ['honda-civic', 'g10', 'brake-pads', 4, '1-2', 'no', ''], ['honda-civic', 'g10', 'brake-pads', 2, '30-60', 'yes', ''], ['honda-civic', 'g10', 'brake-pads', 3, 'u30', 'yes', ''],
    ['honda-civic', 'g10', 'engine-air-filter', 1, 'u30', 'yes', 'No tools needed, just the clips. Check for leaves in the box while it is open.'],
    ['honda-accord', 'g9', 'brake-pads', 3, '1-2', 'yes', 'Spray the bracket bolts the night before. Mine were rusted on and needed a breaker bar.'],
    ['honda-accord', 'g9', 'brake-pads', 2, '30-60', 'yes', ''], ['honda-accord', 'g9', 'brake-pads', 3, '30-60', 'no', '']];
  for (const [fid, gen, job, diff, mins, again, text] of S) { const r = await post({ fid, gen, job, year: 2016, diff, mins, again, text }); assert.equal(r.j.status, 'approved', JSON.stringify(r.j)); }
  const r = await worker.fetch(new Request('https://w.test/diy_all', { headers: { 'X-Build-Key': 'test-build-key' } }), env, {});
  const out = await r.json();
  // spread the sample times over a few weeks so "newest first" is visible
  for (const m of Object.values(out)) for (const g of Object.values(m)) for (const j of Object.values(g)) j.tips.forEach((x, i) => { x.ts = Date.UTC(2026, 10, 30) - i * 5 * 864e5; });
  writeFileSync(process.argv[wi + 1], JSON.stringify(out, null, 1));
  console.log('wrote sample tips to', process.argv[wi + 1]);
}
console.log(`\n${pass} DIY tip tests passed`);
