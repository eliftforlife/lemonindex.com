# 12-01 model page redesign (Elijah approved "do all 7" from the Civic model audit; mockups in
# 3 Lemon Index/mockups/civic-model-redesign-1201/). MR_HOOK(path, doc) runs in page() right after LS_HOOK, on /cars/<id>/ model pages
# that have the Lemon Score hero and the hub. Thin pages (extra_pages.py: no score) and any page missing a piece keep what they had:
# every block below checks its own data and skips itself when it isn't there.
#   M1 top: 3 number tiles + the year to skip (instead of the answer paragraph; the sentence stays in Quick answers), heart and share under
#      the title, "What brings you here?" (Version B, 4 group cards above the hub; each opens only sub-cards whose target exists), and
#      bold numbers in the hub card subtitles
#   M2 Every year > Engines: engines sold today as photo tiles with their YouTube rank, older ones as rows, pre-2001 folded
#   M3 hub Compare card: one ranked list, this car + every rival with a compare page, by Lemon Score
#   M4 Reader opinions (was "What owners say", the YouTube card's name), M5 number-first Quick answers, M6 Every year in one real table
#   bugs: #eng-<id> opens the Engines tab (mr.js), #youtube and the hub cards land under the sticky header (mr.css), the YouTube page's
#   generation chips wrap on phones instead of hiding the older ones off-screen (mr.css on /cars/<id>/youtube/)
import html as _mrh
import statistics as _mrst

MR_V = 6
_MR_CSS = f'<link rel="stylesheet" href="/assets/mr.css?v={MR_V}">'
_MR_JS = f'<script defer src="/assets/mr.js?v={MR_V}"></script>'
MR_ASSET_CSS = _MR_CSS   # cmp_pages.py (M7) loads the same sheet
_MR_PATH = re.compile(r'^/cars/([a-z0-9-]+' + ('|' + MH_SLASH if globals().get('MH_SLASH') else '') + r')/(youtube/)?$')   # 12-04: + slash ids (model_hero.py)
_mre = lambda s: _mrh.escape(str(s), quote=True)


def _mr_close(doc, i, tag='div'):
    """index just past the element that starts at doc[i] (balanced <tag ...> ... </tag>), -1 if unbalanced"""
    n = 0
    for m in re.finditer(rf'<{tag}\b|</{tag}>', doc[i:]):
        n += -1 if m.group(0)[1] == '/' else 1
        if n == 0: return i + m.end()
    return -1


def _mr_start(doc, rx, frm=0):
    """index of the '<' of the first tag whose text matches rx (searched from frm), -1 if none"""
    m = re.compile(rx).search(doc, frm)
    return doc.rfind('<', 0, m.start() + 1) if m else -1


def _mr_short(f, doc):
    m = re.search(r'>Everything about the ([^<]+)</h2>', doc)
    return _mrh.unescape(m.group(1)) if m else f['name'].split(' ', 1)[-1]


# ---------------------------------------------------------------- M1: tiles, year to skip, title row
def _mr_tiles(fid, f, c, doc):
    out = []
    li = c.get('li') if c else None
    if li is not None:
        out.append(f'<a class="mr-t" href="#years" data-mr="tile:complaints"><b class="{"bad" if li > 115 else "good" if li < 90 else ""}">{round(li)}</b>'
                   f'<span>Complaint Score<br>100 = average</span></a>')
    n, y0, _ = MODEL_RECALLS(fid) if 'MODEL_RECALLS' in globals() else (0, None, None)
    if n:
        m = re.search(r'href="(/recalls/[a-z0-9-]+/[a-z0-9-]+/)"', doc)
        out.append(f'<a class="mr-t" href="{m.group(1) if m else "#mhb-problems"}" data-mr="tile:recalls"><b>{n}</b><span>recalls<br>since {y0}</span></a>')
    m = re.search(r'<small>Used: \$([\d,]+) to \$([\d,]+)</small>', doc)
    if m:
        out.append(f'<a class="mr-t mr-tw" href="#mhb-afford" data-mr="tile:price"><b class="mr-tm">${m.group(1)}–{m.group(2)}</b>'
                   f'<span>used, private seller <i class="ls-est">EST</i></span></a>')
    if not out: return ''
    tiles = f'<div class="mr-tiles mr-n{len(out)}">{"".join(out)}</div>'
    w = worst_year(f)
    if w and w.get('li') is not None and w['li'] > 115:
        pt = (w.get('parts') or [None])[0]
        bits = ['Complaint Score', f'<b>{x_avg(w["li"])} the average car</b>'] + ([f'{pt[1]}% about {_mre(pt[0])}'] if pt else [])
        tiles += (f'<a class="mr-skip" href="{CARU(f, w["y"])}" data-mr="skip"><span class="mr-sk-h">The year to skip: {w["y"]}<i aria-hidden="true">›</i></span>'
                  f'<span class="mr-sk-r"><b>{round(w["li"])}</b><small>{" · ".join(bits)}</small></span></a>')
    return tiles


