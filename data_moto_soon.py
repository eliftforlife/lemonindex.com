# 12-02 (visitor requests, "do all the coming soon cars"): facts for the coming-soon bikes that get a page from their YouTube score
# (yt_req_pages.py): the maker's specs (plan "Motorcycles plan 11-11", bikes.py), NHTSA owner complaints (COUNTS ONLY, same local complaints.db and
# regex as data_moto_bikes.py) and NHTSA recalls (api.nhtsa.gov recallsByVehicle, plain curl via the plan's cache; vehicle campaigns only, no E/T).
# -> data/moto_soon_facts.json {slug: {specs, n, by_year, names, crash, fire, injured, recalls[]}}. Nothing here is invented: a bike with no
# complaints or recalls on file says so.
import sqlite3, re, json, os, sys, collections, hashlib, subprocess, time, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
LI = r'C:\Users\elift\Desktop\Eliftforlife youtube\3 Lemon Index'
PLAN = os.path.join(LI, 'car images test', 'motorcycles_new'); CACHE = os.path.join(PLAN, 'nhtsa_cache')
sys.path.insert(0, PLAN); import bikes
DB = os.path.join(LI, 'data', 'complaints.db')
def get(url):
    p = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest()[:16] + '.json')
    if os.path.exists(p): return json.load(open(p, encoding='utf-8'))
    for k in range(3):
        try:
            r = subprocess.run(['curl', '-s', '--max-time', '25', '-w', '\n%{http_code}', url], capture_output=True, timeout=40, text=True, encoding='utf-8')
            body, code = r.stdout.rsplit('\n', 1)
            if code == '403': return None
            d = {'results': []} if code == '400' else json.loads(body)
            json.dump(d, open(p, 'w', encoding='utf-8')); time.sleep(0.2); return d
        except Exception: time.sleep(2)
    return None
def fmtd(d):
    m = re.match(r'(\d\d)/(\d\d)/(\d{4})', d or ''); return f'{m.group(3)}-{m.group(2)}-{m.group(1)}' if m else (d or '')
soon = json.load(open(os.path.join(HERE, 'data', 'moto_soon.json'), encoding='utf-8'))
want = [s['slug'] for s in soon if not os.path.exists(os.path.join(HERE, 'docs', 'motorcycles', s['slug'], 'index.html'))] if '--all' not in sys.argv else [s['slug'] for s in soon]
con = sqlite3.connect(DB); out = {}
B = {b['slug']: b for b in bikes.B}
for slug in want:
    x = B.get(slug)
    if not x: print('no plan row', slug); continue
    rx = re.compile(x['cx']); y0, y1 = max(2000, x['y0']), min(2026, x['y1'])
    R = {}
    for mk in x['nhtsa_make']:
        for odino, make, model, year, crash, fire, inj in con.execute('SELECT odino, make, model, year, crash, fire, injured FROM complaints WHERE make=? AND year BETWEEN ? AND ?', (mk, y0, y1)):
            if rx.fullmatch((model or '').upper().strip()): R[odino] = ((model or '').upper().strip(), year, crash, fire, inj)
    names = collections.Counter(r[0] for r in R.values()); ys = collections.Counter(r[1] for r in R.values())
    camp = {}; qs = set()
    for mk in x['nhtsa_make']:
        for y in range(y0, y1 + 1):
            d = get('https://api.nhtsa.gov/products/vehicle/models?' + urllib.parse.urlencode(dict(modelYear=y, make=mk, issueType='r')))
            for m in (d or {}).get('results', []):
                nm = (m.get('model') or '').upper().strip()
                if rx.fullmatch(nm): qs.add((mk, nm, y))
        for nm, _ in names.most_common(2):
            for y in ys: qs.add((mk, nm, y))
    for mk, nm, y in sorted(qs):
        for r in (get('https://api.nhtsa.gov/recalls/recallsByVehicle?' + urllib.parse.urlencode({'make': mk, 'model': nm, 'modelYear': y})) or {}).get('results', []):
            cid = r.get('NHTSACampaignNumber') or ''
            if not re.fullmatch(r'\d\dV\d{6}', cid): continue
            c = camp.setdefault(cid, dict(id=cid, date=fmtd(r.get('ReportReceivedDate')), part=(r.get('Component') or '').split(':')[0].strip(),
                                          summary=re.sub(r'\s+', ' ', r.get('Summary') or '').strip(), consequence=re.sub(r'\s+', ' ', r.get('Consequence') or '').strip(), years=[]))
            if y not in c['years']: c['years'].append(y)
    for c in camp.values(): c['years'].sort()
    out[slug] = dict(specs=dict(engine=x['engine'], family=x['family'], hp=x['hp'], tq=x['tq'], wet=x['wet'], seat=x['seat'], msrp=x['msrp'], y0=x['y0'], y1=x['y1']),
                     n=len(R), by_year={str(y): ys[y] for y in sorted(ys)}, names=[k for k, _ in names.most_common(6)],
                     crash=sum(1 for r in R.values() if r[2] == 'Y'), fire=sum(1 for r in R.values() if r[3] == 'Y'), injured=sum((r[4] or 0) for r in R.values()),
                     recalls=sorted(camp.values(), key=lambda c: c['date'], reverse=True))
    print(f'{slug:30} {len(R):3} complaints {len(camp):2} recalls', flush=True)
json.dump(out, open(os.path.join(HERE, 'data', 'moto_soon_facts.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
