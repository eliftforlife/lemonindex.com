(() => {
const T = (s, a) => { const L = window.LI18N, r = (L && L.es && L.tbl[s]) || s; return a ? r.replace(/\{(\d)\}/g, (_, i) => a[i]) : r; };
const f = document.querySelector('form.fb-f'); if (!f) return;
const API = 'https://lemon-survey.elift08.workers.dev/feedback';
const msg = f.querySelector('textarea'), em = f.querySelector('input[type=email]'), hp = f.querySelector('.fb-hp'), st = f.querySelector('.fb-st'), btn = f.querySelector('button[type=submit]');
const say = (t, bad) => { st.textContent = t; st.classList.toggle('bad', !!bad); };
f.addEventListener('submit', async e => {
e.preventDefault();
const m = msg.value.trim(), mail = em ? em.value.trim() : '';
if (m.length < 2) { say(T('Type a message first.'), true); msg.focus(); return; }
if (mail && !(em.checkValidity && em.checkValidity())) { say(T('That email doesn’t look right. You can also leave it empty.'), true); em.focus(); return; }
btn.disabled = true; say(T('Sending…'));
try {
const r = await fetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ page: location.pathname, message: m.slice(0, 1000), email: mail, hp: hp ? hp.value : '' }) });
if (r.status === 429) { say(T('Too many messages for now. Try again in a minute.'), true); btn.disabled = false; return; }
if (!r.ok) throw new Error(r.status);
f.classList.add('sent'); f.querySelectorAll('.fb-in').forEach(x => { x.hidden = true; }); say(T('Thanks, we read every one.')); st.focus();
} catch (err) { say(T('That didn’t send. Please try again.'), true); btn.disabled = false; }
});
})();
