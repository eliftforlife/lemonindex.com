# 12-02 page rehaul (3 Lemon Index/page-audit-1202/report.md, the 4 worst-looking page types). exec'd by build.py after rd1201b.py;
# RH_HOOK(path, doc) runs at the end of RD_HOOK (after the date hash, so no page date moves). Styles: assets/rh.css, script: assets/rh.js.
#   1. /cars/<perf>/problems/ + /jdm/<x>/problems/ (perf_page.py cards): complaint total + one column chart by year, the known issues as
#      compact rows (tap for the text), "What they're about" and the recalls folded into two rows. Was up to 20,880 px tall on a phone.
#   2. motorcycle + supercar /recalls/: the count, a bar per component, one VIN button, then one plain line per recall (what to do and
#      NHTSA's own text one tap away). Recalls of add-on parts (campaign ids with E/T/C) fold into one row, like the year pages.
#   3. motorcycle, supercar + plane /repairs/: the routine job's cost as the hero, the jobs grouped by system with a range bar each, the
#      "AI estimates" label in one line + (i). Rows keep data-v, so the shop-rate box (rest.js) still recalculates every number.
#   4. car year /mileage/: the band view (0-50K / 50-100K / 100-150K / 150K+): which of this year's top problems and areas peak in each band,
#      from the mileage owners typed into their NHTSA complaints (extras 'comps' + top_fails.json); the per-problem chart stays one tap away.
# Every number comes from what the page already shows or the data files it was built from. Nothing is deleted: detail text moves into
# <details> (still in the HTML for search). Never touches noindex / sitemap rules.
import re as _rhre, html as _rhh, json as _rhj, os as _rhos, glob as _rhglob

RH_V = '3'
RH_CSS = f'<link rel="stylesheet" href="/assets/rd.css?v=1"><link rel="stylesheet" href="/assets/rh.css?v={RH_V}">'   # rd.css: the (i) lines, buttons and EST tag
RH_JS = f'<script src="/assets/rh.js?v={RH_V}" defer></script>'
_rhe = lambda s: _rhh.escape(str(s), quote=True)
_RH_WARN = set()
def _rh_warn(k, e):
    if k not in _RH_WARN: _RH_WARN.add(k); print(f'rh1202: {k} skipped ({type(e).__name__}: {e})')
_RH_I = '<svg aria-hidden="true" focusable="false" width="16" height="16"><use href="/assets/ic.svg?v=1#info"></use></svg>'
def _rh_ii(label, body, cls=''):
    """one line that opens a short explanation (same markup as rd1201's _rd_ii, so rd.css styles it)"""
    return (f'<details class="rd-ii{" " + cls if cls else ""}"><summary><span>{label}</span><span class="rd-iic">{_RH_I}</span></summary>'
            f'<div class="rd-iib">{body}</div></details>')

def _rh_div_end(doc, k):
    """index just past the </div> that closes the <div ...> starting at k (-1 if unbalanced)"""
    depth = 0
    for m in _rhre.compile(r'<div\b|</div>').finditer(doc, k):
        depth += 1 if m.group(0) == '<div' else -1
        if depth == 0: return m.end()
    return -1

def _rh_body(doc):
    """(start, end) of the sub page's content inside <div class="pf sb-body">...</div>"""
    k = doc.find('<div class="pf sb-body">')
    if k < 0: return None
    e = _rh_div_end(doc, k)
    return (k + len('<div class="pf sb-body">'), e - len('</div>')) if e > 0 else None

def _rh_txt(h): return ' '.join(_rhh.unescape(_rhre.sub(r'<[^>]+>', ' ', h or '')).split())
def _rh_int(s):
    m = _rhre.search(r'\d[\d,]*', s or ''); return int(m.group(0).replace(',', '')) if m else 0
def _rh_k(n): return f'{round(n / 1000):,}K' if n >= 1000 else f'{n:,}'

# ---------------------------------------------------------------- recalls (types 1 + 2)
def _rh_case(t):
    """NHTSA text often arrives in capitals: sentence case it"""
    t = ' '.join((t or '').split())
    if sum(c.isupper() for c in t) > .6 * max(1, sum(c.isalpha() for c in t)):
        t = _rhre.sub(r'(^|[.!?]\s+)([a-z])', lambda m: m.group(1) + m.group(2).upper(), t.lower())
        t = _rhre.sub(r'\b(nhtsa|abs|ecu|ecm|pcm|vin|led|usa|u\.s\.|fmvss|bmw|ktm|gm|fca|srt|amg|svt|bsa|atv|utv)\b', lambda m: m.group(0).upper(), t)
        t = _rhre.sub(r'\b[a-z]{1,4}\d[\w/-]*\b', lambda m: m.group(0).upper(), t)   # model codes: f650, r1200gs, xr1200
        t = _rhre.sub(r'\b(f|r|k|s|c|g) (\d{3,4})( ?gs| ?rt| ?r| ?xr)?\b', lambda m: m.group(0).upper(), t)   # "f 650 gs"
    return t

