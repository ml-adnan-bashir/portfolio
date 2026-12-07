# NCCPL daily report

The app starts without embedded prices or historical snapshots. A scheduled GitHub Actions job checks the PSX Data Portal and archives confirmed dated JSON under `site/market-data/reports/`. The browser reads same-origin JSON; it does not open another tab or require collector sign-in. The current view only accepts a report dated today in Asia/Karachi. Earlier reports are available in history. The scheduled job is not an on-demand quote server; GitHub may delay scheduled runs. Data availability depends on the source's publication schedule.

Stock prices use the latest dated KSE-100 end-of-day session and are cross-checked against at least two dated stock series. SBP M2M FX must match the report date. Investor-flow fallback accepts the explicitly dated equity-market-only table of an NCCPL republication and labels its rounded values as equity only, not all-market flows. Missing or unverified fields remain unavailable. The report engine preserves the prior arithmetic, selection, email and Excel/CSV export behavior.

Run tests with `python3 -m unittest discover -s tests -v`. Run a live collection with `python3 scripts/collect_market_report.py site/market-data`. The collector never inserts synthetic data.
