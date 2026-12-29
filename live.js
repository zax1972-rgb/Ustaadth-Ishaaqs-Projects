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
  const section = (t) => /fiqh|aqeedah|aqidah|creed|hanafi|maliki|shafi|hanbali|compendium/i.test(t) ? 'books' : /arabic|urdu|dictionary|language|grammar|vocab/i.test(t) ? 'lang' : 'quran';
  const short = (t) => { if (t.length <= 230) return t; const c = t.slice(0, 230), i = c.lastIndexOf('. '); return i > 60 ? c.slice(0, i + 1) : c.slice(0, c.lastIndexOf(' ')) + '…'; };
  async function add(r) {
    const url = `https://${r.o}.github.io/${r.n}/`, x = await fetch(url); if (!x.ok) return;
    const d = new DOMParser().parseFromString(await x.text(), 'text/html');
    const title = (d.title || '').split(/\s+[–—|]\s+/)[0].trim() || r.n.replace(/^-+|-+$/g, '').replace(/-/g, ' ');
    const m = d.querySelector('meta[name="description" i]'), blurb = short((m && m.content.trim()) || r.d || 'A new project.');
    const ic = d.querySelector('link[rel~="apple-touch-icon"]') || d.querySelector('link[rel~="icon"]'), href = ic && ic.getAttribute('href');
    const li = el('li'), a = el('a', 'gate auto qaa'), gw = el('span', 'gw'), g = el('span', 'gold'), n = el('span', 'in'), tx = el('span', 'txt'), t = el('time');
    li.dataset.repo = r.n; a.href = url; n.append(pic('img/lan-gold.webp', 'hang')); if (href && !href.startsWith('data:')) n.append(pic(new URL(href, url).href, 'mid'));
    date(t, r.p); tx.append(el('strong', '', title), el('span', 'd', blurb), t); g.append(n); gw.append(g); a.append(gw, tx); li.append(a);
    const s = document.querySelector(`[data-sec="${section(r.n + ' ' + title + ' ' + blurb)}"] ul`) || document.querySelector('[data-sec] ul'); s.append(li);
  }
  let repos; try { repos = await list(); } catch (e) { return; }
  const live = new Map(repos.filter((r) => !r.x).map((r) => [r.n, r])); if (!live.size) return;
  const have = new Set();
  document.querySelectorAll('li[data-repo]').forEach((li) => { const r = live.get(li.dataset.repo); have.add(li.dataset.repo); if (r) date(li.querySelector('time'), r.p); else li.remove(); });
  for (const r of [...live.values()].filter((r) => r.w && !have.has(r.n) && !hide.includes(r.n)).sort((a, b) => a.c < b.c ? -1 : 1)) { try { await add(r); } catch (e) {} }
})();