def _rh_acr(t):   # acronyms some cleaned recall lines lowercased ("(iabs)", "abs sensor")
    return _rhre.sub(r'\b(i?abs|ecu|ecm|vin|led)\b', lambda m: ('i' + m.group(0)[1:].upper()) if m.group(0).startswith('i') else m.group(0).upper(), t or '')

_RH_REC = None
def _rh_recs():
    """campaign id -> the full NHTSA record (summary, consequence), from the data files the pages were built from"""
    global _RH_REC
    if _RH_REC is not None: return _RH_REC
    R = {}
    def add(r):
        if r and r.get('id') and r.get('summary') and r['id'] not in R: R[r['id']] = r
    def load(p):
        try: return _rhj.load(open(p, encoding='utf-8'))
        except Exception as ex: _rh_warn('load ' + p, ex); return None
    for p in ('data/moto.json', 'data/moto_bikes.json'):
        for b in load(p) or []:
            for r in b.get('recalls') or []: add(r)
    for c in load('data/supercars.json') or []:
        for y in c.get('years') or []:
            for r in y.get('recalls') or []: add(r)
    for p in _rhglob.glob('data/perf/*.auto.json'):
        for rs in ((load(p) or {}).get('recalls') or {}).values():
            for r in rs: add(r)
    _RH_REC = R
    return R

def _rh_sent(r):
    """a recall in one plain sentence (build.py rsum when it's there; the same rule otherwise)"""
    if 'rsum' in globals():
        try: return rsum(r)
        except Exception as ex: _rh_warn('rsum', ex)
    s = ' '.join((r.get('summary') or '').split())
    s = _rhre.sub(r'^.*?\brecalling\b.*?\b(vehicles|trucks|cars|SUVs|equipment|tires|motorcycles)\b(?:[^.]|\.(?=\d))*?\.(?!\d)\s*', '', s, flags=_rhre.I)
    first = _rhre.split(r'\.\s+(?=[A-Z(])', s)[0].strip().rstrip('.') if s else ''
    return (first + '.') if len(first) >= 25 else ''

_RH_COMP = [(r'parking brake', 'Parking brake'), (r'back ?over|rear ?view|camera', 'Rear camera'), (r'air ?bag', 'Airbags'), (r'seat ?belt', 'Seat belts'),
            (r'child seat', 'Child seats'), (r'brake', 'Brakes'), (r'tire|wheel', 'Tires & wheels'), (r'steer', 'Steering'), (r'suspension', 'Suspension'),
            (r'fuel|propulsion', 'Fuel system'), (r'power ?train|transmission|drive ?(shaft|line|train)|axle|clutch', 'Drivetrain'), (r'engine', 'Engine'),
            (r'light|lamp|reflect', 'Lights'), (r'visib|wiper|mirror|glass|windshield', 'Visibility'), (r'latch|lock|door|hood|trunk', 'Doors & latches'),
            (r'speed control|cruise|throttle|accelerat', 'Throttle & cruise'), (r'electric|battery|wiring|hybrid|charging', 'Electrical'),
            (r'structure|frame|body|bumper|chassis', 'Body & frame'), (r'seat', 'Seats'), (r'label|certification|owner.s manual', 'Labels & manual'),
            (r'equipment', 'Equipment'), (r'exhaust|emission', 'Exhaust')]
def _rh_comp(part):
    p = (part or '').split(':')[0]
    for rx, nm in _RH_COMP:
        if _rhre.search(rx, p, _rhre.I): return nm
    return p.strip().title() or 'Other'

def _rh_vehicle(rid):   # NHTSA campaign number: yyV = the vehicle itself; E = equipment sold separately, T = tires, C = child seats
    return len(rid) < 3 or rid[2] == 'V'

