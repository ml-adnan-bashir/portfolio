"""Build full first pages for Research and landscape details for Study Shelf."""
import hashlib
from io import BytesIO
from pathlib import Path
import re
import subprocess


def _run(*args):
    return subprocess.run(args, check=True, timeout=10, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL).stdout


def pdf_digest(pdf):
    digest = hashlib.sha256()
    with pdf.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def make_cover(pdf, output):
    """Keep the entire first page, including landscape diagrams."""
    if output.is_file() and output.stat().st_size:
        return True
    try:
        from PIL import Image
        data = _run('pdftoppm', '-singlefile', '-f', '1', '-scale-to', '1440', str(pdf.resolve()))
        with Image.open(BytesIO(data)) as page:
            page.save(output, 'WEBP', quality=92)
        return True
    except (ImportError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f'Research preview unavailable for {pdf.name!r}: {error}')
        return False


def _detail(page):
    """Score strips at icon size, where fine print fades and graphics stand out."""
    from PIL import Image, ImageStat

    small = page.resize((max(1, page.width // 6), max(1, page.height // 6)), Image.Resampling.BOX)
    bounds = small.convert('L').point(lambda v: 255 if v < 230 else 0).getbbox()
    if not bounds:
        return 0, None
    left, top, right, bottom = bounds
    width = min(small.width, 2 * small.height, max(right - left + 12, small.width // 2))
    height = max(1, width // 2)
    x = max(0, min((left + right - width) // 2, small.width - width))
    start = max(0, min(top - 5, small.height - height))
    end = min(small.height - height, max(start, bottom - height + 5))
    best, box = 0, None
    positions = range(start, end + 1, max(1, height // 9))
    for y in [max(0, start - height // 4), *positions]:
        patch = small.crop((x, y, x + width, y + height)).resize((72, 36))
        grey = patch.convert('L')
        contrast = ImageStat.Stat(grey).stddev[0]
        color = ImageStat.Stat(patch.convert('HSV').getchannel('S')).mean[0]
        # Favor visual variety, and penalize cutting through a line of text.
        cut = sum(ImageStat.Stat(grey.crop((0, i, 72, i + 1))).stddev[0] for i in (0, 35))
        detail = contrast + .55 * color
        score = max(.35 * detail, detail - .75 * cut) * (2 + min(3.5, grey.entropy()))
        if score > best:
            best, box = score, (x, y, x + width, y + height)
    if not box:
        return 0, None
    return best, page.crop(tuple(v * 6 for v in box))


def make_snippet(pdf: Path, output: Path) -> int | None:
    """Return the page count when known. A missing image signals a fallback tile."""
    count = None
    try:
        source = str(pdf.resolve())
        match = re.search(rb'^Pages:\s+(\d+)', _run('pdfinfo', source), re.M)
        if not match:
            return None
        count = int(match[1])
        # The thumbnail filename includes a digest of the original PDF.
        if output.is_file() and output.stat().st_size:
            return count
        from PIL import Image
        score, best = 0, None
        for number in range(1, min(count, 3) + 1):
            data = _run('pdftoppm', '-singlefile', '-f', str(number), '-scale-to', '1560', source)
            with Image.open(BytesIO(data)) as page:
                value, crop = _detail(page)
            # Keep the earlier page if the next one is only marginally better.
            if value > score:
                score, best = value * 1.1, crop
        if best is not None:
            output.parent.mkdir(parents=True, exist_ok=True)
            best.resize((800, 400), Image.Resampling.LANCZOS).save(output, 'WEBP', quality=90)
    except (ImportError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f'PDF preview unavailable for {pdf.name!r}: {error}')
    return count
