# 12-02 Motorcycle quick parts (Elijah): a compact "Parts for your <bike>" card on every /motorcycles/<slug>/ page, for eBay Partner Network sales.
# The QUICK version (not the cars' DIY job cards): per bike (per generation where the parts change) the common wear parts, each with its exact
# spec and a black "Search eBay" button. Data = data/moto_parts.json {bike_id: {gen: [{part, spec, src, ebay_q}]}} (also read by the
# "quick parts" video maker). Every spec has a source page (OEM fiche, maker spec sheet / manual, or a major retailer's fitment page);
# unsourced specs are dropped, never guessed. No torque values, no prices, no listings.
#
#   py moto_parts.py list                 bikes in page order (Google-seen pages first, then owner complaints) with batch numbers
#   py moto_parts.py brief <batch>        the bikes of one research batch as JSON (id, name, make, years, filed-as model codes)
#   py moto_parts.py merge <raw.json>...  research output -> eBay queries -> validator -> data/moto_parts.json (only rows that pass)
#   py moto_parts.py check                validate data/moto_parts.json
#
# Raw research format (one file per batch): {bike_id: [{"gen": "2002-2009 VTX1800", "make": "Honda", "model": "VTX1800", "y0": 2002, "y1": 2009,
#   "parts": [{"part": "oil-filter", "spec": "HF204 (Honda 15410-MCJ-505)", "q": "HF204", "src": "https://...", "diff": 1, "video": ""}]}]}
# q = the searchable bit of the spec (a part number, size or pitch); it must appear in spec. The eBay query is built here, never by hand.
# build.py: PARTS_HOOK = MPT.wrap(PARTS_HOOK) adds the card after the car hook. OFF with the car links (ebay_parts.EPN_ON).
import html as _h, json as _j, os as _os, re as _r, sys as _sys, urllib.parse as _u

DATA = 'data/moto_parts.json'
PARTS = {   # key: (label, eBay words)
    'oil-filter': ('Oil filter', 'oil filter'),
    'air-filter': ('Air filter', 'air filter'),
    'spark-plug': ('Spark plugs', 'spark plug'),
    'brake-pads-front': ('Front brake pads', 'front brake pads'),
    'brake-pads-rear': ('Rear brake pads', 'rear brake pads'),
    'chain-sprockets': ('Chain & sprockets', 'chain sprocket kit'),
    'drive-belt': ('Drive belt', 'drive belt'),
    'battery': ('Battery', 'battery'),
    'tire-front': ('Front tire', 'front tire'),
    'tire-rear': ('Rear tire', 'rear tire'),
}
ORDER = list(PARTS)
BAD_SRC = ('reddit.', 'forum', 'facebook.', 'youtube.', 'youtu.be', 'quora.', 'wikipedia.', 'google.', 'bing.', 'ebay.', 'amazon.')
EB_CAT = '10063'   # eBay Motors > Parts & Accessories > Motorcycle & Scooter Parts & Accessories
MPT_V = '1'
E = lambda s: _h.escape(str(s), quote=True)


def _slug(s): return _r.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def bikes():
    """every motorcycle page, in page order: pages Google has seen first, then by owner complaints"""
    ld = lambda p: _j.load(open(p, encoding='utf-8')) if _os.path.exists(p) else []
    seen = set(ld('data/gsc_seen.json'))
    out = [dict(id=_slug(m['name']), name=m['name'], make=m['brand'], y0=m['years'][0], y1=m['years'][1], n=m['n'], names=m.get('names', [])[:8], kind='family') for m in ld('data/moto.json')]
    out += [dict(id=b['slug'], name=b['name'], make=b['brand'], y0=b['y0'], y1=min(b['y1'], 2026), n=b['n'], names=b.get('names', [])[:8], kind='bike') for b in ld('data/moto_bikes.json')]
    out.sort(key=lambda b: (f'/motorcycles/{b["id"]}/' not in seen, -b['n']))
    for i, b in enumerate(out): b['batch'] = 1 if i < 15 else 2 if i < 30 else 3 + (i - 30) // 16
    return out


