# 12-03 (Elijah: "Check the five wrong data claims and fix or explain each one on the page"): viewers said our numbers were wrong on
# Tesla, Subaru, the Mustang, the FJ Cruiser and the Mini. This reads the same NHTSA file and the same rules as lemon.py / data_years.py
# (complaints filed within 3 years of the model year, mysales year codes) and writes data/claims.json: the plain numbers behind the
# one-line tap-to-open notes under the score (claims_notes.py). Nothing here changes a score.
#   usage: py data_claims.py
#   recall_airbag  model years where 30%+ of the complaints are airbag complaints that mention the recall / Takata / the inflator
#                  (owners asking for the free fix or waiting for parts), with the score the year would get without them
#   windshield     models / years where cracked windshields are most of the "visibility" complaints (Subaru: 9 in 10), so readers
#                  don't take "wipers" literally
#   oil            2011-2015 Subaru Forester: complaints that mention burning or using oil (rarely filed with NHTSA, so the score can miss it)
#   fj             FJ Cruiser vs its 4Runner engine: what its complaints are actually about
#   tesla          the brand's complaints, how many are automatic braking ("phantom braking"), and when they were filed
import os, sys, re, json, sqlite3, collections
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
LEMON = r'C:\Users\elift\Desktop\Eliftforlife youtube\3 Lemon Index'
sys.path.insert(0, os.path.join(LEMON, 'autopilot', 'lib'))
from families import FAMILIES
import mysales
WINDOW = 3
idof = lambda f: f.lower().replace(' ', '-').replace('(', '').replace(')', '').replace('+', 'plus').replace('&', 'and')   # same ids as build.py
con = sqlite3.connect(os.path.join(LEMON, 'data', 'complaints.db'))
RECALL = re.compile(r'TAKATA|RECALL|INFLATOR', re.I)
CRACK = re.compile(r'(WIND ?SHIELD|WINDSCREEN|GLASS).{0,80}(CRACK|CHIP|SHATTER|PIT)|(CRACK|CHIP|SHATTER|PIT).{0,80}(WIND ?SHIELD|WINDSCREEN|GLASS)', re.I)
WIPER = re.compile(r'WIPER', re.I)
OIL = re.compile(r'OIL CONSUM|CONSUM\w* (\w+ )?OIL|BURN\w* (\w+ )?OIL|OIL BURN|USING (\w+ )?OIL|LOW OIL|QUARTS?', re.I)
_desc = {}
def descr(o):
    if o not in _desc:
        r = con.execute('SELECT descr FROM rows WHERE odino=? AND descr IS NOT NULL LIMIT 1', (o,)).fetchone(); _desc[o] = r[0] if r else ''
    return _desc[o]
inwin = lambda y, ld: bool(ld) and int(ld[:4]) <= y + WINDOW
parts = lambda comps: {c.split(':')[0].strip() for c in (comps or '').split(' | ')}

# ---- the study's models, model years 2010-2022 (the score's years)
pats = [(fam, set(mk.split('|')), re.compile(rx)) for fam, mk, rx, _, _ in FAMILIES]
tot, ab, abr = collections.Counter(), collections.Counter(), collections.Counter()
vis, crk, wip = collections.Counter(), collections.Counter(), collections.Counter()
for odino, make, model, year, ldate, comps in con.execute('SELECT odino, make, model, year, ldate, comps FROM complaints WHERE year BETWEEN 2010 AND 2022'):
    fam = next((f for f, mk, rx in pats if make in mk and rx.fullmatch(model or '')), None)
    if not fam: continue
    y = mysales.code(fam, year)
    if not inwin(y, ldate): continue
    k = (idof(fam), y); tot[k] += 1; p = parts(comps)
    if 'AIR BAGS' in p:
        ab[k] += 1
        if RECALL.search(descr(odino)): abr[k] += 1
    if p & {'VISIBILITY/WIPER', 'VISIBILITY'}:
        vis[k] += 1; d = descr(odino); crk[k] += bool(CRACK.search(d)); wip[k] += bool(WIPER.search(d))