def _mr_top(fid, f, c, doc):
    i = doc.find('<div class="mh-score">')
    if i < 0: return doc
    # the answer paragraph goes (its sentence is the first Quick answer, kept there for the FAQ schema)
    doc = re.sub(r'<style id="ansb-css">.*?</style>', '', doc, count=1, flags=re.S)
    k = doc.find('<div class="ansb">')
    if k >= 0:
        e = _mr_close(doc, k)
        if e > 0: doc = doc[:k] + doc[e:]
    i = doc.find('<div class="mh-score">'); j = _mr_close(doc, i)
    if j > 0: doc = doc[:j] + _mr_tiles(fid, f, c, doc) + doc[j:]
    # title row: the keyword line under the name (the orphan "reliability." goes), heart + share under both (mr.css)
    doc = re.sub(r'(<h1\b[^>]*class="[^"]*yct-h1[^"]*"[^>]*>.*?<span class="yct-sw">)[^<]*(</span>)', r'\1Reliability, recalls and years to avoid\2', doc, count=1, flags=re.S)
    doc = doc.replace('<section class="ph tb-hero yx-hero yc-hero mh"', '<section class="ph tb-hero yx-hero yc-hero mh mr-top"', 1)
    return doc


# ---------------------------------------------------------------- M1: hub card subtitles + "What brings you here?"
def _mr_rc_top(fid):
    """(name, '$3,000') for the model's most-reported owner repair bill, the same median as its /repair-cost/ page"""
    try:
        _rcl = RC_LINKS(fid)
        if not _rcl: return None
        s_ = _rcl[0][1]
        med = RCQ._r(_mrst.median(p[5] for p in RC_BY[s_][fid]))
        nm = re.sub(r' (replacement|repair)$', '', RC_LOW(RC_Q(s_)))
        return nm[:1].upper() + nm[1:], med
    except Exception:
        return None


def _mr_bold(sub):
    if '<b>' in sub: return sub
    sub = re.sub(r'Used: \$([\d,]+) to \$([\d,]+)', r'Used <b>$\1–\2</b>', sub)
    return re.sub(r'(?<![\w$>])(\$?\d[\d,]*(?:\.\d+)?)(?![\w<])', r'<b>\1</b>', sub) if '<b>' not in sub else sub


def _mr_rivals(fid):
    return [o for o in RIVALS.get(fid, []) if o in FY]


def _mr_hub_subs(fid, f, doc, short):
    i = _mr_start(doc, r'<section\b[^>]*class="mhb"')
    if i < 0: return doc
    j = _mr_close(doc, i, 'section')
    if j < 0: return doc
    hub = doc[i:j]
    hub = hub.replace('<small>Step by step at the car · free with an account</small>', '<small>Step by step at the car</small>', 1)
    rc = _mr_rc_top(fid)
    if rc: hub = re.sub(r'<small>Top repair: [^<]*</small>', f'<small>Top repair <b>{_mre(rc[0])} {rc[1]}</b></small>', hub, count=1)
    me = LS(fid) if 'LS' in globals() else None
    rv = [(o, LS(o)) for o in _mr_rivals(fid)[:2]]
    if me is not None and rv and all(s is not None for _, s in rv):
        sn = lambda o: _mre(FY[o]['name'].split(' ', 1)[-1])
        hub = re.sub(r'(id="p-compare".*?<small>)[^<]*(</small>)', lambda m: m.group(1) + f'<b>{me}</b> vs ' + ' · '.join(f'{sn(o)} <b>{s}</b>' for o, s in rv) + m.group(2), hub, count=1, flags=re.S)
    hub = re.sub(r'(<span class="mhc-t">(?:<b|<h2)[^>]*>.*?</(?:b|h2)><small>)(.*?)(</small>)', lambda m: m.group(1) + _mr_bold(m.group(2)) + m.group(3), hub, flags=re.S)
    return doc[:i] + hub + doc[j:]


