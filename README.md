# BundesTip system (Bundesliga first division only)

Built and run on 12 December 2026 (WAT). Every number in results/ comes from these scripts.

## Folders
- data/raw: Football-Data.co.uk D1 files. D1_2425.csv and D1_2526.csv (306 matches each), D1_2627.csv (downloaded 12 Dec 2026, 108 completed matches, 28 Aug to 6 Dec 2026), D1_2627_backup_99matches.csv (older copy, 99 matches to 29 Nov; all 99 rows identical in the new file), fixtures_all.csv (site fixtures file; 9 D1 rows for 11 to 13 Dec 2026), ingest_log.json.
- data/processed: matches_clean.csv (720 matches), features.csv (720 rows, 31 inputs).
- src: common.py, ingest.py, preprocess.py, features.py, build_features.py, train_evaluate.py, make_figures.py. run_all.sh runs them in order.
- models: final logistic regression, random forest and XGBoost models (joblib) trained on all 720 matches, plus model_info.json.
- results: data_summary.json, leakage_test.json, tuning_results.csv, metrics.json, metrics_summary.csv, confusion_matrices.csv, test_predictions_2026_27.csv, feature_importance.csv, lr_coefficients.csv, upcoming_predictions.csv, upcoming_features.csv, api_predictions_*.json, system_info.json.
- figures: 300 dpi PNG charts and diagrams.
- backend: load_predictions.py (fills bundestip.db) and server.py (JSON API). Python standard library only (http.server and sqlite3).
- android: Kotlin + Jetpack Compose app (Gradle project). Ready-built debug APK in android/apk/BundesTip-debug.apk.
- screenshots: PNGs rendered by Robolectric from the real app screens with live data from the backend.

## Note on downloads
On this machine, curl and Python's urllib both failed the TLS handshake with football-data.co.uk (the site redirects www to the bare domain; "SSL: UNEXPECTED_EOF_WHILE_READING"). The 2026/27 results file and the fixtures file were therefore fetched with the assistant's HTTP fetch tool (status 200) and saved into data/raw. ingest.py logs the failure and keeps the local copy rather than inventing anything.

## Feature definitions (from proposal Section 4.3 / Table 2)
Statistics 1 to 10 for both clubs; season ones restart each season. Matches played is a count; wins, draws, losses, goals scored, goals conceded and goal difference are per match played; home and away performance are points per home or away match; recent form is points from the last 5 league matches (may cross seasons, fewer if fewer exist, 0 if none). Division by zero gives 0. Head-to-head is the home club's average points in all earlier meetings in the data (either venue), 1 if never met. Only matches dated strictly before the fixture date are used. Input row = 10 home + 10 away + 10 differences + head-to-head = 31 inputs.

## Run
  ./run_all.sh
  cd backend && ../venv/bin/python server.py 8000
  cd android && JAVA_HOME=/workspace/jdk17 ./gradlew assembleDebug testDebugUnitTest   (screenshot tests need the backend running; BUNDESTIP_SHOTS sets the output folder)
The app reads the backend address from android/gradle.properties (bundestipBackendUrl; 10.0.2.2 means the host computer from the Android emulator).

## Test it on your own computer (after git clone)
1. Python backend (Python 3.10 or newer):
   python -m venv venv
   Windows: venv\Scripts\pip install -r requirements.txt    Mac/Linux: venv/bin/pip install -r requirements.txt
   cd backend
   ..\venv\Scripts\python server.py 8000     (Mac/Linux: ../venv/bin/python server.py 8000)
   bundestip.db is already filled, so the API works straight away. Check http://localhost:8000/api/health in a browser; it should show status ok. Predictions are at /api/predictions.
   To rebuild everything from the raw data first, run ./run_all.sh (Git Bash or Mac/Linux).
2. Android app:
   Quick test: install android/apk/BundesTip-debug.apk on an Android emulator (drag it onto the emulator window) while the backend is running.
   Or open the android folder in Android Studio and press Run.
   Real phone: put the phone on the same Wi-Fi as the computer, set bundestipBackendUrl in android/gradle.properties to http://<computer's LAN IP>:8000, rebuild, and allow port 8000 through the firewall.
