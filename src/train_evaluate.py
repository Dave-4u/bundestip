"""Step 4: tuning, time-ordered evaluation, baselines, importances and upcoming predictions."""
import json, itertools, datetime, warnings
import numpy as np
import pandas as pd
import joblib
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
from xgboost import XGBClassifier
from common import PROC, RESULTS, MODELS, RAW, SEED, CLASSES, TEST_SEASON
from features import FEATURE_COLS, build_features

warnings.filterwarnings("ignore")
np.random.seed(SEED)
ENC = {c: i for i, c in enumerate(CLASSES)}

GRIDS = {
    "Logistic Regression": [{"C": c} for c in (0.01, 0.1, 1.0, 10.0)],
    "Random Forest": [dict(n_estimators=n, max_depth=d, min_samples_leaf=l)
                      for n, d, l in itertools.product((200, 500), (3, 5, 8, None), (1, 5, 10))],
    "XGBoost": [dict(n_estimators=n, max_depth=d, learning_rate=lr)
                for n, d, lr in itertools.product((100, 300), (2, 3, 4), (0.03, 0.1))],
}


def make(name, p):
    if name == "Logistic Regression":
        return Pipeline([("scale", StandardScaler()), ("lr", LogisticRegression(C=p["C"], max_iter=5000, random_state=SEED))])
    if name == "Random Forest":
        return RandomForestClassifier(random_state=SEED, n_jobs=4, **p)
    return XGBClassifier(objective="multi:softprob", eval_metric="mlogloss", tree_method="hist",
                         random_state=SEED, n_jobs=4, **p)


def fit_predict_proba(name, p, Xtr, ytr, Xte):
    mdl = make(name, p)
    mdl.fit(Xtr, ytr)
    return mdl, mdl.predict_proba(Xte)


def metrics(y_true, y_pred):
    acc = accuracy_score(y_true, y_pred)
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=CLASSES, zero_division=0)
    out = {"n": int(len(y_true)), "correct": int((np.array(y_true) == np.array(y_pred)).sum()), "accuracy": acc}
    for i, c in enumerate(CLASSES):
        out[f"precision_{c}"] = p[i]; out[f"recall_{c}"] = r[i]; out[f"f1_{c}"] = f[i]; out[f"support_{c}"] = int(s[i])
    out["precision_macro"] = float(np.mean(p)); out["recall_macro"] = float(np.mean(r)); out["f1_macro"] = float(np.mean(f))
    out["predicted_counts"] = {c: int((np.array(y_pred) == c).sum()) for c in CLASSES}
    out["confusion_matrix_rows_actual_HDA_cols_predicted_HDA"] = confusion_matrix(y_true, y_pred, labels=CLASSES).tolist()
    return out


def date_blocks(dates):
    """A new block starts when the gap to the previous match date is 2 days or more."""
    ud = sorted(pd.unique(dates))
    blocks, cur = [], [ud[0]]
    for d in ud[1:]:
        if (pd.Timestamp(d) - pd.Timestamp(cur[-1])).days >= 2:
            blocks.append(cur); cur = [d]
        else:
            cur.append(d)
    blocks.append(cur)
    return blocks


