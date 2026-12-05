(function () {
'use strict';
var T = function (s, a) { var L = window.LI18N, r = (L && L.es && L.tbl[s]) || s; return a ? r.replace(/\{(\d)\}/g, function (_, i) { return a[i]; }) : r; };
var on = false, n = null;
try { var t = JSON.parse(localStorage.getItem('li-store-token') || 'null'); on = !!(t && t.t && t.exp * 1000 > Date.now()); n = localStorage.getItem('li-lc-left'); } catch (e) {}
var okN = n != null && /^\d{1,4}$/.test(n);
Array.prototype.forEach.call(document.querySelectorAll('[data-lck]'), function (c) {
var b = c.querySelector('[data-lck-b]'), s = c.querySelector('[data-lck-n]'), l = c.querySelector('[data-lck-line]'), h = c.querySelector('[data-lck-left]');
if (on && b) b.textContent = T('Check a listing');
if (on && l) l.textContent = T('Check a listing') + (okN ? T(' · {0} left', [n]) : '');
if (on && s && okN) { s.textContent = n === '1' ? T('{0} check left', [n]) : T('{0} checks left', [n]); s.hidden = false; }
if (on && h) { if (okN) h.textContent = n === '1' ? T('{0} check left', [n]) : T('{0} checks left', [n]); else h.hidden = true; }
});
})();