def smake(mk): return {'BMW Motorrad': 'BMW'}.get(mk, mk)   # the make as eBay sellers write it


def yrs(y0, y1): return f'{y0}' if y0 == y1 else f'{y0}-{y1}'


def ebay_q(g, p):
    return ' '.join(f'{yrs(g["y0"], g["y1"])} {g["make"]} {g["model"]} {PARTS[p["part"]][1]} {p["q"]}'.split())


def row_errors(g, row):
    """validator: a list of problems for one final row (empty = pass)"""
    e = []
    if row.get('part') not in PARTS: e.append(f'unknown part {row.get("part")}')
    if not str(row.get('spec') or '').strip(): e.append('no spec')
    s = str(row.get('src') or '')
    if not _r.match(r'https?://[^\s/]+\.[^\s]+', s): e.append('no source url')
    elif any(b in s.lower() for b in BAD_SRC): e.append(f'weak source {s[:60]}')
    q = (row.get('ebay_q') or '').lower()
    for need, what in ((g.get('make'), 'make'), (g.get('model'), 'model'), (yrs(g['y0'], g['y1']) if g.get('y0') else None, 'year range'), (row.get('_q'), 'part spec')):
        if not need or str(need).lower() not in q: e.append(f'ebay_q lacks {what}')
    if row.get('_q') and str(row['_q']).lower() not in str(row.get('spec', '')).lower(): e.append('search token not in spec')
    return e


def _gen_meta(gen):
    """'2002-2009 VTX1800' -> (2002, 2009, 'VTX1800')"""
    m = _r.match(r'\s*(\d{4})(?:\s*[-–]\s*(\d{4}))?\s+(.*)$', gen)
    return (int(m.group(1)), int(m.group(2) or m.group(1)), m.group(3).strip()) if m else (None, None, gen)


def load():
    return _j.load(open(DATA, encoding='utf-8')) if _os.path.exists(DATA) else {}


def check(data=None, quiet=False):
    data = load() if data is None else data
    known = {b['id']: b for b in bikes()}
    bad = 0
    for bid, gens in data.items():
        if bid not in known: print(f'  {bid}: not a motorcycle page'); bad += 1; continue
        mk = smake(known[bid]['make'])
        for gen, rows in gens.items():
            y0, y1, model = _gen_meta(gen)
            if y0 is None: print(f'  {bid} / {gen}: gen key must start with years'); bad += 1
            g = dict(make=mk, model=model, y0=y0, y1=y1)
            parts = [r['part'] for r in rows]
            if len(parts) != len(set(parts)): print(f'  {bid} / {gen}: duplicate part'); bad += 1
            for r in rows:
                # the search token = what's left of the query after the years, make, model and part words
                words = PARTS.get(r.get('part'), ('', ''))[1]
                pre = f'{yrs(y0, y1)} {mk} {model} {words} '.lower()
                q = (r.get('ebay_q') or '')
                r2 = dict(r, _q=q[len(pre):] if q.lower().startswith(pre) else None)
                er = row_errors(g, r2)
                if er: bad += 1; print(f'  {bid} / {gen} / {r.get("part")}: ' + '; '.join(er))
    n = sum(len(rows) for gens in data.values() for rows in gens.values())
    if not quiet or bad: print(f'moto_parts check: {len(data)} bikes, {n} rows, {bad} problems')
    return bad == 0


