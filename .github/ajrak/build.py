"""Render the visitor site into the Pages staging directory. Source pages stay editable."""
import filecmp
import shutil
import hashlib
import json
import re
import sys
from collections import defaultdict
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote

from handouts import CATEGORIES, shelf
from pdf_cards import proper_names
from research import research_papers
from upload_order import upload_ranks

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


def tile(name, url, subtitle='', icon=GENERIC, keywords='', *, rank=None, oldest=None):
    art = '<svg class="tile-print" aria-hidden="true" viewBox="0 0 32 120" preserveAspectRatio="xMidYMid slice"><rect width="100%" height="100%" fill="url(#blockprint)"/></svg><svg class="surface-lines" aria-hidden="true" viewBox="0 0 180 110"><use href="#curve-2"/></svg>'
    glyph = '<svg class="app-icon" aria-hidden="true" viewBox="0 0 32 32"><path d="'+icon+'"/></svg>'
    small = '<small>'+escape(subtitle)+'</small>' if subtitle else ''
    extra = f' data-keywords="{escape(keywords, quote=True)}"' if keywords else ''
    if rank is not None:
        extra += f' data-upload-rank="{int(rank)}"'
    if oldest is not None:
        extra += f' data-oldest="{int(oldest)}"'
    return f'<a class="tile" href="{escape(url, quote=True)}"{extra}>{art}{glyph}<strong>{escape(name)}</strong>{small}</a>'


def page(key, category, title, description, body):
    return f'<section class="page" id="{key}" data-title="{escape(title,quote=True)}"><div class="intro"><div><p class="kicker">{escape(category)}</p><h1 tabindex="-1">{escape(title)}</h1><p class="introtext">{escape(description)}</p></div></div>{body}</section>'


class AppCredits(HTMLParser):
    """Change names in displayed copy without rewriting scripts, URLs or embedded data."""
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.edits = []

    def handle_data(self, data):
        if self.lasttag in ('script', 'style', 'code', 'textarea', 'pre'):
            return
        for match in re.finditer(r'\b(?:adnan bashir|bashir benchmark)\b', data, re.I):
            name = proper_names(match[0])
            if match[0] != name:
                line, column = self.getpos()
                self.edits.append((line - 1, column + match.start(), name.encode('ascii')))

    def format_html(self, raw):
        if not re.search(br'adnan bashir|bashir benchmark', raw, re.I):
            return raw
        # Latin-1 provides one parser character per original byte.
        self.feed(raw.decode('latin-1'))
        self.close()
        lines = raw.split(b'\n')
        for line, start, name in self.edits:
            original = lines[line]
            lines[line] = original[:start] + name + original[start + len(name):]
        return b'\n'.join(lines)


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


def upload_title(head, path):
    """Use the uploader's subject heading if the document title is generic."""
    for tag in ('title', 'h1'):
        match = re.search(fr'<{tag}\b[^>]*>(.*?)</{tag}>', head, re.I | re.S)
        if not match:
            continue
        name = ' '.join(unescape(re.sub('<[^>]+>', ' ', match[1])).split())
        if name and not re.fullmatch(r'(?:untitled|index|document|app|lab|activity|quiz|tutorial)(?:\s+\d+)?', name, re.I):
            return name
    label = path.parent.name if path.stem.lower() == 'index' else path.stem
    return re.sub('[_-]+', ' ', label).strip()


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
        details = TITLES.get(rel, {})
        if folder == 'almari' and is_redirect and path.parent == site.parent / 'Almari':
            details = TITLES.get(LEGACY_ROUTES.get(path.name, '').removeprefix('site/'), {})
        if not is_redirect and details.get('course'):
            course = details['course']
            category = GROUPS['lecture-apps']
        name = (details.get('title') or custom.get(rel, [''])[0].strip()
                or meta.get('name') or upload_title(head, path))
        # Keep incoming bookmarks and the icon independent of the display title.
        app_id = details.get('id') or slug(name) or 'app'
        if logical == CYBERCRAFT:
            app_id = 'cybercraft-cybersecurity-courses'
            name = 'CyberCraft'
        key = 'project-' + app_id
        if key in seen_ids:
            key+='-'+hashlib.sha256(rel.encode()).hexdigest()[:12]
        seen_ids.add(key)
        topics = details.get('topics', '')
        desc = topics or custom.get(rel, ['', ''])[1] or meta.get('description', '')
        entries.append(dict(key=key, app_id=app_id, title=proper_names(name), topics=topics,
                            group=category, course=course, path=rel, description=desc, redirect=is_redirect))
    return entries


