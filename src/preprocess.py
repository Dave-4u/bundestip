"""Step 2: preprocessing. Cleans, standardises and sorts the match records."""
import json
import numpy as np
import pandas as pd
from common import RAW, PROC, SEASONS, TEAM_ALIASES, RESULTS

KEEP = ["Div", "Date", "Time", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "AvgH", "AvgD", "AvgA"]


def std_name(x):
    x = str(x).strip()
    return TEAM_ALIASES.get(x, x)


def load_season(code, label):
    df = pd.read_csv(RAW / f"D1_{code}.csv", encoding="utf-8-sig")
    raw_rows = len(df)
    df = df.dropna(how="all")
    df = df[KEEP].copy()
    assert (df["Div"] == "D1").all(), "non-D1 rows found"
    df["Date"] = pd.to_datetime(df["Date"], format="%d/%m/%Y")
    df["Time"] = df["Time"].fillna("00:00")
    for c in ("HomeTeam", "AwayTeam"):
        df[c] = df[c].map(std_name)
    df["Season"] = label
    missing = {c: int(df[c].isna().sum()) for c in KEEP}
    return df, raw_rows, missing


def bookmaker_pick(df):
    """Reciprocal-normalised AvgH/AvgD/AvgA. Highest probability wins.
    Tie rule: if two outcomes share the highest probability, the first in the order
    H, D, A is chosen (so a home/away tie goes to H)."""
    inv = 1.0 / df[["AvgH", "AvgD", "AvgA"]].to_numpy(dtype=float)
    prob = inv / inv.sum(axis=1, keepdims=True)
    mx = prob.max(axis=1, keepdims=True)
    ties = (np.isclose(prob, mx, rtol=0, atol=1e-12).sum(axis=1) > 1)
    pick = np.array(["H", "D", "A"])[prob.argmax(axis=1)]
    return pick, ties, prob


def main():
    frames, report = [], {}
    for code, (label, _) in SEASONS.items():
        df, raw_rows, missing = load_season(code, label)
        frames.append(df)
    allm = pd.concat(frames, ignore_index=True)
    allm = allm.sort_values(["Date", "Time", "HomeTeam"], kind="mergesort").reset_index(drop=True)
    # Only completed matches (a result present) are used for statistics and training.
    done = allm.dropna(subset=["FTHG", "FTAG", "FTR"]).copy()
    done["FTHG"] = done["FTHG"].astype(int)
    done["FTAG"] = done["FTAG"].astype(int)
    assert set(done["FTR"]) <= {"H", "D", "A"}
    # Sanity: FTR agrees with goals
    chk = np.where(done.FTHG > done.FTAG, "H", np.where(done.FTHG < done.FTAG, "A", "D"))
    assert (chk == done.FTR.to_numpy()).all()
    done["match_id"] = range(len(done))
    pick, ties, prob = bookmaker_pick(done)
    done["BookPick"] = pick
    done["BookTie"] = ties
    done[["BookPH", "BookPD", "BookPA"]] = prob
    done.to_csv(PROC / "matches_clean.csv", index=False)

    for label, g in done.groupby("Season", sort=False):
        n = len(g)
        vc = g["FTR"].value_counts()
        teams = sorted(set(g.HomeTeam) | set(g.AwayTeam))
        report[label] = {
            "matches": n,
            "first_date": g.Date.min().strftime("%Y-%m-%d"),
            "last_date": g.Date.max().strftime("%Y-%m-%d"),
            "home_wins": int(vc.get("H", 0)), "draws": int(vc.get("D", 0)), "away_wins": int(vc.get("A", 0)),
            "home_win_pct": round(100 * vc.get("H", 0) / n, 1),
            "draw_pct": round(100 * vc.get("D", 0) / n, 1),
            "away_win_pct": round(100 * vc.get("A", 0) / n, 1),
            "bookmaker_correct": int((g.BookPick == g.FTR).sum()),
            "bookmaker_correct_pct": round(100 * (g.BookPick == g.FTR).mean(), 1),
            "bookmaker_ties": int(g.BookTie.sum()),
            "missing_values_in_used_columns": int(g[["FTHG", "FTAG", "FTR", "AvgH", "AvgD", "AvgA"]].isna().sum().sum()),
            "clubs": len(teams), "club_names": teams,
            "goals_total": int(g.FTHG.sum() + g.FTAG.sum()),
        }
    seasons = list(report)
    newcomers = sorted(set(report[seasons[-1]]["club_names"]) - set(report[seasons[0]]["club_names"]) - set(report[seasons[1]]["club_names"]))
    report["_clubs_in_2026_27_not_in_earlier_files"] = newcomers
    report["_rows_in_raw_files_without_result"] = int(len(allm) - len(done))
    (RESULTS / "data_summary.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: (v if k.startswith("_") else {kk: vv for kk, vv in v.items() if kk != "club_names"}) for k, v in report.items()}, indent=1))


if __name__ == "__main__":
    main()
