# 11-12 (Elijah, desktop review of /compare/toyota-camry-vs-honda-civic/): the match-up page, rebuilt around what someone choosing
# between two cars wants to know, in this order:
#   1. who wins and WHY: both cars, "<car> wins because" + up to 3 data-backed reasons as cards (and where the other car is better)
#   2. a clean head-to-head scoreboard (value | label | value, nothing that can clip at any width) + one line on what the index is
#   3. which years of each to buy or avoid (the same picks as the model pages: good_years / avoid_years / rec_year)
#   4. year by year: one row per year, both cars side by side, newest first, "Your years" picker kept (assets/lfa.js reads .yrs .yr[data-a])
#   5. what breaks on each (complaint areas + owners' repair bills), recalls, what YouTube owners say (data/yt_buyer.json), our pick
# The old gray lede ("Toyota Camry or Honda Civic? Here's the Civic vs Camry question ...") stays in the HTML, inside "Where this comes from".
# Run by build.py with exec() (build.py's FY, BYNAME, extra, CARU, rec_year, good_years, avoid_years, worst_year, YTR, RCQ, TOPF ... in scope).
# Every number is from our data files; nothing is typed by hand. Classes: cb-* (assets/cb.css, shared with the /best/ pages).
CB_ASSET = '<link rel="stylesheet" href="/assets/cb.css?v=2">'
CB_JS = '<script src="/assets/cb.js?v=2" defer></script>'   # info popovers, sticky section nav, VIN box
# 11-13 v4 (Elijah: "the small gray text nobody reads"): explainers and sources live behind a small (i) button in each card's corner,
# a popover that opens on tap / click (hover on desktop), Esc closes. The text stays in the HTML, so every source is still on the page.
_CB_N = [0]
_CB_I = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-linecap="round">'
         '<circle cx="12" cy="12" r="9.3" stroke-width="1.6"/><path d="M12 11v5.6" stroke-width="2"/><path d="M12 7.6h.01" stroke-width="2.6"/></svg>')
def cb_info(html_, label='How to read this', text=''):
    _CB_N[0] += 1; i = f'cbi{_CB_N[0]}'
    t = f'<span>{text}</span>' if text else ''
    return (f'<span class="cb-inf"><button type="button" class="cb-ib{" cb-ibt" if text else ""}" aria-label="{E(label)}" aria-expanded="false" aria-controls="{i}">{_CB_I}{t}</button>'
            f'<span class="cb-pop" id="{i}" role="note">{html_}</span></span>')
def cb_h2(id_, title, *corner):
    ida = f' id="{id_}"' if id_ else ''
    return f'<div class="cb-sh2"><h2{ida}>{title}</h2><div class="cb-sha">{"".join(corner)}</div></div>'
YBUY = _load('data/yt_buyer.json')   # 11-12 carousel agent's YouTube generation study (praise / complaints per generation); {} until it lands


def _cb_rec(F, years):
    """distinct NHTSA recall campaigns across these model years, and the systems recalled most: (n, [(system, n)])"""
    seen = {}
    for y in years:
        for r in extra(F['id'], y).get('recalls', []) or []:
            seen.setdefault(r['id'], r)
    sysn = defaultdict(int)
    for r in seen.values():
        p = (r.get('part') or '').split('|')[0].split(':')[0].strip()
        if p: sysn[PART.get(p, p.split(',')[0].lower())] += 1
    return len(seen), sorted(sysn.items(), key=lambda kv: (-kv[1], kv[0]))[:2]


# plain names for NHTSA's complaint areas (PART), and one simple line icon per area for "What breaks"
_CB_PN = {'speed control': 'throttle & cruise control', 'fuel or EV drive system': 'fuel system', 'body structure': 'body', 'service brakes, hydraulic': 'brakes',
          'service brakes, electric': 'brakes', 'automatic emergency braking': 'emergency braking'}
def _cb_pn(n): return _CB_PN.get(n, n)
_CB_IC = [(r'engine|cooling', '<path d="M4 10v6M2 13h2M4 9h3V7h6v2h3l2 3h2v4h-2l-2 3H8l-4-3z"/>'),
          (r'transmission|drivetrain|4x4|axle', '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9 7 7M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>'),
          (r'electric|battery', '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>'),
          (r'emergency braking|lane|stability|collision', '<path d="M12 3 22 21H2z"/><path d="M12 10v5M12 18h.01"/>'),
          (r'brake', '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/>'),
          (r'steering', '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2"/><path d="M3.5 10h6.5M14 10h6.5M12 14v7"/>'),
          (r'suspension|wheel|tire', '<path d="M12 2v3M12 19v3M7 5h10M7 19h10M7 5l10 3.5L7 12l10 3.5L7 19"/>'),
          (r'airbag|seat belt', '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>'),
          (r'throttle|speed', '<path d="M4 18a9 9 0 1 1 16 0"/><path d="M12 14l4-5"/>'),
          (r'fuel', '<path d="M4 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16M3 21h12M6 8h6M14 10h2a2 2 0 0 1 2 2v4a1.5 1.5 0 0 0 3 0V8l-3-3"/>'),
          (r'a/c|heat', '<path d="M12 2v20M3.3 7l17.4 10M20.7 7 3.3 17"/>'),
          (r'wiper|visib', '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>'),
          (r'light', '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9V16h7v-2.1A6 6 0 0 0 12 3z"/>'),
          (r'screen|radio|camera', '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8"/>'),
          (r'door|window|lock|body', '<path d="M4 20V9l6-5h10v16z"/><path d="M15 12h2"/>'),
          (r'exhaust|emission', '<path d="M3 15h9M3 19h13M14 8a3 3 0 1 1 3 3h-3"/>')]
_CB_WR = '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18v3h3l6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z"/>'
def _cb_ico(n, k='cb-ic'):
    d = next((d for rx, d in _CB_IC if re.search(rx, n.lower())), _CB_WR)
    return f'<span class="{k}"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{d}</svg></span>'


def _cb_apart(a, b):
    """two EPA cost ranges that don't overlap (only then is one car's fuel bill clearly lower: trims differ a lot)"""
    return a[1] < b[0] or b[1] < a[0]


def _cb_usd(a):
    return f'${a[0]:,}' if a[0] == a[1] else f'${a[0]:,}–{a[1]:,}'


def _cb_facts(F):
    """newest model year's MPG, crash stars and EPA fuel cost"""
    last = max(v['y'] for v in F['years']); xx = extra(F['id'], last); m, sf = xx.get('mpg'), xx.get('safety') or {}
    st = sf.get('best') if str(sf.get('best') or '').isdigit() else None
    return dict(last=last, mpg=(m['comb'] if m else None), cost=(m.get('cost') if m else None), ev=bool(m and m.get('ev')), st=int(st) if st else None)


_CB_RCA = {'Transmission': 'transmission-replacement', 'Steering': 'steering-rack', 'Airbags': 'airbag-module', 'Brakes': 'brakes', 'Hybrid / EV battery': 'hybrid-battery', 'Engine': 'engine-replacement'}
def _cb_rcp(fid, x):
    """12-01 (model audit: transmission $2,800 here vs $3,000 on the model page): an area that has its own /repair-cost/ page for this model
    shows that page's bills (its name, middle bill and middle half, and a link); other areas keep the complaint bills. -> (name, n, lo, md, hi, odi, url)"""
    s_ = _CB_RCA.get(x[0])
    if s_ and 'RC_LINKS' in globals():
        hit = next((u for u, sl, _ in RC_LINKS(fid) if sl == s_), None)
        vs = [p[5] for p in (RC_BY.get(s_) or {}).get(fid, [])]
        if hit and len(vs) >= RCQ.MIN_N:
            return (RC_Q(s_), len(vs), RCQ._q(vs, .25), statistics.median(vs), RCQ._q(vs, .75), x[5], hit)
    return tuple(x) + ('',)


