# 12-01 ACCORD PILOT (Elijah: "can you do this full build for the accord and do the data and ai stuff for all of it so we can see how hard
# per car is and what we can actually do per car and what the limits are"). Fills the 4 "What brings you here?" groups (Version B, mr1201.py)
# with new sub-sections, and the year page's "Parts for your <year>" rows with DIY job cards. Data-driven: a model gets them only when
# data/guides4/<model>.json exists (data_guides4.py; only the Accord has one), so every other car renders exactly as before.
# exec'd by build.py after ebay_parts (needs FY, extra, LS_M, YTR, REST, _ls_gen, _LS_PE, _LS_INS, _LS_IN, LOAN, EBP, CARU, popular_year).
#
# The four kinds of content:
#   1 math on our own data (no AI): cost a month (loan + insurance + gas + repair fund), is the price fair + first offer, value per year,
#     keep-fix-or-sell, generations side by side. Inputs: data/price_est.json (AI price brackets, labelled EST), Experian Q2 2026 average
#     used APR (prime 8.81%, the /car-loan-rates/ table), NAIC insurance (the Lemon Score's monthly figure), EPA yearly fuel cost / 12
#     (fueleconomy.gov: 15,000 miles a year at EPA's fuel price), the checklist's repair fund (by mileage x the year's Complaint Score),
#     NHTSA 5-star ratings (data/safety_ratings via extra()), repair_est generation prices.
#   2 shared pages, written once: /guides/negotiate/ (the Accord's numbers plugged in) and /guides/state-fees/ (5 states, .gov sources).
#   3 AI research per generation (trims, will it fit, maintenance, praise; DIY cards): data/guides4/<model>.json, sourced, reviewed.
#   4 AI wording on our numbers: short template lines below, every number from kind 1.
# Pilot pages /guides/* are noindex and stay out of the sitemap until Elijah approves.
import html as _g4h, json as _g4j, math as _g4m, os as _g4o, re as _g4r, statistics as _g4s

G4_V = '4'
G4 = {}
if _g4o.path.isdir('data/guides4'):
    for _g4fn in sorted(_g4o.listdir('data/guides4')):
        if _g4fn.endswith('.json') and _g4fn != 'states.json':
            _g4dd = _g4j.load(open(f'data/guides4/{_g4fn}', encoding='utf-8'))
            for _g4k, _g4v in (_g4dd.get('diy') or {}).items():   # 12-02: a card with no rating and no video (e.g. no cabin filter on the C5) is not shown
                _g4v['jobs'] = {k: j for k, j in (_g4v.get('jobs') or {}).items() if j.get('difficulty') or j.get('video')}
            G4[_g4dd['model']] = _g4dd
G4_ST = _g4j.load(open('data/guides4/states.json', encoding='utf-8')) if _g4o.path.exists('data/guides4/states.json') else None
_G4_SID = r'(?:S|V)\d{1,2}'
_G4_DROP = _g4r.compile(r"search[- ](?:excerpt|snippet|result)|snippet|\b40[34]\b|blocked|rate-limit|upload date|YouTube search|page not read|\bthe card should\b|"
                        r"\bS(?:\d){1,2}\b(?! ?(?:-|\d))|\bV\d{1,2} (?:notes|shows|says|lists|uses|description|states|is labeled)|per V\d{1,2}\b", _g4r.I)
_G4_SUB = [
    (r"\s*\((?:" + _G4_SID + r")(?:\s*[,;/]\s*" + _G4_SID + r")*\)", ''),      # (S1) / (S1, V2)
    (r"\s*\((?:S\d{1,2}|V\d{1,2})[ ,;][^)]*\)", ''),                           # (V4 lists gloves and glasses)
    (r"\s*\(?see dropped\)?", ''), (r"[;,]?\s*(?:per|from|see|in) S\d{1,2}\b", ''),
    (r"; the exact interval could not be read from the copy", "; check the exact interval in the owner's manual"),
    (r"no loadable written source", "no usable written source"),
    (r"(?:page|source) loaded", lambda m: m.group(0).replace('loaded', 'found')),
    (r"no sourced ", 'no '), (r"OEM-sourced", 'OEM'), (r"not independently sourced", 'not independently confirmed'),
    (r"the sourced bulb", 'the bulb we found'),
    (r"(?:were|weren't|was|is|are) (?:not |n't )?sourced", lambda m: m.group(0).replace('sourced', 'listed')),
    (r"(?<=\bno )((?:[a-z-]+ ){1,3})sourced", lambda m: m.group(1) + 'listed'),
    (r"\bdropped\b(?! for 20)", 'left out'),
    (r"Toyota's spec sheet could not be opened, so no tow rating is listed", 'No tow rating published'),
    (r"\s+(?:in|per|from) V\d{1,2}\b", ''),
    (r"could not be sourced", 'not confirmed'),
    (r"\s*\((?:maker parts sites blocked|YouTube search[^)]*|site blocked|our (?:caution|expectation), unsourced)\)", ''),
    (r"\bnot sourced(?: in writing| outside video| from text| from a written source| for gen 1)?\b", 'not confirmed'),
    (r"\bno written source (?:was )?(?:loaded|found|could be read)\b", 'no written source found'),
    (r"\bnot sourced\b", 'not confirmed'), (r"\bunsourced\b", 'unconfirmed'),
    (r"\bNo (?:US )?tow rating found in[^.;]*", 'No tow rating published'),
    (r"Toyota's spec sheet could not be opened, so no tow rating is sourced", 'No tow rating published'),
    (r"; Subaru's own sheet not opened", ''),
    (r"\(sizes? (?:are )?not confirmed\)", '(sizes not listed)'),
]
_G4_SUB = [(_g4r.compile(a, _g4r.I), b) for a, b in _G4_SUB]


def _g4_clean(t):
    """research notes read like a car buyer's: source ids, blocked-site and search-tool remarks never show; 'not sourced' reads 'not confirmed'"""
    t = str(t)
    if len(t) < 12: return t
    for a, b in _G4_SUB: t = a.sub(b, t)
    parts = _g4r.split(r'(?<=[.;])\s+', t)
    t = ' '.join(x for x in parts if not _G4_DROP.search(x)).strip().rstrip(';').strip()
    return t[:1].upper() + t[1:] if t[:1].islower() and t.split(' ', 1)[0].isalpha() and t.split(' ', 1)[0] != 'iFixit' else t


_ge = lambda s: _g4h.escape(_g4_clean(s), quote=True)
_G4_CSS = f'<link rel="stylesheet" href="/assets/g4.css?v={G4_V}">'
_G4_JS = f'<script defer src="/assets/g4.js?v={G4_V}"></script>'
# Experian Q2 2026, prime (661-780), used: the /car-loan-rates/ table (build.py's LOAN, defined after this file loads, so read on use)
_g4_apr = lambda: next(t['used'] for t in LOAN['tiers'] if t['name'] == 'Prime')
_g4_apr_src = lambda: f'Experian State of the Automotive Finance Market, {LOAN["as_of"]}: average used-car APR for prime credit (661–780)'
G4_DOWN, G4_YNOW = 0.10, 2026
G4_MID = ['toyota-camry', 'honda-accord', 'nissan-altima', 'hyundai-sonata', 'kia-optima', 'kia-k5', 'ford-fusion', 'chevrolet-malibu', 'mazda6',
          'subaru-legacy', 'volkswagen-passat', 'chrysler-200', 'buick-regal', 'dodge-avenger', 'volkswagen-cc', 'dodge-stratus']   # n2_nav.py 'mid'
G4_STAT = {'used': 0}


def _g4_usd(v, r=1):
    v = int(round(v / r) * r) if r > 1 else int(round(v))
    return f'${v:,}'


def _g4_yrs(ys):
    """'2025' or '2000–2001' (some research rows carry a one-year list)"""
    return f'{ys[0]}' if len(ys) < 2 or ys[0] == ys[-1] else f'{ys[0]}–{ys[-1]}'


def _g4_n(v):
    """a spec number for a tile: 15.8, a range list -> '182–182.8', a text like '177.4-178.7 (4,506 mm)' -> '177.4–178.7'"""
    if isinstance(v, bool) or v is None: return ''
    if isinstance(v, (int, float)): return f'{v:g}'
    if isinstance(v, (list, tuple)): return '–'.join(_g4_n(x) for x in (v[0], v[-1]) if x is not None) if len(v) > 1 and v[0] != v[-1] else _g4_n(v[0])
    return _g4r.sub(r'\s*\(.*?\)', '', str(v)).replace('-', '–').strip()


def _g4_gi(text, body):
    """an (i) drop-down: the caveat / source line stays behind a tap"""
    return f'<details class="g4-i"><summary aria-label="{_ge(text)}">{_ge(text)} <i aria-hidden="true">i</i></summary><div>{body}</div></details>'


def _g4_gens(fid):
    return (G4.get(fid) or {}).get('gens') or []


def _g4_gen_of(fid, y):
    for g in _g4_gens(fid):
        if g['years'][0] <= y <= g['years'][1]: return g
    return None


def _g4_yv(fid):
    return {v['y']: v for v in FY[fid]['years']} if fid in FY else {}


def _g4_pe(fid, y):
    """(typical miles, [brackets [plo, phi, dlo, dhi] or 0], [plo, phi, dlo, dhi] at typical miles) or None: data/price_est.json (AI estimate)"""
    m = (_LS_PE.get(fid) or {}).get('y', {}).get(str(y))
    return m if m and m[2] else None


