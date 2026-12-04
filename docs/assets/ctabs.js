(() => {
const P = { trucks: '/trucks/', suvs: '/suvs/', cars: '/sedans/', minivans: '/minivans/', performance: '/performance/', supercars: '/supercars/', electric: '/electric/', jdm: '/jdm/' };
const k = new URLSearchParams(location.search).get('type');
if (k && P[k]) location.replace(P[k] + location.hash);
})();
(() => {
const grid = document.querySelector('.cgrid'), navs = [...document.querySelectorAll('.ctabs, .hk, .hkon')]; if (!navs.length || !grid) return;
const nav = navs[0], bar = grid.querySelector('.hkon'), cards = document.querySelector('.hk');
const T = { all: '', trucks: 'tk', suvs: 'sv', cars: 'cr', minivans: 'mv', performance: 'p', supercars: 's', electric: 'e', jdm: 'j' };
const BODY = { tk: 1, sv: 1, cr: 1, mv: 1 };
const set = (k, push) => {
if (!(k in T)) k = 'all';
const t = T[k]; grid.dataset.tab = k;
navs.forEach(n => n.querySelectorAll('a[data-type]').forEach(a => { if (a.dataset.type === k) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); }));
if (bar) {
const c = cards && cards.querySelector(`a[data-type="${k}"]`);
bar.hidden = k === 'all'; bar.querySelector('[data-hkname]').textContent = c ? c.dataset.name : '';
}
grid.querySelectorAll('.mb').forEach(mb => {
let n = 0;
mb.querySelectorAll('.mc').forEach(c => {
const tags = (c.dataset.t || '').split(' '), dup = c.classList.contains('mc-dup');
const on = !t ? !dup : BODY[t] ? tags.includes(t) && !dup && !c.classList.contains('mc-nd') : tags.includes(t);
c.hidden = !on; if (on) n++;
});
mb.hidden = !n;
});
grid.querySelectorAll('.ctn[data-for]').forEach(p => { p.hidden = p.dataset.for !== k; });
grid.querySelectorAll('[data-hide]').forEach(x => { x.hidden = !!t && x.dataset.hide.split(' ').includes(t); });
const soon = grid.querySelector('.mb-soon'); if (soon) soon.hidden = !!t;
if (push) history.replaceState(null, '', k === 'all' ? location.pathname : location.pathname + '?type=' + k);
hdr(k);
};
const HL = [...document.querySelectorAll('header.gh .gh-links a, header.gh .gh-sheet a')].map(a => [a, a.getAttribute('aria-current'), new URL(a.href, location.href)]);
const hdr = k => {
const own = HL.some(([, , u]) => u.pathname === '/' && u.searchParams.get('type') === k);
HL.forEach(([a, was, u]) => {
const t = u.pathname === '/' ? u.searchParams.get('type') : null;
const on = own ? t === k : was;
if (on) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
});
};
const to = bar || nav;
navs.forEach(n => n.addEventListener('click', e => {
const a = e.target.closest('a[data-type]'); if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
const h = a.getAttribute('href') || ''; if (h !== '/' && !h.includes('?type=')) return;
e.preventDefault(); set(a.dataset.type, true);
if (n === cards) (a.dataset.type === 'all' ? grid : to).scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
}));
const k0 = new URLSearchParams(location.search).get('type') || location.hash.slice(1) || 'all';
set(k0, false);
if (k0 in T && k0 !== 'all' && !location.hash) requestAnimationFrame(() => to.scrollIntoView({ block: 'start' }));
})();