def _mr_who(fid, f, c, doc, short):
    sub_of = lambda sid: (lambda m: _mrh.unescape(re.sub(r'<[^>]+>', '', m.group(1))) if m else '')(re.search(rf'id="{sid}".*?<small>(.*?)</small>', doc, flags=re.S))
    has_id = lambda sid: f'id="{sid}"' in doc
    G = []
    # buying
    b = []
    m = re.search(r'<a class="mhc mhc-d" href="(/checklist/[^"]+)"', doc)
    if m: b.append(('checklist', 'Before-you-buy checklist', 'Step by step at the car', m.group(1), 'Checklist'))
    if has_id('mhb-years'): b.append(('years', 'Which years to buy', sub_of('mhb-years'), '#mhb-years', 'best years'))
    if has_id('mhb-afford'): b.append(('afford', 'Can you afford it?', sub_of('mhb-afford').replace('Used: ', 'Used '), '#mhb-afford', 'prices'))
    b.append(('lc', 'Listing Checker', 'Use AI to check a listing for free', '/listing-check/', 'listing check'))   # 12-02 round 2 (lck_card.py)
    b.append(('insurance', 'Insurance per month', 'Compare insurers in your state', '/insurance/', 'insurance'))
    b.append(('loans', 'Car loan rates', 'What a loan costs this month', '/car-loan-rates/', 'loans'))
    b.append(('budget', 'Find a car for your budget', 'The most reliable cars at each price', '/budget/', 'budget'))
    G.append(('buy', "I'm buying one", b, True))
    # owning
    o = []
    n, y0, _ = MODEL_RECALLS(fid) if 'MODEL_RECALLS' in globals() else (0, None, None)
    m = re.search(r'href="(/recalls/[a-z0-9-]+/[a-z0-9-]+/)"', doc)
    if m and n: o.append(('recalls', 'Recalls', f'{n} recall campaigns since {y0}', m.group(1), 'Recalls'))
    if has_id('hx-alerts'): o.append(('alerts', 'Recall alerts', 'An email when a new recall comes out', '#hx-alerts', 'alerts'))
    if has_id('mhb-problems'): o.append(('problems', 'Problems & repairs', sub_of('mhb-problems'), '#mhb-problems', 'repairs'))
    if f'href="/cars/{fid}/engines/"' in doc: o.append(('engines', 'Engines & versions', sub_of_link(doc, f'/cars/{fid}/engines/'), f'/cars/{fid}/engines/', 'engines'))
    elif has_id('mhb-engines'): o.append(('engines', 'Engines & versions', sub_of('mhb-engines'), '#mhb-engines', 'engines'))
    o.append(('cel', 'Check engine light on?', 'Look up the code', '/check-engine-light/', 'engine codes'))
    o.append(('vin', 'Check a VIN', 'Free decoder and recall check', '/vin/', 'VIN check'))
    if has_id('hx-opinion'): o.append(('opinion', 'Share your take', 'Tell other readers what it’s like', '#hx-opinion', 'your take'))
    G.append(('own', 'I own one', o, True))
    # selling
    s = []
    if has_id('mhb-afford'):
        s.append(('value', 'What’s it worth?', 'Free estimate for your year and miles', f'/car-value/?m={fid}', 'What it’s worth'))
        s.append(('prices', 'Prices by year', sub_of('mhb-afford').replace('Used: ', 'Used '), '#mhb-afford', 'prices by year'))
    if m and n: s.append(('recalls', 'Open recalls', 'Fixed free at any dealer', m.group(1), 'open recalls'))
    G.append(('sell', "I'm selling one", s, True))
    # compare
    k = []
    if has_id('p-compare'):
        rv = _mr_rivals(fid)
        k.append(('compare', 'Head to head', 'vs ' + ', '.join(FY[x]['name'].split(' ', 1)[-1] for x in rv[:3]) + (f' and {len(rv) - 3} more' if len(rv) > 3 else ''), '#p-compare', 'Rivals'))
    k.append(('years', 'Every year, best to worst', f'Every {short} year by owner complaints', '#years', 'every year'))
    k.append(('rankings', 'Where it ranks', 'Every car by Lemon Score', '/rankings/', 'rankings'))
    if f'href="/cars/{fid}/youtube/"' in doc: k.append(('youtube', 'What owners say', sub_of_link(doc, f'/cars/{fid}/youtube/'), f'/cars/{fid}/youtube/', 'YouTube'))
    k.append(('vote', 'Vote', 'Most reliable brand, best years', '/vote/', 'votes'))
    G.append(('cmp', 'Compare & fun', k, True))
    G = [g for g in G if len(g[2]) >= 2]
    if len(G) < 2: return ''
    car = (lambda m: m.group(1) if m else '')(re.search(r'<div class="yx-stage"[^>]*><img\b[^>]*?\bsrc="([^"]+)"', doc))
    pics = {'buy': car, 'own': '/assets/icons/wrench.webp', 'sell': '/assets/icons/wallet.webp', 'cmp': '/assets/icons/scale.webp'}
    hint = lambda subs: (lambda t: t[:1].upper() + t[1:])(', '.join(x[4] for x in subs[:3])) if subs else ''
    cards, panels = [], []
    for key, title, subs, dark in G:
        pic = pics.get(key)
        img = f'<img src="{_mre(pic)}" alt="" loading="lazy" decoding="async">' if pic else ''
        cards.append(f'<button type="button" class="mr-c{" mr-dark" if dark else ""}{" mr-car" if key == "buy" else ""}" data-g="{key}" aria-expanded="false" aria-controls="mr-g-{key}">'
                     f'<span class="mr-ct"><b>{_mre(title)}</b><small>{_mre(hint(subs))}</small></span>{img}</button>')
        rows = ''.join(f'<a class="mr-sc" href="{_mre(u)}" data-mr="{key}:{sk}"><span><b>{_mre(t)}</b>{f"<small>{_mre(st)}</small>" if st else ""}</span><i aria-hidden="true">›</i></a>'
                       for sk, t, st, u, _ in subs)
        panels.append(f'<div class="mr-gp" id="mr-g-{key}" data-g="{key}" hidden>'
                      f'<div class="mr-gh"><button type="button" class="mr-back" aria-label="Back to all">‹</button><h3 tabindex="-1">{_mre(title)}</h3></div>{rows}</div>')
    return (f'<section class="mr-who" aria-labelledby="mr-who-h"><h2 class="mr-who-h" id="mr-who-h">What brings you here?</h2>'
            f'<div class="mr-wg">{"".join(cards)}</div>{"".join(panels)}</section>')


