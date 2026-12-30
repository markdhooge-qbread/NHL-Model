"""Pregame inputs and actual results for every skater and team game, so projection changes can be tested offline.

    python -m backtests.props_data --seasons 2024 2025 2026

Writes two compressed CSVs to backtests/results/accuracy/ :
  * props_players.csv.gz  one row per skater game: season-to-date, last-10-game and prior-season totals from
                          games BEFORE that day, plus what he did in the game.
  * props_teams.csv.gz    one row per team game: the team's season-to-date totals before that day, its
                          assumed and actual goalie rating, and the actual game numbers.
Nothing from the game itself or later is in a pregame column.
"""
import argparse
import datetime
import os
import time

import numpy as np
import pandas as pd

from backtests import accuracy, asof, data
from model_core import Model

SITS = {"all": "all", "5on5": "ev", "5on4": "pp"}
STATS = {"icetime": "toi", "I_F_shotsOnGoal": "sog", "I_F_xGoals": "xg", "I_F_goals": "g",
         "I_F_primaryAssists": "a1", "I_F_secondaryAssists": "a2"}


def load_skaters(seasons):
    """Skater game rows for the seasons and the one before, one request at a time (cached)."""
    want = set(seasons) | {min(seasons) - 1}
    ids = sorted({p for s in seasons for p in accuracy.skater_ids(s)})
    current = set(accuracy.skater_ids(max(seasons)))
    print(f"{len(ids)} skaters", flush=True)
    frames, bad = [], 0
    for i, pid in enumerate(ids):
        f = data._path("mp", "skaters", f"{pid}.csv")
        old = os.path.exists(f) and time.time() - os.path.getmtime(f) > 6 * 3600
        if not os.path.exists(f) or (old and pid in current):
            try:
                r = data._get(f"{data.MP}/careers/gameByGame/regular/skaters/{pid}.csv")
            except Exception as e:
                print(f"  skater {pid}: {e}", flush=True)
                r = None
            if r is None:
                bad += 1
                continue
            with open(f, "w") as fh:
                fh.write(r.text)
            time.sleep(0.4)
        try:
            g = pd.read_csv(f, usecols=lambda c: c in accuracy.SK_COLS)
        except (pd.errors.EmptyDataError, ValueError):
            bad += 1
            continue
        frames.append(g[g["season"].isin(want) & g["situation"].isin(list(SITS))])
        if i % 100 == 0:
            print(f"  skaters {i}/{len(ids)}", flush=True)
    print(f"skater files missing or unreadable: {bad}", flush=True)
    return pd.concat(frames, ignore_index=True)


def player_table(sg, seasons):
    base = sg[(sg["situation"] == "all") & (sg["icetime"] > 0)]
    base = base[["playerId", "name", "position", "season", "gameId", "gameDate", "playerTeam"]].drop_duplicates(["playerId", "gameId"])
    for sit, tag in SITS.items():
        s = sg[sg["situation"] == sit].drop_duplicates(["playerId", "gameId"])
        s = s[["playerId", "gameId"] + list(STATS)].rename(columns={k: f"{tag}_{v}" for k, v in STATS.items()})
        base = base.merge(s, on=["playerId", "gameId"], how="left")
    cols = [f"{t}_{v}" for t in SITS.values() for v in STATS.values()]
    base[cols] = base[cols].fillna(0.0)
    for t in SITS.values():
        base[f"{t}_toi"] /= 60.0
    base = base.sort_values(["playerId", "gameDate", "gameId"]).reset_index(drop=True)
    g = base.groupby(["playerId", "season"])
    out = base.copy()
    out["gp"] = g.cumcount()
    cum = g[cols].cumsum() - base[cols]
    out[[f"s_{c}" for c in cols]] = cum.values
    for n in (10,):  # last n games this season, before this one
        prev = cum - (cum.groupby([base["playerId"], base["season"]]).shift(n).fillna(0.0))
        out[[f"l{n}_{c}" for c in cols]] = prev.values
    tot = base.groupby(["playerId", "season"])[cols].sum()
    tot["gp"] = base.groupby(["playerId", "season"]).size()
    tot = tot.reset_index()
    tot["season"] += 1
    tot = tot.rename(columns={c: f"p_{c}" for c in cols + ["gp"]})
    out = out.merge(tot, on=["playerId", "season"], how="left")
    pc = [c for c in out.columns if c.startswith("p_")]
    out[pc] = out[pc].fillna(0.0)
    return out[out["season"].isin(seasons)]


def team_table(seasons, today):
    tg_all = data.team_games(seasons, refresh=True)
    rows = []
    for season in seasons:
        res = data.nhl_results(season, today)
        tg = tg_all[tg_all["season"] == season]
        gg = data.goalie_games([season], refresh=(season == max(seasons)))
        starters = asof.actual_starters(gg)
        idx = tg.set_index(["gameId", "playerTeam", "situation"]).sort_index()
        played = {d: set(x["away"]) | set(x["home"]) for d, x in res.groupby("date")}
        for ds, day in res.groupby("date", sort=True):
            teams = asof.teams_asof(tg, ds)
            if teams.empty:
                continue
            m = Model(teams, asof.goalies_asof(gg, ds), asof.empty_skaters(), set(), n_sims=10)
            pre = teams.set_index(["team", "situation"])
            prev = (datetime.date.fromisoformat(ds) - datetime.timedelta(days=1)).isoformat()
            for r in day.itertuples():
                for team, opp, home in ((r.away, r.home, 0), (r.home, r.away, 1)):
                    mp = m.to_mp(team)
                    if (mp, "all") not in pre.index:
                        continue
                    sid = starters.get((int(r.id), mp))
                    row = {"season": season, "date": ds, "gameId": int(r.id), "team": mp, "opp": m.to_mp(opp), "home": home,
                           "b2b": int(team in played.get(prev, set())), "last": r.last,
                           "goals": r.h_goals if home else r.a_goals,
                           "gsax_assumed": m.get_goalie(team)["adj60"],
                           "gsax_actual": m.get_goalie(team, goalie_id=sid)["adj60"] if sid else np.nan,
                           "gp": int(pre.loc[(mp, "all"), "games_played"])}
                    for sit in ("all", "5on5", "5on4", "4on5"):
                        for c in asof.TEAM_SUM:
                            if (mp, sit) in pre.index:
                                row[f"s_{sit}_{c}"] = pre.loc[(mp, sit), c]
                            try:
                                row[f"x_{sit}_{c}"] = float(np.ravel(idx.loc[(int(r.id), mp, sit), c])[0])
                            except KeyError:
                                pass
                    rows.append(row)
        print(f"{season}: {len(rows)} team games", flush=True)
    return pd.DataFrame(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seasons", type=int, nargs="+", default=[2024, 2025, 2026])
    ap.add_argument("--out", default=accuracy.OUT)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    t = team_table(a.seasons, datetime.date.today())
    t.round(3).to_csv(os.path.join(a.out, "props_teams.csv.gz"), index=False)
    p = player_table(load_skaters(a.seasons), a.seasons)
    p.round(3).to_csv(os.path.join(a.out, "props_players.csv.gz"), index=False)
    print(f"{len(t)} team games, {len(p)} skater games", flush=True)


if __name__ == "__main__":
    main()
