"""
analysis.py - reusable analysis functions
Project : United States Top 50 Playlist Performance & Song Popularity Trend Analysis

Every function takes the CLEANED dataframe (data/processed/cleaned_dataset.csv)
and returns plain pandas objects, so the same numbers are used by the
notebook, the Streamlit app and the written reports.

Conventions
-----------
* song identity      : `song_id`  (song title | primary artist)
* rank change        : previous_rank - current_rank  -> POSITIVE = song moved UP the chart
* popularity         : `popularity_clean` (zeros treated as missing, see cleaning.py)
* "snapshot"         : one daily playlist (555 snapshots; 4 calendar dates are missing)
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATH = ROOT / "data" / "processed" / "cleaned_dataset.csv"

MIN_DAYS_POP = 7        # min chart days for "highest average popularity" ranking
MIN_DAYS_VOL = 7        # min chart days for volatility based analysis
MIN_DAYS_DECLINE = 28   # min chart days for slow-decliner detection


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #
def load_clean(path: Path = CLEAN_PATH) -> pd.DataFrame:
    """Load the cleaned dataset with proper dtypes."""
    df = pd.read_csv(path, parse_dates=["date"])
    return df.sort_values(["date", "position"]).reset_index(drop=True)


def spearman(x, y):
    """Spearman rho, p-value and n after dropping NaN pairs."""
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    rho, p = stats.spearmanr(d["x"], d["y"])
    return {"rho": float(rho), "p_value": float(p), "n": int(len(d))}


# --------------------------------------------------------------------------- #
# Feature engineering
# --------------------------------------------------------------------------- #
def add_rolling_popularity(df: pd.DataFrame, window: str = "7D") -> pd.DataFrame:
    """Popularity Trend Score = 7-day time-based rolling mean of popularity per song."""
    r = (df.sort_values(["song_id", "date"]).set_index("date")
           .groupby("song_id")["popularity_clean"]
           .rolling(window, min_periods=1).mean()
           .rename("popularity_trend_7d").reset_index())
    return df.merge(r, on=["song_id", "date"], how="left")


def song_features(df: pd.DataFrame) -> pd.DataFrame:
    """One row per song with the derived metrics required by the problem statement."""
    mode = lambda s: s.mode().iloc[0]
    d = df.assign(in_top10=df["position"] <= 10)
    feat = d.groupby("song_id").agg(
        song=("song", "first"),
        primary_artist=("primary_artist", "first"),
        days_on_chart=("date", "nunique"),
        first_date=("date", "min"),
        last_date=("date", "max"),
        avg_rank=("position", "mean"),
        best_rank=("position", "min"),
        worst_rank=("position", "max"),
        rank_volatility=("position", "std"),        # Rank Volatility Index
        days_in_top10=("in_top10", "sum"),
        avg_popularity=("popularity_clean", "mean"),
        popularity_std=("popularity_clean", "std"),
        popularity_obs=("popularity_clean", "count"),
        duration_min=("duration_min", "median"),
        album_type=("album_type", mode),
        total_tracks=("total_tracks", mode),
        is_explicit=("is_explicit", mode),
    ).reset_index()
    return feat


# --------------------------------------------------------------------------- #
# Playlist ranking analysis
# --------------------------------------------------------------------------- #
def rank_movements(df: pd.DataFrame) -> pd.DataFrame:
    """Add rank_change (vs previous snapshot) and rank_change_7d (vs 7 calendar days ago)."""
    snaps = np.sort(df["date"].unique())
    idx = {d: i for i, d in enumerate(snaps)}
    d = df.sort_values(["song_id", "date"]).copy()
    d["snap_idx"] = d["date"].map(idx)
    g = d.groupby("song_id")
    d["prev_snap_idx"] = g["snap_idx"].shift(1)
    d["next_snap_idx"] = g["snap_idx"].shift(-1)
    d["prev_pos"] = g["position"].shift(1)
    consecutive = (d["snap_idx"] - d["prev_snap_idx"]) == 1
    d["rank_change"] = np.where(consecutive, d["prev_pos"] - d["position"], np.nan)

    # 7-calendar-day change
    m = d[["song_id", "date", "position"]].copy()
    m["date"] = m["date"] + pd.Timedelta(days=7)
    m = m.rename(columns={"position": "pos_7d_ago"})
    d = d.merge(m, on=["song_id", "date"], how="left")
    d["rank_change_7d"] = d["pos_7d_ago"] - d["position"]
    return d.sort_values(["date", "position"]).reset_index(drop=True)


def entry_exit_events(moves: pd.DataFrame):
    """
    Entry  = song present today but NOT in the previous snapshot (new entry or re-entry).
    Exit   = song present today but NOT in the next snapshot.
    The very first snapshot (no history) and the very last snapshot (no future)
    are excluded - those songs are 'censored' by the dataset window.
    """
    last_idx = moves["snap_idx"].max()
    is_entry = (moves["snap_idx"] > 0) & (
        moves["prev_snap_idx"].isna() | ((moves["snap_idx"] - moves["prev_snap_idx"]) > 1))
    is_exit = (moves["snap_idx"] < last_idx) & (
        moves["next_snap_idx"].isna() | ((moves["next_snap_idx"] - moves["snap_idx"]) > 1))
    entries = moves[is_entry].assign(kind=np.where(moves.loc[is_entry, "prev_snap_idx"].isna(),
                                                   "new entry", "re-entry"))
    exits = moves[is_exit]
    daily = pd.DataFrame({
        "entries": entries.groupby("date").size(),
        "exits": exits.groupby("date").size(),
    }).reindex(np.sort(moves["date"].unique())).fillna(0).astype(int)
    daily.index.name = "date"
    return entries, exits, daily


def daily_turnover(moves: pd.DataFrame) -> pd.Series:
    """Share (%) of today's Top 50 that was NOT in the previous snapshot's Top 50."""
    snaps = np.sort(moves["date"].unique())
    sets = {d: set(g["song_id"]) for d, g in moves.groupby("date")}
    out = {snaps[i]: 100 * len(sets[snaps[i]] - sets[snaps[i - 1]]) / 50 for i in range(1, len(snaps))}
    return pd.Series(out, name="turnover_pct")


def fast_risers(moves: pd.DataFrame, top: int = 15) -> pd.DataFrame:
    """Songs with the biggest single 7-day rank improvement."""
    d = moves.dropna(subset=["rank_change_7d"])
    best = d.loc[d.groupby("song_id")["rank_change_7d"].idxmax(),
                 ["song_id", "date", "pos_7d_ago", "position", "rank_change_7d"]]
    return best.sort_values("rank_change_7d", ascending=False).head(top).reset_index(drop=True)


def decline_table(moves: pd.DataFrame, feats: pd.DataFrame) -> pd.DataFrame:
    """
    Post-peak decline for songs with >= 28 chart days and >= 14 days after their best rank.
    decline_per_week = slope of rank vs time from the best-rank date onward, in rank
    positions per week (positive = sliding DOWN the chart, negative = still climbing).
    """
    rows = []
    for sid in feats.loc[feats["days_on_chart"] >= MIN_DAYS_DECLINE, "song_id"]:
        s = moves[moves["song_id"] == sid].sort_values("date")
        peak_date = s.loc[s["position"].idxmin(), "date"]
        post = s[s["date"] >= peak_date]
        if len(post) < 14:
            continue
        x = (post["date"] - peak_date).dt.days.to_numpy()
        slope_week = np.polyfit(x, post["position"].to_numpy(), 1)[0] * 7
        rows.append({"song_id": sid, "peak_date": peak_date, "peak_rank": int(s["position"].min()),
                     "days_after_peak": int(len(post)), "decline_per_week": slope_week,
                     "final_rank": int(post["position"].iloc[-1])})
    return pd.DataFrame(rows)


def steepest_decliners(decl: pd.DataFrame, top: int = 15) -> pd.DataFrame:
    """Songs that lost rank positions fastest after their peak."""
    return decl.sort_values("decline_per_week", ascending=False).head(top).reset_index(drop=True)


def slow_decliners(decl: pd.DataFrame, top: int = 15):
    """
    Slow decliners = declining songs (slope > 0) whose slope is in the LOWEST 25% of
    all declining songs (gradual slide), ranked by how long they stayed on the chart
    after their peak. Returns (table, slope_threshold).
    """
    dec = decl[decl["decline_per_week"] > 0]
    thr = dec["decline_per_week"].quantile(0.25)
    out = dec[dec["decline_per_week"] <= thr].sort_values("days_after_peak", ascending=False)
    return out.head(top).reset_index(drop=True), float(thr)


# --------------------------------------------------------------------------- #
# Artist analysis
# --------------------------------------------------------------------------- #
def artist_table(df: pd.DataFrame) -> pd.DataFrame:
    """Per primary artist. Dominance Index = share (%) of all chart slots held by the artist."""
    t = df.groupby("primary_artist").agg(
        unique_songs=("song_id", "nunique"),
        chart_slots=("song_id", "size"),
        days_on_chart=("date", "nunique"),
        avg_rank=("position", "mean"),
        best_rank=("position", "min"),
        avg_popularity=("popularity_clean", "mean"),
    )
    t["dominance_index_pct"] = 100 * t["chart_slots"] / len(df)
    return t.sort_values("chart_slots", ascending=False).reset_index()


def artist_monthly_share(df: pd.DataFrame, artists) -> pd.DataFrame:
    """Monthly dominance (% of that month's chart slots) for the given artists."""
    m = df.assign(month=df["date"].dt.to_period("M").dt.to_timestamp())
    tot = m.groupby("month").size()
    sel = m[m["primary_artist"].isin(artists)].groupby(["month", "primary_artist"]).size().unstack(fill_value=0)
    return sel.div(tot, axis=0).mul(100).reindex(tot.index, fill_value=0)


# --------------------------------------------------------------------------- #
# Popularity & content attribute analysis
# --------------------------------------------------------------------------- #
def rank_band(pos: pd.Series) -> pd.Categorical:
    return pd.cut(pos, bins=[0, 10, 20, 50], labels=["Top 10 (1-10)", "11-20", "21-50"])


def popularity_by_band(df: pd.DataFrame) -> pd.DataFrame:
    """Cumulative Top 10 / Top 20 / Top 50 popularity summary."""
    rows = []
    for name, k in [("Top 10", 10), ("Top 20", 20), ("Top 50", 50)]:
        s = df.loc[df["position"] <= k, "popularity_clean"].dropna()
        rows.append({"group": name, "n_obs": len(s), "mean": s.mean(), "median": s.median(),
                     "std": s.std(), "q25": s.quantile(.25), "q75": s.quantile(.75)})
    return pd.DataFrame(rows)


def kpis(df: pd.DataFrame, feats: pd.DataFrame, artists: pd.DataFrame) -> dict:
    """Headline KPIs required by the problem statement."""
    vol = feats.loc[feats["days_on_chart"] >= MIN_DAYS_VOL, "rank_volatility"]
    daily_pop = df.groupby("date")["popularity_clean"].mean()
    return {
        "snapshots": int(df["date"].nunique()),
        "unique_songs": int(feats.shape[0]),
        "unique_primary_artists": int(artists.shape[0]),
        "days_on_chart_mean": feats["days_on_chart"].mean(),
        "days_on_chart_median": feats["days_on_chart"].median(),
        "days_on_chart_max": int(feats["days_on_chart"].max()),
        "avg_rank_song_median": feats["avg_rank"].median(),
        "rank_volatility_median_7d_plus": vol.median(),
        "rank_volatility_mean_7d_plus": vol.mean(),
        "popularity_mean": df["popularity_clean"].mean(),
        "popularity_daily_first30": daily_pop.iloc[:30].mean(),
        "popularity_daily_last30": daily_pop.iloc[-30:].mean(),
        "top_artist": artists.iloc[0]["primary_artist"],
        "top_artist_dominance_pct": artists.iloc[0]["dominance_index_pct"],
        "top5_artist_dominance_pct": artists["dominance_index_pct"].head(5).sum(),
        "top10_artist_dominance_pct": artists["dominance_index_pct"].head(10).sum(),
        "explicit_share_rows_pct": 100 * df["is_explicit"].mean(),
        "explicit_share_songs_pct": 100 * feats["is_explicit"].mean(),
    }


# --------------------------------------------------------------------------- #
# Content attribute helpers (song level: each song counted once)
# --------------------------------------------------------------------------- #
DURATION_BINS = [0, 2, 2.5, 3, 3.5, 4, 5, 20]
DURATION_LABELS = ["<2", "2-2.5", "2.5-3", "3-3.5", "3.5-4", "4-5", "5+"]
SIZE_BINS = [0, 1, 5, 12, 18, 200]
SIZE_LABELS = ["1 (single)", "2-5", "6-12", "13-18", "19+"]


def binned_summary(feats: pd.DataFrame, col: str, bins, labels) -> pd.DataFrame:
    """Songs grouped into bins of `col`; summary of rank, popularity and longevity."""
    b = pd.cut(feats[col], bins=bins, labels=labels)
    return (feats.groupby(b, observed=True)
                 .agg(songs=("song_id", "size"), avg_rank=("avg_rank", "mean"),
                      avg_popularity=("avg_popularity", "mean"),
                      median_days=("days_on_chart", "median"))
                 .reset_index())


def group_compare(feats: pd.DataFrame, col: str, a, b,
                  metrics=("days_on_chart", "avg_rank", "avg_popularity")) -> pd.DataFrame:
    """Mann-Whitney U test (non-parametric) between two groups of songs for each metric."""
    rows = []
    for m in metrics:
        x = feats.loc[feats[col] == a, m].dropna()
        y = feats.loc[feats[col] == b, m].dropna()
        u, p = stats.mannwhitneyu(x, y)
        rows.append({"metric": m, f"{a}_mean": x.mean(), f"{b}_mean": y.mean(),
                     f"{a}_median": x.median(), f"{b}_median": y.median(), "p_value": p})
    return pd.DataFrame(rows)