def _cb_gauge(li):
    """11-19 v5: the model page's Lemon bar, small, under each car: 0-200 so 100 sits in the middle; green < 85, gray 85-115, red > 115"""
    k = 'good' if li < 85 else 'bad' if li > 115 else 'mid'
    return (f'<span class="cb-g cb-g-{k}" style="--p:{min(max(li, 0), 200) / 2:.1f}%" aria-label="Complaint Score {li}, 100 is average">'
            f'<span class="cb-gt" aria-hidden="true"><i class="cb-gg"></i><i class="cb-gm"></i><i class="cb-gr"></i><em></em></span>'
            f'<span class="cb-gn">{li}</span><small>Complaint Score · 100 is average</small></span>')
CB5_CSS = """<style id="cb5-css">
.cb5 .cb-car .cb-flag { display: none; }
.cb5 .cb-g { display: flex; flex-direction: column; align-items: center; width: 100%; max-width: 260px; margin-top: 10px; }
.cb5 .cb-gt { position: relative; display: flex; gap: 2px; width: 100%; height: 10px; margin: 8px 0 0; }
.cb5 .cb-gt i { display: block; height: 100%; }
.cb5 .cb-gg { flex: 0 0 calc(42.5% - 1px); background: #1a8f4c; border-radius: 5px 0 0 5px; }
.cb5 .cb-gm { flex: 0 0 calc(15% - 1px); background: #c9ccd1; }
.cb5 .cb-gr { flex: 1 1 auto; background: #e8141c; border-radius: 0 5px 5px 0; }
.cb5 .cb-gt em { position: absolute; top: -9px; bottom: -9px; left: var(--p); width: 4px; margin-left: -2px; border-radius: 2px; background: #1d1d1f; box-shadow: 0 0 0 2px #fff; }
.cb5 .cb-gt em::before { content: ""; position: absolute; left: 50%; top: -7px; width: 12px; height: 12px; margin-left: -6px; border-radius: 50%; background: #ffd400; border: 3px solid #1d1d1f; box-sizing: border-box; }
.cb5 .cb-gn { margin-top: 14px; font: 800 clamp(34px, 9vw, 48px)/1 var(--sys, Archivo, Inter, sans-serif); letter-spacing: -.03em; font-variant-numeric: tabular-nums; color: #6e6e73; }
.cb5 .cb-g-good .cb-gn { color: #1a8f4c; } .cb5 .cb-g-bad .cb-gn { color: #d0121a; }
.cb5 .cb-g small { margin-top: 4px; font-size: 12px; font-weight: 600; color: #6e6e73; }
.cb5 .cb-vline { margin: 18px auto 0; max-width: 560px; text-align: center; font-size: 17px; line-height: 1.4; color: #1d1d1f; }
.cb5 .cb-hero2 .cb-hf { justify-content: center; margin-top: 10px; }
.cb5 .cb-pills { display: grid; gap: 10px; margin: 26px 0 8px; }
.cb5 .cb-pills .cpl-b > :first-child { margin-top: 0; }
.cb5 .cb-sha2 { display: flex; justify-content: flex-end; gap: 8px; margin: 0 0 8px; }
.cb5 .cb-pills .cb-card h3, .cb5 .cb-pills .cb-bk-car { font-size: 20px; letter-spacing: -.015em; }
.cb5 .cb-duo { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 0 0 14px; }
.cb5 .cb-dc { min-width: 0; padding: 14px 14px 12px; border-radius: 18px; background: #fff; box-shadow: inset 0 0 0 1px #e5e5ea; }
.cb5 .cb-dc h3 { margin: 0; font-size: clamp(18px, 4.8vw, 22px); font-weight: 800; letter-spacing: -.02em; line-height: 1.15; overflow-wrap: anywhere; }
.cb5 .cb-dc b { display: block; margin-top: 8px; font: 800 clamp(30px, 8vw, 40px)/1 var(--sys, Archivo, Inter, sans-serif); letter-spacing: -.03em; font-variant-numeric: tabular-nums; }
.cb5 .cb-dt { display: block; height: 14px; margin-top: 10px; border-radius: 7px; background: #ececf0; overflow: hidden; }
.cb5 .cb-dt i { display: block; width: var(--w); height: 100%; border-radius: 7px; background: #c9ccd1; }
.cb5 .cb-dg b { color: #1a8f4c; } .cb5 .cb-dg .cb-dt i { background: #1a8f4c; }
.cb5 .cb-dr b { color: #d0121a; } .cb5 .cb-dr .cb-dt i { background: #e8141c; }
.cb5 .cb-dc small { display: block; margin-top: 8px; font-size: 13px; line-height: 1.3; color: #6e6e73; }
.cb5 .cb-dx { margin: 8px 0 0; font-size: 13px; line-height: 1.35; color: #3c4043; }
.cb5 .cb-dc .cb-dx b { display: inline; margin: 0; font: inherit; font-weight: 700; letter-spacing: 0; color: #1d1d1f; }
.cb5 .cb-pills summary small { display: block; }
.cb5 .cb-src2 { font-size: 15px; line-height: 1.5; color: #3c4043; } .cb5 .cb-src2 .cmp-lede { color: #3c4043; }
.cb5 .cb-crd2 { font-size: 13px; color: #6e6e73; }
.cb5 .cb-pick { margin: 0; padding: 0; background: none; }
.cb5 .cb-more { margin: 0; }
</style>"""
def cmp_page(a, b):
    A, B = FY[a], FY[b]; ca, cb = BYNAME[A['name']], BYNAME[B['name']]
    ya, yb = {v['y']: v for v in A['years'] if v['ok']}, {v['y']: v for v in B['years'] if v['ok']}
    shared = sorted(set(ya) & set(yb))
    if len(shared) < 2: return None
    full = [y for y in shared if not (ya[y].get('early') or yb[y].get('early'))] or shared   # 2023+ partial years never count toward a winner
    wa = sum(ya[y]['li'] < yb[y]['li'] for y in full); wb = sum(yb[y]['li'] < ya[y]['li'] for y in full)
    _sa, _sb = vs_names(A, B)   # 'Camry', 'Civic' (the way people search)
    title = seo_title([f'{_sa} vs {_sb}: Which Is More Reliable?', f'{_sa} vs {_sb} Reliability by Year', f'{_sa} vs {_sb} Reliability'])   # unchanged (search-titles agent owns it)
    sh_txt = f'{A["name"]} vs {B["name"]}: which has fewer problems? Free comparison from owner complaints:'
    # 11-26 v2: the winner is the car with the higher Lemon Score (lemon_score.py, 0-100, 4 parts); within 2 points = too close to call.
    # Falls back to the Complaint Score only when a car has no Lemon Score.
    lsA, lsB = (LS(A['id']), LS(B['id'])) if 'LS' in globals() else (None, None); use_ls = bool(lsA and lsB)
    if use_ls: close = abs(lsA - lsB) <= 2; aL = lsA >= lsB
    else: close = abs(ca['li'] - cb['li']) <= max(ca['li'], cb['li']) * .08; aL = ca['li'] <= cb['li']   # A leads
    L, T, cL, cT, sL, sT = (A, B, ca, cb, _sa, _sb) if aL else (B, A, cb, ca, _sb, _sa)
    # 12-04 (audit step 5): the verdict follows the "Who wins what" bars. A part counts as won the way the bars mark it (3+ points ahead);
    # when the car with the lower Lemon Score wins the parts that weigh more (Grand Caravan: reliability + cost to own = 65% vs the
    # Town & Country's YouTube + resale = 35%), the headline says it's a split and names what each car wins, and no WINNER flag shows.
    split = None
    if use_ls and not close:
        _pL, _pT = LS_M[L['id']]['parts'], LS_M[T['id']]['parts']
        _won = lambda P, Q: [p_ for p_ in LS_W if p_ in P and p_ in Q and P[p_] - Q[p_] >= 3]
        wonL, wonT = _won(_pL, _pT), _won(_pT, _pL)
        if wonT and sum(LS_W[p_] for p_ in wonT) > sum(LS_W[p_] for p_ in wonL): split = (wonL, wonT)
    fewer = round((1 - cL['li'] / max(cT['li'], 1)) * 100)
    nm = {A['id']: _sa, B['id']: _sb}
    fa, fb = _cb_facts(A), _cb_facts(B)
    ra, rb = _cb_rec(A, shared), _cb_rec(B, shared)
    wA, wB = worst_year(A), worst_year(B)
    bA = rec_year(A)[0] or min(ya.values(), key=lambda v: v['li']); bB = rec_year(B)[0] or min(yb.values(), key=lambda v: v['li'])
    span = f'{full[0]}–{full[-1]}'; rspan = f'{shared[0]}–{shared[-1]}'

    # ---- 1. winner card: both cars, "X wins because" + 3 reasons
    def img(F):
        ph = mphoto(F['id'])
        return pimg(ph, F['name'], 'cb-im').replace(' loading="lazy"', '') if ph else '<span class="cb-im cb-im0"></span>'
    def car(F, c):
        win = (not close) and not split and F is L
        return (f'<a class="cb-car{" cb-win" if win else ""}" href="{CARU(F)}">{img(F)}<b>{E(F["name"])}</b>'
                + (globals().get('LS_CSS', '') + ls_chip(F['id']) if use_ls else _cb_gauge(c['li']))   # 11-26 v2: the Lemon Score decides, so the card shows it
                + ('<span class="cb-flag">WINNER</span>' if win else '') + '</a>')
    lw, tw = (wa, wb) if aL else (wb, wa)
    lr, tr = (ra[0], rb[0]) if aL else (rb[0], ra[0])
    lwy, twy = (wA, wB) if aL else (wB, wA)
    lf, tf = (fa, fb) if aL else (fb, fa)
    lb_, tb_ = (bA, bB) if aL else (bB, bA)
    cand = []   # (side, priority, big, label, sub): side = 'L' if the leader is better, 'T' if the other car is. Fixed priority (Elijah's list):
    # a milder worst year, fewer recalls, more years won, a better best year, then the fuel bill
    if lr != tr:
        s_, lo, hi = ('L', lr, tr) if lr < tr else ('T', tr, lr)
        cand.append((s_, 2, f'{lo}&nbsp;<small>vs&nbsp;{hi}</small>', 'fewer recalls', f'NHTSA recall campaigns, {rspan} models'))
    if lwy and twy and lwy['li'] != twy['li']:
        s_ = 'L' if lwy['li'] < twy['li'] else 'T'; P, Q = (lwy, twy) if s_ == 'L' else (twy, lwy); nP, nQ = (sL, sT) if s_ == 'L' else (sT, sL)
        cand.append((s_, 3, f'{P["li"]}&nbsp;<small>vs&nbsp;{Q["li"]}</small>', 'a milder worst year', f'Complaint Score of its worst year: {P["y"]} {E(nP)} vs {Q["y"]} {E(nQ)}'))
    if lw != tw:
        s_, hi, lo = ('L', lw, tw) if lw > tw else ('T', tw, lw)
        cand.append((s_, 1, f'{hi}&nbsp;<small>of&nbsp;{len(full)}</small>', 'more years with fewer complaints', f'model years {span}, head to head'))
    if lb_ and tb_ and lb_['li'] != tb_['li']:
        s_ = 'L' if lb_['li'] < tb_['li'] else 'T'; P, Q = (lb_, tb_) if s_ == 'L' else (tb_, lb_); nP, nQ = (sL, sT) if s_ == 'L' else (sT, sL)
        cand.append((s_, 0, f'{P["li"]}&nbsp;<small>vs&nbsp;{Q["li"]}</small>', 'a better best year', f'Complaint Score of its best year: {P["y"]} {E(nP)} vs {Q["y"]} {E(nQ)}'))
    _fm = lambda F: ((LS_M.get(F['id']) or {}).get('raw') or {}).get('fuel') if 'LS_M' in globals() else None   # 12-01: $/mo, the number the model pages show
    fmL, fmT = _fm(L), _fm(T)
    if fmL and fmT and not (lf['ev'] or tf['ev']) and abs(fmL - fmT) >= 15:
        s_ = 'L' if fmL < fmT else 'T'; P, Q = (fmL, fmT) if s_ == 'L' else (fmT, fmL)
        cand.append((s_, -1, f'{_ls_usd(P)}<small>/mo</small>', 'a smaller fuel bill', f'vs {_ls_usd(Q)} a month (EPA fuel cost)'))
    if use_ls:   # the Lemon Score parts where one car is clearly ahead (5+ points) come first
        dL, dT = (LS_M[L['id']]['parts'], LS_M[T['id']]['parts'])
        _pl = {'rel': 'better reliability &amp; safety', 'cost': 'a lower cost to own', 'yt': 'better YouTube reviews', 'val': 'better resale'}
        for p_ in LS_W:
            if p_ in dL and p_ in dT and abs(dL[p_] - dT[p_]) >= 5:
                s_ = 'L' if dL[p_] > dT[p_] else 'T'; hi, lo = (dL[p_], dT[p_]) if s_ == 'L' else (dT[p_], dL[p_])
                cand.append((s_, 10 + LS_W[p_] / 100, f'{round(hi)}&nbsp;<small>vs&nbsp;{round(lo)}</small>', _pl[p_], f'{LS_NAME[p_]} ({LS_W[p_]}% of the score), out of 100'))
    winL = sorted([x for x in cand if x[0] == 'L'], key=lambda x: -x[1]); winT = sorted([x for x in cand if x[0] == 'T'], key=lambda x: -x[1])
    def rcard(big, lab, sub, k=''):
        return f'<div class="cb-r{k}"><b>{big}</b><span>{lab}</span><small>{sub}</small></div>'
    if close:
        why = (f'<p class="cb-why">Too close to call</p><p class="cb-why-s">' + (f'About the same Lemon Score ({lsA} vs {lsB}).' if use_ls else f'About the same complaints per car sold ({ca["li"]} vs {cb["li"]}).') + ' Pick by model year below.</p>'
               + '<div class="cb-rs">' + ''.join(rcard(big, f'{E(nm[(L if s_ == "L" else T)["id"]])}: {lab}', sub) for s_, _, big, lab, sub in sorted(cand, key=lambda x: -x[1])[:3]) + '</div>')
        other = ''
    else:
        top = ([rcard(f'{max(lsA, lsB)}&nbsp;<small>vs&nbsp;{min(lsA, lsB)}</small>', 'a higher Lemon Score', 'out of 100: reliability, cost to own, YouTube, resale', ' cb-r1')] if use_ls
               else [rcard(f'{fewer}%', 'fewer complaints per car sold', f'Complaint Score {cL["li"]} vs {cT["li"]}', ' cb-r1')]) + [rcard(big, lab, sub) for _, _, big, lab, sub in winL[:2]]
        why = f'<p class="cb-why">The {E(sL)} wins because it has</p><div class="cb-rs">{"".join(top)}</div>'
        other = (f'<p class="cb-oth"><b>Where the {E(sT)} is better:</b> ' + '; '.join(f'{lab} ({re.sub("<[^>]+>", "", big)})' for _, _, big, lab, _ in winT[:3]) + '.</p>') if winT else ''
    crd = pcredit(who(mphoto(a), mphoto(b)))
    try: _cbh = round(600 * (1 - YC.crop([ph['src'] for ph in (mphoto(a), mphoto(b)) if ph])))   # trim the empty sky both pictures share (ycarousel.py)
    except Exception: _cbh = 600
    src_ = (f'<p class="sub cmp-lede">{E(QN(A))} or {E(QN(B))}? Here is the {E(_sb)} vs {E(_sa)} question answered from owner complaints filed with the government, for every model year both were sold.</p>'
           + (f'<p>The winner is the car with the higher <a href="/lemon-score/">Lemon Score</a> (out of 100: reliability and safety, cost to own, YouTube owners and resale); within 2 points is too close to call.</p>' if use_ls else '') +
           f'<p>{WHAT_LI} A year counts toward the head-to-head only when both cars have 3 full years of complaints, so 2023 and newer show as partial. '
           f'Recalls are NHTSA campaigns, counted once each. Fuel is the EPA&#39;s cost estimate (15,000 miles a year) per month, the same figure as on each car&#39;s page. YouTube: the most-watched owner reviews and buyer guides for each generation. '
           f'<a href="/method/">How the Complaint Score works</a></p>')
    hero = (f'<section class="cb-hero{" cb-tie" if close else ""}"><div class="cb-cars" style="--ar:1000 / {_cbh}">{car(A, ca)}<span class="cb-vs">VS</span>{car(B, cb)}</div>{why}{other}'
            f'<div class="cb-hf">{cb_info(src_, "Where this data comes from", "Data sources")}<span class="cb-sh">{crd}{share_btn(sh_txt)}</span></div></section>')
    src = ''

    # ---- 2. head to head: value | label | value
    def better(x, y, high):
        if x is None or y is None or x == y: return '', ''
        return (' cb-w', '') if (x > y) == high else ('', ' cb-w')
    def srow(lab, sub, va, vb, w, k=''):
        return f'<div class="cb-row{k}"><div class="cb-v{w[0]}">{va}</div><div class="cb-l">{lab}<small>{sub}</small></div><div class="cb-v{w[1]}">{vb}</div></div>'
    yv = lambda v: f'{v["li"]}<small>{v["y"]}</small>' if v else '–'
    mpgv = lambda f: ('–' if not f['mpg'] else (f'{f["mpg"][0]}' if f['mpg'][0] == f['mpg'][1] else f'{f["mpg"][0]}–{f["mpg"][1]}') + ('<small>MPGe</small>' if f['ev'] else ''))
    stv = lambda f: f'{f["st"]}<small>of 5 ★</small>' if f['st'] else '–'
    mid = lambda f: sum(f['cost']) / 2 if f['cost'] else None
    rows = ([srow('Lemon Score', 'out of 100, higher is better', f'{lsA}', f'{lsB}', better(lsA, lsB, True))] if use_ls else []) + [srow('Complaints per car sold', 'Complaint Score', f'{ca["li"]}', f'{cb["li"]}', better(ca['li'], cb['li'], False)),
            srow('Years with fewer complaints', span, f'{wa}<small>of {len(full)}</small>', f'{wb}<small>of {len(full)}</small>', better(wa, wb, True)),
            srow('Best year', 'fewest complaints', yv(bA), yv(bB), better(bA['li'] if bA else None, bB['li'] if bB else None, False)),
            srow('Worst year', 'most complaints', yv(wA), yv(wB), better(wA['li'] if wA else None, wB['li'] if wB else None, False)),
            srow('Recalls', f'campaigns, {rspan} models', f'{ra[0]}', f'{rb[0]}', better(ra[0], rb[0], False))]
    if fa['st'] or fb['st']: rows.append(srow('Crash test', 'NHTSA, newest model', stv(fa), stv(fb), better(fa['st'], fb['st'], True)))
    if fa['mpg'] and fb['mpg'] and fa['ev'] == fb['ev']: rows.append(srow('MPGe' if fa['ev'] else 'MPG', 'combined, newest model', mpgv(fa), mpgv(fb), better(fa['mpg'][1], fb['mpg'][1], True)))
    _fA, _fB = _fm(A), _fm(B)
    if _fA and _fB: rows.append(srow('Fuel' if not (fa['ev'] and fb['ev']) else 'Electricity', 'per month (EPA)', f'{_ls_usd(_fA)}', f'{_ls_usd(_fB)}', better(round(_fA, -1), round(_fB, -1), False), ' cb-money'))
    board = (f'<div class="cb-board"><div class="cb-row cb-bh"><div class="cb-v"><a href="{CARU(A)}">{E(_sa)}</a></div><div class="cb-l"></div><div class="cb-v"><a href="{CARU(B)}">{E(_sb)}</a></div></div>{"".join(rows)}</div>')

    # ---- 3. years to buy (11-13 v4, Elijah: bars instead of plain numbers): each car's 3 best and 3 worst full model years (2010+,
    # partial 2023+ scores left out) as Complaint Score bars against the average-car line; best in brand yellow, worst in red when above average
    _pool = {F['id']: sorted(year_pool(F), key=lambda v: (v['li'], -v['y'])) for F in (A, B)}
    ymx = max([120] + [v['li'] * 1.04 for P in _pool.values() for v in P])
    def ybar(F, v, k):
        return (f'<a class="cb-yb {k}" href="{CARU(F, v["y"])}"><span class="cb-ybl">{v["y"]}</span><span class="cb-ybt"><i style="--w:{max(2, min(100, v["li"] / ymx * 100)):.1f}%"></i>'
                f'<em style="left:{100 / ymx * 100:.1f}%"></em></span><b>{v["li"]}</b></a>')
    def buycard(F, sN):
        P = _pool[F['id']]; best3 = P[:3]; worst3 = [v for v in sorted(P, key=lambda v: (-v['li'], -v['y'])) if v not in best3][:3]
        why_ = ''
        if worst3 and worst3[0]['li'] > 110:
            t = ((TOPF.get(F['id']) or {}).get(str(worst3[0]['y'])) or {}).get('top') or []
            if t: why_ = f'<p class="cb-yw">{worst3[0]["y"]}: owners name <b>{E(t[0]["t"].lower())}</b> most ({t[0]["n"]:,} complaints)</p>'
        bests = ''.join(ybar(F, v, 'best') for v in best3) or '<span class="cb-none">Not enough scored years.</span>'
        worsts = ('<p class="cb-k2">Most complaints</p>' + ''.join(ybar(F, v, 'bad' if v['li'] > 110 else 'mid') for v in worst3)) if worst3 else ''
        return f'<div class="cb-card cb-buy"><h3><a href="{CARU(F)}">{E(F["name"])}</a></h3><p class="cb-k2">Fewest complaints</p>{bests}{worsts}{why_}</div>'
    buy = (cb_h2('buy', 'Which years to buy', cb_info('Each bar is that model year&#39;s Complaint Score: owner complaints to NHTSA in its first 3 years, per car sold, against the average car of the same year. '
                                                      'Shorter bar = fewer complaints. The dashed line is the average car (100). Model years 2010 and newer with 3 full years of complaints; '
                                                      'partial 2023+ scores are left out. Red = worse than average. Tap a year for its full report.', 'How to read these bars'))
           + f'<div class="cb-two">{buycard(A, _sa)}{buycard(B, _sb)}</div>')

    # ---- 4. year by year: one row per year, both cars side by side
    mx = max(max(ya[y]['li'], yb[y]['li']) for y in shared)
    def cell(F, v, w, pt):
        return (f'<a class="cb-yv {CLS(v)}{" cb-w" if w else ""}" href="{CARU(F, v["y"])}"><b>{v["li"]}</b>'
                f'<i style="--w:{max(4, min(100, v["li"] / mx * 100)):.0f}%"></i>{"<small>partial</small>" if pt else ""}</a>')
    def _yr(y):
        pt = y not in full; wA_ = not pt and ya[y]['li'] < yb[y]['li']; wB_ = not pt and yb[y]['li'] < ya[y]['li']
        return (f'<div class="yr cb-yr{" lfa-pt" if pt else ""}" data-y="{y}" data-a="{ya[y]["li"]}" data-b="{yb[y]["li"]}"{" data-p=\"1\"" if pt else ""}>'
                f'<div class="yy">{y}</div>{cell(A, ya[y], wA_, pt)}{cell(B, yb[y], wB_, pt)}</div>')
    _fyA, _fyB = {v['y']: v for v in A['years']}, {v['y']: v for v in B['years']}
    def _why(F, fy, yy):
        v = fy.get(yy)
        return f'{E(F["name"])}: no {yy} model' if not v else f'{E(F["name"])}: {E(PLN(v))}' if not v['ok'] else ''
    def _gap(y): return f'<div class="yr cb-yr lfa-gap" data-y="{y}"><div class="yy">{y}</div><p>' + '; '.join(w for w in (_why(A, _fyA, y), _why(B, _fyB, y)) if w) + '</p></div>'
    _all = list(range(shared[-1], shared[0] - 1, -1))
    _cut = full[-min(8, len(full))]
    _top = [y for y in _all if y >= _cut or (y in shared and y not in full)]
    _rest = [y for y in _all if y not in _top]
    _row = lambda y: _yr(y) if y in shared else _gap(y)
    _opt = lambda sel: ''.join(f'<option value="{y}"{" selected" if y == sel else ""}>{y}</option>' for y in sorted(full, reverse=True))
    pick = (f'<form class="lfa-yp cb-yp" data-a="{E(A["name"])}" data-b="{E(B["name"])}" aria-label="Your model years"><b>Shopping certain years?</b> <span class="cb-yp-s"><label><span class="vh">From</span><select name="f">{_opt(full[0])}</select></label> to '
            f'<label><span class="vh">To</span><select name="t">{_opt(full[-1])}</select></label></span><output class="lfa-yr-res" aria-live="polite"></output></form>')
    yh = f'<div class="cb-yr cb-yh"><div class="yy"></div><div>{E(_sa)}</div><div>{E(_sb)}</div></div>'
    yrs = (f'<div class="yrs cb-yrs">{yh}' + ''.join(_row(y) for y in _top)
           + (f'<details class="yrs-more"><summary>Show {len(_rest)} older year{"" if len(_rest) == 1 else "s"}</summary>' + ''.join(_row(y) for y in _rest) + '</details>' if _rest else '') + '</div>')
    _pt = ('; 2023 and newer are partial' + ('' if use_ls else ' and don&#39;t count toward the winner')) if len(full) < len(shared) else ''
    ybys = (cb_h2('your-years', 'Year by year', cb_info(f'Complaint Score per model year, newest first: owner complaints per car sold, 100 = the average car, lower is better. '
                                                        f'Green = the car with fewer complaints that year{_pt}. Tap a year for its report.', 'How to read this'))
            + f'{pick}{yrs}')

    # ---- 5. what breaks (11-13 v2, Elijah: "still a little confusing and bland"): one plain headline per car from its top complaint area,
    # the #1 problem big with an icon, #2-#3 small, then "What owners paid to fix it": the median repair cost big, the middle half small
    def breaks(F, c, sN):
        ys_ = [v['y'] for v in year_pool(F)]; y0, y1 = (min(ys_), max(ys_)) if ys_ else (shared[0], shared[-1])
        iss = [(_cb_pn(p_), k) for p_, k in (c.get('issues') or [])]
        yrs_ = E(c['years'].replace('-', '–'))
        if not iss:
            top_ = f'<h3 class="cb-bk-car"><a href="{CARU(F)}">{E(sN)}</a></h3><p class="cb-bk-hl">Not enough complaints to break down</p>'
        else:
            n1, p1 = iss[0]; k_ = -(-100 // p1) if p1 else 0
            if p1 >= 25: hl = f'{"More than " if p1 - 100 / k_ >= 1.5 else ""}1 in {k_} complaints {"is" if k_ == 1 else "are"} about {E(n1)}'
            else: hl = f'{E(n1[0].upper() + n1[1:])} tops the list'
            top_ = (f'<h3 class="cb-bk-car"><a href="{CARU(F)}">{E(sN)}</a></h3><p class="cb-bk-hl">{hl}</p>'
                    f'<div class="cb-bk1">{_cb_ico(n1, "cb-bki")}<span>{E(n1[0].upper() + n1[1:])}<small>#1 problem area</small></span><b>{p1}%</b><i style="--w:{p1}%"></i></div>'
                    + (f'<ul class="cb-bkn">' + ''.join(f'<li>{_cb_ico(n_)}<span>{E(n_[0].upper() + n_[1:])}</span><b>{k}%</b></li>' for n_, k in iss[1:3]) + '</ul>' if len(iss) > 1 else ''))
        A_ = RCQ.areas(F['id'], y0, y1); tot = sum(x[1] for x in A_)
        bills = [_cb_rcp(F['id'], x) for x in A_ if x[1] >= RCQ.MIN_N][:2]
        if bills:
            _ex = (f'From {tot:,} repair costs owners wrote into their NHTSA complaints, {y0}–{y1} models. Typical = the middle (median) cost; '
                   'half of owners paid within the range under it. One repair each, in U.S. dollars, not a yearly cost.')
            paid = (f'<div class="cb-k2row"><p class="cb-k2 cb-bkp">What owners paid to fix it</p>{cb_info(_ex, "Where these costs come from")}</div>'
                    + ''.join(f'<div class="cb-bkc">{_cb_ico(ar.lower())}<span>{(chr(60) + "a href=" + chr(34) + u_ + chr(34) + chr(62) + E(ar) + "</a>") if u_ else E(ar)}</span><b>{RCQ._r(md)}<small>typical</small></b><em>half paid {RCQ._r(lo)}–{RCQ._r(hi)}</em></div>' for ar, n, lo, md, hi, _, u_ in bills))
        else: paid = '<p class="cb-k2 cb-bkp">What owners paid to fix it</p><p class="cb-bkx">Not enough owners wrote down what they paid yet.</p>'
        return f'<div class="cb-card cb-bk">{top_}{paid}</div>'
    brk = (cb_h2('breaks', 'What breaks', cb_info('Percent = the share of each car&#39;s owner complaints to NHTSA about that area, model years 2010–2022. One complaint can name several areas.', 'Where these numbers come from'))
           + f'<div class="cb-two">{breaks(A, ca, _sa)}{breaks(B, cb, _sb)}</div>')

    # ---- 6. recalls
    def rcard2(F, r):
        return (f'<div class="cb-card cb-rc"><h3><a href="{CARU(F)}">{E(F["name"])}</a></h3><p class="cb-big">{r[0]}</p><p class="cb-k">recall campaigns, {rspan} models</p>'
                + (f'<p class="cb-rc-s">Most for: ' + ', '.join(f'<b>{E(s)}</b> ({n})' for s, n in r[1]) + '</p>' if r[1] else '') + '</div>')
    rec = (cb_h2('recalls', 'Recalls', '<a class="cb-cbtn" href="/vin/">VIN check</a>',
                 cb_info(f'NHTSA recall campaigns for the {rspan} model years both cars were sold, each campaign counted once. '
                         'Whether a recall is still open on one exact car depends on its VIN: check it on our <a href="/vin/">VIN check</a>.', 'About these recalls'))
           + f'<div class="cb-two">{rcard2(A, ra)}{rcard2(B, rb)}</div>')

    # ---- 7. YouTube
    def ytcard(F):
        gens = YBUY.get(F['id']) or []; py = popular_year(F)
        g = next((g for g in gens if py and g['y0'] <= py <= g['y1']), gens[-1] if gens else None)
        r = YTR.get(F['id'])
        if not g and not r: return f'<div class="cb-card cb-yt"><h3>{E(F["name"])}</h3><p class="cb-none">We haven&#39;t studied {E(F["name"])} YouTube videos yet.</p></div>'
        rk = (f'<p class="cb-ytr"><b>#{r[0]}</b> of {r[1]} models for owner tone <small>({YT_NV(F["id"]):,} videos)</small></p>') if r else ''   # 12-01: the model's one video count
        chips = lambda L, k: ''.join(f'<span class="cb-tc {k}">{E(t)} <b>{p}%</b></span>' for t, p in L[:3]) or '<span class="cb-none">Nothing stands out.</span>'
        body_ = (f'<p class="cb-k">{E(g["label"])} · {g["videos"]} most-watched videos</p><p class="cb-k2">Praised for</p><div class="cb-tcs">{chips(g.get("praise") or [], "good")}</div>'
                 f'<p class="cb-k2">Complaints</p><div class="cb-tcs">{chips(g.get("trouble") or [], "bad")}</div>') if g else '<p class="cb-none">No generation study yet.</p>'
        return f'<div class="cb-card cb-yt"><h3><a href="{CARU(F)}">{E(F["name"])}</a></h3>{rk}{body_}</div>'
    yt = (cb_h2('youtube', 'What YouTube owners say', cb_info('% = the share of the generation&#39;s most-watched owner reviews and buyer guides that praise or complain about that topic. '
                                                             'Owner tone rank: how positively videos talk about the model vs. every model we track. It measures tone, not failure rates. Videos belong to their creators.', 'Where this comes from'))
          + f'<div class="cb-two">{ytcard(A)}{ytcard(B)}</div>')

    # ---- 8. our pick
    nf = full[-min(5, len(full)):]; ma = mb = None
    _lsLT = (lsA, lsB) if aL else (lsB, lsA)
    pk = [('Overall', (f'Too close to call' if close else f'{E(L["name"])}'), (f'Lemon Score {_lsLT[0]} vs {_lsLT[1]} out of 100' if use_ls else
           f'Complaint Score {ca["li"]} vs {cb["li"]}' if close else f'{fewer}% fewer complaints per car sold'))]
    if len(nf) >= 3:
        ma, mb = round(sum(ya[y]['li'] for y in nf) / len(nf)), round(sum(yb[y]['li'] for y in nf) / len(nf))
        if abs(ma - mb) <= max(ma, mb) * .08: pk.append((f'Buying {nf[0]}–{nf[-1]}', 'Too close to call', f'average Complaint Score {ma} vs {mb}: compare the exact year'))
        else:
            P_ = A if ma < mb else B
            pk.append((f'Buying {nf[0]}–{nf[-1]}', E(P_['name']), f'average Complaint Score for those years {min(ma, mb)} vs {max(ma, mb)}'))
    if bA and bB:
        P_, v_ = (A, bA) if bA['li'] <= bB['li'] else (B, bB)
        pk.append(('Best single year', f'<a href="{CARU(P_, v_["y"])}">{v_["y"]} {E(P_["name"])}</a>', f'Complaint Score {v_["li"]}'))
    if _fA and _fB and fa['ev'] == fb['ev'] and abs(_fA - _fB) >= 15:
        P_, f_ = (A, _fA) if _fA < _fB else (B, _fB)
        pk.append(('Lowest fuel bill', E(P_['name']), f'{_ls_usd(f_)} a month (EPA fuel cost)'))
    pick_ = ('<section class="cb-pick"><h2 id="our-pick">Our pick</h2><dl>' + ''.join(f'<div><dt>{k}</dt><dd><b>{v}</b><small>{s}</small></dd></div>' for k, v, s in pk) + '</dl></section>')

    # 11-13 (nav review): more match-ups with either car, so a reader can keep comparing
    _mu = [p for p in PAIRS if p != (a, b) and (a in p or b in p) and p[0] in FY and p[1] in FY][:8]
    more_ = ('<section class="cb-more"><h2>More match-ups</h2><div class="cb-mus">' + ''.join(
        f'<a href="{CMPU(*p)}">{E(vs_names(FY[p[0]], FY[p[1]])[0])} <i>vs</i> {E(vs_names(FY[p[0]], FY[p[1]])[1])}</a>' for p in _mu) + '</div></section>') if _mu else ''
    nav = ('<nav class="cb-jump" aria-label="On this page"><div class="cb-jin">' + ''.join(f'<a href="#{h}">{t}</a>' for h, t in (
           ('h2h', 'Head to head'), ('buy', 'Years to buy'), ('your-years', 'Year by year'), ('breaks', 'What breaks'), ('recalls', 'Recalls'), ('youtube', 'YouTube'), ('our-pick', 'Our pick'))) + '</div></nav>')
    h2h = cb_h2('h2h', 'Head to head', cb_info('Complaint Score = owner complaints to NHTSA per car sold, against the average car of the same model years. '
                                               '100 is the average car; lower is better. Green check = the better of the two on that line.', 'How to read this'))
    _ld_name = title.replace(' | Lemon Index', '')
    _lead_s, _trail_s = (_sa, _sb) if aL else (_sb, _sa)
    # 11-19 v5 (Elijah, phone): the top is just the two cars (picture, name, Lemon bar); everything else is a tap-to-open box (the car
    # pages' compact style), and the boxes that compare one number show it as two side-by-side Lemon bars under big car-name headers.
    # 11-23 Job C (answer box): a second plain sentence from the same numbers (model years won head to head, each car's best year)
    _v2 = (f' Head to head, the {E(sL)} drew fewer complaints in {lw} of {len(full)} model years ({span})' + (f'; best years: {lb_["y"]} {E(sL)}, {tb_["y"]} {E(sT)}.' if lb_ and tb_ else '.')) if len(full) >= 3 and lw > tw else ''
    _cbp = {'rel': 'reliability', 'cost': 'cost to own', 'yt': 'YouTube reviews', 'val': 'resale'}
    _and = lambda ps: ' and '.join([', '.join(_cbp[p_] for p_ in ps[:-1]), _cbp[ps[-1]]] if len(ps) > 1 else [_cbp[ps[0]]])
    if split:
        verdict = (f'<p class="cb-vline">Split. The <b>{E(sT)}</b> wins {_and(split[1])}; the <b>{E(sL)}</b> wins '
                   + (f'{_and(split[0])}, so its' if split[0] else 'on the total, so its') + f' Lemon Score is higher (<b>{_lsLT[0]}</b> vs {_lsLT[1]}).</p>')
    elif use_ls:
        verdict = (f'<p class="cb-vline">Too close to call: about the same Lemon Score ({lsA} vs {lsB} out of 100).</p>' if close else
                   f'<p class="cb-vline">The <b>{E(sL)}</b> is the better buy: a Lemon Score of <b>{_lsLT[0]}</b> vs {_lsLT[1]} out of 100.{_v2}</p>')
    else:
        verdict = (f'<p class="cb-vline">Too close to call: about the same complaints per car sold (Complaint Score {ca["li"]} vs {cb["li"]}).</p>' if close else
                   f'<p class="cb-vline">The <b>{E(sL)}</b> drew <b>{fewer}% fewer</b> owner complaints per car sold.{_v2}</p>')
    hero2 = (f'<section class="cb-hero cb-hero2{" cb-tie" if close else ""}"><div class="cb-cars" style="--ar:1000 / {_cbh}">{car(A, ca)}<span class="cb-vs">VS</span>{car(B, cb)}</div>'
             f'{verdict}<div class="cb-hf"><span class="cb-sh">{share_btn(sh_txt)}</span></div></section>')
    def duo(lab, va, vb, lower=True, fmt=str, w=None, extra=('', '')):
        """two Lemon-style bars side by side, a big car-name header over each; green = the better one, red = the other"""
        if va is None or vb is None: return ''
        if va == vb: ka = kb = 'cb-dm'
        elif (va < vb) == lower: ka, kb = 'cb-dg', 'cb-dr'
        else: ka, kb = 'cb-dr', 'cb-dg'
        mxv = max(va, vb) or 1
        wa_, wb_ = w if w else (va / mxv * 100, vb / mxv * 100)
        def cell_(nmx, v, k, ww, ex):
            return (f'<div class="cb-dc {k}"><h3>{E(nmx)}</h3><b>{fmt(v)}</b><span class="cb-dt"><i style="--w:{max(3, min(100, ww)):.0f}%"></i></span>'
                    f'<small>{lab}</small>{ex}</div>')
        return f'<div class="cb-duo">{cell_(_sa, va, ka, wa_, extra[0])}{cell_(_sb, vb, kb, wb_, extra[1])}</div>'
    _ytA, _ytB = YTR.get(A['id']), YTR.get(B['id'])
    yt_duo = (duo('YouTube owner tone rank', _ytA[0], _ytB[0], True, lambda v: f'#{v}',
                  ((1 - (_ytA[0] - 1) / max(_ytA[1], 1)) * 100, (1 - (_ytB[0] - 1) / max(_ytB[1], 1)) * 100)) if _ytA and _ytB else '')
    li_duo = (duo('Lemon Score (out of 100, higher is better)', lsA, lsB, False, str, (lsA, lsB)) if use_ls
              else duo('Complaint Score (100 = average)', ca['li'], cb['li'], True, str, (min(100, ca['li'] / 2), min(100, cb['li'] / 2))))
    _most = lambda r: (f'<p class="cb-dx">Most for: ' + ', '.join(f'<b>{E(x)}</b> ({n})' for x, n in r[1]) + '</p>') if r[1] else ''
    rec_duo = duo(f'recall campaigns, {rspan} models', ra[0], rb[0], True, extra=(_most(ra), _most(rb)))
    _rec_top = re.search(r'<div class="cb-sha">(.*?)</div></div>', rec, re.S)
    rec_body = (f'<div class="cb-sha cb-sha2">{_rec_top.group(1)}</div>' if _rec_top else '') + rec_duo
    fuel_duo = (duo('fuel a month (EPA)' if not (fa['ev'] and fb['ev']) else 'electricity a month (EPA)', round(_fA, -1), round(_fB, -1), True, lambda v: f'${v:,.0f}')
                if _fA and _fB and fa['ev'] == fb['ev'] else '')
    def _strip(h):   # the section's h2 is the box title now; keep its (i) / VIN buttons
        return re.sub(r'<div class="cb-sh2"><h2[^>]*>.*?</h2><div class="cb-sha">(.*?)</div></div>', r'<div class="cb-sha cb-sha2">\1</div>', h, count=1, flags=re.S)
    def box(ic, t, sub, body, id_='', op=False):
        return (f'<details{f" id={chr(34)}{id_}{chr(34)}" if id_ else ""}{" open" if op else ""}><summary><svg class="cpl-i" width="24" height="24" aria-hidden="true" focusable="false"><use href="/assets/ic.svg?v=1#{ic}"></use></svg>'
                f'<span><b>{t}</b>' + (f'<small>{sub}</small>' if sub else '') + f'</span>{PILL_AR}</summary><div class="cpl-b">{body}</div></details>')
    # 12-01 M7 (Elijah approved the Camry vs Civic mockup): "Who wins what" open as bars, the head-to-head numbers open, the pick for the
    # newest years, then only 3 rows to open (year by year / recalls and what breaks / YouTube), and a button to each car's rivals.
    # The sources sit behind the (i); ids your-years / breaks / recalls / youtube / our-pick stay (links and lfa.js land on them).
    _sh = lambda F: vs_names(F, B if F is A else A)[0]
    def bar2(lab, va, vb, hi_better=True):
        if va is None or vb is None: return ''
        d = va - vb; win = '' if abs(d) < 3 else (_sa if (d > 0) == hi_better else _sb)
        tag = f'<span class="m7-tag g">{E(win)} wins</span>' if win else '<span class="m7-tag n">About even</span>'
        row = lambda n_, v, w: (f'<div class="m7-br"><span>{E(n_)}</span><span class="m7-bt"><i class="{"on" if w else ""}" style="width:{max(2, min(100, v)):.0f}%"></i></span><b>{round(v)}</b></div>')
        return (f'<div class="m7-w"><div class="m7-wh"><b>{lab}</b>{tag}</div>{row(_sa, va, win == _sa)}{row(_sb, vb, win == _sb)}</div>')
    if use_ls:
        pA, pB = LS_M[A['id']]['parts'], LS_M[B['id']]['parts']
        wins = ''.join(bar2(E(LS_NAME[p_]), pA[p_], pB[p_]) for p_ in LS_W if p_ in pA and p_ in pB)
        who_ = f'<div class="m7-list">{wins}</div><p class="m7-cap">Each part of the Lemon Score, out of 100. Higher is better.</p>'
    else:
        who_ = li_duo + why + other
    # 12-05 (Elijah approved the mock): the (i) next to "Who wins what" is a short list, not paragraphs. 2023 is hardcoded like the text it replaces.
    how_ = ('<b class="m7-hw" style="display:block;font-size:16px;margin:0 0 6px;color:var(--ink)">How we compare</b><ul class="m7-hl2" style="margin:0 0 8px;padding-left:18px">'
            + ('<li><b>Winner:</b> the higher Lemon Score. Within 2 points is too close to call.</li>' if use_ls else '')
            + '<li><b>Complaint Score:</b> owner complaints in the first 3 years, per car sold. 100 = average, lower is better.</li>'
            '<li>Counts complaints, not crash safety.</li>'
            '<li>2023 and newer are partial (under 3 years of complaints).</li>'
            '<li><b>Recalls:</b> NHTSA campaigns, counted once each.</li>'
            '<li><b>Fuel:</b> EPA cost per month (15,000 miles a year).</li>'
            '<li><b>YouTube:</b> the most-watched owner reviews per generation.</li></ul>'
            '<a href="/method/">How the Complaint Score works</a>')
    who_sec = (f'<section class="m7-sec" id="h2h"><div class="m7-h"><h2>Who wins what</h2>{cb_info(how_, "How we compare")}</div>{who_}</section>')
    def hrow(lab, sub, va, vb, w=('', '')):
        return (f'<div class="m7-hr"><b class="m7-hv{w[0]}">{va}</b><span class="m7-hl">{lab}<small>{sub}</small></span><b class="m7-hv m7-r{w[1]}">{vb}</b></div>')
    def g2(x, y, high):
        if x is None or y is None or x == y: return '', ''
        return (' good', '') if (x > y) == high else ('', ' good')
    _iA, _iB = (ca.get('issues') or [None])[0], (cb.get('issues') or [None])[0]
    _tp = lambda t: f'<span class="m7-sm">{E(_cb_pn(t[0])[:1].upper() + _cb_pn(t[0])[1:])} {t[1]}%</span>' if t else '–'
    _wy = lambda v: f'<span class="m7-bad">{v["y"]}</span>' if v else '–'
    hrows = [hrow('Complaint Score', 'lower is better', f'{ca["li"]}', f'{cb["li"]}', g2(ca['li'], cb['li'], False)),
             hrow('Recalls', rspan, f'{ra[0]}', f'{rb[0]}', g2(ra[0], rb[0], False))]
    if _fA and _fB: hrows.append(hrow('Fuel' if not (fa['ev'] and fb['ev']) else 'Electricity', 'per month', _ls_usd(_fA), _ls_usd(_fB), g2(round(_fA, -1), round(_fB, -1), False)))
    if fa['mpg'] and fb['mpg'] and fa['ev'] == fb['ev']:
        hrows.append(hrow('MPGe' if fa['ev'] else 'MPG', 'newest model', mpgv(fa), mpgv(fb), g2(fa['mpg'][1], fb['mpg'][1], True)))
    if _iA or _iB: hrows.append(hrow('Top problem', 'share of complaints', _tp(_iA), _tp(_iB)))
    if wA or wB: hrows.append(hrow('Worst year', 'most complaints', _wy(wA), _wy(wB)))
    h2h_sec = (f'<section class="m7-sec"><div class="m7-h"><h2>Head to head</h2></div><div class="m7-list m7-hh"><div class="m7-hr m7-hn"><a href="{CARU(A)}">{E(_sa)}</a><span></span><a href="{CARU(B)}">{E(_sb)}</a></div>{"".join(hrows)}</div></section>')
    pick7 = ''
    if len(nf) >= 3:
        if abs(ma - mb) <= max(ma, mb) * .08: _pw, _pv = 'Too close to call', f'{ma} vs {mb}'
        else: _pw, _pv = (_sa, f'{ma} vs {mb}') if ma < mb else (_sb, f'{mb} vs {ma}')
        pick7 = (f'<section class="m7-pick" id="our-pick"><p class="m7-pq">Shopping {nf[0]}–{nf[-1]}?</p><div class="m7-pr"><b>{E(_pw)}</b><span>average Complaint Score<br><b>{_pv}</b></span></div>'
                 f'<a class="mr-btn2" href="#years-pick">Pick your years</a></section>')
    rows7 = ('<div class="cpl cb-pills m7-rows">'
             + box('history', 'Year by year', f'{shared[0]}–{shared[-1]}, both cars', _strip(ybys).replace('<form class="lfa-yp cb-yp"', '<form id="years-pick" class="lfa-yp cb-yp"', 1), 'your-years', True)   # 12-04: the first box is open on arrival
             + box('wrench', 'Recalls and what breaks', f'Recalls {E(_sa)} {ra[0]} · {E(_sb)} {rb[0]}', _strip(brk) + f'<div id="recalls" class="m7-rc"><h3 class="m7-h3">Recalls</h3>{rec_body}</div>', 'breaks')
             + box('youtube', 'What YouTube owners say', 'Owner tone and what they praise', yt_duo + _strip(yt), 'youtube')
             + '</div>')
    btns = (f'<a class="mr-btn" href="{CARU(B)}#p-compare">Every {E(_sb)} rival</a>'
            f'<a class="mr-btn2" href="{CARU(A)}#p-compare">Every {E(_sa)} rival</a>')
    boxes = f'{MR_ASSET_CSS if "MR_ASSET_CSS" in globals() else ""}<div class="m7">{who_sec}{h2h_sec}{pick7}{rows7}{btns}</div>'
    page(CMPU(a, b), title,
         f'{QN(A)} vs {QN(B)} reliability: ' + ((f'about the same Lemon Score ({lsA} vs {lsB} out of 100).' if close else f'the {_lead_s} scores higher on the Lemon Score ({_lsLT[0]} vs {_lsLT[1]} out of 100).') if use_ls else
         f'about the same owner complaints per car sold (Complaint Score {ca["li"]} vs {cb["li"]}).' if close else
         f'the {_lead_s} drew {fewer}% fewer owner complaints per car sold than the {_trail_s} (Complaint Score {cL["li"]} vs {cT["li"]}).')
         + f' Every model year both were sold, {shared[0]}–{shared[-1]}, plus recalls, crash tests and MPG.',
         f'<article class="study cmpp cb cb5"><p class="kicker"><a href="/">All cars</a> · Compare</p><h1>{E(_sa)} vs {E(_sb)}: which is more reliable?</h1>\n'
         f'{CB_ASSET}{CB5_CSS}{hero2}\n{boxes}{LFA_JS}\n'
         f'{CB_JS}<p class="note"><a href="{CARU(A)}">Every {E(A["name"])} year</a> · <a href="{CARU(B)}">Every {E(B["name"])} year</a> · <a href="/method/">How the Complaint Score works</a></p>'
         f'{share_line(sh_txt, "Know someone choosing between these two?")}</article>', kind='article',
         ld=[{"@context": "https://schema.org", "@type": "WebPage", "name": _ld_name, "url": BASE + CMPU(a, b)}])
    return CMPU(a, b)
