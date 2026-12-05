# missing.json (tools/es_dump_missing.py) -> number-free templates -> batch files for translators.
#   py tools/es_batches.py make missing.json OUTDIR [size]   writes OUTDIR/in_NNN.json {template: count}
#   py tools/es_batches.py merge OUTDIR                      checks OUTDIR/out_NNN.json ({template: spanish}; same {n} placeholders) -> i18n/models/b_NNN.json
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import i18n
ph = lambda s: sorted(re.findall(r'\{\d+\}', s))
if sys.argv[1] == 'make':
    miss = json.load(open(sys.argv[2], encoding='utf-8')); out = sys.argv[3]; size = int(sys.argv[4]) if len(sys.argv) > 4 else 300
    T = {}
    for k, c in miss.items():
        tk, nums = i18n.tpl_key(k)
        if tk in i18n.TPL: continue
        T[tk] = T.get(tk, 0) + c
    items = sorted(T, key=lambda x: -T[x])
    os.makedirs(out, exist_ok=True)
    for i in range(0, len(items), size):
        json.dump({k: T[k] for k in items[i:i + size]}, open(os.path.join(out, f'in_{i // size:03}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(miss), 'strings ->', len(items), 'templates ->', (len(items) + size - 1) // size, 'batches')
else:
    d = sys.argv[2]; ok = bad = 0
    for f in sorted(os.listdir(d)):
        if not f.startswith('out_'): continue
        o = json.load(open(os.path.join(d, f), encoding='utf-8')); good = {}
        for k, v in o.items():
            if isinstance(v, str) and v.strip() and ph(k) == ph(v): good[k] = v.strip(); ok += 1
            else: bad += 1; print('BAD', f, k[:80], '=>', str(v)[:80])
        json.dump(good, open(os.path.join(ROOT, 'i18n', 'models', 'b_' + f[4:]), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('ok', ok, 'bad', bad)
