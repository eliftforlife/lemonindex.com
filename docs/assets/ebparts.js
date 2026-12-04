(function () {
var ga4 = function (n, p, k) { k = k || 0; try { if (window.gtag) gtag('event', n, p); else if (k < 40) setTimeout(function () { ga4(n, p, k + 1); }, 250); } catch (e) {} };
document.addEventListener('click', function (e) {
var a = e.target.closest && e.target.closest('a.ebp-a'); if (!a) return;
var cid = ''; try { cid = new URL(a.href).searchParams.get('customid') || ''; } catch (x) {}
ga4('ebay_click', { ebay_part: a.getAttribute('data-part') || '', ebay_customid: cid, ebay_page: location.pathname, transport_type: 'beacon' });
}, true);
})();
