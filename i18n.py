# 12-04 Spanish site, phase 1 pilot (Elijah, "Spanish site plan 12-04.md"): lemonindex.com/es/...
#
# How it works
#   The English build is untouched: every page is still built in English by page() in build.py. For a page that has a Spanish
#   version (has_es), page() hands its finished English HTML to es_page(), which writes docs/es/<path>/index.html:
#     1. translate() walks the HTML: every text node and the visible attributes (alt, title, aria-label, placeholder, meta description,
#        og:title/description, <title>) go through tr():
#          - i18n/es.json "text": the fixed words (exact match on the whole text node, case + whitespace normalised)
#          - i18n/es_patterns.txt: the sentences built from data ("1,437 owner complaints" -> "1,437 quejas de dueños"); the numbers are
#            captured and put back as they are, so every number on the Spanish page is the English page's number
#          - i18n/glossary_es.json: car parts and problems ("steering rack / power steering"), for whole nodes and pattern slots {1:g}
#          - "a · b" nodes are translated piece by piece; a trailing arrow (→ ›) is kept
#        Anything with no rule stays English, and tools/es_check.py lists it (plus a check that the numbers match the English page).
#     2. Free text (owner quotes, reader opinions, DIY steps, trim lists, video titles, sources) is never machine-translated:
#        FREE zones get lang="en" and a small "(en inglés)" label (or one note per box).
#     3. The page gets lang="es", a self canonical, noindex (while ES_INDEX is off), no JSON-LD, links to other Spanish pages
#        go to /es/..., and the language menu shows Español.
#   t(key) is for the few strings written straight into Spanish markup (the language menu, the offer, labels).
#
# AdSense (12-04): every /es/ page is noindex, out of sitemap.xml and without hreflang until ES_INDEX is switched on (build.py ES_INDEX).
# Scope: ES_MODELS (model page + every year page of each) + the home. /es/cars/ is a redirect stub to /es/, like /cars/ -> /.
import html as _h, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ES_INDEX = False          # build.py sets this (one switch); False = noindex + no hreflang + nofollow on the menu link
ES_MODELS = tuple(json.load(open(os.path.join(HERE, 'i18n', 'top100.json'), encoding='utf-8')))   # the 100 most-viewed models (i18n/top100.json)
ES_EXTRA = ('/',)          # other English pages with a Spanish version
BASE = 'https://lemonindex.com'
STATS = {'pages': 0, 'missing': {}, 'pairs': {}, 'kept': {}}   # kept: one-word nodes the name rule left as they are (review: real names, or an English word with no rule?)   # pairs: English -> Spanish as used (tools/es_check.py review list)


def _rd(p):
    with open(os.path.join(HERE, 'i18n', p), encoding='utf-8') as fh: return fh.read()


_N = lambda s: re.sub(r'\s+', ' ', s.replace('’', "'").replace(' ', ' ')).strip()   # lookup key: curly apostrophe, nbsp, spaces
ES = json.loads(_rd('es.json'))
TEXT = {_N(k): v for k, v in ES['text'].items()}
TEXT_CI = {k.lower(): v for k, v in TEXT.items()}
UI = ES['ui']
GLOSS = {_N(k).lower(): v for k, v in json.loads(_rd('glossary_es.json'))['terms'].items()}


def _pats():
    out = []
    for ln in _rd('es_patterns.txt').splitlines():
        if not ln.strip() or ln.lstrip().startswith('#'): continue
        en, es = ln.split(' => ', 1)
        out.append((re.compile(en.strip() + r'\Z', re.S), es.strip()))
    return out


PATS = _pats()

# 12-04 top-100 scale-up: model-specific text (trims, "Also good" picks, engine lists, selling points, awards, notes) is translated in batches and
# stored as templates in i18n/models/*.json: {"English with {1} {2} for each number": "Spanish with the same {n}s"}. The numbers of the page
# are put back as they are (same rule as the patterns), so a template serves every year/model that has the same sentence with other numbers.
_NUMRX = re.compile(r'\d[\d,]*(?:\.\d+)?')
TPL = {}
_md = os.path.join(HERE, 'i18n', 'models')
if os.path.isdir(_md):
    for _f in sorted(os.listdir(_md)):
        if _f.endswith('.json'):
            with open(os.path.join(_md, _f), encoding='utf-8') as _fh: TPL.update({_N(a): b for a, b in json.load(_fh).items()})


