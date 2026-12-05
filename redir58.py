# 12-04 AdSense fix #8 (Elijah approved 12-04): every meta-refresh redirect stub in docs/ (old /advanced/ pages, near-empty card pages,
# model aliases, reversed compare match-ups, /best/ aliases ...) answers with a real 301 from Cloudflare instead of a 200 page that
# redirects in the browser (Google reads those as soft redirects).
#
# How: docs/_redirects, which the lemon-index Worker's static assets apply BEFORE serving a file (checked live 12-04: a stub file and a
# _redirects line at the same address -> 301). Workers static assets allow 2,000 static + 100 dynamic rules, and there are ~6,700 stubs,
# so the rules are compressed: a placeholder rule (/cars/:m/:y/advanced/ -> /cars/:m/:y/) stands in for a whole family of stubs, but only
# when it is exact against the built site: every built page the pattern matches is a stub, and the address the rule sends it to ends on
# the same page as the stub (stubs that differ become static rules above it). Whatever no pattern covers is a static rule.
# The stub files stay in docs/: Cloudflare never serves them (the 301 wins), but they keep the GitHub Pages rollback and old caches working,
# and deploy_queue.py's Advanced-stub check passing.
#
# The file is rebuilt from the stubs on disk at the end of every build (after sub_pages.py's SUB_REDIRECT_WRITE, whose lines are stubs
# too), so it can never drift from them. Run on its own to check the built site:  py -X utf8 redir58.py [docs] [--write]
import os, re, sys
from collections import defaultdict

RD58_STATIC_MAX, RD58_DYN_MAX = 2000, 100   # Cloudflare Workers static assets limits for _redirects
_RD58_REFRESH = re.compile(r'<meta http-equiv="refresh" content="\d+;\s*url=([^"]+)"', re.I)

# placeholder families: (source pattern, target pattern). Each one is used only if it is exact (see above). Alias families are added
# automatically for /cars/<alias>/<year>/ -> /cars/<model>/<year>/ stubs.
RD58_FAMILIES = [
    ('/cars/:m/:y/advanced/', '/cars/:m/:y/'), ('/cars/:m/:s/:y/advanced/', '/cars/:m/:s/:y/'),
    ('/cars/:m/:y/mileage/', '/cars/:m/:y/#mileage-guide'), ('/cars/:m/:y/engines/', '/cars/:m/:y/#mhb-engines'),
    ('/cars/:m/:y/recalls/', '/cars/:m/:y/#p-recalls'), ('/cars/:m/:y/problems/', '/cars/:m/:y/#p-problems'),
    ('/cars/:m/:y/repairs/', '/cars/:m/:y/#p-repairs'),
    ('/cars/:m/0-60/', '/cars/:m/#0-60'), ('/cars/:m/buying/', '/cars/:m/#buying'), ('/cars/:m/problems/', '/cars/:m/#problems'),
    ('/cars/:m/films/', '/cars/:m/#films'),
    ('/motorcycles/:m/advanced/', '/motorcycles/:m/'), ('/motorcycles/:m/problems/', '/motorcycles/:m/#p-problems'),
    ('/motorcycles/:m/specs/', '/motorcycles/:m/#p-specs'), ('/motorcycles/:m/recalls/', '/motorcycles/:m/#p-recalls'),
    ('/planes/:m/advanced/', '/planes/:m/'), ('/planes/:m/accidents/', '/planes/:m/#accidents'), ('/planes/:m/by-year/', '/planes/:m/#by-year'),
    ('/planes/:m/repairs/', '/planes/:m/#p-repairs'),
    ('/supercars/:m/recalls/', '/supercars/:m/#p-recalls'), ('/supercars/:m/specs/', '/supercars/:m/#p-specs'),
    ('/jdm/:m/films/', '/jdm/:m/#films'), ('/jdm/:m/problems/', '/jdm/:m/#problems'),
    ('/check-engine-light/:c/ford-f-series/', '/check-engine-light/:c/'),
]


def rd58_scan(out):
    """every built page: {url: stub target} for redirect stubs, and the set of real (non-stub) page URLs"""
    stubs, real = {}, set()
    for root, dirs, files in os.walk(out):
        for fn in files:
            if not fn.endswith('.html'): continue
            p = os.path.join(root, fn)
            rel = '/' + os.path.relpath(p, out).replace(os.sep, '/')
            url = rel[:-len('index.html')] if rel.endswith('/index.html') else rel
            if os.path.getsize(p) < 4096:
                m = _RD58_REFRESH.search(open(p, encoding='utf-8', errors='replace').read())
                if m: stubs[url] = m.group(1).strip(); continue
            real.add(url)
    return stubs, real


def rd58_final(t, stubs):
    """follow stub -> stub chains to the page the visitor ends on (the #anchor of the last hop that has one)"""
    anchor = ''
    for _ in range(8):
        p, _, a = t.partition('#')
        if a: anchor = a
        if p not in stubs: return p + ('#' + anchor if anchor else '')
        t = stubs[p]
    return t


def _rd58_rx(pat):
    names = re.findall(r':(\w+)', pat)
    return re.compile('^' + re.sub(r':(\w+)', r'(?P<\1>[^/]+)', re.escape(pat).replace('\\:', ':')) + '$'), names


def _rd58_apply(dst, m): return re.sub(r':(\w+)', lambda x: m.group(x.group(1)), dst)


