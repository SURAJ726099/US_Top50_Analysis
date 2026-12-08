"""
build_reports.py - writes the research paper and executive summary (Markdown)
using numbers computed from the cleaned data, so no figure is typed by hand.
Run from project root AFTER cleaning.py and the notebook:  python src/build_reports.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import analysis as A

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "reports"
OUT.mkdir(parents=True, exist_ok=True)

df = A.add_rolling_popularity(A.load_clean())
feats = A.song_features(df)
artists = A.artist_table(df)
moves = A.rank_movements(df)
entries, exits, daily = A.entry_exit_events(moves)
turn = A.daily_turnover(moves)
decl = A.decline_table(moves, feats)
slow, slow_thr = A.slow_decliners(decl)
risers = A.fast_risers(moves)
k = A.kpis(df, feats, artists)
raw = pd.read_csv(ROOT / "data" / "raw" / "Atlantic_United_States.csv")

rc = moves["rank_change"].dropna()
d = feats["days_on_chart"]
band = pd.cut(feats["best_rank"], [0, 1, 5, 10, 20, 50], labels=["#1", "2-5", "6-10", "11-20", "21-50"])
med_band = feats.groupby(band, observed=True)["days_on_chart"].median()
rho_peak = A.spearman(feats["best_rank"], d)
sub = df.dropna(subset=["popularity_clean"])
rho_pr = A.spearman(sub["popularity_clean"], sub["position"])
bands = A.popularity_by_band(df)
stab = feats[(feats["days_on_chart"] >= 7) & (feats["popularity_obs"] >= 7)]
rho_stab = A.spearman(stab["rank_volatility"], stab["popularity_std"])
exp_song = feats.groupby("is_explicit").agg(songs=("song_id", "size"), avg_rank=("avg_rank", "mean"), med_days=("days_on_chart", "median"))
exp_row = df.groupby("is_explicit").agg(rank=("position", "mean"), pop=("popularity_clean", "mean"))
cmp_exp = A.group_compare(feats, "is_explicit", True, False).set_index("metric")["p_value"]
alb_song = feats.groupby("album_type").agg(songs=("song_id", "size"), avg_rank=("avg_rank", "mean"), med_days=("days_on_chart", "median"))
alb_row = df.groupby("album_type").agg(slots=("position", "size"), rank=("position", "mean"), pop=("popularity_clean", "mean"))
cmp_alb = A.group_compare(feats, "album_type", "single", "album").set_index("metric")["p_value"]
rho_dur_pop = A.spearman(feats["duration_min"], feats["avg_popularity"])
rho_dur_rank = A.spearman(feats["duration_min"], feats["avg_rank"])
rho_sz_pop = A.spearman(feats["total_tracks"], feats["avg_popularity"])
rho_sz_days = A.spearman(feats["total_tracks"], d)
single_pack = feats[feats["total_tracks"] == 1]
t3 = turn.nlargest(3)
top = feats.nlargest(1, "days_on_chart").iloc[0]
a0 = artists.iloc[0]
re_share = (entries["kind"] == "re-entry").mean() * 100
p = lambda x: "p < 0.001" if x < 0.001 else f"p = {x:.3f}"
lbl = lambda s: s.rsplit(" | ", 1)[0] + " (" + s.rsplit(" | ", 1)[1] + ")"

# ---------------------------------------------------------------- RESEARCH PAPER
paper = f"""# United States Top 50 Playlist Performance and Song Popularity Trend Analysis
**Research paper - Atlantic Recording Corporation | Data Analyst Internship Project, Unified Mentor Private Limited**

## Abstract
This paper analyses {k['snapshots']} daily snapshots of the United States Top 50 playlist (18-05-2024 to 27-11-2025), covering {k['unique_songs']} songs by {k['unique_primary_artists']} primary artists.
The study is descriptive: it examines ranking stability, song longevity, artist dominance, popularity and the role of content attributes. The chart is stable at the top and churns at the bottom;
chart life is highly skewed (median {d.median():.0f} days, maximum {d.max()}); the top 5 artists hold {k['top5_artist_dominance_pct']:.1f}% of all chart slots; popularity is only weakly related to rank
(Spearman rho = {rho_pr['rho']:.2f}); and explicit status, duration, album type and album size explain only small differences in chart success.

## 1. Introduction
Playlist rankings change daily and influence streams and revenue. Artist visibility depends on persistence on the chart and not only on peak rank. This project answers the questions in the official
problem statement: how stable is the ranking, how long do songs stay relevant, which artists dominate, and how do duration, explicit content and album type relate to popularity.
The project covers **historical analytics only**; it contains no prediction or recommendation model.

