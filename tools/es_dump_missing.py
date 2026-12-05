# dump every English string with no Spanish rule on the Spanish-scope pages: py tools/es_dump_missing.py out.json [model ...]
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import i18n
out = sys.argv[1]; only = set(sys.argv[2:])
for p in i18n.es_pages(os.path.join(ROOT, 'docs')):
    if only and not any(f'/{m}/' in p or p == '/' for m in only): continue
    i18n.es_doc(p, open(os.path.join(ROOT, 'docs', p.strip('/'), 'index.html'), encoding='utf-8').read())
json.dump(i18n.STATS['missing'], open(out, 'w', encoding='utf-8'), ensure_ascii=False)
print(len(i18n.STATS['missing']), 'missing,', i18n.STATS['pages'], 'pages')
