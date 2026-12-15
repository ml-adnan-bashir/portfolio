"""Render the visitor site into the Pages staging directory. Source pages stay editable."""
import filecmp
import hashlib
import json
import re
import sys
import subprocess
from collections import defaultdict
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote

from handouts import display_name, shelf

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent.parent / 'scripts'))
from portfolio_layout import ROOT_PAGES, almari_paths, LEGACY_ROUTES, write_legacy_redirects, validate_release, catalog_hidden, visible_almari_paths
TITLES = json.loads((HERE / 'titles.json').read_text())
ICONS = json.loads((HERE / 'icons.json').read_text())
GROUPS = {'research-apps': 'Research Apps', 'lecture-apps': 'Lecture Apps', 'apps': 'Apps', 'almari': 'Almari'}
GENERIC = 'M3 5h26v22H3z M3 11h26 M7 8h1 M11 8h1 M10 17l-3 3 3 3m12-6 3 3-3 3'


def slug(s):
    return re.sub('[^a-z0-9]+', '-', s.lower()).strip('-')


def grid(tiles):
    return '<div class="grid">' + ''.join(tiles) + '</div>'


def tile(name, url, subtitle='', icon=GENERIC):
    art = '<svg class="tile-print" aria-hidden="true" viewBox="0 0 32 120" preserveAspectRatio="xMidYMid slice"><rect width="100%" height="100%" fill="url(#blockprint)"/></svg><svg class="surface-lines" aria-hidden="true" viewBox="0 0 180 110"><use href="#curve-2"/></svg>'
    glyph = '<svg class="app-icon" aria-hidden="true" viewBox="0 0 32 32"><path d="'+icon+'"/></svg>'
    small = '<small>'+escape(subtitle)+'</small>' if subtitle else ''
    return f'<a class="tile" href="{escape(url, quote=True)}">{art}{glyph}<strong>{escape(name)}</strong>{small}</a>'


def page(key, category, title, description, body):
    return f'<section class="page" id="{key}" data-title="{escape(title,quote=True)}"><div class="intro"><div><p class="kicker">{escape(category)}</p><h1 tabindex="-1">{escape(title)}</h1><p class="introtext">{escape(description)}</p></div></div>{body}</section>'


class CustomLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}
        self.path = None

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == 'a' and data.get('href','').startswith('apps/custom/'):
            self.path = data['href']
            self.links[self.path] = ['',data.get('data-description','')]

    def handle_data(self, data):
        if self.path:
            self.links[self.path][0] += data

    def handle_endtag(self, tag):
        if tag == 'a':
            self.path = None


COURSE = re.compile(r'^([a-z]{2,5})[ _-]?(\d{3,4})(?=[ _.\-]|$)', re.I)


def course_code(match):
    return match[1].lower() + '-' + match[2]


def is_upload(path):
    return (path.suffix.lower() in ('.html', '.htm') and path.is_file()
            and not path.is_symlink() and not path.name.startswith('.'))


def app_uploads(site):
    """Keep each link relative to the real upload so its assets still resolve."""
    collections = {**GROUPS, 'projects': 'Apps', 'Almari': 'Apps', 'almari': 'Apps'}
    for base, prefix in ((site, ''), (site.parent, '../')):
        for folder, category in collections.items():
            # The original archive has its own historical alias handling below.
            if base == site.parent and folder == 'Almari':
                continue
            root = base / folder
            if root.is_symlink():
                continue
            for path in sorted(root.rglob('*')):
                if not is_upload(path):
                    continue
                parts = path.relative_to(root).parts
                if any(part.startswith('.') for part in parts):
                    continue
                course = ''
                if folder == 'lecture-apps':
                    if len(parts) > 1:
                        code = COURSE.fullmatch(parts[0])
                        course = course_code(code) if code else parts[0]
                    elif match := COURSE.match(path.stem):
                        course = course_code(match)
                # Keep the archive's special redirect rules exclusive to ../Almari/.
                kind = 'apps' if category == 'Apps' else folder
                yield kind, category, course, path, prefix + path.relative_to(base).as_posix()

    # Standalone uploads at the repository root have no collection folder.
    for path in sorted(site.parent.iterdir()):
        if not is_upload(path) or path.name in ROOT_PAGES or path.name in LEGACY_ROUTES:
            continue
        if path.stem.casefold() in {'analytics', 'appearance', 'portfolio-header', 'index-builder'}:
            continue
        match = COURSE.match(path.stem)
        folder = 'lecture-apps' if match else 'apps'
        course = course_code(match) if match else ''
        yield folder, GROUPS[folder], course, path, '../' + path.name


