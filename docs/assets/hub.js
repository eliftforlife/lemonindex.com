(function () {
function btn(p) { return document.querySelector('.mhb-b[href="#' + p.id + '"]'); }
function acc(el) { return !!(el && el.closest && el.closest('.mhb-acc')); }
function cards(keep) { document.querySelectorAll('.mhb-acc details.mhx[open]').forEach(function (d) { if (d !== keep) d.open = false; }); }
function set(p, on) {
p.classList.toggle('on', on); var b = btn(p); if (b) b.setAttribute('aria-expanded', on ? 'true' : 'false');
if (on) { var t = p.querySelector('.rla-tg[aria-expanded="false"]'); if (t) t.click(); if (acc(p)) cards(null); }
}
function only(p) { document.querySelectorAll('.mhb-p.on').forEach(function (x) { if (x !== p) set(x, false); }); }
function unhash(p) {
if (history.replaceState && location.hash === '#' + p.id) history.replaceState(null, '', location.pathname + location.search);
}
function panels() { document.querySelectorAll('.mhb-acc .mhb-p.on').forEach(function (x) { set(x, false); unhash(x); }); }
function reveal(el, at) {
var h = document.querySelector('header.gh'), t0 = performance.now(), stop = false;
var halt = function () { stop = true; };
['wheel', 'touchstart', 'keydown'].forEach(function (k) { addEventListener(k, halt, { once: true, passive: true }); });
var hb = function () { return h ? Math.max(0, h.getBoundingClientRect().bottom) : 0; };
var off = function () { return (at || el).getBoundingClientRect().top - hb() - 12; };
(function f() {
if (stop) return;
if (el.getBoundingClientRect().top < hb()) window.scrollBy(0, off());
if (performance.now() - t0 < 700) { requestAnimationFrame(f); return; }
if (el.getBoundingClientRect().top > innerHeight - 72) {
var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
window.scrollTo({ top: Math.max(0, scrollY + off()), behavior: reduce ? 'auto' : 'smooth' });
}
})();
}
function go() {
var h = decodeURIComponent((location.hash || '').slice(1)); if (!h) return;
var el = document.getElementById(h) || document.getElementById('p-' + h); if (!el) return;
var p = el.closest('.mhb-p'); if (p) { only(p); set(p, true); }
var i = el.closest('.mhb-i'); var d = i && i.querySelector('details.mhx'); if (d && !d.open) d.open = true;
if (p || i) setTimeout(function () { el.scrollIntoView({ block: 'start' }); }, 0);
}
document.addEventListener('click', function (e) {
var s = e.target.closest && e.target.closest('.mhb-acc details.mhx > summary');
if (s) {
var d = s.parentElement;
if (!d.open) { cards(d); panels(); reveal(s); }
return;
}
var b = e.target.closest && e.target.closest('.mhb-b'); if (!b) return;
var p = document.getElementById(b.getAttribute('href').slice(1)); if (!p) return;
e.preventDefault(); var on = !p.classList.contains('on'); only(p); set(p, on);
if (history.replaceState) history.replaceState(null, '', on ? '#' + p.id : location.pathname + location.search);
if (on && acc(p)) reveal(p, b.parentElement);
});
document.addEventListener('toggle', function (e) {
var d = e.target; if (!d.open || !d.matches || !d.matches('.mhb-acc details.mhx')) return;
cards(d); panels();
}, true);
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
window.addEventListener('hashchange', go);
})();
