/* Each time the page is opened: asks GitHub for the list of projects, adds new ones, refreshes the dates and drops
   deleted ones. If GitHub can't be reached, the page simply stays as it was last built. Same rules as update.py. */
(async () => {
  const { accounts, hide } = window.CFG, KEY = 'uip.repos', FRESH = 10 * 60e3;
  const list = async () => {
    try { const c = JSON.parse(localStorage.getItem(KEY)); if (c && Date.now() - c.t < FRESH) return c.r; } catch (e) {}
    const r = [];
    for (const a of accounts) for (let p = 1; ; p++) {
      const x = await fetch(`https://api.github.com/users/${a}/repos?per_page=100&page=${p}`); if (!x.ok) throw new Error(x.status);
      const got = await x.json(); r.push(...got.map((g) => ({ n: g.name, o: g.owner.login, p: g.pushed_at, c: g.created_at, d: g.description, w: g.has_pages, x: g.fork || g.archived })));
      if (got.length < 100) break;
    }
    try { localStorage.setItem(KEY, JSON.stringify({ t: Date.now(), r })); } catch (e) {}
    return r;
  };
  const el = (t, c, s) => { const e = document.createElement(t); if (c) e.className = c; if (s) e.textContent = s; return e; };
  const pic = (src, c) => { const i = el('img', c); i.src = src; i.alt = ''; return i; };
  const date = (t, iso) => { const d = new Date(iso); t.dateTime = iso.slice(0, 10); t.textContent = 'Updated ' + d.toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Europe/London' }); };
  const section = (t) => /fiqh|aqeedah|aqidah|creed|hanafi|maliki|shafi|hanbali|compendium/i.test(t) ? 'books' : /\bmaths?\b|english|science|geography|history|computing|gcse|sats/i.test(t) && !/qur|islam|arabic|urdu/i.test(t) ? 'school' : /arabic|urdu|dictionary|language|grammar|vocab/i.test(t) ? 'lang' : 'quran';
  const short = (t) => { if (t.length <= 230) return t; const c = t.slice(0, 230), i = c.lastIndexOf('. '); return i > 60 ? c.slice(0, i + 1) : c.slice(0, c.lastIndexOf(' ')) + '…'; };
  async function add(r) {
    const url = `https://${r.o}.github.io/${r.n}/`, x = await fetch(url); if (!x.ok) return;
    const d = new DOMParser().parseFromString(await x.text(), 'text/html');
    const title = (d.title || '').split(/\s+[–—|]\s+/)[0].trim() || r.n.replace(/^-+|-+$/g, '').replace(/-/g, ' ');
    const m = d.querySelector('meta[name="description" i]'), blurb = short((m && m.content.trim()) || r.d || 'A new project.');
    const ic = d.querySelector('link[rel~="apple-touch-icon"]') || d.querySelector('link[rel~="icon"]'), href = ic && ic.getAttribute('href');
    const li = el('li'), a = el('a', 'gate auto qaa'), gw = el('span', 'gw'), g = el('span', 'gold'), n = el('span', 'in'), tx = el('span', 'txt'), t = el('time');
    li.dataset.repo = r.n; a.href = url; if (href && !href.startsWith('data:')) n.append(pic(new URL(href, url).href, 'mid')); else n.append(pic('img/lan-gold.webp', 'hang'));
    date(t, r.p); const hd = el('span', 'hd'), v = el('span', 'vis'); v.hidden = true; v.dataset.count = `/${r.n}/unique-visitors`; v.dataset.kind = 'visitor';
    hd.append(el('strong', '', title), v); tx.append(hd, el('span', 'd', blurb), t); g.append(n); gw.append(g); a.append(gw, tx); li.append(a);
    const s = document.querySelector(`[data-sec="${section(r.n + ' ' + title + ' ' + blurb)}"] ul`) || document.querySelector('[data-sec] ul'); s.append(li);
  }
  /* visitor numbers from GoatCounter, a few at a time and kept for 10 minutes; if it can't be reached the last built number stays */
  const VK = 'uip.visits'; let vc = {}; try { vc = JSON.parse(localStorage.getItem(VK)) || {}; } catch (e) {}
  async function visits(v) {
    const p = v.dataset.count; let c = vc[p];
    if (!c || Date.now() - c.t > FRESH) {
      const day = String(Math.floor(Date.now() / 18e5) % 28 + 1).padStart(2, '0');   // GoatCounter keeps answers for hours; a new start date gets a fresh one
      const r = await fetch(`https://zax1972.goatcounter.com/counter/${encodeURIComponent(p)}.json?start=2026-11-${day}`); if (!r.ok && r.status !== 404) return;
      c = vc[p] = { t: Date.now(), n: +String((await r.json()).count || 0).replace(/\D/g, '') || 0 };
      try { localStorage.setItem(VK, JSON.stringify(vc)); } catch (e) {}
    }
    if (!c.n && !('always' in v.dataset)) return;
    v.textContent = `👁️ ${c.n.toLocaleString('en-GB')} ${v.dataset.kind}${c.n === 1 ? '' : 's'}`; v.hidden = false;
  }
  async function count(list) { const q = [...list]; await Promise.all([0, 1, 2].map(async () => { while (q.length) try { await visits(q.shift()); } catch (e) {} })); }
  count(document.querySelectorAll('[data-count]'));
  let repos; try { repos = await list(); } catch (e) { return; }
  const live = new Map(repos.filter((r) => !r.x).map((r) => [r.n, r])); if (!live.size) return;
  const have = new Set();
  document.querySelectorAll('li[data-repo]').forEach((li) => { const r = live.get(li.dataset.repo); have.add(li.dataset.repo); if (r) date(li.querySelector('time'), r.p); else li.remove(); });
  for (const r of [...live.values()].filter((r) => r.w && !have.has(r.n) && !hide.includes(r.n)).sort((a, b) => a.c < b.c ? -1 : 1)) { try { await add(r); count(document.querySelectorAll(`li[data-repo="${r.n}"] [data-count]`)); } catch (e) {} }
})();