def merge(paths):
    data = load(); known = {b['id']: b for b in bikes()}; kept = dropped = 0
    for p in paths:
        raw = _j.load(open(p, encoding='utf-8'))
        for bid, gens in raw.items():
            if bid not in known: print(f'  skip {bid}: not a motorcycle page'); continue
            mk = smake(known[bid]['make']); out = {}
            for g in gens:
                g = dict(g, make=mk)   # the page's make, always (Harley-Davidson, not HD)
                try: g['y0'], g['y1'] = int(g['y0']), int(g['y1'])
                except Exception: print(f'  {bid}: gen without years dropped'); continue
                model = ' '.join(str(g.get('model') or '').split())
                for pre in (mk, mk.split('-')[0], 'HD', 'H-D'):   # "Harley Street 750" -> "Street 750": the query adds the make itself
                    if model.lower().startswith(pre.lower() + ' '): model = model[len(pre) + 1:].strip(); break
                if not model: print(f'  {bid}: gen without model dropped'); continue
                g['model'] = model
                gen = f'{yrs(g["y0"], g["y1"])} {model}'
                rows, seen = [], set()
                for x in sorted(g.get('parts') or [], key=lambda x: ORDER.index(x['part']) if x.get('part') in ORDER else 99):
                    q = ' '.join(str(x.get('q') or '').split())
                    r = {'part': x.get('part'), 'spec': ' '.join(str(x.get('spec') or '').split()), 'src': str(x.get('src') or '').strip()}
                    r['ebay_q'] = ebay_q(g, dict(x, q=q)) if x.get('part') in PARTS and q else ''
                    er = row_errors(g, dict(r, _q=q))
                    if x.get('part') in seen: er.append('duplicate part')
                    if er: dropped += 1; print(f'  drop {bid} / {gen} / {x.get("part")}: ' + '; '.join(er)); continue
                    seen.add(r['part'])
                    for k in ('diff', 'video'):
                        if x.get(k): r[k] = x[k]
                    rows.append(r); kept += 1
                if len(rows) >= 3: out[gen] = rows
                elif rows: dropped += len(rows); kept -= len(rows); print(f'  drop {bid} / {gen}: only {len(rows)} sourced rows')
            if out: data[bid] = out
            elif bid in data: pass   # keep what an earlier batch had
    order = {b['id']: i for i, b in enumerate(bikes())}
    data = dict(sorted(data.items(), key=lambda kv: order.get(kv[0], 999)))
    ok = check(data, quiet=True)
    if not ok: print('merge: validator failed, nothing written'); return False
    with open(DATA, 'w', encoding='utf-8', newline='\n') as f: _j.dump(data, f, ensure_ascii=False, indent=1); f.write('\n')
    print(f'merge: kept {kept} rows, dropped {dropped}; {DATA} now has {len(data)} bikes')
    return True


# ---------------------------------------------------------------- the page card
_BTN = '<span class="mpt-b">Search eBay</span>'


def _short(spec):
    """the page shows the spec without its parenthetical (the OEM cross-reference stays in the data): 'K&N KN-204 (Honda 15410-MCJ-505)' -> 'K&N KN-204'"""
    s = _r.sub(r'\s*\([^)]*\)', '', spec).strip()
    return s or spec


