# 12-03 MOCKUP (not shipped): "What owners say" from YouTube owner comments (data/owner_boxes.json, data_owner_boxes.py).
# exec'd by build.py; OWN_HOOK(path, doc) runs in page() AFTER the date hash (like LCK_HOOK), so it never redates a page.
#   Year pages (/cars/<id>/<year>/): the box opens the existing "What owners say" card (#mhb-owners), above the YouTube rank and reader
#     opinions, and the card's one line becomes the key number ("71% say they're happy").
#     Tiers (Elijah 12-03): 50+ verdicts = full box with % · 30-49 = the box with counts, no % · under 30 = the generation's box
#     (every year of that generation added up, same 50 / 30 rules), else nothing.
#   Model pages (/cars/<id>/): an "Owners" tab in the "Every year." chart's toggle (next to "Every <car> year" / "Engines"): one row per
#     year, % happy as a bar, tap a year for its box. A page without the toggle gets one.
#   A model with no data in owner_boxes.json is left exactly as it was.
# Labels always say "people who say they own one" (not verified); no usernames anywhere; quotes are word for word (checked upstream).
# Styles: assets/owners.css (linked from the box, so no page head changes); assets/owners.js swaps the chart's "Lower is better" line.
import html as _ownh, json as _ownj, re as _ownre

OWN_V = '1203e'
OWN_ON = True
_OWN = _ownj.load(open('data/owner_boxes.json', encoding='utf-8')) if os.path.exists('data/owner_boxes.json') else {}
_OWN_YEAR = _ownre.compile(r'^/cars/([a-z0-9-]+)/(\d{4})/$')
_OWN_MODEL = _ownre.compile(r'^/cars/([a-z0-9-]+)/$')
_OE = lambda s: _ownh.escape(str(s), quote=True)
_OWN_CSS = f'<link rel="stylesheet" href="/assets/owners.css?v={OWN_V}">'
_OWN_JS = f'<script src="/assets/owners.js?v={OWN_V}" defer></script>'
_OWN_I = '<svg aria-hidden="true" focusable="false" width="16" height="16"><use href="/assets/ic.svg?v=1#info"></use></svg>'

_OWN_PROB = {'electrical faults': 'Electrical faults', 'engine trouble': 'Engine trouble', 'screen / CarPlay glitches': 'Screen or CarPlay glitches',
             'automatic transmission': 'Automatic transmission', 'fuel system / mpg': 'Fuel system or poor mpg', 'interior parts': 'Interior parts breaking',
             'oil burning or leaks': 'Burns or leaks oil', 'overheating / coolant': 'Overheating or coolant', 'uncomfortable seats': 'Uncomfortable seats',
             'timing chain/belt': 'Timing chain or belt', 'oil dilution': 'Gas in the oil', 'recall': 'Recall repairs', 'hybrid system': 'Hybrid system'}
_OWN_GOOD = {'reliable': 'Reliable', 'fun': 'Fun to drive', 'looks': 'Looks', 'comfort': 'Comfortable', 'mpg': 'Gas mileage', 'miles': 'Lasts high miles',
             'value': 'Good value', 'luxury': 'Feels upscale', 'cheap': 'Cheap to own'}


def _own_lab(k, m): return m.get(k) or (k[:1].upper() + k[1:])
def _own_cls(p): return 'good' if p >= 85 else ('bad' if p < 60 else '')   # r2 (Elijah: "slightly too positive"): green only at 85%+


def _own_names(fid):
    f = FY.get(fid) if 'FY' in globals() else None
    if not f: return None, None
    car = SNM(f); mk = BYNAME[f['name']]['brand'] if f['name'] in BYNAME else f['name'].split(' ')[0]
    short = car[len(mk):].strip() if car.startswith(mk + ' ') else (car.split(' ', 1)[1] if ' ' in car else car)
    return car, short


def _own_gen(fid, y): return ((YSL.AIY.get(fid) or {}).get(str(y)) or {}).get('gen') if 'YSL' in globals() else None


def _own_tier(v): return 'full' if v >= 50 else ('lite' if v >= 30 else None)