def tpl_key(k):
    """'2013 Honda Accord, 6 recalls' -> ('{1} Honda Accord, {2} recalls', ['2013', '6'])"""
    nums = []
    def rep(m): nums.append(m.group(0)); return '{%d}' % len(nums)
    return _NUMRX.sub(rep, k), nums


def t(key, **kw):
    """a fixed Spanish UI string from i18n/es.json "ui" (KeyError = a missing key, on purpose)"""
    s = UI[key]
    return s.format(**kw) if kw else s


# ---------- which pages have a Spanish version ----------
_MODEL_RE = re.compile(r'/cars/([^/]+)/(?:(\d{4})/)?')


def has_es(path):
    if path in ES_EXTRA: return True
    m = _MODEL_RE.fullmatch(path)
    return bool(m and m.group(1) in ES_MODELS)


def es_url(path): return '/es' + path


def en_url(path): return path[3:] if path.startswith('/es/') else path


def closest_es(path):
    """the Spanish page the Español row opens: the same page, else the model page, else /es/"""
    if has_es(path): return es_url(path)
    m = re.match(r'/cars/([^/]+)/', path)
    if m and m.group(1) in ES_MODELS: return es_url(f'/cars/{m.group(1)}/')
    return '/es/'


# ---------- the language menu (header) ----------
# small drawn flags: Windows shows flag emoji as letters ("US"), so never emoji
FLAG_US = ('<svg class="lg-f" viewBox="0 0 19 12" width="19" height="12" aria-hidden="true" focusable="false">'
           '<rect width="19" height="12" fill="#fff"/><path d="M0 0h19M0 1.85h19M0 3.7h19M0 5.55h19M0 7.4h19M0 9.25h19M0 11.1h19" stroke="#b22234" stroke-width=".92" transform="translate(0 .46)"/>'
           '<rect width="8" height="6.46" fill="#3c3b6e"/>'
           '<g fill="#fff"><circle cx="1.4" cy="1.2" r=".42"/><circle cx="3.2" cy="1.2" r=".42"/><circle cx="5" cy="1.2" r=".42"/><circle cx="6.8" cy="1.2" r=".42"/>'
           '<circle cx="2.3" cy="2.5" r=".42"/><circle cx="4.1" cy="2.5" r=".42"/><circle cx="5.9" cy="2.5" r=".42"/>'
           '<circle cx="1.4" cy="3.8" r=".42"/><circle cx="3.2" cy="3.8" r=".42"/><circle cx="5" cy="3.8" r=".42"/><circle cx="6.8" cy="3.8" r=".42"/>'
           '<circle cx="2.3" cy="5.1" r=".42"/><circle cx="4.1" cy="5.1" r=".42"/><circle cx="5.9" cy="5.1" r=".42"/></g></svg>')
FLAG_MX = ('<svg class="lg-f" viewBox="0 0 19 12" width="19" height="12" aria-hidden="true" focusable="false">'
           '<rect width="19" height="12" fill="#fff"/><rect width="6.33" height="12" fill="#006847"/><rect x="12.67" width="6.33" height="12" fill="#ce1126"/>'
           '<ellipse cx="9.5" cy="6" rx="1.55" ry="1.3" fill="#8c5a2b"/><path d="M7.9 6.9q1.6 1.5 3.2 0" fill="none" stroke="#006847" stroke-width=".55"/></svg>')
_CHK = '<svg class="lg-ck" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M5 12.5 10 17 19 7.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
_DOWN = '<svg class="lg-dn" viewBox="0 0 8 8" aria-hidden="true"><path d="M1 2.75 4 5.75 7 2.75" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
LG_RE = re.compile(r'<details class="lg"[^>]*>.*?</details>', re.S)


