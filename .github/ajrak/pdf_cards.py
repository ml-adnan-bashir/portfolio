"""Common titles, credits and thumbnail links for public portfolio PDFs."""
import json
import re
import subprocess
from html import escape
from pathlib import Path
from urllib.parse import quote

OWNER = 'ADNAN BASHIR'
BRAND = 'Bashir Benchmark'
TITLES = {key.casefold(): value for key, value in
          json.loads(Path(__file__).with_name('pdf-titles.json').read_text()).items()}
ACRONYMS = {s.casefold(): s for s in
            'AI ML NLP CS IT ICT CNN RNN LSTM MCQ MCQs NET NAT ICS NTS NUST SAT GRE IELTS '
            'NCSA PDF TCP IP DNS IoT DRUM SORT FYP'.split()}
MINOR = set('a an and as at by for from in of on or the to via with'.split())


def proper_names(text):
    text = re.sub(r'\badnan[\s_-]+bashir\b', OWNER, text, flags=re.I)
    return re.sub(r'\bbashir[\s_-]+benchmark\b', BRAND, text, flags=re.I)


def display_name(pdf):
    """Build a legible fallback without changing the path or breaking course codes."""
    raw = re.sub(r'^\d{1,3}[_.-]+(?=[A-Za-z])', '', pdf.stem)
    words = re.sub(r'[\s_-]+', ' ', raw).strip().split()
    result = []
    for index, word in enumerate(words):
        key = word.casefold()
        if key in ACRONYMS:
            word = ACRONYMS[key]
        elif re.fullmatch(r'[a-z]{2,5}\d{3,4}', key):
            word = word.upper()
        elif index and key in MINOR and index < len(words)-1:
            word = key
        elif word.islower():
            word = word[:1].upper() + word[1:]
        result.append(word)
    return proper_names(' '.join(result).replace('NAT ICS', 'NAT-ICS') or pdf.stem)


def pdf_metadata(pdf):
    """Only use public title and name fields. A failed read still leaves a usable card."""
    try:
        info = subprocess.run(['pdfinfo', str(pdf.resolve())], capture_output=True, check=True,
                              timeout=8).stdout.decode('utf-8', errors='replace')
    except (OSError, subprocess.SubprocessError):
        return {}
    return dict(re.findall(r'^(Title|Author):[ \t]*(.*)$', info, re.M))


def describe(pdf, url, title=None):
    if pdf.name.casefold() in TITLES:
        return TITLES[pdf.name.casefold()]
    metadata = pdf_metadata(pdf)
    embedded = ' '.join(metadata.get('Title', '').split())
    if (not 2 <= len(embedded) <= 180 or '_' in embedded or
            re.match(r'^(untitled|microsoft (word|powerpoint)|document\d*\b|scan\b|.*\.(pdf|docx?|pptx?)$)', embedded, re.I)):
        embedded = ''
    clean = display_name(pdf)
    name = proper_names(title or embedded or clean)
    credit = ''
    folder = url.rsplit('/', 1)[0].replace('_', ' ').replace('-', ' ')
    source = proper_names(' '.join([clean, name, folder, metadata.get('Author', '')]))
    if BRAND in source or re.search(
            r'\b(?:NET (?:Math(?:ematics)?|Physics|MCQs?|English|Chemistry|Prep|Practice)|NAT-ICS|NUST Entry Test)\b',
            source, re.I):
        credit = BRAND
    elif OWNER in name or OWNER in clean or re.match(r'^ADNAN BASHIR(?:$|[,–—])', proper_names(metadata.get('Author', ''))):
        credit = OWNER
    # Let the byline carry explicit filename credits just once.
    if credit:
        prefix = rf'^{credit}\s*[-—·: ]+'
        suffix = rf'\s+(?:by )?{credit}$'
        name = re.sub(prefix + '|' + suffix, '', name, flags=re.I).strip() or name
        if name == credit:
            credit = ''
    year = ''
    if re.search(r'(?:^|/)research/', url):
        # Prefer an explicit filename year. Never substitute PDF creation time.
        year_pattern = r'(?:^|\s)\(?((?:19|20)\d{2})\)?(?=\s|$)'
        years = re.findall(year_pattern, clean) or re.findall(year_pattern, name)
        if years:
            year = years[-1]
            if name == clean:
                name = re.sub(rf'^(?:\(?{year}\)?\s+)|(?:\s+\(?{year}\)?)$', '', name).strip() or name
    return {'title': name, 'credit': credit, 'year': year}


def pdf_card(details, url, thumbnail, *, category='', folder='', info='', rank=0):
    """Put the title before the thumbnail, keeping open and download as sibling links."""
    shelf = bool(category)
    wrapper, link, save = (('shelf-card', 'shelf-open', 'shelf-save') if shelf else
                           ('research-paper', 'paper-open', 'paper-download'))
    attrs = f' data-category="{escape(category)}"' if shelf else ''
    if shelf:
        attrs += f' data-upload-rank="{int(rank)}"'
    else:
        attrs += f' data-publication-year="{int(details.get("year") or 0)}"'
    href = quote(url)
    title = escape(details['title'])
    subtitle = escape(details.get('subtitle', ''))
    credit = escape(details.get('credit', ''))
    year = escape(details.get('year', ''))
    if shelf:
        folders = [proper_names(part) for part in folder.split(' / ')]
        kicker = escape(' / '.join(part for part in folders if part != credit))
    else:
        kicker = year or 'PDF'
    label = ' · '.join(x for x in (title, subtitle, credit, year) if x)
    caption = f'<span class="pdf-subtitle">{subtitle}</span>' if subtitle else ''
    byline = f'<span class="pdf-credit">{credit}</span>' if credit else ''
    note = f'<small>{escape(info)}</small>' if info else ''
    image = (f'<img src="{quote(thumbnail)}" alt="" loading="lazy" decoding="async">'
             if thumbnail else '<svg class="pdf-fallback" aria-hidden="true" viewBox="-48 -48 96 96"><use href="#flower"/></svg>')
    return (
        f'<div class="{wrapper}"{attrs}>'
        '<svg class="pdf-trim" aria-hidden="true" viewBox="0 0 1344 48" preserveAspectRatio="xMidYMid slice">'
        '<rect width="1344" height="48" fill="url(#blockprint)"/></svg>'
        f'<a class="{link}" href="{href}" target="_blank" rel="noopener noreferrer" '
        f'aria-label="{label} (PDF)" title="Open {label} in a new tab">'
        f'<span class="shelf-copy"><span class="shelf-folder">{kicker}</span>'
        f'<strong>{title}</strong>{caption}{byline}{note}</span>'
        f'<span class="pdf-preview">{image}</span></a>'
        f'<a class="{save}" href="{href}" download aria-label="Download {label} PDF" title="Download PDF">'
        '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/></svg>'
        '</a></div>'
    )
