(function () {
var id = (document.currentScript && document.currentScript.dataset.ads) || 'ca-pub-6568065738106248';
function go() {
var s = document.createElement('script');
s.async = true; s.crossOrigin = 'anonymous';
s.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + id;
document.head.appendChild(s);
}
if (document.readyState === 'complete') setTimeout(go, 0); else addEventListener('load', function () { setTimeout(go, 0); });
})();
