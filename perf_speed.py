# 12-04 speed pass (Lighthouse mobile: /motorcycles/ 76 with LCP 6.8 s and 2.2 MB, home TBT 510 ms). Nothing here changes how a page looks.
#   img_hook(path, doc)   last step of build.py page(): card and thumbnail pictures get small copies (srcset + sizes), so a phone downloads a
#                         ~15-25 KB picture instead of the 1000 px original. The browser always picks a copy at least as wide as the slot
#                         x the screen's pixel density, else the original, so no picture is ever shown blurrier than before. Category hubs
#                         (/motorcycles/, /trucks/, /jdm/ ...) load their first row right away (the LCP picture), the rest stays lazy.
#   minify_assets(dir)    after the assets/ -> docs/assets/ copy: the shipped top-level .css and .js are minified (the readable sources stay
#                         in assets/). A .js copy is only kept if node says it still parses; anything odd ships unminified.
#   write_headers(out)    docs/_headers cache rules: versioned css/js and the fonts are cached for a year (immutable), pictures for a week.
#                         RULE: any change to a css/js file needs a new ?v= (browsers keep the old copy for a year otherwise).
# Copies live in assets/r/<w>/<same path> (committed, like build.py rsrc's 400/800 copies). data/cache/img_tiers.json remembers each
# original's hash, so a redrawn picture gets new copies; a missing copy is made on first use.
import hashlib, json, os, re, subprocess, shutil
import quick_mode as QM

_OPEN = QM._REAL_OPEN   # our own writes (copies, minified assets, _headers) always reach the disk, also in quick mode
DB = os.path.join('data', 'cache', 'img_tiers.json')
try: _DB = json.load(_OPEN(DB, encoding='utf-8'))
except (OSError, ValueError): _DB = {}
_DIRTY = [False]
_DIM, _HASHED = {}, {}

# Where each kind of picture sits, the widest it is ever shown (CSS px, measured at 320-1920 px wide; sizes is an upper bound) and which
# copies it gets. (pattern with groups (before)(img), sizes, copy widths, CSS fixes both width and height so width/height can be added)
CTX = {
    'mc': (r'(<span class="mc-p">)(<img\b[^>]*>)', '(max-width: 600px) calc(50vw - 16px), 160px', (400, 600), False),   # every card grid (.mg .mc 168 px; phones 2 a row)
    'mhc': (r'(<span class="mhc-p">)(<img\b[^>]*>)', '190px', (400,), True),        # model / year page box pictures (100-112 px tall, contain)
    'rdeh': (r'(<div class="rd-eh"><span>(?:(?!</div>|<img).)*?</span>)(<img\b[^>]*>)', '100px', (400,), False),   # engine cards (96 px)
    'hbi': (r'(<span class="hb-i">)(<img\b[^>]*>)', '64px', (240,), False),         # recall bars (48-64 px)
    'mrr': (r'(<a class="mr-r(?: mr-me)?"[^>]*>)(<img\b[^>]*>)', '64px', (240,), True),   # compare list (64 x 40)
    'mrcar': (r'(<a class="mr-c mr-dark mr-car"[^>]*><span class="mr-ct">(?:(?!</a>|<img).)*?</span>)(<img\b[^>]*>)', '120px', (400,), True),   # 120 x 72
}
CTX = {k: (re.compile(p, re.S), s, t, f) for k, (p, s, t, f) in CTX.items()}
_SRC = re.compile(r'\ssrc="(/assets/[^"?]+\.webp)(\?[^"]*)?"')
HUB_EAGER, HUB_HIGH = 4, 2   # category hubs: the first 4 card pictures load right away, the first 2 (a phone's first row) with high priority


def _hash(rel):
    if rel not in _HASHED:
        with _OPEN(rel, 'rb') as fh: _HASHED[rel] = hashlib.md5(fh.read()).hexdigest()[:16]
    return _HASHED[rel]


def _dims(rel):
    if rel not in _DIM:
        from PIL import Image
        with Image.open(rel) as im: _DIM[rel] = im.size
    return _DIM[rel]


