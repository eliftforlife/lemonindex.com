# 12-02 Listing Check (Elijah approved the Claude API for it): a shopper pastes a used-car ad and gets our numbers for that exact car and
# year, explained in plain words. exec'd by build.py right after vin_report.py, so every table and helper build.py defines is in scope.
#   - docs/listing-check/d/index.json: every model we can look up: [id, name, brand, first year, last year, [extra NHTSA model names]]
#     (the lemon-store Worker matches the ad's year / make / model against it)
#   - docs/listing-check/d/<model id>.json: per model year the facts the Worker hands to Claude, and nothing else: the Lemon Score, the
#     complaint score, the parts owners name most (miles + owners' repair bills + our repair estimate), recalls, the price brackets,
#     the generation's best and worst years, our seller questions, the year page and checklist links. The same public numbers the year
#     pages show (no checklist content: that stays in the store's KV).
#   - /listing-check/: the tool page itself (standalone app page like /checklist/: own strict CSP, no ads or analytics, noindex, not in
#     the sitemap or nav until Elijah links it). Script assets/lc.js, styles assets/lc.css.
import json as _lcj, os as _lcos, re as _lcre, html as _lch
import listing_v2 as _LCV2

LC_V = '1202r6'
_LC_DIR = f'{OUT}/listing-check'
_LC_TAG = _lcre.compile(r'<[^>]+>')
_lc_txt = lambda s: _lcre.sub(r'\s+', ' ', _lch.unescape(_LC_TAG.sub('', s or ''))).strip()


def _lc_est(fid, y, fail):
    """our repair estimate for a failure owners name: [low, high] in dollars at the estimates' shop rate, or None"""
    slug = LS_FAIL.get(fail) if 'LS_FAIL' in globals() else None
    gid = REST.gen_for(fid, y) if slug else None
    if not gid: return None
    rows = [r for r in (REST._data()['gens'][gid]['r'].get(slug) or []) if r[5] != 'X']
    if not rows: return None
    lo = min(r[1] * LS_RATE + r[3] for r in rows); hi = max(r[2] * LS_RATE + r[4] for r in rows)
    return [int(round(lo, -1)), int(round(hi, -1))]


def _lc_price(fid, y):
    D = PRICEBOX._data(); M = D['m'].get(fid); r = M and M['y'].get(str(y))
    if not r or not any(r[1]): return None
    return {'typ_mi': r[0], 'brackets': [[lo, (PRICEBOX.LO + [None])[i + 1], *(b or [None] * 4)] for i, (lo, b) in enumerate(zip(PRICEBOX.LO, r[1]))],
            'note': 'Lemon Index estimates (AI), not listings or an appraisal: average condition, clean title, automatic. Each range sits at the middle of its mileage band (150K+ at about 175K). Dealer = what a lot typically asks.',
            'priced_for': M.get('mk') or None, 'as_of': D.get('date') or None}


_LC_CL = {}
for _g, _t in (_lcj.load(open('data/checklist_store.json', encoding='utf-8')) if _lcos.path.exists('data/checklist_store.json') else {}).items():
    for _y in range(_t['years'][0], _t['years'][1] + 1): _LC_CL[(_t['model'], _y)] = f'/checklist/{_g}/'


