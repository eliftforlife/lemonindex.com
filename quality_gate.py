# 11-18 (AdSense "Low value content" -> Mediavine prep, Elijah: "if all of them help, go ahead"): the thin-page gate.
# 12-03 (AdSense re-review, Elijah approved fix 1): one tier for every template page type, all thresholds in QG below. Goal: about
# 1,000-1,500 indexable pages (was ~6,950), so a reviewer who samples the site lands on pages with real data, not near-identical templates.
# Run by build.py right after the sitemap URL list is made. Thin pages stay on the site for visitors and video links (noindex,follow: Google
# still follows their links) but leave search and the sitemap.
#
# A page is thin (QG keys in brackets):
#   /cars/<model>/<year>/                       under YEAR_MIN owner complaints for that model year (page_dates.json facts)
#   /cars/<model>/<year>/<sub>/                 always: problems, repairs, recalls, engines, mileage (the year page carries the same data)
#   /cars/<model>/<year>/advanced/              always (old address; most are redirect stubs now)
#   /cars/<model>/                              with complaint data: under MODEL_MIN complaints over all its years;
#                                               without (performance, specs or YouTube-only pages): under WORDS_MIN words in <main>
#   /cars/<model>/<sub>/                        (0-60, buying, youtube, engines, problems, transmission, specs ...) under WORDS_MIN words, or its car page is thin
#   /cars/<model>/years-to-avoid/               only when its model page is thin (12-05: short by design, see yta_pages.py)
#   /jdm|supercars|motorcycles|planes/<x>/ and their <sub>/, /brands/<x>/, /engines/<x>/   under WORDS_MIN words in <main> (sub: or its parent is thin)
#   /motorcycles/<bike>/<year>/, /planes/<x>/<y>/   always (made automatically, little text of their own)
#   YouTube-only request pages (yt_req_pages.py)    always (a score table and video list, little of their own)
#   /compare/<a>-vs-<b>/                        always (the /compare/ tool stays indexed)
#   /repair-cost/<repair>/                      under REPAIR_HUB_MIN owner reports
#   /repair-cost/<repair>/<model>/              under REPAIR_MIN owner repair bills
#   /check-engine-light/<code>/                 under CODE_MIN owner complaints naming the code
#   /check-engine-light/<code>/<model>/         under CODE_MODEL_MIN owner complaints naming the code
#   /recalls/<make>/<model>/                    under RECALL_MIN recall campaigns
#   /coming-soon/                               always (a donation teaser, not content)
# ...unless the page earned real search clicks: CLICKS_MIN+ non-brand clicks in the newest 28-day Search Console window
# (0 HQ/Autopost/gsc/gsc.db, read-only; non-brand = the query has none of BRAND_RX). 12-03: this replaces the old "any page Google has shown
# stays indexed" exception (data/gsc_seen.json is still written for ans_box.py and moto_parts.py, but no longer keeps a page indexed):
# the template types brought ~16 non-brand clicks in 28 days, so impressions alone were keeping thousands of thin pages in.
# Not touched: home, hubs, trust pages, studies/rankings, best lists, electric, UK MOT, symptoms, insurance (INS_THIN), engine hubs.
# Quick builds (quick_mode.py) reuse the last full build's list (data/thin_pages.json), so quick and full builds agree.
import sqlite3 as _sq, collections as _qgc
_QG_DB = r'C:\Users\elift\Desktop\Eliftforlife youtube\0 HQ\Autopost\gsc\gsc.db'
_QG_SEEN_F, _QG_THIN_F = 'data/gsc_seen.json', 'data/thin_pages.json'
_QG_NOI = '<meta name="robots" content="noindex,follow">'
QG = {
    'YEAR_MIN': 1000,        # complaints for one model year: keeps the ~210 strongest of ~3,700 year pages (750 kept ~340, 500 ~590)
    'MODEL_MIN': 500,        # complaints over all years of a model (keeps ~225 of the ~260 scored models)
    'WORDS_MIN': 800,        # words in <main> (nav, scripts, styles left out) for pages without a complaint count of their own
    'REPAIR_MIN': 50,        # owner repair bills behind one repair x model page (was 20)
    'REPAIR_HUB_MIN': 100,   # owner reports behind one repair hub page
    'CODE_MIN': 100,         # owner complaints naming one engine code (was 25)
    'CODE_MODEL_MIN': 25,    # owner complaints naming one code on one model (unchanged)
    'RECALL_MIN': 20,        # recall campaigns on one model's recall page
    'CLICKS_MIN': 3,         # non-brand Search Console clicks in the newest 28-day window that keep a page indexed anyway
    'BRAND_RX': r'lemon|index|l[ie]m+on|lenon|leman',   # brand searches and their misspellings ("limonindex", "lenon index")
}

