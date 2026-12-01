# 12-01 eBay Partner Network, phase 1 (Elijah: EPN approved 12-01, "live today"): EPN-tagged eBay search links for parts on every car
# year page, and one "Shop parts on eBay" entry on the model page that leads to them. No eBay API yet, so NO prices, NO listings, NO part
# numbers and NO fitment claims: every link is only an eBay search for "<year> <Make> <Model> <part>" in eBay Motors' car & truck parts.
# Imported by build.py (import ebay_parts as EBP); its PARTS_HOOK runs last in page(), after HUB_HOOK, so it never moves a page's date.
#
#   THE CAMPAIGN ID LIVES HERE: EPN_CAMPID below = the 10-digit campaign id from partner.ebay.com (Campaigns; Elijah sent it 12-01). It isn't a
#   secret (it shows in every link). If it's ever not a real 10-digit number the build writes NO parts links at all (the hook leaves every page as it is and the build
#   says "EPN parts: OFF"), so untracked links can't ship by mistake. LEMON_EPN_PREVIEW=1 builds the blocks with the placeholder for
#   screenshots only; never ship a preview build (the deploy queue's runner builds without it).
#
# Link = eBay's documented EPN tracking parameters (developer.ebay.com/api-docs/buy/static/ref-epn-link.html, checked 12-01):
#   mkcid=1 (EPN) · mkrid=711-53200-19255-0 (eBay US rotation id) · siteid=0 (eBay US) · campid · customid · toolid=10001 (default) · mkevt=1 (click)
#   customid = <model slug>-<year>-<part key> (EPN allows up to 256 characters), so EPN reports show which page and part earned.
#   _sacat=6030 = eBay Motors > Parts & Accessories > Car & Truck Parts & Accessories.
# Clicks also go to GA4 as 'ebay_click' (assets/ebparts.js), like support.js's 'donate_click'.
import html as _ebh, os as _ebos, re as _ebre, urllib.parse as _ebu

EPN_CAMPID = '5339264853'   # <- the 10-digit EPN campaign id (Elijah, 12-01, from partner.ebay.com)
EPN_LIVE = bool(_ebre.fullmatch(r'\d{10}', EPN_CAMPID or ''))
EPN_PREVIEW = _ebos.environ.get('LEMON_EPN_PREVIEW') == '1' and not EPN_LIVE
EPN_ON = EPN_LIVE or EPN_PREVIEW
EPN_COUNT = {'year': 0, 'model': 0, 'skipped': 0}
EBP_V = '2'
_EBE = lambda s: _ebh.escape(str(s), quote=True)

