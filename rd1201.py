# 12-01 sitewide redesign (Elijah approved the 16 mockups from the 2001 Civic audit: 3 Lemon Index/mockups/civic-2001-redesign-1201/,
# audit in ../audit-civic-2001-1201/audit.md, "deploy these new page styles"). exec'd by build.py after vis_fixes.py; RD_HOOK(path, doc)
# runs LAST in page() (after the date hash, so none of this moves a page's date). Every number comes from the data the page already uses;
# a section with no data for a car/year keeps its honest empty state or is left out. Styles: assets/rd.css.
#
# Phase 1 (this file):
#   #1  year page top: the answer paragraph under the score -> 3 number tiles (Complaint Score, recalls vs the typical car of that year,
#       private-seller value) + the "worst <model> year for transmissions" card (only when the year IS the model's worst transmission
#       year AND at least 2x the model's median year, with 20+ complaints: data/trans.json, the same numbers as /cars/<id>/transmission/).
#       The "Partial score" line stays: one plain line under the score that opens its (i) (no amber warning icon).
#   #3  What breaks most: ranked cards, repair $ as the hero (rd_cost), a 0-200K mileage band, the caveat behind one (i)
#   #6  How these estimates work: one line + (i) with 3 short parts, and a 3-pill confidence legend
#   #8  Engines & versions card: the year's engine(s) + up to 4 number tiles + "Every <model> engine"
#   #11 Ask the seller: up to 4 short question cards (recalls grouped by system, recall ids in an (i)), bulletin titles cleaned (rd_tsb)
#   #12 Quick answers: each question gets its number first (the full sentence stays under it, and in the FAQ schema)
#   #13 In owners' words: quotes grouped under the top 3 problems, 2-line clamp + "more", "No owner quote on file yet."
#   #14 model page Problems & repairs: full-width rows with the typical bill, the top engine code, 2 full-width buttons
#   data: ONE number per thing on a year page and its sub pages (rd_cost: repair cost; price table "most common" row = the card's value;
#         fuel per month everywhere; the Lemon Score verdict leads, the Complaint Score is a number "(100 = average)")
#   bugs: rest.js loaded twice ("What did you pay?" opened and closed), #youtube / #eng-* / #y<year> anchors
import re as _rdre, html as _rdh, statistics as _rdst, os as _rdos, json as _rdj

RD_V = '1'
RD_CSS = f'<link rel="stylesheet" href="/assets/rd.css?v={RD_V}">'
_rde = lambda s: _rdh.escape(str(s), quote=True)
_RD_I = '<svg aria-hidden="true" focusable="false" width="16" height="16"><use href="/assets/ic.svg?v=1#info"></use></svg>'
_RD_GO = ('<svg class="rd-go" aria-hidden="true" focusable="false" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
          'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>')
_RD_EST = '<i class="rd-est">EST</i>'
_RD_WARN = set()
def _rd_warn(k, e):
    if k not in _RD_WARN: _RD_WARN.add(k); print(f'rd1201: {k} skipped ({type(e).__name__}: {e})')

def _rd_usd(v):
    v = max(0, v); v = round(v / 10) * 10 if v < 1000 else round(v / 50) * 50
    return f'${v:,.0f}'
def _rd_rng(a, b):
    A, B = _rd_usd(a), _rd_usd(b)
    return A if A == B else f'{A}–{B}'   # the site's range style (repair_est / repair_costs: $2,350–$3,800)
def _rd_ii(label_html, body_html, cls=''):
    """one line that opens a short explanation under it (the 11-25 (i) rule: what it is / when it's bad / where it comes from)"""
    return (f'<details class="rd-ii{" " + cls if cls else ""}"><summary><span>{label_html}</span><span class="rd-iic">{_RD_I}</span></summary>'
            f'<div class="rd-iib">{body_html}</div></details>')
def _rd_fv(fid, y):
    f = FY.get(fid)
    return (f, next((v for v in f['years'] if v['y'] == y), None)) if f else (None, None)
def _rd_short(f):
    n = QN(f); b = (BYNAME.get(f['name']) or {}).get('brand') or n.split(' ')[0]
    return n[len(b) + 1:] if n.startswith(b + ' ') else n
def _rd_mi(n): return f'{round(n / 1000):,}K' if n >= 1000 else f'{n:,}'

# ---------- one number per thing ----------
def rd_fuel_mo(m):
    """fuel per month: the EPA yearly fuel cost (middle of its range) / 12, the Lemon Score's own fuel number"""
    return _rdst.mean(m['cost']) / 12 if m and m.get('cost') else None

_RD_AREA = {'Transmission': 'transmission-replacement', 'Airbags': 'airbag-module', 'Steering': 'steering-rack', 'Brakes': 'brakes', 'Hybrid / EV battery': 'hybrid-battery'}
_RD_SLUG_AREA = {s: a for a, s in _RD_AREA.items()}
_RD_CC = {}
def rd_cost(fid, y, slug):
    """THE repair cost for this repair on this model year, used everywhere on the year page and its sub pages:
    1. what owners paid, where the Repairs estimate says owner bills lead (repair_est.py 'o' rows, this generation's bills)
    2. else this generation's owner bills for the matching area (repair_costs.py, 5+ bills)
    3. else the estimate at $140/h (labor hours x rate + parts).  -> {lo, hi, kind: paid|est, n} or None"""
    k = (fid, y, slug)
    if k in _RD_CC: return _RD_CC[k]
    r = None
    try:
        gid = REST.gen_for(fid, y)
        if gid:
            g = REST._data()['gens'][gid]; ok = [z for z in g['r'].get(slug) or [] if z[5] != 'X']
            o = next((z for z in ok if z[7] == 'o' and z[8]), None)
            if o: r = dict(lo=o[10], hi=o[11], kind='paid', n=o[8])
            elif slug in _RD_SLUG_AREA:
                a = next((a for a in RCQ.areas(fid, g['sy'][0], g['sy'][1]) if a[0] == _RD_SLUG_AREA[slug] and a[1] >= RCQ.MIN_N), None)
                if a: r = dict(lo=a[2], hi=a[4], kind='paid', n=a[1])
            if not r and ok:
                lo, hi = REST._span(ok, REST.RATE()); r = dict(lo=lo, hi=hi, kind='est', n=0)
    except Exception as e: _rd_warn('rd_cost', e)
    _RD_CC[k] = r; return r
def _rd_cost_sub(c):
    return f'what owners paid · {c["n"]} bill{"" if c["n"] == 1 else "s"}' if c['kind'] == 'paid' else f'estimate at $140/hour {_RD_EST}'

# recall count of the typical car of the same model year (every car we score)
_RD_RMED = {}
def _rd_rmed(y):
    if y not in _RD_RMED:
        ns = []
        for f in YEARS:
            if any(v['y'] == y for v in f['years']):
                x = extra(f['id'], y)
                if isinstance(x.get('recalls'), list): ns.append(len(x['recalls']))
        _RD_RMED[y] = _rdst.median(ns) if len(ns) >= 10 else None
    return _RD_RMED[y]

