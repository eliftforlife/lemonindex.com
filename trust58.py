# 12-04 AdSense fix #5 (Elijah approved 12-04; audit "3 Lemon Index/adsense/2026-12-03 google rules + site audit.md" 2.4 + fix 5):
# show Who and How on every data page, and shorten the long sentences repeated on thousands of pages ("long repeated boilerplate:
# shorten it and link to one page", AdSense answer/10015918).
#
# 1. TRUST_LINE: one quiet line under the headline of every data page (models, years, brands, rankings, studies, best lists, compare,
#    recalls, engines, codes, UK ...): "By Elijah Westbrook · Data updated <date> · Sources: <the sources this page shows>".
#    The date is real, from data/page_dates.json (_pd_mark): 'ud' = the day new NHTSA complaints/recalls/investigations last reached this
#    page ("Data updated"); with no such record, 'd' = the day the page's content last changed ("Updated"). Never the build date.
#    The sources are the ones the page actually cites (read off the page), linked to /method/. The WebPage JSON-LD gets the author.
# 2. BOILER58: the repeated explainer sentences become one short line with a link to the page that explains them in full
#    (/method/ for the Complaint Score, YouTube ranks and reader opinions, /lemon-score/ for estimates, /images/ for the AI pictures
#    and their CC BY licence, /data/ for the credit line). METHOD58 adds the sections /method/ now needs.
# Both run in page() after the date hash (like every hook there), so they don't redate thousands of pages.
import re as _re58

T58_PREFIX = ('/cars/', '/brands/', '/rankings/', '/studies/', '/best/', '/compare/', '/electric/', '/recalls/', '/motorcycles/', '/supercars/',
              '/jdm/', '/planes/', '/engines/', '/check-engine-light/', '/symptoms/', '/repair-cost/', '/uk/', '/stats/', '/best-gas-mileage/',
              '/insurance/', '/lemon-score/')
T58_SKIP = ('/insurance/compare/',)
_T58_MONTHS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')
T58_AUTHOR = {"@type": "Person", "name": "Elijah Westbrook", "url": "https://lemonindex.com/about/"}
T58_CSS = ('<style>.tl58{margin:8px auto 0;max-width:760px;font-size:13px;line-height:1.5;color:#6e6e73;font-weight:400;letter-spacing:0;}'
           '.tl58 a{color:inherit;text-decoration:underline;text-decoration-color:#c7c7cc;text-underline-offset:2px}'
           '.tl58 .tl58s{white-space:nowrap}@media(max-width:600px){.tl58 .tl58x{display:block}.tl58 .tl58d{display:none}}</style>')


def _t58_date(iso): return f'{_T58_MONTHS[int(iso[5:7]) - 1]} {int(iso[8:10])}, {iso[:4]}'


def _t58_and(xs): return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def T58_SOURCES(main, path=''):
    """the sources this page shows, read off its own content (nothing is claimed that the page doesn't cite); at most 5, short names
    (the line must stay one line on desktop and two on a phone; /method/ says what each one is)"""
    out = []
    if 'NHTSA' in main:
        nh = [w for w, rx in (('complaints', r'complaint'), ('recalls', r'\brecall')) if _re58.search(rx, main, _re58.I)]
        out.append('NHTSA ' + ' and '.join(nh) if nh and not _re58.search(r'\bEPA\b|fueleconomy\.gov|\bIIHS\b|iihs\.org', main) else 'NHTSA')
    for name, rx in (('EPA', r'\bEPA\b|fueleconomy\.gov'), ('IIHS', r'\bIIHS\b|iihs\.org'), ('U.S. sales', r'per car sold|U\.S\. sales|cars sold'),
                     ('DVSA MOT tests', r'\bDVSA\b'), ('NTSB', r'\bNTSB\b'), ('YouTube', r'YouTube (owner|video|rank|score)')):
        if _re58.search(rx, main): out.append(name)
    if path.startswith('/insurance/') and _re58.search(r'\bNAIC\b', main): out.append('state insurance departments and NAIC')
    return out[:5]