def main():
    data = pd.read_csv(PROC / "features.csv", parse_dates=["Date"])
    data["y"] = data["FTR"].map(ENC)
    tr = data[data.Season == "2024/25"]; va = data[data.Season == "2025/26"]
    hist = data[data.Season != TEST_SEASON]; test = data[data.Season == TEST_SEASON].copy()

    # ---- 1. tuning: train 2024/25, validate 2025/26 ----
    tuning_rows, best = [], {}
    for name, grid in GRIDS.items():
        for p in grid:
            _, pr = fit_predict_proba(name, p, tr[FEATURE_COLS], tr.y, va[FEATURE_COLS])
            pred = [CLASSES[i] for i in pr.argmax(1)]
            mt = metrics(va.FTR.tolist(), pred)
            tuning_rows.append({"model": name, "params": json.dumps(p), "val_accuracy": mt["accuracy"], "val_f1_macro": mt["f1_macro"]})
        t = pd.DataFrame([r for r in tuning_rows if r["model"] == name])
        t["_order"] = range(len(t))
        t = t.sort_values(["val_accuracy", "val_f1_macro", "_order"], ascending=[False, False, True])
        best[name] = json.loads(t.iloc[0]["params"])
    pd.DataFrame(tuning_rows).to_csv(RESULTS / "tuning_results.csv", index=False)
    print("best params", best)

    # ---- 2. evaluation on 2026/27 ----
    test["BookPickTest"] = test["BookPick"]
    per_match = test[["match_id", "Date", "HomeTeam", "AwayTeam", "FTR", "BookPick", "BookTie"]].copy()
    blocks = date_blocks(test.Date)
    block_info = []
    for b_i, ds in enumerate(blocks, 1):
        block_info.append({"block": b_i, "first_date": str(pd.Timestamp(ds[0]).date()), "last_date": str(pd.Timestamp(ds[-1]).date()),
                           "matches": int(test.Date.isin(ds).sum())})
    summary = {"tuned_hyperparameters": best, "selection_rule": "highest 2025/26 validation accuracy; ties broken by macro F1, then grid order",
               "test_season": TEST_SEASON, "test_matches": int(len(test)),
               "test_first_date": str(test.Date.min().date()), "test_last_date": str(test.Date.max().date()),
               "expanding_blocks": block_info, "runs": {}}

    for run in ("expanding", "fixed"):
        res = {}
        for name, p in best.items():
            probs = np.zeros((len(test), 3))
            if run == "fixed":
                _, pr = fit_predict_proba(name, p, hist[FEATURE_COLS], hist.y, test[FEATURE_COLS])
                probs[:] = pr
            else:
                for ds in blocks:
                    start = pd.Timestamp(ds[0])
                    trn = data[data.Date < start]
                    mask = test.Date.isin(ds).to_numpy()
                    _, pr = fit_predict_proba(name, p, trn[FEATURE_COLS], trn.y, test.loc[mask, FEATURE_COLS])
                    probs[mask] = pr
            pred = [CLASSES[i] for i in probs.argmax(1)]
            key = f"{run}:{name}"
            per_match[f"{key}:pH"] = probs[:, 0]; per_match[f"{key}:pD"] = probs[:, 1]; per_match[f"{key}:pA"] = probs[:, 2]
            per_match[f"{key}:pred"] = pred
            res[name] = metrics(test.FTR.tolist(), pred)
        res["Baseline: always home win"] = metrics(test.FTR.tolist(), ["H"] * len(test))
        res["Baseline: bookmaker favourite"] = metrics(test.FTR.tolist(), test.BookPick.tolist())
        summary["runs"][run] = res
    summary["bookmaker_tie_rule"] = "Reciprocal of AvgH, AvgD, AvgA normalised to sum to 1; the highest wins; if two are equal the first in the order H, D, A is taken."
    summary["bookmaker_ties_in_test"] = int(test.BookTie.sum())
    summary["bookmaker_ties_all_seasons"] = int(data.BookTie.sum())
    per_match.to_csv(RESULTS / "test_predictions_2026_27.csv", index=False)
    (RESULTS / "metrics.json").write_text(json.dumps(summary, indent=2, default=float))

    rows = []
    for run, res in summary["runs"].items():
        for name, mt in res.items():
            rows.append({"run": run, "model": name, **{k: v for k, v in mt.items() if not isinstance(v, (dict, list))}})
    pd.DataFrame(rows).to_csv(RESULTS / "metrics_summary.csv", index=False)
    cm_rows = []
    for run, res in summary["runs"].items():
        for name, mt in res.items():
            for a, row in zip(CLASSES, mt["confusion_matrix_rows_actual_HDA_cols_predicted_HDA"]):
                cm_rows.append({"run": run, "model": name, "actual": a, "pred_H": row[0], "pred_D": row[1], "pred_A": row[2]})
    pd.DataFrame(cm_rows).to_csv(RESULTS / "confusion_matrices.csv", index=False)

    # ---- 3. final models on every completed match (used by the app) ----
    final = {}
    for name, p in best.items():
        mdl = make(name, p); mdl.fit(data[FEATURE_COLS], data.y); final[name] = mdl
        joblib.dump(mdl, MODELS / (name.lower().replace(" ", "_") + ".joblib"))
    imp = pd.DataFrame({"feature": FEATURE_COLS,
                        "random_forest_importance": final["Random Forest"].feature_importances_,
                        "xgboost_importance_gain": final["XGBoost"].feature_importances_})
    imp.to_csv(RESULTS / "feature_importance.csv", index=False)
    lr = final["Logistic Regression"].named_steps["lr"]
    coef = pd.DataFrame(lr.coef_.T, columns=[f"coef_{CLASSES[int(c)]}" for c in lr.classes_]); coef.insert(0, "feature", FEATURE_COLS)
    coef.to_csv(RESULTS / "lr_coefficients.csv", index=False)
    json.dump({"trained_on_matches": int(len(data)), "trained_up_to": str(data.Date.max().date()), "params": best,
               "feature_columns": FEATURE_COLS, "class_order": CLASSES}, open(MODELS / "model_info.json", "w"), indent=2)

    # ---- 4. upcoming fixtures ----
    fx = pd.read_csv(RAW / "fixtures_all.csv", encoding="utf-8-sig")
    fx = fx[fx.Div == "D1"].copy()
    fx["Date"] = pd.to_datetime(fx["Date"], format="%d/%m/%Y")
    fx = fx[fx.Date > data.Date.max()]
    fx["Season"] = TEST_SEASON
    up = []
    if len(fx):
        Xf = build_features(data, fx[["Date", "Season", "HomeTeam", "AwayTeam"]])
        now = datetime.datetime.now().isoformat(timespec="seconds")
        for name, mdl in final.items():
            pr = mdl.predict_proba(Xf[FEATURE_COLS])
            for (_, f), p in zip(fx.iterrows(), pr):
                up.append({"fixture_date": str(f.Date.date()), "kickoff": f.Time, "home": f.HomeTeam, "away": f.AwayTeam,
                           "pH": round(float(p[0]), 4), "pD": round(float(p[1]), 4), "pA": round(float(p[2]), 4),
                           "model": name, "updated": now})
        pd.concat([fx[["Date", "HomeTeam", "AwayTeam"]].reset_index(drop=True), Xf], axis=1).to_csv(RESULTS / "upcoming_features.csv", index=False)
    pd.DataFrame(up).to_csv(RESULTS / "upcoming_predictions.csv", index=False)
    print("upcoming rows", len(up))

    # print compact table
    for run, res in summary["runs"].items():
        print("==", run)
        for name, mt in res.items():
            print(f"{name:32s} acc={mt['accuracy']:.4f} ({mt['correct']}/{mt['n']}) P={mt['precision_macro']:.3f} R={mt['recall_macro']:.3f} F1={mt['f1_macro']:.3f} pred={mt['predicted_counts']}")


if __name__ == "__main__":
    main()
