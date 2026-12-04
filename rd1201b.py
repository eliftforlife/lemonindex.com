# 12-01 sitewide redesign, phase 2 (the rest of Elijah's 16 approved mockups, 3 Lemon Index/mockups/civic-2001-redesign-1201/):
#   #4  year Recalls: the VIN check first, the car's own recalls grouped by system (an open NHTSA investigation flagged on its group),
#       recalls of add-on parts sold to fit the car (NHTSA campaign ids with E/T/C, not V) folded into one closed row
#   #5  All repairs: search + system chips (assets/rd2.js), priciest first, repairs with no number folded into one line
#   #7  What owners say: reader opinions about this year's generation first, the rest folded; an honest empty state; YouTube rank as a number
#   #9  When problems show up: one chart (every problem + the top 3, 0-200K miles) + a "Your car's miles" box (rd2.js); km in the (i)
#   #10 Which years > Engines (year page): the year's own engine first, the other engines as one-line rows that open
#   #15 model Engines page: engines grouped by generation, with generation chips (anchors, no script)
#   #16 match-up pages: a head-to-head block per model year, shown when the page is opened at #y<year> (the year pages' links)
# exec'd by build.py after rd1201.py; RD2_HOOK(path, doc) runs at the end of RD_HOOK. Styles: assets/rd2.css. Every number is the page's own data.
import re as _rd2re, html as _rd2h, statistics as _rd2st
from bs4 import BeautifulSoup as _RD2BS

RD2_V = '2'
RD2_SHOW = 6   # 12-04: repairs shown before "Show all" on a year's Repairs page
RD2_CSS = RD_CSS + f'<link rel="stylesheet" href="/assets/rd2.css?v={RD2_V}">'   # rd.css too: some sub pages get no phase 1 block
RD2_JS = f'<script src="/assets/rd2.js?v={RD2_V}" defer></script>'
_rd2e = lambda s: _rd2h.escape(str(s), quote=True)

def _rd2_gen(fid, y):
    """(first year, last year) of the generation this model year belongs to (repair_est.py generations), else None"""
    try:
        gid = REST.gen_for(fid, y)
        if gid: a, b = REST._data()['gens'][gid]['sy']; return int(a), int(b)
    except Exception as e: _rd_warn('gen', e)
    return None
def _rd2_span(a, b): return str(a) if a == b else f'{a}–{str(b)[2:]}' if str(a)[:2] == str(b)[:2] else f'{a}–{b}'

# ---------- #4 Recalls ----------
def _rd2_vehicle(r):   # NHTSA campaign number: yyV = the vehicle itself; E = equipment sold separately, T = tires, C = child seats
    i = r.get('id') or ''
    return len(i) < 3 or i[2] == 'V'
def rd2_recalls(fid, y, doc):
    x = extra(fid, y); rs = x.get('recalls')
    if not rs: return doc
    k = doc.find('<section class="yc" id="recalls">')
    if k < 0: return doc
    h = _rd2re.compile(r'<h2>Recalls <span class="yc-n">\d+</span></h2>').search(doc, k)
    c = doc.find('<p class="yc-cap">', h.end()) if h else -1
    if not h or c < 0: return doc
    rs = sorted(rs, key=lambda r: r['date'][6:10] + r['date'][3:5] + r['date'][:2], reverse=True)
    own = [r for r in rs if _rd2_vehicle(r)]; add = [r for r in rs if not _rd2_vehicle(r)]
    inv = [i for i in (X2.get(fid, {}).get(str(y), {}).get('inv') or []) if i.get('open')]
    card = lambda r: (f'<li><b>{_rd2e(RPART(r["part"]).capitalize())}</b> <small>· {_rd2e(r["date"][-4:])} · {_rd2e(r["id"])}</small>{rtag_html(r)}<p>{_rd2e(rsum(r))}</p></li>')
    by = {}
    for r in own: by.setdefault(RPART(r['part']), []).append(r)
    rows = []
    for sysn, grp in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        st = _RD_STEM(_rd_sys1(sysn))[:6]
        iv = [i for i in inv if st and st in _RD_STEM((i.get('subject') or '') + (i.get('part') or ''))]
        tag = '<i class="rd2-tag">Investigation open</i>' if iv else ''
        ivp = ''.join(f'<p class="rd2-iv">NHTSA investigation {_rd2e(i["id"])}, still open: {_rd2e((i.get("subject") or "").rstrip("."))}.</p>' for i in iv[:2])
        rows.append(f'<details class="rd2-row"><summary><span><b>{_rd2e(sysn.capitalize())}</b><small>newest {_rd2e(grp[0]["date"][-4:])}</small></span>{tag}<em>{len(grp)}</em></summary>'
                    f'{ivp}<ul class="rc">{"".join(card(r) for r in grp)}</ul></details>')
    if add:
        rows.append(f'<details class="rd2-row rd2-add"><summary><span><b>Add-on parts</b><small>sold to fit this car, not built into it</small></span><em>{len(add)}</em></summary>'
                    f'<p class="rd2-iv">Recalls of aftermarket or replacement parts (lamps, glass, tires and so on) made to fit the {y} {_rd2e(SNM(FY[fid]))}. '
                    f'They matter only if this car has that part.</p><ul class="rc">{"".join(card(r) for r in add)}</ul></details>')
    head = (f'<h2>Recalls <span class="yc-n">{len(rs)}</span></h2>{RD2_CSS}<a class="rd-btn rd2-vin" href="/vin/">Check a VIN for open recalls</a>'
            + (f'<p class="rd-sub">{len(own)} on the car itself' + (f' · {len(add)} on add-on parts' if add else '') + '</p>' if own else '')
            + f'<div class="rd2-rows">{"".join(rows)}</div>')
    doc = doc[:h.start()] + head + doc[c:]
    e = doc.find('</section>', k)
    return doc[:k] + doc[k:e].replace('<p><a class="btn" href="/vin/">Check a VIN for open recalls</a></p>', '', 1) + doc[e:]

