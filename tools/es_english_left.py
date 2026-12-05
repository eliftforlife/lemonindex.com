# English left inside Spanish text: text nodes of docs/es pages outside lang="en" zones with 2+ English function words. py tools/es_english_left.py [out.json] [maxpages]
import os, re, sys, json, collections, html
from html.parser import HTMLParser
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EW = re.compile(r'\b(the|and|with|that|this|your|from|than|when|are|is|not|only|its|by|you|was|have|my|sell|sells|for|of|if|or)\b')
VOID = {'br','img','input','meta','link','hr','source','wbr','col','area','base','embed','param','track'}
class P(HTMLParser):
    def __init__(s): super().__init__(convert_charrefs=True); s.st = []; s.out = []; s.skip = 0
    def handle_starttag(s, t, a):
        if t in VOID: return
        d = dict(a); s.st.append((t, d.get('lang'))); 
        if t in ('script', 'style', 'textarea', 'code') : s.skip += 1
    def handle_endtag(s, t):
        for i in range(len(s.st) - 1, -1, -1):
            if s.st[i][0] == t:
                if t in ('script', 'style', 'textarea', 'code'): s.skip -= 1
                del s.st[i:]; break
    def handle_data(s, d):
        if s.skip or any(l == 'en' for _, l in s.st): return
        x = re.sub(r'\s+', ' ', d).strip()
        if len(x.split()) >= 3 and len(EW.findall(x.lower())) >= 2: s.out.append(x)
c = collections.Counter(); n = 0
lim = int(sys.argv[2]) if len(sys.argv) > 2 else 10**9
for dp, _, fs in os.walk(os.path.join(ROOT, 'docs', 'es')):
    if 'index.html' in fs and n < lim:
        n += 1; p = P(); p.feed(open(os.path.join(dp, 'index.html'), encoding='utf-8').read())
        for x in p.out: c[re.sub(r'\d[\d,]*', '{n}', x)] += 1
print(n, 'pages;', len(c), 'unique English-looking nodes')
if len(sys.argv) > 1: json.dump(c, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False)
for k, v in c.most_common(40): print(v, '|', k[:150])