def sub_of_link(doc, href):
    m = re.search(rf'href="{re.escape(href)}"><span class="mhc-t">.*?<small>(.*?)</small>', doc, flags=re.S)
    return _mrh.unescape(re.sub(r'<[^>]+>', '', m.group(1))) if m else ''


# ---------------------------------------------------------------- M2: the Engines tab
def _mr_engines(fid, f, doc, short):
    i = doc.find('<div class="engc">')
    if i < 0 or 'TAB' not in globals(): return doc
    j = _mr_close(doc, i)
    if j < 0: return doc
    try: gs = TAB.groups(fid) or []
    except Exception: gs = []
    gs = [g for g in gs if g.get('years')]
    if len(gs) < 2: return doc
    _sc = YTS.get(fid) or {}
    ysc = {yy: _sc[str(yy)]['score'] for yy in yt_rank_map(f) if str(yy) in _sc and _sc[str(yy)].get('score') is not None}
    gm = {gi: sum(ysc[y] for y in g['years'] if y in ysc) / k for gi, g in enumerate(gs) if (k := sum(1 for y in g['years'] if y in ysc))}
    rk = {gi: r + 1 for r, (gi, _) in enumerate(sorted(gm.items(), key=lambda kv: -kv[1]))}
    last = max(v['y'] for v in f['years'])
    cur = [gi for gi, g in enumerate(gs) if max(g['years']) >= last - 1]
    old = [gi for gi, g in enumerate(gs) if gi not in cur and max(g['years']) <= 2000]
    mid = [gi for gi, g in enumerate(gs) if gi not in cur and gi not in old]
    if not cur: cur, mid = mid[-4:], mid[:-4]
    byrk = lambda ids: sorted(ids, key=lambda gi: (rk.get(gi, 999), -max(gs[gi]['years'])))
    span = lambda ys: TAB._span(sorted(ys)) if hasattr(TAB, '_span') else f'{min(ys)}–{max(ys)}'
    pages = {v['y'] for v in f['years']}
    href = lambda g: (lambda y: f' href="/cars/{fid}/{y}/"' if y else '')(max((y for y in g['years'] if y in pages), default=None))
    idat = lambda g: f' id="eng-{_mre(g["id"])}"' if g.get('id') else ''
    yt = lambda gi: f'<span class="mr-eyt">YouTube #{rk[gi]}</span>' if gi in rk else ''
    tiles = []
    for gi in byrk(cur):
        g = gs[gi]; im = g.get('img') or {}
        tiles.append(f'<a class="mr-et"{idat(g)}{href(g)} data-mr="eng:{_mre(g.get("id", ""))}">{yt(gi)}'
                     + (f'<img src="{_mre(im["src"])}" alt="{_mre(f["name"])} {_mre(g["name"])} engine illustration (AI)" width="{im.get("w", 640)}" height="{im.get("h", 600)}" loading="lazy" decoding="async">' if im.get('src') else '<span class="mr-eph"></span>')
                     + f'<b>{_mre(g["name"])}</b><small>{span(g["years"])}</small></a>')
    row = lambda gi: (f'<a class="mr-er"{idat(gs[gi])}{href(gs[gi])} data-mr="eng:{_mre(gs[gi].get("id", ""))}"><span><b>{_mre(gs[gi]["name"])}</b><small>{span(gs[gi]["years"])}</small></span>'
                      f'<em>{"#" + str(rk[gi]) if gi in rk else "–"}</em><i aria-hidden="true">›</i></a>')
    out = [f'<div class="mr-eh"><h3>Sold today</h3><small>YouTube rank of {len(gs)} engines since {min(min(g["years"]) for g in gs)}</small></div>'
           f'<div class="mr-ets">{"".join(tiles)}</div>']
    if mid:
        out.append(f'<h3 class="mr-eh2">{min(min(gs[gi]["years"]) for gi in mid)}–{max(max(gs[gi]["years"]) for gi in mid)}</h3><div class="mr-list">{"".join(row(gi) for gi in byrk(mid))}</div>')
    if old:
        o_sorted = sorted(old, key=lambda gi: min(gs[gi]['years']))
        out.append(f'<details class="mr-list mr-eold"><summary><span><b>{min(min(gs[gi]["years"]) for gi in old)}–{max(max(gs[gi]["years"]) for gi in old)}</b>'
                   f'<small>{len(old)} more engine{"s" * (len(old) != 1)}, {_mre(gs[o_sorted[0]]["name"].split()[-1])} to {_mre(gs[o_sorted[-1]]["name"].split()[-1])}</small></span><i aria-hidden="true">›</i></summary>'
                   + ''.join(row(gi) for gi in byrk(old)) + '</details>')
    out.append(f'<p class="mr-enote">Complaints aren’t split by engine (owners rarely say which), so each year is scored as one car.'
               f'<details class="ls-ii"><summary aria-label="What this means"><span class="ls-iic">{_LS_INFO}</span></summary><span class="ls-iit">The YouTube rank is each engine’s average YouTube owner score over the years it was sold, best first. Tap an engine for its newest year’s full report.</span></details></p>')
    if f'href="/cars/{fid}/engines/"' in doc:
        out.append(f'<a class="mr-btn" href="/cars/{fid}/engines/" data-mr="eng:all">Every {_mre(short)} engine</a>')
    return doc[:i] + f'<div class="engc mr-eng">{"".join(out)}</div>' + doc[j:]


