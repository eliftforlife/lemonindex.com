# 12-05 (Elijah approved building it; mockup first): one "Years to Avoid" page per model at /cars/<model>/years-to-avoid/.
# Why: Search Console (28 days) shows our model pages get ~33K impressions for ~1,060 "<car> years to avoid" / "worst years" / "best years"
# searches at an average position of 31 but only 56 clicks; the model page's title is about reliability in general. This page answers exactly
# that search, answer first: "Avoid: 2003, 2008 · Best: 2011, 2017" as year chips, one plain sentence why, then one row per year, every year's
# bar, our own short on it (when the video ledger has one on YouTube), quick answers, links.
# exec'd by build.py before the car pages (YTA_PICK + the YTA_LINK hook exist while they build); YTA_BUILD() runs after them.
#   The rule is the site's own (build.py, also on the model pages, compare pages and the "Is it reliable?" answer): years to avoid =
#   avoid_years(f) (far above the average car, and above the model's own average when no year beats the average car); best years =
#   good_years(f)[:3] (at or under the average car, fewest first), or the "least bad" year from rec_year(f) when none does; both only with
#   LIST_MIN+ scored years (scored(): 2023+ partial years never count). A partial year is shown as "too new to judge", never avoid or best.
#   A page is built only when a model has at least one avoid year or one best year from those mature years.
#   Numbers: per-year Complaint Score (years*.json `li`), its top problem with the odometer and the owner bill owners wrote in their NHTSA
#   complaints (data/top_fails.json: medians; a bill only for a part, not a symptom, and only from RCQ.MIN_N+ bills), recall counts (extra()).
#   Video: data/yta_videos.json (data_yta_videos.py), lite: a thumbnail until tapped, then youtube-nocookie (g4.js, as on the Accord DIY cards).
# Links (YTA_LINK, page() after the date hash so no page is redated): the model page's "Which years to buy" card + its "I'm buying one" list,
# and each avoid year's page (one line above All years / Compare). Search: find-go.json `yta` (find_index.py) for assets/lookup.js.
import html as _ytah, re as _ytare, json as _ytaj, os as _ytaos

YTA_SLUG = 'years-to-avoid'
YTA_URLS, YTA_IDS = [], set()
YTA_VID = ((_ytaj.load(open('data/yta_videos.json', encoding='utf-8')) if _ytaos.path.exists('data/yta_videos.json') else {}).get('videos') or {})
_YTA_C = {}
YTA_ROWS_OPEN = 6   # rows shown before "Show N more" (a model with many bad years)
_YTA_AND = lambda xs: ', '.join(map(str, xs[:-1])) + (' and ' if len(xs) > 1 else '') + str(xs[-1]) if xs else ''
YTA_U = lambda fid: f'/cars/{fid}/{YTA_SLUG}/'


def YTA_PICK(f):
    """{avoid, best, kind ('good' | 'least'), partial, scored} from the site's own year rules, or None (no page for this model)"""
    if f['id'] in _YTA_C: return _YTA_C[f['id']]
    out = None
    if f['id'] not in globals().get('FS_IDS', ()) and len(scored(f)) >= LIST_MIN:
        sc = [v for v in scored(f) if not v.get('early')]
        if len(sc) >= LIST_MIN:
            avoid = [v for v in avoid_years(f) if not v.get('early')]
            good = [v for v in good_years(f) if not v.get('early')][:3]
            best, kind = good, 'good'
            if not good:
                r, k = rec_year(f)
                best, kind = ([r] if r and not r.get('early') and r not in avoid else []), 'least'
            if avoid or (best and kind == 'good'):
                out = dict(avoid=avoid, best=best, kind=kind, scored=sc, partial=[v for v in f['years'] if v.get('early') and v.get('ok')])
    _YTA_C[f['id']] = out
    return out


def _yta_top(fid, y):
    """the specific part owners name most for this model year (data/top_fails.json), as the year page's "What breaks most" picks it"""
    d = (TOPF.get(fid) or {}).get(str(y))
    if not d or not d.get('top'): return None
    tops = d['top']
    if {t['t'] for t in tops} & {'A/C compressor', 'A/C condenser'}: tops = [t for t in tops if t['t'] != 'A/C blowing warm air']
    return tops[0] if tops else None