def _qg_seen():
    seen = set(_jl(_QG_SEEN_F) or [])
    if os.path.exists(_QG_DB):
        try:
            c = _sq.connect(f'file:{_QG_DB}?mode=ro', uri=True)
            for (pg,) in c.execute("select distinct page from rows where site='https://lemonindex.com/' and impr > 0"):
                seen.add(pg.replace('https://lemonindex.com', '').split('#')[0].split('?')[0] or '/')
            c.close()
        except Exception as ex: print('quality gate: gsc.db not read:', ex)
    return seen

def _qg_clicks():
    """{page: non-brand clicks} in the newest 28-day window of gsc.db (read-only)"""
    out = _qgc.Counter()
    if not os.path.exists(_QG_DB): return out
    try:
        c = _sq.connect(f'file:{_QG_DB}?mode=ro', uri=True); S = 'https://lemonindex.com/'
        end = c.execute("select max(end) from rows where site=? and window='cur'", (S,)).fetchone()[0]
        for q, pg, n in c.execute("select query, page, clicks from rows where site=? and window='cur' and end=?", (S, end)):
            if not re.search(QG['BRAND_RX'], (q or '').lower()): out[pg.replace('https://lemonindex.com', '').split('#')[0].split('?')[0] or '/'] += n or 0
        c.close()
    except Exception as ex: print('quality gate: gsc.db clicks not read:', ex)
    return out

def _qg_file(u): return os.path.join(OUT, u.strip('/'), 'index.html')

def _qg_head(u, n=6000):
    try: return open(_qg_file(u), encoding='utf-8').read(n)
    except OSError: return ''

def _qg_num(u, rx):
    m = re.search(rx, _qg_head(u)); return int(m.group(1).replace(',', '')) if m else None

_QG_WC = {}
_QG_DROP = re.compile(r'<(script|style|nav|svg|noscript|template)\b.*?</\1>', re.S | re.I)
def _qg_words(u):
    """words in the page's <main>, without nav, scripts and styles (the audit's measure)"""
    if u not in _QG_WC:
        try: s = open(_qg_file(u), encoding='utf-8').read()
        except OSError: _QG_WC[u] = None; return None
        i = s.find('<main'); j = s.rfind('</main>')
        s = s[i:j] if i >= 0 and j > i else s
        _QG_WC[u] = len(html.unescape(re.sub(r'<[^>]+>', ' ', _QG_DROP.sub(' ', s))).split())
    return _QG_WC[u]

_QG_CODES = {c.lower(): v.get('n', 0) for c, v in ((globals().get('EC') or {}).get('codes') or {}).items()}
_QG_YTQ = {ytq_url(p) for p in globals().get('YTQ_LIVE', ())} if 'ytq_url' in globals() else set()
_QG_YSUM = _qgc.Counter()   # model page -> complaints summed over its year pages (for models whose own page has no facts)
for _u, _e in PD.items():
    _m = re.fullmatch(r'(/cars/[^/]+/)(?:gl[ec]/)?\d{4}/', _u)
    if _m and isinstance(_e, dict) and _e.get('f'): _QG_YSUM[_m.group(1)] += _e['f'][0]