def lang_menu(path, lang='en'):
    """the flag + "EN ▾" menu at the right of the header (not on /uk/ pages: the caller leaves it out there).
    <details> so it opens without JS; assets/lang.js closes it on outside click / Esc, remembers the choice and shows the offer."""
    en = en_url(path) if lang == 'es' else path
    es = es_url(en) if has_es(en) else closest_es(en)
    nf = '' if ES_INDEX else ' rel="nofollow"'
    cur = ' aria-current="true"'
    rows = (f'<a class="lg-o" href="{en}" lang="en" data-lang="en"{cur if lang == "en" else ""}>{FLAG_US}<span>English</span>{_CHK}</a>'
            f'<a class="lg-o" href="{es}" lang="es" data-lang="es"{nf}{cur if lang == "es" else ""}>{FLAG_MX}<span>Español</span>{_CHK}</a>')
    lab = 'Language: English' if lang == 'en' else 'Idioma: español'
    return (f'<details class="lg" data-lang="{lang}"><summary class="lg-b" aria-label="{lab}">{FLAG_US if lang == "en" else FLAG_MX}'
            f'<span class="lg-c">{lang.upper()}</span>{_DOWN}</summary><div class="lg-m">{rows}</div></details>')


LANG_HEAD = '<link rel="stylesheet" href="/assets/lang.css?v=1204a">'
LANG_JS = '<script src="/assets/lang.js?v=1204a" defer></script>'


# ---------- translating one string ----------
def _case(src, dst):
    return dst[:1].upper() + dst[1:] if src[:1].isupper() and dst[:1].islower() else dst


def gl(s):
    """car term -> Spanish (glossary), None if unknown"""
    k = _N(s).lower()
    if k in GLOSS: return _case(s.strip(), GLOSS[k])
    return None


class _NoTr(Exception): pass


def _fill(tmpl, m, depth):
    """put the captured groups into a Spanish template; [[...]] = an optional part, dropped when a group in it is empty.
    A {n:g} / {n:t} / {n:l} slot that can't be translated fails the whole rule (so nothing English hides inside a "translated" line)"""
    def opt(x):
        body = x.group(1)
        return '' if any(m.group(int(n)) is None for n in re.findall(r'\{(\d+)', body)) else body
    tmpl = re.sub(r'\[\[(.*?)\]\]', opt, tmpl, flags=re.S)

    def rep(x):
        g = m.group(int(x.group(1)))
        if g is None: return ''
        how = x.group(2)
        if how == 'G':   # glossary only
            y = gl(g)
            if y is None: raise _NoTr(g)
            return y.lower() if g[:1].islower() else y
        if how in ('g', 't', 'l', 'c'):
            y = gl(g) if how != 't' else None
            if y is None: y = tr(g, depth + 1)
            if y is None: raise _NoTr(g)
            if how == 'c': return _LOW1.sub(lambda z: z.group(1) + z.group(2).lower(), y)   # mid-sentence: "Módulo ABS" -> "módulo ABS"
            return y.lower() if how == 'l' or (how == 'g' and g[:1].islower()) else y
        if how == 'k': return g.replace(' and ', ' y ')   # '60K, 100K and 150K'
        if how == 'm':
            if g not in MONTHS: raise _NoTr(g)
            return MONTHS[g]
        return g
    return re.sub(r'\{(\d+)(?::(\w))?\}', rep, tmpl).replace('cil..', 'cil.')   # '... 6 cil.' + the sentence's own period


_LOW1 = re.compile(r'(^|, )([A-ZÁÉÍÓÚÑ])(?=[a-záéíóúñ])')   # {n:c}: a capital starting a word-list item, not an acronym (ABS) 
MONTHS = {'Jan': 'ene', 'Feb': 'feb', 'Mar': 'mar', 'Apr': 'abr', 'May': 'may', 'Jun': 'jun', 'Jul': 'jul', 'Aug': 'ago', 'Sep': 'sep', 'Oct': 'oct', 'Nov': 'nov', 'Dec': 'dic',
          'January': 'enero', 'February': 'febrero', 'March': 'marzo', 'April': 'abril', 'June': 'junio', 'July': 'julio', 'August': 'agosto',
          'September': 'septiembre', 'October': 'octubre', 'November': 'noviembre', 'December': 'diciembre'}
_SENT = re.compile(r'(?<=[a-z0-9)%”"][.!?])\s+(?=[A-Z0-9(“"])')   # sentence breaks ('U.S. government' and '2.4 L' stay whole)
_ARROW = re.compile(r'^(.*?)(\s*(?:→|›|↗|»|&rarr;)\s*)$', re.S)


