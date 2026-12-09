"""Re-export the live site from the "SK Studio Site V2" canvas files.

Usage: python3 tools/export.py <folder with the canvas .dc.html files> <dc-runtime.js>
Each canvas page ships with its real runtime (support.js), so tweaks,
animations, the project switcher and the book viewer all work live.
The "Live site home page" tweak on Home D picks which home becomes index.html.
"""
import re, sys, json, html, os, shutil

SRC, RUNTIME = sys.argv[1], sys.argv[2]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SITE = 'https://studio-pi-eight-18.vercel.app/'
HOMES = {'Home A — Splash': 'Main', 'Home B — Index': 'Home-Index', 'Home D — Split': 'Home-Split'}
PAGES = {'Main': 'home-a', 'Home-Index': 'home-b', 'Home-Split': 'home-d', 'Process': 'process',
         'Contact': 'contact', 'Resume': 'resume', 'Portfolios': 'portfolios'}
for f in os.listdir(SRC):
    if f.startswith('Work-') and f.endswith('.dc.html'):
        PAGES[f[:-8]] = 'work-' + f[5:-8].lower()
TITLES = {'process': 'Process', 'contact': 'Contact', 'resume': 'Resume', 'portfolios': 'Portfolios'}

def props(t):
    m = re.search(r"data-props=(\"([^\"]*)\"|'([^']*)')", t)
    return json.loads(html.unescape(m.group(2) if m.group(2) is not None else m.group(3)))

home_choice = props(open(os.path.join(SRC, 'Home-Split.dc.html')).read()).get('Live site home page', {}).get('default', 'Home D — Split')
HOME = HOMES.get(home_choice, 'Home-Split')

def head(slug, title):
    url = SITE if slug == 'index' else SITE + slug + '.html'
    desc = 'Skyler Kapel — graphic & brand design, industrial / product design, and product visualization.'
    return ('<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<meta name="description" content="{desc}">\n'
            '<link rel="icon" type="image/png" href="favicon.png">\n<link rel="apple-touch-icon" href="apple-touch-icon.png">\n'
            f'<meta property="og:type" content="website">\n<meta property="og:title" content="{title}">\n'
            f'<meta property="og:description" content="{desc}">\n<meta property="og:url" content="{url}">\n'
            f'<meta property="og:image" content="{SITE}og.png">\n<meta name="twitter:card" content="summary_large_image">\n'
            '<link rel="stylesheet" href="site.css">\n'
            + '<script>try{var n=(performance.getEntriesByType("navigation")[0]||{}).type,r=document.referrer,i=false;try{i=!!r&&new URL(r).origin===location.origin}catch(e){}if(n==="reload"||(!i&&n!=="back_forward"))document.documentElement.classList.add("sk-load")}catch(e){}</script>\n'
            + '<script src="site.js" defer></script>\n')

# menu: Art, then Fashion, then the rest shortest (top) to longest (bottom)
NAV_RE = re.compile(r'(<nav aria-label="Main" class="hn"[^>]*>\n)((?:<a class="nv"[^\n]*</a>\n)+)(</nav>)')
def sort_nav(t):
    def fix(m):
        links = re.findall(r'<a class="nv"[^\n]*</a>\n', m.group(2))
        name = lambda a: re.search(r'<span class="nv-s">([^<]*)</span>', a).group(1)
        key = lambda a: ({'Art': 0, 'Fashion': 1}.get(name(a), 2), len(name(a)))
        return m.group(1) + ''.join(sorted(links, key=key)) + m.group(3)
    return NAV_RE.sub(fix, t)

def convert(name, slug):
    t = open(os.path.join(SRC, name + '.dc.html')).read()
    # data fetched by pages (sitewide previews, Let's talk sync) must hit the real page files
    t = re.sub(r"fetch\('([A-Za-z0-9-]+)\.dc\.html'\)", lambda m: "fetch('" + PAGES.get(m.group(1), m.group(1)) + ".html')", t)
    def link(m):
        n, hash_ = m.group(1), m.group(2) or ''
        return 'href="' + ('index.html' if n in HOMES.values() else PAGES.get(n, n) + '.html') + hash_ + '"'
    # the home switcher button goes to the next home's own page, not the front page
    # the home switcher button was removed from the live site: strip it (and its CSS) so a re-export doesn't bring it back
    t = re.sub(r'<a class="hsw".*?</a>\n?', '', t, flags=re.S)
    t = re.sub(r'\.hsw\{[^\n]*?@media \(prefers-reduced-motion:reduce\)\{\.hsw\{animation:none;opacity:\.25\}\}', '', t)
    t = re.sub(r'href="([A-Za-z0-9-]+)\.dc\.html(#[^"]*)?"', link, t)
    t = t.replace('<script src="./support.js"></script>', '<script src="support.js"></script>')
    # Art is a main-menu page that lives in the repo (art.html), not in the canvas: add its menu link after Portfolios on every export
    if 'class="nv" href="art.html"' not in t:
        t = re.sub(r'(<a class="nv" href="portfolios\.html"[^>]*>.*?</a>\n)',
                   lambda m: m.group(1) + '<a class="nv" href="art.html"><span class="nv-s">Art</span><span class="nv-l c-yellow" aria-hidden="true"><span>Art&nbsp;Art&nbsp;Art&nbsp;Art&nbsp;Art&nbsp;Art&nbsp;</span></span></a>\n', t, count=1, flags=re.S)
    # Fashion is also a repo page (fashion.html): its menu link goes right after Art
    if 'class="nv" href="fashion.html"' not in t:
        t = re.sub(r'(<a class="nv" href="art\.html"[^>]*>.*?</a>\n)',
                   lambda m: m.group(1) + '<a class="nv" href="fashion.html"><span class="nv-s">Fashion</span><span class="nv-l c-lime" aria-hidden="true"><span>Fashion&nbsp;Fashion&nbsp;Fashion&nbsp;Fashion&nbsp;</span></span></a>\n', t, count=1, flags=re.S)
    # Work samples (Portfolios): lives in the repo, not the canvas. Re-insert it under the Portfolios title on every export
    if slug == 'portfolios' and 'id="work-samples"' not in t:
        ws = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work-samples-section.html')).read()
        t = re.sub(r'(>Portfolios</h1>\n</div>\n)', lambda m: m.group(1) + ws, t, count=1)
    t = sort_nav(t)
    title = 'Skyler Kapel — Design' if slug in ('index', 'home-a', 'home-b', 'home-d') else TITLES.get(slug, re.search(r'<title>([^<]*)</title>', t).group(1)) + ' — Skyler Kapel'
    t = re.sub(r'<title>[^<]*</title>', '<title>' + html.escape(title) + '</title>', t, count=1)
    t = t.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n' + head(slug, title), 1)
    return t

for name, slug in PAGES.items():
    open(os.path.join(OUT, slug + '.html'), 'w').write(convert(name, slug))
open(os.path.join(OUT, 'index.html'), 'w').write(convert(HOME, 'index'))
shutil.copy(RUNTIME, os.path.join(OUT, 'support.js'))
print('home page:', home_choice, '| pages:', len(PAGES) + 1)