def _copy(rel, t):
    """assets/x/y.webp -> assets/r/<t>/x/y.webp, made if missing or if the original changed since it was made"""
    q = 'assets/r/' + str(t) + rel[len('assets'):]
    h = _hash(rel); key = f'{t}:{rel}'
    if os.path.exists(q) and _DB.get(key, h) == h:
        if key not in _DB: _DB[key] = h; _DIRTY[0] = True   # first sight of an existing copy: trust it
        return q
    from PIL import Image
    with Image.open(rel) as im:
        s = im if im.mode in ('RGB', 'RGBA') else im.convert('RGBA')
        os.makedirs(os.path.dirname(q), exist_ok=True)
        out = s.resize((t, round(s.size[1] * t / s.size[0])), Image.LANCZOS)
        with _OPEN(q, 'wb') as fh: out.save(fh, 'WEBP', quality=80, method=4)   # rsrc()'s quality; method 4: 40x faster than 6 on these RGBA pictures for ~1.5% more bytes
    _DB[key] = h; _DIRTY[0] = True
    return q


def _srcset(src, qs, tiers):
    rel = src.lstrip('/')
    if not os.path.exists(rel): return '', None
    ow, oh = _dims(rel)
    parts = [f'/{_copy(rel, t)}{qs} {t}w' for t in tiers if t <= ow * .85]   # a copy under 15% narrower isn't worth shipping
    return (', '.join(parts + [f'{src}{qs} {ow}w']) if parts else ''), (ow, oh)


def _attr(tag, name, val):
    return tag[:-1].rstrip('/').rstrip() + f' {name}="{val}"' + ('/>' if tag.endswith('/>') else '>')


def img_hook(path, doc):
    if '<img' not in doc: return doc
    hub = 'class="pg ckp"' in doc
    found = []   # (start, end, new img tag, src)
    for k, (rx, sizes, tiers, fix) in CTX.items():
        if k == 'mc' and ('bud-g' in doc or 'class="spg' in doc or ' spg"' in doc): continue   # budget / support grids size their cards differently
        for m in rx.finditer(doc):
            tag = m.group(2)
            if 'srcset=' in tag: continue
            s = _SRC.search(tag)
            if not s: continue
            found.append((m.start(2), m.end(2), tag, k, s.group(1), s.group(2) or '', sizes, tiers, fix))
    if not found: return doc
    # a picture that is also used outside these slots where it loads right away (the year page hero, the carousel's list in a script)
    # keeps its single file: a small copy would be a second download. Other uses that are lazy <img>s (an engine picture inside a closed
    # box) don't count: the small copy is what loads with the page, the box's own picture only if it is opened.
    found.sort(key=lambda f: f[0])
    ours = [(f[0], f[1]) for f in found]; busy = {}
    def eager_elsewhere(u):
        if u not in busy:
            busy[u] = False
            for m in re.finditer(re.escape(u), doc):
                if any(a <= m.start() < b for a, b in ours): continue
                lt = doc.rfind('<', 0, m.start()); gt = doc.find('>', m.start())
                t = doc[lt:gt + 1] if lt >= 0 and gt > 0 else ''
                if not (t.startswith('<img') and 'loading="lazy"' in t): busy[u] = True; break
        return busy[u]
    out, last, nmc = [], 0, 0
    for a, b, tag, k, src, qs, sizes, tiers, fix in found:
        if eager_elsewhere(src + qs): continue
        ss, dim = _srcset(src, qs, tiers)
        if not ss: continue
        t = _attr(_attr(tag, 'srcset', ss), 'sizes', sizes)
        if fix and dim and 'width=' not in t: t = _attr(_attr(t, 'width', dim[0]), 'height', dim[1])
        if 'decoding=' not in t: t = _attr(t, 'decoding', 'async')
        if k == 'mc' and hub:
            if nmc < HUB_EAGER:
                t = re.sub(r'\sloading="lazy"', '', t)
                if nmc < HUB_HIGH and 'fetchpriority=' not in t: t = _attr(t, 'fetchpriority', 'high')
            nmc += 1
        out.append(doc[last:a]); out.append(t); last = b
    out.append(doc[last:])
    return ''.join(out)