def TRUST_LINE(path, doc):
    if not path.startswith(T58_PREFIX) or path.startswith(T58_SKIP) or 'class="tl58"' in doc: return doc
    e = PD.get(path) or {}
    if not e.get('d'): return doc
    if e.get('ud') and e['ud'] <= e['d']: lab, iso = 'Data updated', e['ud']
    else: lab, iso = 'Updated', e['d']
    i, j = doc.find('<main>'), doc.rfind('</main>')
    if i < 0 or j < 0: return doc
    main = _re58.sub(r'<script\b.*?</script>', ' ', doc[i:j], flags=_re58.S)
    src = T58_SOURCES(main, path)
    # one line on desktop; on a phone the sources go on a second line of their own (CSS above)
    line = (f'{T58_CSS}<p class="tl58">By <a href="/about/">Elijah Westbrook</a>&nbsp;· <span class="tl58s">{lab} <time datetime="{iso}">{_t58_date(iso)}</time></span>'
            + (f'<span class="tl58d">&nbsp;· </span><span class="tl58x"><a href="/method/">Sources</a>: {", ".join(src)}</span>' if src else '') + '</p>')
    m = _re58.search(r'<h1\b', doc[i:j])
    if not m: return doc
    k = doc.find('</h1>', i + m.start())
    if k < 0: return doc
    at = k + 5
    n = _re58.match(r'\s*<p class="hdt"[^>]*>.*?</p>', doc[at:], _re58.S)   # a study's own "Study #1 · date" line stays right under its title
    if n: at += n.end()
    elif doc.startswith('</div>', at) and doc.rfind('<div class="yct">', i, k) > doc.rfind('</div>', i, k): at += 6   # year pages: under the title row
    doc = doc[:at] + line + doc[at:]
    # the WebPage JSON-LD names its author (Google's "Who": helpful-content guidance)
    ws = f'{{"@context": "https://schema.org", "@type": "WebPage", "url": "{BASE}{path}"'
    if ws in doc: doc = doc.replace(ws, ws + ', "author": ' + json.dumps(T58_AUTHOR), 1)
    return doc


# ---- 2. boilerplate: (pattern, replacement). Each pattern matches the exact repeated wording (numbers and car names as groups).
_A = r"(?:'|&#39;|’)"
BOILER58 = [
    # the AI picture note in every image (i) popup: ~30 words, up to 3 times a page, on ~5,500 pages
    (r'(<(div|span) class="ii-pop"[^>]*>)Illustrations \(AI-generated\)[^<]*?Free to use under <a href="https://creativecommons\.org/licenses/by/4\.0/" rel="license noopener">CC BY 4\.0</a>: credit The Lemon Index \(lemonindex\.com\)\. <a href="/images/">Download and credit text</a>(</\2>)',
     r'\1AI-generated illustrations, not photos. <a href="/images/">Free to reuse with credit</a>\3'),
    (r'(<(div|span) class="ii-pop"[^>]*>)Illustration \(AI-generated\)[^<]*?Free to use under <a href="https://creativecommons\.org/licenses/by/4\.0/" rel="license noopener">CC BY 4\.0</a>: credit The Lemon Index \(lemonindex\.com\)\. <a href="/images/">Download and credit text</a>(</\2>)',
     r'\1AI-generated illustration, not a photo. <a href="/images/">Free to reuse with credit</a>\3'),
    # "How to read these numbers": the Complaint Score method blurb
    (r'<p class="yc-cap">The Complaint Score counts owner complaints filed with the U\.S\. government \(NHTSA\) in a car' + _A + r's first (\d+) years, per car sold, against the average car of the same model years \(100 = average, lower is better\)\. It measures complaints, not crash safety\.(?: A complaint is an owner' + _A + r's report, not a confirmed defect\.)?',
     r'<p class="yc-cap">Owner complaints to NHTSA in the first \1 years, per car sold: 100 = the average car, lower is better. Not a crash-safety rating.'),
    # "Use this data free"
    (r'<p class="yc-cap">Free to use with credit: <q>Source: The Lemon Index \(lemonindex\.com\)</q>\. <a href="/data/">Get the data</a> · <a href="/images/">Free images</a></p>',
     '<p class="yc-cap">Free to reuse with credit. <a href="/data/">Get the data</a></p>'),
    # YouTube rank caveats (the page's own numbers stay)
    (r' Old cars rank lower partly because most of their videos are repair and restoration videos\. A gray dot means too few to rank: under \d+ videos, or a new year with no owner complaints to compare\.</p>',
     ' <a href="/method/#youtube">How YouTube ranks work</a></p>'),
    # the Lemon Score box: one short source note per part (the box links /lemon-score/, which has every input and source)
    (r'<p class="ls-ps">NHTSA owner complaints and U\.S\. sales, NHTSA recalls and 5-Star crash tests; failure costs are AI repair estimates\.</p>',
     '<p class="ls-ps">NHTSA data; failure costs are estimates.</p>'),
    (r'<p class="ls-ps">EPA fuel cost \(fueleconomy\.gov\); repair and insurance numbers are estimates \(AI repair estimates at \$\d+/hour; NAIC state averages\)\.</p>',
     '<p class="ls-ps">EPA fuel; repairs and insurance are estimates.</p>'),
    (r'<p class="ls-ps">What owners and reviewers say in YouTube videos about each model year, compared with other cars of the same years\.</p>',
     '<p class="ls-ps">Owner and review videos on YouTube.</p>'),
    (r'<p class="ls-ps">AI price estimates by mileage \(not listings\): how much a year of age takes off at the same miles, vs the same type of car\.</p>',
     '<p class="ls-ps">AI price estimates, not listings.</p>'),
    (r'<p class="ls-ps">We only score resale for (\d{4}) and newer model years: price estimates for older cars barely change from one year to the next, so the Holds its value part is left out\.</p>',
     r'<p class="ls-ps">Left out: scored for \1 and newer model years only.</p>'),
    # the repair-cost (i) on the Lemon Score box
    (r'<span class="ls-iit">The problems owners report most for this (year|model) \(NHTSA complaints\), each priced with our repair estimate \(labor hours × \$\d+/hr \+ parts\) and weighted by how often owners name it\. Problems with no single fix, like stalling, aren' + _A + r't counted\. Real prices vary by shop and area\.</span>',
     r'<span class="ls-iit">The problems owners report most for this \1, priced with our repair estimates. <a href="/lemon-score/">How</a></span>'),
    # reader opinions: the moderation rules, once on /method/
    (r'<span class="ls-iit">Opinions from Lemon Index readers about this car\. Each one is checked automatically before it shows \(no links, personal details or swearing\)\. They are not part of the Lemon Score or the Complaint Score\.</span>',
     '<span class="ls-iit">Reader opinions, not part of any score. <a href="/method/#opinions">Rules</a></span>'),
    (r'<p class="opn-rules">One opinion per car, up to \d+ a day\. Each one is checked automatically before it shows: no links, phone numbers, personal details or swearing\.</p>',
     '<p class="opn-rules">One opinion per car. No links or personal details. <a href="/method/#opinions">Rules</a></p>'),
    # repair pages: "AI estimates, checked by owner bills"
    (r'<div class="rd-iib"><p><b>What it is:</b> labor hours × your shop rate \+ parts\. The labor and parts numbers are AI estimates \(written by Claude for each generation, independent shop, quality aftermarket parts\)\.</p><p><b>Bold number:</b> what owners paid, where enough owner bills exist \(mostly dealer bills named in NHTSA complaints, so often higher\)\. Too little to go on = no number\.</p><p><b>Not a quote:</b> prices vary by shop, area, parts and miles\.</p></div>',
     '<div class="rd-iib"><p>AI estimates of labor hours × your shop rate + parts. <b>Bold</b> = what owners paid (mostly dealer bills). Not a quote. <a href="/lemon-score/">More on estimates</a></p></div>'),
]
BOILER58 = [(_re58.compile(p, _re58.S), r) for p, r in BOILER58]


