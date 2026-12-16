"""Publish research PDFs separately from course materials."""
import re

from handouts import pdf_uploads
from pdf_cards import describe, pdf_card
from pdf_snippets import make_cover, pdf_digest


def research_papers(site, published):
    # Pages already synchronizes this preview directory back to the branch.
    # Keep separate filenames and cleanup rules for full pages and shelf crops.
    cache = site / 'previews' / 'handouts'
    cache.mkdir(parents=True, exist_ok=True)
    entries = list(published)
    entries.extend((None, pdf, url, None)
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
        details = describe(pdf, url, title)
        # Publication order is independent of upload and replacement dates.
        # Unknown years follow dated work. Ties use the title, then the URL.
        year = int(details.get('year') or 0)
        links[key] = (-year, details['title'].casefold(), url,
                      pdf_card(details, url, cover))
    for old in cache.glob('research-*.webp'):
        if old not in used and re.fullmatch(r'research-[0-9a-f]{20}\.webp', old.name) and old.is_file():
            old.unlink()
    return ''.join(link for _, _, _, link in sorted(links.values()))