def save_db():
    if not _DIRTY[0]: return
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    with _OPEN(DB + '.tmp', 'w', encoding='utf-8') as fh: json.dump(_DB, fh, separators=(',', ':'), sort_keys=True)
    os.replace(DB + '.tmp', DB); _DIRTY[0] = False


# ---------- minify ----------
def min_css(s):
    """comments out, whitespace collapsed; strings and url() kept byte for byte. Spaces around + - > ~ and before ':' stay (calc, selectors)"""
    out, i, n = [], 0, len(s)
    sp = False
    while i < n:
        c = s[i]
        if c == '/' and s.startswith('/*', i):
            j = s.find('*/', i + 2); i = n if j < 0 else j + 2; sp = True; continue
        if c in '"\'':
            j = i + 1
            while j < n and s[j] != c:
                j += 2 if s[j] == '\\' else 1
            if sp and out and out[-1][-1:] not in '{};:(': out.append(' ')
            sp = False; out.append(s[i:j + 1]); i = j + 1; continue
        if s.startswith('url(', i):
            j = s.find(')', i)
            if j > 0:
                if sp and out and out[-1][-1:] not in '{};:(': out.append(' ')
                sp = False; out.append(s[i:j + 1]); i = j + 1; continue
        if c in ' \t\r\n\f':
            sp = True; i += 1; continue
        if sp:
            prev = out[-1][-1:] if out else '{'
            if prev not in '{};' and c not in '{};': out.append(' ')
            sp = False
        if c == '}' and out and out[-1] == ';': out.pop()
        out.append(c); i += 1
    return ''.join(out).strip()


_RX_PREV = set('(,=:[!&|?{};+-*%<>~^') | {'return', 'typeof', 'case', 'do', 'else', 'in', 'of', 'new', 'delete', 'void', 'throw', 'yield', 'await'}


def _str_end(s, i):
    """index just past the string / template literal starting at s[i] (a template's ${...} is skipped with the strings inside it); None if odd"""
    c, n, j = s[i], len(s), i + 1
    while j < n:
        d = s[j]
        if d == '\\': j += 2; continue
        if d == c: return j + 1
        if d == '\n' and c != '`': return None
        if c == '`' and s.startswith('${', j):
            j += 2; depth = 1
            while j < n and depth:
                e = s[j]
                if e in '"\'`':
                    j = _str_end(s, j)
                    if j is None: return None
                    continue
                if e == '/' and s.startswith('//', j): return None
                depth += (e == '{') - (e == '}'); j += 1
            continue
        j += 1
    return None


def min_js(s):
    """comments, indentation and blank lines out; every line break stays (so ASI reads the code exactly as before). Strings, template
    literals and regex literals are copied as they are. The result is checked by node before it ships (see minify_assets)."""
    out, i, n = [], 0, len(s)
    prev = ''   # the last significant token (for regex vs division)
    line = []
    def flush():
        t = ''.join(line).rstrip()
        if t: out.append(t)
        line.clear()
    while i < n:
        c = s[i]
        if c == '\n':
            flush(); i += 1
            while i < n and s[i] in ' \t\r': i += 1
            continue
        if c == '/' and s.startswith('//', i):
            j = s.find('\n', i); i = n if j < 0 else j; continue
        if c == '/' and s.startswith('/*', i):
            j = s.find('*/', i + 2); seg = s[i:(n if j < 0 else j + 2)]
            i = n if j < 0 else j + 2
            if '\n' in seg: flush()
            elif line and line[-1][-1:] not in ' ': line.append(' ')
            continue
        if c in '"\'`':
            j = _str_end(s, i)
            if j is None: return None
            line.append(s[i:j]); i = j; prev = 'str'; continue
        if c == '/' and (prev in _RX_PREV or prev == ''):
            j = i + 1; cls = False
            while j < n:
                d = s[j]
                if d == '\\': j += 2; continue
                if d == '\n': return None
                if d == '[': cls = True
                elif d == ']': cls = False
                elif d == '/' and not cls: break
                j += 1
            j += 1
            while j < n and (s[j].isalnum()): j += 1
            line.append(s[i:j]); i = j; prev = 'rx'; continue
        if c in ' \t\r':
            j = i
            while j < n and s[j] in ' \t\r': j += 1
            if line: line.append(' ')
            i = j; continue
        if c.isalnum() or c in '_$':
            j = i
            while j < n and (s[j].isalnum() or s[j] in '_$'): j += 1
            prev = s[i:j]; line.append(prev); i = j
            if prev not in _RX_PREV: prev = 'id'
            continue
        line.append(c); prev = c if c not in ')]' else 'id'; i += 1
    flush()
    return '\n'.join(out) + '\n'


