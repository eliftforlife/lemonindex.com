# worker/

Cloudflare Workers for lemonindex.com. `survey_worker.js` is the lemon-survey Worker (surveys, votes, opinions, prices, insurance,
DIY owner tips); `make_worker.py` writes `survey_worker.dist.js`, the file wrangler uploads (it bundles `diy_lib.js` in).

## DIY owner tips (12-02): deploy steps

Built on branch `diy-tips-1202`. Nothing here is live until these steps run, and they run only after Elijah approves the look
(screenshots: `3 Lemon Index/mockups/diy-tips-1202/`). Deploy the Worker first, then the site, so the form never posts to a missing route.

1. Test (from the repo root):

   ```
   py worker/make_worker.py
   node worker/test_diy.mjs
   ```

   Every line must say `ok`. The tests run on an in-memory SQLite copy, never the live D1.

2. Deploy the Worker (from `worker/`):

   ```
   npx.cmd --yes wrangler deploy
   ```

   No new secrets or bindings: it reuses `DB`, `AI`, `FEEDBACK_RL`, `SALT`, `BUILD_KEY` and `TURNSTILE_SECRET` (if set). The `diy_tips`
   table and its indexes are made on the first call (`CREATE TABLE IF NOT EXISTS`), so there is no migration step.

3. Check it (these print no secrets):

   ```
   curl -s -o /dev/null -w "%{http_code}\n" https://lemon-survey.elift08.workers.dev/diy_all
   curl -s -H "X-Build-Key: $(cat ~/.lemon_build_key)" https://lemon-survey.elift08.workers.dev/diy_all
   ```

   The first prints `404` (no build key), the second prints `{}` (no tips yet).

4. Merge `diy-tips-1202` into `main` and build. A full build pulls `/diy_all` into `data/diy_owner.json`; quick builds
   (`py build.py --only model:<id>`) reuse that file. Then deploy the site the usual way (`deploy_queue.py`).

Afterwards:

- Approved tips show after the next full build (the pages never read D1, so tips add no D1 reads per page view).
- Remove a tip: D1 console, `UPDATE diy_tips SET status = 'removed' WHERE id = N`, then rebuild.
- Tips waiting for the AI (`status = 'pending'`) are retried by the Worker's 15-minute cron.
- Turn the box off: `DIYT_ON = False` in `diy_tips.py`, then rebuild. The Worker route can stay.