def catalog(site, custom, settings):
    entries = []
    seen_ids = set()
    candidates = list(app_uploads(site))
    for path in almari_paths(site.parent):
        rel = '../' + path.relative_to(site.parent).as_posix()
        candidates.append(('almari', GROUPS['almari'], '', path, rel))

    listed = {}
    for folder, category, course, path, rel in candidates:
        logical = rel.removeprefix('../')
        if '/' not in logical:
            logical = '/'.join(part for part in (folder, course, path.name) if part)
        # The archive has its own visibility and release checks. Prefer its
        # original URL if a mirrored site/Almari upload is identical.
        if rel.startswith('Almari/'):
            original = site.parent / rel
            if original.is_file() and not original.is_symlink() and filecmp.cmp(path, original, shallow=False):
                continue
        if logical in listed and filecmp.cmp(path, listed[logical], shallow=False):
            continue
        with path.open(encoding='utf-8-sig',errors='replace') as f:
            head = f.read(65536)
        tracker_tag = r"""<script\b[^>]*\bsrc=["'][^"']*page-visits\.js(?:\?[^"']*)?["'][^>]*>\s*</script\s*>"""
        if folder != 'almari' and not re.sub(tracker_tag, '', head, flags=re.I).strip() and path.stat().st_size <= 65536:
            continue
        is_redirect = bool(re.search(r'''<meta\b[^>]*\bhttp-equiv\s*=\s*["']?refresh\b''',head,re.I))
        if folder != 'almari' and is_redirect:
            continue
        if folder != 'almari' and 'This activity is coming soon. Your instructor will add' in head:
            continue
        meta=settings.get(rel,{})
        if folder != 'almari' and meta.get('enabled') is False:
            continue
        listed[logical] = path
        m=re.search(r'<title\b[^>]*>(.*?)</title>',head,re.I|re.S)
        fallback=path.parent.name if path.stem.lower()=='index' else path.stem.replace('_',' ')
        alias_title = None
        if folder == 'almari' and is_redirect and path.parent == site.parent / 'Almari':
            alias_title = TITLES.get(LEGACY_ROUTES.get(path.name, '').removeprefix('site/'))
        name=custom.get(rel,[''])[0].strip() or TITLES.get(rel) or alias_title or meta.get('name') or ((unescape(m[1]).strip() if m else '') or fallback)
        key='project-'+(slug(name) or 'app')
        if key in seen_ids:
            key+='-'+hashlib.sha256(rel.encode()).hexdigest()[:12]
        seen_ids.add(key)
        desc=custom.get(rel,['',''])[1] or meta.get('description','')
        entries.append(dict(key=key,title=name,group=category,course=course,path=rel,description=desc,redirect=is_redirect))
    return entries


