"""Step 3: feature engineering. The 11 team statistics from earlier matches only.

Statistics 1-10 for each club (season based ones restart every season):
  1 mp        matches played this season (count)
  2 w         wins per match played this season
  3 d         draws per match played this season
  4 l         losses per match played this season
  5 gs        goals scored per match played this season
  6 gc        goals conceded per match played this season
  7 gd        goal difference per match played this season
  8 home_ppg  points per home match this season
  9 away_ppg  points per away match this season
 10 form5     points from the last 5 league matches (may cross seasons; fewer if fewer exist; 0 if none)
Statistic 11, h2h: average points earned by the home club in all earlier league meetings
between the two clubs (either venue, any earlier season in the data); 1 if never met.
Any division by zero gives 0. Only matches with Date strictly before the fixture date are used,
so matches on the same day never see each other.
"""
from collections import defaultdict, deque
import numpy as np
import pandas as pd
from common import STAT_NAMES

FEATURE_COLS = [f"home_{s}" for s in STAT_NAMES] + [f"away_{s}" for s in STAT_NAMES] + [f"diff_{s}" for s in STAT_NAMES] + ["h2h"]


def pts(gf, ga):
    return 3 if gf > ga else (1 if gf == ga else 0)


def _team_vector(t):
    mp = t["mp"]
    r = lambda x: x / mp if mp else 0.0
    return {
        "mp": float(mp), "w": r(t["w"]), "d": r(t["d"]), "l": r(t["l"]),
        "gs": r(t["gs"]), "gc": r(t["gc"]), "gd": r(t["gs"] - t["gc"]),
        "home_ppg": t["hp"] / t["hm"] if t["hm"] else 0.0,
        "away_ppg": t["ap"] / t["am"] if t["am"] else 0.0,
    }


def _row(hv, av, hform, aform, h2h):
    row = {}
    hv = dict(hv, form5=float(hform)); av = dict(av, form5=float(aform))
    for s in STAT_NAMES:
        row[f"home_{s}"] = hv[s]; row[f"away_{s}"] = av[s]; row[f"diff_{s}"] = hv[s] - av[s]
    row["h2h"] = h2h
    return row


def build_features(matches, fixtures):
    """Fast incremental version. matches: completed matches (Date, Season, HomeTeam, AwayTeam, FTHG, FTAG).
    fixtures: rows (Date, Season, HomeTeam, AwayTeam) to build features for. Returns DataFrame aligned to fixtures."""
    m = matches.sort_values("Date", kind="mergesort")
    fx = fixtures.reset_index(drop=True)
    order = np.argsort(fx["Date"].to_numpy(), kind="mergesort")
    blank = lambda: {"mp": 0, "w": 0, "d": 0, "l": 0, "gs": 0, "gc": 0, "hp": 0, "hm": 0, "ap": 0, "am": 0}
    season_tab = defaultdict(lambda: defaultdict(blank))
    form = defaultdict(lambda: deque(maxlen=5))
    h2h = defaultdict(list)  # (team, opp) -> points list for team
    mi, mrows = 0, list(m[["Date", "Season", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]].itertuples(index=False))
    out = [None] * len(fx)
    for idx in order:
        f = fx.iloc[idx]
        while mi < len(mrows) and mrows[mi].Date < f["Date"]:
            d, s, h, a, hg, ag = mrows[mi]
            hp, ap = pts(hg, ag), pts(ag, hg)
            for team, gf, ga, p, home in ((h, hg, ag, hp, True), (a, ag, hg, ap, False)):
                t = season_tab[s][team]
                t["mp"] += 1; t["gs"] += gf; t["gc"] += ga
                t["w"] += p == 3; t["d"] += p == 1; t["l"] += p == 0
                if home: t["hp"] += p; t["hm"] += 1
                else: t["ap"] += p; t["am"] += 1
                form[team].append(p)
            h2h[(h, a)].append(hp); h2h[(a, h)].append(ap)
            mi += 1
        s, h, a = f["Season"], f["HomeTeam"], f["AwayTeam"]
        hv = _team_vector(season_tab[s][h]); av = _team_vector(season_tab[s][a])
        past = h2h[(h, a)]
        out[idx] = _row(hv, av, sum(form[h]), sum(form[a]), float(np.mean(past)) if past else 1.0)
    return pd.DataFrame(out, columns=FEATURE_COLS)


def features_direct(history, date, season, home, away):
    """Slow, independent version used by the leakage test. It recomputes everything from
    'history' with plain pandas filters (no running state)."""
    h_ = history[history["Date"] < date]
    def team(club):
        g = h_[(h_.Season == season) & ((h_.HomeTeam == club) | (h_.AwayTeam == club))]
        t = {"mp": 0, "w": 0, "d": 0, "l": 0, "gs": 0, "gc": 0, "hp": 0, "hm": 0, "ap": 0, "am": 0}
        for r in g.itertuples():
            home = r.HomeTeam == club
            gf, ga = (r.FTHG, r.FTAG) if home else (r.FTAG, r.FTHG)
            p = pts(gf, ga)
            t["mp"] += 1; t["gs"] += gf; t["gc"] += ga
            t["w"] += p == 3; t["d"] += p == 1; t["l"] += p == 0
            if home: t["hp"] += p; t["hm"] += 1
            else: t["ap"] += p; t["am"] += 1
        allg = h_[(h_.HomeTeam == club) | (h_.AwayTeam == club)].sort_values("Date", kind="mergesort").tail(5)
        f5 = sum(pts(r.FTHG, r.FTAG) if r.HomeTeam == club else pts(r.FTAG, r.FTHG) for r in allg.itertuples())
        return _team_vector(t), f5
    hv, hf = team(home); av, af = team(away)
    meet = h_[((h_.HomeTeam == home) & (h_.AwayTeam == away)) | ((h_.HomeTeam == away) & (h_.AwayTeam == home))]
    p = [pts(r.FTHG, r.FTAG) if r.HomeTeam == home else pts(r.FTAG, r.FTHG) for r in meet.itertuples()]
    return _row(hv, av, hf, af, float(np.mean(p)) if p else 1.0)
