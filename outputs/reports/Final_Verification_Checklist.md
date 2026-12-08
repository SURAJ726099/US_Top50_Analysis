# Final Verification Checklist (what was actually tested)

| Check | Result | How it was verified |
|---|---|---|
| Raw dataset preserved | PASS | MD5 of data/raw file equals the uploaded file |
| Row accounting | PASS | 27,800 raw = 27,750 cleaned + 50 flagged |
| Every date has 50 rows, ranks 1-50 once, no duplicate (date, song_id) | PASS | assertions in src/cleaning.py |
| Pipeline runs from scratch | PASS | Fresh copy with data/processed and outputs emptied: cleaning.py -> notebook (nbconvert --execute) -> build_reports.py |
| Notebook runs first to last cell | PASS | 62 cells, 0 error outputs, 18 charts saved |
| Key numbers independently reproduced | PASS | 14 figures recomputed with plain pandas/scipy (no project code) and matched the reports/KPI files |
| Relative paths only | PASS | grep found no machine-specific paths |
| Dependencies documented | PASS | requirements.txt (packages used were installed and run) |
| Dashboard: 5 modules and 4 filters load without exception | PASS | Streamlit AppTest with filter combinations (rank range, album type, artist, song, date range, empty result) |
| Problem statement coverage | PASS (see below) | Mapped in Phase 2 checklist |

## Not tested / limits
* The dashboard was tested headlessly (no exceptions, correct metric values); it was not viewed in a real browser by the author.
* Reports are Markdown. They were not converted to Word/PDF.
* Definitions chosen by the analyst (approved in Phase 2): 7-day rolling window, fast riser / slow decliner rules, Artist Dominance Index = share of chart slots.
