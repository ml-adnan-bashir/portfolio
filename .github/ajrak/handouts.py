"""Build the public PDF collection and the matching Home cards."""
import hashlib
import re
from html import escape
from urllib.parse import quote

from pdf_snippets import make_snippet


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


def card(title, href, thumbnail, folder, pages, size):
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
    group = f'<span class="shelf-folder">{escape(folder)}</span>' if folder else ''
    return (
        '<div class="shelf-card">'
        f'<a class="shelf-open" href="{url}" target="_blank" rel="noopener">'
        f'<span class="shelf-preview">{image}</span>'
        f'<span class="shelf-copy">{group}<strong>{name}</strong><small>{" · ".join(info)}</small></span></a>'
        f'<a class="shelf-save" href="{url}" download aria-label="Download {name}" title="Download PDF">'
        '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/></svg>'
        '</a></div>'
    )


def shelf(site, teaching):
    """Keep existing public teaching URLs intact. Research papers stay in Papers."""
    entries = [(display_name(pdf), pdf, url, folder) for pdf, url, folder in pdf_uploads(site)]
    entries.extend((title, pdf, url, '') for title, pdf, url in teaching)
    cache = site / 'previews' / 'handouts'
    cache.mkdir(parents=True, exist_ok=True)
    used = set()
    cards = []
    for title, pdf, url, folder in sorted(entries, key=lambda e: (e[0].casefold(), e[2])):
        digest = hashlib.sha256()
        with pdf.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        preview = cache / (digest.hexdigest()[:20] + '.webp')
        used.add(preview)
        count = make_snippet(pdf, preview)
        thumbnail = preview.relative_to(site).as_posix() if preview.is_file() else None
        cards.append(card(title, url, thumbnail, folder, count, pdf.stat().st_size))
    # Retire only generated thumbnails whose source PDF is no longer listed.
    for old in cache.glob('*.webp'):
        if old not in used and re.fullmatch(r'[0-9a-f]{20}\.webp', old.name) and old.is_file():
            old.unlink()
    print('Study Shelf:', len(cards), 'PDFs')
    return ''.join(cards), len(cards)
