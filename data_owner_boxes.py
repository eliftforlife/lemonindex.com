# 12-03 "What owners say" boxes (Elijah's YouTube owner-comment pipeline, `3 Lemon Index/yt owner comments/owner_boxes.py`):
# copies the per-year counts + the two word-for-word quotes out of data/yt_comments/boxes/<key>/summary.json into data/owner_boxes.json,
# keyed by the site's model id. No usernames and no comment text beyond the two checked quotes per year ever reach the repo.
# YouTube policy: stored comment text must be refreshed or deleted within 30 days, so re-run this after every monthly pull (the "pulled" date
# says when). A year whose quotes failed the word-for-word check keeps its numbers and loses its quotes.
#   py data_owner_boxes.py [<boxes dir>]
import json, os, re, sys, datetime

SRC = sys.argv[1] if len(sys.argv) > 1 else 'C:/Users/elift/Desktop/Eliftforlife youtube/3 Lemon Index/data/yt_comments/boxes'
OUT = 'data/owner_boxes.json'
KEY2FID = {'civic': 'honda-civic', 'accord': 'honda-accord', 'crv': 'honda-cr-v', 'corolla': 'toyota-corolla', 'rav4': 'toyota-rav4',
           'camry': 'toyota-camry', 'mazda3': 'mazda3', 'mazda6': 'mazda6', 'lexus-es': 'lexus-es', 'lexus-is': 'lexus-is', 'bmw-3': 'bmw-3-series'}
KEEP = ('owners', 'verdicts', 'happy', 'mixed', 'unhappy', 'tier', 'happy_pct', 'mixed_pct', 'unhappy_pct', 'miles_n', 'miles_median', 'miles_200k')


def quotes(box):
    qs = []
    for q in re.findall(r'^> (.+)$', box or '', re.M):
        q = q.strip()
        if len(q) >= 2 and q[0] in '"“' and q[-1] in '"”': q = q[1:-1].strip()
        if q: qs.append(q)
    return qs[:2]


def main():
    out = {}
    for key in sorted(os.listdir(SRC)):
        p = os.path.join(SRC, key, 'summary.json')
        if not os.path.isfile(p): continue
        fid = KEY2FID.get(key, key)
        if not os.path.isdir(os.path.join('docs', 'cars', fid)): print('no model page for', key, '->', fid); continue
        lp = os.path.join(SRC, key, 'labels.json')   # the highest mileage an owner states (Haiku's own reading of each comment, 'mi'; same 1,000-900,000 range as owner_boxes.py)
        lab = json.load(open(lp, encoding='utf-8')) if os.path.isfile(lp) else {}
        d = json.load(open(p, encoding='utf-8')); pulled = datetime.date.fromtimestamp(os.path.getmtime(p)).isoformat()
        years = {}
        for y, v in sorted(d.items()):
            if not y.isdigit() or not v.get('verdicts'): continue
            r = {k: v[k] for k in KEEP if v.get(k) is not None}
            mis = [int(o['mi']) for o in lab.get(y, []) if o.get('own') == 'y' and isinstance(o.get('mi'), (int, float)) and 1000 <= o['mi'] <= 900000]
            if mis: r['miles_max'] = max(mis)
            r['problems'] = [[k, n] for k, n in v.get('problems_people', [])[:5]]
            r['praise'] = [[k, n] for k, n in v.get('praise_people', [])[:5]]
            if str(v.get('quote_check', '')).startswith('ok'): r['quotes'] = quotes(v.get('box'))
            years[y] = r
        if years: out[fid] = {'pulled': pulled, 'years': years}
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    print(OUT, len(out), 'models,', sum(len(m['years']) for m in out.values()), 'years')


if __name__ == '__main__': main()