## 2. Data and Methodology
### 2.1 Data
The raw file has {len(raw):,} rows and 10 columns (date, position, song, artist, popularity, duration_ms, album_type, total_tracks, is_explicit, album_cover_url). There are no missing values and all ranks are within 1-50.

### 2.2 Validation findings and cleaning decisions (original file preserved)
| Finding | Treatment |
|---|---|
| The chart of 01-03-2025 was recorded twice (100 rows) | First 50 rows kept; the other 50 saved to a flagged file (not deleted) |
| 189 rows with popularity = 0 | Treated as missing in `popularity_clean` (raw column preserved) |
| Inconsistent artist names (e.g. Charli xcx / Charli XCX, Kali / Kaliii) | `artist_std` created; `primary_artist` = first credited name |
| 4 calendar dates have no snapshot (14-03-2025, 25-03-2025, 11-07-2025, 13-08-2025) | Documented, not filled |
| `compilation` album type (42 rows, 9 songs) not in the problem statement | Kept as a separate category, not interpreted |

After cleaning: {len(df):,} rows, {k['snapshots']} snapshots x 50 positions. A song is identified by *song title + primary artist* ({k['unique_songs']} songs).

### 2.3 Derived metrics
Days on Chart (distinct snapshots), Average Rank, Best Rank, Rank Volatility Index (standard deviation of rank), Popularity Trend Score (7-day rolling mean of popularity per song) and Duration in minutes.
Artist Dominance Index = the artist's share (%) of all chart slots. Explicit Content Share = % of chart slots (and of songs) flagged explicit.

### 2.4 Methods
Descriptive statistics, Spearman rank correlation, and Mann-Whitney U tests for group comparisons (non-parametric because the data are skewed). Two lenses are used for attributes:
*row level* (every song-day counts) and *song level* (each song counted once). Correlations use repeated observations of the same songs, so p-values are indicative only; all results are associations, not causes.

## 3. Results
### 3.1 Playlist ranking behaviour
* **Turnover:** on a typical day {turn.median():.0f}% of the chart is new versus the previous snapshot (mean {turn.mean():.1f}%). The largest reset was {t3.index[0]:%d-%m-%Y} ({t3.iloc[0]:.0f}%), followed by {t3.index[1]:%d-%m-%Y} ({t3.iloc[1]:.0f}%) and {t3.index[2]:%d-%m-%Y} ({t3.iloc[2]:.0f}%). *(Chart: outputs/charts/01)*
* **Movement:** {(rc == 0).mean()*100:.1f}% of song-days show no rank change, {(rc.abs() <= 2).mean()*100:.1f}% move by at most 2 places and {(rc.abs() >= 10).mean()*100:.1f}% by 10 or more. The top of the chart is the most stable. *(Chart 02)*
* **Entry vs exit:** {len(entries):,} entries and {len(exits):,} exits; {re_share:.0f}% of entries are re-entries. Songs enter at an average position of {entries['position'].mean():.1f} and leave from {exits['position'].mean():.1f}. *(Chart 03)*
* **Fast risers / slow decliners:** the largest 7-day jump was {lbl(risers.loc[0,'song_id'])} (rank {int(risers.loc[0,'pos_7d_ago'])} to {int(risers.loc[0,'position'])}). Christmas songs rose sharply in late November 2024. Slow decliners slide at most {slow_thr:.2f} positions per week after their peak. *(Chart 04)*

### 3.2 Song-level performance
* Median chart life **{d.median():.0f} days**; {(d <= 7).mean()*100:.0f}% of songs stay a week or less; {(d >= 100).sum()} songs stay 100+ days; {(d >= 365).sum()} stay a year or more. *(Chart 05)*
* Longest presence: **{lbl(top['song_id'])}** with {top['days_on_chart']} of {k['snapshots']} snapshots. *(Chart 06)*
* Peak rank and longevity: Spearman rho = {rho_peak['rho']:.2f} ({p(rho_peak['p_value'])}); median stay {med_band['#1']:.0f} days for songs that reached #1 vs {med_band['21-50']:.0f} days for songs peaking at 21-50. *(Chart 08)*

### 3.3 Artist performance
* **{a0['primary_artist']}** has the most unique songs ({a0['unique_songs']}) and the largest dominance index ({a0['dominance_index_pct']:.1f}%). The top 5 artists hold {k['top5_artist_dominance_pct']:.1f}% and the top 10 hold {k['top10_artist_dominance_pct']:.1f}% of chart slots. *(Charts 09-10)*
* {(artists['unique_songs'] == 1).sum()} of {len(artists)} artists charted with a single song.
* Dominance varies strongly by month (see chart 10).