# common wear parts: (key, eBay search words, button label). ev=False: not on a battery-electric car (no engine).
EBP_WEAR = [
    ('engine-air-filter', 'engine air filter', 'Engine air filter', False),
    ('cabin-air-filter', 'cabin air filter', 'Cabin air filter', True),
    ('wiper-blades', 'wiper blades', 'Wiper blades', True),
    ('battery', 'battery', 'Battery', True),   # an EV's is the 12-volt battery: see _ebp_wear
    ('brake-pads', 'brake pads', 'Brake pads', True),
    ('spark-plugs', 'spark plugs', 'Spark plugs', False),
    ('headlight-bulbs', 'headlight bulb', 'Headlight bulbs', False),   # the EVs we cover use sealed LED / HID units, not bulbs
    ('oil-filter', 'oil filter', 'Oil filter', False),
]
# data/top_fails.json failure -> one part (key, eBay search words, button label, fits an EV). Only where the failure IS one part.
# Left out on purpose (symptoms, several parts, or safety parts): Engine stalling, Rust / frame corrosion, Throttle body / loss of power,
# Engine failure, Transmission failure, Rough or hard shifting, Coolant leak / overheating, Oil consumption, Oil leak, Oil in the fuel,
# A/C blowing warm air, Phantom braking, Sunroof leak or shatter, Infotainment screen / radio, Struts / shocks (two different parts),
# Hybrid battery / inverter (two parts, high voltage), Airbag light / sensor and Seat belt (safety parts), Battery drain (the battery is
# already a wear part).
EBP_FAIL = {
    'Headlights': ('headlight-assembly', 'headlight assembly', 'Headlight assembly', True),
    'Alternator': ('alternator', 'alternator', 'Alternator', False),
    'Starter': ('starter', 'starter', 'Starter', False),
    'Water pump': ('water-pump', 'water pump', 'Water pump', False),
    'Power window regulator': ('window-regulator', 'window regulator', 'Window regulator', True),
    'A/C compressor': ('ac-compressor', 'AC compressor', 'A/C compressor', True),
    'A/C condenser': ('ac-condenser', 'AC condenser', 'A/C condenser', True),
    'Ignition coils / misfire': ('ignition-coil', 'ignition coil', 'Ignition coil', False),
    'Fuel pump': ('fuel-pump', 'fuel pump', 'Fuel pump', False),
    'Timing chain': ('timing-chain', 'timing chain kit', 'Timing chain kit', False),
    'Turbocharger': ('turbocharger', 'turbocharger', 'Turbocharger', False),
    'Catalytic converter': ('catalytic-converter', 'catalytic converter', 'Catalytic converter', False),
    'Head gasket': ('head-gasket', 'head gasket set', 'Head gasket set', False),
    'Torque converter': ('torque-converter', 'torque converter', 'Torque converter', False),
    'Steering rack / power steering': ('steering-rack', 'steering rack', 'Steering rack', True),
    'Ball joint / control arm': ('control-arm', 'control arm', 'Control arm', True),
    'Wheel bearing': ('wheel-bearing', 'wheel bearing', 'Wheel bearing', True),
    'Door lock actuator': ('door-lock-actuator', 'door lock actuator', 'Door lock actuator', True),
    'Backup camera': ('backup-camera', 'backup camera', 'Backup camera', True),
    'Brakes: ABS module / pump': ('abs-module', 'ABS module', 'ABS module', True),
    'Brake booster / hard pedal': ('brake-booster', 'brake booster', 'Brake booster', True),
}
EBP_EV_IDS = {'tesla-model-s', 'tesla-model-3', 'tesla-model-x', 'tesla-model-y', 'nissan-leaf', 'chevrolet-bolt', 'chevy-bolt'}   # battery-electric only


def ebay_url(q, customid):
    """an EPN-tagged eBay US search in Car & Truck Parts & Accessories; refuses to make one without a real campaign id"""
    if not EPN_ON: raise RuntimeError('EPN_CAMPID is not set: no eBay links (see ebay_parts.py)')
    p = [('_nkw', q), ('_sacat', '6030'), ('mkcid', '1'), ('mkrid', '711-53200-19255-0'), ('siteid', '0'), ('campid', EPN_CAMPID),
         ('customid', customid), ('toolid', '10001'), ('mkevt', '1')]
    return 'https://www.ebay.com/sch/i.html?' + _ebu.urlencode(p, quote_via=_ebu.quote)


def ebp_is_ev(fid, y, x):
    """battery-electric for this model year: a known EV model, or EPA lists only electric versions (ev flag and no engine)"""
    m = (x or {}).get('mpg') or {}
    return fid in EBP_EV_IDS or bool(m.get('ev') and not m.get('engines'))


def ebp_parts(fid, y, x, tops):
    """[(group, [(key, words, label, n)])] for one model year; n = owner complaints naming that failure (problem parts only).
    tops = data/top_fails.json's 'top' list for it."""
    ev = ebp_is_ev(fid, y, x)
    wear = [(k, ('12V battery' if ev and k == 'battery' else w), ('12-volt battery' if ev and k == 'battery' else lab), None) for k, w, lab, okev in EBP_WEAR if okev or not ev]
    fail, seen = [], set()
    for t in tops or []:
        p = EBP_FAIL.get(t.get('t'))
        if not p or p[0] in seen or (ev and not p[3]): continue
        seen.add(p[0]); fail.append(p[:3] + (t.get('n'),))
    return [g for g in (('Common parts', wear), ('For its top problems', fail[:4])) if g[1]]


