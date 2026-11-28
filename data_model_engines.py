# 11-27: data/engines_<model id>.json (tabbed.py's Years / Engines chart) for any model, from data/engine_specs/<model id>.json.
# Generalises data_civic_engines.py (the Civic keeps its own script: its groups were checked by hand on 11-10).
#   py data_model_engines.py honda-accord            -> data/engines_honda-accord.json (+ the engine pictures, when there are cutouts)
#   py data_model_engines.py honda-accord --check    -> print the groups and every disagreement, write nothing
# The spec holds what Wikipedia says (engine codes, and the US model years each engine was used in, with the article it came from) and,
# for 1984 on, a rule that finds the engine in EPA fueleconomy.gov's vehicles.csv (displacement, cylinders, turbo, hybrid type).
# Years: before 1984 (EPA has no data) = Wikipedia's years; 1984 on = only the years EPA lists inside Wikipedia's window, so every year
# traces back to a source ("years_from" says which). A Wikipedia year EPA doesn't list is left out and printed.
# Pictures: covers cut out by '3 Lemon Index/engine images test/model_covers.py' (<img_dir>-<group id>.png in covers_regular/cut),
# saved as WebP in assets/engines/<img_dir>/. No cutout = no picture: tabbed.py then shows the group without one (the YouTube badge only).
import csv, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EPA_URL = 'https://www.fueleconomy.gov/feg/download.shtml'
COV = r'C:\Users\elift\Desktop\Eliftforlife youtube\3 Lemon Index\engine images test\covers_regular\cut'
CSV = [os.path.join(HERE, 'data', 'cache', 'vehicles.csv'), os.environ.get('LEMON_EPA_CSV', ''),
       r'C:\Users\elift\Code\lemonindex-site\data\cache\vehicles.csv']   # git-ignored cache: a worktree reads the main checkout's copy


def epa_rows(spec):
    path = next((p for p in CSV if p and os.path.exists(p)), None)
    if not path: raise SystemExit('no vehicles.csv (EPA download, data/cache/vehicles.csv)')
    mk, mre = spec['epa']['make'], re.compile(spec['epa']['model'])
    return [v for v in csv.DictReader(open(path, encoding='utf-8', errors='replace')) if v['make'] == mk and mre.search(v['model'])]


def matches(v, r):
    try: d, c = float(v['displ'] or 0), int(float(v['cylinders'] or 0))
    except ValueError: return False
    turbo = v['tCharger'] in ('T', 'TRUE', '1') or re.search(r'turbo|trbo', v['eng_dscr'], re.I) is not None   # EPA writes the 1980s turbodiesels '(DSL,TRBO)'
    return (abs(d - r['displ']) < 0.051 and c == r['cyl'] and turbo == bool(r.get('turbo'))
            and (v['atvType'] or '') in r.get('atv', ['']) and (not r.get('dscr') or re.search(r['dscr'], v['eng_dscr'])))


def build(fid, check=False):
    spec = json.load(open(os.path.join(HERE, 'data', 'engine_specs', fid + '.json'), encoding='utf-8'))
    rows = epa_rows(spec); out, notes, claimed = [], [], {}
    for g in spec['groups']:
        w0, w1 = g['wiki']['years']; wy = set(range(w0, w1 + 1))
        ey = set()
        if g.get('epa'):
            for v in rows:
                y = int(v['year'])
                if y in wy and matches(v, g['epa']): ey.add(y); claimed.setdefault(id(v), []).append(g['id'])
        pre = sorted(y for y in wy if y < 1984)
        miss = sorted(y for y in wy if y >= 1984 and y not in ey)
        if miss: notes.append(f"{g['id']}: Wikipedia years EPA doesn't list (left out): {miss}")
        if not g.get('epa') and any(y >= 1984 for y in wy): notes.append(f"{g['id']}: no EPA rule for its 1984+ years")
        years = sorted(set(pre) | ey)
        if not years: notes.append(f"{g['id']}: no years at all (left out)"); continue
        d = {k: g[k] for k in ('id', 'name', 'code', 'size') if k in g}
        d['years'] = years; d['note'] = g['note']
        d['src'] = list(dict.fromkeys(g['wiki']['src'] + ([EPA_URL] if ey else [])))
        d['years_from'] = {k: v for k, v in (('wikipedia', pre), ('epa', sorted(ey))) if v}
        cut = os.path.join(COV, f"{spec['img_dir']}-{g['id']}.png")
        if os.path.exists(cut) and not check:
            from PIL import Image
            od = os.path.join(HERE, 'assets', 'engines', spec['img_dir']); os.makedirs(od, exist_ok=True)
            im = Image.open(cut).convert('RGBA'); im.thumbnail((640, 640)); name = f'{fid}-{g["id"]}-engine.webp'
            im.save(os.path.join(od, name), 'WEBP', quality=82, method=6)
            d['img'] = {'src': f'/assets/engines/{spec["img_dir"]}/{name}', 'w': im.width, 'h': im.height}
        out.append(d)
    # every EPA row of the model should land in exactly one group (a row in none = an engine the spec is missing)
    for v in rows:
        n = claimed.get(id(v), [])
        if len(n) != 1: notes.append(f"EPA {v['year']} {v['model']} {v['displ']} L {v['cylinders']} cyl {v['atvType'] or 'gas'} '{v['eng_dscr']}': in {n or 'no group'}")
    for g in out: print(f"{g['id']:16} {g['code']:32} {g['years'][0]}-{g['years'][-1]} ({len(g['years'])} yrs)  from {', '.join(f'{k} {len(v)}' for k, v in g['years_from'].items())}{'  +img' if g.get('img') else ''}")
    for n in sorted(set(notes)): print('NOTE', n)
    if not check:
        json.dump(out, open(os.path.join(HERE, 'data', f'engines_{fid}.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print(len(out), 'groups,', sum(1 for d in out if d.get('img')), 'with images ->', f'data/engines_{fid}.json')
    return out


if __name__ == '__main__':
    if len(sys.argv) < 2: raise SystemExit(__doc__ or 'py data_model_engines.py <model id> [--check]')
    build(sys.argv[1], '--check' in sys.argv)