def rd_worst(fid, y):
    """the year is the model's worst transmission year (complaints per 100,000 sold, data/trans.json, as /cars/<id>/transmission/),
    clearly: 2x+ the model's median year, 20+ complaints, 5+ rated years. Else None."""
    f = FY.get(fid); td = TR.get(fid) or {}
    if not f or not td: return None
    rated = [(v['y'], td[str(v['y'])]) for v in f['years'] if not v.get('early') and (td.get(str(v['y'])) or {}).get('rate') is not None]   # 2023+ years are still filling up: not in the median
    if len(rated) < 5: return None
    wy, wd = max(rated, key=lambda t: t[1]['rate'])
    if wy != y or wd.get('n', 0) < 20: return None
    med = _rdst.median(d['rate'] for _, d in rated)
    if not med or wd['rate'] < 2 * med: return None
    return dict(rate=wd['rate'], med=med, x=wd['rate'] / med, n=wd['n'], url=f'/cars/{fid}/transmission/')
def _rd_x(x): return f'{x:.0f}×' if x >= 10 else (f'{x:.1f}'.rstrip('0').rstrip('.') + '×')
def _rd_rate(r): return ('%.1f' % r).rstrip('0').rstrip('.')
def _rd_hook(f, y, w, cls='rd-hook'):
    sh = _rde(_rd_short(f))
    return (f'<a class="{cls}" href="{w["url"]}"><span class="rd-hk-t">Worst {sh} year for transmissions</span>{_RD_GO}'
            f'<span class="rd-hk-n"><b>{_rd_rate(w["rate"])}</b><small>transmission complaints per 100,000 sold · <b>{_rd_x(w["x"])}</b> the typical {sh} year</small></span></a>')

# ---------- #1 year page top ----------
def rd_top(fid, y):
    f, v = _rd_fv(fid, y)
    if not v: return ''
    x = extra(fid, y); tiles = []
    if v.get('ok') and v.get('li') is not None and not v.get('early'):
        tiles.append(f'<div class="rd-tile"><b class="{band(v["li"])[0]}">{round(v["li"])}</b><small>Complaint Score<br>100 = average</small></div>')
    rc = x.get('recalls')
    if isinstance(rc, list):
        med = _rd_rmed(y); n = len(rc)
        cls = 'bad' if med is not None and n >= max(med * 1.5, med + 3) else ''
        tiles.append(f'<a class="rd-tile" href="{CARU(f, y)}recalls/"><b class="{cls}">{n}</b><small>recall{"" if n == 1 else "s"}' + (f'<br>typical {med:g}' if med is not None else '') + '</small></a>'
                     if _rdos.path.exists(f'{OUT}{CARU(f, y)}recalls/index.html') or (CARU(f, y) + 'recalls/') in LG else
                     f'<div class="rd-tile"><b class="{cls}">{n}</b><small>recall{"" if n == 1 else "s"}' + (f'<br>typical {med:g}' if med is not None else '') + '</small></div>')
    ap = PRICEBOX.at_price(fid, y)
    if ap: tiles.append(f'<div class="rd-tile rd-tw"><b>{PRICEBOX._rng(ap[0], ap[1])}</b><small>private<br>seller</small></div>')   # the price box's own style
    w = rd_worst(fid, y)
    if not tiles and not w: return ''
    return (f'<div class="rd-top">{RD_CSS}' + (f'<div class="rd-tiles rd-t{len(tiles)}">{"".join(tiles)}</div>' if tiles else '')
            + (_rd_hook(f, y, w) if w else '') + '</div>')

# ---------- #3 What breaks most ----------
def _rd_fail_list(fid, y):
    d = (TOPF.get(fid) or {}).get(str(y))
    if not d: return None, []
    tops = d['top']; names = {t['t'] for t in tops}
    if names & {'A/C compressor', 'A/C condenser'}: tops = [t for t in tops if t['t'] != 'A/C blowing warm air']
    return d, tops[:3]
def rd_fails(fid, y):
    f, v = _rd_fv(fid, y)
    d, tops = _rd_fail_list(fid, y)
    if not tops: return None
    w = rd_worst(fid, y); out = []
    for i, t in enumerate(tops):
        mi = t.get('mi'); c = t.get('cost'); slug = LS_FAIL.get(t['t'])
        if t['t'] in TOPF_SYMPTOM: money = '<p class="rd-m rd-mute">No typical bill</p><small>no single fix owners name</small>'
        else:
            rc = rd_cost(fid, y, slug) if slug else None
            if rc: money = f'<p class="rd-m">{_rd_rng(rc["lo"], rc["hi"])}</p><small>one repair · {_rd_cost_sub(rc)}</small>'
            elif c: money = f'<p class="rd-m">{_rd_rng(c[0], c[2])}</p><small>one repair · what owners paid · {c[3]} bill{"" if c[3] == 1 else "s"}</small>'
            else: money = '<p class="rd-m rd-mute">No bills yet</p><small>owners haven&#39;t named a price</small>'
        bandh = ''
        if mi:
            lo, hi = min(mi[0], 200000), min(mi[2], 200000)
            bandh = (f'<div class="rd-band" aria-hidden="true"><i style="left:{lo / 2000:.1f}%;width:{max(1.5, (hi - lo) / 2000):.1f}%"></i></div>'
                     f'<div class="rd-axis"><span>0</span><span>mostly {_rd_mi(mi[0])}–{_rd_mi(mi[2])} mi</span><span>200K</span></div>')
        hk = ''
        if w and _rdre.search(r'transmission|torque converter', t['t'], _rdre.I):
            hk = f'<a class="rd-fl" href="{w["url"]}">Worst {_rde(_rd_short(f))} year for transmissions{_RD_GO}</a>'; w = None
        out.append(f'<li class="rd-card"><div class="rd-ch"><b><span>{i + 1}</span>{_rde(t["t"])}</b><small>{t["n"]:,} complaint{"" if t["n"] == 1 else "s"}</small></div>'
                   f'<div class="rd-money">{money}</div>{bandh}{hk}</li>')
    cap = (f'Specific parts named in the {d["all"]:,} owner complaints filed with NHTSA (all dates). Miles: the odometer owners typed in (middle half). '
           'Cost: the same repair as on the Repairs page (what owners paid where enough bills exist, else our estimate). Owners&#39; reports, not confirmed defects.')
    return f'{RD_CSS}{_rd_ii(f"From {d["all"]:,} owner complaints", f"<p>{cap}</p>", "rd-sub")}<ol class="rd-fails">{"".join(out)}</ol>'

# ---------- #13 In owners' words ----------
_RD_KW = [(r'transmission|torque converter|shift|gear|cvt|clutch', r'transmission|shift|gear|slipp|torque converter|\bcvt\b|clutch'),
          (r'airbag', r'air ?bag|\bsrs\b'), (r'stall', r'stall|shut(s|ting)? (off|down)|died while|dies while'), (r'brake', r'brake'),
          (r'steer', r'steer'), (r'a/c|air condition', r'\ba/?c\b|air condition|compressor|condenser'), (r'coolant|overheat|water pump|radiator', r'coolant|overheat|radiator|water pump'),
          (r'fuel pump', r'fuel pump'), (r'battery|alternator|electrical', r'battery|alternator|electrical'), (r'light', r'light'),
          (r'window', r'window'), (r'camera', r'camera'), (r'radio|screen|infotainment', r'radio|screen|display|infotainment'),
          (r'oil|engine', r'engine|\boil\b'), (r'rust|frame|corrosion', r'rust|frame|corro'), (r'door', r'door'), (r'turbo', r'turbo'),
          (r'ball joint|control arm|strut|shock|suspension', r'ball joint|control arm|strut|shock|suspension'), (r'seat ?belt', r'seat ?belt'),
          (r'ignition|misfire|coil', r'misfire|coil|ignition'), (r'throttle|power', r'throttle|power|accelerat'), (r'phantom|collision', r'collision|phantom|automatic (emergency )?brak')]
