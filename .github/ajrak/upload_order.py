"""Order portfolio files by real uploads, independent of Pages staging times."""
import os
import subprocess
from pathlib import Path

CHECKOUT = Path(__file__).resolve().parents[2]


def upload_ranks(root, files, *, repo=None):
    """Return small integer ranks keyed by the original Paths. Newest ranks highest.

    One commit is one batch. Updating an existing file counts as an upload,
    but the automated visit tracker must not promote older apps.
    """
    root = Path(root).resolve()
    paths = {p: p.resolve().relative_to(root).as_posix() for p in files}
    if not paths:
        return {}
    checkout = Path(repo) if repo is not None else (root if (root / '.git').exists() else CHECKOUT)
    if (checkout / '.git').exists():
        try:
            log = subprocess.check_output(
                ['git', '--literal-pathspecs', 'log', '--topo-order', '--no-renames',
                 '--diff-filter=AMT', '--format=%x00%an', '--name-only', '-z', '--',
                 *paths.values()], cwd=checkout, stderr=subprocess.DEVNULL, timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:
            print('Upload history unavailable:', exc)
        else:
            # The leading NUL in the format plus -z separates commits with two
            # NULs. Within a commit paths are unquoted and separated by one NUL.
            latest = {}
            for i, batch in enumerate(os.fsdecode(log).lstrip('\0').split('\0\0')):
                author, _, names = batch.partition('\0\n')
                if author.casefold() in ('github-actions[bot]', 'github-actions'):
                    continue
                for name in names.split('\0'):
                    if name:
                        latest.setdefault(name, -i)
            if latest:
                # Unknown paths sort last, without consulting staged copy times.
                ranks = {v: n for n, v in enumerate(sorted(set(latest.values())), 1)}
                return {p: ranks.get(latest.get(name), 0) for p, name in paths.items()}

    # A local preview without Git still respects the file timestamps. Compress
    # them into ranks so sub-millisecond differences survive in JavaScript.
    times = {p: p.stat().st_mtime_ns for p in paths}
    ranks = {v: n for n, v in enumerate(sorted(set(times.values())), 1)}
    return {p: ranks[t] for p, t in times.items()}
