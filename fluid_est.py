# 12-02 fluid-service cost estimates for Listing Check v2 (maintenance rows: brake fluid, coolant, transmission, differential, transfer case).
# The maintenance agent keeps the source per generation in "3 Lemon Index/data/repair_est/fluids/<gen id>.json" (kept out of repairs.json:
# AI estimates from a per-brand-tier template, same shape as the repair estimates: labor hours + parts). This compiles them into
# data/fluid_est.json, which listing_v2.py reads (the build never reaches outside the repo). A job marked "na" for a generation is left out.
#   py -X utf8 fluid_est.py [source folder]
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.expanduser('~'), 'Desktop', 'Eliftforlife youtube', '3 Lemon Index', 'data', 'repair_est', 'fluids')
SLUGS = ('brake-fluid', 'coolant-flush', 'transmission-fluid', 'differential-fluid', 'transfer-case-fluid')

if __name__ == '__main__':
    out = {}
    for f in sorted(os.listdir(SRC)):
        if not f.endswith('.json'): continue
        g = json.load(open(os.path.join(SRC, f), encoding='utf-8'))
        rows = {}
        for s in SLUGS:
            r = (g.get('repairs') or {}).get(s) or {}
            h, p = r.get('hours'), r.get('parts')
            if r.get('na') or not (isinstance(h, list) and isinstance(p, list) and len(h) == 2 and len(p) == 2): continue
            if not all(isinstance(x, (int, float)) and 0 <= x <= 5000 for x in h + p) or h[0] > h[1] or p[0] > p[1]: sys.exit(f'bad row {g.get("id")} {s}')
            rows[s] = [h[0], h[1], p[0], p[1]]               # [hours low, hours high, parts low $, parts high $]
        if rows: out[g['id']] = rows
    with open(os.path.join(HERE, 'data', 'fluid_est.json'), 'w', encoding='utf-8') as fh:
        json.dump({'note': 'AI estimates (fluids template), not quotes. Made by fluid_est.py; rows = [hours low, hours high, parts low, parts high].', 'gens': out},
                  fh, ensure_ascii=False, separators=(',', ':'))
    print('gens', len(out), 'rows', sum(len(v) for v in out.values()))
