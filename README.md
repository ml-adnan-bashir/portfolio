# Adnan Bashir — Personal Portfolio

[Visit the portfolio](https://ml-adnan-bashir.github.io/portfolio/) · [App Store](https://ml-adnan-bashir.github.io/portfolio/site/index.html#apps) · [Reading Room](https://ml-adnan-bashir.github.io/portfolio/site/index.html#handouts)

An academic and professional portfolio for machine learning, artificial intelligence, cybersecurity, interactive teaching and research tools. This repository is the source of a personal website, not a general-purpose software library.

## Repository layout

| Directory | Purpose |
| --- | --- |
| `site/` | Canonical website, applications, shared Ajrak styles, assets and published resources |
| [`research/`](research/) | Research papers and diagrams in PDF format |
| [`handouts/`](handouts/) | Categorized Reading Room PDFs and the Home feature |
| `apps/` | General app uploads and existing compatibility URLs |
| `lecture-apps/` | Lecture uploads grouped by course and existing compatibility URLs |
| `research-apps/` | Research tool uploads and existing compatibility URLs |
| `projects/` | Project uploads and historical project URLs |
| `Almari/` | Public standalone HTML uploads and archived resource links |
| `templates/` | Reusable HTML starter templates |
| `scripts/` | Discovery, URL migration and validation utilities |
| `tests/` | Automated regression tests |
| `docs/` | Repository maintenance and publishing documentation |
| `.github/` | Ajrak source templates, build logic and Pages workflow |

The root HTML files are the main navigation entry points. Existing historical app URLs are generated during deployment so previously shared bookmarks and QR codes remain valid.

## Publishing

[Upload research PDFs](https://github.com/ml-adnan-bashir/portfolio/upload/master/research) to add papers or diagrams to [Research](https://ml-adnan-bashir.github.io/portfolio/site/index.html#research). Each upload gets a first-page preview and a download link.

Upload PDFs to the [Reading Room folders](handouts/). Only the latest PDF in [Showcase](https://github.com/ml-adnan-bashir/portfolio/upload/master/handouts/showcase) appears on Home. Both the full collection and the featured document include a preview, an open link and a download button.

Update the [teaching record](.github/ajrak/courses.json) when a semester changes. Put the current term first and keep older terms in reverse chronological order.

Commit a public `.html` or `.htm` file to `master`. The site adds it to its collection and Home search after the upload workflow deploys. You can use the folders below either at the repository root or inside `site/`. Keep supporting assets alongside the file.

| Example upload | Where it appears |
| --- | --- |
| `lecture-apps/cs-260/CS260_Practice.html` | Lecture Apps → Computer Networks |
| `site/lecture-apps/cs-344/week-13/index.html` | Lecture Apps → Artificial Intelligence |
| `research-apps/demo/index.html` | Research Apps |
| `apps/tool.html`, `projects/tool.html`, `Almari/tool.html` | App Store → Miscellaneous Apps |

Use a descriptive HTML title. A new course folder such as `lecture-apps/cs-630/` can include a `course.txt` file with the display name on its first line. Standalone repository-root uploads with a course prefix such as `CS260_` appear under that course. Other standalone uploads go to Miscellaneous Apps. Keep existing navigation files, historical redirects and `Almari/index.html` intact. No manual index edits are needed. See [the maintenance guide](docs/architecture.md).

Run the lightweight regression tests with:

```sh
python3 -m unittest discover -s tests -v
```

## Display order

The App Store and Reading Room show the latest uploads first. Replacing a file moves it up. Files uploaded together are listed alphabetically. Lecture Apps keeps courses together and puts the course with the most recent upload first. All projects lists apps across courses in a single grid.

Research shows the latest publication year first. Undated PDFs follow the dated papers. Each collection has its own sort menu, saved in the current browser. The header keeps a consistent order.

CyberCraft has a dedicated header link and Home feature. Its original `site/lecture-apps/cybercraft/` URL remains valid and it no longer counts as an App Store listing. The PDF Showcase remains independent.

## Ownership and usage

This is a personal portfolio. Publication of source does not by itself grant a blanket open-source license. Individual projects, third-party assets and dependencies may have their own notices or terms. For security issues, see [SECURITY.md](SECURITY.md).

App Store groups Research Apps, Lecture Apps and Miscellaneous Apps under one tab. The separate source folders and historical URLs remain intact. The Home search indexes public catalog and document links locally in the browser.
