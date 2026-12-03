# 12-02 (visitor on /motorcycles/yamaha-yzf-r6/: "tell us what the issues are for each year"): per-model-year issues for a family page, from the same
# NHTSA owner-complaint file (complaints.db) and NHTSA recalls as the page's own numbers (data_moto.py family regex). Only years with a complaint
# or a recall get a row. What a year's complaints describe is counted from their text with data_moto_bikes.py's THEMES regexes (counts, never rates).
# -> data/moto_year_issues.json {family slug: {name, years: {year: {n, comps, themes, crash, fire, injured, recalls: [ids]}}, recalls: [...]}}
import sqlite3, re, json, os, sys, collections, hashlib, subprocess, time, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
LI = r'C:\Users\elift\Desktop\Eliftforlife youtube\3 Lemon Index'
CACHE = os.path.join(LI, 'car images test', 'motorcycles_new', 'nhtsa_cache'); DB = os.path.join(LI, 'data', 'complaints.db')
_src = open(os.path.join(HERE, 'data_moto_bikes.py'), encoding='utf-8').read()
exec(_src[_src.index('PART = {'):_src.index("THEMES = [(l, re.compile(r)) for l, r in THEMES]")] + "THEMES = [(l, re.compile(r)) for l, r in THEMES]")
FAMS = {'yamaha-yzf-r6': ('Yamaha YZF-R6', 'YAMAHA', r'YZF-?R6.*|R6', 2005, 2025)}   # family name, NHTSA make, model regex (data_moto.py), years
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
fmtd = lambda d: (lambda m: f'{m.group(3)}-{m.group(2)}-{m.group(1)}' if m else (d or ''))(re.match(r'(\d\d)/(\d\d)/(\d{4})', d or ''))
con = sqlite3.connect(DB); out = {}
for slug, (name, mk, cx, y0, y1) in FAMS.items():
    rx = re.compile(cx); R = {}
    for odino, model, year, crash, fire, inj, comps in con.execute('SELECT odino, model, year, crash, fire, injured, comps FROM complaints WHERE make=? AND year BETWEEN ? AND ?', (mk, y0, y1)):
        if rx.fullmatch((model or '').upper().strip()): R[odino] = ((model or '').upper().strip(), year, crash, fire, inj, comps)
    txt = {}
    for od, d in con.execute(f"SELECT odino, descr FROM rows WHERE odino IN ({','.join('?' * len(R))})", list(R)): txt[od] = (txt.get(od, '') + ' ' + (d or '').upper())
    names = collections.Counter(r[0] for r in R.values()); camp = {}; qs = set()
    for y in range(y0, y1 + 1):
        for m in (get('https://api.nhtsa.gov/products/vehicle/models?' + urllib.parse.urlencode(dict(modelYear=y, make=mk, issueType='r'))) or {}).get('results', []):
            nm = (m.get('model') or '').upper().strip()
            if rx.fullmatch(nm): qs.add((nm, y))
    for nm, _ in names.most_common(3):
        for y in {r[1] for r in R.values()}: qs.add((nm, y))
    for nm, y in sorted(qs):
        for r in (get('https://api.nhtsa.gov/recalls/recallsByVehicle?' + urllib.parse.urlencode({'make': mk, 'model': nm, 'modelYear': y})) or {}).get('results', []):
            cid = r.get('NHTSACampaignNumber') or ''
            if not re.fullmatch(r'\d\dV\d{6}', cid): continue
            c = camp.setdefault(cid, dict(id=cid, date=fmtd(r.get('ReportReceivedDate')), part=(r.get('Component') or '').split(':')[0].strip(),
                                          summary=re.sub(r'\s+', ' ', r.get('Summary') or '').strip(), consequence=re.sub(r'\s+', ' ', r.get('Consequence') or '').strip(), years=[]))
            if y not in c['years']: c['years'].append(y)
    for c in camp.values():   # a recall that names its model years ("MODEL YEAR 2006 THROUGH 2010") only counts for those years, whatever NHTSA's lookup returned
        m_ = re.search(r'MODEL YEARS? (\d{4}) (?:THROUGH|TO|-) (\d{4})', (c['summary'] or '').upper())
        if m_: c['years'] = [y for y in c['years'] if int(m_.group(1)) <= y <= int(m_.group(2))]
        c['years'].sort()
    comps_of = lambda r: {PART.get(c.split(':')[0].strip(), c.split(':')[0].strip().lower()) for c in (r[5] or '').split(' | ') if c.split(':')[0].strip() and c.split(':')[0].strip() != 'UNKNOWN OR OTHER'}
    yrs = {}
    for y in sorted({r[1] for r in R.values()} | {y for c in camp.values() for y in c['years']}):
        Ry = [(od, r) for od, r in R.items() if r[1] == y]
        cc = collections.Counter(c for _, r in Ry for c in comps_of(r)); th = collections.Counter(l for od, r in Ry for l, p in THEMES if p.search(txt.get(od, '')))
        yrs[str(y)] = dict(n=len(Ry), comps=cc.most_common(3), themes=[t for t in th.most_common(4) if t[1] >= 2 or len(Ry) == 1], crash=sum(1 for _, r in Ry if r[2] == 'Y'),
                           fire=sum(1 for _, r in Ry if r[3] == 'Y'), injured=sum((r[4] or 0) for _, r in Ry), recalls=sorted(c['id'] for c in camp.values() if y in c['years']))
    out[slug] = dict(name=name, n=len(R), years=yrs, recalls=sorted(camp.values(), key=lambda c: c['date'], reverse=True))
    print(slug, len(R), 'complaints', len(camp), 'recalls')
    for y, v in yrs.items(): print(' ', y, v['n'], v['comps'], v['themes'], v['crash'], v['fire'], v['recalls'])
json.dump(out, open(os.path.join(HERE, 'data', 'moto_year_issues.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