# ---------- #5 All repairs ----------
_RD2_SYS = [('Transmission', r'transmission|clutch|cv axle|torque converter|valve body|differential|transfer case|drive ?shaft|axle|shift'),
            ('Hybrid / EV', r'hybrid|traction|inverter|ev battery|charging|high.voltage'),
            ('A/C & heat', r'a/c|\bac\b|air condition|compressor|condenser|evaporator|blend door|blower|heater'),
            ('Cooling', r'radiator|water pump|thermostat|coolant|cooling fan'),
            ('Brakes', r'brake|abs|master cylinder|caliper'),
            ('Steering & suspension', r'steering|rack|strut|shock|control arm|ball joint|tie rod|wheel bearing|sway|suspension|spring|alignment'),
            ('Electrical', r'alternator|battery|starter|wiring|module|bcm|ecm|pcm|computer|window|lock|light|lamp|fuse|camera|radio|screen|infotainment|airbag|clock spring|sensor|switch|key|ignition switch'),
            ('Engine', r'engine|head gasket|timing|valve|cam|crank|oil|piston|spark|coil|egr|catalytic|turbo|intake|throttle|injector|fuel|mount|pcv|exhaust|evap|motor')]
def _rd2_sys(name):
    for s, pat in _RD2_SYS:
        if _rd2re.search(pat, name, _rd2re.I): return s
    return 'Body & other'
