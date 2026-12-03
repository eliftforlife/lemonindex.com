# 11-17 visitor report (site feedback): the 2005-2010 Chrysler 300 pages listed only the 5.7 HEMI and 6.1 SRT8 in "Engines in the <year> 300",
# because that row shows only engines with a page of their own. EPA's version list (fueleconomy.gov vehicles.csv) also has the 2.7 L V6 and
# 3.5 L V6 in those years. This writes, per model year, the EPA engines of a /cars/ model that have no page of their own, so the row can
# name them too (plain chips, no link). Only the models in WANT, with their EPA model names; nothing guessed.
#   py -X utf8 data_engine_epa_other.py -> data/engine_epa_other.json
import csv, json, os
csv.field_size_limit(10 ** 8)
HERE = os.path.dirname(os.path.abspath(__file__))
WANT = {'chrysler-300': ('Chrysler', ('300', '300 AWD', '300C AWD', '300C/SRT-8', '300/SRT-8'), 2005, 2010, {(5.7, 8), (6.1, 8)})}   # (make, EPA models, years, engines that have a page)
out = {}
for r in csv.DictReader(open(os.path.join(HERE, 'data', 'cache', 'vehicles.csv'), encoding='utf-8', errors='replace')):
    for fid, (mk, models, y0, y1, has) in WANT.items():
        y = int(r['year'])
        if r['make'] != mk or r['model'] not in models or not y0 <= y <= y1 or not r['displ']: continue
        d, c = float(r['displ']), int(float(r['cylinders'] or 0))
        if (d, c) in has: continue
        lab = f'{d:.1f} L ' + ({4: 'I4', 6: 'V6', 8: 'V8'}.get(c) or f'{c}-cyl')
        out.setdefault(fid, {}).setdefault(str(y), set()).add(lab)
# 12-02 visitor report: the 2014 Ford Fusion's row showed only the 1.5 EcoBoost and 2.0 hybrid (the engines with a page of their own, matched
# by VIN); EPA also lists the 2.5, the 1.6 turbo (manual), the 2.0 turbo and the 2.0 Energi plug-in. Same cause in every Fusion year, so the
# whole 2006-2020 run gets its EPA engines, each with a signature (litres|cylinders|turbo/hybrid/phev/gas); engine_uses.py drops a plain chip
# when an engine page with the same signature is already in that year's row (`pages` below = those engine pages' signatures).
GEN = {'ford-fusion': ('Ford', r'Fusion( S)? (FWD|AWD)( FFV)?$|Fusion$|Fusion AWD$|Fusion Hybrid FWD$|Fusion Energi Plug-in Hybrid$', 2006, 2020),
       'ford-ranger': ('Ford', r'Ranger( Pickup)? (2WD|4WD)( FFV)?$|Ranger (Tremor|RAPTOR) 4WD$', 2005, 2025)}   # 12-02: the 2011 Ranger row showed only the 2.3 (EPA: 2.3 I4 + 4.0 V6)
PAGES = {'ford-fusion': {'/engines/ford-35-cyclone/': '3.5|6|gas', '/engines/ford-20-hybrid/': '2.0|4|hybrid', '/engines/ford-ecoboost-15/': '1.5|4|turbo',
                         '/engines/ford-ecoboost-20/': '2.0|4|turbo'},
         'ford-ranger': {'/engines/ford-23-duratec/': '2.3|4|gas', '/engines/ford-ecoboost-23/': '2.3|4|turbo'}}
import re
gen = {}
for r in csv.DictReader(open(os.path.join(HERE, 'data', 'cache', 'vehicles.csv'), encoding='utf-8', errors='replace')):
    for fid, (mk, rx, y0, y1) in GEN.items():
        y = int(r['year'])
        if r['make'] != mk or not re.match(rx, r['model']) or not y0 <= y <= y1 or not r['displ']: continue
        d, c = float(r['displ']), int(float(r['cylinders'] or 0)); at = r.get('atvType') or ''
        kind = 'phev' if at == 'Plug-in Hybrid' else 'hybrid' if at == 'Hybrid' else 'turbo' if r.get('tCharger') == 'T' else 'gas'
        cyl = {4: 'I4', 6: 'V6', 8: 'V8'}.get(c) or f'{c}-cyl'
        lab = f'{d:.1f} L {cyl}' + {'phev': ' plug-in hybrid (Energi)' if 'Energi' in r['model'] else ' plug-in hybrid', 'hybrid': ' hybrid', 'turbo': ' turbo', 'gas': ' flex fuel' if at == 'FFV' else ''}[kind]
        gen.setdefault(fid, {}).setdefault(str(y), set()).add((lab, f'{d:.1f}|{c}|{kind}'))
out = {f: {y: sorted(v) for y, v in sorted(d.items())} for f, d in out.items()}
for fid, d in gen.items(): out[fid] = {y: [list(t) for t in sorted(v)] for y, v in sorted(d.items())}
json.dump(dict(note='EPA fueleconomy.gov vehicles.csv: engines per model year with no engine page of their own', models=out, pages=PAGES),
          open(os.path.join(HERE, 'data', 'engine_epa_other.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(out)