def card(bid, name, make, gens, url_fn):
    short = name[len(make):].strip() if name.startswith(make + ' ') else name
    def row(gen, r):
        y0, _, _ = _gen_meta(gen)
        lab = PARTS[r['part']][0]
        href = url_fn(r['ebay_q'], f'moto-{bid}-{y0}-{r["part"]}')
        return (f'<a class="ebp-a mpt-r" href="{E(href)}" rel="sponsored nofollow noopener" target="_blank" data-part="{E(r["part"])}" '
                f'aria-label="{E("Search eBay for " + r["ebay_q"])} (opens eBay)"><span class="mpt-l"><b>{E(lab)}</b><small>{E(_short(r["spec"]))}</small></span>{_BTN}</a>')
    items = list(gens.items())
    if len(items) == 1:
        body = '<div class="mpt-list">' + ''.join(row(items[0][0], r) for r in items[0][1]) + '</div>'
    else:
        body = ''.join(f'<details class="mpt-g"{" open" if i == 0 else ""}><summary><b>{E(gen.replace("-", "–", 1))}</b><svg aria-hidden="true" width="16" height="16" viewbox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"></path></svg></summary>'
                       f'<div class="mpt-list">{"".join(row(gen, r) for r in rows)}</div></details>' for i, (gen, rows) in enumerate(items))
    return (f'<section class="cpl-sec cpl-pan" id="p-parts"><div class="cpl"><details><summary><svg class="cpl-i" width="24" height="24" aria-hidden="true" focusable="false"><use href="/assets/ic.svg?v=1#tag"></use></svg>'
            f'<span><b>Parts for your {E(short)}</b></span><svg aria-hidden="true" class="cpl-ar" fill="none" height="18" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2.2" viewbox="0 0 24 24" width="18"><path d="m6 9 6 6 6-6"></path></svg></summary>'
            f'<div class="cpl-b mpt"><link rel="stylesheet" href="/assets/mparts.css?v={MPT_V}"><script src="/assets/ebparts.js?v=2" defer></script>'
            f'<p class="mpt-n">We earn a commission on eBay purchases. Check fit for your exact year before you buy.</p>{body}</div></details></div></section>')


def _end(doc, k, tag):
    depth = 0
    for m in _r.finditer(rf'<{tag}\b|</{tag}>', doc[k:]):
        depth += 1 if m.group(0) != f'</{tag}>' else -1
        if depth == 0: return k + m.end()
    return -1


_PAGE = _r.compile(r'/motorcycles/([a-z0-9-]+)/')
COUNT = {'pages': 0}


def wrap(prev):
    """build.py: PARTS_HOOK = MPT.wrap(PARTS_HOOK). Adds the card to /motorcycles/<slug>/ pages after the Specs card (else after Repairs)."""
    import ebay_parts as EBP
    data = load(); info = {b['id']: b for b in bikes()}
    def url_fn(q, cid):
        p = [('_nkw', q), ('_sacat', EB_CAT), ('mkcid', '1'), ('mkrid', '711-53200-19255-0'), ('siteid', '0'), ('campid', EBP.EPN_CAMPID),
             ('customid', cid), ('toolid', '10001'), ('mkevt', '1')]
        return 'https://www.ebay.com/sch/i.html?' + _u.urlencode(p, quote_via=_u.quote)
    def hook(path, doc):
        doc = prev(path, doc) if prev else doc
        m = _PAGE.fullmatch(path)
        if not m or not EBP.EPN_ON or m.group(1) not in data or m.group(1) not in info or 'id="p-parts"' in doc: return doc
        b = info[m.group(1)]
        at = -1
        for anchor in ('p-specs', 'p-repairs', 'p-recalls', 'p-problems'):
            s = doc.find(f'<section class="cpl-sec cpl-pan" id="{anchor}">')
            if s >= 0: at = _end(doc, s, 'section'); break
        if at < 0: return doc
        COUNT['pages'] += 1
        return doc[:at] + card(b['id'], b['name'], b['make'], data[b['id']], url_fn) + doc[at:]
    return hook


if __name__ == '__main__':
    a = _sys.argv[1:]
    if not a or a[0] == 'list':
        for i, b in enumerate(bikes(), 1): print(f'{i:3} b{b["batch"]} {b["id"]:38} {b["name"]} ({yrs(b["y0"], b["y1"])}) n={b["n"]}' + ('  DONE' if b['id'] in load() else ''))
    elif a[0] == 'brief':
        bs = [dict((k, b[k]) for k in ('id', 'name', 'make', 'y0', 'y1', 'names', 'kind')) for b in bikes() if b['batch'] == int(a[1])]
        print(_j.dumps(bs, ensure_ascii=False, indent=0))
    elif a[0] == 'merge': _sys.exit(0 if merge(a[1:]) else 1)
    elif a[0] == 'check': _sys.exit(0 if check() else 1)