# ---------------------------------------------------------------- M3: the hub Compare card
def _mr_compare(fid, f, doc):
    i = doc.find('<section class="mhb-i" id="p-compare">')
    if i < 0: return doc
    e = _mr_close(doc, i, 'section')
    k = doc.find('<div class="cpl-b">', i)
    if e < 0 or k < 0 or k > e: return doc
    ke = _mr_close(doc, k)
    rv = _mr_rivals(fid)
    if not rv or ke < 0: return doc
    me = LS(fid) if 'LS' in globals() else None
    def pic(x):
        ph = (YSL.model_img(x) if hasattr(YSL, 'model_img') else None) or mphoto(x)
        return f'<img src="{_mre(rsmall(ph["src"]))}" alt="" loading="lazy" decoding="async">' if ph and ph.get('src') else '<span class="mr-rp"></span>'
    def row(x, s, mine):
        cl, w = ls_band(s) if s is not None else ('mid', 'No Lemon Score yet')
        inner = (f'{pic(x)}<span class="mr-rn"><b>{_mre(FY[x]["name"])}</b><small class="{cl}">{_mre(w)}</small></span>'
                 f'<b class="mr-rs {cl}">{s if s is not None else "–"}</b>')
        if mine: return f'<div class="mr-r mr-me">{inner}<i></i></div>'
        return f'<a class="mr-r" href="{cmpu(fid, x)}" data-mr="cmp:{x}">{inner}<i aria-hidden="true">›</i></a>'
    others = sorted(((x, LS(x) if 'LS' in globals() else None) for x in rv), key=lambda t: (t[1] is None, -(t[1] or 0)))
    body = (f'<div class="cpl-b mr-cmp"><p class="mr-cmph">{_mre(f["name"])} vs {len(rv)} rival{"s" * (len(rv) != 1)}</p><div class="mr-list">'
            + row(fid, me, True) + ''.join(row(x, s, False) for x, s in others) + '</div>'
            f'<p class="mr-cap">Lemon Score, out of 100. Tap a rival for every year side by side.</p>'
            f'<a class="mr-btn" href="/compare/?cars={fid}" data-mr="cmp:any">Compare with any car</a></div>')
    return doc[:k] + body + doc[ke:]


