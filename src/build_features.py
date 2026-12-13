"""Builds the feature table for every completed match and runs the leakage test (Section 4.4)."""
import json, random
import numpy as np
import pandas as pd
from common import PROC, RESULTS, SEED
from features import build_features, features_direct, FEATURE_COLS


def main():
    m = pd.read_csv(PROC / "matches_clean.csv", parse_dates=["Date"])
    # name check: list clubs per season
    X = build_features(m, m[["Date", "Season", "HomeTeam", "AwayTeam"]])
    data = pd.concat([m.reset_index(drop=True), X], axis=1)
    data.to_csv(PROC / "features.csv", index=False)

    # Leakage test: for sampled fixtures, delete every match on or after the fixture date,
    # recompute features with the independent slow function, and compare with stored values.
    rng = random.Random(SEED)
    sample = sorted(rng.sample(range(len(data)), 150))
    # always include first matchday rows and some same-day rows of 2026/27
    first_2627 = data.index[data.Season == "2026/27"][:9].tolist()
    sample = sorted(set(sample) | set(range(9)) | set(first_2627))
    fails, max_abs = [], 0.0
    for i in sample:
        r = data.iloc[i]
        truncated = m[m.Date < r.Date]
        ref = features_direct(truncated, r.Date, r.Season, r.HomeTeam, r.AwayTeam)
        diff = max(abs(ref[c] - r[c]) for c in FEATURE_COLS)
        max_abs = max(max_abs, diff)
        if diff > 1e-9:
            fails.append({"row": int(i), "date": str(r.Date.date()), "home": r.HomeTeam, "away": r.AwayTeam, "max_diff": diff})
    res = {"fixtures_tested": len(sample), "failures": len(fails), "max_abs_difference": max_abs,
           "passed": len(fails) == 0, "details": fails[:10],
           "method": "For each sampled fixture, all matches dated on or after the fixture date were removed, the 31 inputs were recomputed with a separate slow implementation, and compared with the stored values (tolerance 1e-9)."}
    (RESULTS / "leakage_test.json").write_text(json.dumps(res, indent=2))
    print(json.dumps({k: v for k, v in res.items() if k != "details"}, indent=1))
    print("feature rows", len(data), "cols", len(FEATURE_COLS))
    print(data[data.Season == "2026/27"][["Date", "HomeTeam", "AwayTeam", "home_mp", "home_form5", "away_form5", "h2h"]].head(3).to_string())


if __name__ == "__main__":
    main()
