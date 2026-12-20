"""Build the categorized Reading Room and its single Home feature."""
import re

from pdf_cards import describe, pdf_card
from pdf_snippets import make_snippet, pdf_digest
from upload_order import CHECKOUT, upload_ranks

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


def pdf_uploads(site, collection='handouts'):
    """Only site/handouts and site/research are editable upload locations."""
    folder = site / collection
    if not folder.is_dir() or folder.is_symlink():
        return
    for pdf in sorted(folder.rglob('*')):
        parts = pdf.relative_to(folder).parts
        if (pdf.suffix.lower() != '.pdf' or not pdf.is_file() or pdf.is_symlink()
                or any(part.startswith('.') for part in parts)):
            continue
        yield pdf, pdf.relative_to(site).as_posix(), ' / '.join(parts[:-1])


def file_info(pages, size):
    info = ['PDF']
    if pages:
        info.append(f'{pages} page' + ('s' if pages != 1 else ''))
    info.append(f'{size / 1048576:.1f} MB' if size >= 1048576 else f'{max(1, round(size / 1024))} KB')
    return ' · '.join(info)


def shelf(site, teaching, visibility=None):
    """Return all cards, unique PDF count and at most one featured card."""
    entries = [(None, pdf, url, *category_for(folder))
               for pdf, url, folder in pdf_uploads(site)]
    entries.extend((title, pdf, url, *category_for('')) for title, pdf, url in teaching)
    root = site.parent
    ranks = upload_ranks(root, (e[1] for e in entries),
                         repo=root if (root / '.git').exists() else CHECKOUT)
    featured = min((e[1] for e in entries if e[3] == 'showcase'),
                   key=lambda pdf: (-ranks[pdf], pdf.as_posix()), default=None)
    # Prefer the featured upload, then named folders, over identical legacy copies.
    entries.sort(key=lambda e: (e[1] != featured, e[3] != 'showcase', e[3] == 'miscellaneous', -ranks[e[1]]))
    cache = site / 'previews' / 'handouts'
    cache.mkdir(parents=True, exist_ok=True)
    used = set()
    cards = {}
    home = ''
    seen = set()
    for title, pdf, url, category, folder in entries:
        key = pdf_digest(pdf)
        if key in seen:
            continue
        seen.add(key)
        details = describe(pdf, url, title)
        if visibility and not visibility.list_item('Reading Room', key, details['title'], folder, url):
            continue
        if visibility:
            details['title'] = visibility.display('Reading Room', key, details['title'])
        preview = cache / (key[:20] + '.webp')
        used.add(preview)
        count = make_snippet(pdf, preview)
        thumbnail = preview.relative_to(site).as_posix() if preview.is_file() else None
        html = pdf_card(details, url, thumbnail, category=category, folder=folder, rank=ranks[pdf],
                        info=file_info(count, pdf.stat().st_size))
        cards[key] = (-ranks[pdf], details['title'].casefold(), url, html)
        if category == 'showcase' and not home:
            home = html
    # Retire only generated thumbnails whose source PDF is no longer listed.
    for old in cache.glob('*.webp'):
        if old not in used and re.fullmatch(r'[0-9a-f]{20}\.webp', old.name) and old.is_file():
            old.unlink()
    print('Reading Room:', len(cards), 'PDFs')
    return ''.join(html for _, _, _, html in sorted(cards.values())), len(cards), home
