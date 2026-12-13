"""Step 5: figures for the report (PNG, 300 dpi)."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse
from common import RESULTS, FIGURES, CLASSES

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
DPI = 300
NICE = {"mp": "matches played", "w": "wins per match", "d": "draws per match", "l": "losses per match",
        "gs": "goals scored per match", "gc": "goals conceded per match", "gd": "goal difference per match",
        "home_ppg": "home points per match", "away_ppg": "away points per match", "form5": "recent form (last 5)"}
LBL = {"H": "Home win", "D": "Draw", "A": "Away win"}
GREYS = ["#4d4d4d", "#9e9e9e", "#d0d0d0"]


def nice(f):
    if f == "h2h":
        return "Head-to-head (home club points)"
    side, stat = f.split("_", 1)
    return {"home": "Home club ", "away": "Away club ", "diff": "Difference in "}[side] + NICE[stat]


def save(fig, name):
    fig.tight_layout(); fig.savefig(FIGURES / name, dpi=DPI, facecolor="white"); plt.close(fig)


def results_distribution():
    s = json.load(open(RESULTS / "data_summary.json"))
    seasons = [k for k in s if not k.startswith("_")]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    x = np.arange(len(seasons)); w = 0.26
    for i, (k, lab) in enumerate((("home_wins", "Home win"), ("draws", "Draw"), ("away_wins", "Away win"))):
        vals = [s[se][k] for se in seasons]
        b = ax.bar(x + (i - 1) * w, vals, w, label=lab, color=GREYS[i], edgecolor="black", linewidth=0.6)
        for r, se in zip(b, seasons):
            pct = s[se][{"home_wins": "home_win_pct", "draws": "draw_pct", "away_wins": "away_win_pct"}[k]]
            ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 2, f"{int(r.get_height())}\n({pct}%)", ha="center", fontsize=8)
    ax.set_xticks(x, [f"{se}\n({s[se]['matches']} matches)" for se in seasons])
    ax.set_ylabel("Number of matches"); ax.set_title("Match results in each Bundesliga season file")
    ax.set_ylim(0, max(s[se]["home_wins"] for se in seasons) * 1.3); ax.legend(frameon=False)
    save(fig, "fig_results_distribution_per_season.png")


def accuracy_chart(m):
    names = ["Logistic Regression", "Random Forest", "XGBoost", "Baseline: always home win", "Baseline: bookmaker favourite"]
    short = ["Logistic\nregression", "Random\nforest", "XGBoost", "Always\nhome win", "Bookmaker\nfavourite"]
    fig, ax = plt.subplots(figsize=(8, 4.3)); x = np.arange(len(names)); w = 0.38
    for i, (run, lab) in enumerate((("expanding", "Expanding window (refit before each date block)"), ("fixed", "Fixed (trained on 2024/25 and 2025/26 only)"))):
        vals = [100 * m["runs"][run][n]["accuracy"] for n in names]
        b = ax.bar(x + (i - 0.5) * w, vals, w, label=lab, color=GREYS[i * 2 if i else 0], edgecolor="black", linewidth=0.6)
        for r, v in zip(b, vals):
            ax.text(r.get_x() + r.get_width() / 2, v + 0.8, f"{v:.1f}%", ha="center", fontsize=8)
    ax.set_xticks(x, short); ax.set_ylabel("Accuracy (%)"); ax.set_ylim(0, 70)
    ax.set_title(f"Accuracy on the {m['test_matches']} completed 2026/27 matches"); ax.legend(frameon=False, fontsize=8, loc="upper left")
    save(fig, "fig_accuracy_models_vs_baselines.png")


def f1_chart(m):
    names = ["Logistic Regression", "Random Forest", "XGBoost", "Baseline: always home win", "Baseline: bookmaker favourite"]
    short = ["Logistic\nregression", "Random\nforest", "XGBoost", "Always\nhome win", "Bookmaker\nfavourite"]
    fig, ax = plt.subplots(figsize=(8, 4.3)); x = np.arange(len(names)); w = 0.26
    for i, c in enumerate(CLASSES):
        vals = [m["runs"]["expanding"][n][f"f1_{c}"] for n in names]
        b = ax.bar(x + (i - 1) * w, vals, w, label=LBL[c], color=GREYS[i], edgecolor="black", linewidth=0.6)
        for r, v in zip(b, vals):
            ax.text(r.get_x() + r.get_width() / 2, v + 0.01, f"{v:.2f}", ha="center", fontsize=7)
    ax.set_xticks(x, short); ax.set_ylabel("F1-score"); ax.set_ylim(0, 0.85)
    ax.set_title("F1-score for each result (expanding window, 2026/27)"); ax.legend(frameon=False, fontsize=8)
    save(fig, "fig_f1_per_class_expanding.png")


def confusion(m, run):
    names = ["Logistic Regression", "Random Forest", "XGBoost", "Baseline: always home win", "Baseline: bookmaker favourite"]
    for n in names:
        cm = np.array(m["runs"][run][n]["confusion_matrix_rows_actual_HDA_cols_predicted_HDA"])
        fig, ax = plt.subplots(figsize=(4.2, 3.8))
        ax.imshow(cm, cmap="Greys", vmin=0, vmax=max(cm.max(), 1) * 1.6)
        for i in range(3):
            for j in range(3):
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=13)
        ax.set_xticks(range(3), [LBL[c] for c in CLASSES]); ax.set_yticks(range(3), [LBL[c] for c in CLASSES])
        ax.set_xlabel("Predicted result"); ax.set_ylabel("Actual result")
        title = n.replace("Baseline: ", "")
        ax.set_title(f"{title[0].upper() + title[1:]}\n({'expanding window' if run == 'expanding' else 'fixed training'}, {cm.sum()} matches)", fontsize=10)
        for s in ax.spines.values(): s.set_visible(True)
        slug = n.lower().replace("baseline: ", "baseline_").replace(" ", "_")
        save(fig, f"fig_confusion_{run}_{slug}.png")


def importance():
    imp = pd.read_csv(RESULTS / "feature_importance.csv")
    for col, title, fn in (("random_forest_importance", "Random forest: 15 most important inputs", "fig_feature_importance_random_forest.png"),
                           ("xgboost_importance_gain", "XGBoost: 15 most important inputs (gain)", "fig_feature_importance_xgboost.png")):
        t = imp.sort_values(col, ascending=False).head(15)[::-1]
        fig, ax = plt.subplots(figsize=(7.5, 5))
        ax.barh([nice(f) for f in t.feature], t[col], color="#7a7a7a", edgecolor="black", linewidth=0.5)
        ax.set_xlabel("Importance (share of total)"); ax.set_title(title)
        save(fig, fn)
    co = pd.read_csv(RESULTS / "lr_coefficients.csv")
    t = co.reindex(co.coef_H.abs().sort_values(ascending=False).index).head(12)[::-1]
    fig, ax = plt.subplots(figsize=(7.5, 5)); y = np.arange(len(t)); w = 0.27
    for i, c in enumerate(CLASSES):
        ax.barh(y + (i - 1) * w, t[f"coef_{c}"], w, label=LBL[c], color=GREYS[i], edgecolor="black", linewidth=0.5)
    ax.set_yticks(y, [nice(f) for f in t.feature]); ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Coefficient (inputs scaled to mean 0, standard deviation 1)")
    ax.set_title("Logistic regression: 12 largest home-win coefficients"); ax.legend(frameon=False, fontsize=8)
    save(fig, "fig_lr_coefficients.png")


def box(ax, x, y, w, h, text, fs=9, fill="white"):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fill, ec="black", lw=1))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, wrap=True)


def arrow(ax, x1, y1, x2, y2, text=None):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", lw=1.1, color="black"))
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, text, ha="center", va="bottom", fontsize=7.5, style="italic")


def architecture():
    fig, ax = plt.subplots(figsize=(10, 5.2)); ax.set_xlim(0, 10); ax.set_ylim(0, 5.4); ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.25, 1.0), 5.9, 3.9, boxstyle="round,pad=0.02", fc="#f2f2f2", ec="black", ls="--"))
    ax.text(3.2, 4.65, "Computer (Python machine learning part)", ha="center", fontsize=9.5, weight="bold")
    box(ax, 1.4, 3.8, 1.8, 0.8, "Data download\n(season CSV files)")
    box(ax, 3.2, 3.8, 1.5, 0.8, "Cleaning and\nsorting by date")
    box(ax, 5.0, 3.8, 1.6, 0.8, "11 team statistics\n(earlier matches only)")
    box(ax, 5.0, 2.4, 1.6, 0.8, "Three trained models\nLR, RF, XGBoost")
    box(ax, 3.2, 2.4, 1.5, 0.8, "Evaluation and\nbaselines")
    box(ax, 1.4, 2.4, 1.8, 0.8, "Prediction export\n(home, draw, away %)")
    box(ax, 1.4, 1.45, 1.8, 0.6, "Prediction file,\nresults and charts", fs=8)
    arrow(ax, 2.3, 3.8, 2.45, 3.8); arrow(ax, 3.95, 3.8, 4.2, 3.8); arrow(ax, 5.0, 3.4, 5.0, 2.8)
    arrow(ax, 4.2, 2.4, 3.95, 2.4); arrow(ax, 2.45, 2.4, 2.3, 2.4); arrow(ax, 3.2, 2.0, 2.0, 1.6)
    box(ax, 0.9, 5.05, 1.6, 0.5, "Football-Data.co.uk", fs=8, fill="#e6e6e6"); arrow(ax, 1.1, 4.8, 1.3, 4.2)
    box(ax, 7.4, 2.4, 1.7, 1.2, "Local backend\n(stores predictions,\nsends them as JSON)")
    box(ax, 9.1, 2.4, 1.4, 1.2, "BundesTip\nAndroid app\n(Kotlin)")
    arrow(ax, 1.4, 2.0, 1.4, 1.75)
    ax.annotate("", xy=(6.55, 2.0), xytext=(1.4, 1.2), arrowprops=dict(arrowstyle="-|>", lw=1.1, connectionstyle="angle,angleA=0,angleB=90"))
    ax.text(4.0, 0.85, "prediction records sent to the backend", fontsize=7.5, style="italic", ha="center")
    arrow(ax, 8.25, 2.6, 8.4, 2.6); arrow(ax, 8.4, 2.2, 8.25, 2.2)
    ax.text(8.32, 3.1, "request /\nreply", ha="center", fontsize=7, style="italic")
    save(fig, "fig_system_architecture.png")


def dataflow():
    steps = ["Season files from Football-Data.co.uk\n(2024/25, 2025/26, 2026/27)",
             "Keep needed columns, check for missing values,\nfix dates and team names, sort by date",
             "For each fixture, use only matches played before\nits date to work out the 11 statistics",
             "Make the input row: home values, away values,\ntheir differences and head-to-head (31 inputs)",
             "Train models on earlier matches and predict\nthe next block of 2026/27 matches",
             "Compare with real results and the two baselines\n(accuracy, precision, recall, F1)",
             "Train final models on all completed matches and\npredict the upcoming fixtures",
             "Store predictions in the local backend",
             "Android app shows home win, draw and away win chances"]
    fig, ax = plt.subplots(figsize=(6.8, 10)); ax.set_xlim(0, 6); ax.set_ylim(0, len(steps) + 0.4); ax.axis("off")
    for i, s in enumerate(steps):
        y = len(steps) - i - 0.3
        box(ax, 3, y, 5.4, 0.72, s, fs=8.5, fill="#f2f2f2" if i in (0, 8) else "white")
        if i < len(steps) - 1:
            arrow(ax, 3, y - 0.37, 3, y - 0.63)
    save(fig, "fig_data_flow.png")


def usecase():
    fig, ax = plt.subplots(figsize=(9, 5.5)); ax.set_xlim(0, 9); ax.set_ylim(0, 5.5); ax.axis("off")
    ax.add_patch(FancyBboxPatch((2.3, 0.3), 4.4, 4.8, boxstyle="round,pad=0.02", fc="white", ec="black"))
    ax.text(4.5, 4.85, "BundesTip system", ha="center", weight="bold")
    def actor(x, y, name):
        ax.add_patch(Ellipse((x, y + 0.55), 0.3, 0.3, fc="white", ec="black"))
        ax.plot([x, x], [y + 0.4, y - 0.1], "k"); ax.plot([x - 0.25, x + 0.25], [y + 0.25, y + 0.25], "k")
        ax.plot([x, x - 0.2], [y - 0.1, y - 0.45], "k"); ax.plot([x, x + 0.2], [y - 0.1, y - 0.45], "k")
        ax.text(x, y - 0.7, name, ha="center", fontsize=9)
    cases_user = [(4.5, 4.2, "View upcoming fixtures"), (4.5, 3.4, "View home, draw and\naway win chances"), (4.5, 2.6, "Open match details")]
    cases_admin = [(4.5, 1.8, "Update season data\nand retrain models"), (4.5, 1.0, "Store new predictions\nin the backend")]
    for x, y, t in cases_user + cases_admin:
        ax.add_patch(Ellipse((x, y), 3.2, 0.62, fc="#f2f2f2", ec="black")); ax.text(x, y, t, ha="center", va="center", fontsize=8.5)
    actor(1.0, 3.3, "App user"); actor(8.0, 1.5, "Administrator\n(project developer)")
    for x, y, _ in cases_user: ax.plot([1.3, x - 1.6], [3.3, y], "k", lw=0.8)
    for x, y, _ in cases_admin: ax.plot([7.7, x + 1.6], [1.5, y], "k", lw=0.8)
    save(fig, "fig_use_case.png")


def blocks_chart(m):
    b = pd.DataFrame(m["expanding_blocks"])
    pm = pd.read_csv(RESULTS / "test_predictions_2026_27.csv", parse_dates=["Date"])
    fig, ax = plt.subplots(figsize=(8, 4))
    for name, mk, ls in (("Logistic Regression", "o", "-"), ("Random Forest", "s", "--"), ("XGBoost", "^", ":")):
        accs = []
        for r in b.itertuples():
            sel = (pm.Date >= r.first_date) & (pm.Date <= r.last_date)
            accs.append((pm.loc[sel, f"expanding:{name}:pred"] == pm.loc[sel, "FTR"]).mean() * 100)
        ax.plot(b.block, accs, marker=mk, ls=ls, color="black", label=name, lw=1)
    accs = [((pm.loc[(pm.Date >= r.first_date) & (pm.Date <= r.last_date), "BookPick"] == pm.loc[(pm.Date >= r.first_date) & (pm.Date <= r.last_date), "FTR"]).mean() * 100) for r in b.itertuples()]
    ax.plot(b.block, accs, marker="x", color="#888888", label="Bookmaker favourite", lw=1)
    ax.set_xlabel("Date block of the 2026/27 season (in order)"); ax.set_ylabel("Accuracy in block (%)"); ax.set_xticks(b.block)
    ax.set_ylim(0, 105); ax.legend(frameon=False, fontsize=8, ncol=2); ax.set_title("Accuracy in each date block (expanding window)")
    save(fig, "fig_accuracy_by_block.png")


if __name__ == "__main__":
    m = json.load(open(RESULTS / "metrics.json"))
    results_distribution(); accuracy_chart(m); f1_chart(m)
    confusion(m, "expanding"); confusion(m, "fixed")
    importance(); architecture(); dataflow(); usecase(); blocks_chart(m)
    print(sorted(p.name for p in FIGURES.glob("*.png")))
