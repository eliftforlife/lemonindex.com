// 12-01 EPN phase 1 (ebay_parts.py): count taps on the eBay parts buttons in GA4 ('ebay_click'), the same way support.js counts
// 'donate_click'. No personal data: the part, the page and the EPN customid already in the link. The link itself is never changed.
(function () {
  var ga4 = function (n, p, k) { k = k || 0; try { if (window.gtag) gtag('event', n, p); else if (k < 40) setTimeout(function () { ga4(n, p, k + 1); }, 250); } catch (e) {} };
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a.ebp-a'); if (!a) return;
    var cid = ''; try { cid = new URL(a.href).searchParams.get('customid') || ''; } catch (x) {}
    ga4('ebay_click', { ebay_part: a.getAttribute('data-part') || '', ebay_customid: cid, ebay_page: location.pathname, transport_type: 'beacon' });
  }, true);
})();