def tr(s, depth=0):
    """English text (unescaped) -> Spanish, or None if no rule covers it"""
    if depth > 6: return None
    k = _N(s)
    if not k or not re.search(r'[A-Za-z]', k): return s
    if k in TEXT: return TEXT[k]
    if TPL:
        tk, nums = tpl_key(k)
        if tk in TPL:
            x = TPL[tk]
            for i, n in enumerate(nums, 1):   # a number that swallowed its comma ('2000,') followed by the template's own comma: one comma
                x = re.sub(r'\{%d\}(,?)' % i, lambda m, n=n: n if n.endswith(',') else n + m.group(1), x)
            return x
    if k.lower() in TEXT_CI and not k[:1].isupper(): return TEXT_CI[k.lower()]
    g = gl(k)
    if g: return g
    for rx, es in PATS:
        m = rx.match(k)
        if m:
            try: x = _fill(es, m, depth)
            except _NoTr: continue
            if es == '{0}' and ' ' not in k: STATS['kept'][k] = STATS['kept'].get(k, 0) + 1
            return x
    a = _ARROW.match(k)
    if a and a.group(1):
        x = tr(a.group(1), depth + 1)
        if x is not None: return x + a.group(2)
    parts = _SENT.split(k)   # several sentences: each on its own
    if len(parts) > 1:
        out = [tr(p_, depth + 1) for p_ in parts]
        if all(o is not None for o in out): return ' '.join(out)
    for sep in (' · ', ' • ', '; ', ' / ', ': ', ', '):
        if sep in k:
            parts = k.split(sep)
            out = [tr(p, depth + 1) if p.strip() else p for p in parts]
            if all(o is not None for o in out): return sep.join(out)
    if k.endswith(('.', ':', '?')) and len(k) > 1:
        x = tr(k[:-1], depth + 1)
        if x is not None: return x + k[-1]
    return None


# ---------- the page walk ----------
# free text (stays English): (tag or '', class token or '', how)
# 'inline' = lang="en" + a small "(en inglés)" after it; 'quiet' = lang="en" only (the box's note, NOTE_BOX, says it once)
# 'inline' = lang="en" + a small "(en inglés)" after it; 'quiet' = lang="en" only (the box's note, NOTE_BOX, says it once);
# 'skip' = left exactly as it is (the language menu). Selector: 'tag', '.class', 'tag.class', or 'ancestor-.class tag' (one level of "inside").
FREE = [('details.lg', 'skip'), ('blockquote', 'inline'), ('.opn-t', 'inline'), ('.opn-i p', 'inline'), ('ul.rc p', 'inline'),
        ('.g4-warn', 'quiet'), ('.g4-line', 'quiet'), ('.g4-ul', 'quiet'), ('.g4-kvs', 'quiet'), ('.g4-src', 'quiet'), ('.g4-vt', 'quiet'),
        ('.g4-chips', 'quiet'), ('.g4-taps', 'quiet'), ('.g4-i', 'quiet')]
NOTE_BOX = [('.g4-b', 'note.diy')]
_VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
_TOK = re.compile(r'<!--.*?-->|<(script|style|textarea|code)\b(?:[^>"\']|"[^"]*"|\'[^\']*\')*>.*?</\1\s*>|<(?:[^>"\']|"[^"]*"|\'[^\']*\')*>', re.S | re.I)
_ATTR = re.compile(r'(\s)(alt|title|aria-label|placeholder|content|value|data-lsv-share|data-tip)="([^"]*)"')
_TAGNAME = re.compile(r'<\s*(/?)\s*([a-zA-Z][\w:-]*)')
_CLS = re.compile(r'\sclass="([^"]*)"')


def _sel(sel, tag, cls, stack):
    """does a FREE / NOTE_BOX selector match this element (stack = its open ancestors)?"""
    anc = None
    if ' ' in sel: anc, sel = sel.split(' ', 1)
    t_, _, c_ = sel.partition('.')
    if (t_ and t_ != tag) or (c_ and c_ not in cls): return False
    if anc:
        at, _, ac = anc.partition('.')
        return any((not at or e[0] == at) and (not ac or ac in e[2]) for e in stack)
    return True


def _free_of(tag, cls, stack):
    for sel, how in FREE:
        if _sel(sel, tag, cls, stack): return how
    return None


def _note_of(tag, cls, stack):
    for sel, key in NOTE_BOX:
        if _sel(sel, tag, cls, stack): return key
    return None


def _miss(s, where):
    s = _N(s)
    if s and re.search(r'[a-z]{3}', s): STATS['missing'][s] = STATS['missing'].get(s, 0) + 1