def app_titles(entries):
    """The same titles serve the staged Pages build and the source-branch header."""
    titles = {}
    for entry in entries:
        rel = entry['path']
        if entry['redirect'] or rel not in TITLES:
            continue
        course = entry['course'].upper()
        title = ' · '.join(filter(None, [course, entry['title']]))
        titles[rel] = {'title': title}
        if heading := TITLES[rel].get('heading'):
            titles[rel].update(heading=heading, replacement=entry['title'])
    return titles


def set_app_title(raw, name):
    """Change only the document title, preserving SVG tooltips and script templates."""
    # HTML permits omitted head/body tags (e.g. the CS260 practice page).
    end = re.search(br'</head\s*>|<(?:body|header|main|svg|section|div)\b', raw, re.I)
    if not end:
        return raw
    head = raw[:end.start()]
    title = b'<title>' + escape(name).encode() + b'</title>'
    head, count = re.subn(br'<title\b[^>]*>.*?</title\s*>', lambda _: title, head,
                          count=1, flags=re.I | re.S)
    return head + (b'' if count else title) + raw[end.start():]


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


def teaching_history():
    """The first term is current. Each subsequent term appears in the archive."""
    terms = json.loads((HERE / 'courses.json').read_text())
    result = []
    for index, term in enumerate(terms):
        if index == 0:
            result.append('<h2 id="current-courses">Current Courses</h2>')
        elif index == 1:
            result.append('<h2 id="previous-courses">Previous Courses</h2>')
        semester = escape(term['semester'])
        result.append(f'<div class="term"><h3>{semester}</h3><div class="course-list">')
        for code, name, program, description in term['courses']:
            course_id = slug(term['semester'] + '-' + code)
            result.append(
                f'<article class="course-row" id="{course_id}">'
                f'<span class="course-code">{escape(code)}</span>'
                f'<div><h4>{escape(name)}</h4><p>{escape(description)}</p></div>'
                f'<span class="course-program">{escape(program)}</span></article>'
            )
        result.append('</div></div>')
    return ''.join(result)


def sort_control(*, publications=False):
    label = 'Sort papers by ' if publications else 'Sort by '
    newest = 'Latest publication' if publications else 'Newest first'
    oldest = 'Earliest publication' if publications else 'Oldest first'
    return (f'<label class="sort-control">{label}'
            '<select class="upload-sort" autocomplete="off">'
            f'<option value="newest">{newest}</option>'
            f'<option value="oldest">{oldest}</option>'
            '<option value="az">Title A–Z</option>'
            '<option value="za">Title Z–A</option></select></label>')


def app_key(entry):
    return (-entry['rank'], entry['title'].casefold(), entry['path'])


def latest(apps):
    return max((e['rank'] for e in apps), default=0)


CYBERCRAFT = 'lecture-apps/cybercraft/index.html'
WORDMARK = '<img class="craft-wordmark" src="ajrak/cybercraft-logo.svg?v=ethno" alt="CyberCraft" width="527" height="36">'
CRAFT_SYMBOL = '<img class="craft-symbol" src="ajrak/cybercraft-symbol.svg?v=ethno" alt="" width="274" height="99">'


