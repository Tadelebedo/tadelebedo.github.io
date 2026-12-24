"""Builds /blog/ from GitHub Discussions.

A post is a discussion in the category "Announcements" (or "Blog") written by the owner of the repository.
Title = headline, text = post. A title that starts with "Draft:" stays off the website.
Comments and reactions are shown by giscus, which reads and writes the same discussion.
"""
import datetime, hashlib, html, io, json, os, pathlib, re, sys, unicodedata, urllib.parse, urllib.request

from bs4 import BeautifulSoup, Comment

REPO = os.environ.get('GITHUB_REPOSITORY', 'Tadelebedo/tadelebedo.github.io')
OWNER, NAME = REPO.split('/')
BASE = 'https://tadelebedo.github.io/'
ME = 'Tadele Bedo Gelete'
EMAIL = 'tadele.bedo@haramaya.edu.et'
CATEGORIES = {'announcements', 'blog'}
ROOT = pathlib.Path(os.environ.get('BLOG_ROOT', '.'))
OUT = ROOT / 'blog'
IMG = OUT / 'img'
e = html.escape

QUERY = '''query($o:String!,$n:String!,$c:String){repository(owner:$o,name:$n){id discussions(first:50,after:$c,orderBy:{field:CREATED_AT,direction:DESC}){
pageInfo{hasNextPage endCursor} nodes{number title bodyHTML bodyText createdAt lastEditedAt url author{login} category{id slug}}}}}'''


def fetch():
    """All discussions, newest first. Any error stops the run, so a bad answer can never empty the blog."""
    if os.environ.get('BLOG_FIXTURE'):
        return json.load(open(os.environ['BLOG_FIXTURE']))
    nodes, cursor, repo_id = [], None, None
    while True:
        req = urllib.request.Request('https://api.github.com/graphql', headers={
            'Authorization': 'bearer ' + os.environ['GITHUB_TOKEN'], 'Content-Type': 'application/json', 'User-Agent': 'blog'},
            data=json.dumps({'query': QUERY, 'variables': {'o': OWNER, 'n': NAME, 'c': cursor}}).encode())
        ans = json.load(urllib.request.urlopen(req, timeout=60))
        if ans.get('errors'):
            sys.exit('GitHub answered with an error: ' + json.dumps(ans['errors']))
        r = ans['data']['repository']
        repo_id = r['id']
        nodes += r['discussions']['nodes']
        if not r['discussions']['pageInfo']['hasNextPage']:
            return {'repo_id': repo_id, 'nodes': nodes}
        cursor = r['discussions']['pageInfo']['endCursor']


def slugify(title, number):
    s = unicodedata.normalize('NFKD', title).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'[^a-z0-9]+', '-', s.replace("'", '')).strip('-')
    if len(s) > 70:
        s = s[:70].rsplit('-', 1)[0]
    return s if len(s) > 2 else f'post-{number}'


KEEP = {'p', 'br', 'hr', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'li', 'blockquote', 'pre', 'code', 'em', 'strong', 'b', 'i', 'del', 's', 'sub', 'sup',
        'a', 'img', 'table', 'thead', 'tbody', 'tr', 'th', 'td', 'div', 'span', 'details', 'summary', 'kbd', 'section', 'input', 'figure', 'figcaption'}
ATTR = {'a': {'href', 'id'}, 'img': {'src', 'alt', 'width', 'height', 'loading'}, 'th': {'align'}, 'td': {'align'}, 'ol': {'start'},
        'input': {'type', 'checked', 'disabled'}, 'li': {'id'}}
used_images = set()


def save_image(src):
    """Copy a picture into the site. GitHub's own links to uploaded pictures stop working after a few minutes."""
    from PIL import Image, ImageOps
    m = re.search(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}', src)
    key = m[0] if m else hashlib.sha1(src.split('?')[0].encode()).hexdigest()[:20]
    IMG.mkdir(parents=True, exist_ok=True)
    have = sorted(IMG.glob(key + '.*'))
    if not have:
        raw = urllib.request.urlopen(urllib.request.Request(src, headers={'User-Agent': 'blog'}), timeout=60).read()
        im = Image.open(io.BytesIO(raw))
        if im.format == 'GIF' and getattr(im, 'n_frames', 1) > 1:
            path = IMG / (key + '.gif')
            path.write_bytes(raw)
        else:
            icc = im.info.get('icc_profile')
            im = ImageOps.exif_transpose(im)      # turn phone photos the right way up; location data is dropped
            im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
            im.thumbnail((1600, 2400))
            path = IMG / (key + '.webp')
            im.save(path, 'WEBP', quality=84, method=4, icc_profile=icc or b'')
        have = [path]
    used_images.add(have[0].name)
    with Image.open(have[0]) as im:
        return 'img/' + have[0].name, im.size