_RD2_NUM = _rd2re.compile(r'\$([\d,]+)')
def rd2_repairs(doc):
    """the Repairs page's "All N repairs" lists: one list, priciest first, search + system chips, repairs with no number folded into one line"""
    h = _rd2re.search(r'<h2 class="sb-sh">All (\d+) repairs</h2>', doc)
    if not h: return doc
    nx = doc.find('<h2', h.end()); nx = len(doc) if nx < 0 else nx
    lists = [(m.start(), m.end(), m.group(1)) for m in _rd2re.finditer(r'<ul class="rst-list">(.*?)</ul>', doc[h.end():nx], _rd2re.S)]
    if not lists: return doc
    priced, none = [], []
    tb = max(0, h.start() - 30000)
    top = list(_rd2re.finditer(r'<ul class="rst-list">(.*?)</ul>', doc[tb:h.start()], _rd2re.S))   # the short top list just above: in the search too
    for _, _, inner in ([(0, 0, top[-1].group(1))] if top else []) + lists:
        for li in _rd2re.findall(r'<li\b.*?</li>', inner, _rd2re.S):
            nm = (_rd2re.search(r'<span class="rst-n">(.*?)(?:<small>|</span>)', li, _rd2re.S) or [None, ''])[1]
            nm = ' '.join(_rd2h.unescape(_rd2re.sub(r'<[^>]+>', ' ', nm)).split())
            v = (_rd2re.search(r'<span class="rst-v">(.*?)</span>', li, _rd2re.S) or [None, ''])[1]
            b = (_rd2re.search(r'<b[^>]*>([^<]*)</b>', v) or [None, ''])[1]
            vs = [int(x.replace(',', '')) for x in _RD2_NUM.findall(b)]
            if not vs: none.append(nm); continue
            sy = _rd2_sys(nm)
            priced.append((max(vs), sy, li.replace('<li', f'<li data-sys="{_rd2e(sy)}"', 1)))
    if len(priced) < 6: return doc
    priced.sort(key=lambda t: -t[0])
    order = [z for z, _ in _RD2_SYS] + ['Body & other']
    syss = sorted({sy for _, sy, _ in priced}, key=order.index)
    chips = ''.join(f'<button type="button" class="rd2-chip" data-s="{_rd2e(sy)}" aria-pressed="false">{_rd2e(sy)}</button>' for sy in syss)
    tools = (f'{RD2_CSS}<div class="rd2-rf"><input type="search" class="rd2-q" placeholder="Search {len(priced)} repairs" aria-label="Search repairs" autocomplete="off">'
             f'<div class="rd2-chips"><button type="button" class="rd2-chip" data-s="" aria-pressed="true">All</button>{chips}</div></div>')
    tail = (f'<p class="rd-none rd2-nx">{len(none)} more repair{"s" if len(none) != 1 else ""} with too little data for a number. <a href="#paid">Tell us what you paid</a></p>' if none else '')
    # 12-04 (audit step 5: the Repairs page ran 10+ phone screens): one list instead of the top 8 + every repair again; the priciest
    # RD2_SHOW show, the rest wait behind "Show all N repairs" (search and the system chips still look through all of them)
    lis = [li if i < RD2_SHOW else li.replace('<li', '<li hidden data-more="1"', 1) for i, (_, _, li) in enumerate(priced)]
    more = f'<button type="button" class="rd-btn2 rd2-all">Show all {len(priced)} repairs</button>' if len(priced) > RD2_SHOW else ''
    new = tools + f'<ul class="rst-list rd2-list">{"".join(lis)}</ul><p class="rd-none rd2-empty" hidden>No repair matches.</p>' + more + tail + RD2_JS
    o = h.end(); seg = doc[o:nx]
    seg = seg[:lists[0][0]] + new + ''.join(seg[lists[i][1]:lists[i + 1][0]] for i in range(len(lists) - 1)) + seg[lists[-1][1]:]
    pre = doc[:h.start()]
    if top:   # the top list's repairs are all in the one list now
        t = top[-1]; pre = pre[:tb + t.start()] + pre[tb + t.end():]
    return pre + seg + doc[nx:]

