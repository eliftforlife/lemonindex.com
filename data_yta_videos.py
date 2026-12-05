# 12-05 "Years to Avoid" pages (yta_pages.py): which of OUR posted Lemon Index "<model> Years to Avoid" shorts each model page can show.
#   py -X utf8 data_yta_videos.py            -> data/yta_videos.json
#   py -X utf8 data_yta_videos.py --tsv FILE  (a saved yt-dlp listing "id<TAB>title" instead of reading the channel)
# Source of truth = the video ledger (0 HQ/Autopost/video_ledger.db, table videos): ch 'lemon', status 'posted', angle 'years-to-avoid',
# ONE model in `models` that is a site model name. The ledger's vid_id is our own batch id (e.g. '4', 'LS-153', 'F3-B1-6'), NOT a YouTube id,
# so the YouTube id comes from the @lemonindex channel's PUBLIC uploads (yt-dlp --flat-playlist, no login): the public video whose title is the
# ledger title (case and punctuation ignored); a ledger row that says it reached YouTube (views_by_net has 'youtube') may also match a public
# title that starts with its title. Only public videos are listed, so an embed never points at a private or scheduled one.
# One video per model: the one with the most views in the ledger (all platforms), then the newest.
import json, os, re, sqlite3, subprocess, sys, datetime

LEDGER = r'C:\Users\elift\Desktop\Eliftforlife youtube\0 HQ\Autopost\video_ledger.db'
CHANNEL = 'https://www.youtube.com/@lemonindex/shorts'
OUT = 'data/yta_videos.json'
norm = lambda s: re.sub(r'[^a-z0-9]+', ' ', (s or '').lower()).strip()


def public_uploads(tsv=None):
    """[(youtube id, title)] newest first"""
    if tsv: txt = open(tsv, encoding='utf-8').read()
    else:
        env = dict(os.environ, PYTHONUTF8='1')
        txt = subprocess.run(['yt-dlp', '--no-update', '--flat-playlist', '--print', '%(id)s\t%(title)s', CHANNEL],
                             capture_output=True, text=True, encoding='utf-8', env=env, timeout=600).stdout
    out = []
    for ln in txt.splitlines():
        i, _, t = ln.partition('\t')
        if re.fullmatch(r'[\w-]{11}', i) and t: out.append((i, t))
    return out


def main():
    tsv = sys.argv[sys.argv.index('--tsv') + 1] if '--tsv' in sys.argv else None
    names = {}
    for p in ('data/years.json', 'data/years_new.json'):
        if os.path.exists(p):
            for f in json.load(open(p, encoding='utf-8')): names.setdefault(f['name'], f['id'])
    pub = public_uploads(tsv)
    if not pub: raise SystemExit('no public uploads read: keeping the old ' + OUT)
    by_title = {}
    for i, t in pub: by_title.setdefault(norm(t), (i, t))   # newest first: a title posted twice keeps the newest
    today = datetime.date.today().isoformat()
    c = sqlite3.connect(f'file:{LEDGER}?mode=ro', uri=True)
    rows = c.execute("select vid_id, title, models, day, views, views_by_net from videos where ch='lemon' and status='posted' and angle='years-to-avoid'").fetchall()
    c.close()
    cand = {}
    for vid, title, models, day, views, vbn in rows:
        ms = [m.strip() for m in (models or '').split(',') if m.strip()]
        if len(ms) != 1 or ms[0] not in names or not day or day > today: continue
        hit = by_title.get(norm(title))
        if not hit and 'youtube' in (vbn or ''):
            hit = next(((i, t) for i, t in pub if norm(t).startswith(norm(title) + ' ')), None)
        if not hit: continue
        fid = names[ms[0]]
        cand.setdefault(fid, []).append(dict(yt=hit[0], title=hit[1], day=day, views=views or 0, ledger=vid))
    pick = {fid: max(cs, key=lambda x: (x['views'], x['day'])) for fid, cs in cand.items()}
    # the real YouTube upload date + length (VideoObject uploadDate / duration), one yt-dlp call for every picked video; ledger day if it fails
    if pick and '--no-dates' not in sys.argv:
        env = dict(os.environ, PYTHONUTF8='1')
        r = subprocess.run(['yt-dlp', '--no-update', '--skip-download', '--ignore-errors', '--print', '%(id)s\t%(upload_date)s\t%(duration)s']
                           + ['https://www.youtube.com/shorts/' + v['yt'] for v in pick.values()], capture_output=True, text=True, encoding='utf-8', env=env, timeout=1800)
        meta = {}
        for ln in r.stdout.splitlines():
            x = ln.split('\t')
            if len(x) == 3 and re.fullmatch(r'\d{8}', x[1]): meta[x[0]] = (f'{x[1][:4]}-{x[1][4:6]}-{x[1][6:]}', int(float(x[2])) if re.fullmatch(r'[\d.]+', x[2]) else None)
        for v in pick.values():
            if v['yt'] in meta: v['day'], v['secs'] = meta[v['yt']]
        print('upload dates from YouTube:', len(meta), 'of', len(pick))
    json.dump({'_about': 'data_yta_videos.py: our posted Lemon Index years-to-avoid short per model (video ledger + the public @lemonindex uploads)',
               'date': today, 'videos': {k: {x: v[x] for x in ('yt', 'title', 'day', 'secs') if v.get(x)} for k, v in sorted(pick.items())}},
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(rows)} ledger rows, {len(pub)} public uploads -> {len(pick)} models with a video:', ', '.join(sorted(pick)[:12]))


if __name__ == '__main__': main()
