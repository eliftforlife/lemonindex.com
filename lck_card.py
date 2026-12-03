# 12-02 round 2 (Elijah): the "Listing Checker" entry card, one partial for every place it shows.
#   Title "Listing Checker", line "Use AI to check a listing for free.", button "Get 5 free listing checks" (signed out) or
#   "Check a listing" + "X checks left" (signed in: assets/lck.js reads the sign-in token and the count lc.js keeps, no request).
# exec'd by build.py; LCK_HOOK(path, doc) runs in page() AFTER the date hash (like DIYT_HOOK), so adding the card never redates a page.
# Placements: year pages (after the price box), the home page (4th card of the kinds-of-car grid), the negotiate guide, /budget/, the /best/ lists,
# compare pages. Model pages get it as a row in the "I'm buying one" group (mr1201.py); checklists inside assets/cl.js (same markup).
# Styles: assets/nw.css (every page() page) and assets/cl.css (checklists). Compact: one row on desktop, a small card on phone.
# Ship pass (12-02, Elijah): year pages get LCK_YEAR_HTML instead, the same gray picture card as the page's other cards (title, one line,
# the glossy checklist icon on the right; assets/lck.css, linked from the card so no page head changes). Signed in, lck.js turns the line
# into "Check a listing · X left". Home, checklists and guides keep the compact card.
import re as _lckre

LCK_V = '4'
LCK_HTML = ('<aside class="lck" data-lck aria-label="Listing Checker"><div class="lck-t"><b>Listing Checker</b><span>Use AI to check a listing for free.</span></div>'
            '<div class="lck-a"><a class="lck-b" href="/listing-check/" data-lck-b>Get 5 free listing checks</a><small class="lck-n" data-lck-n hidden></small></div></aside>'
            f'<script src="/assets/lck.js?v={LCK_V}" defer></script>')
LCK_YEAR_HTML = ('<section class="mhb-i lcy-w" data-lck aria-label="Listing Checker"><link rel="stylesheet" href="/assets/lck.css?v=3">'
                 '<a class="lcy" href="/listing-check/"><span class="lcy-t"><b>Listing Checker</b><small data-lck-line>Get 5 free listing checks</small></span>'
                 '<span class="lcy-p"><img src="/assets/icons/checklist.webp" alt="" width="76" height="76" loading="lazy" decoding="async"></span></a></section>'
                 f'<script src="/assets/lck.js?v={LCK_V}" defer></script>')
# 12-03 (Elijah approved mockup A, replaces r9's "Check a listing" + Paste / Add screenshot block): on the home page the checker is one card
# in the kinds-of-car grid (build.py HKCARDS, .hk-c), 4th, right after Budget: title, one line, a clipboard-check icon on a white tile where
# the car photo goes. Signed in, lck.js swaps "5 free checks" for the checks left that lc.js last saw. Styles: assets/lck.css (.hk-lc).
LCK_HOME_HTML = ('<a class="hk-c hk-lc" href="/listing-check/" data-lck><span class="hk-t"><b>Check a listing</b>'
                 '<small>Paste or screenshot it. <span data-lck-left>5 free checks</span></small></span>'
                 '<span class="hk-p hk-lci"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
                 '<rect x="8" y="2.5" width="8" height="4" rx="1.2"/><path d="M16 4.5h2a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-13a2 2 0 0 1 2-2h2"/>'
                 '<path d="m8.5 13.5 2.3 2.3 4.7-4.8"/></svg></span></a>')
_LCK_HKC = _lckre.compile(r'<a class="hk-c( hk-r)?')


def _lck_home(doc):
    """the checker card goes 4th in the home grid (after Budget); the cards after it keep alternating hk-r by position"""
    i = doc.find('<nav class="hk" id="kinds"'); j = doc.find('</nav>', i) if i >= 0 else -1
    k = doc.find('href="/budget/"', i, j) if j >= 0 else -1
    e = doc.find('</a>', k, j) if k >= 0 else -1
    if e < 0: return None
    nav = doc[i:e + 4] + LCK_HOME_HTML + doc[e + 4:j]
    n = iter(range(10 ** 4))
    nav = _LCK_HKC.sub(lambda m: '<a class="hk-c' + (' hk-r' if next(n) % 2 else ''), nav)
    return (doc[:i] + '<link rel="stylesheet" href="/assets/lck.css?v=3">' + nav + '</nav>'
            + f'<script src="/assets/lck.js?v={LCK_V}" defer></script>' + doc[j + 6:])


_LCK_YEAR = _lckre.compile(r'^/cars/[^/]+/\d{4}/$')
_LCK_PAIR = _lckre.compile(r'^/compare/[^/]+-vs-[^/]+/$')


def _lck_before(doc, anchor, html=None):
    i = doc.find(anchor)
    return doc[:i] + (html or LCK_HTML) + doc[i:] if i >= 0 else None


def LCK_HOOK(path, doc):
    if 'data-lck' in doc: return doc
    out = None
    if _LCK_YEAR.match(path):
        out = _lck_before(doc, '<section class="mhb-i" id="p-problems"', LCK_YEAR_HTML)                     # the hub layout: right after the price card
        if out is None:                                                                      # the older layout: right after the price box section
            i = doc.find('id="price-guide"')
            j = doc.find('</section>', i) if i >= 0 else -1
            if j >= 0: out = doc[:j + 10] + LCK_YEAR_HTML.replace('mhb-i lcy-w', 'lcy-w') + doc[j + 10:]
    elif path == '/':
        out = _lck_home(doc)
    elif path == '/guides/negotiate/':
        out = _lck_before(doc, '<h2 class="g4-h2">8 steps</h2>')
    elif path == '/budget/':
        out = _lck_before(doc, '<p class="bud-note">')
    elif path.startswith('/best/'):
        i = doc.find('>Before you buy</h2>')
        k = max(doc.rfind('<details', 0, i), doc.rfind('<section', 0, i)) if i >= 0 else -1
        if k >= 0: out = doc[:k] + LCK_HTML + doc[k:]
    elif _LCK_PAIR.match(path):
        i = doc.find('<section class="m7-sec" id="h2h"')
        j = doc.find('<section class="m7-sec"', i + 10) if i >= 0 else -1
        if j >= 0: out = doc[:j] + LCK_HTML + doc[j:]
    elif path == '/compare/':
        out = _lck_before(doc, '<section><h2>Popular match-ups.</h2>')
    return out if out is not None else doc
