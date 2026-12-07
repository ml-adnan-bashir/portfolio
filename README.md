# Adnan Bashir — Personal Portfolio

[Visit the portfolio](https://ml-adnan-bashir.github.io/portfolio/) · [Almari](https://ml-adnan-bashir.github.io/portfolio/Almari/)

An academic and professional portfolio for machine learning, artificial intelligence, cybersecurity, interactive teaching and research tools. This repository is the source of a personal website, not a general-purpose software library.

## Repository layout

| Directory | Purpose |
| --- | --- |
| `site/` | Canonical website, applications, shared Ajrak styles, assets and published resources |
| `apps/` | Compatibility URLs for general applications |
| `lecture-apps/` | Compatibility URLs for course activities |
| `research-apps/` | Compatibility URLs for research tools |
| `projects/` | Historical project URLs |
| `Almari/` | Public standalone HTML uploads and archived resource links |
| `templates/` | Reusable HTML starter templates |
| `scripts/` | Discovery, URL migration and validation utilities |
| `tests/` | Automated regression tests |
| `docs/` | Repository maintenance and publishing documentation |
| `.github/` | Ajrak source templates, build logic and Pages workflow |

The root HTML files are the main navigation entry points. Existing historical app URLs are generated during deployment so previously shared bookmarks and QR codes remain valid.

## Publishing

Upload public HTML files to `Almari/` for automatic listing; place categorized applications in the appropriate canonical directory inside `site/`. The Pages workflow instruments HTML, builds the catalog, verifies the release and deploys it. No manual index update is required. See [the maintenance guide](docs/architecture.md).

Run the lightweight regression tests with:

```sh
python3 -m unittest discover -s tests -v
```

## Ownership and usage

This is a personal portfolio. Publication of source does not by itself grant a blanket open-source license. Individual projects, third-party assets and dependencies may have their own notices or terms. For security issues, see [SECURITY.md](SECURITY.md).

The visitor site displays Apps and Almari as one alphabetically sorted collection. The separate source folders and historical URLs remain intact. The Home search indexes public catalog and document links locally in the browser.