def _own_pick(fid, y):
    """(numbers, scope) for year y: the year's own when it has 30+ verdicts, else its generation's (scope = (gen name, y0, y1, [years]))"""
    ys = (_OWN.get(fid) or {}).get('years') or {}
    r = ys.get(str(y))
    if r and r.get('verdicts', 0) >= 30: return r, None
    g = _own_gen(fid, y)
    if not g: return None, None
    same = sorted(int(k) for k in ys if _own_gen(fid, k) == g)
    if not same: return None, None
    agg = {'owners': 0, 'verdicts': 0, 'happy': 0, 'mixed': 0, 'unhappy': 0, 'miles_n': 0, 'miles_200k': 0}
    pr, gd = {}, {}
    for k in same:
        v = ys[str(k)]
        for a in agg: agg[a] += v.get(a, 0) or 0
        for kk, n in v.get('problems', []): pr[kk] = pr.get(kk, 0) + n
        for kk, n in v.get('praise', []): gd[kk] = gd.get(kk, 0) + n
    if agg['verdicts'] < 30: return None, None
    t = agg['verdicts']
    agg.update(happy_pct=round(agg['happy'] * 100 / t), mixed_pct=round(agg['mixed'] * 100 / t), unhappy_pct=round(agg['unhappy'] * 100 / t))
    agg['problems'] = sorted(pr.items(), key=lambda kv: -kv[1])[:5]; agg['praise'] = sorted(gd.items(), key=lambda kv: -kv[1])[:5]
    near = sorted((k for k in same if ys[str(k)].get('quotes')), key=lambda k: (abs(k - y), -k))
    agg['quotes'] = ys[str(near[0])]['quotes'] if near else []; agg['qyear'] = near[0] if near else None
    return agg, (g, same[0], same[-1], same)


def _own_rows(items, names):
    rows = [(k, n) for k, n in items if n >= 2][:3]
    return ''.join(f'<div class="own-r"><span>{_OE(_own_lab(k, names))}</span><b>{n}<small> {"person" if n == 1 else "people"}</small></b></div>' for k, n in rows)