_QG_SECT = r'(?:jdm|supercars|motorcycles|planes)'

def _qg_thin(u):
    """why u is thin (a short reason), or None to keep it indexed"""
    W = QG['WORDS_MIN']
    few_words = lambda: (_qg_words(u) or 0) < W
    if u == '/coming-soon/': return 'coming soon'
    if re.fullmatch(r'/cars/[^/]+/(?:gl[ec]/)?\d{4}/advanced/', u): return 'advanced'
    if re.fullmatch(r'/cars/[^/]+/(?:gl[ec]/)?\d{4}/[^/]+/', u): return 'year subpage'
    if re.fullmatch(r'/cars/[^/]+/(?:gl[ec]/)?\d{4}/', u):
        f = (PD.get(u) or {}).get('f'); return 'year page: few complaints' if not f or f[0] < QG['YEAR_MIN'] else None
    if re.fullmatch(r'/compare/[^/]+/', u): return 'compare'
    if u in _QG_YTQ: return 'YouTube-only request page'
    if re.fullmatch(r'/cars/[^/]+/(?:gl[ec]/)?', u):
        f = (PD.get(u) or {}).get('f'); n = f[0] if f else _QG_YSUM.get(u)
        if n is not None: return 'model: few complaints' if n < QG['MODEL_MIN'] else None
        return 'model without complaint data: few words' if few_words() else None
    # 12-05 /cars/<model>/years-to-avoid/ (yta_pages.py): short on purpose (answer first) and built only for models with avoid or best years
    # from mature years, so its word count isn't the measure: it follows its model page (thin model page = thin years-to-avoid page)
    _yta = re.fullmatch(r'(/cars/.+/)years-to-avoid/', u)
    if _yta: return 'years to avoid: model page thin' if _qg_thin(_yta.group(1)) else None
    if re.fullmatch(r'/cars/[^/]+/[^/]+/', u):
        return 'model subpage' if few_words() or _qg_thin(re.sub(r'[^/]+/$', '', u)) else None
    if re.fullmatch(rf'/(?:motorcycles|planes)/[^/]+/\d{{4}}/', u): return 'auto year page'
    if re.fullmatch(rf'/{_QG_SECT}/[^/]+/', u) or re.fullmatch(r'/(?:brands|engines)/[^/]+/', u):
        return 'specs/YouTube page: few words' if few_words() else None
    if re.fullmatch(rf'/{_QG_SECT}/[^/]+/[^/]+/', u):
        return 'specs subpage' if few_words() or _qg_thin(re.sub(r'[^/]+/$', '', u)) else None
    if re.fullmatch(r'/repair-cost/[^/]+/', u):
        n = _qg_num(u, r'from (\d[\d,]*) reports'); return 'repair hub: few reports' if n is not None and n < QG['REPAIR_HUB_MIN'] else None
    if re.fullmatch(r'/repair-cost/[^/]+/[^/]+/', u):
        n = _qg_num(u, r'from (\d[\d,]*) owner reports'); return 'repair x model: few bills' if n is not None and n < QG['REPAIR_MIN'] else None
    m = re.fullmatch(r'/check-engine-light/([a-z0-9]+)/', u)
    if m:
        n = _QG_CODES.get(m.group(1)); return 'engine code: few complaints' if n is not None and n < QG['CODE_MIN'] else None
    if re.fullmatch(r'/check-engine-light/[^/]+/[^/]+/', u):
        n = _qg_num(u, r'in (\d[\d,]*) complaints'); return 'code x model: few complaints' if n is not None and n < QG['CODE_MODEL_MIN'] else None
    if re.fullmatch(r'/recalls/[^/]+/[^/]+/', u):
        n = _qg_num(u, r'<title>[^<]*?\bAll (\d[\d,]*) Recalls?'); return 'model recalls: few campaigns' if n is not None and n < QG['RECALL_MIN'] else None
    return None