def _rh_recall_block(items, noun='car', maker=''):
    """items: [{id, ids, comp, plain, when, sort, gov}] newest first -> count + bars by component + VIN button + one row per recall"""
    items = sorted(items, key=lambda r: -(r.get('sort') or 0))
    own = [r for r in items if _rh_vehicle(r['id'])]; add = [r for r in items if not _rh_vehicle(r['id'])]
    by = {}
    for r in own: by[r['comp']] = by.get(r['comp'], 0) + 1
    ys = [r['sort'] for r in items if r.get('sort')]
    span = (f'{min(ys)}–{max(ys)}' if min(ys) != max(ys) else f'{ys[0]}') if ys else ''
    top = sorted(by.items(), key=lambda kv: (-kv[1], kv[0]))
    if len(top) > 8: top = top[:7] + [('Other', sum(n for _, n in top[7:]))]   # one focal chart: 8 bars at most, the rest in a gray 'Other'
    by = dict(top)
    mx = max(by.values() or [1])
    bars = ''.join(f'<div class="rh-bar{" rh-oth" if c == "Other" and len(by) > 1 else ""}"><span>{_rhe(c)}</span><i><s style="width:{max(4, round(100 * n / mx))}%"></s></i><b>{n}</b></div>'
                   for c, n in top)
    who = f'a {maker} dealer' if maker else 'a dealer'
    def row(r):
        gov = r.get('gov') or ''
        if gov and gov[-1] not in '.!?)"…': gov = gov.rsplit(' ', 1)[0].rstrip(',;:') + '…'   # NHTSA summaries stored cut at 600 characters
        ids = ', '.join(r['ids'])
        return (f'<details class="rh-row"><summary><span><b class="rh-cl">{_rhe(r["plain"] or r["comp"] + " recall")}</b><small>{_rhe(r["comp"])} · {_rhe(r["when"])}</small></span></summary>'
                f'<div class="rh-in"><p class="rh-do"><b>What to do:</b> check the {noun}&#39;s VIN at <a href="https://www.nhtsa.gov/recalls" rel="noopener">nhtsa.gov/recalls</a>. '
                f'If it&#39;s open, {who} fixes it free.</p>'
                + (f'<details class="rh-gov"><summary>NHTSA&#39;s text · {_rhe(ids)}</summary><p>{_rhe(gov)}</p></details>' if gov else f'<p class="rh-id">Recall {_rhe(ids)}</p>')
                + '</div></details>')
    rows = ''.join(row(r) for r in own[:5])
    if len(own) > 5: rows += f'<details class="rh-all"><summary>Show all {len(own)} recalls</summary><div class="rh-rows">{"".join(row(r) for r in own[5:])}</div></details>'
    if add:
        rows += (f'<details class="rh-row rh-add"><summary><span><b>Add-on parts</b><small>{len(add)} recall{"s" if len(add) != 1 else ""} of parts sold to fit it, not built in</small></span><em>{len(add)}</em></summary>'
                 f'<div class="rh-in"><p class="rh-do">Aftermarket or replacement parts (lamps, tires, covers and so on). They matter only if this {noun} has that part.</p>'
                 f'<div class="rh-rows">{"".join(row(r) for r in add)}</div></div></details>')
    head = (f'<div class="rh-num"><b>{len(own)}</b><span>recall{"" if len(own) == 1 else "s"}' + (f'<small>{span}</small>' if span else '') + '</span></div>'
            + (f'<div class="rh-bars">{bars}</div>' if len(own) >= 4 and len(set(by.values())) > 1 else '')   # all bars the same length say nothing
            + f'<a class="rd-btn rh-vin" href="https://www.nhtsa.gov/recalls" rel="noopener">Check your VIN at nhtsa.gov</a>'
            + f'<p class="rh-note">Recall repairs are free at any dealer.</p>')
    return head + f'<h2 class="rh-h">Every recall</h2><div class="rh-rows">{rows}</div>'

def _rh_maker(doc):
    m = _rhre.search(r'<a class="sb-back"[^>]*>.*?<span>(.*?)</span>', doc, _rhre.S)
    nm = _rh_txt(m.group(1)) if m else ''
    for mk in ('Harley-Davidson', 'Aston Martin', 'Alfa Romeo', 'Land Rover', 'Mercedes-AMG', 'Mercedes-Benz', 'Rolls-Royce', 'Royal Enfield', 'Moto Guzzi', 'MV Agusta'):
        if nm.startswith(mk): return mk
    return nm.split(' ')[0] if nm else ''

def rh_recalls(path, doc, noun):
    """type 2: /motorcycles/<x>/recalls/, /supercars/<x>/recalls/"""
    b = _rh_body(doc)
    if not b: return doc
    inner = doc[b[0]:b[1]]
    s = inner.find('<section class="yc" id="recalls">')
    if s < 0: return doc
    e = inner.find('</section>', s) + len('</section>')
    R = _rh_recs(); items = []
    for li in _rhre.findall(r'<ul class="rc">(.*?)</ul>', inner[s:e], _rhre.S):
        for m in _rhre.finditer(r'<li><b>(.*?)</b>\s*<small>(.*?)</small>(?:.*?<p>(.*?)</p>)?.*?</li>', li, _rhre.S):
            comp0, small, sent = _rh_txt(m.group(1)), _rh_txt(m.group(2)), _rh_txt(m.group(3) or '')
            ids = _rhre.findall(r'\b\d{2}[A-Z]\d{6}\b', small)
            if not ids: continue
            yr = _rhre.search(r'\b(19|20)\d\d\b', small)
            raw = R.get(ids[0]) or {}
            gov = ' '.join(_rh_case(raw.get(k) or '') for k in ('summary', 'consequence', 'remedy') if raw.get(k))
            items.append(dict(id=ids[0], ids=ids, comp=_rh_comp(raw.get('part') or comp0), plain=_rh_acr(sent or _rh_sent(raw)),
                              when=(yr.group(0) + (' model' if 'model' in small else '')) if yr else '', sort=int(yr.group(0)) if yr else None, gov=gov))
    if not items: return doc
    rest = inner[:s] + inner[e:]   # anything else on the page stays, after the new block
    new = f'{RH_CSS}<section class="rh rh-rc" id="recalls">{_rh_recall_block(items, noun, _rh_maker(doc))}</section>{rest}'
    return doc[:b[0]] + new + doc[b[1]:]