def featured_course(url):
    if not url:
        return ''
    return (
        f'<a class="course-feature" href="{url}">'
        '<svg class="feature-trim" aria-hidden="true" width="28" height="100%">'
        '<rect width="100%" height="100%" fill="url(#blockprint)"/></svg>'
        '<span class="course-caption"><span class="kicker">Featured</span>'
        f'<strong>{CRAFT_SYMBOL}{WORDMARK}</strong>'
        '<span class="craft-tagline">Forge your own path. <span class="craft-actions"><b class="craft-learn">Learn</b>, <b class="craft-build">build</b>, and <b class="craft-secure">secure</b>.</span></span></span>'
        '<span class="feature-go">Explore CyberCraft <span aria-hidden="true">↗</span></span></a>'
    )


def app_collections(fragments, groups, card):
    """One App Store entry point, with stable URLs for each collection."""
    artwork = {
        'research-apps': 'M11 3h10m-8 0v9L5 25q-1 3 3 3h16q4 0 2-3l-8-13V3 M10 20h12',
        'lecture-apps': 'M3 5h26v17H3z M16 22v6m-5 0h10 M8 16l5-5 4 3 7-6',
        'misc-apps': 'M4 4h10v10H4z M18 4h10v10H18z M4 18h10v10H4z M18 18h10v10H18z',
    }
    descriptions = {
        'research-apps': 'Time-series forecasting and change-point detection',
        'lecture-apps': 'Classroom tools, tutorials and quizzes',
        'misc-apps': 'Utilities, workshops and experiments',
    }
    tiles = []
    links = [(key, title) for key, title, _ in groups] + [('all-projects', 'All projects')]
    for key, title, apps in sorted(groups, key=lambda g: (-latest(g[2]), g[1])):
        entry = tile(title, '#' + key, descriptions[key], artwork[key], rank=latest(apps),
                     oldest=min((e['rank'] for e in apps), default=0))
        number = f'{len(apps)} app' + ('s' if len(apps) != 1 else '')
        tiles.append(entry.replace('</a>', f'<span class="app-total">{number}<span aria-hidden="true">↗</span></span></a>'))
        if key != 'lecture-apps':
            fragments[key.upper()] = grid(card(e) for e in apps)
    all_count = sum(len(apps) for _, _, apps in groups)
    fragments['APP-HUB'] = page(
        'apps', 'Portfolio', 'App Store', '',
        sort_control() + '<div class="grid app-collections">' + ''.join(tiles) + '</div>'
        f'<a class="browse-all" href="#all-projects">Browse all {all_count} apps <span aria-hidden="true">→</span></a>'
    )
    all_apps = sorted((app for _, _, apps in groups for app in apps), key=app_key)
    fragments['ALL-PROJECTS'] = grid(card(e) for e in all_apps)
    for current, _ in links:
        tabs = ''.join(
            f'<a href="#{key}"' + (' aria-current="page"' if current == key else '') + f'>{title}</a>'
            for key, title in links
        )
        fragments[current.upper()] = (
            f'<div class="collection-tools"><div class="collection-links" role="group" aria-label="App collections">{tabs}</div>'
            + sort_control() + '</div>'
            + fragments[current.upper()]
        )