def _yta_part(v):
    """'mostly brakes' / 'brakes most often' from the year's NHTSA complaint areas ('' when none)"""
    if not v.get('parts'): return ''
    p, k = v['parts'][0]
    return f'mostly {NICE(p)}' if k >= 50 else f'most often about {NICE(p)}'


def _yta_row(f, v, cls):
    fid, y = f['id'], v['y']; x = extra(fid, y); t = _yta_top(fid, y)
    head = plain(v['li']); head = head[:1].upper() + head[1:]
    # line 1: the complaint area (first 3 years, the same share the why-sentence uses) + recalls; line 2: the specific problem owners name
    # most (all their complaints), with its odometer and bill. Two different measures, so two labelled lines (the 2008 Accord: 57% brakes,
    # but the single problem named most is dim headlights, at about 500 miles).
    l1 = []
    if v.get('parts'):
        p, k = v['parts'][0]; l1.append(f'<b>{k}%</b> of complaints about {E(NICE(p))}')
    if 'recalls' in x:
        n = len(x['recalls']); l1.append('no recalls' if not n else f'{n} recall{"" if n == 1 else "s"}')
    bits = [' · '.join(l1)] if l1 else []
    if t:
        b = f'Problem named most: <b>{E(t["t"])}</b>'
        mi = t.get('mi'); c = t.get('cost')
        if mi and mi[3] >= RCQ.MIN_N: b += f', at about {_mi_r(mi[1])} miles'
        if c and c[3] >= RCQ.MIN_N and t['t'] not in TOPF_SYMPTOM: b += f', owners paid about <b class="yta-m">{RCQ._r(c[1])}</b>'
        bits.append(b)
    if bits: bits[0] = bits[0][:1].upper() + bits[0][1:] if not bits[0].startswith('<') else bits[0]
    sub = ''.join(f'<small>{b_}</small>' for b_ in bits)
    return (f'<a class="yta-r {cls}" href="{CARU(f, y)}"><b class="yta-y">{y}</b><span class="yta-t"><b>{E(head)}</b>{sub}</span>'
            f'<i class="yta-go" aria-hidden="true">›</i></a>')


def _yta_rows(f, vs, cls):
    rows = [_yta_row(f, v, cls) for v in vs]
    out = '<div class="yta-rs">' + ''.join(rows[:YTA_ROWS_OPEN]) + '</div>'
    if len(rows) > YTA_ROWS_OPEN:
        out += f'<details class="yta-more"><summary>Show {len(rows) - YTA_ROWS_OPEN} more</summary><div class="yta-rs">{"".join(rows[YTA_ROWS_OPEN:])}</div></details>'
    return out


def _yta_span(ys):
    ys = sorted(ys)
    return f'{ys[0]}–{ys[-1]}' if len(ys) > 1 and ys[-1] - ys[0] == len(ys) - 1 else _YTA_AND(ys)


def _yta_chips(f, vs, cls):
    return ''.join(f'<a class="yta-c {cls}" href="{CARU(f, v["y"])}">{v["y"]}</a>' for v in sorted(vs, key=lambda v: v['y']))


def _yta_bars(f):
    """the model page's every-year chart (build.py _ybars, the Complaint Score bars only), its legend moved into a tap-to-open line"""
    b = _ybars(f, None, yt=False)
    leg = _CPL_LEG.search(b); b = b.replace(leg.group(0), '', 1) if leg else b
    notes = (leg.group(0) if leg else '') + ('<p class="yc-cap">Scores before 2010 are rough: fewer owners filed complaints back then.</p>' if f['years'][0]['y'] < 2010 else '')
    return b + (f'<details class="yta-i"><summary>How to read this</summary><div>{notes}<p class="yc-cap">{WHAT_LI} <a href="/method/">How it works</a></p></div></details>')