def _rd_kw(title):
    for pat, kw in _RD_KW:
        if _rdre.search(pat, title, _rdre.I): return _rdre.compile(kw, _rdre.I)
    return _rdre.compile(_rdre.escape(title.split()[0].lower()), _rdre.I)
def _rd_sent(t):
    t = _rdre.sub(r'\s*\*[A-Z]{1,3}\b\s*$', '', ' '.join((t or '').split())).strip()
    if sum(ch.isupper() for ch in t) > sum(ch.islower() for ch in t):
        t = t.lower(); t = _rdre.sub(r'(^|[.!?]\s+)([a-z])', lambda m: m.group(1) + m.group(2).upper(), t)
        t = _rdre.sub(r'\bi\b', 'I', t)
    t = _rdre.sub(r',(?=\S)', ', ', t)
    return t
def rd_words(fid, y):
    f, v = _rd_fv(fid, y)
    _, tops = _rd_fail_list(fid, y)
    if not v or not tops: return None
    pool = [(_rd_sent(q['text']), q.get('odi')) for q in (v.get('quotes') or []) if q.get('text')]
    pool += [(_rd_sent(q), None) for q in ((TR.get(fid) or {}).get(str(y)) or {}).get('q') or []]
    used = set(); nm = _rde(f'{y} {SNM(f)}'); parts = []; k = 0
    for t in tops:
        kw = _rd_kw(t['t']); qs = []
        for txt, odi in pool:
            if txt in used or len(txt) < 25 or not kw.search(txt): continue
            used.add(txt); qs.append((txt, odi))
            if len(qs) == 2: break
        parts.append(f'<h3 class="rd-wh">{_rde(t["t"])}</h3>')
        if not qs: parts.append('<p class="rd-none">No owner quote on file yet.</p>')
        for txt, odi in qs:
            k += 1
            parts.append(f'<blockquote class="rd-q"><input type="checkbox" id="rdq{k}" class="rd-qx" hidden><p>&ldquo;{_rde(txt)}&rdquo;</p>'
                         + (f'<label for="rdq{k}" class="rd-qm">more</label>' if len(txt) > 110 else '')
                         + f'<cite>{nm} owner · NHTSA complaint{" " + _rde(odi) if odi else ""}</cite></blockquote>')
    return f'{RD_CSS}<div class="rd-words"><p class="rd-sub">{nm} owners, grouped by the problems owners name most</p>{"".join(parts)}</div>'

# ---------- #11 Ask the seller ----------
_RD_TSB_PRE = _rdre.compile(r'^\W*(?:(?:subject|re|regarding|information|info|topic|concern|condition|summary)\b(?:\s+(?:on|of|about|regarding|for))*\s*[:\-–]?\s*)+', _rdre.I)
_RD_TSB_BAD = _rdre.compile(r'\b(bulletin|this (?:preliminary )?information|purpose|provides|announces|procedure|revision notice|if you are|sku|kit with|campaign|program number|'
                            r'labor|warranty|technician|dealer|service manual|part number|diagnos|scan tool|reprogram|software|calibration|update|inspection)\b', _rdre.I)
def rd_tsb(t, f=None):
    """a carmaker bulletin title as a plain 3-9 word line, or None when it can't be made one ("Subject on regarding civic rear main oil
    seal leaks" -> "Rear main oil seal leaks")"""
    t = clean_tsb(t) if t else None
    if not t: return None
    t = t.rstrip('…').strip()
    t = _RD_TSB_PRE.sub('', t)
    if f is not None:   # the car's own name says nothing on its own page ("civic rear main oil seal leaks")
        for w in sorted({*SNM(f).split(), *f['name'].split()}, key=len, reverse=True):
            if len(w) > 2: t = _rdre.sub(rf'(?i)^(?:{_rdre.escape(w)}\s+)+', '', t)
        t = _rdre.sub(r'(?i)^(?:some|certain|the)\s+(?:\w+\s+){0,3}?(?:vehicles|models|cars|trucks)\s+', '', t)
    t = _rdre.sub(r'(?i)^(?:we|\w+)(?:\s+(?:are|is|have been|has been|were))?\s+(?:getting|receiving|seeing)\s+(?:some\s+)?(?:reports|complaints)\s+(?:of|that|about)\s+(?:the\s+|a\s+)?', '', t)
    t = _rdre.sub(r'(?i)^some\s+(?:customers|owners|drivers)\s+may\s+(?:notice|experience|report|complain(?:\s+of|\s+about)?)\s+(?:that\s+|a\s+|an\s+|the\s+)?', '', t)
    if _RD_TSB_BAD.search(t): return None
    if _rdre.search(r'\b(?:19|20)\d\d\b|model years?\b|^(?:some|certain)\b', t, _rdre.I): return None   # "Some 2019 2022 model year Avalon ...": about other cars
    for cut in (r'\s+-\s+', r',\s+', r'\s+(?:when|while|during|on vehicles|on some|after|before|due to|caused by|resulting in|because)\s+'):
        if len(t) > 60:
            h = _rdre.split(cut, t, maxsplit=1, flags=_rdre.I)[0]
            if len(h) >= 12: t = h
    t = _rdre.sub(r'(\s+(from|on|in|when|while|at|with|and|or|to|the|a|an|of|that|during|after|before|and/or))+$', '', t, flags=_rdre.I).strip(' ,.;:-/')
    if len(t) < 12 or len(t) > 75 or len(t.split()) < 2: return None
    return t[0].upper() + t[1:]

_RD_ASK = [   # complaint area (NHTSA part, NICE) -> a short question + what to ask for
    (r'transmission|power train|drivetrain', 'Does it slip, or shift hard or late?', 'ask for transmission fluid records', 'transmission-replacement'),
    (r'^engine', 'Any oil leaks, burning or a check-engine light?', '', ''), (r'airbag', 'Is the airbag light off?', '', 'airbag-module'),
    (r'electrical', 'Do all the lights, locks and gauges work?', '', ''), (r'brake', 'Do the brakes feel firm and quiet?', '', 'brakes'),
    (r'steering', 'Any steering noise, pull or stiffness?', '', 'steering-rack'), (r'suspension', 'Any clunks over bumps?', '', ''),
    (r'fuel', 'Does it start easily and idle smoothly?', '', ''), (r'air condition|a/c|heat', 'Does the A/C blow cold?', '', ''),
    (r'light', 'Do all the headlights and taillights work?', '', ''), (r'rust|corrosion', 'Any rust underneath?', '', ''), (r'structure|body', 'Any body, frame or hood latch problems?', '', ''),
    (r'forward collision|lane|automatic emergency', 'Any false braking or warning alerts?', '', ''), (r'back ?over|camera', 'Does the backup camera work?', '', 'backup-camera'),
    (r'seat ?belt', 'Do all seat belts latch and pull back?', '', ''), (r'visibility|wiper', 'Do the wipers and defroster work?', '', ''),
    (r'speed control|cruise', 'Does the cruise control work?', '', ''), (r'wheel|tire', 'Any vibration at highway speed?', '', ''),
    (r'latch|lock|door', 'Do the doors lock and latch properly?', '', ''), (r'hybrid|battery|propulsion', 'Any warning lights on the dash?', '', 'hybrid-battery')]
