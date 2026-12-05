# 12-05 /articles/ (AdSense re-review, "low value content"; Elijah approved 10 drafts): original data articles written from the site's own
# data. Run by build.py with exec() after about_pages.py (page, E, BASE, OUT, SEGN, PD, T58_CSS, T58_AUTHOR are in scope).
#
# Adding an article: drop articles/<slug>.md in and add <slug> to ARTICLES below. The file's shape (as the drafts are written):
#   # Title
#   By Elijah Westbrook · December 5, 2026
#   > **The answer:** the short answer (becomes the answer box at the top and the meta description)
#   ... body (## / ### headings, paragraphs, "- " lists, | tables |, **bold**, *italic*, [text](/link/)) ...
#   ## Sources
#   - one line per source
#   ---
#   ## Data notes (for review, not for publishing)      <- everything from here down is cut at build time and never published
#
# Links: /articles/<slug>/ to an article not in ARTICLES lose their link (the text stays). Any other site link must be a page in docs/:
# a redirect stub is followed to its target, a missing page loses its link (both printed). A link whose text is its own path
# ([/cars/x/2003/](/cars/x/2003/)) shows the page's name instead of the path.
import re as _ar, os as _aos, json as _aj, html as _ah

ARTICLES = [   # publish order (newest first on the hub when dates differ; same date: this order)
    'the-mileage-where-cars-break',
    'transmission-complaints',
    'phantom-braking-which-cars',
    'used-trucks-worst-rust',
    'which-cars-burn-oil',
    'do-recalls-mean-a-bad-car',
    'hybrid-battery-failure-when-and-cost',
    'first-year-of-a-new-design',
    'engines-owners-complain-about-most',
    'steering-problems',
    'family-suvs-safety-and-complaints',
    'sunroof-leaks-and-shattering',
]
ART_DIR = 'articles'
ART_ALIAS = {}   # old or placeholder slug -> real slug, if a draft links to an article under another name
ART_URLS = []
_AR_MONTHS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')
SEGN['articles'] = 'Articles'

# names for links whose text is a bare path (the rest come from the page's own H1)
_AR_LABEL = {'/': 'car lookup', '/cars/': 'car lookup', '/method/': 'the method page', '/rankings/worst-years/': 'the worst model years',
             '/vin/': 'VIN check', '/recalls/': 'recall check', '/engines/': 'every engine', '/trucks/': 'every pickup'}

ART_CSS = ('<style id="art-css">'
           '.pg.art{gap:28px}.art .ph{max-width:820px;margin:0 auto;text-align:center}'
           '.art .ph h1{font-size:clamp(32px,5.2vw,52px);line-height:1.08;letter-spacing:-.03em;margin:10px 0 0}'
           '.art .art-cr{margin:12px 0 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:14px;color:#6e6e73;font-weight:500}.art .art-cr a{color:inherit;text-decoration:underline;text-decoration-color:#c7c7cc;text-underline-offset:3px}'
           '.art .art-cr .n2-cs{margin:0 6px;color:#aeaeb2}'
           '.art article.study{max-width:680px;width:100%;margin:0 auto;font-size:17px;line-height:1.6;color:#1d1d1f}'
           '.art article.study p,.art article.study li{max-width:none}.art article.study p{margin:0 0 16px}'
           '.art article.study h2{font-size:clamp(24px,3vw,30px);letter-spacing:-.02em;line-height:1.15;margin:40px 0 12px;text-align:left}'
           '.art article.study h3{font-size:20px;margin:28px 0 8px}'
           '.art article.study ul{margin:0 0 16px;padding-left:22px}.art article.study li{margin:0 0 8px}'
           '.art article.study a{color:#1d1d1f;text-decoration:underline;text-decoration-color:#a1a1a6;text-underline-offset:3px}'
           '.art .art-ans{background:#f5f5f7;border-radius:18px;padding:18px 20px;margin:0 0 28px}'
           '.art article.study .art-ans p{margin:0;font-size:17px;line-height:1.55;color:#424245}.art .art-ans b{color:#1d1d1f}'
           '.art .tw{overflow-x:auto;margin:0 0 20px}.art .tw table{width:100%;border-collapse:collapse;font-size:15px}'
           '.art .tw th,.art .tw td{text-align:left;padding:10px 8px;border-bottom:1px solid #e5e5ea;vertical-align:top}.art .tw th{font-weight:700}'
           '.art .art-src{margin-top:40px;padding-top:4px}.art .art-src h2{margin-top:0}.art .art-src li{font-size:15px;color:#424245}'
           '.art .art-more{margin-top:40px;border-top:1px solid #e5e5ea;padding-top:28px}.art .art-more h2{margin-top:0}'
           '.art .art-ml{list-style:none;padding:0!important;margin:0}.art .art-ml li{margin:0;padding:14px 0;border-bottom:1px solid #f0f0f2}'
           '.art .art-ml a{font-weight:600;text-decoration:none!important}.art .art-ml a:hover{text-decoration:underline!important}'
           '.art .art-ml p{margin:4px 0 0!important;font-size:15px;line-height:1.45;color:#6e6e73}.art .art-ml time{font-size:13px;color:#86868b}'
           '.art .art-all{margin-top:18px!important;font-weight:600}'
           '.art .art-sub{margin:12px auto 0;max-width:620px;font-size:17px;line-height:1.5;color:#424245}'
           '@media(max-width:600px){.pg article.study.art-b .tw table td:last-child,.pg article.study.art-b .tw table th:last-child{display:table-cell}'   # site.css hides a study table's last column on phones
           '.art article.study{font-size:16.5px}.art .tw th,.art .tw td{padding:10px 6px}.art .art-ans{padding:16px}.art .art-ans p{font-size:16px}}'
           '</style>')