# ---------------------------------------------------------------- M4: Reader opinions
def _mr_opinions(fid, doc, short):
    i = _mr_start(doc, r'<section\b[^>]*\bid="opinions"')
    if i < 0: return doc
    e = _mr_close(doc, i, 'section')
    if e < 0: return doc
    s = doc[i:e]
    s = re.sub(r'class="yc opn"', 'class="yc opn mr-op"', s, count=1)
    n = s.count('<article class="opn-i"'); yes = s.count('Would buy again'); no = s.count('Wouldn’t buy again')
    head = (f'<div class="mr-oh"><h2 class="opn-h">Reader opinions</h2><details class="ls-ii"><summary aria-label="What this means"><span class="ls-iic">{_LS_INFO}</span></summary>'
            '<span class="ls-iit">Opinions from Lemon Index readers about this car. Each one is checked automatically before it shows (no links, personal details or swearing). They are not part of the Lemon Score or the Complaint Score.</span></details></div>'
            '<p class="mr-osub">From Lemon Index readers. Not part of the score.</p>'
            + (f'<p class="mr-ob"><span><b class="{"good" if yes * 2 >= yes + no else "bad"}">{yes}</b> of {yes + no}</span><em>would buy it again</em></p>' if yes + no else '<p class="mr-ob" hidden></p>')
            )   # 12-03 AdSense fix 2: the "No reader opinions yet. Be the first." line is gone (mr.js skips a missing .mr-oe)
    s = re.sub(r'<h2 class="opn-h"[^>]*>.*?</h2>', lambda m: head, s, count=1, flags=re.S)
    s = re.sub(r'<b>Share your opinion about the [^<]*</b>', '<b>Share your take</b>', s, count=1)
    return doc[:i] + s + doc[e:]


# ---------------------------------------------------------------- M5: number-first Quick answers
def _mr_qa_num(fid, f, c, q, a):
    """(big, line, cls) for one Quick answer, from the same data the sentence came from; None = keep the plain answer"""
    t = re.sub(r'<[^>]+>', '', _mrh.unescape(a))
    li = c.get('li') if c else None
    if re.search(r'^Is the .+ reliable\?$', q) and li is not None:
        w = re.match(r'(Yes|No|Mostly|Somewhat|Not overall|Not really|About average|It is about average)\b', t)
        cl = 'bad' if li > 115 else 'good' if li < 90 else ''
        return ((w.group(1).replace('It is about average', 'About average') + ' · ' if w else '') + str(round(li)),
                f'Complaint Score (100 = average car): {plain(li) if li < 90 or li > 110 else "about as many complaints as the average car"}.', cl)
    if q.endswith('a good car?'):
        s = LS(fid) if 'LS' in globals() else None
        if s is not None:
            cl, w = ls_band(s); return str(s), f'Lemon Score out of 100 · {w}.', cl
        if li is not None: return str(round(li)), 'Complaint Score (100 = average car, lower is better).', 'bad' if li > 115 else 'good' if li < 90 else ''
        return None
    yv = {v['y']: v for v in f['years']}
    if re.search(r'best .+ years to buy\?$', q):
        ys = [int(y) for y in re.findall(r'\b((?:19|20)\d\d)\b', t)][:3]
        ys = list(dict.fromkeys(ys))
        if not ys or 'No ' in t[:4] or t.startswith('Only'): return None
        lis = [round(yv[y]['li']) for y in ys if y in yv and yv[y].get('li') is not None]
        return ' · '.join(map(str, ys)), (f'Fewest complaints per car sold: {", ".join(map(str, lis))} (100 = average).' if len(lis) == len(ys) else 'Fewest complaints per car sold.'), 'good'
    if 'stay away from' in q:
        ys = list(dict.fromkeys(int(y) for y in re.findall(r'\b((?:19|20)\d\d)\b', t)))[:3]
        if not ys or t.startswith(('No ', 'Only')): return None
        v = yv.get(ys[0]); pt = (v.get('parts') or [None])[0] if v else None
        line = (f'{ys[0]}: {x_avg(v["li"])} the average car’s complaints' + (f', {pt[1]}% about {pt[0]}' if pt else '') + '.') if v and v.get('li') else ''
        return ' · '.join(map(str, ys)), line, 'bad'
    if q.startswith('How many recalls'):
        n, y0, y1 = MODEL_RECALLS(fid)
        if not n: return None
        rc = sorted(((v['y'], len(extra(fid, v['y']).get('recalls') or [])) for v in f['years']), key=lambda t_: -t_[1])
        return str(n), f'Recall campaigns, {y0}–{y1} models.' + (f' Most: the {rc[0][0]} ({rc[0][1]}).' if rc and rc[0][1] else ''), ''
    if re.search(r'most common .+ problems\?$', q):
        iss = [(NICE(p_), k_) for p_, k_ in (c.get('issues') or [])][:3] if c else []
        if len(iss) < 2: return None
        return iss[0][0][:1].upper() + iss[0][0][1:], f'{iss[0][1]}% of complaints, then ' + ' and '.join(f'{n_} {k_}%' for n_, k_ in iss[1:]) + '.', ''
    if q.endswith('repairs cost?'):
        try:
            _rcl = RC_LINKS(fid)
            meds = [(RC_LOW(RC_Q(s_)), RCQ._r(_mrst.median(p[5] for p in RC_BY[s_][fid])), n_) for _, s_, n_ in _rcl[:3]]
        except Exception: return None
        if not meds: return None
        nm = lambda x: re.sub(r' (replacement|repair)$', '', x)
        return meds[0][1], f'Typical {nm(meds[0][0])} bill ({meds[0][2]} owners).' + (' ' + ', '.join(f'{nm(x)[:1].upper() + nm(x)[1:]} {m_}' for x, m_, _ in meds[1:]) + '.' if len(meds) > 1 else ''), ''
    return None