Y = {f['id']: {v['y']: v for v in f['years']} for f in json.load(open(os.path.join(HERE, 'data', 'years.json'), encoding='utf-8'))}
out = dict(recall_airbag={}, windshield={}, oil={}, fj={}, tesla={})
for (fid, y), n in sorted(tot.items()):
    v = Y.get(fid, {}).get(y)
    if n >= 20 and abr[(fid, y)] >= .3 * n and v and v.get('li') is not None and v['n'] == n:   # the page's own count, so the note matches it
        k = abr[(fid, y)]
        out['recall_airbag'].setdefault(fid, {})[str(y)] = dict(n=n, airbag=ab[(fid, y)], recall=k, li=v['li'], li_without=round(v['li'] * (n - k) / n))
    if n >= 20 and vis[(fid, y)] >= .25 * n and crk[(fid, y)] >= .6 * vis[(fid, y)]:
        out['windshield'].setdefault(fid, {'years': {}})['years'][str(y)] = dict(n=n, vis=vis[(fid, y)], crack=crk[(fid, y)], wiper=wip[(fid, y)])
for fid in {f for f, _ in tot}:
    n = sum(tot[k] for k in tot if k[0] == fid); vv = sum(vis[k] for k in vis if k[0] == fid); cc = sum(crk[k] for k in crk if k[0] == fid); ww = sum(wip[k] for k in wip if k[0] == fid)
    if vv >= .15 * n and cc >= .6 * vv:
        out['windshield'].setdefault(fid, {'years': {}})['model'] = dict(n=n, vis=vv, crack=cc, wiper=ww)

# ---- Subaru Forester oil use, 2011-2015 (every complaint so far, and the score's 3-year window)
for y in range(2011, 2016):
    d = {}
    for o, ld in con.execute("SELECT odino, ldate FROM complaints WHERE make='SUBARU' AND model='FORESTER' AND year=?", (y,)): d[o] = ld
    oil = [o for o in d if OIL.search(descr(o))]
    out['oil'][str(y)] = dict(all=len(d), oil=len(oil), win=sum(inwin(y, ld) for ld in d.values()), oil_win=sum(inwin(y, d[o]) for o in oil))

# ---- FJ Cruiser (scored 2007-2008; later years sold under 20,000 a year)
fj = collections.Counter()
for o, y, ld, comps in con.execute("SELECT odino, year, ldate, comps FROM complaints WHERE make='TOYOTA' AND model='FJ CRUISER' AND year IN (2007, 2008)"):
    if not inwin(y, ld): continue
    p = parts(comps); fj['n'] += 1
    fj['body'] += 'STRUCTURE' in p; fj['engine'] += bool(p & {'ENGINE', 'ENGINE AND ENGINE COOLING'})
    if p & {'VISIBILITY', 'VISIBILITY/WIPER'}: fj['vis'] += 1; fj['windshield'] += bool(CRACK.search(descr(o)))
    fj['brakes'] += any(c.startswith('SERVICE BRAKES') for c in p)
out['fj'] = dict(fj)

# ---- Tesla, the brand score's model years (Model S 2012-2020, X 2016-2020, 3 2017-2020, Y 2020-2022, like lemon.py)
SPAN = {'MODEL S': (2012, 2020), 'MODEL X': (2016, 2020), 'MODEL 3': (2017, 2020), 'MODEL Y': (2020, 2022)}
t = collections.Counter(); filed = collections.Counter()
for model, y, ld, comps, src in con.execute("SELECT model, year, ldate, comps, src FROM complaints WHERE make='TESLA'"):
    if model not in SPAN or not SPAN[model][0] <= y <= SPAN[model][1] or not inwin(y, ld): continue
    t['n'] += 1; t['voq'] += src in ('IVOQ', 'EVOQ')
    if 'FORWARD COLLISION AVOIDANCE' in parts(comps): t['aeb'] += 1; filed[ld[:4]] += 1
out['tesla'] = dict(t, aeb_2022=filed['2022'],
                    # sensitivity check (lemon.py with every brand's automatic-braking complaints left out, run 12-03): Tesla 218, still last
                    # (Chrysler 217). Brand score as published: 322.
                    li=322, li_without_aeb=218)
json.dump(out, open(os.path.join(HERE, 'data', 'claims.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('recall-driven airbag years:', {f: sorted(v) for f, v in out['recall_airbag'].items()})
print('windshield notes:', {f: (('model ' if 'model' in v else '') + ' '.join(sorted(v['years']))) for f, v in out['windshield'].items()})
print('oil', out['oil']); print('fj', out['fj']); print('tesla', out['tesla'])