def _rd_card(q, sub, info='', href=''):
    """one question card; info = an (i) line inside the card (a details can't sit inside a link, so the link wraps the words only)"""
    inner = f'<small class="rd-ak">Ask the seller</small><b>{q}</b>' + (f'<span class="rd-as">{sub}</span>' if sub else '')
    inner = f'<a class="rd-aa" href="{href}">{inner}{_RD_GO}</a>' if href else inner
    return f'<li class="rd-ask{" rd-al" if href else ""}">{inner}{info}</li>'
def _rd_sys1(n):   # "airbags recalls" -> "airbag recalls", "seat belts" -> "seat belt"
    return _rdre.sub(r'(?<!s)s$', '', n) if n.endswith('s') and not n.endswith('ss') else n
_RD_STEM = lambda t: _rdre.sub(r'[^a-z]', '', (t or '').lower())
def rd_ask(fid, y, doc=''):
    f, v = _rd_fv(fid, y)
    if not v: return None
    x = extra(fid, y); x2 = X2.get(fid, {}).get(str(y), {}); out = []; seen = set()
    rs = x.get('recalls') or []
    # the car's own recalls: NHTSA campaign ids with a V (vehicle); E = add-on equipment sold for it (aftermarket lamps, glass), T = tires,
    # C = child seats. Those don't say anything about this car, so they don't lead the seller questions (they stay on the Recalls page).
    vr = [r for r in rs if len(r.get('id') or '') > 2 and r['id'][2] == 'V'] or ([] if any(len(r.get('id') or '') > 2 for r in rs) else rs)
    inv = [i for i in x2.get('inv', []) if i.get('open')]
    if vr:
        by = {}
        for r in vr: by.setdefault(RPART(r['part']), []).append(r)
        vague = lambda n: _rdre.fullmatch(r'(?:equipment|other|unknown|vehicle|equipment adaptive/mobility)\b.*', n, _rdre.I) is not None
        sysn, grp = max(by.items(), key=lambda kv: (not vague(kv[0]), len(kv[1]), kv[0]))
        sy1 = _rd_sys1(_rdre.split(r'\s*(?:&|,)\s*', sysn)[0]); st = _RD_STEM(sy1)[:6]   # "transmission & drivetrain" -> "transmission"
        if vague(sysn):   # no named system to ask about: every recall, plainly
            sy1, st = '', ''
            q = f'Were all {len(vr)} recalls done?' if len(vr) > 1 else 'Was the recall done?'; grp = vr
            sub = f'{len(rs)} recalls in all' if len(rs) > len(vr) else ''
        else:
            q = (f'Were the {_rde(sy1)} recalls done?' if len(grp) > 1 else f'Was the {_rde(sy1)} recall done?')
            sub = f'{len(grp)} {_rde(sy1)} recall{"s" if len(grp) > 1 else ""}' + (f' · {len(rs)} in all' if len(rs) > len(grp) else '')
        ivs = [i for i in inv if st and st in _RD_STEM((i.get('subject') or '') + (i.get('part') or ''))]
        if ivs: sub += (' · ' if sub else '') + 'NHTSA investigation still open'
        ids = ', '.join(_rde(r['id']) for r in grp[:8]) + (f' and {len(grp) - 8} more' if len(grp) > 8 else '')
        ivt = ''.join(f' Open NHTSA investigation {_rde(i["id"])}: {_rde((i.get("subject") or "").rstrip("."))}.' for i in ivs[:2])
        info = _rd_ii('Recall numbers', f'<p>{ids}. Recall repairs are free at any dealer: check the VIN, or ask for the dealer printout.{ivt}</p>', 'rd-ai')
        out.append(_rd_card(q, sub, info, '/vin/')); seen.add('recall')
        for pat, *_ in _RD_ASK:   # its top-complaint question would ask about the same system again
            if _rdre.search(pat, sysn, _rdre.I): seen.add(pat)
        inv = [i for i in inv if i not in ivs]
    if inv:
        s = (inv[0].get('subject') or inv[0].get('part') or '').strip().rstrip('.')
        if s: out.append(_rd_card(f'Has it had this problem: {_rde(s[0].lower() + s[1:])}?', 'NHTSA investigation still open'))
    for i, (p, k) in enumerate((v.get('parts') or [])[:3]):
        nm = NICE(p)
        for pat, q, ask, slug in _RD_ASK:
            if _rdre.search(pat, nm, _rdre.I) and pat not in seen:
                seen.add(pat)
                if pat.startswith('transmission'):
                    txt = ' '.join([s for s in (x2.get('tsb') or {}).get('top', []) if s] + [q_.get('text', '') for q_ in v.get('quotes') or []] + [r.get('summary', '') for r in rs])
                    if _rdre.search(r'\bCVT\b|continuously variable', txt, _rdre.I): q, ask = 'Any CVT shudder, whine or slipping?', 'ask for CVT fluid records'
                c = rd_cost(fid, y, slug) if slug else None
                sub = ' · '.join(z for z in (('#1 problem on this car' if i == 0 else f'{k}% of owner complaints'), ask,
                                             (f'{_rd_rng(c["lo"], c["hi"])} ' + ('owners paid' if c['kind'] == 'paid' else _RD_EST) if c else '')) if z)
                out.append(_rd_card(q, sub)); break
        if len(out) >= 3: break
    tl = [t for t in (rd_tsb(z, f) for z in (x2.get('tsb') or {}).get('top', []) if sc_line_ok(fid, z)) if t]
    if tl and len(out) < 4:
        t = tl[0]; nmz = REST._data()['names']
        def _hit(n):   # every word of the repair's name is in the bulletin title ("Rear main seal" in "Rear main oil seal leaks")
            ws = [w for w in _rdre.findall(r'[a-z0-9/]+', _rdre.sub(r'\s*\(.*\)|\s+(or|and) .*', '', n).lower()) if len(w) > 2 and w not in ('replacement', 'repair')]
            if len(ws) == 1 and len(ws[0]) < 7: return False   # one short word ("Brake repair") is too loose: "brake indicator blinking" isn't a brake job
            return bool(ws) and all(_rdre.search(r'\b' + _rdre.escape(w), t.lower()) for w in ws)
        slug = next((s for s, n in sorted(nmz.items(), key=lambda kv: -len(kv[1])) if _hit(n)), None)
        c = rd_cost(fid, y, slug) if slug else None
        out.append(_rd_card(f'{_rde(t)}: was it fixed?', f'{_rde(MAKER(f["name"]))} told dealers about it' + (f' · {_rd_rng(c["lo"], c["hi"])} ' + ('owners paid' if c['kind'] == 'paid' else _RD_EST) if c else '')))
    if not out: return None
    cl = _rdre.search(r'href="(/checklist/[a-z0-9-]+/)"', doc)
    cta = (f'<a class="rd-cta" href="{cl.group(1)}"><span><b>Full checklist at the car</b><small>Every check for this generation, in order</small></span>{_RD_GO}</a>' if cl else '')
    return f'{RD_CSS}<ul class="rd-asks">{"".join(out[:4])}</ul>{cta}'