def is_upload(src):
    host = re.match(r'https://([^/]+)/', src)
    return bool(host) and (host[1].endswith('.githubusercontent.com') or host[1] == 'github.com')


def clean(body):
    """Keep plain content only. Returns html, first picture, whether there are equations."""
    s = BeautifulSoup(body, 'html.parser')
    maths = False
    for c in s.find_all(string=lambda t: isinstance(t, Comment)):
        c.extract()
    for t in s.find_all(['svg', 'script', 'style', 'iframe', 'object', 'form', 'button', 'clipboard-copy']):
        t.decompose()
    for t in s.find_all('math-renderer'):
        maths = True
        show = t.get_text().strip().startswith('$$')
        t.name, t.attrs = ('div' if show else 'span'), {'class': ['math']}
    for t in s.select('a.anchor'):
        t.decompose()
    for t in s.find_all('h1'):
        t.name = 'h2'
    first = None
    for t in list(s.find_all(True)):
        if t.name not in KEEP:
            t.unwrap()
            continue
        cls = [c for c in t.get('class', []) if c == 'math' or c == 'highlight' or c.startswith('pl-') or c == 'footnotes']
        t.attrs = {k: v for k, v in t.attrs.items() if k in ATTR.get(t.name, ())}
        if cls:
            t['class'] = cls
        elif t.name == 'div':
            t.unwrap()
            continue
        if t.name == 'a' and not re.match(r'(https?:|mailto:|#)', t.get('href', '#')):
            href = t.get('href', '')
            t['href'] = 'https://github.com' + href if href.startswith('/') else '#'
        if t.name == 'input' and t.get('type') != 'checkbox':
            t.decompose()
    for im in s.find_all('img'):
        src = im.get('src', '')
        if not src.startswith('https://'):
            im.decompose()
            continue
        if is_upload(src):
            want = im.get('width')
            local, (w, h) = save_image(src)
            im['src'] = '../' + local
            if want and str(want).isdigit() and int(want) < w:
                h, w = round(h * int(want) / w), int(want)
            im['width'], im['height'] = w, h
        if (im.get('alt') or '').strip().lower() in ('image', 'img', 'photo'):
            im['alt'] = ''
        im['loading'] = 'lazy' if first else 'eager'
        first = first or im['src']
        a = im.parent
        if a is not None and a.name == 'a' and len(a.find_all(True)) == 1 and not a.get_text(strip=True):
            a.unwrap()          # GitHub links each picture to a copy that expires
    for t in s.find_all('table'):
        t.wrap(s.new_tag('div', attrs={'class': 'tb'}))
    return str(s), first, maths


def summary(text, n=155):
    text = re.sub(r'\s+', ' ', re.sub(r'https?://\S+', '', text or '')).strip()
    if len(text) <= n:
        return text
    return text[:n].rsplit(' ', 1)[0].rstrip(',;:.–- ') + '…'


def nobreak(t):
    """Keeps names such as Sentinel-2 on one line."""
    return re.sub(r'\b[A-Za-z]+-\d+\w*', r'<span class="nb">\g<0></span>', t)


def opening(body, fallback):
    """The text from the first real paragraph on, without picture captions (a paragraph all in italics), code or tables."""
    s = BeautifulSoup(body, 'html.parser')
    text = [p.get_text(' ', strip=True) for p in s.find_all('p')
            if not p.find_parent(['blockquote', 'li', 'td', 'th']) and not (p.find('em') and p.get_text(strip=True) == p.find('em').get_text(strip=True))]
    return re.sub(r'\s+([.,;:!?)])', r'\1', ' '.join(t for t in text if t)) or fallback


def when(iso):
    return datetime.datetime.fromisoformat(iso.replace('Z', '+00:00'))


def day(iso):
    d = when(iso) + datetime.timedelta(hours=3)          # East Africa Time
    return f'{d.day} {d:%B %Y}'


ICON = re.search(r'<link rel="icon"[^>]*>', (ROOT / 'index.html').read_text())[0]


