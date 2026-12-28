# Recession Monitor

A phone-sized web app that tracks whether the U.S. economy is heading toward recession, with a deep look at unemployment and the people who have stopped looking for work. J3C personal research tool. Not investment advice.

**Open it:** https://j3cleg.github.io/recession-monitor (in Safari: Share, then Add to Home Screen).

## What's in it

| Tab | What it shows |
|---|---|
| Board | The written briefing, a 41-lamp signal board scored against fixed rules, and the board's history back to 2006 |
| Cycle | Leading, coincident, lagging and stress indicators, each with year-over-year and quarter-to-date comparisons |
| Jobs | U-1 through U-6, payrolls, reasons for unemployment, duration, demographics, industries, JOLTS, pay and hours |
| Not looking | People outside the labor force who want a job, discouraged workers, monthly flows between working, unemployed and out |
| Data check | Payroll revisions (first print vs. now), household vs. payroll survey gap, the birth-death model, known data gaps |
| States | The Sahm rule applied to every state, plus North Carolina, Charlotte and Mecklenburg County |

## How it updates

- **Numbers:** the `Rebuild site` GitHub Action runs every Thursday after jobless claims and around each monthly jobs report. No key needed.
- **Briefing:** a scheduled Claude task rewrites `src/briefing.json` after each jobs report and records the ISM headline figures and the BLS birth-death table in `data/manual.json`.

## Files

- `src/catalog.py`: every series, its source and how to compare it
- `src/pipeline.py`: fetches the series, computes comparisons, derived measures, the state map, revisions and the signal board; writes `data/data.json`
- `src/app_template.html`: the app
- `src/build.py`: embeds the data and briefing into `index.html`
- `data/manual.json`: figures recorded by hand from public releases (ISM, BLS birth-death)

Rebuild by hand: `python3 -I src/pipeline.py raw data --fetch && python3 -I src/build.py`

## Sources

U.S. Bureau of Labor Statistics (household, payroll, JOLTS and local-area surveys), Department of Labor (weekly claims), Bureau of Economic Analysis, Census Bureau, Federal Reserve Board, the Chicago, Philadelphia, New York, Dallas, Kansas City and Atlanta Feds, University of Michigan, and the Institute for Supply Management's public monthly releases. Series are pulled through FRED and ALFRED (St. Louis Fed). Signal thresholds are judgment calls, documented in `src/pipeline.py` and shown in the app next to each signal.
