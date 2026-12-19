from pathlib import Path
import json, hashlib, re
root=Path("site/on-the-house")
manifest=root/"assets/export-manifest.json"
data=json.loads(manifest.read_text())
for item in data["files"]:
    path=root/item["path"]
    if path.suffix!=".html": continue
    content=path.read_text()
    for name in ["app.js","styles.css"]:
        version=hashlib.sha256((root/"assets"/name).read_bytes()).hexdigest()[:12]
        content=re.sub(re.escape("assets/"+name)+r'(?:\?v=[a-f0-9]+)?(?=")',"assets/"+name+"?v="+version,content)
    path.write_text(content)
    item.update(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
manifest.write_text(json.dumps(data,separators=(",",":")))