def theme_css(theme):
    t=theme['typography']; layout=theme['layout']
    faces={'sans','roman','system','mono','georgia','arial'}
    props={}
    for role in ['head','body','app']:
        face=t[role] if t['mode']=='mix' else t['single']
        if face not in faces: raise ValueError('Unknown typeface '+face)
        props['type-'+role]='var(--face-'+face+')'
        props['scale-'+role]=str(float(t['scale'+role])/100 if t['mode']=='mix' else 1)
    for k in ['madder','indigo','cotton','soot','canvas','card']:
        v=theme['palette']['colors'][k]
        if not re.fullmatch(r'#[0-9a-fA-F]{6}',v):raise ValueError('Invalid palette color')
        props[k]=v
    props.update({'tile-width':str(int(layout['tileWidthPx']))+'px','tile-height':str(int(layout['minimumTileHeightPx']))+'px'})
    mandala=theme['mandala']
    props['mandala-scale']=str(max(50,min(150,float(mandala.get('sizePercent',100))))/100)
    props['mandala-opacity']=str(max(0,min(1,float(mandala.get('opacity',1)))))
    return ':root{'+''.join('--'+k+':'+v+';' for k,v in props.items())+'font-size:'+str(int(t['size']))+'%}'


def source_page(site, filename):
    # If the legacy builder exports updated content, use it on the next build.
    # The checked-in public pages are otherwise the latest Ajrak snapshots.
    raw = (site / filename).read_text()
    if 'id="portfolio-builder-state"' in raw or '<template id="custom-app-list">' in raw:
        return raw
    return (HERE / 'content' / (Path(filename).stem + '.tmpl')).read_text()


def get_section(site,filename,key):
    raw=source_page(site,filename)
    m=re.search(r'<section\b[^>]*\bid="'+key+r'"[^>]*>(.*?)</section>',raw,re.S)
    if not m:return ''
    return '<div class="legacy-content">'+m[1]+'</div>'


