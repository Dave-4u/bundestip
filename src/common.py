"""Shared paths and constants for BundesTip."""
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"
PROC = BASE / "data" / "processed"
MODELS = BASE / "models"
RESULTS = BASE / "results"
FIGURES = BASE / "figures"
for p in (RAW, PROC, MODELS, RESULTS, FIGURES):
    p.mkdir(parents=True, exist_ok=True)

SEED = 42
# Season code -> (label, source URL). Bundesliga first division (D1) only.
SEASONS = {
    "2425": ("2024/25", "https://www.football-data.co.uk/mmz4281/2425/D1.csv"),
    "2526": ("2025/26", "https://www.football-data.co.uk/mmz4281/2526/D1.csv"),
    "2627": ("2026/27", "https://www.football-data.co.uk/mmz4281/2627/D1.csv"),
}
FIXTURES_URL = "https://www.football-data.co.uk/fixtures.csv"
TEST_SEASON = "2026/27"
CLASSES = ["H", "D", "A"]

# Team-name standardisation. Keys are spellings seen in source files, values the
# single name used inside BundesTip. Filled after checking the three files: every
# club already uses one spelling across the files, so only whitespace is trimmed.
TEAM_ALIASES = {}

STAT_NAMES = ["mp", "w", "d", "l", "gs", "gc", "gd", "home_ppg", "away_ppg", "form5"]
