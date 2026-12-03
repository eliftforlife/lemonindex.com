# 12-03 (Elijah: "Check the five wrong data claims and fix or explain each one on the page"). Viewers said five things were wrong; where our
# numbers were right but easy to misread, the page gets ONE short line under the score with a small (!) icon, and the explanation opens on tap
# (same look as hd_pages.HD_ALERT, class "pinb hda"; never a big box: memory no-big-alert-boxes). Numbers: data/claims.json (data_claims.py,
# the same NHTSA file and 3-year window as the score). Run by build.py with exec(), so E, CARS, _YJ ... are in scope.
#   CLAIM_ALERT(fid, y=None)  model page (y None) or year page: airbag-recall years, cracked windshields, Forester oil use, FJ Cruiser
#   CLAIM_BRAND(b)            /brands/tesla/ (and the study page): Tesla's phantom-braking complaints
#   CLAIM_BRANDS_NOTE()       under a brand ranking: why some brands have no brand score
CLM = json.load(open('data/claims.json', encoding='utf-8')) if os.path.exists('data/claims.json') else {}
_CLM_NM = {}
def _clm_name(fid):
    if not _CLM_NM:
        for _f in _YJ: _CLM_NM[_f['id']] = _f['name']
    return _CLM_NM.get(fid, fid.replace('-', ' ').title())
def _clm_box(short, *paras, link=''):
    return (f'<details class="pinb hda" role="note"><summary><span class="hda-i" aria-hidden="true">!</span><span class="hda-t">{short}</span><span class="hda-m">Why</span></summary>'
            '<div class="hda-b">' + ''.join(f'<p>{p}</p>' for p in paras) + (f'<p class="hda-a">{link}</p>' if link else '') + '</div></details>')
