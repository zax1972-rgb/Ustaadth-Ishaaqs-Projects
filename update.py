"""Rebuilds index.html from the public repositories on GitHub. Run by .github/workflows/update.yml, which GitHub starts a few times a day.
live.js does the same in the visitor's browser each time the page is opened, so new projects show straight away.

projects.json holds the chosen names, blurbs, pictures and order. A repository that is not in it is added by itself
once its website is switched on, using the site's own title, description and icon.
"""
import html, json, os, re, sys, urllib.error, urllib.request
from datetime import datetime
from urllib.parse import quote, urljoin
from zoneinfo import ZoneInfo

cfg = json.load(open('projects.json', encoding='utf-8'))
try: seen = json.load(open('seen.json', encoding='utf-8'))
except FileNotFoundError: seen = {}

def get(url, api=False):
    h = {'User-Agent': 'projects-page'}
    if api and os.environ.get('GH_TOKEN'): h['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return r.read(3_000_000).decode('utf-8', 'replace')

def repos():
    if os.environ.get('REPOS_FILE'): return json.load(open(os.environ['REPOS_FILE']))
    out = []
    for a in cfg['accounts']:
        page = 1
        while True:
            got = json.loads(get(f'https://api.github.com/users/{a}/repos?per_page=100&page={page}', True))
            out += got
            if len(got) < 100: break
            page += 1
    return out

def attr(tag, name):
    m = re.search(rf'\b{name}\s*=\s*("([^"]*)"|\'([^\']*)\')', tag, re.I)
    return html.unescape(m[2] if m[2] is not None else m[3]).strip() if m else ''

def site(url):
    """title, description and icon of a live website"""
    t = get(url)
    m = re.search(r'<title[^>]*>(.*?)</title>', t, re.I | re.S)
    title = ' '.join(html.unescape(m[1]).split()) if m else ''
    desc = next((attr(x, 'content') for x in re.findall(r'<meta[^>]+>', t, re.I) if attr(x, 'name').lower() == 'description'), '')
    links = [x for x in re.findall(r'<link[^>]+>', t, re.I) if 'icon' in attr(x, 'rel').lower()]
    links.sort(key=lambda x: 'apple' not in attr(x, 'rel').lower())
    icon = urljoin(url, attr(links[0], 'href')) if links and not attr(links[0], 'href').startswith('data:') else ''
    return title, desc, icon

def readme(owner, repo, branch):
    """first ordinary paragraph of the README"""
    try: t = get(f'https://raw.githubusercontent.com/{owner}/{repo}/{branch}/README.md')
    except (urllib.error.URLError, TimeoutError): return ''
    for p in re.split(r'\n\s*\n', t):
        p = ' '.join(p.split())
        if p and p[0] not in '#-*|<>`![0123456789':
            return re.sub(r'[*`]|\[([^\]]*)\]\([^)]*\)', lambda m: m[1] or '', p)
    return ''

def short(t, n=230):
    if len(t) <= n: return t
    cut = t[:n]
    return cut[:cut.rfind('. ') + 1] if '. ' in cut[60:] else cut[:cut.rfind(' ')] + '…'

def pretty(title, repo):
    return re.split(r'\s+[–—|]\s+', title)[0].strip() or repo.strip('-').replace('-', ' ')

def section(text):
    t = text.lower()
    if re.search(r'fiqh|aqeedah|aqidah|creed|hanafi|maliki|shafi|hanbali|compendium', t): return 'books'
    if re.search(r'\bmaths?\b|english|science|geography|history|computing|gcse|sats', t) and not re.search(r'qur|islam|arabic|urdu', t): return 'school'
    if re.search(r'arabic|urdu|dictionary|language|grammar|vocab', t): return 'lang'
    return 'quran'

e = lambda t: html.escape(t, quote=True)
img = lambda n, c='', w=300, h=300: f'<img class="{c}" src="img/{n}.webp" alt="" width="{w}" height="{h}" loading="lazy">'
def word(t, c='ar', lang='ar'): return f'<span class="cap"><span class="{c}" lang="{lang}" dir="rtl">{t}</span></span>'
FRUIT = '<span class="fruits">' + ''.join(img(f) for f in ('grape', 'apple', 'banana', 'orange', 'pear', 'cherry')) + '</span>'
ART = {
    'til': img('menu-scene-portrait', 'fill low') + img('tilaawah', 'mid'),
    'deeds': img('tree', 'tree') + FRUIT,
    'deen': img('gar6', 'fill top', 540, 960) + '<span class="cap">' + img('title-ar', 'cal', 684, 280) + '</span>',
    'qaa': img('lan-gold', 'hang') + word('ا ب ت', 'letters'),
    'arb': img('apple', 'mid') + word('تُفَّاحَةٌ', 'word'),
    'wehr': img('bg_library', 'fill shelf', 1200, 675) + img('lan-gold', 'hang') + word('قاموس'),
    'tok': img('tok', 'fill', 660, 908),
    'iraab': img('iraab', 'fill', 660, 908),
    'orchard': img('orchard-real', 'fill', 480, 660),
    'nahw': img('nahw', 'fill nahwpic') + word('الهداية في النحو'),
    'urdu': img('lan-gold', 'hang') + word('اردو', 'ur', 'ur'),
    'urdupics': img('urdu-masjid', 'mid') + word('مسجد', 'ur', 'ur'),
}
def art(p):
    if p.get('art') in ART: return p['art'], ART[p['art']]
    if p.get('art'): return 'book', img(p['art'], 'fill top', 540, 960) + (word(e(p['ar'])) if p.get('ar') else '')
    if p.get('icon'): return 'auto qaa', f'<img class="mid" src="{e(p["icon"])}" alt="" loading="lazy">'
    return 'book', img('gar7', 'fill top', 540, 960)

def visits(path):
    """how many visitors GoatCounter has for a path; None if it can't be reached"""
    # GoatCounter keeps each answer for hours; a start date that changes (always before the sites began) gets a fresh one
    day = int(datetime.now().timestamp() // 1800) % 28 + 1
    try: return int(re.sub(r'\D', '', json.loads(get(f'https://zax1972.goatcounter.com/counter/{quote(path, safe="")}.json?start=2026-11-{day:02}'))['count']) or 0)
    except urllib.error.HTTPError as err: return 0 if err.code == 404 else None
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError): return None

def badge(path, kind, n, always):
    text = f'{n:,} {kind}{"" if n == 1 else "s"}' if n is not None else ''
    return f'<span class="vis" data-count="{e(path)}" data-kind="{kind}"{" data-always" if always else ""}{"" if n or (always and n is not None) else " hidden"}>{"👁️ " + text if text else ""}</span>'

def when(iso):
    d = datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(ZoneInfo('Europe/London'))
    return f'<time datetime="{d:%Y-%m-%d}">Updated {d.day} {d:%B %Y}</time>'

def card(p):
    c, pic = art(p)
    return (f'<li data-repo="{e(p["repo"])}"><a class="gate {c}" href="{e(p["url"])}"><span class="gw"><span class="gold"><span class="in">{pic}</span></span></span>'
            f'<span class="txt"><span class="hd"><strong>{e(p["name"])}</strong>{p["badge"]}</span><span class="d">{e(p["blurb"])}</span>{when(p["pushed"])}</span></a></li>')

live = {r['name']: r for r in repos() if not r.get('private') and not r.get('fork') and not r.get('archived')}
if not live: sys.exit('GitHub returned no repositories, so the page is left as it was.')

known = {p['repo']: p for p in cfg['projects']}
order = [n for n in known if n in live] + sorted((n for n in live if n not in known and n not in cfg['hide']), key=lambda n: live[n]['created_at'])
cards, new_seen = [], {}
for name in order:
    r = live[name]; owner = r['owner']['login']; url = f'https://{owner}.github.io/{name}/'
    p = dict(known.get(name, {}), repo=name, url=url, pushed=r['pushed_at'])
    old = seen.get(name)
    try: title, desc, icon = site(url)
    except (urllib.error.URLError, TimeoutError) as err:
        if not old or getattr(err, 'code', 0) == 404:
            print('not shown, website is not on:', name); continue
        title, desc, icon = old['title'], old['desc'], old.get('icon', '')  # brief outage
    if name in known:
        # the chosen words stay until the project changes its own title or description
        base = {'title': old.get('base_title', old['title']), 'desc': old.get('base_desc', old['desc'])} if old else {'title': title, 'desc': desc}
        if title and title != base['title']: p['name'] = pretty(title, name)
        if desc and desc != base['desc']: p['blurb'] = short(desc)
        new_seen[name] = {'title': title, 'desc': desc, 'icon': icon, 'base_title': base['title'], 'base_desc': base['desc']}
    else:
        p['name'] = pretty(title, name)
        p['blurb'] = short(desc or r.get('description') or (old or {}).get('readme') or readme(owner, name, r['default_branch']) or 'A new project.')
        p['icon'] = icon
        p['section'] = section(' '.join((name, title, p['blurb'])))
        new_seen[name] = {'title': title, 'desc': desc, 'icon': icon}
        print('added by itself:', name, '->', p['section'])
    path = p.get('count', f'/{name}/unique-visitors')
    n = visits(path)
    if n is None and old: n = old.get('n')
    new_seen[name]['n'] = n
    p['badge'] = badge(path, p.get('counts', 'visitor'), n, name in known)
    cards.append(p)
if not cards: sys.exit('No websites answered, so the page is left as it was.')

out = ''
for key, title in cfg['sections'].items():
    mine = [card(p) for p in cards if p['section'] == key]
    if not mine and key != 'quran': continue
    extra = open('inspire.html', encoding='utf-8').read().replace('<!--COUNT-->', badge('/inspire/visitors', 'visitor', visits('/inspire/visitors'), True)) if key == 'quran' and 'inspire' in live else ''
    out += f'<section class="{key}" data-sec="{key}"><h2>{title}</h2>\n<ul>\n' + '\n'.join(mine) + f'\n</ul>\n{extra}</section>\n'
open('index.html', 'w', encoding='utf-8').write(open('template.html', encoding='utf-8').read().replace('<!--PROJECTS-->', out).replace('/*CFG*/', json.dumps({'accounts': cfg['accounts'], 'hide': cfg['hide']})))
json.dump(new_seen, open('seen.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(cards), 'projects on the page')