# ---------------------------------------------------------------- type 1: performance / JDM problems
def rh_perf(path, doc):
    from bs4 import BeautifulSoup as _BS
    b = _rh_body(doc)
    if not b: return doc
    x = _BS(doc[b[0]:b[1]], 'html.parser')
    # known issues: "Known issues: <engine>" headings + their lists
    issues = []
    for ul in x.select('ul.pf-iss'):
        h = None
        par = ul.find_parent('div', class_='cpl-b') or ul
        prev = par.find_previous_sibling('h2')
        eng = ''
        if prev is not None:
            t = prev.get_text(' ', strip=True)
            eng = t.split(':', 1)[1].strip() if ':' in t else ''
        for li in ul.find_all('li', recursive=False):
            tt = li.find('b'); k = li.select_one('.pf-k'); n = li.select_one('.pf-n')
            body = ''.join(str(z) for z in li.find_all(['p'], recursive=False))
            issues.append(dict(t=tt.get_text(' ', strip=True) if tt else '', kind=k.get_text(' ', strip=True) if k else '', eng=eng,
                               n=_rh_int(n.get_text()) if n else 0, nline=n.get_text(' ', strip=True) if n else '', body=body))
        par.decompose() if par is not ul else ul.decompose()
        if prev is not None and prev.name == 'h2': prev.decompose()
    # complaints: totals by year, generation labels, notes
    yrs = [(int(d.find('span').get_text()), _rh_int(d.find('b').get_text())) for d in x.select('.pf-yrs .pf-yr') if d.find('span') and d.find('b')]
    gens = []
    for p in x.select('p.pf-dek'):
        t = p.get_text(' ', strip=True); ys = [int(v) for v in (p.get('data-pfy') or '').split() if v.isdigit()]
        gens.append((t.split(':')[0].strip() if ':' in t else '', ys))
    notes = [p.get_text(' ', strip=True) for p in x.select('p.pf-li')]
    parts = x.select_one('div.pf-parts')
    if parts is not None:
        for gp in parts.select('div.pf-gp'):
            ys = {int(v) for v in (gp.get('data-pfy') or '').split() if v.isdigit()}
            lab = next((g for g, gy in gens if g and ys & set(gy)), '')
            if ys and not gp.select_one('.pf-cap'):
                yy = sorted(ys); hi = min(yy[-1], max((y for y, _ in yrs), default=yy[-1]))
                gp.insert(0, _BS(f'<p class="rh-gl">{_rhe(lab) + " · " if lab else ""}{yy[0]}–{hi}</p>', 'html.parser'))
    parts_h = str(parts) if parts else ''
    recs = []
    R = _rh_recs()
    for li in x.select('ul.pf-recs > li'):
        rid = li.find('b').get_text(strip=True) if li.find('b') else ''
        if not _rhre.fullmatch(r'\d{2}[A-Z]\d{6}', rid): continue
        k = li.select_one('.pf-k'); ry = li.select_one('.pf-ry'); raw = R.get(rid) or {}
        ys = [int(v) for v in _rhre.findall(r'(?:19|20)\d\d', ry.get_text() if ry else '')]
        gov = ' '.join(_rh_case(raw.get(kk) or '') for kk in ('summary', 'consequence', 'remedy') if raw.get(kk)) or (li.find('p').get_text(' ', strip=True) if li.find('p') else '')
        recs.append(dict(id=rid, ids=[rid], comp=_rh_comp(raw.get('part') or (k.get_text() if k else '')), plain=_rh_sent(raw) if raw else '',
                         when=ry.get_text(strip=True) if ry else '', sort=max(ys) if ys else None, gov=gov))
    recs.sort(key=lambda r: -(r['sort'] or 0))
    src = x.select_one('details.pf-cs')
    src_h = str(src) if src else ''
    # anything this rebuild doesn't know stays at the end, untouched
    for el in x.select('div.pf'):
        el.decompose()
    if src is not None: src.decompose()
    for el in x.select('p.pf-yf'): el.decompose()
    left = str(x).strip()
    out = [RH_CSS, '<div class="rh rh-pf">']
    # 1) the number + one chart
    tot = sum(n for _, n in yrs)
    if yrs:
        ycol = {}
        for g, ys in gens:
            for y in ys: ycol.setdefault(y, g)
        groups = []
        for y, n in sorted(yrs):
            g = ycol.get(y, '')
            if groups and groups[-1][0] == g and y - groups[-1][1][-1][0] <= 3: groups[-1][1].append((y, n))
            else: groups.append((g, [(y, n)]))
        mx = max(n for _, n in yrs) or 1
        cols = ''
        for g, ys in groups:
            gl = f'{ys[0][0]}' + (f'–{str(ys[-1][0])[2:]}' if len(ys) > 1 else '')
            cols += (f'<div class="rh-cg" style="flex:{len(ys)} 1 0"><div class="rh-cb">'
                     + ''.join(f'<i title="{y}: {n:,} complaints" style="height:{max(2, round(100 * n / mx))}%"><span>{n:,}</span></i>' for y, n in ys)
                     + f'</div><small><b>{_rhe(g) if g else gl}</b>{gl if g else ""}</small></div>')
        lo, hi = min(y for y, _ in yrs), max(y for y, _ in yrs)
        note = ' '.join(_rhe(n) for n in notes)
        peak = max(yrs, key=lambda t: t[1])
        out.append(f'<section class="rh-top"><div class="rh-num"><b>{tot:,}</b><span>owner complaints<small>to NHTSA, {lo}–{hi}</small></span></div>'
                   + (_rh_ii('Which cars these count', f'<p>{note}</p>', 'rh-sub') if note else '')
                   + f'<div class="rh-cols" role="img" aria-label="Owner complaints by model year, most in {peak[0]} ({peak[1]:,})">{cols}</div>'
                   + f'<p class="rh-cap">Most in <b>{peak[0]}</b>: {peak[1]:,} complaints</p></section>')
    # 2) the known issues, compact
    if issues:
        nil = lambda i: bool(_rhre.match(r'(No|None)\b', i['t']))   # "No engine recall", "No known pattern": a finding, not a problem
        nils = [i for i in issues if nil(i)]   # 12-02: findings like "No engine recall" leave the list; one small line under it instead
        issues = [i for i in issues if not nil(i)]
        multi = len({i['eng'] for i in issues if i['eng']}) > 1
        rows = ''
        for i in issues:
            sub = ' · '.join(z for z in (i['kind'], i['eng'] if multi else '') if z)
            rows += (f'<details class="rh-row"><summary><span><b>{_rhe(i["t"])}</b>' + (f'<small>{_rhe(sub)}</small>' if sub else '') + '</span>'
                     + (f'<em>{i["n"]:,}<small>complaints</small></em>' if i['n'] else '') + '</summary>'
                     f'<div class="rh-in">{i["body"]}' + (f'<p class="rh-id">{_rhe(i["nline"])}</p>' if i['nline'] else '') + '</div></details>')
        foot = ''.join(f'<p class="rh-cap">{_rhe(i["t"])}' + (f' ({_rhe(i["eng"])})' if multi and i['eng'] else '') + '</p>' for i in nils)
        if issues or foot:
            out.append(f'<section class="rh-iss"><h2 class="rh-h">Known issues <span class="rh-c">{len(issues)}</span></h2><div class="rh-rows">{rows}</div>{foot}</section>')
    # 3) the rest, folded
    fold = ''
    if parts_h:
        fold += (f'<details class="rh-row rh-fold"><summary><span><b>What owners complain about</b></span></summary>'
                 f'<div class="rh-in pf">{parts_h}</div></details>')
    if recs:
        fold += (f'<details class="rh-row rh-fold" id="recalls"><summary><span><b>Recalls</b></span><em>{len([r for r in recs if _rh_vehicle(r["id"])])}</em></summary>'
                 f'<div class="rh-in rh-rc">{_rh_recall_block(recs, "car", _rh_maker(doc))}</div></details>')
    if fold: out.append(f'<section class="rh-more"><div class="rh-rows">{fold}</div></section>')
    out.append(left + src_h + '</div>')
    return doc[:b[0]] + ''.join(out) + doc[b[1]:]