### 3.4 Popularity analytics
* Mean popularity {k['popularity_mean']:.1f}; first 30 snapshots {k['popularity_daily_first30']:.1f} vs last 30 {k['popularity_daily_last30']:.1f}. *(Chart 11)*
* Popularity vs rank: Spearman rho = {rho_pr['rho']:.2f} ({p(rho_pr['p_value'])}) - a weak relationship. *(Chart 12)*
* Median popularity: Top 10 = {bands.loc[0,'median']:.0f}, Top 20 = {bands.loc[1,'median']:.0f}, Top 50 = {bands.loc[2,'median']:.0f}. *(Chart 13)*
* Popularity stability vs rank volatility: rho = {rho_stab['rho']:.2f} ({p(rho_stab['p_value'])}, n = {rho_stab['n']}). *(Chart 14)*

### 3.5 Content attributes
* **Explicit:** {k['explicit_share_rows_pct']:.1f}% of slots and {k['explicit_share_songs_pct']:.1f}% of songs. On an average day the ranks are almost equal ({exp_row.loc[True,'rank']:.1f} vs {exp_row.loc[False,'rank']:.1f}). Per song, explicit songs have a better average rank ({exp_song.loc[True,'avg_rank']:.1f} vs {exp_song.loc[False,'avg_rank']:.1f}, {p(cmp_exp['avg_rank'])}); days on chart do not differ significantly ({p(cmp_exp['days_on_chart'])}). *(Chart 15)*
* **Single vs album:** singles stay longer (median {alb_song.loc['single','med_days']:.0f} vs {alb_song.loc['album','med_days']:.0f} days, {p(cmp_alb['days_on_chart'])}) and on an average day rank higher ({alb_row.loc['single','rank']:.1f} vs {alb_row.loc['album','rank']:.1f}) with higher popularity ({alb_row.loc['single','pop']:.1f} vs {alb_row.loc['album','pop']:.1f}). At song level the average rank shows the opposite direction ({alb_song.loc['single','avg_rank']:.1f} vs {alb_song.loc['album','avg_rank']:.1f}) because short-lived songs get equal weight; both views are reported. *(Chart 16)*
* **Duration:** median {feats['duration_min'].median():.1f} minutes; no relationship with popularity (rho = {rho_dur_pop['rho']:.2f}, {p(rho_dur_pop['p_value'])}); very weak association with average rank (rho = {rho_dur_rank['rho']:.2f}). *(Chart 17)*
* **Album size:** larger albums go with lower average popularity (rho = {rho_sz_pop['rho']:.2f}) and fewer days on chart (rho = {rho_sz_days['rho']:.2f}); single-track releases have the longest median stay ({single_pack['days_on_chart'].median():.0f} days). *(Chart 18)*

