# Primary sources

Maine First cites documents, not other outlets' takes. BrowserBowser recipes
in `recipes/` pull the primary record; `scripts/fetch_sources.py` aggregates
them into `latest.json`. A blocked source is recorded as blocked — no bypass.

| Recipe | Source | What |
|---|---|---|
| maine-legislature | legislature.maine.gov | News/notices (bills search + hearing schedule are forms: /bills/, /bills/phwkSched_ps.asp) |
| maine-governor | maine.gov/governor/mills/news | Governor press releases |
| maine-puc | maine.gov/mpuc | PUC landing/docket doors |
| maine-dafs-budget | maine.gov/budget | DAFS Bureau of Budget documents |
| bucksport-minutes | bucksportmaine.gov | Town Council agendas & minutes |

Run on the station: `python3 scripts/fetch_sources.py`
