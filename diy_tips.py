# 12-02 DIY owner tips (Elijah: "have you done this job on your car? give other people tips", so over time owners help each other avoid
# the same mistakes). exec'd by build.py right after groups4.py (needs G4_DIY, _G4_YEAR, FY, SNM, QM, _jl and opinions.py's _OP_TS).
# DIYT_HOOK(path, doc) runs in page() after G4_HOOK: inside every DIY job card on a year page, under the eBay parts button, it adds
#   - v2 (Elijah: the first look was "a wall of text"): from 3 owners, 4 stat tiles (owners, how hard, most took, would again); the newest
#     tip as one light card (2 lines, tap to open) under a tiny "Owner tips, not instructions" line; the rest behind a "More tips" row
#   - always: a full-width "Done this on your <car>? Share a tip" row that opens a tap form (how hard 1-5, how long, again yes/no, one
#     optional line of text, max 280). assets/diy_tips.js posts it to the lemon-survey Worker (POST /diy; rules, limits and AI review live
#     there, worker/diy_lib.js). No tips yet = only the row (no empty box).
# Tips are stored per model + generation + job, so every year page of a generation shows the same tips. The page never reads D1: full builds
# refresh data/diy_owner.json from the Worker's GET /diy_all (build key, counts already folded), quick builds reuse that file.
# DIY_OWNER_FILE=<file> builds from another file instead (local screenshots with seeded sample tips: node worker/test_diy.mjs --write <file>).
# The card data (data/guides4/*.json) and groups4.py are not touched.
import html as _dth, json as _dtj, os as _dto, re as _dtr, urllib.request as _dtu