def _lc_year(f, v, live):
    fid, y = f['id'], v['y']; x = extra(fid, y); x2 = X2.get(fid, {}).get(str(y), {}); nm = SNM(f)
    d = {'year': y, 'car': f'{y} {nm}'}
    url = CARU(f, y); d['year_page'] = url if url in live else None
    d['checklist'] = _LC_CL.get((fid, y))
    s = LS_YR(fid, y) if 'LS_YR' in globals() else None
    if s is not None: d['lemon_score'] = {'score': round(s), 'out_of': 100, 'higher_is': 'better used buy', 'band': ls_band(s)[1]}
    if v['ok']:
        d['complaint_score'] = {'score': v['li'], 'meaning': '100 = the average car of the same model years; lower is better (owner complaints to NHTSA in the first 3 years per car sold)',
                                'in_words': 'too new: partial score' if v.get('early') else band(v['li'])[1], 'plain': plain(v['li'])}
    d['complaints_first_3_years'] = v['n']
    sv = (x.get('sev') or {})
    if sv.get('total'): d['complaints_all_time'] = sv['total']; d['serious'] = {k: sv.get(k, 0) for k in ('crash', 'fire', 'injured', 'towed')}
    if x.get('miles'): d['complaint_miles'] = {'p25': x['miles']['p25'], 'median': x['miles']['median'], 'p75': x['miles']['p75']}
    if v.get('parts'): d['top_areas'] = [NICE(p) for p, _ in v['parts'][:4]]
    ar = [{'area': NICE(c[0]), 'complaints': c[4], 'miles_p25': c[2], 'miles_p75': c[3]} for c in (x.get('comps') or []) if len(c) >= 5]
    if ar: d['areas_by_miles'] = ar[:5]
    tf = ((TOPF.get(fid) or {}).get(str(y)) or {}).get('top') or []
    fl = []
    for t in tf[:5]:
        e = {'part': t['t'], 'complaints': t['n']}
        if t.get('mi'): e['miles'] = {'p25': t['mi'][0], 'median': t['mi'][1], 'p75': t['mi'][2]}
        if t.get('cost') and t['t'] not in TOPF_SYMPTOM: e['owner_bills'] = {'p25': t['cost'][0], 'median': t['cost'][1], 'p75': t['cost'][2], 'bills': t['cost'][3]}
        es = _lc_est(fid, y, t['t'])
        if es: e['our_estimate'] = {'low': es[0], 'high': es[1]}
        fl.append(e)
    if fl: d['parts_that_fail'] = fl
    y0, y1 = rc_window(fid, y)
    bl = [{'area': a, 'bills': n, 'low': round(lo), 'middle': round(mid), 'high': round(hi)} for a, n, lo, mid, hi, _ in RCQ.areas(fid, y0, y1) if n >= RCQ.MIN_N][:3]
    if bl: d['repair_bills'] = {'model_years': [y0, y1], 'areas': bl}
    if 'recalls' in x:
        rs = sorted(x['recalls'], key=lambda r: r['date'][6:10] + r['date'][3:5] + r['date'][:2], reverse=True)
        d['recalls'] = {'count': len(rs), 'list': [{'id': r['id'], 'year_issued': int(r['date'][-4:]), 'part': RPART(r['part']), 'what': _lc_txt(rsum(r))} for r in rs[:8]]}
    inv = [i for i in x2.get('inv', []) if i.get('open')]
    if inv: d['open_investigation'] = _lc_txt((inv[0].get('subject') or inv[0].get('part') or '').rstrip('.'))
    p = _lc_price(fid, y)
    if p: d['price'] = p
    a = PRICEBOX.asks(fid, y)      # 12-02 asking prices in ads people checked (10+ per band only); the Worker shows them, never sends them to Claude
    if a: d['asks'] = a
    g = gen_of(f, y)
    if g:
        gys = [w for w in scored(f) if gen_of(f, w['y']) == g]
        key = (lambda w: -(LS_YR(fid, w['y']) or 0)) if 'LS_YR' in globals() and all(LS_YR(fid, w['y']) is not None for w in gys) else (lambda w: w['li'])
        if len(gys) >= 2:
            b, wst = min(gys, key=key), max(gys, key=key)
            cell = lambda w: {'year': w['y'], 'lemon_score': round(LS_YR(fid, w['y'])) if LS_YR(fid, w['y']) is not None else None, 'complaint_score': w['li']}
            d['generation'] = {'name': g, 'years': [min(w['y'] for w in f['years'] if gen_of(f, w['y']) == g), max(w['y'] for w in f['years'] if gen_of(f, w['y']) == g)],
                               'best_year': cell(b), 'worst_year': cell(wst)}
    sq = [_lc_txt(q) for q in seller_questions(f, v, y, x, x2)]
    if sq: d['our_seller_questions'] = sq[:6]
    return d


LC_FILE = lambda fid: _lcre.sub(r'[^A-Za-z0-9-]', '_', fid)   # some ids hold a '/' (mercedes-benz-glk/glc); listing.js lcFile() does the same


