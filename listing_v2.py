# 12-02 Listing Check v2 (Elijah): the extra data per model that the lemon-store Worker uses in CODE (never sent to Claude):
#   - engines per generation (the form's "Trim / engine" pick; same engine keys as the repair-estimate dataset)
#   - repair estimates per generation: every repair the ad may say the car needs, and the maintenance jobs (hours x $140 + parts,
#     AI estimates, plus owners' bills where they lead), from data/repair_est.json (repair_est.py)
#   - manufacturer maintenance intervals with their sources (data/maint/<model>.json, data_maint.py): nothing invented, no file = no section
#   - which DIY job cards the year pages have (data/guides4, groups4.py: <year page>#diy-<job>)
#   - fluid-service costs (brake fluid, coolant, transmission, differential, transfer case) from data/fluid_est.json (fluid_est.py), under
#     the same "cost" map so the maintenance rows get a cost like the other jobs; "na" jobs are left out
#   - minder: true for generations that follow Honda/Acura's oil-life minder (data/maint "missing" starts with "MINDER:"; no miles invented)
# listing_data.py puts V2(fid) under "v2" in docs/listing-check/d/<model>.json. Standalone too: `py -X utf8 listing_v2.py patch <model>...`
# adds it to an existing local build's files (for testing without a full build).
import json, os, sys
import repair_est as REST

HERE = os.path.dirname(os.path.abspath(__file__))
MAINT_JOBS = {'spark-plugs': 'spark-plugs', 'timing-belt': 'timing-belt', 'water-pump': 'water-pump'}   # job -> repair_est slug (cost)
DIY_FOR = {'spark-plugs': 'spark-plugs', 'brakes': 'brake-pads', 'battery': 'battery'}                     # job/repair -> DIY card key
_G4 = {}
_FL = None


def _fluids():
    global _FL
    if _FL is None:
        p = os.path.join(HERE, 'data', 'fluid_est.json')
        _FL = json.load(open(p, encoding='utf-8'))['gens'] if os.path.exists(p) else {}
    return _FL


def _g4(fid):
    if fid not in _G4:
        p = os.path.join(HERE, 'data', 'guides4', f'{fid}.json')
        _G4[fid] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
    return _G4[fid]


def _maint(fid):
    p = os.path.join(HERE, 'data', 'maint', f'{fid}.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None


def V2(fid):
    D = REST._data(); gids = REST.gens_of(fid)
    if not gids: return None
    rate = D['rate']; M = _maint(fid) or {}; g4 = _g4(fid) or {}
    out = {'rate': rate, 'names': {}, 'gens': {}}
    used = set()
    for gid in gids:
        g = D['gens'][gid]
        cost = {}
        for slug, rows in g['r'].items():
            ok = [r for r in rows if r[5] != 'X']
            if not ok: continue
            # [engine key | null, low $, high $, owners n, owners low, owners high] (owners only where their bills lead, like the year pages)
            cost[slug] = [[r[0], int(round(r[1] * rate + r[3], -1)), int(round(r[2] * rate + r[4], -1))] + ([r[8], r[10], r[11]] if r[7] == 'o' and r[8] else []) for r in ok]
            used.add(slug)
        for slug, (hl, hh, pl, ph) in (_fluids().get(gid) or {}).items():      # fluid services: one row for every engine (engine key null)
            if slug not in cost: cost[slug] = [[None, int(round(hl * rate + pl, -1)), int(round(hh * rate + ph, -1))]]
        e = {'y': g['y'], 'eng': g['e'], 'cost': cost}
        mg = (M.get('gens') or {}).get(gid)
        minder = bool(mg and str(mg.get('missing') or '').startswith('MINDER:'))
        if mg and (mg.get('items') or mg.get('watch') or minder):
            src = {k: {'title': s['title'], 'url': s['url']} for k, s in (mg.get('sources') or {}).items()}
            e['maint'] = {'items': [{k: it.get(k) for k in ('job', 'engines', 'years', 'every_mi', 'first_mi', 'note', 'src')} for it in mg.get('items') or []],
                          'watch': [{k: it.get(k) for k in ('job', 'engines', 'why', 'src')} for it in mg.get('watch') or []], 'src': src}
            if minder: e['maint']['minder'] = True
        diy = set()
        for d in (g4.get('diy') or {}).values():
            if d['years'][0] <= g['y'][1] and d['years'][1] >= g['y'][0]:
                diy |= {k for k, j in (d.get('jobs') or {}).items() if j.get('difficulty') or j.get('video')}
        if diy: e['diy'] = sorted(diy)
        out['gens'][gid] = e
    out['names'] = {s: D['names'].get(s, s) for s in sorted(used)}
    return out


if __name__ == '__main__' and sys.argv[1:2] == ['patch']:
    for fid in sys.argv[2:]:
        p = os.path.join(HERE, 'docs', 'listing-check', 'd', fid.replace('/', '_') + '.json')
        d = json.load(open(p, encoding='utf-8')); d['v2'] = V2(fid)
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(fid, 'gens', len((d['v2'] or {}).get('gens', {})), 'maint', sum(1 for g in (d['v2'] or {}).get('gens', {}).values() if 'maint' in g), os.path.getsize(p))