# 12-01 r2 (Elijah: "try a few more styles ... more pleasing to the eyes and easier to use"): the same links, disclosure and data in 5 looks.
# THE ONE SWITCH: EBP_STYLE. 'grid' = r1 (2/4-column gray buttons) · 'A' = settings-style list · 'B' = grouped by job · 'C' = one row of
# chips, top problems first · 'D' = big tiles with a short why. Mock-ups: 3 Lemon Index/mockups/ebay-parts-1201/style-*.png
EBP_STYLE = 'A'
EBP_STYLES = ('grid', 'A', 'B', 'C', 'D')
# style B: wear parts grouped by job, with a plain "when" line (no mileage numbers: intervals differ by car, so none are claimed)
EBP_JOBS = [('Filters', 'Usually changed with the oil', ('oil-filter', 'engine-air-filter', 'cabin-air-filter')),
            ('Brakes', 'When they squeal, grind or feel soft', ('brake-pads',)),
            ('Wipers', 'When they streak or chatter', ('wiper-blades',)),
            ('Battery & lights', 'Slow to start, or a bulb is out', ('battery', 'headlight-bulbs')),
            ('Ignition', 'Rough idle or a misfire', ('spark-plugs',))]
EBP_SHORT = {'oil-filter': 'Oil', 'engine-air-filter': 'Engine air', 'cabin-air-filter': 'Cabin air', 'brake-pads': 'Pads', 'wiper-blades': 'Blades',
             'battery': 'Battery', 'headlight-bulbs': 'Headlight bulbs', 'spark-plugs': 'Spark plugs'}
_EBP_GO = '<span class="ebp-go" aria-hidden="true">›</span>'


