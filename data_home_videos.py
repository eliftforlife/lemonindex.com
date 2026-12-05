# 12-05 (Elijah: home "From our videos" row): the newest Lemon car videos we posted, so a visitor who just watched one taps straight to
# its model page. Reads the posting ledger (0 HQ/Tools/video_ledger.py keeps it) -> data/home_videos.json [{id, label, day}], newest first.
# Run before a build: py data_home_videos.py   (the build only reads the JSON; no ledger on the build machine = the row keeps the old list)
import json, os, re, sqlite3, sys
DB = os.path.expanduser('~/Desktop/Eliftforlife youtube/0 HQ/Autopost/video_ledger.db')
N = 10
LABEL = {'years-to-avoid': 'Years to avoid'}
ALIAS = {'Chevy': 'Chevrolet', 'VW': 'Volkswagen', 'Mercedes': 'Mercedes-Benz'}
def slug(s): return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
ids = {m['id'] for m in json.load(open('data/years.json', encoding='utf-8'))}
ids |= set(json.load(open('data/extra_models.json', encoding='utf-8')))
names = {slug(m['name']): m['id'] for m in json.load(open('data/years.json', encoding='utf-8'))}
if not os.path.exists(DB): sys.exit(f'no ledger at {DB}; data/home_videos.json left as is')
out, seen = [], set()
for models, angle, day in sqlite3.connect(DB).execute("select models, angle, day from videos where ch='lemon' and status='posted' order by day desc, rowid desc"):
    m = (models or '').split(',')[0].strip()
    for a, b in ALIAS.items(): m = re.sub(rf'^{a}\b', b, m)
    i = names.get(slug(m)) or (slug(m) if slug(m) in ids else None)
    if not i or i in seen or not os.path.exists(f'assets/ai-models/{i}.webp'): continue
    seen.add(i); out.append({'id': i, 'label': LABEL.get(angle, ''), 'day': day})
    if len(out) == N: break
json.dump(out, open('data/home_videos.json', 'w', encoding='utf-8'), indent=1)
print(f'{len(out)} cars:', ', '.join(o['id'] for o in out))
