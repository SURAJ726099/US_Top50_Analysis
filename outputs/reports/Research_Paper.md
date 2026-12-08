# United States Top 50 Playlist Performance and Song Popularity Trend Analysis
**Research paper - Atlantic Recording Corporation | Data Analyst Internship Project, Unified Mentor Private Limited**

## Abstract
This paper analyses 555 daily snapshots of the United States Top 50 playlist (18-05-2024 to 27-11-2025), covering 947 songs by 242 primary artists.
The study is descriptive: it examines ranking stability, song longevity, artist dominance, popularity and the role of content attributes. The chart is stable at the top and churns at the bottom;
chart life is highly skewed (median 7 days, maximum 536); the top 5 artists hold 26.7% of all chart slots; popularity is only weakly related to rank
(Spearman rho = -0.26); and explicit status, duration, album type and album size explain only small differences in chart success.

## 1. Introduction
Playlist rankings change daily and influence streams and revenue. Artist visibility depends on persistence on the chart and not only on peak rank. This project answers the questions in the official
problem statement: how stable is the ranking, how long do songs stay relevant, which artists dominate, and how do duration, explicit content and album type relate to popularity.
The project covers **historical analytics only**; it contains no prediction or recommendation model.

## 2. Data and Methodology
### 2.1 Data
The raw file has 27,800 rows and 10 columns (date, position, song, artist, popularity, duration_ms, album_type, total_tracks, is_explicit, album_cover_url). There are no missing values and all ranks are within 1-50.

### 2.2 Validation findings and cleaning decisions (original file preserved)
| Finding | Treatment |
|---|---|
| The chart of 01-03-2025 was recorded twice (100 rows) | First 50 rows kept; the other 50 saved to a flagged file (not deleted) |
| 189 rows with popularity = 0 | Treated as missing in `popularity_clean` (raw column preserved) |
| Inconsistent artist names (e.g. Charli xcx / Charli XCX, Kali / Kaliii) | `artist_std` created; `primary_artist` = first credited name |
| 4 calendar dates have no snapshot (14-03-2025, 25-03-2025, 11-07-2025, 13-08-2025) | Documented, not filled |
| `compilation` album type (42 rows, 9 songs) not in the problem statement | Kept as a separate category, not interpreted |

After cleaning: 27,750 rows, 555 snapshots x 50 positions. A song is identified by *song title + primary artist* (947 songs).

### 2.3 Derived metrics
Days on Chart (distinct snapshots), Average Rank, Best Rank, Rank Volatility Index (standard deviation of rank), Popularity Trend Score (7-day rolling mean of popularity per song) and Duration in minutes.
Artist Dominance Index = the artist's share (%) of all chart slots. Explicit Content Share = % of chart slots (and of songs) flagged explicit.

### 2.4 Methods
Descriptive statistics, Spearman rank correlation, and Mann-Whitney U tests for group comparisons (non-parametric because the data are skewed). Two lenses are used for attributes:
*row level* (every song-day counts) and *song level* (each song counted once). Correlations use repeated observations of the same songs, so p-values are indicative only; all results are associations, not causes.

## 3. Results
### 3.1 Playlist ranking behaviour
* **Turnover:** on a typical day 4% of the chart is new versus the previous snapshot (mean 7.0%). The largest reset was 28-12-2024 (98%), followed by 21-04-2025 (64%) and 29-07-2024 (60%). *(Chart: outputs/charts/01)*
* **Movement:** 31.8% of song-days show no rank change, 66.5% move by at most 2 places and 6.0% by 10 or more. The top of the chart is the most stable. *(Chart 02)*
* **Entry vs exit:** 1,935 entries and 1,935 exits; 54% of entries are re-entries. Songs enter at an average position of 35.4 and leave from 41.7. *(Chart 03)*
* **Fast risers / slow decliners:** the largest 7-day jump was Cruel Summer (Taylor Swift) (rank 49 to 4). Christmas songs rose sharply in late November 2024. Slow decliners slide at most 0.83 positions per week after their peak. *(Chart 04)*

### 3.2 Song-level performance
* Median chart life **7 days**; 54% of songs stay a week or less; 77 songs stay 100+ days; 6 stay a year or more. *(Chart 05)*
* Longest presence: **Something in the Orange (Zach Bryan)** with 536 of 555 snapshots. *(Chart 06)*
* Peak rank and longevity: Spearman rho = -0.59 (p < 0.001); median stay 100 days for songs that reached #1 vs 3 days for songs peaking at 21-50. *(Chart 08)*

### 3.3 Artist performance
* **Taylor Swift** has the most unique songs (96) and the largest dominance index (7.3%). The top 5 artists hold 26.7% and the top 10 hold 39.9% of chart slots. *(Charts 09-10)*
* 141 of 242 artists charted with a single song.
* Dominance varies strongly by month (see chart 10).

### 3.4 Popularity analytics
* Mean popularity 88.3; first 30 snapshots 89.5 vs last 30 86.1. *(Chart 11)*
* Popularity vs rank: Spearman rho = -0.26 (p < 0.001) - a weak relationship. *(Chart 12)*
* Median popularity: Top 10 = 93, Top 20 = 91, Top 50 = 89. *(Chart 13)*
* Popularity stability vs rank volatility: rho = 0.25 (p < 0.001, n = 469). *(Chart 14)*

### 3.5 Content attributes
* **Explicit:** 47.9% of slots and 52.5% of songs. On an average day the ranks are almost equal (25.4 vs 25.6). Per song, explicit songs have a better average rank (28.9 vs 31.5, p < 0.001); days on chart do not differ significantly (p = 0.152). *(Chart 15)*
* **Single vs album:** singles stay longer (median 13 vs 6 days, p < 0.001) and on an average day rank higher (24.0 vs 26.1) with higher popularity (90.5 vs 87.4). At song level the average rank shows the opposite direction (32.3 vs 29.5) because short-lived songs get equal weight; both views are reported. *(Chart 16)*
* **Duration:** median 3.4 minutes; no relationship with popularity (rho = -0.02, p = 0.474); very weak association with average rank (rho = -0.15). *(Chart 17)*
* **Album size:** larger albums go with lower average popularity (rho = -0.21) and fewer days on chart (rho = -0.16); single-track releases have the longest median stay (17 days). *(Chart 18)*

### 3.6 KPI summary
| KPI | Value |
|---|---|
| Days on Chart (mean / median / max per song) | 29.3 / 7 / 536 |
| Average Rank (median of songs' average rank) | 29.9 |
| Rank Volatility Index (median, songs with 7+ days) | 10.1 |
| Popularity Score (overall mean) | 88.3 |
| Artist Dominance Index (top artist / top 5 / top 10) | 7.3% / 26.7% / 39.9% |
| Explicit Content Share (slots / songs) | 47.9% / 52.5% |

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