def _mr_qa(fid, f, c, doc):
    i = doc.find('<section class="yqa">', doc.find('id="hx-qa"'))
    if i < 0 or doc.find('id="hx-qa"') < 0: return doc
    e = _mr_close(doc, i, 'section')
    if e < 0: return doc
    s = doc[i:e]
    def one(m):
        q, a = _mrh.unescape(re.sub(r'<[^>]+>', '', m.group(1))), m.group(2)
        try: r = _mr_qa_num(fid, f, c, q, a)
        except Exception: r = None
        if not r: return f'<details class="qa mr-qa"><summary><h3 class="qh">{m.group(1)}</h3><span class="mr-qm">Answer</span></summary><p>{a}</p></details>'
        big, line, cl = r
        return (f'<details class="qa mr-qa"><summary><h3 class="qh">{m.group(1)}</h3><span class="mr-qb{" " + cl if cl else ""}">{_mre(big)}</span>'
                f'<span class="mr-ql">{_mre(line)}</span><span class="mr-qm">Full answer</span></summary><p>{a}</p></details>')
    s2 = re.sub(r'<details class="qa"><summary><h3 class="qh">(.*?)</h3></summary><p>(.*?)</p></details>', one, s, flags=re.S)
    s2 = s2.replace('<section class="yqa"><h2>Quick answers.</h2>', '<section class="yqa mr-yqa"><h2>Quick answers</h2>', 1)
    return doc[:i] + s2 + doc[e:]