def _tr_attr_tag(tag_html, tname):
    if tname == 'meta' and not re.search(r'name="description"|property="og:(?:title|description)"', tag_html): return tag_html
    if tname == 'input' and not re.search(r'type="(?:submit|button)"', tag_html): tag_html_v = False
    else: tag_html_v = True

    def rep(m):
        name, val = m.group(2), m.group(3)
        if name == 'content' and tname != 'meta': return m.group(0)
        if name == 'value' and (tname != 'input' or not tag_html_v): return m.group(0)
        raw = _h.unescape(val)
        if not re.search(r'[A-Za-z]{2}', raw): return m.group(0)
        x = tr(raw)
        if x is None: _miss(raw, '@' + name); return m.group(0)
        STATS['pairs'][_N(raw)] = x
        return f'{m.group(1)}{name}="{_h.escape(x, quote=True)}"'
    return _ATTR.sub(rep, tag_html)


def translate(doc):
    """walk the HTML: text nodes + visible attributes through tr(); FREE zones stay English (lang="en", labelled)"""
    out, pos, stack, free = [], 0, [], 0   # stack: [tagname, how, cls, note]; free = 1 inside a FREE zone (only the outermost one counts)
    notes = []   # [out index, key, English text kept?] for each NOTE_BOX box: the note shows only if English free text stays inside it
    for m in _TOK.finditer(doc):
        if m.start() > pos:
            seg = doc[pos:m.start()]; x = _text(seg, free); out.append(x)
            if free and x == seg and re.search(r'[A-Za-z]{2}', seg):
                for e in stack:
                    if e[3] is not None: notes[e[3]][2] = True
        tok = m.group(0); pos = m.end()
        if m.group(1):   # script / style / textarea / code: as is (a textarea's placeholder is still translated)
            if m.group(1).lower() == 'textarea' and not free: tok = _tr_attr_tag(tok[:tok.index('>') + 1], 'textarea') + tok[tok.index('>') + 1:]
            out.append(tok); continue
        if tok.startswith('<!'): out.append(tok); continue
        tm = _TAGNAME.match(tok)
        if not tm: out.append(tok); continue
        closing, name = tm.group(1) == '/', tm.group(2).lower()
        if closing:
            for i in range(len(stack) - 1, -1, -1):   # pop to the matching open tag (tolerates a missing close)
                if stack[i][0] == name:
                    hows = [e[1] for e in stack[i:]]
                    for e in stack[i:]:
                        if e[3] is not None and notes[e[3]][2]: out[notes[e[3]][0]] = f'<p class="lg-note" lang="es">{t(notes[e[3]][1])}</p>'
                    del stack[i:]
                    if any(hows):
                        free = 0
                        if 'inline' in hows: out.append(f' <small class="lg-en" lang="es">{t("en_ingles")}</small>')
                    break
            out.append(tok); continue
        cm = _CLS.search(tok); cls = cm.group(1).split() if cm else []
        how = _free_of(name, cls, stack) if not free else None
        if how and how != 'skip' and ' lang=' not in tok: tok = re.sub(r'^<(\w[\w:-]*)', r'<\1 lang="en"', tok, count=1)
        if not free and not how: tok = _tr_attr_tag(tok, name)
        out.append(tok)
        nk = _note_of(name, cls, stack) if not free else None
        ni = None
        if nk: ni = len(notes); notes.append([len(out), nk, False]); out.append('')
        if name in _VOID or tok.endswith('/>'): continue
        stack.append([name, how, cls, ni])
        if how: free = 1
    if pos < len(doc): out.append(_text(doc[pos:], free))
    return ''.join(out)


def _text(seg, free):
    if not re.search(r'[A-Za-z]{2}', seg): return seg
    raw = _h.unescape(seg)
    if free:   # free text: only a fixed label that is a whole node ("Watch out:") is translated
        x = TEXT.get(_N(raw))
        if x is None: return seg
    else:
        x = tr(raw)
        if x is None: _miss(raw, 'text'); return seg
        STATS['pairs'][_N(raw)] = x
    lead = raw[:len(raw) - len(raw.lstrip())]; trail = raw[len(raw.rstrip()):]
    return lead + _h.escape(x, quote=False) + trail


# ---------- one Spanish page ----------
_HREF = re.compile(r'href="(/[^"#?]*)([?#][^"]*)?"')


