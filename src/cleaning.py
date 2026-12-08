"""
cleaning.py - Phase 3: Data cleaning & preprocessing
Project : United States Top 50 Playlist Performance & Song Popularity Trend Analysis

Raw data is NEVER modified. Every step is logged and the cleaned data is
written to data/processed/.

Run from the project root:  python src/cleaning.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

# ---- Relative paths (work from any machine) -------------------------------
ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "Atlantic_United_States.csv"
CLEAN_PATH = ROOT / "data" / "processed" / "cleaned_dataset.csv"
FLAGGED_PATH = ROOT / "data" / "processed" / "flagged_rows_01-03-2025_second_snapshot.csv"
MISSING_DATES_PATH = ROOT / "data" / "processed" / "missing_dates.csv"
LOG_PATH = ROOT / "outputs" / "reports" / "cleaning_log.txt"

# ---- Documented standardisation rules (from Phase 1 / Phase 2 findings) ----
# Exact-string artist renames. Evidence: same song, same chart run, only the
# artist string changes on a given date.
ARTIST_EXACT_MAP = {
    "Kali": "Kaliii",  # artist renamed; song 'Area Codes'
    "Kanye West & Ty Dolla $ign": "¥$ & Kanye West & Ty Dolla $ign",  # same duo, listed as '¥$' later
}
# Band names that contain ' & ' as part of the NAME itself (must not be split).
PROTECTED_BAND_NAMES = ["Earth, Wind & Fire"]
DOUBLE_SNAPSHOT_DATE = pd.Timestamp("2025-03-01")


def clean(raw_path: Path = RAW_PATH):
    log = []
    say = log.append

    df = pd.read_csv(raw_path)
    say(f"[LOAD] raw shape = {df.shape}")

    # 1. Date -> datetime (format is DD-MM-YYYY, so give it explicitly)
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="raise")
    say("[DATE] converted to datetime using format %d-%m-%Y (0 parse errors)")

    # 2. Validate rank range 1-50
    assert df["position"].between(1, 50).all(), "position outside 1-50"
    say("[RANK] all positions are within 1-50 -> PASS")

    # 3. Double snapshot on 01-03-2025: keep the first 50 rows (file order),
    #    move the other 50 into a flagged file (not deleted blindly).
    idx = df.index[df["date"] == DOUBLE_SNAPSHOT_DATE]
    assert len(idx) == 100
    flagged = df.loc[idx[50:]].copy()
    df = df.drop(index=idx[50:]).reset_index(drop=True)
    say(f"[DUP ] 01-03-2025 had 100 rows (2 snapshots). Kept first 50, "
        f"moved {len(flagged)} rows to flagged file. shape now = {df.shape}")

    # 4. Artist standardisation
    df["artist_std"] = df["artist"].replace(ARTIST_EXACT_MAP)
    df["artist_std"] = df["artist_std"].str.replace(r"\bcharli xcx\b", "Charli XCX",
                                                    case=False, regex=True)
    changed = int((df["artist"] != df["artist_std"]).sum())
    say(f"[ARTIST] artist_std created; {changed} rows changed "
        f"(Kali->Kaliii, 'Kanye West & Ty Dolla $ign' -> '¥$ & Kanye West & Ty Dolla $ign', "
        f"Charli xcx -> Charli XCX)")

    # 5. Primary artist = first name in the ' & ' separated list
    #    (band names that themselves contain ' & ' are protected from the split)
    protected = df["artist_std"]
    for name in PROTECTED_BAND_NAMES:
        protected = protected.str.replace(name, name.replace(" & ", " \u0000 "), regex=False)
    df["primary_artist"] = (protected.str.split(" & ", n=1).str[0]
                            .str.replace(" \u0000 ", " & ", regex=False).str.strip())
    say(f"[ARTIST] primary_artist created: {df['primary_artist'].nunique()} unique "
        f"(artist_std had {df['artist_std'].nunique()} unique strings)")

    # 6. Song identity = song title + primary artist
    df["song_id"] = df["song"].str.strip() + " | " + df["primary_artist"]
    say(f"[SONG] song_id (song | primary_artist) created: {df['song_id'].nunique()} unique songs")

    # 7. popularity == 0 -> treated as missing for popularity analysis only.
    df["popularity_clean"] = df["popularity"].where(df["popularity"] > 0, np.nan)
    say(f"[POP ] popularity==0 rows -> NaN in popularity_clean: "
        f"{int(df['popularity_clean'].isna().sum())} rows (raw 'popularity' preserved)")

    # 8. Duration in minutes
    df["duration_min"] = (df["duration_ms"] / 60000).round(4)
    say("[DUR ] duration_min = duration_ms / 60000")

    # 9. Final checks
    assert df.duplicated(["date", "song_id"]).sum() == 0
    assert df.duplicated(["date", "position"]).sum() == 0
    assert (df.groupby("date").size() == 50).all()
    assert df.drop(columns="popularity_clean").isna().sum().sum() == 0
    say("[CHECK] no duplicate (date, song_id); no duplicate (date, position); "
        "every date has exactly 50 rows; no unexpected NaN -> PASS")

    # 10. Missing calendar dates (documented, NOT filled)
    full = pd.date_range(df["date"].min(), df["date"].max())
    missing = full.difference(df["date"].unique())
    missing_df = pd.DataFrame({"missing_date": missing})
    say(f"[DATES] {len(missing)} calendar dates have no snapshot: "
        f"{', '.join(missing.strftime('%d-%m-%Y'))} (not filled)")

    cols = ["date", "position", "song", "artist", "artist_std", "primary_artist", "song_id",
            "popularity", "popularity_clean", "duration_ms", "duration_min",
            "album_type", "total_tracks", "is_explicit", "album_cover_url"]
    return df[cols], flagged, missing_df, log


if __name__ == "__main__":
    cleaned, flagged, missing_df, log = clean()
    CLEAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(CLEAN_PATH, index=False)
    flagged.to_csv(FLAGGED_PATH, index=False)
    missing_df.to_csv(MISSING_DATES_PATH, index=False)
    log.append(f"[SAVE] cleaned shape = {cleaned.shape}")
    LOG_PATH.write_text("\n".join(log), encoding="utf-8")
    print("\n".join(log))