def _ar_date(s):
    m = _ar.search(r'(' + '|'.join(_AR_MONTHS) + r') (\d{1,2}), (\d{4})', s or '')
    return f'{m.group(3)}-{_AR_MONTHS.index(m.group(1)) + 1:02d}-{int(m.group(2)):02d}' if m else None


def _ar_long(iso): return f'{_AR_MONTHS[int(iso[5:7]) - 1]} {int(iso[8:10])}, {iso[:4]}'


def _ar_docfile(u):
    p = u.split('#')[0]
    return _aos.path.join(OUT, p.strip('/'), 'index.html') if p.endswith('/') else _aos.path.join(OUT, p.strip('/'))


def _ar_read(u):
    try:
        with open(_ar_docfile(u), encoding='utf-8', errors='replace') as fh: return fh.read()
    except OSError: return None


ART_LINK_LOG = []   # (article, link, what happened): printed by the build


def _ar_resolve(u, slug):
    """a site link -> (final url or None to unlink, its H1 text). Follows redirect stubs; /articles/ links must be published."""
    m = _ar.match(r'^/articles/([^/#]+)/?(#.*)?$', u)
    if m:
        s = ART_ALIAS.get(m.group(1), m.group(1))
        if s in ARTICLES: return f'/articles/{s}/' + (m.group(2) or ''), ART_META.get(s, {}).get('title', '')
        ART_LINK_LOG.append((slug, u, 'unlinked: article not published')); return None, ''
    if u.split('#')[0] == '/': return u, ''
    for _ in range(3):
        h = _ar_read(u)
        if h is None: ART_LINK_LOG.append((slug, u, 'unlinked: no such page in docs/')); return None, ''
        r = _ar.search(r'http-equiv="refresh" content="0; ?url=([^"]+)"', h[:6000])
        if not r: break
        ART_LINK_LOG.append((slug, u, f'redirect stub, linked to {r.group(1)}')); u = r.group(1)
        if u.split('#')[0] == '/': return u, ''
    h1 = _ar.search(r'<h1\b[^>]*>(.*?)</h1>', h, _ar.S)
    t = _ah.unescape(_ar.sub(r'<style\b.*?</style>|<[^>]+>', '', h1.group(1), flags=_ar.S)).strip() if h1 else ''
    return u, t


def _ar_label(orig, final, h1):
    """readable text for a link whose text was its own path"""
    if orig in _AR_LABEL: return _AR_LABEL[orig]
    if final.startswith('/articles/') and h1: return h1
    m = _ar.match(r'^/cars/[^#]+?/(\d{4})/(?:#(.+))?$', final)
    if m and h1:
        nm = _ar.split(r'\s+(?:Reliability|Problems)\b', h1)[0].strip()
        return nm + (' (mileage section)' if m.group(2) and 'mileage' in m.group(2) else '')
    if h1:
        t = _ar.split(r'\s+reliability by year', h1)[0].rstrip('.').strip()
        return t[:1].lower() + t[1:] if t[:1].isupper() and not t[1:2].isupper() and not _ar.match(r'^[A-Z][a-z]+ [A-Z0-9]', t) else t
    return orig


