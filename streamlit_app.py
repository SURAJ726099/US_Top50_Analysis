"""
Streamlit dashboard - United States Top 50 Playlist Performance & Song Popularity Trend Analysis

Run from the project root:
    streamlit run streamlit_app.py

Modules (from the problem statement):
  1. Playlist timeline explorer      4. Popularity vs rank scatter plots
  2. Song ranking trend charts       5. Explicit vs non-explicit performance panels
  3. Artist dominance leaderboard
Filters: date range, artist & song, rank range slider, album type toggle.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
import analysis as A  # noqa: E402

st.set_page_config(page_title="US Top 50 Playlist Analytics", layout="wide")


@st.cache_data(show_spinner="Loading cleaned dataset...")
def load_data() -> pd.DataFrame:
    return A.load_clean()


def label(song_id: str, n: int = 45) -> str:
    song, artist = song_id.rsplit(" | ", 1)
    s = f"{song} - {artist}"
    return s if len(s) <= n else s[: n - 1] + "…"


df_all = load_data()

# --------------------------------------------------------------------------- #
# Sidebar filters
# --------------------------------------------------------------------------- #
st.sidebar.header("Filters")
dmin, dmax = df_all["date"].min().date(), df_all["date"].max().date()
dr = st.sidebar.date_input("Date range", value=(dmin, dmax), min_value=dmin, max_value=dmax)
if isinstance(dr, (tuple, list)) and len(dr) == 2:
    d_from, d_to = dr
else:                                   # user has picked only the first date so far
    d_from, d_to = dmin, dmax

rank_lo, rank_hi = st.sidebar.slider("Rank range", 1, 50, (1, 50))

album_opts = sorted(df_all["album_type"].unique())
album_sel = st.sidebar.multiselect("Album type (toggle)", album_opts, default=album_opts)

artist_order = df_all["primary_artist"].value_counts().index.tolist()
artist_sel = st.sidebar.multiselect("Artist (primary artist)", artist_order,
                                    placeholder="All artists")
song_pool = df_all if not artist_sel else df_all[df_all["primary_artist"].isin(artist_sel)]
song_order = song_pool["song_id"].value_counts().index.tolist()
song_sel = st.sidebar.multiselect("Song", song_order, format_func=label, placeholder="All songs")

st.sidebar.caption("Cleaned data: 555 daily snapshots, 18-05-2024 to 27-11-2025. "
                   "Popularity scores of 0 are treated as missing.")

mask = (df_all["date"].dt.date >= d_from) & (df_all["date"].dt.date <= d_to) \
       & df_all["position"].between(rank_lo, rank_hi) & df_all["album_type"].isin(album_sel)
if artist_sel:
    mask &= df_all["primary_artist"].isin(artist_sel)
if song_sel:
    mask &= df_all["song_id"].isin(song_sel)
df = df_all[mask].copy()

# --------------------------------------------------------------------------- #
# Header + KPIs
# --------------------------------------------------------------------------- #
st.title("United States Top 50 Playlist Performance & Song Popularity Trends")
st.caption("Historical playlist analytics for Atlantic Recording Corporation (descriptive analysis only).")

if df.empty:
    st.warning("No rows match the current filters. Please widen the filters.")
    st.stop()

feats = A.song_features(df)
art = A.artist_table(df)
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Chart rows", f"{len(df):,}")
c2.metric("Unique songs", f"{feats.shape[0]:,}")
c3.metric("Unique artists", f"{art.shape[0]:,}")
c4.metric("Avg rank (lower = better)", f"{df['position'].mean():.1f}")
c5.metric("Avg popularity", f"{df['popularity_clean'].mean():.1f}" if df["popularity_clean"].notna().any() else "n/a")
c6.metric("Explicit share", f"{100 * df['is_explicit'].mean():.1f}%")

tabs = st.tabs(["Playlist timeline explorer", "Song ranking trends", "Artist dominance",
                "Popularity vs rank", "Explicit vs non-explicit"])

# --------------------------------------------------------------------------- #
# 1. Playlist timeline explorer
# --------------------------------------------------------------------------- #
with tabs[0]:
    st.subheader("Playlist timeline explorer")
    dates = sorted(df["date"].dt.date.unique())
    sel_date = st.select_slider("Snapshot date", options=dates, value=dates[-1],
                                format_func=lambda d: d.strftime("%d-%m-%Y"))
    day = df[df["date"].dt.date == sel_date].sort_values("position")
    st.markdown(f"**Chart on {sel_date:%d-%m-%Y}** ({len(day)} rows match the filters)")
    st.dataframe(day[["position", "song", "primary_artist", "popularity", "album_type",
                      "is_explicit", "duration_min"]].rename(columns={"primary_artist": "artist"}),
                 hide_index=True)

    top_n = st.slider("Number of songs in the timeline heatmap", 5, 30, 15)
    top_songs = feats.nlargest(top_n, "days_on_chart")["song_id"]
    hm = (df[df["song_id"].isin(top_songs)]
          .pivot(index="song_id", columns="date", values="position")
          .reindex(top_songs))
    hm.index = [label(s, 38) for s in hm.index]
    fig = px.imshow(hm, aspect="auto", color_continuous_scale="Blues_r", zmin=1, zmax=50,
                    labels=dict(x="Date", y="Song", color="Rank"))
    fig.update_layout(title=f"Rank timeline of the {top_n} longest-charting songs in the selection "
                            "(darker = higher rank, blank = not on chart)", height=60 + 24 * top_n)
    st.plotly_chart(fig)

# --------------------------------------------------------------------------- #
# 2. Song ranking trend charts
# --------------------------------------------------------------------------- #
with tabs[1]:
    st.subheader("Song ranking trend charts")
    default_songs = feats.nlargest(5, "days_on_chart")["song_id"].tolist()
    pick = st.multiselect("Songs to plot", feats.sort_values("days_on_chart", ascending=False)["song_id"].tolist(),
                          default=default_songs, format_func=label, key="trend_songs")
    if pick:
        sub = df[df["song_id"].isin(pick)].sort_values("date")
        fig = go.Figure()
        for sid in pick:
            s = sub[sub["song_id"] == sid]
            fig.add_trace(go.Scatter(x=s["date"], y=s["position"], mode="lines+markers",
                                     name=label(sid, 40), marker=dict(size=4)))
        fig.update_yaxes(autorange="reversed", title="Chart position (1 = best)", range=[50, 1])
        fig.update_xaxes(title="Date")
        fig.update_layout(title="Daily chart position of selected songs (gaps = not on the chart)",
                          legend=dict(orientation="h", y=-0.25), height=480)
        st.plotly_chart(fig)
        st.markdown("**Song metrics (within the current filters)**")
        tbl = feats[feats["song_id"].isin(pick)].assign(song_label=lambda x: x["song_id"].map(label))
        st.dataframe(tbl[["song_label", "days_on_chart", "avg_rank", "best_rank", "rank_volatility", "avg_popularity"]]
                     .rename(columns={"song_label": "song", "rank_volatility": "rank volatility index"})
                     .round(2), hide_index=True)
    else:
        st.info("Pick at least one song.")

# --------------------------------------------------------------------------- #
# 3. Artist dominance leaderboard
# --------------------------------------------------------------------------- #
with tabs[2]:
    st.subheader("Artist dominance leaderboard")
    st.caption("Artist Dominance Index = the artist's share (%) of all chart slots in the current selection.")
    n_art = st.slider("Artists to show", 5, 30, 15)
    top_art = art.head(n_art)
    fig = px.bar(top_art.iloc[::-1], x="dominance_index_pct", y="primary_artist", orientation="h",
                 text=top_art.iloc[::-1]["dominance_index_pct"].round(1).astype(str) + "%",
                 labels={"dominance_index_pct": "Share of chart slots (%)", "primary_artist": "Artist"},
                 title=f"Top {n_art} artists by dominance index")
    fig.update_layout(height=60 + 26 * n_art)
    st.plotly_chart(fig)
    st.dataframe(top_art.rename(columns={"primary_artist": "artist", "dominance_index_pct": "dominance index %"})
                 .round(2), hide_index=True)

    top5 = art.head(5)["primary_artist"].tolist()
    share = A.artist_monthly_share(df, top5)
    fig = px.line(share, markers=True, labels={"value": "Share of month's chart slots (%)", "month": "Month",
                                                "primary_artist": "Artist"},
                  title="Dominance over time: monthly share of the current top 5 artists")
    st.plotly_chart(fig)

# --------------------------------------------------------------------------- #
# 4. Popularity vs rank
# --------------------------------------------------------------------------- #
with tabs[3]:
    st.subheader("Popularity vs rank")
    sub = df.dropna(subset=["popularity_clean"])
    if len(sub) > 2 and sub["position"].nunique() > 1:
        r = A.spearman(sub["popularity_clean"], sub["position"])
        st.markdown(f"Spearman correlation (popularity vs position): **{r['rho']:.2f}** "
                    f"(n = {r['n']:,}). Negative means higher-ranked songs (small position numbers) are more popular.")
    plot_df = sub.sample(min(len(sub), 8000), random_state=0) if len(sub) > 8000 else sub
    fig = px.scatter(plot_df, x="position", y="popularity_clean", color="is_explicit", opacity=0.35,
                     hover_data=["song", "primary_artist", "date"],
                     labels={"position": "Chart position (1 = best)", "popularity_clean": "Popularity score",
                             "is_explicit": "Explicit"},
                     title="Popularity vs chart position" + (" (random sample of 8,000 song-days)" if len(sub) > 8000 else ""))
    mean_line = sub.groupby("position")["popularity_clean"].mean().reset_index()
    fig.add_trace(go.Scatter(x=mean_line["position"], y=mean_line["popularity_clean"], mode="lines",
                             name="Mean popularity", line=dict(color="black", width=3)))
    st.plotly_chart(fig)

    sub = sub.assign(band=A.rank_band(sub["position"]))
    fig = px.box(sub.dropna(subset=["band"]), x="band", y="popularity_clean",
                 labels={"band": "Chart position band", "popularity_clean": "Popularity score"},
                 title="Popularity distribution by rank band")
    st.plotly_chart(fig)

# --------------------------------------------------------------------------- #
# 5. Explicit vs non-explicit
# --------------------------------------------------------------------------- #
with tabs[4]:
    st.subheader("Explicit vs non-explicit performance")
    g = df.assign(Content=np.where(df["is_explicit"], "Explicit", "Non-explicit"))
    row = g.groupby("Content").agg(slots=("position", "size"), avg_rank=("position", "mean"),
                                   avg_popularity=("popularity_clean", "mean"))
    song = (feats.assign(Content=np.where(feats["is_explicit"], "Explicit", "Non-explicit"))
                 .groupby("Content").agg(songs=("song_id", "size"), median_days=("days_on_chart", "median")))
    summary = row.join(song).round(2)
    st.dataframe(summary)

    p1, p2, p3, p4 = st.columns(4)
    for col, y, title in [(p1, "slots", "Chart slots"), (p2, "avg_rank", "Average rank (lower = better)"),
                          (p3, "avg_popularity", "Average popularity"), (p4, "median_days", "Median days on chart")]:
        f = px.bar(summary.reset_index(), x="Content", y=y, color="Content", title=title, text_auto=".1f")
        f.update_layout(showlegend=False, yaxis_title=None)
        col.plotly_chart(f)

    monthly = (g.groupby(g["date"].dt.to_period("M").dt.to_timestamp())["is_explicit"].mean() * 100).reset_index()
    monthly.columns = ["month", "explicit_share"]
    fig = px.line(monthly, x="month", y="explicit_share", markers=True,
                  labels={"month": "Month", "explicit_share": "Explicit share of chart slots (%)"},
                  title="Explicit content share over time")
    st.plotly_chart(fig)
    st.caption("Row level = every song-day counts; song level = each song counted once. "
               "Differences are associations, not causes.")