def build(site):
    shell=(HERE/'shell.tmpl').read_text()
    shell = shell.replace('<a href="#apps">Apps</a>', '<a href="#apps">Apps Almari</a>', 1)
    shell = shell.replace('<strong>Apps</strong>', '<strong>Apps Almari</strong>', 1)
    shell = shell.replace('data-title="Apps"', 'data-title="Apps Almari"')
    shell = shell.replace('<h1 tabindex="-1">Apps</h1>', '<h1 tabindex="-1">Apps Almari</h1>')
    shell = shell.replace('A collection of tools for measurement, review, and analysis.', 'Applications and standalone resources, arranged alphabetically.')
    search = '<div class="portfolio-search" role="search"><label for="portfolio-search">Search portfolio</label><div class="search-input-row"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/></svg><input id="portfolio-search" type="search" autocomplete="off" placeholder="Search apps, research, courses, handouts, papers…"><button type="button" id="search-clear" hidden>Clear</button></div><p id="search-status" role="status" hidden></p><div id="search-results" hidden></div></div>'
    shell = shell.replace('<section class="page" id="home" data-title="Home">', '<section class="page" id="home" data-title="Home">', 1)
    shell = shell.replace('</div>@@HOME-EXTRA@@', '</div>@@HOME-EXTRA@@', 1)
    # The search is injected after the Home introduction, so it remains part of Home.
    shell = re.sub(r'(<section class="page[^"]*" id="home"[^>]*>.*?</div></div>)(?=<div class="grid")', lambda m: m[1]+search, shell, count=1, flags=re.S)
    if 'id="portfolio-search"' not in shell:
        shell = shell.replace('@@HOME-EXTRA@@', search+'@@HOME-EXTRA@@', 1)
    shell = shell.replace('</svg>AI <span>×</span> Art <span>×</span> ML</a>', '</svg><small>Adnan Bashir (AI × Art × ML)</small></a>', 1)
    paper_icon = '<svg class="app-icon" viewBox="0 0 32 32" aria-hidden="true"><path d="M7 3h12l6 6v20H7z M19 3v7h6 M11 15h10 M11 19h10 M11 23h7"/></svg>'
    shell = shell.replace('<strong>Papers</strong>', paper_icon + '<strong>Papers</strong>')
    shell = shell.replace('Publications and diagrams', 'Research and teaching PDFs').replace('Publications and research diagrams.', 'Research papers, diagrams, and teaching PDFs.')
    theme=json.loads((site/'ajrak/Ajrak-Theme.json').read_text())
    original=source_page(site,'index.html')
    parser=CustomLinks()
    custom=re.search(r'<template id="custom-app-list">(.*?)</template>',original,re.S)
    if custom:parser.feed(custom[1])
    settings={p.get('url'):p for p in json.loads((site/'projects-data.json').read_text())}
    entries=sorted(catalog(site,parser.links,settings), key=lambda e: (e['title'].casefold(), e['path'].casefold(), e['path']))
    # Derive the standalone header from the same template and theme as Home.
    header = shell.split('</header>', 1)[0] + '</header>'
    header = header.replace('@@THEME@@', theme_css(theme)).replace('@@PAUSE@@', 'false')
    header = header.replace('</head>', '<base target="_top"><style>html,body{min-height:0;height:auto;overflow:hidden}</style></head>')
    header = re.sub(r'<a\b[^>]*\bclass="skip-link"[^>]*>.*?</a>', '', header)
    prefix, links = header.split('<header class="wrap">', 1)
    # Only navigation links leave the frame. Keep SVG references local.
    links = re.sub(r'(<a\b[^>]*\bhref=")#', r'\1index.html#', links)
    # Keep the ornament in the header frame, clear of each app's own controls.
    ornament = '<div class="app-ornament" aria-hidden="true"><span class="corner-art"></span></div>'
    header = prefix + ornament + '<header class="wrap">' + links
    (site / 'portfolio-header.html').write_text(header + '<script data-portfolio-type src="ajrak/header-size.js?v=home-size"></script></body></html>')
    for entry in entries:
        if entry['redirect']:
            continue
        app = site / entry['path']
        raw = app.read_bytes()
        if not re.search(br'<body\b', raw, re.I):
            continue
        raw = re.sub(br'<div id="portfolio-home-band">.*?</div>', b'', raw, flags=re.S)
        section = 'apps' if entry['group']=='Almari' else slug(entry['group'])
        frame = f'<iframe id="portfolio-header-frame" title="Portfolio navigation" src="/portfolio/site/portfolio-header.html?v=corner-1#{section}"></iframe>'.encode()
        # Refresh previously instrumented apps as well as newly uploaded ones.
        raw = re.sub(br'<iframe\b[^>]*\bid="portfolio-header-frame"[^>]*>.*?</iframe>', b'', raw, flags=re.S | re.I)
        if b'data-portfolio-band' not in raw:
            raw = re.sub(br'<html\b', b'<html data-portfolio-band', raw, count=1, flags=re.I)
        raw = re.sub(br'<link[^>]*href="[^"]*home-band\.css[^"]*"[^>]*>', b'', raw)
        raw = re.sub(br'</head\s*>', b'<link rel="stylesheet" href="/portfolio/site/ajrak/home-band.css?v=home-size"></head>', raw, count=1, flags=re.I)
        raw = re.sub(br'(<body\b[^>]*>)', lambda m: m[0] + frame, raw, count=1, flags=re.I)
        app.write_bytes(raw)
    # Keep every old project route functional, but expose each application only once.
    root = site.parent
    def repo_path(e):
        return (site / e['path']).resolve().relative_to(root.resolve()).as_posix()
    canonical_paths = {repo_path(e) for e in entries if e['group'] != 'Almari' and not catalog_hidden(repo_path(e))}
    almari_visible = {p.resolve().relative_to(root.resolve()).as_posix() for p in visible_almari_paths(root, canonical_paths)}
    visible_entries = [e for e in entries if not catalog_hidden(repo_path(e)) and
                       (e['group'] != 'Almari' or repo_path(e) in almari_visible)]
    bygroup=defaultdict(list)
    for e in visible_entries:bygroup[e['group']].append(e)
    def card(e):
        return tile(e['title'],quote(e['path']),e['course'].upper(),ICONS.get(e['title'],GENERIC))
    combined=sorted(bygroup['Apps']+bygroup['Almari'],key=lambda e:(e['title'].casefold(),e['path'].casefold(),e['path']))
    fragments={k.upper():grid(card(e) for e in bygroup[v]) for k,v in GROUPS.items()}
    fragments['APPS']=grid(card(e) for e in combined)
    courses=defaultdict(list)
    for e in bygroup['Lecture Apps']:courses[e['course']].append(e)
    def course_id(code): return 'course-'+(slug(code) or hashlib.sha256(code.encode()).hexdigest()[:8])
    course_names={}
    for code in courses:
        course_names[code] = code.upper() or 'Other lecture apps'
        for base in (site, site.parent):
            file = base / 'lecture-apps' / code / 'course.txt'
            if file.is_file() and not file.is_symlink():
                lines = file.read_text(errors='replace').strip().splitlines()
                if lines:
                    course_names[code] = lines[0]
                    break
    fragments['LECTURE-APPS']='<div class="course-jump">'+''.join(f'<a href="#lecture-apps/{course_id(c)}">{escape(c.upper() or "Other")}</a>' for c in sorted(courses))+'</div>'+''.join(f'<h2 id="{course_id(c)}">{escape(course_names[c])}</h2>'+grid(card(e) for e in courses[c]) for c in sorted(courses))
    fragments['ALL-PROJECTS']=''.join('<h2>'+g+'</h2>'+grid(card(e) for e in items) for g,items in [('Research Apps',bygroup['Research Apps']),('Lecture Apps',bygroup['Lecture Apps']),('Apps Almari',combined)])
    fragments['PROJECT-PAGES']=''.join(page(e['key'],'Apps Almari' if e['group'] in ('Apps','Almari') else e['group'],e['title'],e['description'],grid([tile('Open '+e['title'],quote(e['path']),icon=ICONS.get(e['title'],GENERIC)),tile('Apps Almari' if e['group'] in ('Apps','Almari') else e['group'],'#'+('apps' if e['group']=='Almari' else slug(e['group'])),'Return to collection')])) for e in entries)
    fragments['HOME-EXTRA']=grid(card(e) for e in visible_entries if e['path'] in parser.links) if parser.links else ''
    fragments['RESEARCH-DETAIL']=get_section(site,'research.html','research')+'<h2 id="mathematics">Mathematical notes</h2>'+get_section(site,'research.html','mathematics')
    fragments['TEACHING']=get_section(site,'teaching.html','teaching').replace('research.html#mathematics','#research/mathematics')
    for code in courses:
        fragments['TEACHING']=fragments['TEACHING'].replace('lecture-apps.html#'+code,'#lecture-apps/'+course_id(code))
    fragments['PAPERS']=get_section(site,'research.html','papers')
    state=re.search(r'id="portfolio-builder-state">(.*?)</script>',original,re.S)
    documents = json.loads(state[1]).get('documents', []) if state else []
    by_url = {doc.get('url'): doc for doc in documents}
    resources = []
    teaching = []
    for pdf in sorted((site / 'pdfs').glob('*.pdf')):
        if pdf.is_symlink() or not pdf.is_file() or pdf.name.startswith('.'):
            continue
        url = pdf.relative_to(site).as_posix()
        doc = by_url.get(url, {})
        if f'href="{url}"' in fragments['PAPERS'] or doc.get('kind') == 'paper' or not doc.get('enabled', True):
            continue
        title = doc.get('title') or display_name(pdf)
        teaching.append((title, pdf, url))
        title = escape(title)
        preview = site / 'previews' / (pdf.stem + '.webp')
        image = ''
        if preview.is_file():
            image = f'<span class="paper-mat"><img src="{quote(preview.relative_to(site).as_posix())}" alt="" loading="lazy"></span>'
        href = quote(url)
        resources.append(f'<article class="document-card"><a class="paper-frame" href="{href}" target="_blank" rel="noopener">{image}<strong>{title}</strong></a><a href="{href}" download>Download PDF ↓</a></article>')
    if resources:
        resource_grid = '<h2>Teaching resources</h2><div class="document-grid">' + ''.join(resources) + '</div>'
        fragments['PAPERS'] += resource_grid
        fragments['TEACHING'] += resource_grid
    cards, count = shelf(site, teaching)
    fragments['HANDOUT-TILE'] = tile('Study Shelf', '#handouts', 'Cheat sheets, handouts and guides',
                                   'M3 5h6v22H3z M11 5h6v22h-6z M19 6l5-1 5 21-5 1z M3 10h6 M11 22h6 M21 11l4-1')
    shelf_grid = f'<div class="shelf-grid">{cards}</div>'
    fragments['HOME-HANDOUTS'] = (
        '<div class="shelf-heading"><h2>Study Shelf</h2>'
        f'<a href="#handouts">Browse all ({count}) <span aria-hidden="true">→</span></a></div>'
        + shelf_grid
    ) if count else ''
    shelf_controls = (
        '<div class="shelf-filter"><input type="search" id="shelf-search" aria-label="Search Study Shelf" '
        'placeholder="Search handouts or courses…" autocomplete="off">'
        f'<span id="shelf-count" role="status">{count} PDF{"s" if count != 1 else ""}</span></div>'
    )
    fragments['HANDOUTS'] = page('handouts', 'Teaching', 'Study Shelf',
                                 'Cheat sheets, handouts, practice tests and reference guides.',
                                 shelf_controls + shelf_grid if count else '<p>No handouts yet.</p>')
    fragments['THEME']=theme_css(theme)
    fragments['PAUSE']=str(bool(theme['mandala']['rotationPaused'])).lower()
    for k,v in fragments.items():shell=shell.replace('@@'+k+'@@',v)
    for entry in entries:
        shell = shell.replace(f'href="#{entry["key"]}"', f'href="{quote(entry["path"])}"')
    assert not re.search(r'@@[A-Z-]+@@',shell)
    (site/'index.html').write_text(shell, encoding='utf-8')
    subprocess.run(['node', str(HERE.parent.parent / 'scripts' / 'render_math.cjs'), str(site)], check=True)
    # Maintain old external URLs, course jump links and the original builder's source files.
    routes={'about':'about','research':'research','teaching':'teaching','projects':'all-projects', **{g:g for g in GROUPS},'almari':'apps'}
    for filename,route in routes.items():
        aliases={'papers':'papers','mathematics':'research/mathematics','journey':'about/journey',**{c:'lecture-apps/'+course_id(c) for c in courses}}
        redirects=json.dumps(aliases,ensure_ascii=True).replace('<','\\u003c')
        dest='index.html#'+route
        (site/(filename+'.html')).write_text(f'<!doctype html><meta charset="utf-8"><title>{escape(route)}</title><script>const anchors={redirects};location.replace("index.html"+location.search+"#"+(Object.hasOwn(anchors,location.hash.slice(1))?anchors[location.hash.slice(1)]:{json.dumps(route)}))</script><noscript><meta http-equiv="refresh" content="0;url={dest}"></noscript><a href="{dest}">Open portfolio</a>')
    # The repository retains the legacy builder. Its editable screens are excluded
    # from the public artifact; the owner's visual editor is hosted separately.
    for admin_page in site.glob('index-builder*.html'):
        admin_page.unlink()
    write_legacy_redirects(site.parent)
    validate_release(site.parent)
    print('Published catalog:',len(visible_entries),'unique visible apps in',len(courses),'lecture groups; retained',len(entries)-len(visible_entries),'unlisted compatibility routes')


if __name__=='__main__':
    build(Path(sys.argv[1]).resolve())