def _ar_inline(s, slug):
    """markdown inline -> html (escape first, then links, bold, italic, code)"""
    out, pos = [], 0
    for m in _ar.finditer(r'\[([^\]]+)\]\(([^)\s]+)\)', s):
        out.append(_ar_fmt(s[pos:m.start()])); pos = m.end()
        text, u = m.group(1), m.group(2)
        if u.startswith(('http://', 'https://')):
            out.append(f'<a href="{E(u)}" rel="noopener">{_ar_fmt(text)}</a>'); continue
        if not u.startswith('/'):
            out.append(_ar_fmt(text)); ART_LINK_LOG.append((slug, u, 'unlinked: not a site path')); continue
        final, h1 = _ar_resolve(u, slug)
        if text.strip() == u: text = _ar_label(u, final or u, h1)
        out.append(f'<a href="{E(final)}">{_ar_fmt(text)}</a>' if final else _ar_fmt(text))
    out.append(_ar_fmt(s[pos:]))
    return ''.join(out)


def _ar_fmt(t):
    t = E(t).replace('&#x27;', '&#39;')
    t = _ar.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = _ar.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', t)
    t = _ar.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    return t


def ART_STRIP(md):
    """the published part of a draft: everything above the 'Data notes' heading (and the --- rule before it)"""
    k = _ar.search(r'^#{1,6}\s*Data notes\b', md, _ar.M | _ar.I)
    if k: md = md[:k.start()]
    md = md.rstrip()
    while md.endswith('---'): md = md[:-3].rstrip()
    return md


def ART_PARSE(slug):
    md = open(_aos.path.join(ART_DIR, slug + '.md'), encoding='utf-8').read().replace('\r\n', '\n')
    md = ART_STRIP(md)
    lines = md.split('\n'); title = date = None; ans = None; blocks = []; i = 0
    while i < len(lines):
        ln = lines[i]; s = ln.strip()
        if not s: i += 1; continue
        if s.startswith('# ') and title is None: title = s[2:].strip(); i += 1; continue
        if date is None and s.startswith('By ') and _ar_date(s): date = _ar_date(s); i += 1; continue
        if s.startswith('>'):
            q = []
            while i < len(lines) and lines[i].strip().startswith('>'): q.append(lines[i].strip()[1:].strip()); i += 1
            q = ' '.join(x for x in q if x)
            if ans is None:
                m = _ar.match(r'^\*\*(.+?):?\*\*:?\s*(.*)$', q)
                ans = (m.group(1).rstrip(':'), m.group(2)) if m else ('', q)
            else: blocks.append(('quote', q))
            continue
        h = _ar.match(r'^(#{2,4})\s+(.*)$', s)
        if h: blocks.append(('h', len(h.group(1)), h.group(2).strip())); i += 1; continue
        if s.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'): rows.append(lines[i].strip()); i += 1
            blocks.append(('table', rows)); continue
        if _ar.match(r'^[-*] ', s):
            items = []
            while i < len(lines) and _ar.match(r'^\s*[-*] ', lines[i]): items.append(_ar.sub(r'^\s*[-*] ', '', lines[i]).strip()); i += 1
            blocks.append(('ul', items)); continue
        if _ar.match(r'^\d+\. ', s):
            items = []
            while i < len(lines) and _ar.match(r'^\s*\d+\. ', lines[i]): items.append(_ar.sub(r'^\s*\d+\. ', '', lines[i]).strip()); i += 1
            blocks.append(('ol', items)); continue
        if s == '---': i += 1; continue
        p = []
        while i < len(lines) and lines[i].strip() and not _ar.match(r'^(#{1,6} |>|\||[-*] |\d+\. |---$)', lines[i].strip()): p.append(lines[i].strip()); i += 1
        blocks.append(('p', ' '.join(p)))
    if not title: raise SystemExit(f'articles: {slug}.md has no "# Title" line')
    return {'slug': slug, 'title': title, 'date': date or TODAY, 'ans': ans, 'blocks': blocks}