RD58_WORKER = ('/compare/',)   # stubs here are answered by the lemon-index Worker script instead (lemon-cf/worker.js, run_worker_first), not _redirects


def rd58_rules(stubs, real):
    """-> (static rules [(from, to)], dynamic rules [(pattern, target)], report). Every stub ends where it ends today.
    Placeholder rules are picked greedily (most stubs first) among those that match no real page and no stub an earlier pick matches,
    so the order of the placeholder rules never matters; a stub a rule would send elsewhere gets a static rule (static rules come first)."""
    final = {u: rd58_final(t, stubs) for u, t in stubs.items()}
    mine = [u for u in stubs if not u.startswith(RD58_WORKER)]
    cand = list(RD58_FAMILIES)
    al = defaultdict(set)   # model aliases: /cars/<alias>/<year>/ -> /cars/<model>/<year>/ (the same year)
    for u in mine:
        m = re.fullmatch(r'/cars/([^/]+)/(\d{4})/', u); n = re.fullmatch(r'/cars/([^/]+)/(\d{4})/', final[u])
        if m and n and m.group(2) == n.group(2): al[m.group(1)].add(n.group(1))
        m = re.fullmatch(r'/cars/([^/]+)/(\d{4})/([^/]+)/', u)   # one model's card pages: /cars/<model>/:y/<card>/ -> /cars/<model>/:y/#<anchor>
        if m and m.group(3) != 'advanced':
            a = final[u].partition('#')[2]
            cand.append((f'/cars/{m.group(1)}/:y/{m.group(3)}/', f'/cars/{m.group(1)}/:y/' + ('#' + a if a else '')))
    cand += [(f'/cars/{a}/:y/', f'/cars/{next(iter(ms))}/:y/') for a, ms in sorted(al.items()) if len(ms) == 1]
    info, rep = {}, []
    for src, dst in dict.fromkeys(cand):
        rx, _ = _rd58_rx(src)
        if any(rx.match(u) for u in real): rep.append((src, 'not used: matches a real page')); continue
        hit = {u for u in mine if rx.match(u)}
        ok = {u for u in hit if _rd58_apply(dst, rx.match(u)) == final[u]}   # one hop: the rule sends it straight to where it ends today
        info[(src, dst)] = (hit, ok)
    dyn, taken = [], set()
    while len(dyn) < RD58_DYN_MAX - 10:   # 10 placeholder rules left free for whoever needs one next
        best, gain = None, 2
        for k, (hit, ok) in info.items():
            if k in dyn or hit & taken: continue
            g = len(ok) - len(hit - ok)
            if g > gain: best, gain = k, g
        if not best: break
        dyn.append(best); taken |= info[best][0]
        rep.append((best[0], f'{len(info[best][1])} stubs' + (f', {len(info[best][0]) - len(info[best][1])} exceptions as static rules' if len(info[best][0]) > len(info[best][1]) else '')))
    covered = set().union(*(info[k][1] for k in dyn)) if dyn else set()
    static = sorted((u, final[u]) for u in mine if u not in covered)
    rep.append(('(Worker script)', f'{len(stubs) - len(mine)} stubs under {", ".join(RD58_WORKER)}'))
    return static, dyn, rep


def rd58_text(static, dyn):
    head = ('# Built file, do not edit: redir58.py (12-04 AdSense #8) writes it at the end of every build from the redirect stubs in docs/.\n'
            '# Every stub address answers with a 301 here (Cloudflare applies this before the file). Static rules first, then placeholder rules.\n')
    return head + ''.join(f'{a} {b} 301\n' for a, b in static) + ''.join(f'{a} {b} 301\n' for a, b in dyn)


def RD58_WRITE(out):
    stubs, real = rd58_scan(out)
    static, dyn, rep = rd58_rules(stubs, real)
    if len(static) > RD58_STATIC_MAX or len(dyn) > RD58_DYN_MAX:
        # over Cloudflare's limits: keep the most valuable rules (Cloudflare ignores the whole file when it is over), the rest stay stubs
        print(f'REDIRECTS OVER THE LIMIT: {len(static)} static (max {RD58_STATIC_MAX}), {len(dyn)} placeholder (max {RD58_DYN_MAX}): extra stubs stay meta refresh')
        static, dyn = static[:RD58_STATIC_MAX], dyn[:RD58_DYN_MAX]
    txt = rd58_text(static, dyn)
    with open(os.path.join(out, '_redirects'), 'w', encoding='utf-8', newline='\n') as fh: fh.write(txt)
    n = len(stubs)
    print(f'_redirects (redir58.py): {n} redirect stubs -> 301 | {len(static)} static rules + {len(dyn)} placeholder rules')
    return dict(stubs=n, static=len(static), dynamic=len(dyn), families=rep)


if __name__ == '__main__':
    d = next((a for a in sys.argv[1:] if not a.startswith('--')), 'docs')
    if '--write' in sys.argv: r = RD58_WRITE(d)
    else:
        s, re_ = rd58_scan(d); st, dy, r = rd58_rules(s, re_)
        print(f'{len(s)} stubs, {len(re_)} real pages -> {len(st)} static + {len(dy)} placeholder rules'); r = dict(families=r)
    for a, b in r['families']: print(f'  {a:45} {b}')
