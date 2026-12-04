-- lemon-store D1 schema (11-25). Apply: npx wrangler d1 execute lemon-store --remote --file schema.sql   (--local for wrangler dev)
-- Stored per person: the email (to send sign-in links and receipts), purchases (Stripe ids only, no card data) and checklist progress.
-- No names, no addresses, no IP addresses (rate-limit keys are SHA-256 hashes that expire within a day).
-- users.ekey = the account key: the exact lowercased email (Gmail: dots and +tags removed, since Google sends those to one inbox).
-- Other domains are never merged: alice+x@corp.com can be someone else's mailbox. The free-checklist limit uses a looser key (free_used).
CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, ekey TEXT NOT NULL UNIQUE, email TEXT NOT NULL, free_gen TEXT, free_at INTEGER,
  created INTEGER NOT NULL, seen INTEGER NOT NULL);
-- sign-in links: SHA-256 of the raw token only; single use (used_at), 15-minute expiry. next = the free checklist asked for at sign-up.
CREATE TABLE IF NOT EXISTS links (hash TEXT PRIMARY KEY, ekey TEXT NOT NULL, email TEXT NOT NULL, next TEXT, exp INTEGER NOT NULL,
  used_at INTEGER, created INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS links_exp ON links (exp);
-- sessions: SHA-256 of the bearer token. born = first sign-in of this chain (absolute cap), exp = this token's own expiry.
-- Rotation writes a new row and gives the old one a short grace exp (two tabs refreshing at once both keep working).
CREATE TABLE IF NOT EXISTS sessions (hash TEXT PRIMARY KEY, uid TEXT NOT NULL, born INTEGER NOT NULL, created INTEGER NOT NULL, exp INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS sessions_uid ON sessions (uid);
CREATE INDEX IF NOT EXISTS sessions_exp ON sessions (exp);
-- purchases: one row per paid Checkout Session (the idempotency key). item = 'one' (gen = that checklist) or 'all' (every car and truck
-- checklist, including ones added later). status: active | refunded | disputed. Only the webhook writes here.
CREATE TABLE IF NOT EXISTS purchases (session_id TEXT PRIMARY KEY, uid TEXT NOT NULL, item TEXT NOT NULL, gen TEXT, payment_intent TEXT,
  amount INTEGER NOT NULL, currency TEXT NOT NULL, status TEXT NOT NULL, created INTEGER NOT NULL, updated INTEGER NOT NULL, ev_at INTEGER);
CREATE INDEX IF NOT EXISTS purchases_uid ON purchases (uid);
CREATE INDEX IF NOT EXISTS purchases_pi ON purchases (payment_intent);
-- refund / dispute state per payment intent, kept even when that event arrives before checkout.session.completed (out-of-order delivery)
CREATE TABLE IF NOT EXISTS pi_state (pi TEXT PRIMARY KEY, status TEXT NOT NULL, ev_at INTEGER NOT NULL);
-- Stripe event ids already applied (webhook replay / retry = no-op)
CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, type TEXT NOT NULL, at INTEGER NOT NULL);
-- one free checklist per device (a random id the browser keeps; hashed). Soft limit: some leakage is accepted (Elijah 11-25).
CREATE TABLE IF NOT EXISTS free_devices (dev TEXT PRIMARY KEY, uid TEXT NOT NULL, at INTEGER NOT NULL);
-- the free checklist was used by this inbox: an HMAC (peppered hash) of the free key (ekey with +tags dropped on big providers), kept when the account is deleted so
-- delete + sign up again doesn't give a second free checklist. Not reversible without the Worker's TOKEN_KEY.
CREATE TABLE IF NOT EXISTS free_used (ekh TEXT PRIMARY KEY, at INTEGER NOT NULL);
-- checklist answers, one row per person and checklist (JSON, size-capped by the Worker)
CREATE TABLE IF NOT EXISTS progress (uid TEXT NOT NULL, gen TEXT NOT NULL, data TEXT NOT NULL, updated INTEGER NOT NULL, PRIMARY KEY (uid, gen));
-- rate-limit counters for windows longer than the Rate Limiting binding's 60 s (k = hash of key + window)
CREATE TABLE IF NOT EXISTS hits (k TEXT PRIMARY KEY, n INTEGER NOT NULL, exp INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS hits_exp ON hits (exp);
-- 12-02 Listing Check (listing.js; routes /lc/* in store_lib.js). Signed-in accounts only. lc_free: 5 free checks per inbox, once (k = peppered
-- hash of the free key, kept when the account is deleted, like free_used). lc_paid: prepaid checks used (20 per active 'lc20' purchase).
-- lc_spend: the API spend estimate in micro-dollars per month / day and kind ('m:2026-12:free', 'd:2026-12-02:paid'); free checks stop at
-- the caps in store_lib.js, paid ones always run.
CREATE TABLE IF NOT EXISTS lc_free (k TEXT PRIMARY KEY, used INTEGER NOT NULL, at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS lc_paid (uid TEXT PRIMARY KEY, used INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS lc_spend (p TEXT PRIMARY KEY, micro INTEGER NOT NULL, n INTEGER NOT NULL);
-- 12-02 security review: lc_res = markers for the spend reservations (a check's worst-case cost is booked in lc_spend BEFORE the Claude call; the
-- marker row lets the 3 statements of one reservation run as a single conditional batch). Old rows are swept; the booked amount stays in lc_spend.
CREATE TABLE IF NOT EXISTS lc_res (id TEXT PRIMARY KEY, at INTEGER NOT NULL);
-- 12-02 lc_ads: anonymous facts from each completed listing check (listing.js adFacts, store_lib.js lcKeep), to improve price estimates.
-- One row per distinct ad: h = keyed hash (HMAC with TOKEN_KEY) of the normalized ad text, for dedupe only. model = our model id, trim null
-- until the check reads trims, seller = dealer | private | null, state = 2-letter code, zip3 = the ZIP's first 3 digits (only when the ad
-- says), title flags 0/1, day = YYYY-MM-DD. NEVER stored: the ad text, VIN, phone numbers, emails, names, street addresses, the full ZIP,
-- the user id or the IP. Rows with a price outside $500-$500,000 or miles outside 0-500,000 are dropped before they get here.
CREATE TABLE IF NOT EXISTS lc_ads (h TEXT PRIMARY KEY, model TEXT NOT NULL, year INTEGER NOT NULL, trim TEXT, miles INTEGER, price INTEGER, seller TEXT,
  state TEXT, zip3 TEXT, salvage INTEGER NOT NULL DEFAULT 0, rebuilt INTEGER NOT NULL DEFAULT 0, buyback INTEGER NOT NULL DEFAULT 0, flood INTEGER NOT NULL DEFAULT 0,
  day TEXT NOT NULL);
-- 12-02 lc_miss: ads for cars we have no data for (make / model / year not in our index), counted. k = 'make|model|year'. Tells us which cars to add next.
CREATE TABLE IF NOT EXISTS lc_miss (k TEXT PRIMARY KEY, make TEXT NOT NULL, model TEXT NOT NULL, year INTEGER, n INTEGER NOT NULL, last TEXT NOT NULL);
-- round 2 (12-02) lc_share: Listing Check share links. data = listing.js shareCopy (the result + year / model / miles / price; no ad text, no
-- screenshots, no place). A row is private (shared = 0) for 1 day after its check; POST /lc/share makes it public for 90 days. Swept on exp.
CREATE TABLE IF NOT EXISTS lc_share (id TEXT PRIMARY KEY, uid TEXT NOT NULL, exp INTEGER NOT NULL, shared INTEGER NOT NULL DEFAULT 0, data TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS lc_share_exp ON lc_share (exp);
CREATE INDEX IF NOT EXISTS lc_share_uid ON lc_share (uid);
-- 12-02 structural switch lc_notes: the AI's unlisted_note (a warning sign no flag in lc_bank.json covers). Never shown to anyone; kept so we
-- can read them and add flags. note = at most 200 characters, links / emails / long digit runs masked (store_lib.js lcNote); model = our
-- model id, year, day = YYYY-MM-DD. NEVER stored: the ad text, the account id, the IP. Untrusted text: read it as data. Swept after 180 days.
CREATE TABLE IF NOT EXISTS lc_notes (id INTEGER PRIMARY KEY AUTOINCREMENT, note TEXT NOT NULL, model TEXT NOT NULL, year INTEGER, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS lc_notes_day ON lc_notes (day);
-- 12-04 lc_fail: one row per POST /lc/check that doesn't end in a result (store_lib.js lcFail), for the nightly report. reason = a short
-- code (short, long, thin, non-us, nodata:car, busy, none, paused, free-limit, fields:miles, image, upstream, timeout, refused, format...),
-- model = our model id when known, chars = length of the pasted text, used = 'free' | 'paid' when the try still used a check, day =
-- YYYY-MM-DD (UTC), at = unix seconds. NEVER stored: the ad text, the email, the account id, the IP. Swept after 180 days.
CREATE TABLE IF NOT EXISTS lc_fail (id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL, reason TEXT NOT NULL, model TEXT, chars INTEGER, used TEXT, at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS lc_fail_day ON lc_fail (day);