def ebp_block(fid, y, car, short, x, tops, style=None):
    """the year page's hub card (#parts). car = "Honda Civic" (the name people search), short = "Civic". style: one of EBP_STYLES."""
    style = style or EBP_STYLE
    groups = ebp_parts(fid, y, x, tops)
    if not groups: return ''
    G = dict(groups); wear = G.get('Common parts') or []; fail = G.get('For its top problems') or []
    def a(k, w, inner, cls):
        q = f'{y} {car} {w}'
        return (f'<a class="{cls}" href="{_EBE(ebay_url(q, f"{fid}-{y}-{k}"))}" rel="sponsored nofollow noopener" target="_blank" '
                f'data-part="{_EBE(k)}" aria-label="{_EBE("Search eBay for " + q)} (opens eBay)">{inner}</a>')
    cn = lambda n: f'{n:,} owner complaint{"" if n == 1 else "s"}' if n else 'Top owner problem'
    if style == 'A':   # one column, a settings-style list: the part on the left, "Search eBay ›" on the right
        row = lambda k, w, lab, n: a(k, w, f'<span class="ebp-l"><b>{_EBE(lab)}</b>' + (f'<small>{cn(n)}</small>' if n else '') + f'</span><span class="ebp-r">Search eBay{_EBP_GO}</span>', 'ebp-a ebp-row')
        body = ''.join(f'<p class="mhb-lab">{g}</p><div class="ebp-list">{"".join(row(*p) for p in ps)}</div>' for g, ps in (('Its top problems', fail), ('Common parts', wear)) if ps)
    elif style == 'B':   # grouped by job, a short "when" line, small pills
        by = {p[0]: p for p in wear}
        jobs = [(t, when, [by[k] for k in ks if k in by]) for t, when, ks in EBP_JOBS]
        if fail: jobs.insert(0, ('Its top problems', f'What {y} {short} owners report most', fail))
        pill = lambda k, w, lab, n: a(k, w, f'{_EBE(EBP_SHORT.get(k, lab))}{_EBP_GO}', 'ebp-a ebp-pill')
        body = '<div class="ebp-jobs">' + ''.join(f'<div class="ebp-job{" ebp-hot" if t == "Its top problems" else ""}"><p class="ebp-jt"><b>{_EBE(t)}</b><small>{_EBE(when)}</small></p>'
                                                f'<div class="ebp-pills">{"".join(pill(*p) for p in ps)}</div></div>' for t, when, ps in jobs if ps) + '</div>'
    elif style == 'C':   # one row of chips (scrolls sideways on a phone), the top problems first and marked
        chip = lambda k, w, lab, n, hot: a(k, w, _EBE(lab), 'ebp-a ebp-chip' + (' ebp-hot' if hot else ''))
        body = ('<div class="ebp-scroll"><div class="ebp-chips">' + ''.join(chip(*p, True) for p in fail) + ''.join(chip(*p, False) for p in wear) + '</div></div>'
                + (f'<p class="ebp-key"><i aria-hidden="true"></i>Top owner problems on the {y} {_EBE(short)}</p>' if fail else ''))
    elif style == 'D':   # big tiles, each with a one-line why
        tile = lambda k, w, lab, n: a(k, w, f'<b>{_EBE(lab)}</b>' + (f'<small>{cn(n)}</small>' if n else '') + f'<span class="ebp-r">Search eBay{_EBP_GO}</span>',
                                      'ebp-a ebp-tile' + (' ebp-hot' if n else ' ebp-sm'))   # only the problem parts carry a why; common parts stay compact
        body = ''.join(f'<p class="mhb-lab">{g}</p><div class="ebp-tiles">{"".join(tile(*p) for p in ps)}</div>'
                       for g, ps in (('Its top problems', fail), ('Common parts', wear)) if ps)
    else:   # 'grid' (r1): rows of equal gray buttons
        btn = lambda k, w, lab, n: a(k, w, f'<span>{_EBE(lab)}</span><span class="ebp-x" aria-hidden="true">↗</span>', 'ebp-a')
        body = ''.join(f'<p class="mhb-lab">{g}</p><div class="ebp-g">{"".join(btn(*p) for p in ps)}</div>' for g, ps in groups)
    sub = 'Search eBay: ' + (', '.join(p[2] for p in fail[:2]).lower().replace('a/c', 'A/C').replace('abs', 'ABS') if fail else 'filters, brake pads, battery')
    return (f'<section class="mhb-i" id="parts"><div class="cpl"><details class="mhx"><summary class="mhc"><span class="mhc-t"><b class="mhc-h">Parts for your {y} <span style="white-space:nowrap">{_EBE(short)}</span></b>'
            f'<small>{_EBE(sub)}</small></span><span class="mhc-p mhc-ic"><img src="/assets/icons/search.webp" alt="" loading="lazy" decoding="async"></span></summary>'
            f'<div class="cpl-b ebp ebp-s{style}"><link rel="stylesheet" href="/assets/ebparts.css?v={EBP_V}"><script src="/assets/ebparts.js?v={EBP_V}" defer></script>'
            f'<p class="ebp-d">We earn a commission if you buy through these eBay links.</p>{body}'
            f'<p class="mhb-cap ebp-n">eBay search results, not checked for fit. Match the part to your trim and engine before you buy.</p></div></details></div></section>')


def _ebp_end(doc, k, tag):
    """index just past the element that opens at k (balanced <tag> ... </tag>)"""
    depth = 0
    for m in _ebre.finditer(rf'<{tag}\b|</{tag}>', doc[k:]):
        depth += 1 if m.group(0) != f'</{tag}>' else -1
        if depth == 0: return k + m.end()
    return -1