# ---------- #7 What owners say ----------
def rd2_owners(fid, y, doc):
    k = doc.find('id="opinions"')
    if k < 0: return doc
    k = doc.rfind('<section', 0, k); e = doc.find('</section>', k)
    g = _rd2_gen(fid, y) or (y, y); f = FY[fid]; sh = _rd2e(_rd_short(f)); gl = _rd2_span(*g)
    seg = doc[k:e]
    arts = _rd2re.findall(r'<article class="opn-i">.*?</article>', seg, _rd2re.S)
    def yr(a):
        m = _rd2re.search(r'<span class="opn-m">[^<]*?\b((?:19|20)\d\d)\b', a); return int(m.group(1)) if m else None
    mine = [a for a in arts if yr(a) is not None and g[0] <= yr(a) <= g[1]]; oth = [a for a in arts if a not in mine]
    none = f'No reader opinion about a {gl} {sh} yet.'
    body = ''.join(mine)   # 12-03 AdSense fix 2: no "No reader opinion ... yet" line; an empty list shows just the Share your take row
    none = ''
    if oth: body += f'<details class="rd2-oth"><summary>Other {sh} years ({len(oth)})</summary>{"".join(oth)}</details>'
    seg = seg.replace('<h2 class="opn-h" hidden="">', '<h2 class="opn-h">', 1).replace('<h2 class="opn-h" hidden>', '<h2 class="opn-h">', 1)
    l = _rd2re.search(r'<div class="opn-l">(?:(?!<div).)*?</div>', seg, _rd2re.S)
    seg = (seg[:l.start()] + f'<div class="opn-l">{body}</div>' + seg[l.end():]) if l else seg
    seg = _rd2re.sub(r'<h2 class="opn-h">What owners say <span class="h2s">[^<]*</span></h2>',
                  f'<h2 class="opn-h">Reader opinions <span class="h2s">{gl} {sh} first. Checked before they show; not part of the score.</span></h2>', seg, count=1)
    seg = seg.replace(' id="opinions"', f' id="opinions" data-g0="{g[0]}" data-g1="{g[1]}" data-short="{sh}" data-none="{_rd2e(none)}"', 1)   # opinions.js keeps the same grouping
    doc = doc[:k] + RD2_CSS + seg + doc[e:]
    doc = _rd2re.sub(r'(<h2 class="mhc-h">What owners say</h2><small>[^<]*?)\d+ reader opinions?', lambda m: (m.group(1) + f'{len(mine)} reader opinion{"" if len(mine) == 1 else "s"} on the {gl}') if mine else _rd2re.sub(r'\s*(?:·|&middot;|&#183;)\s*$', '', m.group(1)), doc, count=1)   # 12-03: no "no reader opinion ... yet" 
    return _rd2re.sub(r'<p class="mhb-cap">Owners on YouTube rank the (\d{4}) #(\d+) of the (\d+) (.*?) years we could rank \(#1 = best-liked\)\.</p>',
                   lambda m: (f'<div class="rd-tiles rd-t1"><div class="rd-tile"><b class="{"good" if int(m.group(2)) <= int(m.group(3)) // 4 else "bad" if int(m.group(2)) > int(m.group(3)) * 3 // 4 else ""}">#{m.group(2)} <small style="display:inline;font-size:16px">of {m.group(3)}</small></b>'
                              f'<small>{m.group(1)} on YouTube, among {m.group(4)} years · #1 = best-liked</small></div></div>'), doc, count=1)