_NODE_CHECK = r'''const fs=require('fs'),vm=require('vm');const bad=[];for(const f of process.argv.slice(1)){try{new vm.Script(fs.readFileSync(f,'utf8'),{filename:f})}catch(e){bad.push(f)}}process.stdout.write(JSON.stringify(bad))'''


def minify_assets(d):
    """minify docs/assets/*.css and *.js in place (top level only); returns (files, bytes before, bytes after)"""
    QM._PASS += 1
    try:
        nb = na = k = 0; js = {}
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if not os.path.isfile(p) or not f.endswith(('.css', '.js')) or f.endswith(('.min.js', '.min.css', '.dist.js')): continue
            with _OPEN(p, encoding='utf-8') as fh: s = fh.read()
            try: m = min_css(s) if f.endswith('.css') else min_js(s)
            except Exception: m = None
            if not m or len(m) >= len(s) * .995: continue
            if f.endswith('.js'): js[p] = (s, m); continue
            with _OPEN(p, 'w', encoding='utf-8', newline='\n') as fh: fh.write(m)
            nb += len(s); na += len(m); k += 1
        if js and shutil.which('node'):
            for p, (s, m) in js.items():
                with _OPEN(p, 'w', encoding='utf-8', newline='\n') as fh: fh.write(m)
            try: bad = set(json.loads(subprocess.run(['node', '-e', _NODE_CHECK, *js], capture_output=True, text=True, timeout=120).stdout or '[]'))
            except Exception: bad = set(js)
            for p, (s, m) in js.items():
                if p in bad or os.path.normpath(p) in {os.path.normpath(b) for b in bad}:
                    with _OPEN(p, 'w', encoding='utf-8', newline='\n') as fh: fh.write(s)
                    print('minify: kept unminified (did not parse):', os.path.basename(p))
                else: nb += len(s); na += len(m); k += 1
        return k, nb, na
    finally: QM._PASS -= 1


# ---------- cache headers ----------
_HB, _HE = '# 12-04 speed: cache rules (perf_speed.py)', '# /12-04 speed'
IMG_DIRS = ('r', 'ai-cars', 'ai-models', 'ai-perf', 'ai-vehicles', 'ai-jdm', 'v', 'engines', 'icons', 'logo', 'cars', 'vote', 'perf')
def write_headers(out):
    p = os.path.join(out, '_headers')
    try:
        with _OPEN(p, encoding='utf-8') as fh: old = fh.read()
    except OSError: old = ''
    old = re.sub(re.escape(_HB) + r'.*?' + re.escape(_HE) + r'\n?', '', old, flags=re.S).rstrip('\n')
    year = 'public, max-age=31536000, immutable'; week = 'public, max-age=604800, stale-while-revalidate=2592000'
    rules = [('/assets/*.css', year), ('/assets/*.js', year), ('/assets/fonts/*', year)] + [(f'/assets/{d}/*', week) for d in IMG_DIRS]
    blk = _HB + '\n' + ''.join(f'{u}\n  ! Cache-Control\n  Cache-Control: {v}\n' for u, v in rules) + _HE + '\n'
    with _OPEN(p, 'w', encoding='utf-8', newline='\n') as fh: fh.write((old + '\n' if old else '') + blk)