_pct = lambda a, b: round(100 * a / b) if b else 0
def CLAIM_ALERT(fid, y=None):
    out = ''
    nm = _clm_name(fid); snm = nm.split(' ', 1)[1] if ' ' in nm else nm
    # 1) Recall-driven years (Mustang 2013-14, Fit 2013, Passat 2013-14 ...): airbag complaints that mention the recall. Only where it
    #    moves a year above the average car. The score stays as is (a recall is a real defect); the note says what's inside it.
    ra = {int(k): v for k, v in (CLM.get('recall_airbag', {}).get(fid) or {}).items() if v['li'] > 100}
    if ra and (y is None or y in ra):
        ys = [y] if y is not None else sorted(ra, key=lambda k: -ra[k]['li'])
        if y is not None:
            v = ra[y]
            short = f'Mostly the airbag recall: {v["recall"]} of {v["n"]} complaints'
            paras = [f'{v["recall"]} of the {v["n"]} owner complaints behind this score are about the airbags and mention the recall (often the Takata inflator): '
                     'mostly owners asking for the fix or waiting for parts.',
                     f'The recall is a real safety problem, but the fix is free. Without those complaints, the {y} would score about {v["li_without"]} '
                     f'instead of {v["li"]} (100 = average car).']
        else:
            short = (f'{ys[0]}: mostly the airbag recall' if len(ys) == 1 else f'{ys[-1]}–{ys[0]}: mostly the airbag recall' if max(ys) - min(ys) == len(ys) - 1 else f'{", ".join(map(str, sorted(ys)))}: mostly the airbag recall')
            paras = [' '.join(f'{k}: {ra[k]["recall"]} of {ra[k]["n"]} complaints are about the airbags and mention the recall (often the Takata inflator). '
                              f'Without them it would score about {ra[k]["li_without"]}, not {ra[k]["li"]}.' for k in sorted(ys)),
                     'The recall is a real safety problem, but the fix is free. Check any car&#39;s VIN for an open recall.']
        out += _clm_box(short, *paras, link='<a class="btn" href="/recalls/">Check a VIN for recalls</a>')
    # 2) Cracked windshields filed as "visibility" (Subaru: 9 in 10). They still count; the note says what they are.
    ws = CLM.get('windshield', {}).get(fid) or {}
    w = ws.get('model') if y is None else (ws.get('years') or {}).get(str(y))
    if w:
        when = 'first 3 years, model years 2010–2022' if y is None else 'first 3 years'
        out += _clm_box('Mostly cracked windshields, not wipers',
                        f'Of the {w["vis"]:,} complaints about visibility on the {"" if y is None else str(y) + " "}{E(snm)} ({when}), {w["crack"]:,} ({_pct(w["crack"], w["vis"])}%) describe a cracked or chipped '
                        f'windshield, often from a small stone. Only {_pct(w["wiper"], w["vis"])}% mention the wipers.',
                        'Owners file them because a crack blocks the view and the glass is costly to replace, so they still count in the score.')
    # 3) 2011-2015 Subaru Forester: oil use is rarely filed with NHTSA (it isn't a safety complaint), so the score can miss it
    if fid == 'subaru-forester' and y is not None and str(y) in CLM.get('oil', {}):
        o = CLM['oil'][str(y)]
        if o['oil'] >= 5:
            out += _clm_box(f'Burning oil? {o["oil"]} of {o["all"]} complaints mention it',
                            f'Some owners say their {y} Forester uses oil between oil changes. {o["oil"]} of the {o["all"]} complaints filed for the {y} so far mention it, '
                            f'but only {o["oil_win"]} came in the first 3 years, the window the score counts.',
                            'Oil use is rarely filed with NHTSA, so the score can miss it. Check the oil level and ask for oil-change records before you buy.')
    # 4) FJ Cruiser: same V6 as the 4Runner, but its complaints are about FJ-only parts
    if fid == 'toyota-fj-cruiser' and CLM.get('fj') and (y is None or y in (2007, 2008)):
        j = CLM['fj']
        out += _clm_box('Same engine as the 4Runner; the complaints aren&#39;t about it',
                        f'The FJ Cruiser shares its V6 with the 4Runner, but only {j["engine"]} of its {j["n"]} complaints (model years 2007–2008, first 3 years) are about the engine. '
                        f'Most are about parts only the FJ has: the body ({j["body"]}, mostly the inner fenders cracking or bulging), the upright windshield ({j["windshield"]} chipped or cracked) '
                        f'and the brakes ({j["brakes"]}).',
                        'Only 2007 and 2008 are scored: later years sold under 20,000 a year, too few for a score.')
    return out
def CLAIM_BRAND(b):
    t = CLM.get('tesla')
    if b != 'Tesla' or not t: return ''
    return _clm_box('Still last without the phantom-braking complaints',
                    f'Tesla owners filed {t["n"]:,} complaints with NHTSA in their cars&#39; first 3 years (Model S, X, 3 and Y). {t["aeb"]:,} of them ({_pct(t["aeb"], t["n"])}%) are about '
                    f'the car braking on its own (automatic emergency braking, or &ldquo;phantom braking&rdquo;), and {t["aeb_2022"]} of those were filed in 2022.',
                    f'Take every brand&#39;s automatic-braking complaints out and Tesla still ranks last, at {t["li_without_aeb"]} instead of {t["li"]}: about twice the average car.',
                    f'All but {t["n"] - t["voq"]} were filed by owners on NHTSA&#39;s own complaint form, not through Tesla&#39;s app. Tesla doesn&#39;t publish U.S. sales by model, '
                    'so we divide by published estimates. Owner surveys ask other questions (like how happy owners are), so they can rank Tesla differently.',
                    link='<a class="btn" href="/method/">How the score works</a>')
def CLAIM_BRANDS_NOTE():
    return _clm_box('Why some brands aren&#39;t on this list',
                    'A brand gets a score only when we have cited U.S. sales for its main models across model years 2010–2022. Mazda, Volkswagen, Audi, Mercedes-Benz, '
                    'GMC and Dodge are ranked. Volvo, Mini, Infiniti, Genesis, Land Rover, Buick, Cadillac, Lincoln and Rivian aren&#39;t yet, so their models are scored '
                    'one by one on their brand pages instead.', link='<a class="btn" href="/brands/">Every brand</a>')
