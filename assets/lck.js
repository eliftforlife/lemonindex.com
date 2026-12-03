// 12-02 Listing Checker entry card (lck_card.py): signed in = "Check a listing" + the checks left that lc.js last saw. Reads localStorage only.
// 12-03: the home card is one card in the kinds-of-car grid that opens /listing-check/ (r9's Paste / Add screenshot buttons are gone).
(function () {
  'use strict';
  var on = false, n = null;
  try { var t = JSON.parse(localStorage.getItem('li-store-token') || 'null'); on = !!(t && t.t && t.exp * 1000 > Date.now()); n = localStorage.getItem('li-lc-left'); } catch (e) {}
  var okN = n != null && /^\d{1,4}$/.test(n);
  Array.prototype.forEach.call(document.querySelectorAll('[data-lck]'), function (c) {
    var b = c.querySelector('[data-lck-b]'), s = c.querySelector('[data-lck-n]'), l = c.querySelector('[data-lck-line]'), h = c.querySelector('[data-lck-left]');
    if (on && b) b.textContent = 'Check a listing';
    // the year-page picture card: one line
    if (on && l) l.textContent = 'Check a listing' + (okN ? ' · ' + n + ' left' : '');
    if (on && s && okN) { s.textContent = n + ' check' + (n === '1' ? '' : 's') + ' left'; s.hidden = false; }
    // 12-03 the home grid card: "Paste or screenshot it." + the checks left (the "5 free checks" only fits someone who hasn't signed up)
    if (on && h) { if (okN) h.textContent = n + ' check' + (n === '1' ? '' : 's') + ' left'; else h.hidden = true; }
  });
})();