if globals().get('QG_DRY'): pass   # 12-03: a dry run (scratch harness) stops here with the rules defined; nothing below writes
elif QM.ON:
    THIN = set(_jl(_QG_THIN_F) or [])
    # 12-03 audit step 3: the pages this quick build wrote get the same check, so a page added between full builds (the Lamborghini
    # Temerario's 110-word 0-60 and buying pages, YouTube-rank quick build) can't reach the sitemap. Only adds; the next full build redoes the list.
    _qg_new = [u for u in dict.fromkeys(urls) if QM.want(u) and u not in THIN]
    if _qg_new:
        _QG_CLK = _qg_clicks()
        _qg_add = {u for u in _qg_new if _qg_thin(u) and _QG_CLK.get(u, 0) < QG['CLICKS_MIN']}
        THIN |= _qg_add
        print('quality gate (quick):', len(_qg_add), 'of', len(_qg_new), 'rebuilt pages are thin', sorted(_qg_add)[:8])
else:
    _QG_SEEN = _qg_seen(); json.dump(sorted(_QG_SEEN), open(_QG_SEEN_F, 'w', encoding='utf-8'), indent=0)
    _QG_CLK = _qg_clicks()
    _qgw, _qg_kept = {}, {}
    for _u in list(dict.fromkeys(urls)) + ['/coming-soon/'] + sorted(_QG_YTQ):
        _w = _qg_thin(_u)
        if not _w: continue
        if _QG_CLK.get(_u, 0) >= QG['CLICKS_MIN']: _qg_kept[_u] = _QG_CLK[_u]; continue
        _qgw[_u] = _w
    THIN = set(_qgw)
    json.dump(sorted(THIN), open(_QG_THIN_F, 'w', encoding='utf-8'), indent=0)
    print('quality gate:', len(THIN), 'thin pages noindex + out of the sitemap |', dict(_qgc.Counter(_qgw.values()).most_common()),
          f'| kept for {QG["CLICKS_MIN"]}+ non-brand clicks (28 days):', _qg_kept or 'none')
# 11-19 sub_pages.py: a card's own page is thin when its car page is, and SUB_THIN_KEYS pages always (quick builds too)
if not globals().get('QG_DRY'):
    for _u in [u for u in urls if u in globals().get('SUB_URLS', ()) or (PD.get(u) or {}).get('sb')]:
        _par = re.sub(r'[^/]+/$', '', _u)
        if _u in globals().get('SUB_THIN', ()) or _par in THIN or any(_u.endswith(f'/{s}/') and re.search(r'/\d{4}/[^/]+/$', _u) for s in ('engines', 'mileage')): THIN.add(_u)   # 12-02: + /<year>/mileage/ (folded into the year page)
    THIN |= set(globals().get('YTQ_THIN', ()))   # 11-25 YouTube-only request pages with 1 ranked year or under 40 videos (yt_req_pages.py; quick builds too)
    THIN |= set(globals().get('INS_THIN', ()))   # 11-25 estimate-only /insurance/<state>/ pages (insurance_pages.py; quick builds too)
    THIN |= set(globals().get('IMG58_THIN', ()))   # 12-04 AdSense #8: the /images/<group>/ gallery pages (bmw_pages.py; the /images/ hub stays indexed)
    _qg_n = 0
    for _u in THIN:
        if not QM.want(_u): continue
        _f = _qg_file(_u)
        try: _s = open(_f, encoding='utf-8').read()
        except OSError: continue
        _cm = re.search(r'<link\b[^>]*\brel="canonical"', _s[:8000])   # 12-03: also <link href=... rel="canonical"/> (pages re-serialized by sub_pages.py, e.g. /cars/audi-a4/)
        if 'name="robots"' in _s[:6000] or not _cm: continue
        open(_f, 'w', encoding='utf-8').write(_s[:_cm.start()] + _QG_NOI + _s[_cm.start():]); _qg_n += 1
    urls = [u for u in urls if u not in THIN]
    print('quality gate: noindex written to', _qg_n, 'page files;', len(urls), 'pages left in the sitemap')