def LC_WRITE():
    live = set(urls) | set(yurls)
    _lcos.makedirs(f'{_LC_DIR}/d', exist_ok=True)
    idx = []
    for f in YEARS:
        if not f['years']: continue
        brand = BYNAME[f['name']]['brand'] if f['name'] in BYNAME else f['name'].split(' ')[0]
        alt = sorted({md for _ys in XL.get(f['id'], {}).values() for mk, md, n in (_ys or {}).get('names', []) if n >= 5})
        ys = [v['y'] for v in f['years']]
        idx.append([f['id'], SNM(f), brand, min(ys), max(ys), alt[:8]])
        doc = {'id': f['id'], 'name': SNM(f), 'brand': brand, 'model_page': CARU(f) if CARU(f) in live else None,
               'model_lemon_score': round(LS(f['id'])) if 'LS' in globals() and LS(f['id']) is not None else None,
               'years': {str(v['y']): _lc_year(f, v, live) for v in f['years']}}
        v2 = _LCV2.V2(f['id'])        # 12-02 v2: engines, repair estimates, maintenance intervals, DIY cards (listing_v2.py; used by code, never sent to Claude)
        if v2: doc['v2'] = v2
        with open(f'{_LC_DIR}/d/{LC_FILE(f["id"])}.json', 'w', encoding='utf-8') as fh: _lcj.dump(doc, fh, ensure_ascii=False, separators=(',', ':'))
    with open(f'{_LC_DIR}/d/index.json', 'w', encoding='utf-8') as fh: _lcj.dump({'v': 1, 'models': idx}, fh, ensure_ascii=False, separators=(',', ':'))
    return len(idx)


def _lc_doc(shared=False):
    store = globals().get('STORE_API', 'https://lemon-store.elift08.workers.dev')
    csp = (f"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data: blob:; connect-src 'self' {store}; "
           "base-uri 'none'; form-action 'none'; object-src 'none'")
    cfg = _lcj.dumps({'api': store, **({'mode': 'shared'} if shared else {})}, separators=(',', ':'))
    title = 'Shared Listing Checker result | Lemon Index' if shared else 'Listing Checker: Is This Used Car a Good Deal? | Lemon Index'
    sub = 'A result someone shared with you.' if shared else 'Use AI to check a listing for free: the fair price, what to offer and what&#39;s due at that mileage.'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title><meta name="description" content="Listing Checker: paste a used-car listing or add screenshots. See if the price is fair, what to offer, what maintenance is due at that mileage and what to ask the seller.">
<meta name="robots" content="noindex, nofollow"><meta http-equiv="Content-Security-Policy" content="{csp}"><meta name="referrer" content="no-referrer">
<link rel="icon" href="/assets/icon-64.png"><link rel="apple-touch-icon" href="/assets/icon-180.png"><link rel="stylesheet" href="/assets/lc.css?v={LC_V}">
</head><body><header class="lc-nav"><a class="lc-lg" href="/"><img src="/assets/icon-64.png" alt="" width="24" height="24">Lemon Index</a><span class="lc-sp"></span><a class="lc-acc" href="/account/" id="lc-acc">Sign in</a></header>
<main class="lc" id="app"><section class="lc-hero"><h1>Listing Checker</h1><p class="lc-sub">{sub}</p></section>
<div id="lc-body"><p class="lc-load">Loading…</p></div></main>
<noscript><p class="lc">The Listing Checker needs JavaScript.</p></noscript>
<script type="application/json" id="lc-cfg">{cfg}</script><script src="/assets/lc.js?v={LC_V}" defer></script></body></html>'''


def LC_PAGE():
    with open(f'{_LC_DIR}/index.html', 'w', encoding='utf-8') as fh: fh.write(_lc_doc())
    # round 2: shared results, /listing-check/r/#<id> (the id stays in the fragment: never sent to our site's server or logs)
    _lcos.makedirs(f"{_LC_DIR}/r", exist_ok=True)
    with open(f'{_LC_DIR}/r/index.html', 'w', encoding='utf-8') as fh: fh.write(_lc_doc(shared=True))


print('listing check: models', LC_WRITE()); LC_PAGE()