DIYT_ON = True
DIYT_V = '3'
_DT_F = _dto.environ.get('DIY_OWNER_FILE') or 'data/diy_owner.json'
if not QM.ON and not _dto.environ.get('DIY_OWNER_FILE'):
    try:
        _dtk = open(_dto.path.join(_dto.path.expanduser('~'), '.lemon_build_key'), encoding='utf-8').read().strip()
        with _dtu.urlopen(_dtu.Request('https://lemon-survey.elift08.workers.dev/diy_all', headers={'User-Agent': 'lemonindex-build', 'X-Build-Key': _dtk}), timeout=20) as _r:
            _dtd = _dtj.loads(_r.read().decode('utf-8'))
        if isinstance(_dtd, dict): _dtj.dump(_dtd, open(_DT_F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    except Exception as _ex: print('diy tips: Worker not reached, using the saved file:', type(_ex).__name__)
DIYT = _jl(_DT_F) or {}
_DT_CSS = f'<link rel="stylesheet" href="/assets/diy_tips.css?v={DIYT_V}">'
_DT_JS = f'<script defer src="/assets/diy_tips.js?v={DIYT_V}"></script>'
_dte = lambda s: _dth.escape(str(s), quote=True)


DIYT_MIN = 3   # v2 (Elijah 12-02): the stat tiles show from 3 owners; below that only the tips and the share row
_DT_TIME = {'u30': '<30 min', '30-60': '30–60 min', '1-2': '1–2 h', '2+': '2 h+'}


def _dt_tip(t):
    """one tip = a light card, 2 lines until tapped (assets/diy_tips.js opens it)"""
    return f'<button class="dt-tip" type="button" aria-expanded="false"><span>{_dte(t["text"])}</span></button>'


def _dt_tiles(a):
    """v2: the summary as 4 small stat tiles (big number, tiny label) instead of a sentence"""
    t = [(a['n'], 'owners did it'), (f'{a["diff"]:g}/5', 'how hard'), (_DT_TIME.get(a.get('top'), ''), 'most took'), (f'{a["again"]}%', 'would again')]
    return '<div class="dt-st">' + ''.join(f'<div><b>{_dte(v)}</b><small>{l}</small></div>' for v, l in t) + '</div>'


def _dt_chips(name, opts):
    return ''.join(f'<label class="dt-c"><input type="radio" name="{name}" value="{v}" required><span>{lab}</span></label>' for v, lab in opts)


def _dt_block(fid, gk, key, y, short):
    a = ((DIYT.get(fid) or {}).get(gk) or {}).get(key) or {}
    uid = f'dt-{key}'
    out = ''
    if (a.get('n') or 0) >= DIYT_MIN: out += _dt_tiles(a)
    tips = a.get('tips') or []
    if tips:   # v2: ONE tip shown (the newest), the rest behind a full-width "More tips" row
        more = (f'<details class="dt-more"><summary><span>More tips ({len(tips) - 1})</span><i aria-hidden="true">›</i></summary>'
                f'<div class="dt-tips">{"".join(_dt_tip(t) for t in tips[1:])}</div></details>') if len(tips) > 1 else ''
        out += f'<p class="dt-lab">Owner tips, not instructions</p><div class="dt-tips">{_dt_tip(tips[0])}</div>{more}'
    form = (f'<form class="dt-f" id="{uid}-f" hidden novalidate>'
            f'<fieldset><legend>How hard was it?</legend><div class="dt-cs dt-5">{_dt_chips("diff", [(i, i) for i in range(1, 6)])}</div>'
            f'<div class="dt-ends" aria-hidden="true"><span>Easy</span><span>Hard</span></div></fieldset>'
            f'<fieldset><legend>How long?</legend><div class="dt-cs dt-4">{_dt_chips("mins", [("u30", "Under 30 min"), ("30-60", "30–60 min"), ("1-2", "1–2 h"), ("2+", "2 h+")])}</div></fieldset>'
            f'<fieldset><legend>Do it yourself again?</legend><div class="dt-cs dt-2">{_dt_chips("again", [("yes", "Yes"), ("no", "No")])}</div></fieldset>'
            f'<label class="dt-tl" for="{uid}-t">One tip or mistake to avoid <small>optional</small></label>'
            f'<textarea id="{uid}-t" name="text" maxlength="280" rows="3" placeholder="What do you wish you knew before you started? No torque numbers, please."></textarea>'
            f'<input class="dt-hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true"><div class="dt-ts"></div>'
            f'<button class="dt-go" type="submit">Share</button>'
            f'<p class="dt-rules">Checked before it shows.</p></form>')
    return (f'<div class="dt" data-fid="{_dte(fid)}" data-gen="{_dte(gk)}" data-job="{_dte(key)}" data-y="{y}" data-ts="{_dte(globals().get("_OP_TS", ""))}">{out}'
            f'<button class="dt-open" type="button" aria-expanded="false" aria-controls="{uid}-f"><span>Done this on your {_dte(short)}? <b>Share a tip</b></span><i aria-hidden="true">›</i></button>'
            f'{form}<p class="dt-msg" hidden aria-live="polite"></p></div>')


_DT_CARD = _dtr.compile(r'(<details class="g4-job" id="diy-([a-z0-9-]+)">.*?<a class="ebp-a g4-ebay"[^>]*>.*?</a>)', _dtr.S)


def DIYT_HOOK(path, doc):
    if not DIYT_ON or 'class="g4-job"' not in doc: return doc
    m = _G4_YEAR.fullmatch(path)
    if not m or m.group(1) not in FY: return doc
    fid, y = m.group(1), int(m.group(2))
    got = G4_DIY(fid, y)
    if not got: return doc
    gk = got[0]; car = SNM(FY[fid]); short = car.split(' ', 1)[1] if ' ' in car else car
    doc2, n = _DT_CARD.subn(lambda mm: mm.group(1) + _dt_block(fid, gk, mm.group(2), y, short), doc)
    return doc2.replace('</head>', _DT_CSS + _DT_JS + '</head>', 1) if n else doc


print('diy tips:', sum(len(j) for g in DIYT.values() for j in g.values()), 'jobs with owner tips on', len(DIYT), 'models')
