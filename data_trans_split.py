# 12-02 (visitor: "the Focus manual had nowhere near the automatic's problems, the page lumps them together"): split a model's transmission
# complaints (the same ones data_trans.py counts) by what the owner's own text says: the automatic (PowerShift / dual clutch / automatic / TCM)
# or the manual (manual transmission, N-speed manual, clutch pedal, stick shift). Most complaints don't say; those stay "not stated".
# "Like driving a stick shift" is how owners describe PowerShift judder, so a stick-shift comparison never counts as a manual.
#   usage: py data_trans_split.py  -> data/trans_split.json {fid: {year: {auto, manual, both, unsaid}}}
import json, os, re, sqlite3, collections, sys
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
DB = r'C:\Users\elift\Desktop\Eliftforlife youtube\3 Lemon Index\data\complaints.db'
MODELS = {'ford-focus': (2000, 2018)}
XL = json.load(open(os.path.join(HERE, 'data', 'extras_local.json'), encoding='utf-8'))
TX = re.compile(r'\b(transmission|trans\b|shift|shifting|shifts|gear|gears|cvt|slipp|downshift|upshift|torque converter|clutch|neutral|lurch|jerk)', re.I)   # data_trans.py
LIKE = re.compile(r'(like|as if|as though|similar to)\b[^.]{0,40}\b(stick|manual)|learn\w* (to drive )?(a )?stick', re.I)
MAN = re.compile(r'\bmanual (transmission|trans\b|tranny|gear ?box)|\b[56][- ]?speed manual|\bclutch pedal|\bstandard transmission|\bstick[- ]?shift (car|vehicle|transmission|model)|\bwith a (manual|stick)\b', re.I)
AUT = re.compile(r'power ?shift|\bdps ?6|automatic|dual[- ]?clutch|double[- ]clutch|\btcm\b|transmission control module|\bauto trans|\bdct\b', re.I)
db = sqlite3.connect(DB); out = {}
for fid, (y0, y1) in MODELS.items():
    names = {(mk, md) for yy in XL.get(fid, {}).values() for mk, md, *_ in yy.get('names', [])}
    res = collections.defaultdict(collections.Counter); seen = set()
    for mk, md, yr, comp, descr, odi in db.execute('select make, model, year, comp, descr, odino from rows where year between ? and ? and comp like ?', (y0, y1, '%POWER TRAIN%')):
        if (mk, md) not in names or odi in seen: continue
        comp = comp or ''; d = descr or ''
        if not ('TRANSMISSION' in comp or ('POWER TRAIN' in comp and TX.search(d))): continue
        seen.add(odi)
        m = bool(MAN.search(d)) and not LIKE.search(d); a = bool(AUT.search(d))
        res[yr]['manual' if m and not a else 'auto' if a and not m else 'both' if m and a else 'unsaid'] += 1
    out[fid] = {str(y): dict(c) for y, c in sorted(res.items())}
    for y, c in sorted(res.items()): print(fid, y, dict(c))
json.dump(out, open(os.path.join(HERE, 'data', 'trans_split.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