def _ar_plain(t):
    t = _ar.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', t); t = t.replace('**', '').replace('`', '')
    return _ar.sub(r'(?<!\w)\*(\S.*?\S|\S)\*(?!\w)', r'\1', t).strip()


def _ar_first_sentence(t):
    """the hub's one line: the answer's first sentence (two when the first is a bare "Yes." / "Not by itself.")"""
    t = _ar_plain(t); end = 0
    for m in _ar.finditer(r'(?<=[a-z0-9%)\]"])\.\s+(?=[A-Z])', t):
        end = m.start() + 1
        if end >= 60: return t[:end]
    return t


def _ar_sources(blocks):
    """the byline's 'Sources:' from the article's own Sources section"""
    txt = ''; on = False
    for b in blocks:
        if b[0] == 'h': on = b[2].lower().startswith('source')
        elif on and b[0] in ('ul', 'p'): txt += ' '.join(b[1]) if b[0] == 'ul' else b[1]
    out = []
    if 'NHTSA' in txt:
        w = [x for x, rx in (('complaints', r'complaint'), ('recalls', r'\brecall'), ('crash ratings', r'safety rating')) if _ar.search(rx, txt, _ar.I)]
        if len(w) > 2: w = [', '.join(w[:-1]), w[-1]]
        out.append('NHTSA ' + ' and '.join(w) if w else 'NHTSA')
    if _ar.search(r'\bsales\b', txt, _ar.I): out.append('U.S. sales')
    if 'YouTube' in txt: out.append('YouTube owner comments')
    if _ar.search(r'\bEPA\b', txt): out.append('EPA')
    return out


def _ar_table(rows, slug):
    cells = [[c.strip() for c in r.strip('|').split('|')] for r in rows]
    cells = [r for r in cells if not all(_ar.fullmatch(r':?-{2,}:?', c) for c in r)]
    if not cells: return ''
    head, body = cells[0], cells[1:]
    return ('<div class="tw"><table><thead><tr>' + ''.join(f'<th scope="col">{_ar_inline(c, slug)}</th>' for c in head) + '</tr></thead><tbody>'
            + ''.join('<tr>' + ''.join(f'<td>{_ar_inline(c, slug)}</td>' for c in r) + '</tr>' for r in body) + '</tbody></table></div>')


def _ar_id(t, used):
    b = _ar.sub(r'[^a-z0-9]+', '-', _ar_plain(t).lower()).strip('-')[:48] or 's'; k = b; n = 2
    while k in used: k = f'{b}-{n}'; n += 1
    used.add(k); return k


def ART_BODY(a):
    slug = a['slug']; out = []; used = set(); src = False
    for b in a['blocks']:
        if b[0] == 'h':
            if src: out.append('</section>'); src = False
            if b[1] == 2 and b[2].lower().startswith('source'):
                out.append('<section class="art-src" id="sources" aria-labelledby="sources-h">'); src = True
                out.append(f'<h2 id="sources-h">{_ar_inline(b[2], slug)}</h2>'); used.add('sources'); continue
            tag = 'h2' if b[1] == 2 else 'h3'
            out.append(f'<{tag} id="{_ar_id(b[2], used)}">{_ar_inline(b[2], slug)}</{tag}>')
        elif b[0] == 'p': out.append(f'<p>{_ar_inline(b[1], slug)}</p>')
        elif b[0] in ('ul', 'ol'): out.append(f'<{b[0]}>' + ''.join(f'<li>{_ar_inline(x, slug)}</li>' for x in b[1]) + f'</{b[0]}>')
        elif b[0] == 'table': out.append(_ar_table(b[1], slug))
        elif b[0] == 'quote': out.append(f'<div class="art-ans"><p>{_ar_inline(b[1], slug)}</p></div>')
    if src: out.append('</section>')
    return ''.join(out)


def _ar_crumbs(items):
    sep = '<span class="n2-cs" aria-hidden="true">›</span>'
    return f'<nav aria-label="Breadcrumb"><p class="ph-e art-cr">{sep.join(items)}</p></nav>'


def _ar_short(t): return t.split(':')[0].strip()   # the same name build.py crumbs() gives the last BreadcrumbList item


ART_META = {}


def _ar_title(t): return t if len(t) + 14 > 65 else t + ' | Lemon Index'


def _ar_desc(a):
    t = _ar_plain(a['ans'][1]) if a['ans'] else _ar_plain(next((b[1] for b in a['blocks'] if b[0] == 'p'), a['title']))
    return t


ART_PUB = {"@type": "Organization", "name": "The Lemon Index", "url": "https://lemonindex.com/",
           "logo": {"@type": "ImageObject", "url": "https://lemonindex.com/assets/icon-512.png", "width": 512, "height": 512}}


def _articles_pages():
    arts = [ART_PARSE(s) for s in ARTICLES]
    for a in arts:
        a['summary'] = _ar_first_sentence(a['ans'][1]) if a['ans'] else _ar_desc(a)[:200]
        ART_META[a['slug']] = a
    order = sorted(range(len(arts)), key=lambda i: (arts[i]['date'], -i), reverse=True)
    def more_list(items):
        return ('<ul class="art-ml">' + ''.join(f'<li><a href="/articles/{x["slug"]}/">{E(x["title"])}</a><p>{E(x["summary"])}</p>'
                                                 f'<time datetime="{x["date"]}">{_ar_long(x["date"])}</time></li>' for x in items) + '</ul>')
    for n, a in enumerate(arts):
        path = f'/articles/{a["slug"]}/'
        src = _ar_sources(a['blocks'])
        byline = (f'{T58_CSS}<p class="tl58">By <a href="/about/">Elijah Westbrook</a>&nbsp;· <span class="tl58s">Published <time datetime="{a["date"]}">{_ar_long(a["date"])}</time></span>'
                  + (f'<span class="tl58d">&nbsp;· </span><span class="tl58x"><a href="#sources">Sources</a>: {", ".join(src)}</span>' if src else '') + '</p>')
        crumbs = _ar_crumbs(['<a href="/">Home</a>', '<a href="/articles/">Articles</a>', f'<span aria-current="page">{E(_ar_short(a["title"]))}</span>'])
        ans = (f'<div class="art-ans"><p>' + (f'<b>{E(a["ans"][0])}:</b> ' if a['ans'][0] else '') + f'{_ar_inline(a["ans"][1], a["slug"])}</p></div>') if a['ans'] else ''
        others = [arts[(n + k) % len(arts)] for k in range(1, len(arts))][:5]
        more = (f'<section class="art-more" aria-labelledby="more-h"><h2 id="more-h">More articles</h2>{more_list(others)}'
                '<p class="art-all"><a href="/articles/">All articles</a></p></section>')
        body = (ART_CSS + '<div class="pg art"><section class="ph art-h">' + crumbs + f'<h1>{E(a["title"])}</h1>{byline}</section>'
                + f'<article class="study art-b">{ans}{ART_BODY(a)}{more}</article></div>')
        desc = _ar_desc(a)
        ld = [{"@context": "https://schema.org", "@type": "Article", "headline": a['title'][:110], "description": desc[:300],
               "datePublished": a['date'], "dateModified": '%%PD_ISO%%', "author": T58_AUTHOR, "publisher": ART_PUB,
               "mainEntityOfPage": {"@type": "WebPage", "@id": BASE + path}, "url": BASE + path, "image": BASE + '/assets/og.png',
               "isAccessibleForFree": True, "inLanguage": "en-US"}]
        page(path, _ar_title(a['title']), desc, body, ld=ld, kind='article')
        ART_URLS.append(path)
    hub = (ART_CSS + '<div class="pg art"><section class="ph art-h">' + _ar_crumbs(['<a href="/">Home</a>', '<span aria-current="page">Articles</span>'])
           + '<h1>Articles</h1><p class="art-sub">What NHTSA owner complaints show about common car problems: which cars, at what mileage, and what owners paid. Each article is our own analysis of the government data.</p>'
           + f'{T58_CSS}<p class="tl58">By <a href="/about/">Elijah Westbrook</a>&nbsp;· <a href="/method/">How the data works</a></p></section>'
           + f'<article class="study art-b">{more_list([arts[i] for i in order])}</article></div>')
    page('/articles/', 'Car Reliability Articles: What Owner Complaints Show | Lemon Index',
         'Original articles from NHTSA owner complaint data: the mileage where cars break, transmission, steering, rust, oil burning, sunroofs, hybrid batteries and more.',
         hub, ld=[{"@context": "https://schema.org", "@type": "CollectionPage", "url": BASE + '/articles/', "name": "Lemon Index articles",
                   "author": T58_AUTHOR, "publisher": ART_PUB,
                   "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": k + 1, "url": BASE + f'/articles/{arts[i]["slug"]}/', "name": arts[i]['title']} for k, i in enumerate(order)]}}])
    ART_URLS.insert(0, '/articles/')
    for s, u, what in ART_LINK_LOG: print(f'articles: {s}: {u} {what}')
    print(f'articles: {len(arts)} articles + hub built')


_articles_pages()
