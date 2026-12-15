"""Build the categorized Study Shelf and its single Home feature."""
import hashlib
import os
import re
import subprocess
from html import escape
from pathlib import Path
from urllib.parse import quote

from pdf_snippets import make_snippet

CHECKOUT = Path(__file__).resolve().parents[2]
CATEGORIES = {
    'showcase': 'Showcase',
    'cheat-sheets': 'Cheat Sheets',
    'notes': 'Handouts & Notes',
    'strategies': 'Exam Strategies',
    'practice-papers': 'Practice Papers',
    'books': 'Books',
    'miscellaneous': 'Miscellaneous',
}


def category_for(folder):
    parts = folder.split(' / ') if folder else []
    key = parts[0].casefold() if parts else ''
    if key in CATEGORIES:
        parts.pop(0)
    else:
        key = 'miscellaneous'
    return key, ' / '.join([CATEGORIES[key], *parts])


def latest_showcase(root, files):
    """Use actual upload order, not the timestamps of the staged Pages copies."""
    if len(files) < 2:
        return next(iter(files), None)
    paths = {pdf.relative_to(root).as_posix(): pdf for pdf in files}
    # The workflow renders a separate staging directory using this checkout.
    repo = root if (root / '.git').exists() else CHECKOUT
    if (repo / '.git').exists():
        try:
            changed = subprocess.check_output(
                ['git', '--literal-pathspecs', 'log', '-1', '--format=', '--name-only',
                 '--no-renames', '-z', '--', *paths],
                cwd=repo, stderr=subprocess.DEVNULL, timeout=15,
            )
            candidates = paths.keys() & set(os.fsdecode(changed).split('\0'))
            if candidates:
                # A batch upload has no internal chronology.
                return paths[min(candidates)]
        except (OSError, subprocess.SubprocessError) as exc:
            print('No Showcase history available:', exc)
    return min(files, key=lambda pdf: (-pdf.stat().st_mtime_ns, pdf.as_posix()))


def pdf_uploads(site):
    """Primary upload folder first. Accept the site/ layout used for app uploads too."""
    for base, prefix in ((site.parent, '../'), (site, '')):
        folder = base / 'handouts'
        if not folder.is_dir() or folder.is_symlink():
            continue
        for pdf in sorted(folder.rglob('*')):
            parts = pdf.relative_to(folder).parts
            if (pdf.suffix.lower() != '.pdf' or not pdf.is_file() or pdf.is_symlink()
                    or any(part.startswith('.') for part in parts)):
                continue
            yield pdf, prefix + pdf.relative_to(base).as_posix(), ' / '.join(parts[:-1])


def display_name(pdf):
    name = re.sub(r'[_\s-]+', ' ', pdf.stem).strip() or pdf.stem
    # Preserve deliberate casing in course codes and titles.
    if name.islower():
        name = name.title()
    return name.replace('Mcq', 'MCQ').replace('Nat Ics', 'NAT-ICS')


def card(title, href, thumbnail, category, folder, pages, size):
    name = escape(title)
    url = quote(href)
    if thumbnail:
        image = (f'<img src="{quote(thumbnail)}" alt="" loading="lazy" decoding="async" '
                 'width="800" height="400">')
    else:
        image = '<span class="shelf-fallback" aria-hidden="true">PDF</span>'
    info = ['PDF']
    if pages:
        info.append(f'{pages} page' + ('s' if pages != 1 else ''))
    info.append(f'{size / 1048576:.1f} MB' if size >= 1048576 else f'{max(1, round(size / 1024))} KB')
    group = f'<span class="shelf-folder">{escape(folder)}</span>'
    return (
        f'<div class="shelf-card" data-category="{category}">'
        f'<a class="shelf-open" href="{url}" target="_blank" rel="noopener">'
        f'<span class="shelf-preview">{image}</span>'
        f'<span class="shelf-copy">{group}<strong>{name}</strong><small>{" · ".join(info)}</small></span></a>'
        f'<a class="shelf-save" href="{url}" download aria-label="Download {name}" title="Download PDF">'
        '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/></svg>'
        '</a></div>'
    )


def shelf(site, teaching):
    """Return all cards, unique PDF count and at most one featured card."""
    entries = [(display_name(pdf), pdf, url, *category_for(folder))
               for pdf, url, folder in pdf_uploads(site)]
    entries.extend((title, pdf, url, *category_for('')) for title, pdf, url in teaching)
    featured = latest_showcase(site.parent, [e[1] for e in entries if e[3] == 'showcase'])
    # Prefer the featured upload, then named folders, over identical legacy copies.
    entries.sort(key=lambda e: (e[1] != featured, e[3] != 'showcase', e[3] == 'miscellaneous'))
    cache = site / 'previews' / 'handouts'
    cache.mkdir(parents=True, exist_ok=True)
    used = set()
    cards = {}
    home = ''
    for title, pdf, url, category, folder in entries:
        digest = hashlib.sha256()
        with pdf.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        key = digest.hexdigest()
        if key in cards:
            continue
        preview = cache / (key[:20] + '.webp')
        used.add(preview)
        count = make_snippet(pdf, preview)
        thumbnail = preview.relative_to(site).as_posix() if preview.is_file() else None
        html = card(title, url, thumbnail, category, folder, count, pdf.stat().st_size)
        cards[key] = (title.casefold(), url, html)
        if pdf == featured:
            home = html
    # Retire only generated thumbnails whose source PDF is no longer listed.
    for old in cache.glob('*.webp'):
        if old not in used and re.fullmatch(r'[0-9a-f]{20}\.webp', old.name) and old.is_file():
            old.unlink()
    print('Study Shelf:', len(cards), 'PDFs')
    return ''.join(html for _, _, html in sorted(cards.values())), len(cards), home
