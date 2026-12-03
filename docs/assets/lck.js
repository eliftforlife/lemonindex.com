// 12-02 Listing Checker entry card (lck_card.py): signed in = "Check a listing" + the checks left that lc.js last saw. Reads localStorage only.
// r9: the home card is "Check a listing" + two buttons. "Paste listing" reads the clipboard (the phone asks first) and hands the text to
// /listing-check/ through the draft lc.js keeps; "Add screenshot" shrinks up to 3 screenshots here and hands them over in sessionStorage.
(function () {
  'use strict';
  var on = false, n = null;
  try { var t = JSON.parse(localStorage.getItem('li-store-token') || 'null'); on = !!(t && t.t && t.exp * 1000 > Date.now()); n = localStorage.getItem('li-lc-left'); } catch (e) {}
  var okN = n != null && /^\d{1,4}$/.test(n);
  Array.prototype.forEach.call(document.querySelectorAll('[data-lck]'), function (c) {
    var b = c.querySelector('[data-lck-b]'), s = c.querySelector('[data-lck-n]'), l = c.querySelector('[data-lck-line]');
    if (on && b) b.textContent = 'Check a listing';
    // the year-page picture card: one line
    if (on && l) l.textContent = 'Check a listing' + (okN ? ' · ' + n + ' left' : '');
    if (on && s && okN) { s.textContent = n + ' check' + (n === '1' ? '' : 's') + ' left'; s.hidden = false; }
    wireHome(c);
  });
  function go(car) { try { if (car) sessionStorage.setItem('li-lc-go', 'car'); } catch (e) {} location.href = '/listing-check/' + (car ? '' : '#paste'); }
  function draft(text) { try { localStorage.setItem('li-lc-draft', JSON.stringify({text: text, f: {}})); } catch (e) {} }
  function wireHome(c) {
    var p = c.querySelector('[data-lch-paste]'), f = c.querySelector('[data-lch-shot]');
    if (p) p.addEventListener('click', function (e) {
      if (!(navigator.clipboard && navigator.clipboard.readText)) return;           // the link opens the text box
      e.preventDefault();
      navigator.clipboard.readText().then(function (t) {
        t = String(t || '').slice(0, 4000);
        if (t.trim().length < 25) return go(false);
        draft(t); go(true);                                                    // a new listing: the old draft's fields are dropped
      }).catch(function () { go(false); });
    });
    if (f) f.addEventListener('change', function () {
      var files = Array.prototype.slice.call(f.files || [], 0, 3); f.value = '';
      files = files.filter(function (x) { return /^image\/(jpeg|png|webp)$/.test(x.type); });
      if (!files.length) return;
      var lab = c.querySelector('[data-lch-shot-l]'); if (lab) lab.textContent = 'Getting it ready…';
      Promise.all(files.map(shrink)).then(function (ims) {
        try { sessionStorage.setItem('li-lc-shots', JSON.stringify(ims)); } catch (e) { ims = ims.slice(0, 1); try { sessionStorage.setItem('li-lc-shots', JSON.stringify(ims)); } catch (e2) {} }
        draft(''); go(true);
      }).catch(function () { if (lab) lab.textContent = 'Try another screenshot'; });
    });
  }
  // the same shrink lc.js uses: <= 1600 px on the long side, JPEG, under 2 MB. Read as a data: URL (the site's CSP allows data: images, not blob:)
  function shrink(file) {
    return new Promise(function (ok, no) {
      var rd = new FileReader(), im = new Image();
      rd.onload = function () { im.src = rd.result; };
      rd.onerror = function () { no(new Error('read')); };
      im.onload = function () {
        var s = Math.min(1, 1600 / Math.max(im.naturalWidth, im.naturalHeight)), w = Math.max(1, Math.round(im.naturalWidth * s)), h = Math.max(1, Math.round(im.naturalHeight * s));
        var cv = document.createElement('canvas'); cv.width = w; cv.height = h;
        var x = cv.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, w, h); x.drawImage(im, 0, 0, w, h);
        for (var q = 0.8; q >= 0.4; q -= 0.1) { var d = cv.toDataURL('image/jpeg', q).split(',')[1]; if (d && d.length * 3 / 4 <= 2 * 1024 * 1024) return ok({type: 'image/jpeg', data: d}); }
        no(new Error('big'));
      };
      im.onerror = function () { no(new Error('load')); };
      rd.readAsDataURL(file);
    });
  }
})();
