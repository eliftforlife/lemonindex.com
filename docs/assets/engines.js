(() => {
const g = document.getElementById('aegrid'), q = document.getElementById('aeq'), cnt = document.getElementById('aen'); if (!g || !q) return;
const nav = g.querySelector('.ae6'), pans = [...g.querySelectorAll('.ae6-pn')];
const fold = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9.]+/g, ' ').replace(/ \./g, ' ').trim();
const span = t => { const m = String(t || '').match(/(\d{4})(?:\D+(\d{2,4}))?/); if (!m) return null; const a = +m[1]; let b = m[2] ? +m[2] : a; if (b < 100) b += Math.floor(a / 100) * 100; return [a, b]; };
const cards = [...g.querySelectorAll('.aec')].map(el => ({ el, href: el.getAttribute('href') || '', k: (el.dataset.k || '').split(' '), yr: span(el.dataset.yr) }));
const has = k => pans.some(p => p.dataset.type === k);
let cur = 'all';
const view = k => {
cur = has(k) ? k : 'all';
if (nav) nav.hidden = cur !== 'all';
pans.forEach(p => { p.hidden = p.dataset.type !== cur; });
};
const run = () => {
const raw = fold(q.value), ym = raw.match(/\b(19|20)\d{2}\b/), yy = ym ? +ym[0] : 0;
const sides = raw.replace(/\b(19|20)\d{2}\b/g, ' ').split(/\s(?:vs|versus|or|v)\s/).map(x => x.split(' ').filter(Boolean)).filter(x => x.length);
const on = !!(sides.length || yy), seen = new Set(); let n = 0;
g.classList.toggle('ae6-q', on);
cards.forEach(c => {
let show = true;
if (on) {
show = (!sides.length || sides.some(ws => ws.every(x => c.k.some(k => k.startsWith(x))))) && (!yy || !c.yr || (c.yr[0] <= yy && yy <= c.yr[1])) && !seen.has(c.href);
if (show) { seen.add(c.href); n++; }
}
c.el.hidden = !show;
});
if (on) {
if (nav) nav.hidden = true;
pans.forEach(p => { p.hidden = !p.querySelector('.aec:not([hidden])'); });
} else view(cur);
g.querySelector('.aenone').hidden = !on || n > 0;
cnt.innerHTML = on ? `<b>${n}</b> engine${n === 1 ? '' : 's'} match` : '';
};
const fromUrl = () => new URLSearchParams(location.search).get('type') || 'all';
const smooth = () => matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
g.addEventListener('click', e => {
const a = e.target.closest('a[data-type]'); if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
const k = a.dataset.type; if (k !== 'all' && !has(k)) return;
e.preventDefault();
q.value = '';
view(k); run();
history.pushState(null, '', k === 'all' ? location.pathname : location.pathname + '?type=' + k);
g.scrollIntoView({ block: 'start', behavior: smooth() });
});
window.addEventListener('popstate', () => { view(fromUrl()); run(); });
q.addEventListener('input', run);
q.addEventListener('keydown', e => {
if (e.key !== 'Enter') return; e.preventDefault();
const c = cards.find(x => !x.el.hidden && !x.el.closest('.ae6-pn').hidden && x.el.href); if (c) location.href = c.el.href;
});
const p = new URLSearchParams(location.search);
view(fromUrl());
if (p.get('q')) q.value = p.get('q');
run();
if (cur !== 'all' && !p.get('q')) requestAnimationFrame(() => g.scrollIntoView({ block: 'start' }));
})();