def add_study_shelf(site, teaching, fragments):
    cards, count, featured = shelf(site, teaching)
    fragments['HANDOUT-TILE'] = tile('Reading Room', '#handouts', 'Cheat sheets, notes and books',
                                   'M3 5h6v22H3z M11 5h6v22h-6z M19 6l5-1 5 21-5 1z M3 10h6 M11 22h6 M21 11l4-1')
    fragments['HOME-HANDOUTS'] = (
        '<div class="shelf-showcase"><div class="shelf-heading"><h2>Reading Room</h2>'
        f'<a href="#handouts">Browse all ({count}) <span aria-hidden="true">→</span></a></div>'
        + featured.replace('</small>', '</small><span class="feature-cta">Open PDF <span aria-hidden="true">↗</span></span>', 1)
        + '</div>'
    ) if featured else ''
    filters = ['<button type="button" data-filter="all" aria-pressed="true">All</button>']
    for slug_name, label in CATEGORIES.items():
        filters.append(f'<button type="button" data-filter="{slug_name}" aria-pressed="false">{escape(label)}</button>')
    controls = (
        '<div class="shelf-filter"><input type="search" id="shelf-search" aria-label="Search Reading Room" '
        'placeholder="Search by title, category or course" autocomplete="off">'
        f'<span id="shelf-count" role="status">{count} PDF{"s" if count != 1 else ""}</span>'
        + sort_control() + '</div>'
        '<div class="shelf-categories" role="group" aria-label="PDF categories">' + ''.join(filters) + '</div>'
    )
    fragments['HANDOUTS'] = page(
        'handouts', 'Portfolio', 'Reading Room', 'Cheat sheets, course notes, exam guides and books.',
        controls + f'<div class="shelf-grid">{cards}</div>'
        '<p id="shelf-empty" hidden></p>' if count else '<p>No PDFs yet.</p>'
    )
    # Publish aliases after discovery, keeping each PDF in just one upload folder.
    root = site.parent
    for old, new in json.loads((HERE / 'pdf-aliases.json').read_text()).items():
        source, alias = root / new, root / old
        if source.is_file() and not alias.exists() and not alias.is_symlink() and not source.is_symlink():
            if not all(p.resolve().is_relative_to(root.resolve()) for p in (source, alias)):
                raise ValueError('PDF alias outside the staging directory')
            alias.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, alias)