def own_box(fid, y):
    """the box for /cars/<fid>/<y>/ -> (html, card line) or None"""
    r, scope = _own_pick(fid, y)
    if not r: return None
    car, short = _own_names(fid)
    if not car: return None
    t = r['verdicts']; tier = _own_tier(t)
    who = f'{y}' if not scope else f'{scope[1]}–{scope[2]}' if scope[1] != scope[2] else f'{scope[1]}'
    if tier == 'full':
        hp = r['happy_pct']
        hero = (f'<div class="own-hero"><b class="own-n {_own_cls(hp)}">{hp}%</b><span class="own-t"><b>say they&#39;re happy</b>'
                f'<small>of {t:,} people who say they own one</small></span></div>'
                f'<div class="own-bar" aria-hidden="true"><i class="h" style="width:{hp}%"></i><i class="m" style="width:{r["mixed_pct"]}%"></i>'
                f'<i class="u" style="width:{r["unhappy_pct"]}%"></i></div>'
                f'<p class="own-leg"><span><i class="m"></i>{r["mixed_pct"]}% mixed</span><span><i class="u"></i>{r["unhappy_pct"]}% unhappy</span></p>')
        line = f'<b>{hp}%</b> say they&#39;re happy' + (f' · {_OE(who)}' if scope else '')
    else:
        hero = (f'<div class="own-hero"><b class="own-n">{r["happy"]} <span>of {t}</span></b><span class="own-t"><b>say they&#39;re happy</b>'
                f'<small>people who say they own one</small></span></div>'
                f'<p class="own-leg own-leg-l"><span>{r["mixed"]} mixed</span><span>{r["unhappy"]} unhappy</span></p>')
        line = f'<b>{r["happy"]} of {t}</b> say they&#39;re happy' + (f' · {_OE(who)}' if scope else '')
    scope_p = (f'<p class="own-sc">Too few {y} owners yet. This is the whole {_OE(scope[0])}, {_OE(who)}.</p>' if scope else '')
    bad = _own_rows(r.get('problems', []), _OWN_PROB); good = _own_rows(r.get('praise', []), _OWN_GOOD)
    lists = ((f'<p class="mhb-lab">What goes wrong</p><div class="own-rs">{bad}</div>' if bad else '<p class="mhb-lab">What goes wrong</p><p class="own-none">Almost no one reports a problem.</p>')
             + (f'<p class="mhb-lab">What they like</p><div class="own-rs">{good}</div>' if good else ''))
    # r2 (Elijah: "average lifespan"): the data has the miles people say their car is at NOW (not when it died), so only this, honestly worded
    m2, mn = r.get('miles_200k') or 0, r.get('miles_n') or 0
    miles = (f'<p class="mhb-lab">Miles</p><p class="own-mi"><b>{m2} of {mn}</b> people who said their miles are past 200,000</p>' if mn >= 10 and m2 >= 3 else '')
    qs = r.get('quotes') or []
    qy = f'<small>{r["qyear"]} owner</small>' if scope and r.get('qyear') else ''
    quotes = ''.join(f'<figure class="own-q"><blockquote>“{_OE(q)}”</blockquote>{qy}</figure>' for q in qs)
    n_own = r.get('owners') or t
    info = (f'<details class="rd-ii own-ii"><summary><span class="rd-iic">{_OWN_I}</span><span>Where this comes from</span></summary><div class="rd-iib">'
            f'<p>Comments under YouTube videos about the {_OE(car)}. {n_own:,} people said they own a {_OE(who)}; {t:,} of them said how it&#39;s going. '
            f'We can&#39;t check that they really own one.</p>'
            f'<p>AI read every comment; we count people, not comments. Quotes are word for word. Repair videos draw people with problems, so this leans a little negative.</p>'
            + (f'<p>Under 50 people, we show counts, not percents.</p>' if tier == 'lite' else '')
            + ('<p>Miles are what people say their car has now, not when it broke down.</p>' if miles else '')
            + '<p>Refreshed every month.</p></div></details>')
    body = (f'{_OWN_CSS}<div class="own" id="owners-say">{scope_p}{hero}{info}{lists}{miles}{quotes}</div>')
    return body, line


def _own_end(doc, k, tag='div'):
    depth = 0
    for m in _ownre.finditer(rf'<{tag}\b|</{tag}>', doc[k:]):
        depth += 1 if m.group(0) != f'</{tag}>' else -1
        if depth == 0: return k + m.end()
    return -1


def _own_year_page(fid, y, doc):
    i = doc.find('<section class="mhb-i" id="mhb-owners">')
    if i < 0: return doc
    got = own_box(fid, y)
    if not got: return doc
    body, line = got
    j = doc.find('</summary>', i)
    if j < 0: return doc
    summ = doc[i:j]
    summ2 = _ownre.sub(r'(<h2 class="mhc-h">What owners say</h2>)<small>.*?</small>', lambda m: m.group(1) + f'<small>{line}</small>', summ, count=1, flags=_ownre.S)
    return doc[:i] + summ2 + '</summary>' + f'<div class="cpl-b mhb-af own-w">{body}</div>' + doc[j + 10:]


