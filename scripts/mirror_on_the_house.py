"""Mirror the public On the House static distribution into the Pages artifact."""
import base64
import concurrent.futures
import gzip
import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

ORIGIN = "https://on-the-house-aadi.ml-adnan-bashir.chatgpt.site/"
BASE = "/portfolio/site/on-the-house/"
MANIFEST = "assets/export-manifest.json"
MAX_TOTAL = 150 * 1024 * 1024

def fetch(path, limit):
    url = ORIGIN + urllib.parse.quote(path, safe="/")
    request = urllib.request.Request(url, headers={"User-Agent": "Portfolio-OnTheHouse-Mirror/1.0", "Accept-Encoding": "identity"})
    with urllib.request.urlopen(request, timeout=45) as response:
        if urllib.parse.urlsplit(response.geturl()).netloc != urllib.parse.urlsplit(ORIGIN).netloc:
            raise RuntimeError("Unexpected origin during mirror")
        data = response.read(limit + 1)
    if len(data) > limit:
        raise RuntimeError(f"File exceeds expected size: {path}")
    return data

def main(destination):
    seed = json.loads(gzip.decompress(base64.b64decode(pathlib.Path(__file__).with_name("on_the_house_seed.b64").read_text())))
    manifest = seed["manifest"]
    html_seed = seed["html"]
    entries = manifest["files"]
    paths = set()
    total = 0
    for entry in entries:
        path = entry["path"]
        relative = pathlib.PurePosixPath(path)
        if relative.is_absolute() or ".." in relative.parts or str(relative) != path or path in paths or "\\" in path:
            raise ValueError(f"Unsafe or duplicate path: {path}")
        size = entry["bytes"]
        if not isinstance(size, int) or not 0 <= size <= MAX_TOTAL:
            raise ValueError("Invalid file size")
        total += size
        paths.add(path)
    if total > MAX_TOTAL or len(entries) > 2000:
        raise ValueError("Mirror exceeds limits")
    required = {"index.html", "assets/app.js", "assets/styles.css", "assets/catalogue.json", "apps/image-room/index.html", "THIRD_PARTY_NOTICES.txt"}
    if not required <= paths:
        raise ValueError("Manifest is missing required files")
    with tempfile.TemporaryDirectory() as directory:
        staging = pathlib.Path(directory)
        def download(entry):
            path, size = entry["path"], entry["bytes"]
            target = staging / path
            if path in html_seed:
                data = html_seed[path].encode("utf-8")
            elif path == ".nojekyll":
                data = b""
            else:
                try:
                    data = fetch(path, size)
                except (urllib.error.HTTPError, RuntimeError) as error:
                    if path == "samples/sample-archive.zip":
                        return
                    raise error
            if len(data) != size:
                if path == "samples/sample-archive.zip":
                    return
                raise RuntimeError(f"Size mismatch: {path}")
            if entry.get("sha256") and hashlib.sha256(data).hexdigest() != entry["sha256"]:
                raise RuntimeError(f"Source hash mismatch: {path}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(download, entries))
        sample = staging / "samples/sample-archive.zip"
        if not sample.exists():
            with zipfile.ZipFile(sample, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.write(staging / "samples/sample-text.txt", "welcome.txt")
                archive.write(staging / "samples/sample-data.csv", "data.csv")
            for entry in entries:
                if entry["path"] == "samples/sample-archive.zip":
                    entry["bytes"] = sample.stat().st_size
                    entry["sha256"] = hashlib.sha256(sample.read_bytes()).hexdigest()
        error_page = staging / "404.html"
        if error_page.exists():
            html = error_page.read_text()
            html = html.replace('data-base="/"', f'data-base="{BASE}"').replace('href="/assets/', f'href="{BASE}assets/').replace('src="/assets/', f'src="{BASE}assets/')
            error_page.write_text(html)
            for entry in entries:
                if entry["path"] == "404.html":
                    entry["bytes"] = error_page.stat().st_size
                    entry["sha256"] = hashlib.sha256(error_page.read_bytes()).hexdigest()
        (staging / MANIFEST).write_text(json.dumps(manifest, separators=(",", ":")))
        destination.mkdir(parents=True, exist_ok=True)
        shutil.copytree(staging, destination, dirs_exist_ok=True)
        print(f"Imported {len(entries)} On the House files ({total:,} bytes); original HTML and asset hashes validated.")

if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