# ---------------------------------------------------------------- type 3: repairs (motorcycle, supercar, plane)
_RH_SYS = {
    'plane': [('Inspections', r'inspection|pre-buy|annual|100-hour|pitot'), ('Engine', r'engine|cylinder|magneto|carburetor|fuel|spark|turbo|oil|muffler|exhaust|starter|alternator|generator|vacuum|mount|turbine|hot section'),
              ('Propeller & rotor', r'prop|rotor|helicopter'), ('Avionics', r'ads-b|autopilot|gps|avionics|transponder|elt'),
              ('Landing gear', r'tire|brake|gear'), ('Airframe & cabin', r'paint|interior|windshield|tank|caps|parachute')],
    'moto': [('Routine service', r'oil service|valve adjustment|flush|spark plug'), ('Tires', r'tire'), ('Brakes', r'brake|abs'),
             ('Chain & drive', r'chain and sprocket|final drive|shaft final|cvt|clutch|transmission|gearbox'),
             ('Engine', r'engine|top-end|cam chain|oil leak|injector|carburetor|throttle|fuel pump|timing belt|starter clutch|water pump|radiator|coil'),
             ('Electrical', r'battery|stator|regulator|starter motor|ecu|instrument|dash'),
             ('Suspension & steering', r'fork|shock|steering|wheel bearing')],
    'super': [('Routine service', r'annual service|major service|spark plug'), ('Tires & brakes', r'tire|brake|abs'),
              ('Transmission', r'clutch|transmission|torque converter|differential|transfer|cv axle|driveshaft|f1 / e-gear|valve body|tcm'),
              ('Engine', r'engine|head gasket|timing|cam|lifter|turbo|fuel|injector|intake|exhaust|catalytic|oil|valve cover|rear main|throttle|mass air|oxygen|crankshaft|ignition|mount|ecm'),
              ('Cooling & A/C', r'radiator|water pump|thermostat|a/c|heater|cooler'),
              ('Suspension & steering', r'suspension|strut|shock|control arm|ball joint|tie rod|steering|wheel bearing'),
              ('Electrical', r'battery|alternator|starter|module|bcm|camera|radio|screen|window|lock|airbag|hybrid'), ('Body & interior', r'.')],
}
_RH_SYS['super'][-1] = ('Body & interior', r'interior|refinish|paint|glass')
def _rh_sys(kind, name):
    for s, rx in _RH_SYS[kind]:
        if _rhre.search(rx, name, _rhre.I): return s
    return 'Other'
