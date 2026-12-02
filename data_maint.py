# 12-02 Listing Check v2 (Elijah): "Maintenance at this mileage". Manufacturer maintenance intervals per car generation and engine, with a
# written source for every interval (owner's manual, warranty & maintenance guide, the maker's own schedule page). Never an invented
# interval: a job with no source is simply not listed, and a generation with no source shows no maintenance section.
#   data/maint/<model id>.json  (one file per model; gen ids and engine keys are the repair-estimate dataset's, so costs line up)
#   {"model", "made", "by",
#    "gens": {"<gen id>": {"years": [a, b],
#       "sources": {"S1": {"title", "url", "kind": manual|maintenance_guide|manufacturer_schedule|tsb|warranty_extension|recall}},
#       "items": [{"job": <JOB>, "engines": [engine keys] ([] = every engine), "years": [a, b] | null, "every_mi": int | null,
#                  "first_mi": int | null, "note": short plain words | null, "src": ["S1"]}],
#       "watch": [{"job": "water-pump" | ..., "engines": [...], "why": short plain words, "src": ["S2"]}],     (known weak spots, sourced)
#       "missing": "why there is no schedule" (optional)}}}
#   Due points: first_mi (or every_mi when first_mi is null), then every every_mi. every_mi null + first_mi = a one-time job.
# Usage:
#   py -X utf8 data_maint.py skeleton <model> [...]   -> data/maint/_skel/<model>.json (gens + engines from repair_est, hints from guides4)
#   py -X utf8 data_maint.py check [model ...]        -> validates data/maint/*.json (exit 1 on any problem)
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EST = r'C:\Users\elift\Desktop\Eliftforlife youtube\3 Lemon Index\data\repair_est\est'
DIR = os.path.join(HERE, 'data', 'maint')
JOBS = {   # job -> [plain name, repair_est slug for the cost or None]
    'spark-plugs': ['Spark plugs', 'spark-plugs'],
    'timing-belt': ['Timing belt', 'timing-belt'],
    'water-pump': ['Water pump', 'water-pump'],
    'coolant': ['Coolant change', None],
    'transmission-fluid': ['Transmission fluid', None],
    'brake-fluid': ['Brake fluid', None],
    'differential-fluid': ['Differential fluid', None],
    'transfer-case-fluid': ['Transfer case fluid', None],
    'valve-clearance': ['Valve clearance check', None],
    'drive-belt': ['Drive belt', None],
}
KINDS = {'manual', 'maintenance_guide', 'manufacturer_schedule', 'tsb', 'warranty_extension', 'recall'}
INTERVAL_KINDS = {'manual', 'maintenance_guide', 'manufacturer_schedule'}     # an interval needs one of these


def skeleton(model):
    gens = {}
    for fn in sorted(os.listdir(EST)):
        if not re.fullmatch(re.escape(model) + r'-g\d+\.json', fn): continue
        d = json.load(open(os.path.join(EST, fn), encoding='utf-8'))
        gens[d['id']] = {'years': d['years'], 'engines': [{k: e.get(k) for k in ('key', 'label', 'fuel', 'years', 'cam_drive')} for e in d.get('engines', [])],
                         'transmissions': d.get('transmissions', [])}
    hints = {}
    p = os.path.join(HERE, 'data', 'guides4', f'{model}.json')
    if os.path.exists(p):
        g4 = json.load(open(p, encoding='utf-8'))
        for g in g4.get('gens', []):
            m = g.get('maintenance') or {}
            used = {s for it in (m.get('items') or []) + (m.get('big_jobs') or []) + (m.get('cam_drive') or []) for s in it.get('src', [])} | set(m.get('minder_src') or [])
            hints[g['gen']] = {'years': g['years'], 'minder': m.get('minder'), 'items': m.get('items'), 'big_jobs': m.get('big_jobs'), 'cam_drive': m.get('cam_drive'),
                               'sources': {k: v for k, v in (g.get('sources') or {}).items() if k in used}}
    os.makedirs(os.path.join(DIR, '_skel'), exist_ok=True)
    out = {'model': model, 'gens': gens, 'guides4_hints': hints}
    json.dump(out, open(os.path.join(DIR, '_skel', f'{model}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return len(gens)


def check(path):
    bad = []
    try: d = json.load(open(path, encoding='utf-8'))
    except Exception as e: return [f'not JSON: {e}']
    model = os.path.basename(path)[:-5]
    if d.get('model') != model: bad.append('model id does not match the file name')
    for gid, g in (d.get('gens') or {}).items():
        est = os.path.join(EST, gid + '.json')
        if not os.path.exists(est): bad.append(f'{gid}: no repair-estimate generation with this id'); continue
        E = json.load(open(est, encoding='utf-8')); keys = {e['key'] for e in E.get('engines', [])}
        y0, y1 = g.get('years') or [None, None]
        if [y0, y1] != E['years']: bad.append(f'{gid}: years {g.get("years")} != repair_est {E["years"]}')
        S = g.get('sources') or {}
        for sid, s in S.items():
            if not re.fullmatch(r'S\d{1,2}', sid): bad.append(f'{gid}: source id {sid}')
            if s.get('kind') not in KINDS: bad.append(f'{gid} {sid}: kind {s.get("kind")}')
            if not str(s.get('url', '')).startswith('https://') and not str(s.get('url', '')).startswith('http://'): bad.append(f'{gid} {sid}: url')
            if not s.get('title'): bad.append(f'{gid} {sid}: title')
        for it in g.get('items') or []:
            w = f'{gid} {it.get("job")}'
            if it.get('job') not in JOBS: bad.append(f'{w}: unknown job')
            if not it.get('src') or any(x not in S for x in it['src']): bad.append(f'{w}: src missing or not in sources')
            elif not any(S[x]['kind'] in INTERVAL_KINDS for x in it['src']): bad.append(f'{w}: an interval needs a manual / maintenance guide / maker schedule source')
            if any(k not in keys for k in it.get('engines') or []): bad.append(f'{w}: engine key not in {sorted(keys)}')
            ev, fi = it.get('every_mi'), it.get('first_mi')
            if ev is None and fi is None: bad.append(f'{w}: no every_mi or first_mi')
            for v in (ev, fi):
                if v is not None and not (isinstance(v, int) and 5000 <= v <= 250000): bad.append(f'{w}: odd miles {v}')
            yr = it.get('years')
            if yr is not None and not (isinstance(yr, list) and len(yr) == 2 and y0 <= yr[0] <= yr[1] <= y1): bad.append(f'{w}: years {yr}')
            if it.get('note') and len(it['note']) > 160: bad.append(f'{w}: note too long')
        for it in g.get('watch') or []:
            w = f'{gid} watch {it.get("job")}'
            if it.get('job') not in JOBS: bad.append(f'{w}: unknown job')
            if not it.get('src') or any(x not in S for x in it['src']): bad.append(f'{w}: src')
            if any(k not in keys for k in it.get('engines') or []): bad.append(f'{w}: engine key')
            if not it.get('why') or len(it['why']) > 160: bad.append(f'{w}: why')
    return bad


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'skeleton':
        for m in args: print(m, skeleton(m), 'gens')
    elif cmd == 'check':
        files = [os.path.join(DIR, f'{m}.json') for m in args] if args else sorted(os.path.join(DIR, f) for f in os.listdir(DIR) if f.endswith('.json'))
        n = 0
        for f in files:
            b = check(f); n += len(b)
            print(os.path.basename(f), 'OK' if not b else '\n  ' + '\n  '.join(b))
        sys.exit(1 if n else 0)