# ---------- #12 Quick answers ----------
def _rd_qa_short(f, v, y, x, q):
    """(big, line, cls) for one Quick answers question, from the page's own numbers, or None"""
    n = SNM(f); sh = _rd_short(f); m = x.get('mpg')
    if _rdre.match(r'Is the \d{4} .* reliable\?', q):
        s = LS_YR(f['id'], y)
        if s and not v.get('early'):
            cls, word = ls_band(s)
            return str(s), f'{word.lower()} · Complaint Score {round(v["li"])} (100 = average)' if v.get('ok') else word.lower(), cls
        if v.get('ok'): return str(round(v['li'])), 'Complaint Score (100 = average)', band(v['li'])[0]
        return None
    if _rdre.match(r'What are the most common', q) and v.get('parts'):
        ps = v['parts']; return NICE(ps[0][0]).capitalize(), ' · '.join([f'{ps[0][1]}%'] + [f'{NICE(p)} {k}%' for p, k in ps[1:3]]), ''
    if _rdre.match(r'How many recalls', q) and isinstance(x.get('recalls'), list):
        rc = x['recalls']; med = _rd_rmed(y)
        return str(len(rc)), ('free at any dealer' + (f' · typical {med:g}' if med is not None else '')) if rc else 'none on record', 'bad' if med is not None and len(rc) >= max(med * 1.5, med + 3) else ''
    if _rdre.match(r'What gas mileage', q) and m and m.get('comb'):
        c = m['comb']; return (f'{c[0]}' if c[0] == c[1] else f'{c[0]}–{c[1]}'), 'mpg combined, EPA', ''
    if _rdre.match(r'Is the \d{4} .* safe\?', q) and (x.get('safety') or {}).get('best'):
        return f'{x["safety"]["best"]}/5', 'NHTSA stars overall, best version', ''
    if _rdre.match(r'At what mileage', q) and (x.get('miles') or {}).get('p25') is not None:
        mm = x['miles']; return f'{_rd_mi(mm["p25"])}–{_rd_mi(mm["p75"])}', 'miles, most complaints', ''
    if _rdre.match(r'Does the .* transmission problems', q) and v.get('parts'):
        tr = next((k for p, k in v['parts'] if 'transmission' in p or 'power train' in p), None)
        w = rd_worst(f['id'], y)
        if tr: return f'{tr}%', 'of owner complaints' + (f' · worst {sh} year for it' if w else ''), 'bad' if w else ''
        return 'Not top 5', 'not among its top complaint areas', ''
    if _rdre.search(r'cost in fuel', q) and m and m.get('cost'):
        return _rd_usd(rd_fuel_mo(m)), 'a month, EPA', ''
    if _rdre.match(r'What engines', q) and m and m.get('engines'):
        es = m['engines']; return es[0].split(',')[0], ('the only engine' if len(es) == 1 else f'+{len(es) - 1} more'), 'rd-qs'
    mm = _rdre.match(r'(?:What|Is there a better) .* year (?:is )?better than the (\d{4})\?', q)
    if mm or _rdre.match(r'Is there a better', q):
        nb, how = near_pick(f, y)
        if nb and how in ('near', 'model'): return str(nb['y']), (f'nearby, Complaint Score {round(nb["li"])}' if how == 'near' else f'fewest complaints, Complaint Score {round(nb["li"])}'), 'good'
        if how == 'self': return str(y), 'fewest complaints nearby', 'good'
    return None

def _rd_q1(f, v, y, txt_html):
    """Q1 'Is the <y> <car> reliable?': the Lemon Score verdict leads; the Complaint Score is a number, with no verdict word of its own"""
    s = LS_YR(f['id'], y)
    if not s or v.get('early') or not v.get('ok'): return None
    word = ls_band(s)[1]
    rest = _rdre.split(r'lower is better\)\.\s*', txt_html, maxsplit=1)
    tail = rest[1] if len(rest) == 2 else ''
    return (f'{word}: Lemon Score {s} out of 100 (50 = the middle car). Owners filed {v["n"]:,} complaints with NHTSA in its first 3 years: '
            f'Complaint Score {round(v["li"])} (100 = average, lower is better).' + (' ' + tail if tail else ''))

def _rd_fuel_ans(m):
    mo = rd_fuel_mo(m)
    return f'About {_rd_usd(mo)} a month in fuel, by the EPA&#39;s current estimate (15,000 miles a year).' if mo else None

_RD_QA = _rdre.compile(r'<details class="qa"><summary><h3 class="qh">(.*?)</h3></summary>\s*<p>(.*?)</p></details>', _rdre.S)
def rd_qa(fid, y, doc):
    f, v = _rd_fv(fid, y)
    if not v: return doc
    x = extra(fid, y); fixes = {}
    def one(mm):
        q, a = mm.group(1), mm.group(2); ql = _rdh.unescape(_rdre.sub(r'<[^>]+>', '', q))
        if _rdre.match(r'Is the \d{4} .* reliable\?', ql):
            na = _rd_q1(f, v, y, a)
            if na: fixes[ql] = na; a = na
        if _rdre.search(r'cost in fuel a year', ql):
            na = _rd_fuel_ans(x.get('mpg'))
            if na:
                nq = q.replace('cost in fuel a year', 'cost in fuel a month'); fixes[ql] = (nq, na); q, a = nq, na
                ql = ql.replace('a year', 'a month')
        sh = None
        try: sh = _rd_qa_short(f, v, y, x, ql)
        except Exception as e: _rd_warn('qa_short', e)
        num = (f'<span class="rd-qa"><b class="{sh[2]}">{_rde(sh[0])}</b><small>{_rde(sh[1])}</small></span>' if sh else '')
        return f'<details class="qa rd-qd"><summary><h3 class="qh">{q}</h3>{num}</summary><p>{a}</p></details>'
    k = doc.find('<section class="yc yqa">')
    if k < 0: return doc
    e = doc.find('</section>', k)
    doc = doc[:k] + _RD_QA.sub(one, doc[k:e]).replace('<section class="yc yqa">', f'<section class="yc yqa rd-qas">{RD_CSS}', 1) + doc[e:]
    if fixes:   # the FAQ schema says the same as the page
        def ld(mm):
            try: j = _rdj.loads(mm.group(1))
            except ValueError: return mm.group(0)
            if j.get('@type') != 'FAQPage': return mm.group(0)
            for it in j.get('mainEntity', []):
                fx = fixes.get(it.get('name'))
                if fx is None: continue
                if isinstance(fx, tuple): it['name'] = _rdh.unescape(_rdre.sub(r'<[^>]+>', '', fx[0])); fx = fx[1]
                it['acceptedAnswer']['text'] = _rdh.unescape(_rdre.sub(r'<[^>]+>', '', fx))
            return f'<script type="application/ld+json">{_rdj.dumps(j, ensure_ascii=False)}</script>'
        doc = _rdre.sub(r'<script type="application/ld\+json">(\{"@context": "https://schema.org", "@type": "FAQPage".*?)</script>', ld, doc)
    return doc