JS_ES = ('ycar', 'yslider', 'carvalue', 'support', 'ralert', 'saved', 'gh', 'nav', 'mr', 'g4', 'emx', 'owners', 'lck', 'rh', 'n2', 'share', 'feedback', 'diy_tips', 'opinions')
_JS_SRC = re.compile(r'(src="/assets/(' + '|'.join(JS_ES) + r')\.js\?v=)([^"]*)"')


def _js_es(d):
    """client-side strings: the Spanish table (assets/i18n_js.js) loads before the first /assets script; the patched scripts get a new ?v= so a
    browser that cached the English visit's copy fetches the version with the language hooks"""
    d = _JS_SRC.sub(lambda m: f'{m.group(1)}{m.group(3)}es1"', d)
    return re.sub(r'(<script[^>]*\ssrc="/assets/)', '<script src="/assets/i18n_js.js?v=1204b" defer></script>' + r'', d, count=1)


def es_doc(path, doc):
    """the English page's finished HTML -> the Spanish page's HTML"""
    STATS['pages'] += 1
    url = BASE + es_url(path)
    d = LG_RE.sub(lambda _m: lang_menu(es_url(path), 'es'), doc, count=1)   # the menu before translation (its names are fixed)
    head, sep, body = d.partition('</head>')
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', '', head, flags=re.S)   # English structured data: none on /es/ yet
    d = translate(head + sep + body)
    d = d.replace('<html lang="en">', '<html lang="es">', 1)
    if not ES_INDEX: d = re.sub(r'<meta name="robots" content="[^"]*">', '', d)   # one noindex only (the quality gate adds its own to thin English pages)
    d = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">' + ('' if ES_INDEX else '<meta name="robots" content="noindex">'), d, count=1)
    d = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}"><meta property="og:locale" content="es_US">', d, count=1)
    d = _HREF.sub(lambda m: f'href="{es_url(m.group(1)) if has_es(m.group(1)) else m.group(1)}{m.group(2) or ""}"', d)
    d = d.replace('class="lg-o" href="/es/es/', 'class="lg-o" href="/es/')
    d = _js_es(d)   # (never happens: the menu's links are final) guard
    return d


def write_es(out_dir, path, doc):
    """build.py page() hook: write docs/es/<path>/index.html (+ the /es/cars/ stub when the home is written)"""
    d = es_doc(path, doc)
    f = os.path.join(out_dir, 'es', path.strip('/'), 'index.html')
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'w', encoding='utf-8') as fh: fh.write(d)
    if path == '/':   # /cars/ is a stub to / (the car grid is the home); the same in Spanish
        f = os.path.join(out_dir, 'es', 'cars', 'index.html'); os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, 'w', encoding='utf-8') as fh:
            fh.write('<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Lemon Index en español</title><meta name="robots" content="noindex">'
                     f'<link rel="canonical" href="{BASE}/es/"><meta http-equiv="refresh" content="0; url=/es/"><meta name="viewport" content="width=device-width,initial-scale=1"></head>'
                     '<body style="font-family:system-ui,sans-serif;padding:24px"><p>Esta página está en <a href="/es/">lemonindex.com/es/</a>.</p></body></html>')
    return f


def es_pages(out_dir):
    """every English page in out_dir/ that has a Spanish version (the home + each ES_MODELS model page and its year pages)"""
    out = [p for p in ES_EXTRA if os.path.isfile(os.path.join(out_dir, p.strip('/'), 'index.html'))]
    for m in ES_MODELS:
        d = os.path.join(out_dir, 'cars', m)
        if not os.path.isdir(d): continue
        out.append(f'/cars/{m}/')
        out += [f'/cars/{m}/{y}/' for y in sorted(os.listdir(d)) if re.fullmatch(r'\d{4}', y) and has_es(f'/cars/{m}/{y}/')
                and os.path.isfile(os.path.join(d, y, 'index.html'))]
    return [p for p in out if has_es(p)]


def write_all(out_dir, want=None):
    """build.py, at the very end: write the Spanish pages from the FINISHED English files (after every post-build edit, e.g. the home's
    "More:" line). want(url) = quick mode's filter on the /es/ URL (None = all). Returns the number written."""
    n = 0
    for p in es_pages(out_dir):
        if want and not want(es_url(p)): continue
        with open(os.path.join(out_dir, p.strip('/'), 'index.html'), encoding='utf-8') as fh: write_es(out_dir, p, fh.read())
        n += 1
    return n
