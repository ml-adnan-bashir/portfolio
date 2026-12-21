"""Keep shared portfolio assets in sync when browsers cache old app URLs."""
import hashlib
import re

TRACKER = re.compile(rb"""(<script\b[^>]*?\bsrc=["'](?:https://ml-adnan-bashir\.github\.io)?(?:/portfolio/site/|(?:\.\.?/)*)page-visits\.js)(?:\?[^"']*)?(?=["'])""", re.I)


def version_tracker(site):
    tracker = site / "page-visits.js"
    stamp = hashlib.sha256(tracker.read_bytes()).hexdigest()[:12].encode()
    return lambda html: TRACKER.sub(rb"\g<1>?v=" + stamp, html)