_EBP_YEAR = _ebre.compile(r'/cars/([a-z0-9-]+)/(\d{4})/')
_EBP_MODEL = _ebre.compile(r'/cars/([a-z0-9-]+)/')


def ebp_year_hook(path, doc, info):
    """info(fid, y) -> (car, short, extra, tops) or None. The card goes right after the hub's "Repairs & costs" card."""
    m = _EBP_YEAR.fullmatch(path)
    if not m or 'id="parts"' in doc: return doc
    fid, y = m.group(1), int(m.group(2))
    d = info(fid, y)
    g = doc.find('<div class="mhb-g">')
    if not d or g < 0: EPN_COUNT['skipped'] += 1; return doc
    blk = ebp_block(fid, y, *d)
    if not blk: EPN_COUNT['skipped'] += 1; return doc
    r = _ebre.search(r'<(div|section) class="mhb-i[^"]*" id="p-repairs">', doc)   # a link card (div) or an open-in-place card (section)
    at = _ebp_end(doc, r.start(), r.group(1)) if r else -1
    if at < 0: at = _ebp_end(doc, g, 'div') - len('</div>')   # no repairs card: last card in the grid
    EPN_COUNT['year'] += 1
    return doc[:at] + blk + doc[at:]


def ebp_model_hook(path, doc):
    """model page: a small "Shop parts on eBay" year picker at the end of the "Problems & repairs" card, each year -> its #parts card"""
    m = _EBP_MODEL.fullmatch(path)
    if not m or 'ebp-m"' in doc: return doc
    fid = m.group(1)
    r = _ebre.search(r'<section class="mhb-i[^"]*" id="(?:mhb-problems|p-problems)">', doc)   # the model hub's "Problems & repairs" card
    if not r: return doc
    d = doc.find('<details class="mhx">', r.start())
    if d < 0 or d > _ebp_end(doc, r.start(), 'section'): return doc
    e = _ebp_end(doc, d, 'details') if d >= 0 else -1
    if e < 0: return doc
    ys = sorted({int(y) for y in _ebre.findall(rf'href="/cars/{_ebre.escape(fid)}/(\d{{4}})/"', doc)}, reverse=True)
    if not ys: return doc
    row = (f'<div class="cpl-b ebp-m"><link rel="stylesheet" href="/assets/ebparts.css?v={EBP_V}"><p class="mhb-lab">Shop parts on eBay: pick your year</p><div class="ebp-y">'
           + ''.join(f'<a href="/cars/{fid}/{y}/#parts">{y}</a>' for y in ys) + '</div></div>')
    EPN_COUNT['model'] += 1
    i = e - len('</details>')
    return doc[:i] + row + doc[i:]


def PARTS_HOOK_MAKE(info, known):
    """build.py: PARTS_HOOK = PARTS_HOOK_MAKE(info, known). known(fid) = a model with year pages. Off (pages unchanged) until EPN_CAMPID is set."""
    def hook(path, doc):
        if not EPN_ON or not path.startswith('/cars/'): return doc
        if _EBP_YEAR.fullmatch(path): return ebp_year_hook(path, doc, info)
        m = _EBP_MODEL.fullmatch(path)
        if m and known(m.group(1)): return ebp_model_hook(path, doc)
        return doc
    return hook


def ebp_report():
    if EPN_LIVE: return f'EPN parts: ON (campid {EPN_CAMPID}): {EPN_COUNT["year"]} year pages, {EPN_COUNT["model"]} model pages, {EPN_COUNT["skipped"]} year pages without the hub skipped'
    if EPN_PREVIEW: return f'EPN parts: PREVIEW with the PLACEHOLDER campid (DO NOT SHIP this build): {EPN_COUNT["year"]} year pages, {EPN_COUNT["model"]} model pages'
    return 'EPN parts: OFF (EPN_CAMPID in ebay_parts.py is still the placeholder, so no eBay links were written)'