def own_years_html(fid, have=None):   # have = years the model page itself links to (no link to a year page that isn't built)
    ys = (_OWN.get(fid) or {}).get('years') or {}
    rows = []
    for y in sorted((int(k) for k in ys), reverse=True):
        r = ys[str(y)]; t = r.get('verdicts', 0); tier = _own_tier(t)
        if tier == 'full':
            p = r['happy_pct']
            val = (f'<span class="own-yt"><i class="h" style="width:{p}%"></i><i class="m" style="width:{r.get("mixed_pct", 0)}%"></i>'
                   f'<i class="u" style="width:{r.get("unhappy_pct", 0)}%"></i></span><b class="{_own_cls(p)}">{p}%</b>')
        elif tier == 'lite':   # 12-03 Elijah: a row with no bar looked broken -> the same bar, faded, + counts instead of a %
            hp, mp = round(r['happy'] * 100 / t), round(r['mixed'] * 100 / t); up = max(0, 100 - hp - mp)
            val = (f'<span class="own-yt few" title="Only {t} people: fewer than 50"><i class="h" style="width:{hp}%"></i><i class="m" style="width:{mp}%"></i>'
                   f'<i class="u" style="width:{up}%"></i></span><b class="own-yc">{r["happy"]} of {t}</b>')
        else:
            val = '<span class="own-yt none"></span><b class="own-yc">too few</b>'
        if have is None or str(y) in have: rows.append(f'<a class="own-y" href="/cars/{fid}/{y}/#owners-say"><span class="own-yn">{y}</span>{val}</a>')
        else: rows.append(f'<div class="own-y"><span class="own-yn">{y}</span>{val}</div>')
    if not rows: return ''
    car, short = _own_names(fid)
    tot = sum(r.get('verdicts', 0) for r in ys.values())
    head = (f'<div class="own-yh" aria-hidden="true"><span></span><span>Happy, mixed or unhappy <em>people who say they own one</em>'
            f'<span class="own-yk"><i class="h"></i>happy<i class="m"></i>mixed<i class="u"></i>unhappy<span class="own-yf"><i class="f"></i>faded = under 50 people</span></span></span></div>')
    info = (f'<details class="rd-ii own-ii"><summary><span class="rd-iic">{_OWN_I}</span><span>Where this comes from</span></summary><div class="rd-iib">'
            f'<p>{tot:,} people who say they own a {_OE(car or "")} told us how it&#39;s going in comments under YouTube videos. We can&#39;t check that they really own one.</p>'
            '<p>AI read every comment; quotes are word for word. Years with 30-49 people show a faded bar and counts instead of a %; under 30, too few to say. Refreshed every month.</p></div></details>')
    return f'{_OWN_CSS}<div class="own-ys">{head}{"".join(rows)}{info}</div>{_OWN_JS}'


def _own_model_page(fid, doc):
    if 'data-v="owners"' in doc: return doc
    yh = own_years_html(fid, set(_ownre.findall(r'href="/cars/' + _ownre.escape(fid) + r'/(\d{4})/', doc)))
    if not yh: return doc
    i = doc.find('<section class="yyears noph" id="years">')
    if i < 0: return doc
    tg = doc.find('<div class="tg">', i)
    sec_end = _own_end(doc, i, 'section')
    btn = '<button aria-pressed="false" class="tg-o" data-v="owners" type="button">Owners</button>'
    view = f'<div class="tg-v" data-v="owners" id="owners-years">{yh}</div>'
    if 0 <= tg < sec_end:
        b = doc.find('</div>', doc.find('<div aria-label="Show" class="tg-b"', tg))
        e = _own_end(doc, tg)
        if b < 0 or e < 0: return doc
        return doc[:b] + btn + doc[b:e - 6] + view + doc[e - 6:]
    # no toggle yet: wrap the chart (everything after the h2 in .yy-ch) in one
    c = doc.find('<div class="yy-ch">', i)
    if not (0 <= c < sec_end): return doc
    h = doc.find('</h2>', c) + 5; ce = _own_end(doc, c)
    car, short = _own_names(fid)
    tgb = (f'<div aria-label="Show" class="tg-b" role="group"><button aria-pressed="true" class="tg-o" data-v="years" type="button">Every {_OE(short)} year</button>{btn}</div>')
    return doc[:h] + f'<div class="tg">{tgb}<div class="tg-v on" data-v="years">' + doc[h:ce - 6] + f'</div>{view}</div>' + doc[ce - 6:]


def OWN_HOOK(path, doc):
    if not OWN_ON or not _OWN: return doc
    m = _OWN_YEAR.match(path)
    if m and m.group(1) in _OWN: return _own_year_page(m.group(1), int(m.group(2)), doc)
    m = _OWN_MODEL.match(path)
    if m and m.group(1) in _OWN: return _own_model_page(m.group(1), doc)
    return doc