# ---------- #9 When problems show up ----------
def rd2_mileage(fid, y, doc):
    k = doc.find('<div class="cpl-b ymg">')
    if k < 0: return doc
    e = _rd_div_end(doc, k)
    mm = extra(fid, y).get('miles') or {}
    if e < 0 or mm.get('p25') is None or mm.get('p75') is None or mm.get('n', 0) < 20: return doc   # mileage_guide()'s own floor
    _, tops = _rd_fail_list(fid, y)
    bands = [('Every problem', mm['p25'], mm['p75'], mm.get('median'))] + [(t['t'], t['mi'][0], t['mi'][2], t['mi'][1]) for t in tops if t.get('mi')]
    top = max(200000, max(b[2] for b in bands)); top = -(-top // 50000) * 50000
    pc = lambda v: f'{min(100, v / top * 100):.1f}%'
    rows = ''.join(f'<div class="rd2-mr{" rd2-all" if i == 0 else ""}"><span>{_rd2e(n)}</span><small>{_rd_mi(a)}–{_rd_mi(b)}</small><div class="rd2-mb"><i style="left:{pc(a)};width:{max(1.5, (b - a) / top * 100):.1f}%"></i>'
                   + (f'<em style="left:{pc(md)}"></em>' if md else '') + '</div></div>' for i, (n, a, b, md) in enumerate(bands))
    orig = doc[k + len('<div class="cpl-b ymg">'):e - len('</div>')] if doc[k:e].endswith('</div>') else ''   # the page's own wording, km and by-area lines: kept, one tap away
    info = _rd_ii('In detail, with km', orig + (f'<p>The line in each bar is where half the complaints had come in ({_rd_mi(mm["median"])} miles for every problem).</p>' if mm.get('median') else ''), 'rd-sub')
    t = ('Still under the range where most problems showed up, so they may be ahead of it.', 'Right in the range where most owners reported problems.',   # mileage_guide()'s words
         'Past the range where most problems showed up: it has likely had them or dodged them, so repair records matter most.')
    box = (f'<div class="rd2-mc" data-a="{mm["p25"]}" data-b="{mm["p75"]}" data-t0="{_rd2e(t[0])}" data-t1="{_rd2e(t[1])}" data-t2="{_rd2e(t[2])}"><label for="rd2-mi-{_rd2e(fid.replace("/", "-"))}">Your car&#39;s miles</label>'
           f'<input id="rd2-mi-{_rd2e(fid.replace("/", "-"))}" class="rd2-mi" type="number" inputmode="numeric" min="0" max="500000" step="1000" placeholder="e.g. 120000">'
           f'<output class="rd2-mo" aria-live="polite"></output></div>')
    new = (f'<div class="cpl-b ymg rd2-mg">{RD2_CSS}<p class="rd2-mh"><b>{_rd_mi(mm["p25"])}–{_rd_mi(mm["p75"])}</b><small>miles, when most problems showed up</small></p>{info}'
           f'<div class="rd2-mch">{rows}<div class="rd2-ax"><span>0</span><span>{_rd_mi(top // 2)}</span><span>{_rd_mi(top)}</span></div></div>{box}{RD2_JS}</div>')
    return doc[:k] + new + doc[e:]

# ---------- #10 Which years > Engines (year page) ----------
def rd2_engtab(fid, y, doc):
    k = doc.find('<div class="engc">')
    if k < 0 or ' cur"' not in doc[k:k + 200000]: return doc
    e = _rd_div_end(doc, k)
    if e < 0: return doc
    soup = _RD2BS(doc[k:e], 'html.parser'); root = soup.find('div', class_='engc')
    egs = root.find_all('div', class_='eg', recursive=False)
    mine = [g for g in egs if g.select_one('.er.cur')]
    if not mine or len(egs) < 2: return doc
    for g in egs:
        if g in mine: continue
        worst = None
        for r in g.select('.er'):
            if 'na' in (r.get('class') or []): continue
            b = [z for z in r.find_all('b') if not set(z.get('class') or []) & {'er-rk', 'mute'}]
            yy = r.select_one('.er-y')
            if b and yy and b[0].get_text(strip=True).isdigit():
                v = int(b[0].get_text(strip=True)); yv = yy.get_text(' ', strip=True)[:4]
                if worst is None or v > worst[1]: worst = (yv, v)
        n = g.select_one('.eg-n'); nm = n.find('b').get_text(strip=True) if n and n.find('b') else ''
        sm = [s.get_text(strip=True) for s in n.find_all('small')] if n else []
        im = g.select_one('.eg-im')
        if im: im.decompose()
        sw = (f'<span class="rd2-ew {band(worst[1])[0]}">worst {worst[0]} · {worst[1]}</span>' if worst else '')
        d = _RD2BS(f'<details class="rd2-eg"><summary><span><b>{_rd2e(nm)}</b><small>{_rd2e(" · ".join(sm))}</small></span>{sw}</summary></details>', 'html.parser').details
        g.replace_with(d); d.append(g)
    for g in reversed(mine): root.insert(1, g.extract())
    return doc[:k] + RD2_CSS + str(soup) + doc[e:]

# ---------- #15 model Engines page: by generation ----------
def rd2_engpage(fid, doc):
    k = doc.find('<div class="cpl-grp cpl-ins n3l">')
    f = FY.get(fid)
    if k < 0 or not f: return doc
    e = _rd_div_end(doc, k)
    try: gs = TAB.groups(fid) or []
    except Exception: gs = []
    if e < 0 or not gs: return doc
    gens = []
    for v in sorted(f['years'], key=lambda v: v['y']):
        g = _rd2_gen(fid, v['y'])
        if g and (not gens or gens[-1] != g): gens.append(g)
    gens = sorted(set(gens), key=lambda g: -g[0])
    if len(gens) < 2: return doc
    li = {v['y']: v for v in f['years']}
    links = _rd2re.findall(r'<a class="cpl-a" href="([^"]+)">.*?<b>(.*?)</b>', doc[k:e])   # keep each engine's existing link (its section on the model page)
    def href(g):
        for h, t in links:
            t = _rd2h.unescape(t)
            if t.startswith(g['name']) or (g.get('code') and g['code'] in t): return h
        return None
    inGen = lambda yy: any(a <= yy <= b for a, b in gens)
    left = sorted({yy for g in gs for yy in g.get('years') or [] if not inGen(yy)})   # years outside the known generations (older cars): one more group, nothing dropped
    runs = []
    for yy in left:   # split at the known generations: older years in one group, a year newer than them in another
        if runs and not any(inGen(z) for z in range(runs[-1][-1] + 1, yy)): runs[-1].append(yy)
        else: runs.append([yy])
    if runs and gens and runs[-1][0] == gens[0][1] + 1:   # the newest model year (e.g. 2026) not in the generation table yet: it joins the newest generation
        gens[0] = (gens[0][0], runs.pop()[-1])
    buckets = [(a, b, None) for a, b in gens] + [(r[0], r[-1], set(r)) for r in runs]
    buckets.sort(key=lambda t: -t[0])
    secs, chips = [], []
    for a, b, only in buckets:
        cards = []
        for g in gs:
            ys = [yy for yy in g.get('years') or [] if (yy in only if only else a <= yy <= b)]
            if not ys: continue
            sc = [(yy, li[yy]['li']) for yy in ys if yy in li and li[yy].get('ok') and not li[yy].get('early')]
            w = max(sc, key=lambda t: t[1]) if sc else None
            im = (g.get('img') or {}).get('src')
            hr = href(g); tg = 'a' if hr else 'div'
            cards.append(f'<{tg} class="rd2-ec"' + (f' href="{_rd2e(hr)}"' if hr else '') + '>' + (f'<img src="{_rd2e(im)}" alt="{_rd2e(SNM(f))} {_rd2e(g["name"])} engine" width="120" height="116" loading="lazy" decoding="async">' if im else '')
                         + f'<span><b>{_rd2e(g["name"])}</b><small>{_rd2e(g.get("code") or "")}{" · " if g.get("code") else ""}{TAB._span(ys)}</small>'
                         + (f'<small class="rd2-ew {band(w[1])[0]}">worst year {w[0]} · Complaint Score {round(w[1])}</small>' if w else '') + f'</span></{tg}>')
        if cards:
            lab = TAB._span(sorted(only)) if only else _rd2_span(a, b)
            secs.append(f'<section class="rd2-gs" id="gen-{a}"><h3>{lab}</h3>{"".join(cards)}</section>'); chips.append(f'<a class="rd2-chip" href="#gen-{a}">{lab}</a>')
    new = f'{RD2_CSS}<nav class="rd2-chips rd2-gc" aria-label="Generations">{"".join(chips)}</nav>{"".join(secs)}'
    return doc[:k] + new + doc[e:]

# ---------- #16 match-up pages: head to head per year ----------
def _rd2_pair(path):
    m = _rd2re.fullmatch(r'/compare/(.+)/', path)
    if not m: return None
    s = m.group(1)
    for mm in _rd2re.finditer('-vs-', s):
        a, b = s[:mm.start()], s[mm.end():]
        if a in FY and b in FY: return a, b
    return None
def _rd2_col(fid, y, other):
    f, v = _rd_fv(fid, y); x = extra(fid, y); m = x.get('mpg') or {}
    s = LS_YR(fid, y) if not v.get('early') else None
    rec = len(x['recalls']) if isinstance(x.get('recalls'), list) else None
    ap = PRICEBOX.at_price(fid, y); fm = rd_fuel_mo(m)
    return dict(f=f, v=v, s=s, rec=rec, mpg=None if m.get('ev') else m.get('comb'), fm=fm, ap=ap, top=NICE(v['parts'][0][0]) if v.get('parts') else None)
def rd2_h2h(path, doc):
    p = _rd2_pair(path)
    if not p or 'class="yr cb-yr' not in doc: return doc
    a, b = p; ys = sorted({v['y'] for v in FY[a]['years']} & {v['y'] for v in FY[b]['years']}, reverse=True)
    blocks = []
    for y in ys:
        A, B = _rd2_col(a, y, b), _rd2_col(b, y, a)
        if A['s'] is None and B['s'] is None and not (A['v'].get('ok') and B['v'].get('ok')): continue
        def better(x, z, hi=True):
            if x is None or z is None or x == z: return '', ''
            return ('good', '') if (x > z) == hi else ('', 'good')
        def row(lab, fa, fb, ka, kb, hi=True):
            ca, cb = better(ka, kb, hi)
            return f'<div class="rd2-hr"><b class="{ca}">{fa}</b><span>{lab}</span><b class="{cb}">{fb}</b></div>'
        dash = '–'
        rows = [row('Lemon Score', A['s'] if A['s'] is not None else dash, B['s'] if B['s'] is not None else dash, A['s'], B['s'])]
        if A['v'].get('ok') and B['v'].get('ok'):
            rows.append(row('Complaint Score', round(A['v']['li']), round(B['v']['li']), A['v']['li'], B['v']['li'], False))
        if A['rec'] is not None and B['rec'] is not None: rows.append(row('Recalls', A['rec'], B['rec'], A['rec'], B['rec'], False))
        if A['mpg'] and B['mpg']:
            mp = lambda c: str(c[0]) if c[0] == c[1] else f'{c[0]}–{c[1]}'
            rows.append(row('mpg, EPA', mp(A['mpg']), mp(B['mpg']), A['mpg'][1], B['mpg'][1]))
        if A['fm'] and B['fm']: rows.append(row('Fuel a month', _rd_usd(A['fm']), _rd_usd(B['fm']), round(A['fm'], -1), round(B['fm'], -1), False))
        if A['ap'] and B['ap']: rows.append(row('Private seller', PRICEBOX._rng(A['ap'][0], A['ap'][1]), PRICEBOX._rng(B['ap'][0], B['ap'][1]), None, None))
        if A['top'] and B['top']: rows.append(row('Top problem', _rd2e(A['top'].capitalize()), _rd2e(B['top'].capitalize()), None, None))
        nm = lambda C: _rd2e(_rd_short(C['f']))
        def head(C, fid):
            s = C['s']; cls, w = ls_band(s) if s is not None else ('mid', 'No Lemon Score yet')
            im = yim_py(fid, y)
            return (f'<a class="rd2-hc" href="/cars/{fid}/{y}/">' + (f'<img src="{_rd2e(im)}" alt="{y} {_rd2e(SNM(C["f"]))}" width="300" height="180" loading="lazy" decoding="async">' if im else '')
                    + f'<b>{y} {nm(C)}</b><em class="{cls}">{s if s is not None else dash}</em><small class="{cls}">{w}</small></a>')
        blocks.append(f'<section class="rd2-h2h" id="y{y}"><h2>{y} {nm(A)} vs {y} {nm(B)}</h2><div class="rd2-hh">{head(A, a)}{head(B, b)}</div>{"".join(rows)}</section>')
    if not blocks: return doc
    doc = _rd2re.sub(r'(<div class="yr cb-yr[^"]*") id="y\d{4}"', r'\1', doc)   # the id moves from the row to its block
    k = doc.find('<div class="yrs cb-yrs">')
    return doc[:k] + RD2_CSS + ''.join(blocks) + doc[k:] if k > 0 else doc
def yim_py(fid, y):
    im = (YSL.AIY.get(fid) or {}).get(str(y))
    if im and not YSL.no_img(fid, y): return im['src']
    m = YSL.model_img(fid); return m['src'] if m else None

# ---------- the hook (called at the end of RD_HOOK) ----------
_RD2_YEAR = _rd2re.compile(r'/cars/(.+?)/(\d{4})/(?:(problems|repairs|recalls|mileage|engines)/)?')
def RD2_HOOK(path, doc):
    if path.startswith('/compare/'): return _rd_step('h2h', lambda d: rd2_h2h(path, d), doc)
    if not path.startswith('/cars/'): return doc
    m = _RD2_YEAR.fullmatch(path)
    if m:
        fid, y = m.group(1), int(m.group(2))
        if fid not in FY: return doc
        if 'id="recalls"' in doc: doc = _rd_step('recalls2', lambda d: rd2_recalls(fid, y, d), doc)
        if 'class="rst-list"' in doc: doc = _rd_step('repairs2', rd2_repairs, doc)
        if 'id="opinions"' in doc: doc = _rd_step('owners2', lambda d: rd2_owners(fid, y, d), doc)
        if 'class="cpl-b ymg"' in doc: doc = _rd_step('mileage2', lambda d: rd2_mileage(fid, y, d), doc)
        if 'class="engc"' in doc: doc = _rd_step('engtab2', lambda d: rd2_engtab(fid, y, d), doc)
        g = _rd2_gen(fid, y)
        if g and f'href="/cars/{fid}/engines/"' in doc:   # the engine card's button opens the Engines page on this generation
            doc = doc.replace(f'<a class="rd-btn2" href="/cars/{fid}/engines/">', f'<a class="rd-btn2" href="/cars/{fid}/engines/#gen-{g[0]}">', 1)
        return doc
    mm = _rd2re.fullmatch(r'/cars/([^/]+)/engines/', path)
    if mm and mm.group(1) in FY: doc = _rd_step('engpage2', lambda d: rd2_engpage(mm.group(1), d), doc)
    return doc

# phase 2 runs after every phase 1 step on the same page
if 'RD_HOOK' in globals() and not getattr(RD_HOOK, '_rd2', False):
    _RD1_HOOK = RD_HOOK
    def RD_HOOK(path, doc): return RD2_HOOK(path, _RD1_HOOK(path, doc))
    RD_HOOK._rd2 = True
