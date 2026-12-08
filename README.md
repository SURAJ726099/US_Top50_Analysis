# United States Top 50 Playlist Performance and Song Popularity Trend Analysis

Data Analyst Internship project - Unified Mentor Private Limited. Client context: Atlantic Recording Corporation.
Historical playlist analytics only (no prediction / recommendation), following the official problem statement.

## Project structure
```
US_Top50_Analysis/
├── data/
│   ├── raw/Atlantic_United_States.csv          # original dataset (never modified)
│   └── processed/                              # created by src/cleaning.py
│       ├── cleaned_dataset.csv
│       ├── flagged_rows_01-03-2025_second_snapshot.csv
│       └── missing_dates.csv
├── notebooks/Project_Analysis.ipynb            # full analysis, 18 charts, findings
├── src/
│   ├── cleaning.py                             # documented cleaning pipeline
│   ├── analysis.py                             # reusable analysis functions
│   └── build_reports.py                        # writes the two reports from computed numbers
├── outputs/
│   ├── charts/                                 # 18 PNG charts (created by the notebook)
│   └── reports/                                # Research_Paper.md, Executive_Summary.md, cleaning_log.txt, KPI/song/artist CSVs
├── streamlit_app.py                            # interactive dashboard
├── requirements.txt
└── README.md
```

## How to run (VS Code or terminal, from the project root)
```bash
pip install -r requirements.txt

python src/cleaning.py                 # 1. raw -> data/processed (+ cleaning log)
jupyter nbconvert --to notebook --execute --inplace notebooks/Project_Analysis.ipynb   # 2. or open the notebook in VS Code and "Run All"
python src/build_reports.py            # 3. research paper + executive summary
streamlit run streamlit_app.py         # 4. dashboard
```
The notebook finds the project root itself, so all paths are relative. In VS Code select a Python kernel that has the packages from `requirements.txt`.

## Cleaning decisions (original file is preserved)
| Issue | Treatment |
|---|---|
| 01-03-2025 recorded twice (100 rows) | First 50 rows kept; other 50 saved to the flagged file |
| 189 rows with popularity = 0 | `popularity_clean` = NaN for these (raw column kept) |
| Artist name inconsistencies | `artist_std`; `primary_artist` = first credited name (Earth, Wind & Fire protected) |
| 4 missing calendar dates | Documented in `missing_dates.csv`, not filled |
| `compilation` album type (42 rows) | Kept as a separate category |

## Definitions
* **Song** = song title + primary artist. **Days on Chart** = distinct snapshots. **Rank Volatility Index** = std of rank (songs with 7+ days used for comparisons).
* **Popularity Trend Score** = 7-day rolling mean of `popularity_clean`. **Artist Dominance Index** = artist's % share of all chart slots.
* **Rank change** = previous rank - current rank (positive = moved up). **Fast riser** = largest 7-day rank gain. **Slow decliner** = gentlest 25% of post-peak declines (songs with 28+ chart days), ranked by how long they stayed after peaking.
* Lower average rank is better (rank 1 = best).

## Dashboard modules and filters
Modules: playlist timeline explorer, song ranking trend charts, artist dominance leaderboard, popularity vs rank, explicit vs non-explicit panels.
Filters: date range, artist, song, rank range, album type.

## Limitations
One playlist / one country; associations are not causes; repeated observations of the same songs; first and last months are partial.
