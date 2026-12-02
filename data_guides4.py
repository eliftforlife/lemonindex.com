# 12-01 Accord pilot (Elijah: "do the data and ai stuff for all of it so we can see how hard per car is"): the AI research per GENERATION
# (kind 3: trims, will it fit, maintenance, praise) and the DIY job cards (8 wear parts: video, difficulty, time, risk, tools, parts) go
# into ONE site data file per model: data/guides4/<model>.json, which groups4.py renders. Run:
#   py -X utf8 data_guides4.py "<research folder>" honda-accord "<checklist folder>/costs/honda-accord.json"
# The research folder holds g<N>.json (BUILDER.md template) and diy_g<N>.json (DIY.md template), each checked by one Sonnet reviewer
# (REVIEWER.md) that edits the file in place and adds a "review" block. Ship on pass: a file goes in only with review.score >= 7.
# Nothing is invented here: facts are copied as the reviewed files have them, with their sources. Review notes and "dropped" lists are
# kept (the page counts what we could NOT source in an (i), and the pilot report reads them).
import json, os, re, sys

PASS = 7
JOBS = ('engine-air-filter', 'cabin-air-filter', 'wiper-blades', 'battery', 'brake-pads', 'spark-plugs', 'headlight-bulbs', 'oil-filter')


def _gn(name):
    m = re.fullmatch(r'(?:diy_)?g(\d+)\.json', name)
    return int(m.group(1)) if m else None


def build(src, model, costs=None):
    gens, diy, skipped = [], {}, []
    for name in sorted(os.listdir(src), key=lambda n: (_gn(n) or 0, n)):
        n = _gn(name)
        if n is None: continue
        d = json.load(open(os.path.join(src, name), encoding='utf-8'))
        if d.get('model') not in (model, 'mazda-' + model): continue   # a few research files say mazda-mazda3
        sc = (d.get('review') or {}).get('score') or 0
        if sc < PASS: skipped.append((name, sc)); continue
        if name.startswith('diy_'):
            jobs = {k: d['jobs'][k] for k in JOBS if k in (d.get('jobs') or {})}
            diy[d['gen']] = {'years': d['years'], 'sources': d.get('sources') or {}, 'jobs': jobs, 'dropped': d.get('dropped') or [],
                             'review': {k: d['review'].get(k) for k in ('score', 'checked', 'removed', 'fixed')}}
        else:
            keep = {k: d.get(k) for k in ('gen', 'label', 'years', 'sources', 'trims', 'trim_picks', 'fit', 'maintenance', 'praise', 'dropped')}
            keep['review'] = {k: d['review'].get(k) for k in ('score', 'checked', 'removed', 'fixed')}
            gens.append(keep)
    gens.sort(key=lambda g: -g['years'][0])   # newest generation first, like the site
    out = {'model': model, 'made': '2026-12-01', 'pass': PASS, 'by': 'Claude (Sonnet builder + one Sonnet reviewer per file), web sources only, no paid API',
           'gens': gens, 'diy': diy}
    if costs:   # the checklist's repair fund (costs/<model>.json, AI estimate by mileage x the year's Complaint Score), so both pages show one number
        rf = json.load(open(costs, encoding='utf-8')).get('repair_fund')
        if rf: out['repair_fund'] = {k: rf[k] for k in ('by_miles', 'li_clamp') if k in rf}
    os.makedirs('data/guides4', exist_ok=True)
    p = f'data/guides4/{model}.json'
    json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{p}: {len(gens)} generations, {len(diy)} DIY sets ({sum(len(v["jobs"]) for v in diy.values())} job cards), skipped (score < {PASS}): {skipped or "none"}')


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'honda-accord', sys.argv[3] if len(sys.argv) > 3 else None)
