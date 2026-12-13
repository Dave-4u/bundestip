"""Loads the prediction records into the local backend database (SQLite file)."""
import csv, json, sqlite3, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
DB = HERE / "bundestip.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fixture_date TEXT NOT NULL,
    kickoff TEXT,
    home TEXT NOT NULL,
    away TEXT NOT NULL,
    p_home REAL NOT NULL,
    p_draw REAL NOT NULL,
    p_away REAL NOT NULL,
    model TEXT NOT NULL,
    updated TEXT NOT NULL,
    UNIQUE (fixture_date, home, away, model)
);
CREATE TABLE IF NOT EXISTS model_info (
    model TEXT PRIMARY KEY,
    test_matches INTEGER, test_accuracy REAL, test_f1_macro REAL,
    evaluation TEXT, trained_on_matches INTEGER, trained_up_to TEXT, is_default INTEGER
);
"""


def main(csv_path=BASE / "results" / "upcoming_predictions.csv"):
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    n = 0
    with open(csv_path, newline="") as f:
        for r in csv.DictReader(f):
            con.execute("""INSERT INTO predictions (fixture_date, kickoff, home, away, p_home, p_draw, p_away, model, updated)
                           VALUES (?,?,?,?,?,?,?,?,?)
                           ON CONFLICT(fixture_date, home, away, model) DO UPDATE SET
                           p_home=excluded.p_home, p_draw=excluded.p_draw, p_away=excluded.p_away,
                           kickoff=excluded.kickoff, updated=excluded.updated""",
                        (r["fixture_date"], r["kickoff"], r["home"], r["away"], float(r["pH"]), float(r["pD"]), float(r["pA"]), r["model"], r["updated"]))
            n += 1
    m = json.load(open(BASE / "results" / "metrics.json"))
    info = json.load(open(BASE / "models" / "model_info.json"))
    exp = m["runs"]["expanding"]
    models = ["Logistic Regression", "Random Forest", "XGBoost"]
    default = max(models, key=lambda k: (exp[k]["accuracy"], exp[k]["f1_macro"]))
    for k in models:
        con.execute("INSERT OR REPLACE INTO model_info VALUES (?,?,?,?,?,?,?,?)",
                    (k, exp[k]["n"], exp[k]["accuracy"], exp[k]["f1_macro"], "expanding window on completed 2026/27 matches",
                     info["trained_on_matches"], info["trained_up_to"], int(k == default)))
    con.commit(); con.close()
    print(f"loaded {n} prediction rows into {DB}; default model = {default}")


if __name__ == "__main__":
    main(*sys.argv[1:])
