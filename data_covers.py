# 12-02 (visitor: "which Lexus IS does the 2012 rating cover? IS 250 / IS 350 / IS F, sedan or convertible?"): for models whose NHTSA
# complaints are filed under several version names, every name and its complaint count per model year (all complaints on file, the same
# make + model-name rule as data_new_models.py / new_plan.json `rx`). The year pages list them (build.py COVERS_NOTE).
#   usage: py data_covers.py  -> data/covers.json {fid: {year: [[NHTSA model name, complaints], ...]}}
import json, os, re, sqlite3, collections, sys
HERE = os.path.dirname(os.path.abspath(__file__))
DB = r'C:\Users\elift\Desktop\Eliftforlife youtube\3 Lemon Index\data\complaints.db'
MODELS = ['lexus-is']
PLAN = json.load(open(os.path.join(HERE, 'data', 'new_plan.json'), encoding='utf-8'))
con = sqlite3.connect(DB); out = {}
for fid in MODELS:
    p = PLAN[fid]; rx = re.compile(p['rx']); makes = p['make'].split('|'); c = collections.defaultdict(collections.Counter)
    for md, y in con.execute(f'SELECT model, year FROM complaints WHERE year BETWEEN 2000 AND 2026 AND make IN ({",".join("?" * len(makes))})', makes):
        if rx.fullmatch(md or ''): c[y][md] += 1
    out[fid] = {str(y): sorted(([k, v] for k, v in c[y].items()), key=lambda kv: (-kv[1], kv[0])) for y in sorted(c)}
json.dump(out, open(os.path.join(HERE, 'data', 'covers.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print({k: len(v) for k, v in out.items()})
