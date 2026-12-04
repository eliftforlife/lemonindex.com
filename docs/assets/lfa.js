(function () {
var boxes = [].slice.call(document.querySelectorAll('.lfa-sc'));
var go = function (box) {
if (box._lfa) return; var c = box.querySelector('.b.cur'); if (!c || !box.clientHeight) return;
box.scrollTop = Math.max(0, c.offsetTop - box.clientHeight / 2 + c.offsetHeight / 2); box._lfa = 1;
};
var all = function () { boxes.forEach(go); };
if (boxes.length) {
all();
document.addEventListener('click', function () { setTimeout(all, 60); }, true);
window.addEventListener('hashchange', function () { setTimeout(all, 60); });
if ('IntersectionObserver' in window) { var io = new IntersectionObserver(function () { all(); }); boxes.forEach(function (b) { io.observe(b); }); }
}
var esc = function (s) { return String(s).replace(/[&<>"]/g, function (ch) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]; }); };
document.querySelectorAll('form.lfa-yp').forEach(function (f) {
var A = f.getAttribute('data-a'), B = f.getAttribute('data-b'), out = f.querySelector('output'), sF = f.elements.f, sT = f.elements.t;
var rows = [].slice.call(document.querySelectorAll('.yrs .yr[data-a]'));
if (!sF || !sT || !rows.length) return;
f.addEventListener('submit', function (e) { e.preventDefault(); });
var near = function (sel, y) {
var best = null; [].forEach.call(sel.options, function (o) { if (best === null || Math.abs(+o.value - y) < Math.abs(+best - y)) best = o.value; });
if (best !== null) sel.value = best;
};
function run(user) {
var lo = Math.min(+sF.value, +sT.value), hi = Math.max(+sF.value, +sT.value), wa = 0, wb = 0, sa = 0, sb = 0, n = 0;
rows.forEach(function (r) {
var y = +r.getAttribute('data-y'), on = y >= lo && y <= hi && !r.hasAttribute('data-p');
r.classList.toggle('lfa-on', !!user && on);
if (!on) return;
var a = +r.getAttribute('data-a'), b = +r.getAttribute('data-b'); n++; sa += a; sb += b; if (a < b) wa++; else if (b < a) wb++;
if (user) { var d = r.closest('details'); if (d) d.open = true; }
});
if (!user) { out.innerHTML = 'Pick the model years you&#39;re shopping to see who wins for just those years.'; return; }
if (!n) { out.textContent = 'No scored years in that range.'; return; }
var ma = Math.round(sa / n), mb = Math.round(sb / n), span = lo === hi ? String(lo) : lo + '–' + hi;
var close = Math.abs(ma - mb) <= Math.max(ma, mb) * 0.08, aw = ma < mb;
var avg = (n > 1 ? 'Average Lemon Index for those years: ' : 'Lemon Index: ') + esc(A) + ' ' + ma + ', ' + esc(B) + ' ' + mb + ' (100 = average car, lower is better).';
out.innerHTML = close
? '<b>' + span + ': too close to call.</b> ' + esc(A) + ' had fewer complaints per car sold in ' + wa + ' of ' + n + ', ' + esc(B) + ' in ' + wb + '. ' + avg
: '<b>' + span + ': ' + esc(aw ? A : B) + ' wins.</b> Fewer complaints per car sold in ' + (aw ? wa : wb) + ' of ' + n + ' year' + (n === 1 ? '' : 's') + '. ' + avg;
}
sF.addEventListener('change', function () { run(true); });
sT.addEventListener('change', function () { run(true); });
var m = location.hash.match(/^#y((?:19|20)\d\d)(?:-((?:19|20)\d\d))?$/);
if (m) {
var a = +m[1], b = m[2] ? +m[2] : +m[1];
if (!m[2]) { a -= 1; b += 1; }
near(sF, Math.min(a, b)); near(sT, Math.max(a, b)); run(true);
var h = document.getElementById('your-years'); if (h) h.scrollIntoView({ block: 'start' });
} else run(false);
});
})();