def head(title, desc, url, ld, up, kind='article', image=None, extra=''):
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{e(title)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{kind}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{e(image or BASE + 'sat/share.jpg')}"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0c4350">
{ICON}
<link rel="alternate" type="application/atom+xml" title="Blog by {ME}" href="{BASE}blog/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap">
<link rel="stylesheet" href="{up}studies/study.css"><link rel="stylesheet" href="{up}blog/blog.css">{extra}
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')}</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav"><nav class="w" aria-label="Main"><a href="{up}"><b translate="no">{ME}</b></a><ul><li><a href="{up}blog/">Blog</a></li><li><a href="{up}studies/">Studies</a></li><li><a href="{up}#publications">Publications</a></li><li><a href="{up}#contact">Contact</a></li></ul></nav></header>
'''


def foot(up):
    return (f'<footer class="by"><div class="w"><p>Written by <a href="{up}">{ME}</a>, who teaches and researches GIS and remote sensing at Haramaya University, '
            f'Ethiopia. Views here are his own. <a href="{up}blog/feed.xml">Follow by RSS</a></p></div></footer>\n</body>\n</html>\n')


MATHS = '''
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/katex.min.css" integrity="sha384-5TcZemv2l/9On385z///+d7MSYlvIEw9FuZTIdZ14vJLqWphw7e7ZPuOiCHJcFCP" crossorigin="anonymous">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/katex.min.js" integrity="sha384-cMkvdD8LoxVzGF/RPUKAcvmm49FQ0oxwDF3BGKtDXcEc+T1b2N+teh/OJfpU0jr6" crossorigin="anonymous"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/contrib/auto-render.min.js" integrity="sha384-hCXGrW6PitJEwbkoStFjeJxv+fSOOQKOPbJxSfM6G5sWZjAyWhXiTIIAmQqnlLlh" crossorigin="anonymous" onload="document.querySelectorAll('.math').forEach(function(m){renderMathInElement(m,{delimiters:[{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}]})})"></script>'''

PERSON = {'@type': 'Person', '@id': BASE + '#person', 'name': ME, 'url': BASE}


def crumbs(items):
    return {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': n, 'item': u} for i, (n, u) in enumerate(items, 1)]}


def main():
    data = fetch()
    slugs_file = OUT / 'posts.json'
    slugs = json.loads(slugs_file.read_text()) if slugs_file.exists() else {}
    posts = []
    for d in data['nodes']:
        title = d['title'].strip()
        if (d['author'] or {}).get('login', '').lower() != OWNER.lower() or d['category']['slug'] not in CATEGORIES or re.match(r'draft\b', title, re.I):
            continue
        n = str(d['number'])
        if n not in slugs:                          # an address never changes once a post is out, even if the title does
            s = slugify(title, n)
            slugs[n] = s if s not in slugs.values() else f'{s}-{n}'
        body, pic, maths = clean(d['bodyHTML'])
        words = len(re.findall(r'\w+', d['bodyText'] or ''))
        posts.append(dict(d, title=title, slug=slugs[n], body=body, pic=pic, maths=maths, minutes=max(1, round(words / 200)),
                          desc=summary(opening(body, d['bodyText'])) or title, link=f"{BASE}blog/{slugs[n]}/"))
    posts.sort(key=lambda p: p['createdAt'], reverse=True)

    live = {p['slug'] for p in posts}
    OUT.mkdir(exist_ok=True)
    for old in OUT.iterdir():                       # remove pages of deleted posts
        if old.is_dir() and old.name != 'img' and old.name not in live and (old / 'index.html').exists():
            (old / 'index.html').unlink()
            old.rmdir()
    if IMG.exists():
        for f in IMG.iterdir():
            if f.name not in used_images:
                f.unlink()

    for i, p in enumerate(posts):
        pic = p['pic'] and (p['pic'].replace('../', BASE + 'blog/', 1) if p['pic'].startswith('../') else p['pic'])
        ld = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'BlogPosting', '@id': p['link'] + '#post', 'headline': p['title'], 'description': p['desc'], 'url': p['link'], 'mainEntityOfPage': p['link'],
             'datePublished': p['createdAt'], 'dateModified': p['lastEditedAt'] or p['createdAt'], 'image': pic or BASE + 'sat/share.jpg', 'author': PERSON},
            crumbs([(ME, BASE), ('Blog', BASE + 'blog/'), (p['title'], p['link'])])]}
        edited = f', updated {day(p["lastEditedAt"])}' if p['lastEditedAt'] and day(p['lastEditedAt']) != day(p['createdAt']) else ''
        newer, older = (posts[i - 1] if i else None), (posts[i + 1] if i + 1 < len(posts) else None)
        more = ''.join(f'<li>{lab}: <a href="../{q["slug"]}/">{e(q["title"])}</a></li>' for lab, q in (('Newer', newer), ('Older', older)) if q)
        mail = f'mailto:{EMAIL}?subject=' + urllib.parse.quote('Comment on: ' + p['title'])
        o = head(p['title'], p['desc'], p['link'], ld, '../../', image=pic, extra=MATHS if p['maths'] else '') + f'''<main id="main"><article><div class="head"><div class="w"><p class="crumb"><a href="../">Blog</a></p><h1 dir="auto">{nobreak(e(p['title']))}</h1><p class="when"><time datetime="{p['createdAt']}">{day(p['createdAt'])}</time>{edited}, {p['minutes']} min read</p></div></div>
<div class="w"><div class="txt post" dir="auto">{p['body']}</div></div></article>
<section class="talk" aria-labelledby="talk"><div class="w"><h2 id="talk">Reactions and comments</h2><p>Pick a reaction or write a comment below. You sign in with a free GitHub account. If you don’t have one, <a href="{mail}">email your comment</a> instead.</p>
<div class="gis"><script src="https://giscus.app/client.js" data-repo="{REPO}" data-repo-id="{data['repo_id']}" data-category-id="{p['category']['id']}" data-mapping="number" data-term="{p['number']}" data-reactions-enabled="1" data-emit-metadata="0" data-input-position="top" data-theme="{BASE}blog/giscus.css" data-lang="en" data-loading="lazy" crossorigin="anonymous" async></script></div>
<p class="alt"><a href="{p['url']}">Open this discussion on GitHub</a></p></div></section>
''' + (f'<nav class="more" aria-label="Other posts"><div class="w"><h2>Other posts</h2><ul>{more}</ul></div></nav>\n' if more else '') + '</main>\n' + foot('../../')
        (OUT / p['slug']).mkdir(exist_ok=True)
        (OUT / p['slug'] / 'index.html').write_text(o)

    t, desc = f'Blog by {ME}', 'Notes on GIS, remote sensing and machine learning from Ethiopia: methods, tools, teaching and field experience.'
    ld = {'@context': 'https://schema.org', '@graph': [{'@type': 'Blog', 'url': BASE + 'blog/', 'name': t, 'description': desc, 'author': PERSON,
          'blogPost': [{'@type': 'BlogPosting', 'headline': p['title'], 'url': p['link'], 'datePublished': p['createdAt']} for p in posts[:30]]}, crumbs([(ME, BASE), ('Blog', BASE + 'blog/')])]}
    rows = ''.join(f'''<li{' class="pic"' if p['pic'] else ''}><div><h2 dir="auto"><a href="{p['slug']}/">{nobreak(e(p['title']))}</a></h2><p class="d"><time datetime="{p['createdAt']}">{day(p['createdAt'])}</time>, {p['minutes']} min read</p><p dir="auto">{e(p['desc'])}</p></div>'''
                   + (f'<img src="{e(p["pic"].replace("../", "", 1) if p["pic"].startswith("../") else p["pic"])}" alt="" loading="lazy">' if p['pic'] else '') + '</li>' for p in posts)
    o = head(t, desc, BASE + 'blog/', ld, '../', 'website') + f'''<main id="main"><div class="head"><div class="w"><h1>Blog</h1><p class="lead">Notes on GIS, remote sensing and machine learning from Ethiopia. Every post is open for comments and reactions.</p></div></div>
<div class="w posts">{f'<ul>{rows}</ul>' if posts else '<p class="none">The first post is on its way. Until then, you can read <a href="../studies/">short summaries of my published studies</a>.</p>'}</div></main>
''' + foot('../')
    (OUT / 'index.html').write_text(o)

    stamp = max([p['lastEditedAt'] or p['createdAt'] for p in posts], default='2026-12-24T00:00:00Z')
    (OUT / 'feed.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><title>{e(t)}</title><id>{BASE}blog/</id><link href="{BASE}blog/"/><link rel="self" href="{BASE}blog/feed.xml"/><updated>{stamp}</updated><author><name>{ME}</name></author>\n'
        + ''.join(f'<entry><title>{e(p["title"])}</title><id>{p["link"]}</id><link href="{p["link"]}"/><published>{p["createdAt"]}</published><updated>{p["lastEditedAt"] or p["createdAt"]}</updated><summary>{e(p["desc"])}</summary></entry>\n' for p in posts[:20]) + '</feed>\n')
    (OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join(f'  <url><loc>{u}</loc><lastmod>{m[:10]}</lastmod></url>\n' for u, m in [(BASE + 'blog/', stamp)] + [(p['link'], p['lastEditedAt'] or p['createdAt']) for p in posts]) + '</urlset>\n')
    slugs_file.write_text(json.dumps(slugs, indent=1) + '\n')
    print(f'{len(posts)} posts:', *[p['link'] for p in posts], sep='\n  ')


if __name__ == '__main__':
    main()