# ---------------------------------------------------------------- M6: Every year in one table
def _mr_table(fid, f, doc):
    m = re.search(r'<details class="yd"><summary>Every year in one table</summary><div class="tw"><table class="stk">(.*?)</table></div></details>', doc, flags=re.S)
    if not m: return doc
    rows = re.findall(r'<tr>(.*?)</tr>', m.group(1), flags=re.S)
    early = {v['y'] for v in f['years'] if v.get('early')}
    data = []
    for r in rows:
        cells = {}
        for a, v in re.findall(r'<td([^>]*)>(.*?)</td>', r, flags=re.S):
            lab = re.search(r'data-label="([^"]+)"', a); cl = re.search(r'class="([^"]*)"', a)
            if lab: cells[lab.group(1)] = (cl.group(1) if cl else '', v)
        if not cells: continue   # the header row
        if 'Year' not in cells or 'Index' not in cells: return doc
        ym = re.search(r'>(\d{4})<', cells['Year'][1]) or re.search(r'(\d{4})', cells['Year'][1])
        if not ym: return doc
        data.append((int(ym.group(1)), cells))
    if not data: return doc
    data.sort(key=lambda t: -t[0])
    txt = lambda h: re.sub(r'<[^>]+>', '', h).strip()
    out = []
    for y, cl in data:
        ic, iv = cl['Index']; iv = txt(iv)
        sc_cls = 'mute' if y in early or 'na' in ic.split() else 'bad' if 'bad' in ic.split() else ''
        tp = txt(cl.get('Top complaint', ('', '—'))[1]); tm = re.match(r'(.+?) \((\d+%)\)$', tp)
        tpc = f'{_mre(tm.group(1)[:1].upper() + tm.group(1)[1:])} <span>{tm.group(2)}</span>' if tm else _mre(tp)
        yl = cl['Year'][1]
        out.append(f'<tr><th scope="row">{yl.replace(str(y), f"{y}", 1)}</th><td class="{sc_cls}"><b>{_mre(iv)}</b>{"<small>p</small>" if y in early and iv not in ("—", "") else ""}</td>'
                   f'<td>{_mre(txt(cl.get("Complaints", ("", "—"))[1]))}</td><td>{_mre(txt(cl.get("Recalls", ("", "—"))[1]))}</td>'
                   f'<td>{_mre(txt(cl.get("MPG", ("", "—"))[1]))}</td><td class="mr-tt">{tpc}</td></tr>')
    # crash test: one line, runs of the same NHTSA overall rating, newest first
    runs = []
    for y, cl in sorted(data):
        st = re.search(r'aria-label="(\d(?:\.\d)?) out of 5 stars"', cl.get('Crash test', ('', ''))[1])
        k = f'{st.group(1)}★' if st else None
        if runs and runs[-1][2] == k and runs[-1][1] == y - 1: runs[-1][1] = y
        else: runs.append([y, y, k])
    rated = [r for r in runs if r[2]]
    sp = lambda a, b: f'{a}' if a == b else f'{a}–{b}'
    crash = ''
    if rated:
        crash = ('Crash test (NHTSA overall): ' + ' · '.join(f'{r[2]} {sp(r[0], r[1])}' for r in reversed(rated))
                 + (f' · not rated {sp(runs[0][0], runs[0][1])}' if runs[0][2] is None else '') + '.')
    tbl = (f'<details class="yd mr-yd"><summary>Every year in one table</summary><p class="mr-tcap">Score = Complaint Score: 100 = average car, lower is better. p = partial (too new).</p>'
           f'<div class="mr-tw"><table class="mr-tbl"><thead><tr><th scope="col">Year</th><th scope="col">Score</th><th scope="col">Compl.</th><th scope="col">Recalls</th><th scope="col">MPG</th><th scope="col">Top complaint</th></tr></thead>'
           f'<tbody>{"".join(out)}</tbody></table></div>'
           + (f'<p class="mr-crash">{crash}</p>' if crash else '')
           + '<a class="mr-btn2" href="/data/lemon-index-by-year.csv" download data-mr="data:csv">Download the data (CSV)</a></details>')
    return doc[:m.start()] + tbl + doc[m.end():]


# ---------------------------------------------------------------- the hook
def MR_HOOK(path, doc):
    m = _MR_PATH.match(path or '')
    if not m: return doc
    fid = m.group(1)
    if m.group(2):   # /cars/<id>/youtube/: only the generation chips fix (mr.css)
        return doc.replace('</head>', _MR_CSS + '</head>', 1) if 'class="yot' in doc and _MR_CSS not in doc else doc
    f = FY.get(fid)
    if not f or 'class="mh-score"' not in doc or 'class="mhb"' not in doc or ('LS' in globals() and LS(fid) is None): return doc
    c = BYNAME.get(f['name'])
    short = _mr_short(f, doc)
    steps = (('top', lambda d: _mr_top(fid, f, c, d)), ('hubsubs', lambda d: _mr_hub_subs(fid, f, d, short)),
             ('engines', lambda d: _mr_engines(fid, f, d, short)), ('compare', lambda d: _mr_compare(fid, f, d)),
             ('opinions', lambda d: _mr_opinions(fid, d, short)), ('qa', lambda d: _mr_qa(fid, f, c, d)), ('table', lambda d: _mr_table(fid, f, d)))
    for nm, fn in steps:
        try: doc = fn(doc)
        except Exception as ex: print(f'MR_HOOK {fid} {nm}: {type(ex).__name__}: {ex}')
    try:
        who = _mr_who(fid, f, c, doc, short)
        if who:
            i = doc.find('<div class="mh-score">'); j = _mr_close(doc, i) if i >= 0 else -1   # 12-05 (Elijah OK'd mock): right under the score, above the tiles
            if j > 0: doc = doc[:j] + who + doc[j:]
            else:
                i = _mr_start(doc, r'<section\b[^>]*class="mhb"')
                if i >= 0: doc = doc[:i] + who + doc[i:]
    except Exception as ex: print(f'MR_HOOK {fid} who: {type(ex).__name__}: {ex}')
    if _MR_CSS not in doc: doc = doc.replace('</head>', _MR_CSS + _MR_JS + '</head>', 1)
    return doc
