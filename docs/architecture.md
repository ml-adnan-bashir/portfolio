# Portfolio maintenance guide

## Source of truth

- `site/apps/`, `site/lecture-apps/` and `site/research-apps/` contain canonical existing applications. New apps are discovered recursively in `apps/`, `projects/`, `lecture-apps/`, `research-apps/` and `Almari/` both at the repository root and under `site/`. The first folder inside `lecture-apps/` identifies the course. The builder keeps links relative to the original uploads and skips compatibility redirects when scanning app folders.
- `Almari/` contains public standalone resources. Upload a self-contained HTML file or a directory with its relative assets. The catalog recognizes .html and .htm (case-insensitive) recursively, except the reserved `Almari/index.html` and hidden paths.
- `.github/ajrak/` holds the theme's source templates and build logic. Do not manually edit the generated home page to add catalog entries.
- `scripts/legacy-routes.json` maps historical root URLs to their canonical applications. Keep these mappings when moving resources; never overwrite an existing URL silently.

## Study Shelf

The builder scans `handouts/` and `site/handouts/` recursively for PDF files, ignoring hidden paths and symbolic links. The [upload guide](../handouts/README.md) lists the seven categories. Home shows only the latest Showcase upload. The builder reads Git history from the checkout because staging timestamps change on every deployment. The full collection at `#handouts` supports combined category and title filtering. Each PDF is indexed once.

The builder copies the six moved PDFs to their original public URLs in the staging directory using [the alias map](../.github/ajrak/pdf-aliases.json). If a PDF moves again, update that map. Existing files at old paths are preserved. Research lists PDFs from `research/` and `site/research/` alongside existing published papers. Its full-page previews use a separate `research-` prefix in the shared preview cache. Older diagram URLs are preserved. Teaching reads the [semester list](../.github/ajrak/courses.json), with the first entry current and the rest archived. Each row contains a course code, title, program and short description.

Poppler and Pillow create WebP details in the staged `site/previews/handouts/` folder. The build samples the first three pages and scores contrast, color and whitespace. The workflow saves the generated header and thumbnails alongside the index on `master` so both Pages builds serve the same files. The thumbnails are reused by PDF content hash and removed when no longer referenced. A PDF that cannot be rendered still gets a link. Install `poppler-utils` and `python3-pil` for local preview generation on Ubuntu.

## Public links

- Home: `/portfolio/`
- Collection: `/portfolio/Almari/`
- Direct upload: `/portfolio/Almari/<filename>.html`

Use the exact file-name casing. Existing root app URLs are generated in the Pages staging tree, not stored in the repository root. The Almari archive links point to the original apps rather than duplicating their source code.

## Release flow

1. Commit an upload to master.
2. GitHub Actions adds the existing shared visit tracker to non-redirect HTML.
3. The Ajrak builder creates the visitor catalog and navigation in a separate staging directory, retains relative resource paths, and recreates historical URLs.
4. The release validator checks required navigation pages, every Almari tile and historical URL target. Regression tests exercise the newly rendered pages at phone and desktop widths.
5. Pages deployment occurs only after the build and validation succeed.

To preview locally, work in a disposable staging copy, not the checked-out source tree. From the repository root:

```sh
python3 -m unittest discover -s tests -v
stage=$(mktemp -d)
git archive HEAD | tar -x -C "$stage"
python3 .github/ajrak/build.py "$stage/site"
python3 -m http.server 8000 --directory "$stage"
```

The workflow also instruments HTML before staging; a local preview omits that separate instrumentation step. Some production analytics and header URLs are tied to the published site origin.

## Publishing safety

Everything uploaded to the public repository can be accessed by visitors, even when not listed in the catalog. Do not upload student marks, credentials, unpublished private data, or confidential records. Client-side password prompts and hidden links are not access control. Keep sensitive tools and server-side secrets outside the public Pages repository.

## Maintenance

Before deleting or relocating a published file, identify existing direct URLs and relative assets. Keep URL changes atomic and update the compatibility map. Review the Actions logs if a release fails. The validation checks collection discovery and known routes; it is not a full browser, accessibility or security audit.

## Unified public collection

Apps Almari opens at `#apps`. `#almari` remains an alias. Its collections are `#research-apps`, `#lecture-apps` and `#misc-apps`. The latter includes both general apps and Almari uploads. `#all-projects` lists the complete collection. Home search scans public catalog links locally. Private analytics and builder pages are excluded from search.

Historical Almari redirects are not separate public tiles when their target is already listed. Unique uploads remain automatically discoverable. App tiles do not show their source folder. CloudLens (Footage Review) is intentionally unlisted while its direct URLs remain functional.