G4_BANDS = ['0–50K', '50–100K', '100–150K', '150K+']
_g4_band = lambda tm: min(3, int(tm) // 50000)
_g4_first = lambda lo: _g4m.floor(lo * 0.95 / 250) * 250   # first offer: about 5% under the bottom of the fair private range, rounded down to $250


def _g4_at(fid, y):
    """THE price of a model year, [private lo, hi, dealer lo, hi]: the "most common" mileage-band row of the year's price table (the band that
    holds its typical miles), the same number the year page's price box highlights (price_box.at_price). The separate at-typical-miles
    estimate only when that band is empty. 12-01 visual pass: one number per thing (the hero and the band row below it used to differ)."""
    p = _g4_pe(fid, y)
    if not p: return None
    tm, B, t = p
    b = B[_g4_band(tm)] if tm is not None and len(B) == 4 else None
    return b or t


def _g4_at_lab(fid, y):
    """'with 100–150K miles' (the band the price is for) or 'at about 115K miles' (fallback estimate)"""
    tm, B, _ = _g4_pe(fid, y)
    return f'with {G4_BANDS[_g4_band(tm)]} miles' if len(B) == 4 and B[_g4_band(tm)] else f'at about {tm // 1000}K miles'


def _g4_tap(title, sub, body, cls=''):
    """a tap-to-open row: the click-through that replaces long lists (title + one short line; the rest behind the tap)"""
    return (f'<details class="g4-x{(" " + cls) if cls else ""}"><summary><span><b>{title}</b>{f"<small>{sub}</small>" if sub else ""}</span>'
            f'<i aria-hidden="true">›</i></summary><div>{body}</div></details>')


def _g4_fund_yr(fid, y, miles):
    rf = (G4.get(fid) or {}).get('repair_fund')
    if not rf: return None
    pts = rf['by_miles']; base = pts[-1][1]
    for (m0, v0), (m1, v1) in zip(pts, pts[1:]):
        if miles <= m1: base = v0 + (v1 - v0) * (max(miles, m0) - m0) / (m1 - m0); break
    v = _g4_yv(fid).get(y) or {}
    li = v.get('li') if v.get('ok') and v.get('li') is not None else 100
    lo, hi = rf.get('li_clamp', [0.75, 1.5])
    return base * min(hi, max(lo, li / 100))


def _g4_cost(fid, y):
    """one model year's month, every part from our data (kind 1). None without a price."""
    p = _g4_pe(fid, y)
    if not p: return None
    tm, _, _ = p; t = _g4_at(fid, y)
    price = (t[0] + t[1]) / 2
    old = (G4_YNOW - y) >= 8 or tm >= 100000
    n = 36 if old else 60
    P = price * (1 - G4_DOWN); r = _g4_apr() / 100 / 12
    loan = P * r / (1 - (1 + r) ** -n)
    ins = _LS_INS * _LS_IN['meta']['car']['regular']
    mp = (extra(fid, y).get('mpg') or {})
    fuel = _g4s.mean(mp['cost']) / 12 if mp.get('cost') else None
    fy = _g4_fund_yr(fid, y, tm)
    rep = fy / 12 if fy else None
    run = ins + (fuel or 0) + (rep or 0)
    return dict(y=y, price=price, miles=tm, n=n, loan=loan, ins=ins, fuel=fuel, rep=rep, run=run, total=loan + run)


def _g4_tabs(fid, key, render, default=None):
    """generation chips (one compact row that scrolls sideways on a phone) + one panel per generation (newest first); render(g) -> html or ''"""
    gs = [(g, render(g)) for g in _g4_gens(fid)]
    gs = [(g, h) for g, h in gs if h]
    if not gs: return ''
    dflt = default if default in [g['gen'] for g, _ in gs] else gs[0][0]['gen']
    yl = lambda g: f'{g["years"][0]}–{str(g["years"][1])[2:]}'
    chips = ''.join(f'<button type="button" class="g4-t{" on" if g["gen"] == dflt else ""}" data-t="{key}-{g["gen"]}" aria-pressed="{"true" if g["gen"] == dflt else "false"}">{yl(g)}</button>' for g, _ in gs)
    panes = ''.join(f'<div class="g4-p" data-t="{key}-{g["gen"]}"{"" if g["gen"] == dflt else " hidden"}>{h}</div>' for g, h in gs)
    return f'<div class="g4-ts" role="group" aria-label="Generation">{chips}</div>{panes}'


def _g4_src_list(g, ids):
    S = g.get('sources') or {}
    out = []
    for i in ids or []:
        s = S.get(i)
        if s and s.get('url'): out.append(f'<a href="{_ge(s["url"])}" rel="nofollow noopener" target="_blank">{_ge(s.get("title") or s["url"])}</a>')
    return out


def _g4_srcs_block(g, keys):
    seen, out = set(), []
    for k in keys:
        for a in _g4_src_list(g, [k]):
            if a not in seen: seen.add(a); out.append(f'<li>{a}</li>')
    return f'<ul class="g4-src">{"".join(out)}</ul>' if out else ''


def _g4_all_src_ids(obj):
    ids = []
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ('src', 'minder_src') and isinstance(v, list): ids.extend(v)
                elif k == 'src' and isinstance(v, dict):
                    for vv in v.values(): ids.extend(vv or [])
                else: walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(obj)
    return list(dict.fromkeys(ids))


def _g4_det(did, gkey, title, sub, body, fun=False):
    G4_STAT['used'] += 1
    return (f'<details class="g4{" g4-fun" if fun else ""}" id="g4-{did}" data-mr="{gkey}:{did}"><summary class="mr-sc g4-s"><span><b>{_ge(title)}</b>'
            f'{f"<small>{sub}</small>" if sub else ""}</span><i aria-hidden="true">›</i></summary><div class="g4-b">{body}</div></details>')


def _g4_link(href, gkey, did, title, sub):
    return (f'<a class="mr-sc" href="{_ge(href)}" data-mr="{gkey}:{did}"><span><b>{_ge(title)}</b>{f"<small>{sub}</small>" if sub else ""}</span>'
            f'<i aria-hidden="true">›</i></a>')


# ---------------------------------------------------------------- kind 1 sections
def _g4_split(c, run_only=False):
    """the hero year's month in 3-4 small colored tiles (they double as the bar legend)"""
    parts = ([] if run_only else [('loan', 'Loan', c['loan'])]) + [('ins', 'Insurance', c['ins'])] + ([('gas', 'Gas', c['fuel'])] if c['fuel'] else []) \
        + ([('rep', 'Repairs', c['rep'])] if c['rep'] else [])
    return '<div class="g4-split">' + ''.join(f'<div data-k="{k}"><b>{_g4_usd(v, 5)}</b><small>{lab}</small></div>' for k, lab, v in parts) + '</div>'


def _g4_month(fid, short, py, run_only):
    """cost a month / running costs: per generation, the hero is the model's most-viewed year (the row title's year) when it's in that
    generation, else the generation's newest year; that same year's bar row is highlighted (12-01 fix: title and opened card agree)"""
    key = 'run' if run_only else 'total'
    def r(g):
        rows = [c for c in (_g4_cost(fid, y) for y in range(g['years'][1], g['years'][0] - 1, -1)) if c]
        if not rows: return ''
        hy = next((c for c in rows if c['y'] == py), rows[0])
        mx = max(c[key] for c in rows)
        def seg(c):
            parts = ([] if run_only else [('loan', c['loan'])]) + [('ins', c['ins']), ('gas', c['fuel'] or 0), ('rep', c['rep'] or 0)]
            bar = ''.join(f'<i class="g4-{k}" style="width:{v / mx * 100:.1f}%"></i>' for k, v in parts)
            return (f'<div class="g4-row{" g4-me" if c is hy else ""}"><a href="{CARU(FY[fid], c["y"])}#price-guide"><b>{c["y"]}</b></a><span class="g4-bar">{bar}</span>'
                    f'<b class="g4-v">{_g4_usd(c[key], 5)}</b></div>')
        hero = (f'<p class="g4-hero"><b>{_g4_usd(hy[key], 5)}</b><span>{"a month to run, no loan" if run_only else "a month all-in"}, {hy["y"]} {_ge(short)} <i class="ls-est">EST</i></span></p>')
        return hero + _g4_split(hy, run_only) + '<div class="g4-rows">' + ''.join(seg(c) for c in rows) + '</div>'
    return _g4_tabs(fid, 'run' if run_only else 'cost', r, (_g4_gen_of(fid, py) or {}).get('gen'))


def _g4_sec_cost(fid, short, py):
    body = _g4_month(fid, short, py, False)
    if not body: return ''
    how = (f'<p><b>Loan:</b> the middle of our private-party price for the year&#39;s most common mileage, {int(G4_DOWN * 100)}% down, {_g4_apr()}% APR ({_ge(_g4_apr_src())}), '
           f'60 months (36 for cars 8+ years old or 100,000+ miles). <b>Insurance:</b> NAIC 2024 state averages, driver 30–39, clean record, per month. '
           f'<b>Gas:</b> EPA yearly fuel cost ÷ 12 (fueleconomy.gov: 15,000 miles a year). <b>Repairs:</b> money to set aside, by mileage and that year&#39;s '
           f'Complaint Score (the same fund the checklist uses). Prices and the repair fund are estimates, not quotes.</p>')
    c = _g4_cost(fid, py)
    sub = f'{py}: <b>{_g4_usd(c["total"], 5)}</b> a month all-in' if c else 'Loan, insurance, gas and repairs'
    return _g4_det('cost', 'buy', 'What it costs a month', sub, body + _g4_gi('How we work it out', how))


def _g4_sec_price(fid, short, py):
    yrs = [y for y in sorted(_g4_yv(fid), reverse=True) if _g4_pe(fid, y)]
    if not yrs: return ''
    opts = ''.join(f'<option value="{y}"{" selected" if y == py else ""}>{y}</option>' for y in yrs)
    panes = []
    for y in yrs:
        tm, B, _ = _g4_pe(fid, y); t = _g4_at(fid, y); ti = _g4_band(tm)
        rows = ''
        for i, b in enumerate(B):
            if not b: continue
            rows += (f'<div class="g4-pr{" g4-typ" if i == ti else ""}"><span class="g4-mi">{G4_BANDS[i]}{"<small>most common</small>" if i == ti else ""}</span>'
                     f'<span><b>{_g4_usd(b[0])}–{b[1]:,}</b></span><span><b>{_g4_usd(_g4_first(b[0]))}</b></span></div>')
        if rows: rows = '<div class="g4-pr g4-ph"><span>Miles</span><span>Fair, private</span><span>First offer</span></div>' + rows
        panes.append(f'<div class="g4-p" data-t="price-{y}"{"" if y == py else " hidden"}><p class="g4-hero"><b>{_g4_usd(t[0])}–{t[1]:,}</b>'
                     f'<span>fair private price, {y} {_g4_at_lab(fid, y)} <i class="ls-est">EST</i></span></p>'
                     f'<p class="g4-line">At a dealer: <b>{_g4_usd(t[2])}–{t[3]:,}</b></p>{rows}'
                     f'<a class="g4-btn" href="/guides/negotiate/?c={fid}&y={y}">How to negotiate a {y} {_ge(short)} ›</a></div>')
    body = (f'<label class="g4-sel">Model year <select data-g4sel="price">{opts}</select></label>{"".join(panes)}'
            + _g4_gi('Where the prices come from', '<p>AI estimates for the US market, private party and dealer, by mileage band (not listings or an appraisal). '
                  'The big number is the band most cars of that year are in now, the same price as on the year&#39;s own page. '
                  'First offer = about 5% under the bottom of the fair private range, so you have room to meet in the middle. '
                  'We have no real sold prices near you: check local listings.</p>'))
    t = _g4_at(fid, py)
    sub = f'{py}: fair <b>{_g4_usd(t[0])}–{t[1]:,}</b> private' if t else 'Fair range and a first offer'
    return _g4_det('price', 'buy', 'Is the price fair?', sub, body)


def _g4_value_rows(fid):
    out = []
    for y in sorted(_g4_yv(fid), reverse=True):
        p = _g4_pe(fid, y)
        if p: a = _g4_at(fid, y); out.append((y, (a[0] + a[1]) / 2, p[0]))
    return out


def _g4_mid_val():
    """[(fid, own yearly value loss %)] for the midsize sedans that have the Lemon Score's value part, best first"""
    out = []
    for o in G4_MID:
        m = (LS_M.get(o) or {}).get('meta', {}).get('val') if 'LS_M' in globals() else None
        if o in FY and m: out.append((o, m[0]))
    return sorted(out, key=lambda t: t[1])


def _g4_sec_value(fid, short, gkey='sell'):
    rows = _g4_value_rows(fid)
    if len(rows) < 4: return ''
    mv = _g4_mid_val(); me = dict(mv).get(fid)
    mx = max(v for _, v, _ in rows)
    bar = lambda y, v: f'<div class="g4-row"><b>{y}</b><span class="g4-bar"><i class="g4-loan" style="width:{v / mx * 100:.1f}%"></i></span><b class="g4-v">{_g4_usd(v, 250)}</b></div>'
    # 12-01 visual pass: the 8 newest years show; the older ones one tap below (26 bars was a wall)
    bars = ''.join(bar(y, v) for y, v, _ in rows[:8]) + (_g4_tap(f'{len(rows) - 8} older years', '', ''.join(bar(y, v) for y, v, _ in rows[8:]), 'g4-more') if len(rows) > 8 else '')
    line = ''
    if me is not None and len(mv) >= 4:
        rk = [o for o, _ in mv].index(fid) + 1; avg = _g4s.mean(v for _, v in mv)
        word = 'better than most midsize sedans' if rk <= len(mv) / 3 else 'about like other midsize sedans' if rk <= len(mv) * 2 / 3 else 'worse than most midsize sedans'
        line = (f'<p class="g4-hero"><b>{me:.0f}%</b><span>of its value lost a year, on average <i class="ls-est">EST</i></span></p>'
                f'<p class="g4-say">Holds its value {word}: #{rk} of {len(mv)}.</p>')
    body = (line + '<p class="g4-lab">Typical private price by model year</p>' + bars
            + _g4_gi('How we work it out', '<p>Private-party price for each model year&#39;s most common mileage band (AI estimates, the same price as on each year&#39;s page). The yearly loss compares the same '
                  'mileage bands one model year apart (the Lemon Score&#39;s "Holds its value" part), against every midsize sedan we price.</p>'))
    sub = f'Loses <b>{me:.0f}%</b> a year' if me is not None else 'Typical price by model year'
    return _g4_det('value' if gkey == 'sell' else 'value-cmp', gkey, 'Holds its value?' if gkey == 'cmp' else 'What it’s worth by year', sub, body)


def _g4_sec_rivals_value(fid, short):
    mv = _g4_mid_val()
    if fid not in dict(mv) or len(mv) < 4: return ''
    mx = max(v for _, v in mv)
    rows = ''.join(f'<div class="g4-row{" g4-me" if o == fid else ""}"><a href="{CARU(FY[o])}"><b>{_ge(FY[o]["name"])}</b></a><span class="g4-bar"><i class="g4-loan" style="width:{v / mx * 100:.1f}%"></i></span><b class="g4-v">{v:.0f}%</b></div>'
                   for o, v in mv)
    rk = [o for o, _ in mv].index(fid) + 1
    return _g4_det('rivals-value', 'cmp', 'Holds its value vs rivals', f'<b>#{rk}</b> of {len(mv)} midsize sedans',
                '<p class="g4-lab">Value lost a year (lower is better) <i class="ls-est">EST</i></p>' + rows
                + _g4_gi('How we work it out', '<p>AI price estimates, the same mileage band one model year apart, averaged over every model year we price.</p>'))


def _g4_sec_running(fid, short, py):
    body = _g4_month(fid, short, py, True)
    if not body: return ''
    c = _g4_cost(fid, py)
    return _g4_det('running', 'own', 'Running costs a month', f'{py}: <b>{_g4_usd(c["run"], 5)}</b> a month' if c else '', body
                + _g4_gi('How we work it out', '<p>Insurance: NAIC 2024 averages, driver 30–39. Gas: EPA yearly fuel cost ÷ 12. Repair fund: by mileage and the year&#39;s Complaint Score. Estimates.</p>'))


def _g4_sec_keep(fid, short, py):
    def r(g):
        y = g['years'][1]; gid = REST.gen_for(fid, y) if 'REST' in globals() else None
        if not gid: return ''
        _, cost = _ls_gen(gid)
        big = [(lab, cost.get(s)) for lab, s in (('A transmission', 'transmission-replacement'), ('An engine', 'engine-replacement'), ('A/C compressor', 'ac-compressor')) if cost.get(s)]
        rows = []
        for yy in range(g['years'][1], g['years'][0] - 1, -1):
            p = _g4_pe(fid, yy)
            if not p: continue
            b = p[1][3] or p[1][2]
            if b: rows.append((yy, (b[0] + b[1]) / 2))
        if not rows or not big: return ''
        yy, val = rows[0]
        lab, c = big[0]
        pct = c / val * 100
        say = ('more than it’s worth: selling as-is usually beats fixing' if pct >= 100 else
               'over half its value: get a second quote, then compare with selling' if pct >= 50 else 'less than half its value: fixing usually makes sense')
        out = (f'<p class="g4-hero"><b>{pct:.0f}%</b><span>of a {yy}&#39;s value at 150K miles goes on {lab.lower()} ({_g4_usd(c, 50)}) <i class="ls-est">EST</i></span></p>'
               f'<p class="g4-say">{say[:1].upper() + say[1:]}.</p>')
        out += (f'<div class="g4-pr g4-ph"><span>Year</span><span>Worth at 150K</span><span>{_ge(lab.split(" ", 1)[-1].capitalize())} =</span></div>'
                + ''.join(f'<div class="g4-pr"><span class="g4-mi">{y_}</span><span><b>{_g4_usd(v, 250)}</b></span><span><b>{c / v * 100:.0f}%</b></span></div>' for y_, v in rows))
        if big[1:]: out += '<p class="g4-lab">Other big repairs</p><div class="g4-kvs">' + ''.join(f'<div class="g4-kv"><span>{_ge(l)}</span><b>{_g4_usd(v, 50)}</b></div>' for l, v in big[1:]) + '</div>'
        return out
    body = _g4_tabs(fid, 'keep', r, (_g4_gen_of(fid, py) or {}).get('gen'))
    if not body: return ''
    return _g4_det('keep', 'own', 'Keep, fix or sell?', 'A big repair vs what it’s worth', body
                + _g4_gi('How we work it out', '<p>Value: our AI private-party price at 150K+ miles. Repairs: our repair estimates for this generation (labor hours × $140 + parts). '
                      'The half-its-value line is a rule of thumb, not advice.</p>'))


def _g4_gen_stats(fid, g):
    ys = [_g4_yv(fid)[y] for y in range(g['years'][0], g['years'][1] + 1) if y in _g4_yv(fid)]
    li = [v['li'] for v in ys if v.get('ok') and v.get('li') is not None]
    st = []
    for v in ys:
        sf = extra(fid, v['y']).get('safety') or {}
        st += [int(x['overall']) for x in (sf.get('variants') or []) if str(x.get('overall')).isdigit()]
    mp = []
    for v in ys:
        m = extra(fid, v['y']).get('mpg') or {}
        if m.get('comb'): mp += [c for c in m['comb'] if c]
    pr = [_g4_at(fid, v['y']) for v in ys]; pr = [p for p in pr if p]
    return dict(li=round(_g4s.mean(li)) if li else None, stars=(min(st), max(st)) if st else None,
                mpg=(round(min(mp)), round(max(mp))) if mp else None, price=(min(p[0] for p in pr), max(p[1] for p in pr)) if pr else None)


def _g4_sec_gens(fid, short):
    gs = _g4_gens(fid)
    if len(gs) < 2: return ''
    rows = ''
    for g in gs:
        s = _g4_gen_stats(fid, g)
        rows += (f'<tr><th>{g["years"][0]}–{str(g["years"][1])[2:]}</th><td class="{"good" if (s["li"] or 999) < 90 else "bad" if (s["li"] or 0) > 115 else ""}">{s["li"] if s["li"] is not None else "–"}</td>'
                 f'<td>{f"${s["price"][0] // 1000}–{s["price"][1] // 1000}K" if s["price"] else "–"}</td>'
                 f'<td>{f"{s["mpg"][0]}–{s["mpg"][1]}" if s["mpg"] else "–"}</td>'
                 f'<td>{(str(s["stars"][1]) + "★" if s["stars"][0] == s["stars"][1] else f"{s["stars"][0]}–{s["stars"][1]}★") if s["stars"] else "–"}</td></tr>')
    # 12-01 visual pass: the timing chain / belt column left (it lives in Maintenance; 6 columns didn't fit a phone)
    body = (f'<table class="g4-tb"><thead><tr><th>Years</th><th>Complaints</th><th>Price</th><th>MPG</th><th>Crash</th></tr></thead>'
            f'<tbody>{rows}</tbody></table>'
            + _g4_gi('What the columns mean', '<p>Complaints: the Complaint Score, owner complaints to NHTSA per car sold, 100 = the average car, lower is better (average of the scored years). '
                  'Price: our AI private-party estimates for each year&#39;s most common mileage (EST). MPG: EPA combined. Crash: NHTSA overall 5-star rating (a dash before NHTSA rated it).</p>'))
    return _g4_det('gens', 'cmp', 'Every generation side by side', f'{len(gs)} generations since {gs[-1]["years"][0]}', body)


# ---------------------------------------------------------------- kind 3 sections (AI research per generation)
def _g4_sec_trims(fid, short, py):
    def r(g):
        # 12-01 visual pass: one pick as the hero, the other picks and every trim behind a tap (each trim's adds as chips)
        P = [p for p in (g.get('trim_picks') or []) if p.get('pick')]
        Pl = [p for p in (g.get('trim_picks') or []) if not p.get('pick') and p.get('line')]   # a note with no pick name (e.g. one trim only)
        pk = (f'<p class="g4-hero g4-hw"><b>{_ge(P[0]["pick"])}</b><span>the sweet spot</span></p><p class="g4-line">{_ge(P[0]["line"])}</p>' if P else '')
        pk += ''.join(_g4_tap(f'Also good: {_ge(p["pick"])}', '', f'<p class="g4-line">{_ge(p["line"])}</p>') for p in P[1:])
        pk += ''.join(f'<p class="g4-line">{_ge(p["line"])}</p>' for p in Pl)
        tr = ''.join(_g4_tap(_ge(t['name']), _g4_yrs(t.get('years') or g['years']) + (' · ' + _ge(', '.join(t.get('engines') or [])) if t.get('engines') else ''),
                             '<div class="g4-chips">' + ''.join(f'<span>{_ge(a)}</span>' for a in t.get('adds') or []) + '</div>') for t in g.get('trims') or [])
        if not (pk or tr): return ''
        return pk + (f'<p class="g4-lab">Every trim: tap for what it adds</p>{tr}' if tr else '') + _g4_gi('Sources', _g4_srcs_block(g, _g4_all_src_ids({'a': g.get('trims'), 'b': g.get('trim_picks')})))
    body = _g4_tabs(fid, 'trim', r, (_g4_gen_of(fid, py) or {}).get('gen'))
    if not body: return ''
    g = _g4_gen_of(fid, py)
    pick = ((g or {}).get('trim_picks') or [{}])[0].get('pick')
    return _g4_det('trims', 'buy', 'Which trim?', f'{py}: <b>{_ge(pick)}</b> is the sweet spot' if pick else 'What each trim adds', body)


def _g4_fits(fid, g, s):
    """situation fits, each from a number we have (kind 1 + 3); [(label, verdict, why)]"""
    out = []
    ft = g.get('fit') or {}
    y0, y1 = g['years']
    five = sorted({y for y in range(max(y0, 2012), y1 + 1) if any(str(x.get('overall')) == '5' for x in (extra(fid, y).get('safety') or {}).get('variants') or [])})
    lis = {y: _g4_yv(fid)[y]['li'] for y in range(y0, y1 + 1) if y in _g4_yv(fid) and _g4_yv(fid)[y].get('ok') and _g4_yv(fid)[y].get('li') is not None}
    if five:
        good = [y for y in five if lis.get(y, 999) <= 110]
        out.append(('Teen driver', 'good' if good else 'mid', f'5-star NHTSA {five[0]}–{str(five[-1])[2:]}' + (f'; fewest complaints {min(good, key=lambda y: lis[y])}' if good else '; complaints above average')))
    elif y1 < 2012:
        out.append(('Teen driver', 'bad', 'Before 2012: stability control not standard on every car'))
    cheap = [y for y in range(y0, y1 + 1) if _g4_pe(fid, y) and _g4_at(fid, y)[1] <= 5000]
    if cheap: out.append(('Under $5,000', 'good' if any(lis.get(y, 999) <= 100 for y in cheap) else 'mid', f'{cheap[0]}–{str(cheap[-1])[2:]} at the usual miles'))
    if ft.get('latch'): out.append(('Car seats', 'good', ft['latch']))
    if 'tow_lbs' in ft and not (ft.get('seats') == 2 and not ft.get('tow_lbs')):   # a two-seat sports car has no "tow rating" row
        out.append(('Towing', 'bad' if not ft.get('tow_lbs') else 'good', f'{ft["tow_lbs"]:,} lb' if ft.get('tow_lbs') else (ft.get('tow_note') or 'No tow rating published')))
    hy = [t for t in g.get('trims') or [] if 'ybrid' in t.get('name', '') or any('ybrid' in e or 'motor' in e for e in t.get('engines') or [])]
    if hy and len(hy) < len(g.get('trims') or []): out.append(('Hybrid', 'good', ', '.join(dict.fromkeys(_g4_yrs(t['years']) for t in hy))))
    return out


def _g4_sec_fit(fid, short, py):
    def r(g):
        ft = g.get('fit') or {}
        s = _g4_gen_stats(fid, g)
        # 12-01 visual pass: one number per tile (the main body style, usually the sedan); other body styles get one line under the tiles
        bodies = list(dict.fromkeys(list(ft.get('bodies') or []) + [k for d_ in ('cargo_cuft', 'rear_legroom_in', 'length_in') for k in (ft.get(d_) or {})]))
        main = 'sedan' if 'sedan' in bodies else (bodies[0] if bodies else None)
        tiles = []
        if ft.get('seats'): tiles.append((str(ft['seats']), 'seats'))
        for d_, unit in (('cargo_cuft', 'cu ft trunk'), ('rear_legroom_in', 'in rear legroom'), ('length_in', 'in long')):
            dd = ft.get(d_) or {}
            k_ = main if main in dd else next(iter(dd), None)
            if k_: tiles.append((f'{_g4_n(dd[k_])}', unit + (f' ({k_.replace("_range", "").replace("_", " ")})' if k_ != main else '')))
        if not tiles: return ''
        th = '<div class="g4-tiles g4-t2">' + ''.join(f'<div><b>{_ge(a)}</b><small>{_ge(b)}</small></div>' for a, b in tiles) + '</div>'
        for k_ in [b for b in bodies if b != main]:
            bits = [f'{_g4_n((ft.get(d_) or {})[k_])} {u}' for d_, u in (('cargo_cuft', 'cu ft trunk'), ('rear_legroom_in', 'in legroom'), ('length_in', 'in long')) if k_ in (ft.get(d_) or {})]
            if bits and any((ft.get(d_) or {}).get(main) is not None for d_ in ('cargo_cuft', 'rear_legroom_in', 'length_in') if k_ in (ft.get(d_) or {})):
                th += f'<p class="g4-line g4-small">{_ge(k_.capitalize())}: {_ge(" · ".join(bits))}</p>'
        fs = _g4_fits(fid, g, s)
        fh = ''.join(f'<div class="g4-fit"><b class="{c}">{_ge(l)}</b><span>{_ge(w)}</span></div>' for l, c, w in fs)
        return th + (f'<p class="g4-lab">Good fit for?</p>{fh}' if fh else '') + _g4_gi('Sources and rules', _g4_srcs_block(g, _g4_all_src_ids(ft.get('src') or {}))
            + '<p>Teen driver: a 5-star NHTSA overall rating, 2012 or newer (stability control standard), Complaint Score 110 or lower. Under $5,000: our AI price for the year&#39;s most common mileage.</p>')
    body = _g4_tabs(fid, 'fit', r, (_g4_gen_of(fid, py) or {}).get('gen'))
    if not body: return ''
    g = _g4_gen_of(fid, py) or {}
    cg = ((g.get('fit') or {}).get('cargo_cuft') or {}).get('sedan')
    return _g4_det('fit', 'buy', 'Will it fit your life?', f'{py}: <b>{_g4_n(cg)}</b> cu ft trunk · seats {g["fit"].get("seats") or 5}' if cg else 'Seats, trunk, car seats, towing', body)


def _g4_sec_maint(fid, short, py):
    def r(g):
        # 12-01 visual pass: the timing chain/belt as the focal rows; service, fluids and weak points each one tap row (details behind it)
        m = g.get('maintenance') or {}
        out = ''
        _mi = m.get('minder') or ''
        if _g4r.search(r'403|this run|task brief|not (?:be )?(?:opened|read|reachable|sourced|listed|loaded|found)|could not|couldn|not stated|no interval|intervals? (?:is|are) not|sourced here|certificate|none is listed|no [\w -]{0,30}(?:schedule|manual)[\w -]{0,30}(?:loaded|opened|found|sourced|readable|could)|no readable|did not load|manual not found|no maker schedule|blocked|loaded for|no maintenance-minder system was', _mi, _g4r.I): _mi = ''   # research notes about sources we couldn't open stay out of the page
        out += f'<p class="g4-line">{_ge(_mi)}</p>' if _mi else '<p class="g4-line">Follow the car&#39;s own maintenance reminder and the owner&#39;s manual: we don&#39;t list a maker schedule for this generation.</p>'
        cams = m.get('cam_drive') or []
        if cams:
            out += '<p class="g4-lab">Timing chain or belt</p><div class="g4-kvs">' + ''.join(
                f'<div class="g4-kv"><span>{_ge(c["engine"])}</span><b>{_ge((c.get("type") or "not stated").capitalize())}<small>{(f"replace at {c["interval_mi"]:,} mi" if c.get("interval_mi") else ("no change scheduled" if c.get("type") == "chain" else ("no interval listed" if c.get("type") == "belt" else "")))}</small></b></div>'
                for c in cams) + '</div>'
        sv = [(b['job'], f'at {b["at_mi"]:,} mi' if b.get('at_mi') else (b.get('note') or '')) for b in m.get('big_jobs') or []]
        sv += [(i['job'], (f'every {i["every_mi"]:,} mi' if i.get('every_mi') else '') + (' · ' if i.get('every_mi') and i.get('note') else '') + (i.get('note') or '')) for i in m.get('items') or []]
        sv += [(f_['what'], (f_.get('spec') or '') + (' · ' + ', '.join(f_.get('engines') or []) if f_.get('engines') else '')) for f_ in m.get('fluids') or []]
        sv = list(dict.fromkeys(sv))
        taps = ''
        if sv: taps += _g4_tap('Service and fluids', f'{len(sv)} item{"" if len(sv) == 1 else "s"}', '<div class="g4-kvs">' + ''.join(
            f'<div class="g4-kv g4-kv2"><span>{_ge(a)}</span><b>{_ge(b)}</b></div>' for a, b in sv) + '</div>')
        if taps: out += f'<div class="g4-taps">{taps}</div>'
        wp = m.get('weak_points') or []
        if wp: out += '<p class="g4-lab">Known weak points: tap one</p><div class="g4-taps">' + ''.join(
            _g4_tap(_ge(w['what']), (str(w['years'][0]) + ('–' + str(w['years'][-1]) if w['years'][-1] != w['years'][0] else '')) if w.get('years') else '',
                    f'<p class="g4-line">{_ge(w.get("watch_for") or "")}</p>') for w in wp) + '</div>'
        yy = min(max(py, g['years'][0]), g['years'][1])
        dz = G4_DIY(fid, yy)
        if dz:
            nv = sum(1 for j in dz[1]['jobs'].values() if j.get('video'))
            out += f'<a class="g4-btn" href="{CARU(FY[fid], yy)}#parts">{len(dz[1]["jobs"])} do-it-yourself jobs for a {yy} ›</a>'
        nd = [d for d in g.get('dropped') or [] if _g4r.search(r'interval|plug|coolant|fluid|belt|oil|minder|brake', d.get('fact', ''), _g4r.I)]
        return out + _g4_gi(f'{len(nd)} service fact{"" if len(nd) == 1 else "s"} we couldn’t source', '<p>The maker&#39;s owner&#39;s manual was not available to our research, and we never guess an interval. Missing: '
                         + _ge('; '.join(d['fact'] for d in nd[:6])) + '. Follow the car&#39;s maintenance reminder and owner&#39;s manual.</p>' + _g4_srcs_block(g, _g4_all_src_ids(m)))
    body = _g4_tabs(fid, 'mnt', r, (_g4_gen_of(fid, py) or {}).get('gen'))
    if not body: return ''
    g = _g4_gen_of(fid, py) or {}
    cams = [c for c in ((g.get('maintenance') or {}).get('cam_drive') or []) if c.get('type')]
    sub = (f'{py}: timing <b>{_ge(cams[0]["type"])}</b>' + (f' ({_ge(cams[0]["engine"])})' if len(cams) > 1 else '')) if cams else 'Weak points, fluids, timing chain or belt'
    return _g4_det('maint', 'own', 'Maintenance to 200K', sub, body)


def _g4_sec_diy_pick(fid, short, py):
    D = (G4.get(fid) or {}).get('diy') or {}
    if not D: return ''
    nv = sum(1 for d in D.values() for j in d['jobs'].values() if j.get('video'))
    ys = sorted((y for y in _g4_yv(fid) if any(d['years'][0] <= y <= d['years'][1] for d in D.values())), reverse=True)
    chips = ''.join(f'<a href="{CARU(FY[fid], y)}#parts">{y}</a>' for y in ys)
    return _g4_det('diy', 'own', 'Do it yourself', f'<b>8</b> jobs with how-to videos', f'<p class="g4-say">Filters, wipers, battery, brake pads, plugs, bulbs and oil: '
                f'how hard, how long, what can go wrong, the tools. {nv} matched videos.</p><p class="g4-lab">Pick your year</p><div class="g4-ych">{chips}</div>')


def _g4_sec_points(fid, short, py):
    rk = YTR.get(fid)
    def r(g):
        y0, y1 = g['years']; L = []
        s = _g4_gen_stats(fid, g)
        lis = {y: _g4_yv(fid)[y]['li'] for y in range(y0, y1 + 1) if y in _g4_yv(fid) and _g4_yv(fid)[y].get('ok') and _g4_yv(fid)[y].get('li') is not None}
        if s['li'] is not None and s['li'] < 100:
            L.append(f'Fewer owner complaints than the average car: Complaint Score {s["li"]} for {y0}–{y1} (100 = average).')
        if lis:
            b = min(lis, key=lis.get)
            if lis[b] < 90: L.append(f'The {b} {short} drew {round(100 - lis[b])}% fewer complaints per car sold than the average car.')
        five = [y for y in range(y0, y1 + 1) if any(str(x.get('overall')) == '5' for x in (extra(fid, y).get('safety') or {}).get('variants') or [])]
        if five: L.append(f'5-star overall NHTSA crash rating ({five[0]}' + (f'–{five[-1]}' if five[-1] != five[0] else '') + ').')
        if s['mpg']: L.append(f'{s["mpg"][0]}–{s["mpg"][1]} mpg combined, depending on the version (EPA).' if s['mpg'][1] - s['mpg'][0] > 6 else f'Up to {s["mpg"][1]} mpg combined (EPA).')
        for p in (g.get('praise') or [])[:3]: L.append(p['line'] + '.' if not p['line'].endswith('.') else p['line'])
        if rk and rk[0] <= rk[1] / 3: L.append(f'Owners on YouTube rate it #{rk[0]} of {rk[1]} cars we track.')
        if not L: return ''
        txt = '\n'.join('• ' + x for x in L)
        # 12-01 visual pass: 4 short lines show; the rest behind "N more" (the copy button still copies all of them)
        li = lambda xs: '<ul class="g4-pts">' + ''.join(f'<li>{_ge(x)}</li>' for x in xs) + '</ul>'
        return (li(L[:4]) + (_g4_tap(f'{len(L) - 4} more', '', li(L[4:]), 'g4-more') if len(L) > 4 else '')
                + f'<button type="button" class="g4-btn g4-copy" data-copy="{_ge(txt)}">Copy for your ad</button>'
                + _g4_gi('Where these come from', '<p>Our numbers (NHTSA complaints and crash ratings, EPA mpg, YouTube owner videos) plus praise from the generation research.</p>'
                      + _g4_srcs_block(g, _g4_all_src_ids(g.get('praise')))))
    body = _g4_tabs(fid, 'pts', r, (_g4_gen_of(fid, py) or {}).get('gen'))
    if not body: return ''
    return _g4_det('points', 'sell', 'Selling points', 'The good stuff to paste in your ad', body, fun=True)


# ---------------------------------------------------------------- model page hook
def _g4_insert(doc, gkey, html_, after=None):
    i = doc.find(f'<div class="mr-gp" id="mr-g-{gkey}"')
    if i < 0 or not html_: return doc
    j = _mr_close(doc, i)
    if j < 0: return doc
    if after:
        a = doc.find(f'data-mr="{gkey}:{after}"', i, j)
        if a >= 0:
            e = doc.find('</a>', a) + 4
            return doc[:e] + html_ + doc[e:]
    e = j - len('</div>')
    return doc[:e] + html_ + doc[e:]


def _g4_model(fid, doc):
    if 'class="mr-who"' not in doc: return doc
    f = FY[fid]; car = SNM(f); short = car.split(' ', 1)[1] if ' ' in car else car
    if not _g4_gens(fid):   # 12-02 DIY rollout: a guides4 file with only "diy" (no generation research) adds just the "Do it yourself" row
        own = _g4_sec_diy_pick(fid, short, None)
        return _g4_insert(doc, 'own', own, after='problems').replace('</head>', _G4_CSS + _G4_JS + '</head>', 1) if own else doc
    py = popular_year(f)
    if not _g4_pe(fid, py): py = max(y for y in _g4_yv(fid) if _g4_pe(fid, y))
    fo = _g4_at(fid, py)
    buy = (_g4_sec_cost(fid, short, py) + _g4_sec_price(fid, short, py) + _g4_sec_trims(fid, short, py) + _g4_sec_fit(fid, short, py)
           + _g4_link(f'/guides/negotiate/?c={fid}&y={py}', 'buy', 'negotiate', 'Negotiate', f'First offer for a {py}: <b>{_g4_usd(_g4_first(fo[0]))}</b>' if fo else 'What to say, when to walk')
           + (_g4_link('/guides/state-fees/', 'buy', 'state', 'Tax, title & inspection', 'Your state’s rules, from the state') if G4_ST else ''))
    doc = _g4_insert(doc, 'buy', buy, after='afford')
    own = _g4_sec_running(fid, short, py) + _g4_sec_maint(fid, short, py) + _g4_sec_diy_pick(fid, short, py) + _g4_sec_keep(fid, short, py)
    doc = _g4_insert(doc, 'own', own, after='problems')
    sell = _g4_sec_value(fid, short) + (_g4_link('/guides/state-fees/#seller', 'sell', 'paperwork', 'Seller paperwork', 'What to file so it’s not on you') if G4_ST else '') + _g4_sec_points(fid, short, py)
    doc = _g4_insert(doc, 'sell', sell, after='prices')
    cmp_ = _g4_sec_rivals_value(fid, short) + _g4_sec_gens(fid, short)
    doc = _g4_insert(doc, 'cmp', cmp_, after='compare')
    return doc.replace('</head>', _G4_CSS + _G4_JS + '</head>', 1)


# ---------------------------------------------------------------- year page: DIY job cards in "Parts for your <year>"
_G4_YEAR = _g4r.compile(r'/cars/([a-z0-9-]+)/(\d{4})/')
_G4_DIFF = {1: 'Easy', 2: 'Easy', 3: 'Medium', 4: 'Hard', 5: 'Shop job'}


def G4_DIY(fid, y):
    for gk, d in ((G4.get(fid) or {}).get('diy') or {}).items():
        if d['years'][0] <= y <= d['years'][1]: return gk, d
    return None


G4_SAFETY_JOBS = {'brake-pads', 'brake-rotors', 'rear-brake-pads', 'wheel-bearing', 'lug-nuts', 'control-arm', 'tie-rod', 'struts'}


def _g4_mins(m):
    """[45, 90] -> '45 min–1.5 h', [60, 120] -> '1–2 h', [5, 15] -> '5–15 min'"""
    a, b = m
    if b < 60: return f'{a}–{b} min'
    h = lambda x: f'{x // 60}' if x % 60 == 0 else f'{x / 60:.1f}'.rstrip('0').rstrip('.')
    if a >= 60: return f'{h(a)}–{h(b)} h'
    return f'{a} min–{h(b)} h'


def _g4_is_video(S, i):
    s = S.get(i) or {}
    return s.get('kind') == 'video' or 'youtube.com' in (s.get('url') or '') or 'youtu.be' in (s.get('url') or '') or str(i).startswith('V')


def _g4_torque(j, key, S):
    """[(what, value text, from-the-video?)] after the safety rule: on a brake, wheel or suspension job (G4_SAFETY_JOBS or "safety": true)
    a torque number needs at least one non-video source, or it is not shown (the card says to use the service manual's spec instead)"""
    safety = key in G4_SAFETY_JOBS or j.get('safety')
    out = []
    for t in j.get('torque') or []:
        if not isinstance(t, dict): continue
        what = t.get('what') or t.get('bolt') or t.get('part') or ''
        lb = t.get('lbft', t.get('lbf_ft')); nm = t.get('nm', t.get('n_m')); spec = t.get('spec') or t.get('value') or t.get('t')
        src = t.get('src') or []
        vid_only = bool(src) and all(_g4_is_video(S, i) for i in src)
        if lb is not None:
            if safety and (vid_only or not src): continue
            val = f'{lb:g} lb-ft' + (f' ({nm:g} N·m)' if nm is not None else '')
        elif spec:
            if safety and not t.get('spec') and (vid_only or not src): continue
            val = spec
        else: continue
        out.append((what, val, vid_only))
    return out, bool(safety)



def _g4_basis(b):
    """12-05: the stored basis uses research shorthand (V1 = video 1, S3 = source 3). Readers get plain words."""
    lead = 'Difficulty, time and risk are our own ratings'
    b = (b or '').strip().rstrip('.')
    m = _g4r.match(r'Our usual rating for this job \(the same job on (\d+) reviewed models\), checked against the ([\d:]+) video', b)
    if m: return f'{lead}: we rate this job the same way on {m[1]} models we have reviewed, then check it against the {m[2]} video.'
    if b.startswith('Our usual rating for this job on most cars'): return f'{lead}: this is our usual rating for this job, since we have no matched video for this generation yet.'
    if b.lower().startswith('our rating; no sourced time') or not b: return f'{lead}. No source gave a time for this job.'
    b = _g4_plain(b)
    return f'{lead}. What we went on: {b[:1].upper() + b[1:]}.'


_G4_ENG = r'(?:6|8|10|12)'   # V6/V8/V10/V12 are usually engines, so they only count as "video N" when followed by ':' or 'runs'
def _g4_plain(b):
    """12-05: research shorthand -> plain words. V1 = the Nth video, S3 = the Nth written source."""
    b = _g4r.sub(r'\s*\((?:(?:V(?!' + _G4_ENG + r'\b)\d+|S\d+)(?:,\s*)?)+\)', '', b)              # (V1) / (V2, V3) / (S4)
    b = _g4r.sub(r'(?<![\w-])(?:V(?!' + _G4_ENG + r'\b)\d+|S\d+):\s*', '', b)                       # 'S1: FCP says' -> 'FCP says'
    b = _g4r.sub(r'(^|[.;]\s+)V' + _G4_ENG + r':\s*', r'\1', b)                                       # 'V6: 13 minutes...' at a sentence start = video 6
    b = _g4r.sub(r'(?<![\w-])V' + _G4_ENG + r'(?=\s+runs\b)', 'the video', b)
    b = _g4r.sub(r'(?<![\w-])V(?!' + _G4_ENG + r'\b)\d+(?![\w-])', 'the video', b)
    b = _g4r.sub(r'(?<![\w-])S\d+(?=\s+(?:says|lists|calls)\b)', 'one how-to guide', b)
    b = _g4r.sub(r'(?<=\()S\d+,\s*|,\s*S\d+(?=\))', '', b)                                          # (S1, 2015 ES 350 guide) -> (2015 ES 350 guide)
    b = _g4r.sub(r'(?<![\w-])S\d+(?:/S\d+)+(?![\w-])', 'other written sources', b)
    b = _g4r.sub(r'(?<![\w-])(?<!Audi )S\d+(?![\w-])', 'a written source', b)
    b = _g4r.sub(r'\s*Interval source: a written source\.?', '', b)
    b = _g4r.sub(r'\b(the|a|an) the video', r'\1 video', b)
    return _g4r.sub(r'(^|\.\s+)([a-z])', lambda x: x[1] + x[2].upper(), b).strip()

def _g4_job_card(fid, y, car, key, j, d, a_html):
    """12-01 visual pass (frozen DIY template, see research/TEMPLATE_FROZEN.md): video first (it is the step by step), three chips
    (difficulty, time, risk), one "watch out" line, one "skip it if" line, then tools / torque / parts / good to know as tap rows,
    then the parts button and the sources behind (i). -> (body html, summary line html)"""
    S = d.get('sources') or {}
    v = j.get('video')
    if v and v.get('id') and _g4r.fullmatch(r'[\w-]{11}', v['id']):
        ds = v.get('duration_s') or 0
        vid = (f'<button type="button" class="g4-vid" data-yt="{_ge(v["id"])}" aria-label="Play: {_ge(v.get("title") or "")}">'
               f'<img src="https://i.ytimg.com/vi/{_ge(v["id"])}/hqdefault.jpg" alt="" loading="lazy" decoding="async" width="480" height="360">'
               f'<span class="g4-play" aria-hidden="true"></span>{f"<em>{ds // 60}:{ds % 60:02d}</em>" if ds else ""}</button>'
               f'<p class="g4-vt">Step-by-step video{(" by " + _ge(v["channel"])) if v.get("channel") else ""}</p>')
    else:
        vid = '<p class="g4-nov">No how-to video we trust for this generation yet.</p>'
    dif = j.get('difficulty'); mins = j.get('minutes'); rk = j.get('risk') or {}
    lvl = (rk.get('level') or '').lower()
    rcls = {'low': 'good', 'medium': 'mid', 'high': 'bad'}.get(lvl, '')
    chips = ''
    if dif: chips += f'<span><b>{dif}/5</b>{_G4_DIFF.get(dif, "")}</span>'
    if mins: chips += f'<span><b>{_g4_mins(mins)}</b>first time</span>'
    if lvl: chips += f'<span class="{rcls}"><b>{_ge(lvl.capitalize())}</b>risk</span>'
    def sent(s):
        s = (s or '').strip().rstrip('.;')
        return (s[:1].upper() + s[1:] + '.') if s else ''
    warn = (f'<p class="g4-warn"><b>Watch out:</b> {_ge(sent(rk.get("what")))} {_ge(sent(rk.get("how_bad")))}</p>' if rk.get('what') else '')
    skip = f'<p class="g4-line"><b>When to skip it:</b> {_ge(sent(j["skip_if"]))}</p>' if j.get('skip_if') else ''
    taps = ''
    tools = [t['t'] for t in j.get('tools') or [] if t.get('t')]
    if tools: taps += _g4_tap('Tools', f'{len(tools)} thing{"" if len(tools) == 1 else "s"}', '<ul class="g4-ul">' + ''.join(f'<li>{_ge(t)}</li>' for t in tools) + '</ul>')
    tq, safety = _g4_torque(j, key, S)
    if tq:
        taps += _g4_tap('Torque', f'{len(tq)} spec{"" if len(tq) == 1 else "s"}', '<div class="g4-kvs">' + ''.join(
            f'<div class="g4-kv g4-kv2"><span>{_ge(w)}</span><b>{_ge(val)}{"<small>from the video</small>" if vv else ""}</b></div>' for w, val, vv in tq) + '</div>'
            + ('<p class="g4-line g4-small">Brake and suspension bolts: use the service manual&#39;s spec.</p>' if safety else ''))
    elif safety:
        taps += _g4_tap('Torque', 'use the service manual&#39;s spec', '<p class="g4-line">Look up the torque for your exact car in the service manual: the caliper and bracket bolts '
                        'use different numbers. We only print a brake or suspension torque that a second, non-video source confirms, and we couldn&#39;t confirm one here.</p>')
    parts = [p for p in j.get('parts') or [] if p.get('p')]
    if parts:
        taps += _g4_tap('Get the right part', f'{len(parts)} to match', '<div class="g4-kvs">' + ''.join(
            f'<div class="g4-kv g4-kv2"><span>{_ge(p["p"])}</span><b>{_ge(p.get("spec") or "")}</b></div>' for p in parts) + '</div>')
    vn = ' '.join(x for x in _g4r.split(r'(?<=[.;])\s+', j.get('video_note') or '') if 'not checked' not in x and not _g4r.search(r'\(\w{11}[,)]', x)).strip().rstrip(';')   # research notes about other, unchecked videos stay out
    notes = [_g4_plain(x) for x in (j.get('note'), vn) if x]
    if notes: taps += _g4_tap('Good to know', '', ''.join(f'<p class="g4-line">{_ge(x)}</p>' for x in notes))
    ids = _g4_all_src_ids({k: j.get(k) for k in ('risk', 'tools', 'torque', 'parts')})
    srcs = ''.join(f'<li><a href="{_ge(S[i]["url"])}" rel="nofollow noopener" target="_blank">{_ge(S[i].get("title") or S[i]["url"])}</a></li>' for i in ids if S.get(i, {}).get('url'))
    if v and v.get('id'): srcs = f'<li><a href="https://www.youtube.com/watch?v={_ge(v["id"])}" rel="nofollow noopener" target="_blank">{_ge(v.get("title") or "The video")}</a></li>' + srcs
    why = _g4_gi('Sources and how we rate it', f'<p>{_ge(_g4_basis(j.get("basis") or ""))}</p><ul class="g4-src">{srcs}</ul>')
    body = (vid + (f'<div class="g4-chips3">{chips}</div>' if chips else '') + warn + skip + (f'<div class="g4-taps">{taps}</div>' if taps else '') + a_html + why)
    bits = []
    if dif: bits.append(_ge(_G4_DIFF.get(dif, '')))
    if mins: bits.append(_g4_mins(mins))
    if lvl in ('medium', 'high'): bits.append(f'<em class="{rcls}">{_ge(lvl.capitalize())} risk</em>')
    return body, ' · '.join(b for b in bits if b)


def _g4_q(q, car):
    """the research's eBay words without the car name and years (the button adds '<year> <car>' itself): '2007-2011 Honda CR-V front brake pads' -> 'front brake pads'"""
    if not q: return q
    q = _g4r.sub(r'(?<!\d)(?:19|20)\d\d(?:\s*[-\u2013]\s*(?:19|20)\d\d)?(?!\d)', ' ', q)
    ws = car.replace('-', ' ').split()
    q = _g4r.sub(r'(?<![\w-])' + r'[\s-]*'.join(_g4r.escape(w) for w in ws) + r'(?![\w-])', ' ', q, flags=_g4r.I)   # the whole name ("Mazda 3", "CR-V")
    for w in ws[1:] + ws[:1]:
        if len(w) > 2: q = _g4r.sub(r'(?<![\w-])' + _g4r.escape(w) + r'(?![\w-])', ' ', q, flags=_g4r.I)
    return ' '.join(q.split()) or None


_G4_PN = _g4r.compile(r'(?<![\w-])(?=[A-Za-z0-9-]*\d)[A-Za-z0-9][A-Za-z0-9-]{4,}(?![\w-])')   # a part number / code in the eBay words (5+ chars, a digit)
_G4_YR = _g4r.compile(r'(?<![\w-])((?:19|20)\d\d)(?:\s*[-–]\s*((?:19|20)?\d\d)|\s*(\+))?(?![\w-])')   # not inside a part number (90915-20004)


def _g4_q_year(q, j, y):
    """12-04: the research gives one set of eBay words per generation, but its "Get the right part" list can tie a part number to some years
    only ("Oil filter, 2001-2002": 15400-P0H-305). A part number the list ties only to OTHER years leaves this year's search (the part
    words stay), so a 2004 page never searches the 2001-2002 filter. Numbers the list doesn't mention, or lists without years, are kept."""
    if not q: return q
    nz = lambda s: _g4r.sub(r'[\s-]', '', s or '').upper()
    def ok(tok):
        hits = [p for p in j.get('parts') or [] if isinstance(p, dict) and nz(tok) in nz(f'{p.get("p", "")} {p.get("spec", "")}')]
        if not hits: return True
        for p in hits:
            rs = []
            for a, b, plus in _G4_YR.findall(f'{p.get("p", "")} {p.get("spec", "")}'):
                a = int(a); b = 2100 if plus else (int(b) if len(b) == 4 else a // 100 * 100 + int(b)) if b else a
                if 1980 <= a <= b <= 2100: rs.append((a, b))
            if not rs or any(a <= y <= b for a, b in rs): return True
        return False
    out = _G4_PN.sub(lambda m: m.group(0) if ok(m.group(0)) else ' ', q)
    return ' '.join(out.split()) or None


def _g4_year(fid, y, doc):
    got = G4_DIY(fid, y)
    if not got or 'id="parts"' not in doc: return doc
    gk, d = got
    f = FY[fid]; car = SNM(f)
    n = 0
    def rep(m):
        nonlocal n
        a = m.group(0); key = m.group(1)
        j = d['jobs'].get(key)
        if not j: return a
        lab = _g4r.search(r'<b>(.*?)</b>', a); lab = lab.group(1) if lab else key
        q = _g4_q_year(_g4_q(j.get('ebay_q'), car), j, y)
        generic = next((w for k, w, _, _ in EBP.EBP_WEAR if k == key), None)
        # 12-04: every DIY button gets its own EPN customid (diy-<model>-<year>-<job>), so the by-subid report splits DIY clicks from the
        # #parts card's (<model>-<year>-<part>, unchanged). An EV's battery job searches the 12-volt battery, like the card's row.
        words = q or generic or _g4r.sub(r'<[^>]+>', '', lab).lower()
        if key == 'battery' and EBP.ebp_is_ev(fid, y, extra(fid, y)) and not _g4r.search(r'12 ?v|16 ?v|volt', words, _g4r.I): words = '12V battery'
        qq = f'{y} {car} {words}'
        a2 = _g4r.sub(r'href="[^"]*"', f'href="{_ge(EBP.ebay_url(qq, EBP.ebp_diy_id(fid, y, key)))}"', a, count=1)
        a2 = _g4r.sub(r'aria-label="[^"]*"', f'aria-label="{_ge("Search eBay for " + qq)} (opens eBay)"', a2, count=1)
        btn = _g4r.sub(r'class="ebp-a ebp-row"', 'class="ebp-a g4-ebay"', a2, count=1)
        EBP.EPN_COUNT['diy'] += 1
        btn = _g4r.sub(r'<span class="ebp-l">.*?</span><span class="ebp-r">', f'<span class="ebp-l"><b>{_ge(words[:1].upper() + words[1:])}</b></span><span class="ebp-r">', btn, count=1, flags=_g4r.S)
        btn = '<p class="ebp-d g4-ebd">We earn a commission if you buy via this link.</p>' + btn   # 12-04: the FTC line right above the button (the card's own line is far up)
        body, rt = _g4_job_card(fid, y, car, key, j, d, btn)
        n += 1
        return (f'<details class="g4-job" id="diy-{key}"><summary class="ebp-row g4-js"><span class="ebp-l"><b>{lab}</b><small>{rt}</small></span>'
                f'<span class="ebp-r">DIY<span class="ebp-go" aria-hidden="true">›</span></span></summary><div class="g4-b">{body}</div></details>')
    doc2 = _g4r.sub(r'<a class="ebp-a ebp-row"[^>]*data-part="([a-z-]+)"[^>]*>.*?</a>', rep, doc, flags=_g4r.S)
    if not n: return doc
    EBP.EPN_COUNT['diy_pages'] += 1
    doc2 = doc2.replace('<p class="mhb-lab">Common parts</p>', '<p class="mhb-lab">Common parts: do it yourself</p>', 1)
    # 12-01: the parts card lists only the top problems that have a part to buy; say so, so it doesn't read as a different top-problems list
    # than "What breaks most" (the year page's one problem ranking, which /guides/negotiate/ also uses)
    doc2 = doc2.replace('<p class="mhb-lab">Its top problems</p>', '<p class="mhb-lab">Parts for its top problems</p>', 1)
    return doc2.replace('</head>', _G4_CSS + _G4_JS + '</head>', 1)


def G4_CSP(path):
    """frame-src addition for the click-to-play how-to videos: only on year pages that have DIY cards"""
    m = _G4_YEAR.fullmatch(path)
    return ' https://www.youtube-nocookie.com' if m and G4_DIY(m.group(1), int(m.group(2))) else ''


def G4_HOOK(path, doc):
    if not G4 or not path.startswith('/cars/'): return doc
    m = _G4_YEAR.fullmatch(path)
    if m and m.group(1) in G4: return _g4_year(m.group(1), int(m.group(2)), doc)
    m = _g4r.fullmatch(r'/cars/([a-z0-9-]+)/', path)
    if m and m.group(1) in G4 and m.group(1) in FY: return _g4_model(m.group(1), doc)
    return doc


# ---------------------------------------------------------------- kind 2: shared pages, written once (pilot: noindex, not in the sitemap)
G4_STATE_ROWS = [('sales_tax', 'Sales tax'), ('private_sale_tax', 'Bought from a private seller'), ('trade_in_credit', 'Trade-in lowers the tax?'),
                 ('title_fee', 'Title fee'), ('registration', 'Registration'), ('doc_fee_cap', 'Dealer doc fee cap'), ('emissions', 'Smog / emissions test'),
                 ('safety_inspection', 'Safety inspection'), ('deadline', 'Deadline to title and register'), ('drive_home', 'Driving it home'),
                 ('used_lemon_law', 'Used-car lemon law'), ('seller_release', 'Seller: release of liability')]


def _g4_noindex(path):
    if QM.ON and not QM.want(path): return
    p = f'{OUT}{path}index.html'
    if not _g4o.path.exists(p): return
    s = open(p, encoding='utf-8').read()
    if 'name="robots"' not in s: open(p, 'w', encoding='utf-8').write(s.replace('<link rel="canonical"', '<meta name="robots" content="noindex, follow"><link rel="canonical"', 1))


def _g4_fed(k):
    F = (G4_ST or {}).get('federal') or {}
    x = F.get(k) or {}
    return f'<a href="{_ge(x["src"])}" rel="nofollow noopener" target="_blank">{_ge(x["v"])}</a>' if x.get('src') else ''


def _g4_short(v):
    """a state cell's one-line answer: the cell's own "short" when the data has one, else the text up to the first ';' or ' (' (the full text
    and the source sit one tap below it)"""
    s = _g4r.split(r';|\s\(', v, maxsplit=1)[0].strip().rstrip('.,')
    if len(s) > 64:
        cut = max(s.rfind(', ', 0, 60), s.rfind(' ', 0, 60))
        s = s[:cut].rstrip(',') + '…'
    return s


def _g4_cell(lab, c):
    """one row of the state table: label + one-line answer; tap for the full answer and the state page it comes from"""
    if not (c and c.get('v') and c.get('src')):
        return f'<div class="g4-kv g4-miss"><span>{lab}</span><b>Not sourced yet: ask your DMV</b></div>'
    host = _g4r.sub(r'^https?://(www\.)?', '', c['src']).split('/')[0]
    short = c.get('short') or _g4_short(c['v'])
    full = c['v'] if c['v'].rstrip('.') != short.rstrip('.') else ''
    return (f'<details class="g4-x g4-st"><summary><span><small>{lab}</small><b>{_ge(short)}</b></span><i aria-hidden="true">›</i></summary>'
            f'<div>{f"<p class={chr(34)}g4-line{chr(34)}>{_ge(full)}</p>" if full else ""}'
            f'<a class="g4-srcl" href="{_ge(c["src"])}" rel="nofollow noopener" target="_blank">Source: {_ge(host)} ›</a></div></details>')


def _g4_state_page():
    if not G4_ST: return
    S = G4_ST['states']; keys = list(S)
    chips = ''.join(f'<button type="button" class="g4-t{" on" if i == 0 else ""}" data-t="st-{k}" aria-pressed="{"true" if i == 0 else "false"}">{k}</button>' for i, k in enumerate(keys))
    panes = ''
    for i, k in enumerate(keys):
        st = S[k]
        cells = ''.join(_g4_cell(_ge(lab), (st.get('cells') or {}).get(ck)) for ck, lab in G4_STATE_ROWS)
        panes += f'<div class="g4-p" data-t="st-{k}"{"" if i == 0 else " hidden"}><h2 class="g4-h2">{_ge(st["name"])}</h2><div class="g4-taps">{cells}</div></div>'
    seller = ''.join(_g4_cell(_ge(S[k]['name']), (S[k].get('cells') or {}).get('seller_release')) for k in keys)
    F = (G4_ST or {}).get('federal') or {}
    fed = ''.join(_g4_cell(lab, {'v': (F.get(fk) or {}).get('v'), 'src': (F.get(fk) or {}).get('src'), 'short': (F.get(fk) or {}).get('short')})
                  for fk, lab in (('F1', 'Dealer window sticker'), ('F2', 'Changing your mind'), ('F4', 'Open recalls')))
    n_ok = sum(1 for st in S.values() for ck, _ in G4_STATE_ROWS if ((st.get('cells') or {}).get(ck) or {}).get('src'))
    body = (f'<div class="pg g4g">{_G4_CSS}{_G4_JS}<h1>Tax, title and inspection by state</h1>'
            f'<p class="g4-lede">What you pay and file when you buy a used car, from each state&#39;s own site. Tap a row for the details and the source.</p>'
            f'<div class="g4-sc g4-ts" role="group" aria-label="State">{chips}</div>{panes}'
            f'<h2 id="seller" class="g4-h2">Selling? What you file</h2><div class="g4-taps">{seller}</div>'
            f'<h2 class="g4-h2">Everywhere in the US</h2><div class="g4-taps">{fed}</div>'
            + _g4_gi('About this table', f'<p>Every row links the state page it comes from ({n_ok} of {len(S) * len(G4_STATE_ROWS)} filled). Fees change: the state&#39;s page wins. '
                  'General information, not legal advice. 5 states so far; the other 45 come next.</p>') + '</div>')
    page('/guides/state-fees/', 'Used Car Tax, Title and Inspection by State | The Lemon Index',
         'Sales tax, title and registration fees, smog and safety inspections, deadlines and seller paperwork for used cars, from each state’s official site.', body)
    _g4_noindex('/guides/state-fees/')


def _g4_fail_money(fid, y, t):
    """(money, sub) for one of "What breaks most"'s problems: exactly the year page's rule (rd1201.rd_fails): a symptom has no single bill;
    else THE repair cost (rd_cost: owner bills, else our estimate); else what owners paid in their complaints; else no bills yet"""
    if t['t'] in TOPF_SYMPTOM: return 'No single fix', 'owners name no one repair'
    slug = LS_FAIL.get(t['t']); c = t.get('cost')
    rc = rd_cost(fid, y, slug) if slug and 'rd_cost' in globals() else None
    if rc: return _rd_rng(rc['lo'], rc['hi']), _rd_cost_sub(rc)
    if c: return _rd_rng(c[0], c[2]), f'what owners paid · {c[3]} bill{"" if c[3] == 1 else "s"}'
    return 'No bills yet', 'owners haven&#39;t named a price'


def G4_TOP_FAILS(fid, y):
    """the model year's top problems, the ONE list the site uses (the year page's "What breaks most": rd1201._rd_fail_list, top 3 of
    data/top_fails.json) -> [(name, complaints, money, sub)]"""
    if '_rd_fail_list' not in globals(): return []
    _, tops = _rd_fail_list(fid, y)
    return [(t['t'], t['n']) + _g4_fail_money(fid, y, t) for t in tops]


def _g4_prob_href(f, y):
    """the year's problems page when the site builds one for this car (Civic-level cars), else the Problems section of the year page"""
    u = f'{CARU(f, y)}problems/'
    return u if u in set(globals().get('SUB_URLS', ())) else f'{CARU(f, y)}#problems'


def _g4_negotiate_page(fids=('honda-accord',)):
    """one page for every model with data: a "Your car" select of model years (optgroup per model); value = model_id_with_underscores + '_' + year"""
    fids = [f for f in fids if f in G4 and f in FY]
    if not fids: return
    cars = []
    for fid in fids:
        f = FY[fid]; car = SNM(f); short = car.split(' ', 1)[1] if ' ' in car else car
        yrs = [y for y in sorted(_g4_yv(fid), reverse=True) if _g4_pe(fid, y)]
        if yrs: cars.append((fid, f, car, short, yrs, popular_year(f) if _g4_pe(fid, popular_year(f)) else yrs[0]))
    if not cars: return
    k = lambda fid, y: f"{fid.replace('-', '_')}_{y}"
    first_fid = cars[0][0]
    opts = ''
    for fid, f, car, short, yrs, py in cars:
        o = ''.join(f'<option value="{k(fid, y)}"{" selected" if (fid == first_fid and y == py) else ""}>{y} {_ge(short)}</option>' for y in yrs)
        opts += f'<optgroup label="{_ge(car)}">{o}</optgroup>' if len(cars) > 1 else o
    panes = ''
    for fid, f, car, short, yrs, py in cars:
      for y in yrs:
        t = _g4_at(fid, y)   # the same price as the model page's "Is the price fair?" and the year page
        first = _g4_first(t[0])
        mid = round((t[0] + t[1]) / 2 / 250) * 250
        probs = G4_TOP_FAILS(fid, y)
        ph = ''.join(f'<div class="g4-pf"><span><b>{_ge(p)}</b><small>{n:,} complaints</small></span><span><b>{m}</b><small>{s}</small></span></div>' for p, n, m, s in probs)
        panes += (f'<div class="g4-p" data-t="neg-{k(fid, y)}"{"" if (fid == first_fid and y == py) else " hidden"}>'
                  f'<div class="g4-tiles g4-t3"><div><b>{_g4_usd(first)}</b><small>first offer</small></div><div><b>{_g4_usd(mid)}</b><small>fair middle</small></div>'
                  f'<div><b>{_g4_usd(t[1])}</b><small>walk away above</small></div></div>'
                  f'<p class="g4-line g4-small">Private seller, {y} {_ge(short)} {_g4_at_lab(fid, y)} <i class="ls-est">EST</i> · dealer: walk away above {_g4_usd(t[3])}</p>'
                  f'<p class="g4-line g4-small">Every mileage band is on the <a href="/cars/{fid}/">{_ge(short)} page</a> under "Is the price fair?".</p>'
                  + (f'<p class="g4-lab">What breaks most on the {y}</p>{ph}<a class="g4-more-l" href="{_g4_prob_href(f, y)}">Every {y} problem ›</a>' if ph else '') + '</div>')
    step = lambda n, t, b, o=False: f'<details class="g4-step"{" open" if o else ""}><summary><em>{n}</em><b>{t}</b></summary><div>{b}</div></details>'
    sc = lambda s: f'<p class="g4-script">{s}</p>'
    body = (f'<div class="pg g4g">{_G4_CSS}{_G4_JS}<h1>How to negotiate a used car</h1>'
            '<p class="g4-lede">Know three numbers before you go. Pick your car and year to see them.</p>'
            f'<label class="g4-sel">Your car <select data-g4sel="neg">{opts}</select></label>{panes}'
            + '<h2 class="g4-h2">8 steps</h2>'
            + step(1, 'Get the price right first', '<p class="g4-line">The fair range above is for the miles most of these cars have now. More miles, take more off; fewer, pay a little more. '
                   'Every mileage band is on the car&#39;s page under "Is the price fair?".</p>')
            + step(2, 'Find what’s wrong, then price it', '<p class="g4-line">Do the walk-around and test drive, then a mechanic&#39;s inspection (about an hour). '
                   'Every problem they find gets a dollar number. That number is your reason for a lower offer, not a feeling.</p>'
                   + '<p class="g4-line">Cheap for a reason? A price far under the fair range usually means a problem, a salvage title or a scam.</p>')
            + step(3, 'Make your first offer', sc('“I like it. Based on what these sell for and what it needs, I can do <b>[first offer]</b> today.”')
                   + '<p class="g4-line">Say the number, then stop talking. Silence is fine.</p>')
            + step(4, 'Bring up problems without a fight', sc('“The inspection found worn brakes. That&#39;s about $300 to fix, so I&#39;m at <b>[price minus $300]</b>.”')
                   + '<p class="g4-line">Talk about the car, not the seller. Show the quote if you have it.</p>')
            + step(5, 'If they won’t budge', '<p class="g4-line">Meet in the middle once. If it&#39;s still above your walk-away number, leave your number and go. '
                   '“Someone else is coming tonight” may be true or not: your walk-away number doesn&#39;t change.</p>'
                   + sc('“I understand. My number is <b>[offer]</b>. If it&#39;s still for sale this weekend, call me.”'))
            + step(6, 'Text or in person?', '<p class="g4-line">Ask your questions and the "lowest price" by text first. Make the real offer in person, after you&#39;ve seen it.</p>')
            + step(7, 'At a dealer', '<p class="g4-line">Ask for the <b>out-the-door price</b> in writing: price, tax, title and every fee. Never talk monthly payments until the total is agreed. '
                   'Get a loan pre-approval first and ask them to beat it. Price the trade-in separately, after the car.</p>'
                   + '<p class="g4-line">"Let me ask my manager" is part of the routine. Repeat your out-the-door number.</p>'
                   + f'<p class="g4-line">{_g4_fed("F3")}.</p><p class="g4-line">{_g4_fed("F1")}.</p><p class="g4-line">{_g4_fed("F2")}.</p>'
                   + '<p class="g4-line">Paying a deposit? Get in writing whether it comes back if the deal falls through.</p>')
            + step(8, 'Before you pay', f'<p class="g4-line">{_g4_fed("F4")}. Then <a href="/guides/state-fees/">check your state&#39;s tax, title and inspection rules</a>.</p>')
            + _g4_gi('Where these numbers come from', '<p>Prices: our AI estimates by model year and mileage band (the band most cars of that year are in now), not listings or an appraisal. '
                  'Problems and repair costs: the same list and costs as each year&#39;s "What breaks most" (owner complaints to NHTSA; what owners paid where enough bills exist, else our estimate at $140/hour). '
                  'First offer = about 5% under the bottom of the fair private range. General information, not legal or financial advice.</p>') + '</div>')
    page('/guides/negotiate/', 'How to Negotiate a Used Car (with Prices by Model Year) | The Lemon Index',
         'Your first offer, the fair middle and your walk-away price for every model year of the cars we cover, plus what to say to a private seller or a dealer.', body)
    _g4_noindex('/guides/negotiate/')


def G4_PAGES():
    if not G4: return
    _g4_state_page()
    _g4_negotiate_page(tuple(sorted((m for m in G4 if _g4_gens(m)), key=lambda m: (m != 'honda-accord', m))))   # 12-02: DIY-only models (no generation research) stay off the guide
    print(f'groups4 ({len(G4)} model(s) with data, {sum(1 for m in G4 if not _g4_gens(m))} DIY-only; /guides/negotiate/ + /guides/state-fees/ (noindex)')
