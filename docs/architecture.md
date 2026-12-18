# Portfolio maintenance guide

## Source of truth

Keep one editable copy of each website file in [site/](../site/). Use the [upload table](../README.md#where-to-upload) for direct GitHub links. The root `index.html` forwards visitors to the public site.

- The App Store scans `site/apps/`, `site/lecture-apps/` and `site/research-apps/` recursively for HTML and HTM files. The first directory under `site/lecture-apps/` identifies the course. Keep dependencies alongside the app.
- [Ajrak](../.github/ajrak/) contains the source templates and build logic. The workflow refreshes `site/index.html` and `site/portfolio-header.html` from these templates. Manual edits to generated catalog entries disappear on the next build.
- [HTML routes](../scripts/legacy-routes.json) and [PDF aliases](../.github/ajrak/pdf-aliases.json) preserve previous public addresses. Each map links an old repository path directly to its current destination. The build generates these compatibility files only in its staging copy. Keep the old paths reserved.
- Upload order follows Git history. Renames from the old locations retain their original position. Replacing the actual contents counts as an update. Automated tracking changes do not affect the order.

## Reading Room and Research

The builder scans [site/handouts/](../site/handouts/README.md) and [site/research/](../site/research/README.md) recursively for PDFs, ignoring hidden files and symbolic links. Home shows the newest Showcase upload. Reading Room supports category and title filtering and lists each PDF once. Research sorts papers by publication year. Existing linked resources in `site/pdfs/` keep their published addresses.

Teaching reads the [semester list](../.github/ajrak/courses.json), with the current semester first. Each row contains a course code, title, program and short description.

Poppler and Pillow create WebP details in the staged `site/previews/handouts/` folder. The build samples the first three pages and scores contrast, color and whitespace. The workflow saves the generated header and thumbnails alongside the index on `master` so both Pages builds serve the same files. The thumbnails are reused by PDF content hash and removed when no longer referenced. A PDF that cannot be rendered still gets a link. Install `poppler-utils` and `python3-pil` for local preview generation on Ubuntu.

## Public links

[Home](https://ml-adnan-bashir.github.io/portfolio/) links to the [App Store](https://ml-adnan-bashir.github.io/portfolio/site/index.html#apps), [Research](https://ml-adnan-bashir.github.io/portfolio/site/index.html#research) and [Reading Room](https://ml-adnan-bashir.github.io/portfolio/site/index.html#handouts). Use exact filename casing for direct links. Historical Almari addresses remain available through the Pages build.

## Release flow

1. Commit an upload to master.
2. GitHub Actions adds the existing shared visit tracker to non-redirect HTML.
3. The Ajrak builder creates the visitor catalog and navigation in a separate staging directory, retains relative resource paths, and recreates historical URLs.
4. The release validator checks required navigation pages, every App Store tile and historical URL target. Regression tests exercise the newly rendered pages at phone and desktop widths.
5. Pages deployment occurs only after the build and validation succeed.

Run these commands from the repository root to preview a disposable copy.

```sh
stage=$(mktemp -d)
cp -R index.html site "$stage/"
python3 .github/ajrak/build.py "$stage/site"
PORTFOLIO_SITE="$stage/site" python3 -m unittest discover -s tests -v
python3 -m http.server 8000 --directory "$stage"
```

The workflow also instruments HTML before staging; a local preview omits that separate instrumentation step. Some production analytics and header URLs are tied to the published site origin.

## Publishing safety

Everything uploaded to the public repository can be accessed by visitors, even when not listed in the catalog. Do not upload student marks, credentials, unpublished private data, or confidential records. Client-side password prompts and hidden links are not access control. Keep sensitive tools and server-side secrets outside the public Pages repository.

## Maintenance

Before deleting or relocating a published file, identify existing direct URLs and relative assets. Keep URL changes atomic and update the compatibility map. Review the Actions logs if a release fails. Validation checks collection discovery and known routes. Review browser behavior, accessibility and security separately.

## Unified public collection

App Store opens at `#apps`. `#almari` remains an alias. Its collections are `#research-apps`, `#lecture-apps` and `#misc-apps`. Miscellaneous Apps draws from `site/apps/`. `#all-projects` lists the complete collection. Home search scans public catalog links locally. Private analytics and builder pages are excluded from search.

Historical Almari redirects are not separate public tiles when their target is already listed. Unique uploads remain automatically discoverable. App tiles do not show their source folder. CloudLens (Footage Review) is intentionally unlisted while its direct URLs remain functional.
