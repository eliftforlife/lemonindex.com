(() => {
const d = document.querySelector('details.lg'); if (!d) return;
const ls = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } };
document.addEventListener('click', e => { if (d.open && !d.contains(e.target)) d.open = false; });
addEventListener('keydown', e => { if (e.key === 'Escape' && d.open) { d.open = false; d.querySelector('summary').focus(); } });
const sh = d.closest('header.gh-moto') && document.querySelector('#gh-sheet .gh-sheet-in');
if (sh) {
const r = document.createElement('div'); r.className = 'lg-row'; r.setAttribute('aria-label', 'Language');
d.querySelectorAll('.lg-o').forEach(o => r.appendChild(o.cloneNode(true)));
sh.insertBefore(r, sh.firstChild);
}
document.querySelectorAll('.lg-o').forEach(a => a.addEventListener('click', () => ls('li-lang', a.dataset.lang)));
if (d.dataset.lang !== 'en' || ls('li-lang') || ls('li-lang-offer')) return;
const nl = (navigator.languages && navigator.languages[0]) || navigator.language || '';
if (!/^es\b/i.test(nl)) return;
const es = d.querySelector('.lg-o[data-lang="es"]'); if (!es) return;
ls('li-lang-offer', '1');
const b = document.createElement('div'); b.className = 'lg-offer'; b.setAttribute('role', 'region'); b.setAttribute('aria-label', 'Español'); b.lang = 'es';
const f = es.querySelector('svg'); if (f) b.appendChild(f.cloneNode(true));
const t = document.createElement('span'); t.textContent = '¿Prefieres español?'; b.appendChild(t);
const a = document.createElement('a'); a.href = es.getAttribute('href'); a.textContent = 'Ver en español'; if (es.rel) a.rel = es.rel;
a.addEventListener('click', () => ls('li-lang', 'es')); b.appendChild(a);
const x = document.createElement('button'); x.type = 'button'; x.setAttribute('aria-label', 'Cerrar'); x.textContent = '×';
x.addEventListener('click', () => { b.remove(); ls('li-lang', 'en'); }); b.appendChild(x);
document.body.appendChild(b);
})();
