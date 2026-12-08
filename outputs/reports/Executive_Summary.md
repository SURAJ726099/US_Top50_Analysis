# Executive Summary
**United States Top 50 Playlist Performance and Song Popularity Trends - Atlantic Recording Corporation**

**Scope:** 555 daily Top 50 snapshots (18-05-2024 to 27-11-2025); 947 songs; 242 artists. Historical analysis only (no forecasting).

## Headline findings
1. **Most songs are short-lived; a few last very long.** Median chart life is 7 days; 77 songs stay 100+ days; the longest (Something in the Orange (Zach Bryan)) appeared on 536 of 555 days.
2. **The chart is stable at the top, volatile at the bottom.** 66% of daily rank moves are 2 places or fewer. Songs typically enter around position 35 and leave from around position 42.
3. **A high peak goes with a long stay.** Songs that reached #1 had a median of 100 days on chart versus 3 days for songs peaking at 21-50.
4. **Artist presence is concentrated.** The top 5 artists hold 26.7% of all chart slots (Taylor Swift: 7.3%). 141 of 242 artists charted with one song only.
5. **Popularity and rank are only weakly linked** (rho = -0.26); a popular song is not automatically a top-ranked one.
6. **Song attributes matter little.** Explicit content is 48% of slots; song duration is unrelated to popularity. Singles stay longer than album tracks (median 13 vs 6 days).

## KPIs
| KPI | Value |
|---|---|
| Days on Chart (median / max) | 7 / 536 |
| Rank Volatility Index (median, 7+ day songs) | 10.1 positions |
| Popularity Score (mean) | 88.3 |
| Artist Dominance Index (top artist / top 5) | 7.3% / 26.7% |
| Explicit Content Share | 47.9% of slots |

## What this means for decision makers
* Judge success by **persistence and stability**, not only peak rank.
* Early entry into the Top 10 is associated with a longer stay on the chart.
* Single releases show longer chart life in this data (association, not proof of cause).
* Holiday catalogue songs can rise quickly (observed in one season only).
* Use the **Streamlit dashboard** for live exploration by date, artist, song, rank range and album type.

## Caveats
One playlist, one country; 4 dates missing and 1 date duplicated in the source (handled and documented); popularity scores of 0 treated as missing; results are associations, not causes.