_RH_RNG = _rhre.compile(r'\$([\d,]+)(?:\s*[–-]\s*\$([\d,]+))?')
def _rh_money(v): v = max(0, v); v = round(v / 10) * 10 if v < 1000 else round(v / 50) * 50; return f'${v:,.0f}'

def rh_repairs(path, doc, kind):
    b = _rh_body(doc)
    if not b: return doc
    inner = doc[b[0]:b[1]]
    s = inner.find('<section class="yc yfx rst" id="estimates">')
    if s < 0: return doc
    e = inner.find('</section>', s)
    sec = inner[s:e]
    lis = []
    for ul in _rhre.findall(r'<ul class="rst-list">(.*?)</ul>', sec, _rhre.S):
        lis += _rhre.findall(r'<li\b.*?</li>', ul, _rhre.S)
    if len(lis) < 4: return doc
    rows = []
    for li in lis:
        nm = _rh_txt((_rhre.search(r'<span class="rst-n">(.*?)(?:<small>|</span>)', li, _rhre.S) or [None, ''])[1])
        # 12-04: the estimate wherever the row holds it (<b> on estimate rows, <em> on owner-bill rows, data-typ on typical rows), as rh.js
        # reads it: owner-bill rows used to count as $0 and gave "$0–$X" group lines on 8 bike and plane pages
        m = _RH_RNG.search(_rh_txt((_rhre.search(r'<(b|em) class="rst-e"[^>]*>(.*?)</(?:b|em)>', li, _rhre.S) or [None, '', ''])[2]))
        lo = int(m.group(1).replace(',', '')) if m else 0; hi = int((m.group(2) or m.group(1)).replace(',', '')) if m else 0
        pill = (_rhre.search(r'<i class="rst-b ([^"]*)"', li) or [None, ''])[1]
        rows.append(dict(nm=nm, lo=lo, hi=hi, li=li, pill=pill, sys=_rh_sys(kind, nm)))
    all_low = all('rst-lo' in r['pill'] for r in rows)
    if all_low:   # every row says "Low": one label for the page instead of 25 pills
        for r in rows: r['li'] = _rhre.sub(r'<i class="rst-b rst-lo"[^>]*>.*?</i>', '', r['li'])
    hero = rows[0]
    mx = max(r['hi'] for r in rows) or 1
    order = [z for z, _ in _RH_SYS[kind]] + ['Other']
    groups = {}
    for r in rows: groups.setdefault(r['sys'], []).append(r)
    gh = ''
    for g in sorted(groups, key=lambda z: order.index(z) if z in order else 99):
        rs = sorted(groups[g], key=lambda r: r['hi'])
        a, z = min(r['lo'] for r in rs), max(r['hi'] for r in rs)
        gh += (f'<details class="rh-row rh-rg"><summary><span><b>{_rhe(g)}</b>'
               '</span>'
               + (f'<em class="rh-gr" data-g="1">from {_rh_money(a)}</em>' if a > 0 and z > a * 10 else   # 12-04 (audit step 5): no "$350–$100,000 engine" group line
                  f'<em class="rh-gr" data-g="1">{_rh_money(a)}–{_rh_money(z)}</em>') + f'<i class="rh-rb" aria-hidden="true"><s style="left:{100 * a / mx:.1f}%;width:{max(1.5, 100 * (z - a) / mx):.1f}%"></s></i></summary><ul class="rst-list rh-jobs">{"".join(r["li"] for r in rs)}</ul></details>')
    keep = lambda rx: ''.join(_rhre.findall(rx, sec, _rhre.S))
    links = keep(r'<link\b[^>]*>')
    rate = (_rhre.search(r'<div class="rst-rate">.*?</div>', sec, _rhre.S) or [None])[0] or ''
    how = (_rhre.search(r'<details class="rd-ii rd-how">.*?</details>', sec, _rhre.S) or [None])[0] or ''
    leg = '' if all_low else ((_rhre.search(r'<p class="rd-leg">.*?</p>', sec, _rhre.S) or [None])[0] or '')
    paid = sec[sec.find('<div class="rst-paid"'):] if '<div class="rst-paid"' in sec else ''
    scripts = keep(r'<script\b[^>]*>.*?</script>')
    where = _rh_txt((_rhre.search(r'<p class="yf-s">(.*?)</p>', sec, _rhre.S) or [None, ''])[1])
    where = _rhre.sub(r'^Estimates for the .*?, for ', 'Each number is for ', where)
    if how and where:   # "for one repair at an independent shop" goes behind the (i)
        how = how.replace('<div class="rd-iib">', f'<div class="rd-iib"><p>{_rhe(where)}</p>', 1)
    if how:
        how = _rhre.sub(r'<summary><span>.*?</span>', '<summary><span><i class="rd-est">EST</i> AI estimates, not owner bills</span>' if all_low else '<summary><span><i class="rd-est">EST</i> AI estimates, checked by owner bills</span>', how, count=1, flags=_rhre.S)
    hli = _rhre.sub(r'<span class="rst-n">.*?</span>', '', hero['li'], count=1, flags=_rhre.S)
    hli = _rhre.sub(r'<i class="rst-b[^"]*"[^>]*>.*?</i>', '', hli)
    new = (f'{RH_CSS}<section class="yc yfx rst rh rh-rp" id="estimates">{links}'
           f'<div class="rh-hero"><ul class="rh-hv">{hli}</ul><p class="rh-hl">{_rhe(hero["nm"])}</p></div>'
           f'{how}{rate}<h2 class="rh-h">Costs by type <span class="rh-c">{len(rows)} jobs</span></h2><div class="rh-rows">{gh}</div>{leg}{paid}{scripts}</section>{RH_JS}')
    return doc[:b[0]] + inner[:s] + new + inner[e + len('</section>'):] + doc[b[1]:]