# ---------- #8 Engines & versions card ----------
def _rd_engrank(f):
    """each engine group's YouTube rank among this model's engines (tabbed.py engine_chart's badge): {group index: (rank, of)}"""
    try:
        gs = TAB.groups(f['id']); ytr = yt_rank_map(f); sc = YTS.get(f['id']) or {}
        ysc = {yy: sc[str(yy)]['score'] for yy in ytr if str(yy) in sc}
        gm = {i: sum(ysc[yy] for yy in g['years'] if yy in ysc) / n for i, g in enumerate(gs) if (n := sum(1 for yy in g['years'] if yy in ysc))}
        return {i: (r + 1, len(gm)) for r, (i, _) in enumerate(sorted(gm.items(), key=lambda kv: -kv[1]))}
    except Exception as e: _rd_warn('engrank', e); return {}
def rd_engines(fid, y, doc_card):
    f, v = _rd_fv(fid, y)
    if not v: return None
    try: gs = TAB.groups(fid) or []
    except Exception: gs = []
    mine = [(i, g) for i, g in enumerate(gs) if y in (g.get('years') or [])]
    if not mine: return None
    x = extra(fid, y); m = x.get('mpg') or {}; sh = _rde(_rd_short(f)); tiles = []
    if m.get('comb') and not m.get('ev'):
        c = m['comb']; tiles.append(f'<div class="rd-tile"><b>{c[0] if c[0] == c[1] else f"{c[0]}–{c[1]}"}</b><small>mpg, EPA</small></div>')
    for slug, lab in ((('timing-belt', 'timing belt job'), ('timing-chain', 'timing chain job')) if len(mine) == 1 else ()):   # a generation's timing job is only this year's when it has one engine
        c = rd_cost(fid, y, slug)
        if c: tiles.append(f'<div class="rd-tile rd-tw"><b>{_rd_rng(c["lo"], c["hi"])}</b><small>{lab} {"· owners paid" if c["kind"] == "paid" else _RD_EST}</small></div>'); break
    ek = next((k for p, k in (v.get('parts') or []) if p == 'engine' or p.startswith('engine')), None)
    if ek is not None: tiles.append(f'<div class="rd-tile"><b>{ek}%</b><small>of owner complaints are engine</small></div>')
    if len(mine) == 1:
        rk = _rd_engrank(f).get(mine[0][0])
        if rk and rk[1] >= 2:
            cls = 'good' if rk[0] <= max(1, rk[1] // 4) else 'bad' if rk[0] > rk[1] - max(1, rk[1] // 4) else ''
            tiles.append(f'<div class="rd-tile"><b class="{cls}">#{rk[0]}</b><small>of {rk[1]} {sh} engines on YouTube</small></div>')
    def head(g):
        im = (g.get('img') or {}).get('src')
        return (f'<div class="rd-eh"><span><b>{_rde(g["name"])}</b><small>{_rde(g.get("code") or "")}{" · " if g.get("code") else ""}{TAB._span(g["years"])}</small></span>'
                + (f'<img src="{_rde(im)}" alt="{_rde(g["name"])} engine" width="120" height="116" loading="lazy" decoding="async">' if im else '') + '</div>')
    eu = f'/cars/{fid}/engines/'
    btn = (f'<a class="rd-btn2" href="{eu}">Every {sh} engine{_RD_GO}</a>' if _rdos.path.exists(f'{OUT}{eu}index.html') or eu in LG else '')
    sub = 'One engine in the ' + str(y) if len(mine) == 1 else f'{len(mine)} engines in the {y}'
    return (f'<div class="cpl-b rd-eng">{RD_CSS}<p class="rd-sub">{sub}</p><div class="rd-ec">{"".join(head(g) for _, g in mine[:4])}'
            + (f'<div class="rd-tiles rd-t2x">{"".join(tiles[:4])}</div>' if tiles else '') + f'{btn}</div></div>')

def _rd_div_end(doc, k):
    depth = 0
    for mm in _rdre.finditer(r'<div\b|</div>', doc[k:]):
        depth += 1 if mm.group(0) != '</div>' else -1
        if depth == 0: return k + mm.end()
    return -1

# ---------- #14 model page: Problems & repairs ----------
def rd_model_problems(fid):
    f = FY.get(fid)
    if not f or 'RC_LINKS' not in globals(): return None
    ls = RC_LINKS(fid)[:3]; sh = _rde(_rd_short(f)); rows = []
    for u, s, n in ls:
        pts = (RC_BY.get(s) or {}).get(fid) or []
        if not pts: continue
        med = _rdst.median(p[5] for p in pts)
        rows.append(f'<a class="rd-row" href="{u}"><span><b>{_rde(RC_Q(s).replace(" replacement", "").replace(" repair", ""))}</b><small>{n} owner reports</small></span>'
                    f'<span class="rd-rr"><b>{RCQ._r(med)}</b><small>typical bill</small></span></a>')
    code = ''
    if 'CM_BY_MODEL' in globals():
        xs = CM_BY_MODEL(fid)
        if xs:
            c0 = xs[0]; mean = (_cm_mean(c0['code'], c0['mk']) or {}).get('t', '') if '_cm_mean' in globals() else ''
            code = (f'<a class="rd-row rd-code" href="{CM_URL(c0["code"], fid)}"><span><small>Top engine code</small><b>{_rde(c0["code"])}</b>'
                    f'<small>{_rde(_cm_short(mean)) + " · " if mean else ""}{c0["n"]} complaints</small></span>{_RD_GO}</a>')
    if not rows and not code: return None
    how = ('<p>Typical bill: the middle of the repair bills owners named in complaints to NHTSA and said out loud in YouTube videos, every model year together. '
           'A model year page shows that year&#39;s own number.</p>')
    return (f'{RD_CSS}<p class="rd-sub">{_rde(SNM(f))}, every year</p>'
            + (f'<div class="rd-list">{_rd_ii("What owners paid", how, "rd-lh")}{"".join(rows)}</div>' if rows else '') + code)

# ---------- small data fixes on the rendered page ----------
# the year's fuel line, in the year page's box and on its sub pages (sub_pages.py moves that box onto Recalls), and the specs line
_RD_FUEL = _rdre.compile(r'About <b>\$[^<]*</b> (?:\(USD\) )?a year in (fuel|electricity) \(EPA estimate at (?:U\.S\. prices, 15,000 miles or 24,000 km a year|today&#39;s prices)\)\.')
def _rd_fuel_fix(fid, y, doc):
    m = extra(fid, y).get('mpg')
    mo = rd_fuel_mo(m)
    if not mo: return doc
    return _RD_FUEL.sub(lambda mm: f'About <b>{_rd_usd(mo)}</b> a month in {mm.group(1)} (EPA estimate at U.S. prices, 15,000 miles or 24,000 km a year).', doc)
def _rd_price_fix(fid, y, doc):
    """the "most common" mileage row = the card's value (PRICEBOX.at_price: the price at this year's typical miles)"""
    ap = PRICEBOX.at_price(fid, y)
    if not ap: return doc
    def row(mm):
        return (f'{mm.group(1)}{PRICEBOX._rng(ap[0], ap[1])}{mm.group(2)}{PRICEBOX._rng(ap[2], ap[3])}{mm.group(3)}')
    return _rdre.sub(r'(<tr class="?pg-cur"?><td>.*?</td><td class="num" data-l="Private seller">)[^<]*(</td><td class="num" data-l="Dealer">)[^<]*(</td>)', row, doc, count=1)
def _rd_rcq_fix(fid, y, doc):
    """'What repairs cost' (owner bills by area): an area that is one repair the Repairs list prices shows that same number (rd_cost)"""
    def li(mm):
        a = _rdh.unescape(mm.group(2)); slug = _RD_AREA.get(a); c = rd_cost(fid, y, slug) if slug else None
        if not c: return mm.group(0)
        sub = f'{c["n"]} owner{"" if c["n"] == 1 else "s"} named a bill' if c['kind'] == 'paid' else 'estimate at $140/hour'
        return (f'<li><div class="rcq-t"><span>{mm.group(2)}</span><small>one repair bill</small></div><b>{_rd_rng(c["lo"], c["hi"])}</b>'
                f'<div class="rcq-m"><small>{sub}</small></div></li>')
    return _rdre.sub(r'<li>(<div class="rcq-t"><span>([^<]+)</span><small>one repair bill</small></div>.*?)</li>', li, doc)
def _rd_rest_fix(fid, y, doc):
    """the Repairs list's line for a repair whose owner bills come from the area (rd_cost step 2) shows them first, like its 'o' rows"""
    gid = REST.gen_for(fid, y)
    if not gid: return doc
    names = REST._data()['names']
    for slug, area in _RD_SLUG_AREA.items():
        c = rd_cost(fid, y, slug)
        if not c or c['kind'] != 'paid': continue
        nm = _rde(names.get(slug, slug))
        doc = _rdre.sub(rf'<li( data-v="[^"]*")><span class="rst-n">{_rdre.escape(nm)}(<small>[^<]*</small>)?</span><span class="rst-v"><b class="rst-e">([^<]*)</b>(<i class="rst-b[^"]*"[^>]*>[^<]*</i>)</span></li>',
                        lambda mm: (f'<li class="rst-o"{mm.group(1)}><span class="rst-n">{nm}{mm.group(2) or ""}</span><span class="rst-v"><b>{_rd_rng(c["lo"], c["hi"])}</b>{mm.group(4)}'
                                    f'<small>What owners paid (middle half of {c["n"]} bills, mostly dealers) · estimate at your rate <em class="rst-e">{mm.group(3)}</em></small></span></li>'), doc, count=1)
        # no estimate ("Not enough data yet") but this generation's owner bills: show what they paid, as What breaks most does
        doc = _rdre.sub(rf'<li class="rst-x"><span class="rst-n">{_rdre.escape(nm)}(<small>[^<]*</small>)?</span><span class="rst-v"><a class="rst-ask" href="#paid">[^<]*</a></span></li>',
                        lambda mm: (f'<li class="rst-o"><span class="rst-n">{nm}{mm.group(1) or ""}</span><span class="rst-v"><b>{_rd_rng(c["lo"], c["hi"])}</b>'
                                    f'<small>What owners paid (middle half of {c["n"]} bills, mostly dealers) · no estimate yet</small></span></li>'), doc, count=1)
    return doc
def _rd_tsb_fix(f, doc):
    """'Problems <maker> told dealers about': each bulletin title cleaned (rd_tsb), titles that can't be cleaned dropped"""
    def ul(mm):
        lis = [rd_tsb(_rdh.unescape(t), f) for t in _rdre.findall(r'<li>(.*?)</li>', mm.group(1))]
        lis = [t for t in lis if t]
        return f'<ul class="fx">{"".join(f"<li>{_rde(t)}</li>" for t in dict.fromkeys(lis))}</ul>' if lis else '<p class="rd-none">No bulletin title we can show in plain words.</p>'
    k = doc.find('id="fixes"')
    if k < 0: return doc
    e = doc.find('</section>', k)
    return doc[:k] + _rdre.sub(r'<ul class="fx">(.*?)</ul>', ul, doc[k:e], count=1) + doc[e:]
_RD_HOW = ('<p><b>What it is:</b> labor hours × your shop rate + parts. The labor and parts numbers are AI estimates (written by Claude for each generation, '
           'independent shop, quality aftermarket parts).</p><p><b>Bold number:</b> what owners paid, where enough owner bills exist (mostly dealer bills named in '
           'NHTSA complaints, so often higher). Too little to go on = no number.</p><p><b>Not a quote:</b> prices vary by shop, area, parts and miles.</p>')
_RD_LEG = ('<p class="rd-leg"><span class="rd-pill rd-hi">High · many bills</span><span class="rd-pill">Medium · some</span><span class="rd-pill">Low · few or none</span></p>')
def _rd_how_fix(doc):
    """#6: the 16-line method paragraph -> one line + (i), and the confidence pills"""
    if 'class="rst-how"' not in doc and 'How these estimates work</h2>' not in doc: return doc
    doc = _rdre.sub(r'<p class="rst-l" id="(rst-l-[^"]+)">.*?</p>', lambda mm: f'<p class="rst-l rd-hide" id="{mm.group(1)}">Estimate: labor hours × your shop rate + parts.</p>', doc)
    new = lambda mm: RD_CSS + _rd_ii('<b>AI estimates, checked by owner bills</b>', _RD_HOW, 'rd-how') + _RD_LEG
    doc = _rdre.sub(r'<details class="rst-how"><summary>How these estimates work</summary>.*?</details>', new, doc, flags=_rdre.S)
    return _rdre.sub(r'<h2 class="sb-sh">How these estimates work</h2><p>(?:(?!</p>).)*</p>', new, doc, flags=_rdre.S)   # the Repairs page (sub_pages.py flattens the box)

_RD_YT = _rdre.compile(r'href="/cars/([a-z0-9-]+)/#youtube"')
_RD_ENG = _rdre.compile(r'href="/cars/([a-z0-9-]+)/#eng-[a-z0-9-]+"')
def _rd_has(u): return u in LG or _rdos.path.exists(f'{OUT}{u}index.html')
def _rd_anchors(doc):
    doc = _RD_YT.sub(lambda mm: f'href="/cars/{mm.group(1)}/youtube/"' if _rd_has(f'/cars/{mm.group(1)}/youtube/') else mm.group(0), doc)
    return _RD_ENG.sub(lambda mm: f'href="/cars/{mm.group(1)}/engines/"' if _rd_has(f'/cars/{mm.group(1)}/engines/') else mm.group(0), doc)
_RD_REST_JS = _rdre.compile(r'<script (?:src="/assets/rest\.js\?v=\d+" defer(?:="")?|defer(?:="")? src="/assets/rest\.js\?v=\d+")></script>')   # sub pages come back through BeautifulSoup (defer="" first)
def _rd_one_rest(doc):
    """rest.js once per page (two copies toggled "What did you pay?" open and shut again); v=4 also guards itself"""
    seen = [False]
    def one(mm):
        if seen[0]: return ''
        seen[0] = True; return '<script src="/assets/rest.js?v=5" defer></script>'
    return _RD_REST_JS.sub(one, doc)

# ---------- the hook ----------
_RD_YEAR = _rdre.compile(r'/cars/(.+?)/(\d{4})/(?:(problems|repairs|recalls|mileage|engines)/)?')
_RD_MODEL = _rdre.compile(r'/cars/([^/]+' + ('|' + MH_SLASH if globals().get('MH_SLASH') else '') + r')/')   # 12-04: + slash ids (model_hero.py)
_RD_TF = _rdre.compile(r'<ol class="tf-l">.*?</ol>(?:<p class="yc-cap">Specific parts named.*?</p>)?', _rdre.S)
_RD_ASKL = _rdre.compile(r'<ol class="yask-l">.*?</ol>(?:<p class="yc-cap">From this year.*?</p>)?', _rdre.S)
_RD_WORDS = _rdre.compile(r'(?:<blockquote>(?:(?!</section>).)*?</blockquote>|<details><summary>More owner reports</summary>(?:(?!</section>).)*?</details>)+', _rdre.S)
_RD_PART = _rdre.compile(r'(<details class="ls-pl"><summary>)<svg[^>]*><use href="/assets/ic\.svg\?v=1#warning"></use></svg>')
def _rd_step(name, fn, doc):
    try: return fn(doc)
    except Exception as e: _rd_warn(name, e); return doc

def RD_HOOK(path, doc):
    if '/assets/rest.js' in doc: doc = _rd_one_rest(doc)
    if 'class="rst-how"' in doc or 'How these estimates work</h2>' in doc: doc = _rd_step('how', _rd_how_fix, doc)
    if path.startswith('/compare/') and 'class="yr cb-yr" data-y="' in doc:   # the year pages' "<y> and its neighbours side by side" links land on that year's row
        seen = set()
        def yid(mm):
            if mm.group(1) in seen: return mm.group(0)
            seen.add(mm.group(1)); return f'<div class="yr cb-yr" id="y{mm.group(1)}" data-y="{mm.group(1)}"'
        doc = _rdre.sub(r'<div class="yr cb-yr" data-y="(\d{4})"', yid, doc)
        if seen: doc = doc.replace('</head>', '<style>.cb-yr[id]{scroll-margin-top:90px}.cb-yr:target{background:#fff6c2;border-radius:10px}</style></head>', 1)
    if not path.startswith('/cars/'): return doc
    doc = _rd_anchors(doc)
    m = _RD_YEAR.fullmatch(path)
    if m:
        fid, y = m.group(1), int(m.group(2)); f, v = _rd_fv(fid, y)
        if not v: return doc
        doc = _RD_PART.sub(r'\1', doc)
        if 'class="tf-l"' in doc:
            doc = _rd_step('fails', lambda d: (lambda h: _RD_TF.sub(lambda mm: h, d, count=1) if h else d)(rd_fails(fid, y)), doc)
        if 'class="yask-l"' in doc:
            doc = _rd_step('ask', lambda d: (lambda h: _RD_ASKL.sub(lambda mm: h, d, count=1) if h else d)(rd_ask(fid, y, d)), doc)
        k = max(doc.find('In owners&#39; words</h2>'), doc.find("In owners' words</h2>"))
        if k > 0:
            def words(d):
                h = rd_words(fid, y)
                if not h: return d
                mm = _RD_WORDS.search(d, k)
                return d[:mm.start()] + h + d[mm.end():] if mm and mm.start() - k < 2500 else d
            doc = _rd_step('words', words, doc)
        if 'class="yc yqa"' in doc: doc = _rd_step('qa', lambda d: rd_qa(fid, y, d), doc)
        doc = _rd_step('fuel', lambda d: _rd_fuel_fix(fid, y, d), doc)
        if 'pg-cur' in doc: doc = _rd_step('price', lambda d: _rd_price_fix(fid, y, d), doc)
        if 'class="rcq"' in doc: doc = _rd_step('rcq', lambda d: _rd_rcq_fix(fid, y, d), doc)
        if 'class="rst-list"' in doc: doc = _rd_step('rest', lambda d: _rd_rest_fix(fid, y, d), doc)
        if 'id="fixes"' in doc: doc = _rd_step('tsb', lambda d: _rd_tsb_fix(f, d), doc)
        if not m.group(3):   # the year page itself
            def top(d):
                h = rd_top(fid, y)
                if not h: return d
                a = _rdre.search(r'(?:<style id="ansb-css">.*?</style>)?<div class="ansb">.*?</div>', d, _rdre.S)
                if a: d = d[:a.start()] + d[a.end():]   # the answer paragraph -> the tiles (its words stay in Quick answers and the FAQ schema)
                b = d.find('<p class="yux-btns">')   # mockup #1: the numbers sit right under the verdict, above All years / Compare
                if b > 0: return d[:b] + h + d[b:]
                if a: return d[:a.start()] + h + d[a.start():]
                i = d.find('tb-hero'); k2 = d.find('<div class="tbx"', i) if i > 0 else -1
                return d[:k2] + h + d[k2:] if k2 > 0 else d
            doc = _rd_step('top', top, doc)
            def eng(d):
                i = d.find('id="mhb-engines"')
                if i < 0: return d
                j = d.find('</summary>', i); k2 = d.find('<div class="cpl-b', j)
                if j < 0 or k2 < 0 or d.find('</details>', j) < k2: return d
                h = rd_engines(fid, y, d[i:k2])
                if not h: return d
                e = _rd_div_end(d, k2)
                return d[:k2] + h + d[e:] if e > 0 else d
            doc = _rd_step('engines', eng, doc)
        return doc
    mm = _RD_MODEL.fullmatch(path)
    if mm and 'id="mhb-problems"' in doc:
        def mp(d):
            i = d.find('id="mhb-problems"'); k2 = d.find('<div class="cpl-b mhb-pb">', i)
            if k2 < 0: return d
            h = rd_model_problems(mm.group(1))
            if not h: return d
            e = _rd_div_end(d, k2)
            return d[:k2] + f'<div class="cpl-b mhb-pb rd-mp">{h}' + '<div class="rd-btns">' + ''.join(
                f'<a class="{c}" href="{u}">{t}</a>' for c, u, t in (('rd-btn', '/repair-cost/', 'Every repair cost'),
                ('rd-btn2', (_rdre.search(r'<div class="mhb-bt"><a href="([^"]+)">', d[k2:e]) or [None, ''])[1], (_rdre.search(r'<div class="mhb-bt"><a href="[^"]+">([^<]+)</a>', d[k2:e]) or [None, ''])[1])) if u) + '</div></div>' + d[e:] if e > 0 else d
        doc = _rd_step('model-problems', mp, doc)
    return doc
