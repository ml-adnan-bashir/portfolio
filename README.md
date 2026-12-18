# Adnan Bashir — Personal Portfolio

[Visit the portfolio](https://ml-adnan-bashir.github.io/portfolio/) · [App Store](https://ml-adnan-bashir.github.io/portfolio/site/index.html#apps) · [Reading Room](https://ml-adnan-bashir.github.io/portfolio/site/index.html#handouts)

An academic and professional portfolio for machine learning, artificial intelligence, cybersecurity, interactive teaching and research tools. This repository is the source of a personal website, not a general-purpose software library.

## Where to upload

All public files live under [site/](site/). Choose a destination below, upload to `master` and wait for **Track portfolio HTML uploads** to finish in GitHub Actions. Replace the existing file at its original path when updating an app. The portfolio rebuilds its catalog, search results and navigation automatically.

| Content | Destination | Upload |
| --- | --- | --- |
| Computer Networks | [site/lecture-apps/cs-260/](site/lecture-apps/cs-260/) | [Upload](https://github.com/ml-adnan-bashir/portfolio/upload/master/site/lecture-apps/cs-260) |
| Artificial Intelligence | [site/lecture-apps/cs-344/](site/lecture-apps/cs-344/) | [Upload](https://github.com/ml-adnan-bashir/portfolio/upload/master/site/lecture-apps/cs-344) |
| Cloud Computing Security | [site/lecture-apps/cy-752/](site/lecture-apps/cy-752/) | [Upload](https://github.com/ml-adnan-bashir/portfolio/upload/master/site/lecture-apps/cy-752) |
| Other courses | [site/lecture-apps/](site/lecture-apps/) | Choose or create a course folder |
| Research apps | [site/research-apps/](site/research-apps/) | [Upload](https://github.com/ml-adnan-bashir/portfolio/upload/master/site/research-apps) |
| Miscellaneous apps | [site/apps/](site/apps/) | [Upload](https://github.com/ml-adnan-bashir/portfolio/upload/master/site/apps) |
| Papers and diagrams | [site/research/](site/research/) | [Upload PDFs](https://github.com/ml-adnan-bashir/portfolio/upload/master/site/research) |
| Reading Room | [site/handouts/](site/handouts/) | [Choose a category](site/handouts/README.md) |
| Featured PDF on Home | [site/handouts/showcase/](site/handouts/showcase/) | [Upload a PDF](https://github.com/ml-adnan-bashir/portfolio/upload/master/site/handouts/showcase) |

Upload an `.html` or `.htm` file with a descriptive title. Keep supporting images, scripts and styles in the same relative locations. For a new course, create a directory such as `site/lecture-apps/cs-630/` and put the course name on the first line of `course.txt`. The [starter template](site/templates/portfolio-page.html) is available for new pages. Only the most recent Showcase PDF appears on Home.

## Maintenance

The root `index.html` forwards visitors to the site. The Pages build generates old addresses for bookmarks and QR codes. The other root folders hold build configuration, maintenance scripts, tests and documentation. See the [maintenance guide](docs/architecture.md).

Update the [teaching record](.github/ajrak/courses.json) when a semester changes. Put the current term first and keep older terms in reverse chronological order.

Run the regression tests from the repository root.

```sh
python3 -m unittest discover -s tests -v
```

## Display order

The App Store and Reading Room show the latest uploads first. Replacing a file moves it up. Files uploaded together are listed alphabetically. Lecture Apps keeps courses together and puts the course with the most recent upload first. All projects lists apps across courses in a single grid.

Research shows the latest publication year first. Undated PDFs follow the dated papers. Each collection has its own sort menu, saved in the current browser. The header keeps a consistent order.

CyberCraft has a dedicated header link and Home feature. Its original `site/lecture-apps/cybercraft/` URL remains valid and it no longer counts as an App Store listing. The PDF Showcase remains independent.

## Ownership and usage

This is a personal portfolio. Publication of source does not by itself grant a blanket open-source license. Individual projects, third-party assets and dependencies may have their own notices or terms. For security issues, see [SECURITY.md](SECURITY.md).

App Store groups Research Apps, Lecture Apps and Miscellaneous Apps under one tab. The Home search indexes public catalog and document links locally in the browser.