def _yta_video(f, snm):
    v = YTA_VID.get(f['id'])
    if not v or not _ytare.fullmatch(r'[\w-]{11}', v.get('yt') or ''): return '', None
    i = v['yt']; t = v.get('title') or f'{snm} Years to Avoid'
    secs = v.get('secs')
    html_ = (f'<section class="yta-s yta-v" id="video"><h2>Our short on it.</h2>{globals().get("_G4_CSS", "")}{globals().get("_G4_JS", "")}'
             f'<button type="button" class="g4-vid" data-yt="{E(i)}" aria-label="Play: {E(t)}"><img src="https://i.ytimg.com/vi/{E(i)}/hqdefault.jpg" alt="" loading="lazy" decoding="async" width="480" height="360">'
             f'<span class="g4-play" aria-hidden="true"></span>{f"<em>{secs // 60}:{secs % 60:02d}</em>" if secs else ""}</button>'
             f'<p class="yc-cap">{E(t)} · <a href="https://www.youtube.com/shorts/{E(i)}" rel="noopener">Watch on YouTube</a></p></section>')
    ld = {"@context": "https://schema.org", "@type": "VideoObject", "name": t, "description": f'{t}: every {snm} model year by owner complaints per car sold, from The Lemon Index.',
          "thumbnailUrl": [f'https://i.ytimg.com/vi/{i}/hqdefault.jpg'], "uploadDate": v.get('day'), "embedUrl": f'https://www.youtube-nocookie.com/embed/{i}',
          "url": f'https://www.youtube.com/shorts/{i}', "publisher": {"@type": "Organization", "name": "The Lemon Index", "url": BASE + '/'}}
    if secs: ld["duration"] = f'PT{secs // 60}M{secs % 60}S'
    return html_, ld


YTA_CSS = ('<style>'
           '#yta .cpl-a{text-decoration:none}#yta .sb-top{padding-bottom:0}#yta .sb-top h1{font-size:clamp(34px,9.5vw,54px)}'
           '.yta-a{max-width:680px;margin:18px auto 0;padding:16px 16px 14px;border-radius:20px;background:#f5f5f7}'
           '.yta-l{display:grid;grid-template-columns:4.6em minmax(0,1fr);align-items:center;gap:10px;margin:0}.yta-l+.yta-l{margin-top:10px}'
           '.yta-k{font-size:15px;font-weight:700;color:#1d1d1f}.yta-cs{display:flex;flex-wrap:wrap;gap:8px;min-width:0}'
           '.yta-c{display:inline-block;min-width:3.4em;padding:8px 12px;border-radius:12px;font-size:21px;line-height:1.1;font-weight:800;letter-spacing:-.01em;'
           'text-align:center;text-decoration:none;font-variant-numeric:tabular-nums;background:#fff;color:#1d1d1f;box-shadow:inset 0 0 0 1.5px #d2d2d7}'
           '.yta-c.bad{color:#c4111a;box-shadow:inset 0 0 0 1.5px #f2b8bb;background:#fff5f5}.yta-c.good{color:#14763d;box-shadow:inset 0 0 0 1.5px #a9dcbc;background:#f3fbf6}'
           '.yta-c:hover{filter:brightness(.97)}.yta-none{font-size:17px;font-weight:600;color:#1d1d1f}'
           '.yta-w{margin:14px 0 0;font-size:17px;line-height:1.45;color:#1d1d1f}'
           '.yta-pt{margin:10px 0 0;font-size:14px;color:#6e6e73}.yta-pt summary{cursor:pointer;list-style:none;display:inline-flex;align-items:center;gap:6px}'
           '.yta-pt summary::-webkit-details-marker{display:none}.yta-pt summary::after{content:"i";display:inline-grid;place-items:center;width:17px;height:17px;border-radius:50%;'
           'border:1.5px solid #aeaeb2;font:700 11px/1 Georgia,serif;color:#6e6e73}.yta-pt p{margin:6px 0 0;line-height:1.45}'
           '.yta-s{max-width:680px;margin:40px auto 0}.yta-s>h2{font-size:clamp(24px,6.6vw,30px);letter-spacing:-.02em;margin:0 0 12px;text-align:left}'
           '.yta-s>h2 .h2s{display:block;margin-top:4px;font-size:15px;font-weight:500;letter-spacing:0;color:#6e6e73}'
           '.yta-rs{border-radius:18px;background:#f5f5f7;overflow:hidden}'
           '.yta-r{display:grid;grid-template-columns:3.3em minmax(0,1fr) 14px;align-items:start;gap:12px;padding:14px 16px;color:#1d1d1f;text-decoration:none}'
           '.yta-r+.yta-r{border-top:1px solid #e5e5ea}.yta-r:hover{background:#efeff2}'
           '.yta-y{font-size:21px;font-weight:800;line-height:1.15;font-variant-numeric:tabular-nums}.yta-r.bad .yta-y{color:#c4111a}.yta-r.good .yta-y{color:#14763d}'
           '.yta-t{display:flex;flex-direction:column;gap:3px;min-width:0}.yta-t>b{font-size:16px;line-height:1.3}'
           '.yta-t small{font-size:14px;line-height:1.4;color:#6e6e73}.yta-t small b{color:#1d1d1f;font-weight:600}.yta-t small b.yta-m{font-weight:800}'
           '.yta-go{font-style:normal;font-size:22px;line-height:1;color:#aeaeb2;margin-top:2px}'
           '.yta-more{margin-top:8px}.yta-more>summary{cursor:pointer;padding:10px 4px;font-weight:600;color:#06c}'
           '.yta-e{font-size:16px;color:#3a3a3c;margin:0}'
           '.yta-i{margin-top:10px}.yta-i>summary{cursor:pointer;font-size:14px;font-weight:600;color:#6e6e73}.yta-i>div{margin-top:6px}'
           '.yta-s .bars{margin-top:0}'
           '.yta-v .g4-vid{aspect-ratio:9/16;max-width:300px;margin:0 auto 8px}.yta-v .yc-cap{text-align:center}'
           '.yta-q .qa{max-width:none}.yta-go2{max-width:680px;margin:40px auto 0}.yta-go2 .lck{margin-top:12px}'
           '</style>')


