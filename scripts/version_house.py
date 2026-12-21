from pathlib import Path
import json, hashlib, re
from portfolio_assets import version_tracker
add_tracker_version = version_tracker(Path("site"))
root=Path("site/on-the-house")
manifest=root/"assets/export-manifest.json"
data=json.loads(manifest.read_text())
collector="https://portfolio-visit-reports.ml-adnan-bashir.chatgpt.site/collect"
tracker="/portfolio/site/page-visits.js"
assets=root/"assets"
versions={name:hashlib.sha256((assets/name).read_bytes()).hexdigest()[:12] for name in ["app.js","styles.css"]}
entries={row["path"]:row for row in data["files"]}
# Discover new HTML even if an upload is not in the original export manifest.
for path in sorted(root.rglob("*")):
    if path.is_symlink() or not path.is_file() or path.suffix.lower() not in {".htm",".html"}:
        continue
    content=path.read_text()
    for name,version in versions.items():
        content=re.sub(re.escape("assets/"+name)+r'(?:\?v=[a-f0-9]+)?(?=")',"assets/"+name+"?v="+version,content)
    if collector not in content:
        content=content.replace("connect-src 'self';", "connect-src 'self' "+collector+";")
    if tracker not in content:
        script=f'<script defer data-standalone src="{tracker}"></script>'
        content,n=re.subn(r'</body\s*>',script+'</body>',content,count=1,flags=re.I)
        if not n:
            content+=script
    path.write_bytes(add_tracker_version(content.encode()))
    item=entries.get(path.relative_to(root).as_posix())
    if item is not None:
        item.update(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
manifest.write_text(json.dumps(data,separators=(",",":")))