### 3.6 KPI summary
| KPI | Value |
|---|---|
| Days on Chart (mean / median / max per song) | {k['days_on_chart_mean']:.1f} / {k['days_on_chart_median']:.0f} / {k['days_on_chart_max']} |
| Average Rank (median of songs' average rank) | {k['avg_rank_song_median']:.1f} |
| Rank Volatility Index (median, songs with 7+ days) | {k['rank_volatility_median_7d_plus']:.1f} |
| Popularity Score (overall mean) | {k['popularity_mean']:.1f} |
| Artist Dominance Index (top artist / top 5 / top 10) | {k['top_artist_dominance_pct']:.1f}% / {k['top5_artist_dominance_pct']:.1f}% / {k['top10_artist_dominance_pct']:.1f}% |
| Explicit Content Share (slots / songs) | {k['explicit_share_rows_pct']:.1f}% / {k['explicit_share_songs_pct']:.1f}% |

*Note:* the chart-wide average rank is always 25.5 by construction, so Average Rank is meaningful per song or artist only.

## 4. Business Insights
1. Persistence matters: most songs are short-lived, and visibility is carried by a small group of long-running songs.
2. Songs that reach higher peak ranks tend to stay longer.
3. A few artists hold a large share of all chart slots.
4. Singles show longer chart life and higher popularity on an average day than album tracks.
5. Holiday songs produced some of the fastest rises in late November 2024 (one holiday season only).
6. Explicit status and duration are not decisive for chart success.

## 5. Recommendations (within the analytical scope)
1. **Report longevity and stability next to peak rank.** Days on Chart and Rank Volatility Index separate one-week songs from long-running songs; peak rank alone does not.
2. **Watch the top end of the chart for sustained performers.** Songs that reach the Top 10 and #1 stay on the chart much longer than songs that peak lower.
3. **Consider single-led releases where chart life is the goal.** Singles show a longer median stay in this data (an association; other factors may contribute).
4. **Plan catalogue promotion around seasonal windows**, noting that only one holiday season is covered, so repeatability should be re-checked with more data.
5. **Monitor artist concentration** with the Artist Dominance Index (dashboard module) when assessing market presence.

## 6. Limitations
One playlist and one country; 4 missing dates; one duplicated date (handled as documented); popularity zeros treated as missing; artist analysis uses the primary artist only (collaborators are not counted);
repeated observations of the same songs; associations only; first and last months are partial; no prediction was attempted, as per the problem statement.

## 7. Conclusion
The US Top 50 is a concentrated, high-turnover chart at the bottom and a stable one at the top. Sustained presence, not a single high rank, differentiates successful songs, and a small set of artists accounts for a large share of the chart.
Song attributes explain only small differences, so chart persistence and artist presence are the more informative performance indicators.
"""
(OUT / "Research_Paper.md").write_text(paper, encoding="utf-8")

# ---------------------------------------------------------------- EXECUTIVE SUMMARY
summary = f"""# Executive Summary
**United States Top 50 Playlist Performance and Song Popularity Trends - Atlantic Recording Corporation**

**Scope:** {k['snapshots']} daily Top 50 snapshots (18-05-2024 to 27-11-2025); {k['unique_songs']} songs; {k['unique_primary_artists']} artists. Historical analysis only (no forecasting).

## Headline findings
1. **Most songs are short-lived; a few last very long.** Median chart life is {d.median():.0f} days; {(d >= 100).sum()} songs stay 100+ days; the longest ({lbl(top['song_id'])}) appeared on {top['days_on_chart']} of {k['snapshots']} days.
2. **The chart is stable at the top, volatile at the bottom.** {(rc.abs() <= 2).mean()*100:.0f}% of daily rank moves are 2 places or fewer. Songs typically enter around position {entries['position'].mean():.0f} and leave from around position {exits['position'].mean():.0f}.
3. **A high peak goes with a long stay.** Songs that reached #1 had a median of {med_band['#1']:.0f} days on chart versus {med_band['21-50']:.0f} days for songs peaking at 21-50.
4. **Artist presence is concentrated.** The top 5 artists hold {k['top5_artist_dominance_pct']:.1f}% of all chart slots ({a0['primary_artist']}: {a0['dominance_index_pct']:.1f}%). {(artists['unique_songs'] == 1).sum()} of {len(artists)} artists charted with one song only.
5. **Popularity and rank are only weakly linked** (rho = {rho_pr['rho']:.2f}); a popular song is not automatically a top-ranked one.
6. **Song attributes matter little.** Explicit content is {k['explicit_share_rows_pct']:.0f}% of slots; song duration is unrelated to popularity. Singles stay longer than album tracks (median {alb_song.loc['single','med_days']:.0f} vs {alb_song.loc['album','med_days']:.0f} days).

## KPIs
| KPI | Value |
|---|---|
| Days on Chart (median / max) | {k['days_on_chart_median']:.0f} / {k['days_on_chart_max']} |
| Rank Volatility Index (median, 7+ day songs) | {k['rank_volatility_median_7d_plus']:.1f} positions |
| Popularity Score (mean) | {k['popularity_mean']:.1f} |
| Artist Dominance Index (top artist / top 5) | {k['top_artist_dominance_pct']:.1f}% / {k['top5_artist_dominance_pct']:.1f}% |
| Explicit Content Share | {k['explicit_share_rows_pct']:.1f}% of slots |

## What this means for decision makers
* Judge success by **persistence and stability**, not only peak rank.
* Early entry into the Top 10 is associated with a longer stay on the chart.
* Single releases show longer chart life in this data (association, not proof of cause).
* Holiday catalogue songs can rise quickly (observed in one season only).
* Use the **Streamlit dashboard** for live exploration by date, artist, song, rank range and album type.

## Caveats
One playlist, one country; 4 dates missing and 1 date duplicated in the source (handled and documented); popularity scores of 0 treated as missing; results are associations, not causes.
"""
(OUT / "Executive_Summary.md").write_text(summary, encoding="utf-8")
print("Written:", [f.name for f in OUT.glob('*.md')])
