// 12-02 DIY owner tips (diy_tips.py): the "Done this on your <car>? Share a tip" row inside each DIY job card opens a tap form;
// it posts to the lemon-survey Worker (POST /diy), which checks it (rules + AI, worker/diy_lib.js) and keeps only approved tips.
// Approved tips are baked into the page at build time (data/diy_owner.json); the page itself never reads the database.
(() => {
  const T = (s, a) => { const L = window.LI18N, r = (L && L.es && L.tbl[s]) || s; return a ? r.replace(/\{(\d)\}/g, (_, i) => a[i]) : r; };   // 12-04 Spanish: i18n_js.js loads only on /es/ pages; English falls through unchanged
  const W = 'https://lemon-survey.elift08.workers.dev';
  const ERR = { taps: T('Tap an answer for all three questions.'), length: T('Tips need at least 10 characters (280 max).'), job: T('You already shared a tip on this job. Thanks!'),
    day: T('That’s 10 tips today. Come back tomorrow.'), limit: T('Too many tries. Wait a minute and try again.'), busy: T('Lots of tips today. Try again tomorrow.'),
    vpn: T('Tips can’t be sent from a VPN or data-center network.'), human: T('The human check didn’t go through. Try again.') };
  const track = (n, p) => { try { if (window.gtag) window.gtag('event', n, p); } catch (e) {} };
  const el = (t, c, txt) => { const e = document.createElement(t); if (c) e.className = c; if (txt != null) e.textContent = txt; return e; };

  let tsReady = null;
  const loadTs = TS => { if (!TS || tsReady) return; tsReady = new Promise(res => {
    window.onDtTs = () => res(true);
    const s = document.createElement('script'); s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?onload=onDtTs&render=explicit'; s.async = true; s.onerror = () => res(false); document.head.appendChild(s);
  }); };
  const token = async (box, form) => {
    const TS = box.dataset.ts; if (!TS) return ''; loadTs(TS); if (!(await tsReady) || !window.turnstile) return '';
    return new Promise(res => {
      let done = false; const fin = t => { if (!done) { done = true; res(t || ''); } }; setTimeout(() => fin(''), 120000);
      if (form._wid == null) form._wid = turnstile.render(form.querySelector('.dt-ts'), { sitekey: TS, theme: 'light', size: 'flexible', appearance: 'interaction-only', execution: 'execute', callback: fin, 'error-callback': () => fin('') });
      else turnstile.reset(form._wid);
      turnstile.execute(form._wid);
    });
  };

  const setOpen = (box, on) => { const f = box.querySelector('.dt-f'), b = box.querySelector('.dt-open'); f.hidden = !on; b.setAttribute('aria-expanded', String(on)); };
  document.addEventListener('click', e => {
    const tp = e.target.closest('.dt-tip');   // v2: a tip shows 2 lines; a tap opens (and closes) the rest
    if (tp) { tp.setAttribute('aria-expanded', String(tp.getAttribute('aria-expanded') !== 'true')); return; }
    const b = e.target.closest('.dt-open'); if (!b) return;
    const box = b.closest('.dt'), on = box.querySelector('.dt-f').hidden;
    setOpen(box, on); box.querySelector('.dt-msg').hidden = true;
    if (on) { loadTs(box.dataset.ts); track('diy_tip_open', { job: box.dataset.job }); }
  });
  document.addEventListener('submit', async e => {
    const form = e.target; if (!form.matches || !form.matches('.dt-f')) return;
    e.preventDefault();
    const box = form.closest('.dt'), msg = box.querySelector('.dt-msg'), btn = form.querySelector('.dt-go');
    const say = (t, ok) => { msg.textContent = t; msg.hidden = false; msg.className = 'dt-msg' + (ok ? ' ok' : ''); };
    const v = n => (form.querySelector(`input[name="${n}"]:checked`) || {}).value || '';
    const text = form.elements.text.value.replace(/\s+/g, ' ').trim();
    msg.hidden = true;
    if (!v('diff') || !v('mins') || !v('again')) return say(ERR.taps);
    if (text && text.length < 10) return say(ERR.length);
    btn.disabled = true; btn.textContent = T('Checking…');
    try {
      const t = await token(box, form);
      const body = { fid: box.dataset.fid, gen: box.dataset.gen, job: box.dataset.job, year: +box.dataset.y || null, diff: +v('diff'), mins: v('mins'), again: v('again'), text, hp: form.elements.website.value, t };
      const r = await fetch(`${W}/diy`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const j = await r.json().catch(() => ({}));
      if (j.error || !j.ok) say(ERR[j.error] || T('Couldn’t send it. Try again in a minute.'));
      else if (j.status === 'rejected') say(j.reason || T('It didn’t pass the check.'));
      else {
        setOpen(box, false); form.reset(); box.querySelector('.dt-open').hidden = true; track('diy_tip_sent', { job: box.dataset.job, status: j.status });
        say(j.status === 'pending' ? T('Thanks! Your tip shows after a quick check.') : j.tip ? T('Thanks! Your tip is up.') : T('Thanks! Your answers are counted.'), true);
        if (j.tip) {   // show it at the top of this card's tips right away
          let list = box.querySelector('.dt-tips');
          if (!list) { list = el('div', 'dt-tips'); box.insertBefore(list, box.querySelector('.dt-open')); box.insertBefore(el('p', 'dt-lab', T('Owner tips, not instructions')), list); }
          const tp = el('button', 'dt-tip dt-new'); tp.type = 'button'; tp.setAttribute('aria-expanded', 'true'); tp.append(el('span', '', j.tip.text)); list.prepend(tp);
        }
      }
    } catch (err) { say(T('Couldn’t send it. Check your connection and try again.')); }
    btn.disabled = false; btn.textContent = T('Share');
  });
})();
