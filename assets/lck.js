// 12-02 Listing Checker entry card (lck_card.py): signed in = "Check a listing" + the checks left that lc.js last saw. Reads localStorage only.
(function () {
  'use strict';
  var on = false, n = null;
  try { var t = JSON.parse(localStorage.getItem('li-store-token') || 'null'); on = !!(t && t.t && t.exp * 1000 > Date.now()); n = localStorage.getItem('li-lc-left'); } catch (e) {}
  if (!on) return;
  Array.prototype.forEach.call(document.querySelectorAll('[data-lck]'), function (c) {
    var b = c.querySelector('[data-lck-b]'), s = c.querySelector('[data-lck-n]'), l = c.querySelector('[data-lck-line]');
    if (b) b.textContent = 'Check a listing';
    // the year-page picture card: one line
    if (l) l.textContent = 'Check a listing' + (n != null && /^\d{1,4}$/.test(n) ? ' \u00b7 ' + n + ' left' : '');
    if (s && n != null && /^\d{1,4}$/.test(n)) { s.textContent = n + ' check' + (n === '1' ? '' : 's') + ' left'; s.hidden = false; }
  });
})();