def BOILER_CUT(doc):
    for rx, rep in BOILER58: doc = rx.sub(rep, doc)
    return doc


def TRUST_HOOK(path, doc):
    """page(): the boilerplate cut on every page, the byline/date/sources line on data pages"""
    return TRUST_LINE(path, BOILER_CUT(doc))


# ---- /method/: the explanations the shortened lines now link to (build.py puts this before "What people ask")
METHOD58 = ('<h2 id="youtube">YouTube owner ranks</h2>'
            '<p>We read the YouTube videos about each model, both what&#39;s said and the titles. Every model year is ranked by how much owners and reviewers '
            'praise it against how much they talk about problems, compared with other cars of the same years.</p>'
            '<ul><li>Old cars rank lower partly because most of their videos are repair and restoration videos.</li>'
            '<li>A gray dot means too few to rank: under 10 videos, or a new year with no owner complaints to compare.</li>'
            '<li>The YouTube rank is not part of the Complaint Score.</li></ul>'
            '<h2 id="estimates">Estimates</h2>'
            '<p>Numbers tagged EST are our estimates, not measurements.</p>'
            '<ul><li><b>Repair prices:</b> AI-written labor hours and parts prices (independent shop, quality aftermarket parts), checked against what owners say they paid.</li>'
            '<li><b>Owner bills:</b> where enough exist, the bold number is what owners paid. These are mostly dealer bills named in NHTSA complaints, so often higher.</li>'
            '<li><b>Prices by mileage:</b> AI estimates, not listings or an appraisal.</li>'
            '<li><b>Insurance:</b> the official NAIC state average, adjusted for age and car type. Not a quote.</li></ul>'
            '<p>Every input and source of the Lemon Score: <a href="/lemon-score/">how the Lemon Score works</a>.</p>'
            '<h2 id="pictures">Pictures</h2>'
            '<ul><li>The car and engine pictures are AI-generated illustrations, not photos of a specific car, and each one says so.</li>'
            '<li>They show the typical factory color of the era, not sales data.</li>'
            '<li>Free to reuse under CC BY 4.0 with credit to The Lemon Index: <a href="/images/">download them and the credit text</a>.</li>'
            '<li>Photos from Wikimedia Commons keep their authors&#39; own licenses, linked under each photo.</li></ul>'
            '<h2 id="opinions">Reader opinions</h2>'
            '<ul><li>One opinion per car per reader, up to 10 a day.</li>'
            '<li>Each one is checked automatically before it shows: no links, phone numbers, personal details or swearing.</li>'
            '<li>Reader opinions are not part of the Lemon Score or the Complaint Score.</li></ul>')