# ---------------------------------------------------------------- type 4: year /mileage/
_RH_BANDS = [(0, 50000, 'Under 50K'), (50000, 100000, '50K–100K'), (100000, 150000, '100K–150K'), (150000, 10 ** 7, '150K and up')]
def _rh_xdata(fid, y):
    """(miles, comps, tops) for a model year: the build's own extra() / TOPF, or the same files when run on its own"""
    if 'extra' in globals() and 'TOPF' in globals():
        x = extra(fid, y); t = (TOPF.get(fid) or {}).get(str(y)) or {}
        return x.get('miles') or {}, x.get('comps') or [], t.get('top') or []
    global _RH_XL
    if '_RH_XL' not in globals() or _RH_XL is None:
        _RH_XL = {}
        for p in sorted(_rhglob.glob('data/extras_local*.json')):
            for k, v in _rhj.load(open(p, encoding='utf-8')).items():
                for yy, d in v.items(): _RH_XL.setdefault(k, {}).setdefault(yy, {}).update(d)
        _RH_XL['_top'] = _rhj.load(open('data/top_fails.json', encoding='utf-8'))
    x = _RH_XL.get(fid, {}).get(str(y), {}); t = (_RH_XL['_top'].get(fid) or {}).get(str(y)) or {}
    return x.get('miles') or {}, x.get('comps') or [], t.get('top') or []
_RH_NICE = {'transmission & drivetrain': 'Transmission', 'airbags': 'Airbags', 'speed control': 'Cruise control / throttle', 'engine': 'Engine', 'power train': 'Transmission', 'electrical system': 'Electrical'}
def _rh_nice(n):
    if n.lower() in _RH_NICE: return _RH_NICE[n.lower()]
    if 'NICE' in globals():
        try: n = NICE(n)
        except Exception: pass
    return n[:1].upper() + n[1:]

