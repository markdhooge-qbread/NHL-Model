"""Pregame inputs for testing starting-goalie information, so rating changes can be tested offline.

    python -m backtests.lineup_data --seasons 2022 2023 2024 2025 2026

Writes to backtests/results/lineups/ :
  * games.csv.gz     one row per game: both teams' projected goals WITHOUT a goalie term (data before that day only),
                     the OT share and the result.
  * goalies.csv.gz   every goalie game (ice time, expected and actual goals against).
  * named.csv.gz     starters as published by DailyFaceoff and ESPN for each game, with DailyFaceoff's time stamp.
                     Both show the page's last state, not what it said at a given hour.
"""
import argparse
import datetime
import json
import os
import re
import sys
import time

import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from backtests import asof, data  # noqa: E402
from model_core import Model  # noqa: E402

OUT = os.path.join(ROOT, "backtests", "results", "lineups")
ZERO = {"adj60": 0.0}


def base_games(season, today):
    results = data.nhl_results(season, today)
    tg = data.team_games([season])
    played = {d: set(x["away"]) | set(x["home"]) for d, x in results.groupby("date")}
    rows = []
    for ds, day in results.groupby("date", sort=True):
        teams = asof.teams_asof(tg, ds)
        if teams.empty:
            continue
        prev = (datetime.date.fromisoformat(ds) - datetime.timedelta(days=1)).isoformat()
        gp = teams[teams["situation"] == "all"].set_index("team")["games_played"]
        m = Model(teams, None, asof.empty_skaters(), played.get(prev, set()), n_sims=1)
        for r in day.itertuples():
            a, h = m.to_mp(r.away), m.to_mp(r.home)
            if a not in gp.index or h not in gp.index:
                continue
            try:
                s = m.simulate_game(r.away, r.home, ZERO, ZERO)
            except (ValueError, IndexError, KeyError, ZeroDivisionError):
                continue
            ra, rh = s["a_5v5"], s["h_5v5"]
            rows.append({"season": season, "date": ds, "id": int(r.id), "away": a, "home": h, "a_nhl": r.away, "h_nhl": r.home,
                         "gp_min": int(min(gp[a], gp[h])), "a_base": s["a_5v5"] + s["a_pp"] + m.p["other_a"],
                         "h_base": s["h_5v5"] + s["h_pp"] + m.p["other_h"],
                         "ot_a": m.p["ot_xg_weight"] * ra / (ra + rh) + m.p["ot_base"],
                         "a_b2b": s["a_b2b"], "h_b2b": s["h_b2b"],
                         "a_goals": r.a_goals, "h_goals": r.h_goals, "last": r.last})
    return rows


def fetch(url):
    for i in range(3):
        try:
            r = requests.get(url, headers=data.HEADERS, timeout=25)
            if r.ok:
                return r
        except requests.RequestException:
            pass
        time.sleep(3 * (i + 1))
    return None


def named_starters(dates, espn_from):
    rows = []
    for ds in dates:
        f = data._path("named", f"{ds}.json")
        if os.path.exists(f):
            rows += json.load(open(f))
            continue
        day = []
        r = fetch(f"https://www.dailyfaceoff.com/starting-goalies/{ds}")
        m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', r.text, re.S) if r else None
        for g in (json.loads(m.group(1))["props"]["pageProps"].get("data") or []) if m else []:
            for s in ("away", "home"):
                day.append({"src": "dfo", "date": ds, "team": g[f"{s}TeamName"], "goalie": g.get(f"{s}GoalieName"),
                            "status": g.get(f"{s}NewsStrengthName"), "at": g.get(f"{s}NewsCreatedAt"), "start": g.get("dateGmt")})
        if ds >= espn_from:
            r = fetch("https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/scoreboard?dates=" + ds.replace("-", ""))
            for ev in r.json().get("events", []) if r else []:
                for c in ev["competitions"][0]["competitors"]:
                    for p in c.get("probables", [])[:1]:
                        day.append({"src": "espn", "date": ds, "team": c["team"]["displayName"], "start": ev["date"],
                                    "goalie": (p.get("athlete") or {}).get("displayName"),
                                    "status": (p.get("status") or {}).get("name"), "at": None})
        if day:
            json.dump(day, open(f, "w"))
        rows += day
        time.sleep(0.5)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seasons", type=int, nargs="+", default=[2022, 2023, 2024, 2025, 2026])
    a = ap.parse_args(argv)
    today, cur = datetime.date.today(), max(a.seasons)
    os.makedirs(OUT, exist_ok=True)
    data.team_games(a.seasons, refresh=True)
    g = pd.DataFrame([r for s in a.seasons for r in base_games(s, today)])
    g.to_csv(os.path.join(OUT, "games.csv.gz"), index=False, float_format="%.4f")
    print(len(g), "games", flush=True)
    dates = sorted(g[g["season"] >= cur - 1]["date"].unique())
    n = pd.DataFrame(named_starters(dates, espn_from=f"{cur}-10-01"))
    n.to_csv(os.path.join(OUT, "named.csv.gz"), index=False)
    print(len(n), "named starters", flush=True)
    gg = pd.concat([data.goalie_games([s], refresh=(s == cur)) for s in a.seasons])
    gg.to_csv(os.path.join(OUT, "goalies.csv.gz"), index=False)
    print(len(gg), "goalie games", flush=True)


if __name__ == "__main__":
    main()
