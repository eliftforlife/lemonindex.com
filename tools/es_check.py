# 12-04 Spanish pilot check (i18n.py). For every English page that has a Spanish version and is built in docs/:
#   1. numbers: every number on the Spanish page must be a number on the English page, same count (visible text + alt/title/aria-label;
#      scripts and JSON-LD left out). Words change, numbers never.
#   2. coverage: English text with no rule (i18n/es.json, es_patterns.txt, glossary_es.json) -> the to-do list, most frequent first.
#   3. --write: rebuild docs/es/ from the English pages already in docs/ (no build needed after a word-list change).
#   4. --pairs FILE: every English -> Spanish line used, for a human / reviewer read.
# Usage: py tools/es_check.py [--write] [--pairs out.tsv] [--show 80]
import argparse, collections, html, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import i18n

OUT = os.path.join(ROOT, 'docs')
_SKIP = re.compile(r'<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->|<details class="lg".*?</details>', re.S)
_ATTRS = re.compile(r'\s(?:alt|title|aria-label|placeholder)="([^"]*)"')
_NUM = re.compile(r'\d+(?:[.,]\d+)*')
_DUPYEAR = re.compile(r'\b((?:19|20)\d\d) \1\b')


def numbers(doc):
    body = doc.split('<body', 1)[-1]
    t = _SKIP.sub(' ', body)
    vis = re.sub(r'<[^>]+>', '|', t)   # one piece per node: the "2024 2024" typo is collapsed inside one node / attribute only (two neighbouring nodes can both be a year)
    att = '|'.join(_ATTRS.findall(t))
    txt = ' '.join(_DUPYEAR.sub(lambda m: m.group(1), x) for x in html.unescape(vis + '|' + att).split('|'))   # English typo "the 2024 2024 Honda Accord" (Lemon Score aria-label): Spanish says the year once
    return collections.Counter(_NUM.findall(txt))


def pages():
    return i18n.es_pages(OUT)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); ap.add_argument('--pairs'); ap.add_argument('--missing'); ap.add_argument('--show', type=int, default=60)
    a = ap.parse_args()
    bad = []
    for p in pages():
        en = open(os.path.join(OUT, p.strip('/'), 'index.html'), encoding='utf-8').read()
        if a.write: i18n.write_es(OUT, p, en)
        es = i18n.es_doc(p, en) if not a.write else open(os.path.join(OUT, 'es', p.strip('/'), 'index.html'), encoding='utf-8').read()
        ne, ns = numbers(en), numbers(es)
        if ne != ns: bad.append((p, dict(ne - ns), dict(ns - ne)))
    print(f'Spanish pages checked: {len(pages())}' + (' (rewritten)' if a.write else ''))
    print('numbers identical to the English page:', 'ALL' if not bad else f'{len(pages()) - len(bad)} (differences below)')
    for p, lost, extra in bad[:30]: print(f'  {p}: only on English {lost} | only on Spanish {extra}')
    miss = sorted(i18n.STATS['missing'].items(), key=lambda x: -x[1])
    print(f'English text with no rule: {len(miss)} unique')
    for k, v in miss[:a.show]: print(f'  {v:4} | {k[:200]}')
    kept = sorted(i18n.STATS['kept'])
    print(f'One-word nodes kept as names: {len(kept)} (each must be a real name; an English word here needs a rule)')
    if a.show: print('  ' + ' '.join(kept))
    if a.missing:
        import json; json.dump(i18n.STATS['missing'], open(a.missing, 'w', encoding='utf-8'), ensure_ascii=False)
    if a.pairs:
        with open(a.pairs, 'w', encoding='utf-8') as fh:
            for k, v in sorted(i18n.STATS['pairs'].items()): fh.write(f'{k}\t{v}\n')
        print('pairs:', len(i18n.STATS['pairs']), '->', a.pairs)
    return 1 if bad else 0


if __name__ == '__main__': sys.exit(main())