def rh_mileage(path, doc, fid, y, year=False):
    k = doc.find('<div class="cpl-b ymg rd2-mg">')
    if k < 0: return doc
    e = _rh_div_end(doc, k)
    if e < 0: return doc
    mm, comps, tops = _rh_xdata(fid, y)
    if mm.get('p25') is None or mm.get('n', 0) < 20: return doc
    items = []
    for t in tops:
        if t.get('mi') and t.get('n'): items.append(dict(nm=t['t'], md=t['mi'][1], a=t['mi'][0], b=t['mi'][2], n=t['n']))
    seen = ' '.join(i['nm'].lower() for i in items)
    for c in comps:
        nm, md, a, b_, n = c[0], c[1], c[2], c[3], c[4]
        if n < 5: continue
        if nm.split(' ')[0].lower().rstrip('s') in seen: continue   # "transmission & drivetrain" after "Transmission failure"
        items.append(dict(nm=_rh_nice(nm), md=md, a=a, b=b_, n=n))
    if not items: return doc
    seg = doc[k:e]
    cards = ''
    for lo, hi, lab in _RH_BANDS:
        here = sorted([i for i in items if lo <= i['md'] < hi], key=lambda i: -i['n'])
        peak = mm['p25'] < hi and mm['p75'] >= lo
        li = ''.join(f'<li><b>{_rhe(i["nm"])}</b><small>{i["n"]:,} complaint{"s" if i["n"] != 1 else ""} · mostly {_rh_k(i["a"])}–{_rh_k(i["b"])}</small></li>' for i in here[:3])
        cards += (f'<div class="rh-band{" rh-pk" if peak else ""}" data-lo="{lo}" data-hi="{hi}"><div class="rh-bh"><b>{lab}</b>'
                  + ('<i class="rh-tag">Most reports</i>' if peak else '') + '</div>'
                  + (f'<ul>{li}</ul>' if li else '<p class="rh-q">None of the top problems peak here.</p>') + '</div>')
    head = (_rhre.search(r'<p class="rd2-mh">.*?</p>', seg, _rhre.S) or [None])[0] or ''
    info = (_rhre.search(r'<details class="rd-ii rd-sub">.*?</details>', seg, _rhre.S) or [None])[0] or ''
    chart = (_rhre.search(r'<div class="rd2-mch">.*?<div class="rd2-ax">.*?</div></div>', seg, _rhre.S) or [None])[0] or ''
    box = (_rhre.search(r'<div class="rd2-mc".*?</div>', seg, _rhre.S) or [None])[0] or ''
    rest = ''.join(_rhre.findall(r'<link\b[^>]*>|<script\b[^>]*>.*?</script>', seg, _rhre.S))
    if year:   # 12-02 (Elijah approved): the year page's own "When problems show up" card: title-only band rows, the problems one tap away
        rows = ''
        bands = []   # bands nothing peaks in, side by side, share one row ("50K and up: nothing peaks here")
        for lo, hi, lab in _RH_BANDS:
            here = [i for i in items if lo <= i['md'] < hi]
            if not here and bands and not bands[-1][3]: bands[-1] = (bands[-1][0], hi, (_rh_k(bands[-1][0]) + ' and up') if hi > 10 ** 6 else f'Under {_rh_k(hi)}' if not bands[-1][0] else f'{_rh_k(bands[-1][0])}–{_rh_k(hi)}', [])
            else: bands.append((lo, hi, lab, here))
        for lo, hi, lab, here in bands:
            here = sorted(here, key=lambda i: -i['n'])[:3]
            peak = mm['p25'] < hi and mm['p75'] >= lo
            cls = f'rh-row rh-mrow{" rh-pk" if peak else ""}'
            tag = '<i class="rh-tag">Most reports</i>' if peak else ''
            if not here:
                rows += f'<div class="{cls} rh-none" data-lo="{lo}" data-hi="{hi}"><div class="rh-mr0"><span><b>{lab}</b><small>No top problem peaks here</small></span>{tag}</div></div>'
                continue
            li = ''.join(f'<li><b>{_rhe(i["nm"])}</b><small>{i["n"]:,} complaint{"s" if i["n"] != 1 else ""} · mostly {_rh_k(i["a"])}–{_rh_k(i["b"])}</small></li>' for i in here)
            rows += (f'<details class="{cls}" data-lo="{lo}" data-hi="{hi}"><summary><span><b>{lab}</b><small>{_rhe(" · ".join(i["nm"] for i in here[:2]))}</small></span>{tag}</summary>'
                     f'<div class="rh-in"><ul class="rh-ml">{li}</ul></div></details>')
        new = (f'<div class="cpl-b ymg rd2-mg rh rh-mg rh-mgy">{RH_CSS}{rest}{head}{box}<p class="rh-ml-h">What peaks at each mileage</p><div class="rh-rows">{rows}</div>'
               + (f'<details class="rh-row rh-fold"><summary><span><b>Each problem&#39;s range</b></span></summary><div class="rh-in">{chart}</div></details>' if chart else '')
               + f'{info}{RH_JS}</div>')
        return doc[:k] + new + doc[e:]
    new = (f'<div class="cpl-b ymg rd2-mg rh rh-mg">{RH_CSS}{rest}{head}{info}{box}<h2 class="rh-h">What to ask about, by miles</h2><div class="rh-bands">{cards}</div>'
           + (f'<details class="rh-row rh-fold"><summary><span><b>Each problem&#39;s range</b></span></summary><div class="rh-in">{chart}</div></details>' if chart else '')
           + f'{RH_JS}</div>')
    return doc[:k] + new + doc[e:]

# ---------------------------------------------------------------- the hook
_RH_PERF = _rhre.compile(r'/(?:cars|jdm)/([^/]+)/problems/')
_RH_YEARMI = _rhre.compile(r'/cars/(.+?)/(\d{4})/mileage/')
_RH_YEAR = _rhre.compile(r'/cars/(.+?)/(\d{4})/')
def _rh_step(name, fn, doc):
    try: return fn(doc)
    except Exception as ex: _rh_warn(name, ex); return doc
def RH_HOOK(path, doc):
    m = _rhre.fullmatch(r'/(motorcycles|supercars|planes)/[^/]+/(recalls|repairs)/', path)
    if m:
        kind = {'motorcycles': 'moto', 'supercars': 'super', 'planes': 'plane'}[m.group(1)]
        if m.group(2) == 'recalls' and kind != 'plane': return _rh_step('recalls', lambda d: rh_recalls(path, d, 'bike' if kind == 'moto' else 'car'), doc)
        if m.group(2) == 'repairs': return _rh_step('repairs', lambda d: rh_repairs(path, d, kind), doc)
        return doc
    if _RH_PERF.fullmatch(path) and 'class="pf-iss"' in doc: return _rh_step('perf', lambda d: rh_perf(path, d), doc)
    m = _RH_YEARMI.fullmatch(path)
    if m: return _rh_step('mileage', lambda d: rh_mileage(path, d, m.group(1), int(m.group(2))), doc)
    m = _RH_YEAR.fullmatch(path)   # 12-02: the band rows on the year page itself (its /mileage/ page is noindex now: sub_pages.SUB_FOLD_KEYS)
    if m and 'class="cpl-b ymg rd2-mg"' in doc: return _rh_step('mileage-y', lambda d: rh_mileage(path, d, m.group(1), int(m.group(2)), year=True), doc)
    return doc

# runs after every rd1201 / rd1201b step on the same page
if 'RD_HOOK' in globals() and not getattr(RD_HOOK, '_rh', False):
    _RD12_HOOK = RD_HOOK
    def RD_HOOK(path, doc): return RH_HOOK(path, _RD12_HOOK(path, doc))
    RD_HOOK._rh = True
    RD_HOOK._rd2 = True
