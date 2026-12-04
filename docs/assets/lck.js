(function () {
'use strict';
var on = false, n = null;
try { var t = JSON.parse(localStorage.getItem('li-store-token') || 'null'); on = !!(t && t.t && t.exp * 1000 > Date.now()); n = localStorage.getItem('li-lc-left'); } catch (e) {}
var okN = n != null && /^\d{1,4}$/.test(n);
Array.prototype.forEach.call(document.querySelectorAll('[data-lck]'), function (c) {
var b = c.querySelector('[data-lck-b]'), s = c.querySelector('[data-lck-n]'), l = c.querySelector('[data-lck-line]'), h = c.querySelector('[data-lck-left]');
if (on && b) b.textContent = 'Check a listing';
if (on && l) l.textContent = 'Check a listing' + (okN ? ' · ' + n + ' left' : '');
if (on && s && okN) { s.textContent = n + ' check' + (n === '1' ? '' : 's') + ' left'; s.hidden = false; }
if (on && h) { if (okN) h.textContent = n + ' check' + (n === '1' ? '' : 's') + ' left'; else h.hidden = true; }
});
})();