def YTA_BUILD():
    """the pages (after the car pages; page() skips any page outside --only in a quick build)"""
    for f in YEARS:
        P = YTA_PICK(f)
        if not P: continue
        fid = f['id']; snm = SNM(f); qn = QN(f); u = YTA_U(fid)
        avoid, best, kind, part = P['avoid'], P['best'], P['kind'], P['partial']
        good = kind == 'good'
        # 1. the answer, on the first phone screen
        a_line = (f'<p class="yta-l"><span class="yta-k">Avoid</span><span class="yta-cs">{_yta_chips(f, avoid, "bad")}</span></p>' if avoid else
                  '<p class="yta-l"><span class="yta-k">Avoid</span><span class="yta-none">None stands out</span></p>')
        b_line = (f'<p class="yta-l"><span class="yta-k">{"Best" if good else "Fewest"}</span><span class="yta-cs">{_yta_chips(f, best, "good" if good else "")}</span></p>' if best else '')
        w = avoid[0] if avoid else None
        why = ''
        if w:
            pt = _yta_part(w)
            why = f'{w["y"]} drew {plain(w["li"])}' + (f', {pt}' if pt else '') + '.'
        else:
            why = f'No {E(snm)} year drew much more than the average car&#39;s complaints.'
        if best and good: why += f' {best[0]["y"]} drew {plain(best[0]["li"])}.'
        elif best: why += f' No year beat the average car; {best[0]["y"]} drew the fewest.'
        pspan = _yta_span([v['y'] for v in part]) if part else ''
        pnote = (f'<details class="yta-pt"><summary>{pspan}: too new to judge</summary><p>{"These model years have" if len(part) > 1 else "This model year has"} '
                 f'not finished {"their" if len(part) > 1 else "its"} first 3 years of owner complaints, so {"their" if len(part) > 1 else "its"} score is partial. '
                 f'We never call a partial year one to avoid or one of the best.</p></details>') if part else ''
        ans = f'<div class="yta-a">{a_line}{b_line}<p class="yta-w">{why}</p>{pnote}</div>'
        # 2. one row per year
        sec_a = (f'<section class="yta-s" id="avoid"><h2>The years to avoid.<span class="h2s">Most owner complaints per car sold, worst first.</span></h2>{_yta_rows(f, avoid, "bad")}</section>' if avoid else
                 f'<section class="yta-s" id="avoid"><h2>The years to avoid.</h2><p class="yta-e">None. The {E(snm)} year with the most complaints, '
                 f'<a href="{CARU(f, worst_year(f)["y"])}">{worst_year(f)["y"]}</a>, drew {plain(worst_year(f)["li"])}.</p></section>')
        sec_b = (f'<section class="yta-s" id="best"><h2>{"The best years." if good else "The year with the fewest complaints."}'
                 f'<span class="h2s">{"Fewest owner complaints per car sold." if good else "No " + E(snm) + " year beat the average car."}</span></h2>{_yta_rows(f, best, "good" if good else "")}</section>') if best else ''
        sec_y = f'<section class="yta-s" id="years"><h2>Every year.<span class="h2s">Complaint Score: 100 is the average car, lower is better.</span></h2>{_yta_bars(f)}</section>'
        vid, vld = _yta_video(f, snm)
        # 3. quick answers (the FAQPage JSON-LD carries the same words)
        ay = [v['y'] for v in sorted(avoid, key=lambda v: v['y'])]
        cut_txt = ('above both the average car and the ' + snm + '&#39;s own average') if not good_years(f) else 'well above the average car'
        if avoid:
            a1 = (f'{_YTA_AND(ay)}. {"They" if len(ay) > 1 else "It"} drew the most owner complaints per car sold, {cut_txt}. The worst, {w["y"]}, drew {plain(w["li"])}'
                  + (f', {_yta_part(w)}' if _yta_part(w) else '') + '.')
        else:
            a1 = f'None stands out: no {snm} year drew much more than the average car&#39;s owner complaints per car sold. The most was {worst_year(f)["y"]}: {plain(worst_year(f)["li"])}.'
        if part: a1 += f' {pspan} {"are" if len(part) > 1 else "is"} too new to judge.'
        qa = [(f'What years of the {snm} should I avoid?', a1)]
        if best:
            bo = [v['y'] for v in best[1:]]
            qa.append((f'What is the best year of the {snm}?',
                       (f'{best[0]["y"]}: it drew {plain(best[0]["li"])}, the fewest per car sold.' + (f' Other good years: {_YTA_AND(bo)}.' if bo else '')) if good else
                       f'No {snm} year beat the average car. {best[0]["y"]} drew the fewest complaints: {plain(best[0]["li"])}.'))
        if part:
            qa.append((f'{"Are" if len(part) > 1 else "Is"} the {pspan} {snm} reliable?',
                       f'Too new to judge. {"They have" if len(part) > 1 else "It has"} not finished the first 3 years of owner complaints. So far: '
                       + '; '.join(f'{v["y"]} drew {plain(v["li"])}' for v in part) + '.'))
        sec_q = '<section class="yta-s yta-q yqa"><h2>Quick answers.</h2>' + qa_fold(''.join(f'<h3>{E(q)}</h3><p>{a}</p>' for q, a in qa)) + '</section>'
        # 4. where next
        links = ('<nav class="yta-go2 cpl-grp cpl-ins" aria-label="More">'
                 + ''.join(f'<div class="cpl">{V5_GO(i_, t_, h_)}</div>' for i_, t_, h_ in (
                     ('chart', f'Every {E(snm)} year, in full', CARU(f)), ('warning', 'The worst model years of any car', '/rankings/worst-years/')))
                 + '</nav>' + f'<div class="yta-go2">{globals().get("LCK_HTML", "")}</div>')
        body = (f'{SB_CSS}{YTA_CSS}<div class="advp tbl pfp sbp" id="yta"><section class="sb-top"><a class="sb-back" href="{CARU(f)}">{_SB_BACK}<span>{E(f["name"])}</span></a>'
                f'<h1>{E(snm)} years to avoid</h1></section>{ans}<div class="pf sb-body">{sec_a}{sec_b}{sec_y}{vid}{sec_q}{links}</div></div>')
        bw = _YTA_AND([str(v['y']) for v in sorted(best, key=lambda v: v['y'])])
        desc = ((f'{qn} years to avoid: {_YTA_AND(ay)}, the most owner complaints per car sold.' if avoid else f'No {qn} year stands out as one to avoid.')
                + (f' Best years: {bw}.' if best and good else f' Fewest complaints: {bw}.' if best else ''))
        ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": f'{qn} years to avoid and the best years', "url": BASE + u},
              faq_ld([(q, '', _ytah.unescape(_ytare.sub('<[^>]+>', '', a))) for q, a in qa])] + ([vld] if vld else [])
        page(u, f'{qn} Years to Avoid (and the Best Years)', desc, body, ld=ld, kind='article',
             img=(YSL.ai_src(fid, w['y']) if w else None) or (mphoto(fid) or {}).get('src'))
        YTA_URLS.append(u); YTA_IDS.add(fid)
    print(f'years-to-avoid pages: {len(YTA_URLS)} of {len(YEARS)} models | with our video: {sum(1 for i in YTA_IDS if i in YTA_VID)}')


