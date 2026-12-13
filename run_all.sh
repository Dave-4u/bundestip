#!/usr/bin/env bash
# Runs the whole BundesTip pipeline in order. Use from the bundestip_system folder.
set -e
cd "$(dirname "$0")/src"
PY=../venv/bin/python
$PY ingest.py            # 1. download season files (keeps local copy if download fails)
$PY preprocess.py        # 2. clean, standardise, sort; data_summary.json
$PY build_features.py    # 3. 11 statistics + leakage test
$PY train_evaluate.py    # 4. tuning, expanding + fixed evaluation, baselines, final models, upcoming predictions
$PY make_figures.py      # 5. figures at 300 dpi
cd ../backend && $PY load_predictions.py   # 6. store predictions in the local backend
echo "Start the backend with: cd backend && ../venv/bin/python server.py 8000"
