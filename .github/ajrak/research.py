"""Publish research PDFs separately from course materials."""
import re
from html import escape
from urllib.parse import quote

from handouts import display_name, pdf_uploads
from pdf_snippets import make_cover, pdf_digest


def paper_link(title, url, cover):
    label = escape(title)
    href = quote(url)
    preview = (f'<img src="{quote(cover)}" alt="" loading="lazy" decoding="async">'
               if cover else f'<span>{label}</span>')
    return (
        '<div class="research-paper">'
        f'<a class="paper-open" href="{href}" target="_blank" rel="noopener noreferrer" '
        f'aria-label="{label} (PDF)" title="Open {label} in a new tab">{preview}</a>'
        f'<a class="paper-download" href="{href}" download aria-label="Download {label} PDF" '
        'title="Download PDF"><svg viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/></svg></a></div>'
    )


def research_papers(site, published):
    # Pages already synchronizes this preview directory back to the branch.
    # Keep separate filenames and cleanup rules for full pages and shelf crops.
    cache = site / 'previews' / 'handouts'
    cache.mkdir(parents=True, exist_ok=True)
    entries = list(published)
    entries.extend((display_name(pdf), pdf, url, None)
                   for pdf, url, _ in pdf_uploads(site, 'research'))
    links = {}
    used = set()
    for title, pdf, url, cover in entries:
        key = pdf_digest(pdf)
        if key in links:
            continue
        if not cover or not (site / cover).is_file():
            preview = cache / f'research-{key[:20]}.webp'
            used.add(preview)
            cover = preview.relative_to(site).as_posix() if make_cover(pdf, preview) else None
        links[key] = (title.casefold(), url, paper_link(title, url, cover))
    for old in cache.glob('research-*.webp'):
        if old not in used and re.fullmatch(r'research-[0-9a-f]{20}\.webp', old.name) and old.is_file():
            old.unlink()
    return ''.join(link for _, _, link in sorted(links.values()))