def build(site):
    shell=(HERE/'shell.tmpl').read_text()
    search = '<div class="portfolio-search" role="search"><label for="portfolio-search">Search portfolio</label><div class="search-input-row"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/></svg><input id="portfolio-search" type="search" autocomplete="off" placeholder="Search apps, research, courses, handouts, papers…"><button type="button" id="search-clear" hidden>Clear</button></div><p id="search-status" role="status" hidden></p><div id="search-results" hidden></div></div>'
    # The search is injected after the Home introduction, so it remains part of Home.
    shell = re.sub(r'(<section class="page[^"]*" id="home"[^>]*>.*?</div></div>)(?=<div class="grid")', lambda m: m[1]+'@@FEATURE-COURSE@@'+search, shell, count=1, flags=re.S)
    if 'id="portfolio-search"' not in shell:
        shell = shell.replace('@@HOME-EXTRA@@', '@@FEATURE-COURSE@@'+search+'@@HOME-EXTRA@@', 1)
    paper_icon = '<svg class="app-icon" viewBox="0 0 32 32" aria-hidden="true"><path d="M7 3h12l6 6v20H7z M19 3v7h6 M11 15h10 M11 19h10 M11 23h7"/></svg>'
    shell = shell.replace('<strong>Publications</strong>', paper_icon + '<strong>Publications</strong>')
    theme=json.loads((site/'ajrak/Ajrak-Theme.json').read_text())
    original=source_page(site,'index.html')
    parser=CustomLinks()
    custom=re.search(r'<template id="custom-app-list">(.*?)</template>',original,re.S)
    if custom:parser.feed(custom[1])
    settings={p.get('url'):p for p in json.loads((site/'projects-data.json').read_text())}
    entries=sorted(catalog(site,parser.links,settings), key=lambda e: (e['title'].casefold(), e['path'].casefold(), e['path']))
    # Keep every old project route functional, but expose each application only once.
    root = site.parent
    def repo_path(e):
        return (site / e['path']).resolve().relative_to(root.resolve()).as_posix()
    canonical_paths = {repo_path(e) for e in entries if e['group'] != 'Almari' and not catalog_hidden(repo_path(e))}
    almari_visible = {p.resolve().relative_to(root.resolve()).as_posix() for p in visible_almari_paths(root, canonical_paths)}
    visible_entries = [e for e in entries if not catalog_hidden(repo_path(e)) and
                       (e['group'] != 'Almari' or repo_path(e) in almari_visible)]
    # CyberCraft has a dedicated navigation link. Retain the source URL and
    # legacy route, but omit it from the grids, counts and course jump list.
    course = next((e for e in visible_entries if e['path'].removeprefix('../') == CYBERCRAFT), None)
    craft_url = quote(course['path']) if course else ''
    craft_tab = (f'<a class="cybercraft-tab" href="{craft_url}">{WORDMARK}</a>' if craft_url else '')
    shell = shell.replace('@@COURSE-TAB@@', craft_tab)
    visible_entries = [e for e in visible_entries if e is not course]
    ranks = upload_ranks(root, (site / e['path'] for e in visible_entries))
    for entry in visible_entries:
        entry['rank'] = ranks[site / entry['path']]
    visible_entries.sort(key=app_key)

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
    titles = app_titles(entries)
    data = json.dumps(titles, separators=(',', ':')).replace('<', r'\u003c')
    header += f'<script type="application/json" id="app-titles">{data}</script>'
    (site / 'portfolio-header.html').write_text(header + '<script data-portfolio-type src="ajrak/header-size.js?v=course-nav-1"></script></body></html>')
    for entry in entries:
        if entry['redirect']:
            continue
        app = site / entry['path']
        raw = app.read_bytes()
        if entry['path'] in titles:
            raw = set_app_title(raw, titles[entry['path']]['title'])
        if not re.search(br'<body\b', raw, re.I):
            app.write_bytes(AppCredits().format_html(raw))
            continue
        raw = re.sub(br'<div id="portfolio-home-band">.*?</div>', b'', raw, flags=re.S)
        section = 'apps' if entry['group']=='Almari' else slug(entry['group'])
        if entry is course:
            section = 'cybercraft'
        frame = f'<iframe id="portfolio-header-frame" title="Portfolio navigation" src="/portfolio/site/portfolio-header.html?v=ethno#{section}"></iframe>'.encode()
        # Refresh previously instrumented apps as well as newly uploaded ones.
        raw = re.sub(br'<iframe\b[^>]*\bid="portfolio-header-frame"[^>]*>.*?</iframe>', b'', raw, flags=re.S | re.I)
        if b'data-portfolio-band' not in raw:
            raw = re.sub(br'<html\b', b'<html data-portfolio-band', raw, count=1, flags=re.I)
        raw = re.sub(br'<link[^>]*href="[^"]*home-band\.css[^"]*"[^>]*>', b'', raw)
        raw = re.sub(br'</head\s*>', b'<link rel="stylesheet" href="/portfolio/site/ajrak/home-band.css?v=home-size"></head>', raw, count=1, flags=re.I)
        raw = re.sub(br'(<body\b[^>]*>)', lambda m: m[0] + frame, raw, count=1, flags=re.I)
        app.write_bytes(AppCredits().format_html(raw))
    bygroup=defaultdict(list)
    for e in visible_entries:bygroup[e['group']].append(e)
    def card(e):
        course = e['course'].upper() if COURSE.fullmatch(e['course']) else ''
        subtitle = ' · '.join(filter(None, [course, e['topics']]))
        aliases = ' '.join([e['app_id'].replace('-', ' '), course.replace('-', '')]).strip()
        return tile(e['title'], quote(e['path']), subtitle, ICONS.get(e['app_id'], GENERIC), aliases,
                    rank=e['rank'])
    combined = sorted(bygroup['Apps'] + bygroup['Almari'], key=app_key)
    fragments = {'FEATURE-COURSE': featured_course(craft_url)}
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
    ordered = sorted(courses, key=lambda c: (-latest(courses[c]), course_names[c].casefold()))
    jumps = ''.join(f'<a href="#lecture-apps/{course_id(c)}">{escape(c.upper() if COURSE.fullmatch(c) else course_names[c])}</a>'
                    for c in ordered)
    blocks = ''.join(f'<div class="course-group"><h2 id="{course_id(c)}">{escape(course_names[c])}</h2>'
                     + grid(card(e) for e in courses[c]) + '</div>' for c in ordered)
    fragments['LECTURE-APPS'] = (f'<div class="course-jump">{jumps}</div>'
                                 f'<div class="course-groups">{blocks}</div>')
    app_collections(fragments, [
        ('research-apps', 'Research Apps', bygroup['Research Apps']),
        ('lecture-apps', 'Lecture Apps', bygroup['Lecture Apps']),
        ('misc-apps', 'Miscellaneous Apps', combined)
    ], card)
    fragments['PROJECT-PAGES']=''.join(page(e['key'],'App Store' if e['group'] in ('Apps','Almari') else e['group'],e['title'],e['description'],grid([tile('Open '+e['title'],quote(e['path']),icon=ICONS.get(e['app_id'],GENERIC)),tile('App Store' if e['group'] in ('Apps','Almari') else e['group'],'#'+('apps' if e['group']=='Almari' else slug(e['group'])),'Return to collection')])) for e in entries)
    fragments['HOME-EXTRA']=grid(card(e) for e in visible_entries if e['path'] in parser.links) if parser.links else ''
    fragments['TEACHING'] = teaching_history()
    state=re.search(r'id="portfolio-builder-state">(.*?)</script>',original,re.S)
    documents = json.loads(state[1]).get('documents', []) if state else []
    by_url = {doc.get('url'): doc for doc in documents}
    teaching = []
    published = []
    for pdf in sorted((site / 'pdfs').glob('*')):
        if pdf.suffix.lower() != '.pdf':
            continue
        if pdf.is_symlink() or not pdf.is_file() or pdf.name.startswith('.'):
            continue
        url = pdf.relative_to(site).as_posix()
        doc = by_url.get(url, {})
        if not doc.get('enabled', True):
            continue
        title = doc.get('title')
        if doc.get('kind') == 'paper':
            # Retain published papers at their original URLs. Archived diagrams
            # stay directly accessible without appearing in either collection.
            if doc.get('category') == 'Published paper':
                published.append((title, pdf, url, doc.get('preview')))
            continue
        teaching.append((title, pdf, url))
    papers = research_papers(site, published)
    fragments['PAPERS'] = papers
    if papers:
        shell = shell.replace('<div id="papers" class="research-pdfs">',
                              sort_control(publications=True) + '<div id="papers" class="research-pdfs">', 1)
    add_study_shelf(site, teaching, fragments)
    fragments['THEME']=theme_css(theme)
    fragments['PAUSE']=str(bool(theme['mandala']['rotationPaused'])).lower()
    for k,v in fragments.items():shell=shell.replace('@@'+k+'@@',v)
    for entry in entries:
        shell = shell.replace(f'href="#{entry["key"]}"', f'href="{quote(entry["path"])}"')
    # Use the same vector arrow across tiles, references and the featured PDF.
    arrow = ('<svg class="link-arrow" aria-hidden="true" viewBox="0 0 20 20" width="18" height="18">'
             '<path d="M4 16 16 4M5 4h11v11" fill="none" stroke="currentColor" '
             'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    shell = shell.replace('<span aria-hidden="true">↗</span>', arrow)
    assert not re.search(r'@@[A-Z-]+@@',shell)
    (site/'index.html').write_text(shell, encoding='utf-8')
    # Maintain old external URLs, course jump links and the original builder's source files.
    routes={'about':'about','research':'research','teaching':'teaching','projects':'all-projects', **{g:g for g in GROUPS},'almari':'apps'}
    for filename,route in routes.items():
        aliases={'papers':'research/papers','mathematics':'research','journey':'about/journey',**{c:'lecture-apps/'+course_id(c) for c in courses}}
        if course:
            aliases['cybercraft'] = 'cybercraft'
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
