# 12-02 Listing Check ad stats (Elijah: "can we improve our data from listings that are sent to us?").
# Every completed listing check keeps one anonymous row in the lemon-store D1 table lc_ads (model, year, miles, asking price, seller type,
# state / ZIP3, title flags, day; never the ad text, VIN, phones, emails, names, addresses, the user or the IP: see worker/store/schema.sql).
# This script turns those rows into asking-price stats per model, year and mileage band and writes data/lc_ads_agg.json:
#   {"date", "min_n", "ads", "m": {model id: {year: {band: [n, q1, median, q3]}}}}   band = 0 (0-50K), 1 (50-100K), 2 (100-150K), 3 (150K+)
# Only bands with MIN_N+ ads are written (this repo is public, and a band with a few ads says little). Branded titles (salvage, rebuilt,
# lemon buyback, flood) are left out, and only the last 12 months count. listing_data.py puts the stats in the Listing Check's per-model
# files (the verdict's "Asking prices in N ads people checked" line) and price_box.py shows them in the year page price box.
# They are ASKING prices from ads people checked, never sale prices: every label says so.
# The missed-lookups count (lc_miss: cars people pasted that we have no data for) is printed and saved to data/cache/lc_miss.json (not tracked).
#   py data_lc_ads.py            (production D1, read-only, through the logged-in wrangler: no keys in this file)
#   py data_lc_ads.py --local    (the `wrangler dev` database)
import datetime, json, os, statistics, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORKER = os.path.join(HERE, 'worker', 'store')      # wrangler.toml with the lemon-store D1 binding
MIN_N = 10                                          # same as listing.js ASK_MIN_N
LO = [0, 50_000, 100_000, 150_000]                  # price_box.py LO
OUT = os.path.join(HERE, 'data', 'lc_ads_agg.json')


def d1(sql, local):
    npx = 'npx.cmd' if os.name == 'nt' else 'npx'
    r = subprocess.run([npx, '--yes', 'wrangler', 'd1', 'execute', 'lemon-store', '--local' if local else '--remote', '--json', '--command', sql],
                       cwd=WORKER, capture_output=True, text=True, encoding='utf-8')
    if r.returncode: sys.exit('wrangler failed: ' + (r.stderr or r.stdout)[-400:])
    out = r.stdout[r.stdout.index('['):]
    return json.loads(out)[0].get('results', [])


def band(mi): return max(i for i, lo in enumerate(LO) if mi >= lo)
def r50(v): return int(round(v / 50.0) * 50)


def main():
    local = '--local' in sys.argv[1:]
    rows = d1("SELECT model, year, miles, price FROM lc_ads WHERE price BETWEEN 500 AND 500000 AND miles BETWEEN 0 AND 500000 "
              "AND salvage = 0 AND rebuilt = 0 AND buyback = 0 AND flood = 0 AND day >= date('now', '-365 days')", local)
    groups = {}
    for r in rows:
        groups.setdefault((r['model'], str(r['year']), str(band(r['miles']))), []).append(r['price'])
    m = {}
    for (model, y, b), ps in sorted(groups.items()):
        if len(ps) < MIN_N: continue
        q1, med, q3 = statistics.quantiles(ps, n=4, method='inclusive')
        m.setdefault(model, {}).setdefault(y, {})[b] = [len(ps), r50(q1), r50(med), r50(q3)]
    doc = {'date': datetime.date.today().isoformat(), 'min_n': MIN_N, 'ads': len(rows), 'm': m}
    with open(OUT, 'w', encoding='utf-8') as fh: json.dump(doc, fh, separators=(',', ':'), sort_keys=True)
    shown = sum(len(bs) for ys in m.values() for bs in ys.values())
    print(f'lc ads: {len(rows)} clean ads in the last 12 months, {len(groups)} model-year-mileage bands, {shown} with {MIN_N}+ ads -> {os.path.relpath(OUT, HERE)}')
    miss = d1('SELECT make, model, year, n, last FROM lc_miss ORDER BY n DESC LIMIT 200', local)
    os.makedirs(os.path.join(HERE, 'data', 'cache'), exist_ok=True)
    with open(os.path.join(HERE, 'data', 'cache', 'lc_miss.json'), 'w', encoding='utf-8') as fh: json.dump(miss, fh, indent=1)
    if miss:
        print('cars people checked that we have no data for (most asked first):')
        for x in miss[:25]: print(f"  {x['n']:>4}  {x['make']} {x['model']} {x['year'] or '(no year)'}   last {x['last']}")


if __name__ == '__main__':
    main()
