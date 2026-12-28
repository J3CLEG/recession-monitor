# Briefing agent notes

The GitHub Action refreshes the numbers. The scheduled Claude task does three things the Action cannot:

1. **Record manual figures in `data/manual.json`** (only from the publishers' own public pages, never from aggregators such as Investing.com):
   - ISM manufacturing PMI and sub-indexes: ismworld.org, "ISM PMI Reports", manufacturing (first business day of the month)
   - ISM services PMI and sub-indexes: same site, services (third business day)
   - BLS birth-death table: https://www.bls.gov/web/empsit/cesbd.htm
   - `jobs_report.month`, `released`, `next`
2. **Verify** the latest payroll change and unemployment rate in `data/data.json` against https://www.bls.gov/news.release/empsit.nr0.htm. On a mismatch, stop and report it.
3. **Rewrite `src/briefing.json`** after each jobs report. Keys: `as_of`, `jobs_month` (YYYY-MM of the jobs report covered), `headline` (about 12 words), `paragraphs` (2-3), `macro`, `micro`, `watch` (3-4 items with dates), `insight`.

Writing rules for the briefing: published numbers only, each one traceable to `data/data.json` or a cited release. Short sentences, active voice, no em-dash asides, no lists of three for rhythm. Say what the board reads and what changed. State one thing that argues against the main read. The `insight` is one structural point most coverage skips.

Then rebuild and push: `python3 -I src/pipeline.py raw data --fetch && python3 -I src/build.py`, commit, `git push origin HEAD:main`.