def YTA_CSP(path):
    """frame-src for the tap-to-play short (youtube-nocookie), only on a years-to-avoid page that shows one"""
    m = _ytare.fullmatch(r'/cars/(.+)/' + YTA_SLUG + '/', path)
    return ' https://www.youtube-nocookie.com' if m and m.group(1) in YTA_VID and m.group(1) in FY and YTA_PICK(FY[m.group(1)]) else ''


_YTA_MODEL = _ytare.compile(r'/cars/(.+?)/')
_YTA_YEAR = _ytare.compile(r'/cars/(.+?)/(\d{4})/')
YTA_LINKED = {'model': 0, 'buy': 0, 'year': 0}


def YTA_LINK(path, doc):
    """page(), after the date hash: links to the new page from the model page and from each avoid year's page"""
    m = _YTA_YEAR.fullmatch(path)
    if m and m.group(1) in FY:
        P = YTA_PICK(FY[m.group(1)])
        if not P or int(m.group(2)) not in {v['y'] for v in P['avoid']} or 'class="yta-yl"' in doc: return doc
        k = doc.find('<p class="yux-btns">')
        if k < 0: return doc
        nm = _ytah.escape(SNM(FY[m.group(1)]))
        YTA_LINKED['year'] += 1
        return (doc[:k] + '<p class="yta-yl" style="margin:16px auto 0;text-align:center;font-size:15px;font-weight:600">'
                f'<a href="{YTA_U(m.group(1))}" style="color:#c4111a">One of the {nm} years to avoid ›</a></p>' + doc[k:])
    m = _YTA_MODEL.fullmatch(path)
    if not m or m.group(1) not in FY: return doc
    P = YTA_PICK(FY[m.group(1)])
    if not P or YTA_U(m.group(1)) in doc: return doc
    fid = m.group(1); href = YTA_U(fid)
    # (a) the "Which years to buy" card: a button under its fewest / most columns
    i = doc.find('id="p-years"')
    j = doc.find('<section class="bw3">', i) if i >= 0 else -1
    if j < 0 and i >= 0: j = doc.find('<section class="bw2">', i)
    e = doc.find('</section>', j) if j >= 0 else -1
    if e >= 0:
        doc = doc[:e + 10] + f'<div class="mhb-bt yta-mb"><a href="{href}">Years to avoid and the best years</a></div>' + doc[e + 10:]
        YTA_LINKED['model'] += 1
    # (b) the "I'm buying one" list (mr1201.py): a row right after "Which years to buy"
    k = doc.find('data-mr="buy:years"')
    k = doc.find('</a>', k) if k >= 0 else -1
    if k >= 0:
        av = sorted(P['avoid'], key=lambda v: -v['li']); ay = sorted(str(v['y']) for v in (av if len(av) <= 4 else av[:3]))   # all of them, or the worst 3 + "N more" (never a silently short list)
        sub = ' · '.join(x for x in ((f'Avoid {", ".join(ay)}' + (f' +{len(av) - 3} more' if len(av) > 4 else '') if ay else 'None to avoid'), (f'best {P["best"][0]["y"]}' if P['best'] and P['kind'] == 'good' else '')) if x)
        doc = doc[:k + 4] + f'<a class="mr-sc" href="{href}" data-mr="buy:avoid"><span><b>Years to avoid</b><small>{sub}</small></span><i aria-hidden="true">›</i></a>' + doc[k + 4:]
        YTA_LINKED['buy'] += 1
    return doc
