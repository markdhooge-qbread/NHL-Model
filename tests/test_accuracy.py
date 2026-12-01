import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fixtures as F  # noqa: E402
from backtests import accuracy as acc  # noqa: E402
from backtests import data  # noqa: E402


def synthetic_skaters(tg, seed=0):
    """Six skaters per team, a row per game and situation, shaped like MoneyPuck's skater game-by-game files."""
    rng = np.random.default_rng(seed)
    rows = []
    games = tg[tg["situation"] == "all"][["gameId", "playerTeam", "gameDate", "season"]].drop_duplicates()
    for g in games.itertuples():
        for i in range(6):
            pid = 8480000 + hash(g.playerTeam) % 1000 * 10 + i
            g_ = int(rng.poisson(0.3))
            for sit, share in (("all", 1.0), ("5on5", 0.82), ("5on4", 0.12)):
                rows.append({"playerId": pid, "season": g.season, "name": f"{g.playerTeam} S{i}", "gameId": g.gameId,
                             "playerTeam": g.playerTeam, "gameDate": g.gameDate, "position": "C" if i < 4 else "D",
                             "situation": sit, "icetime": 18 * 60 * share, "I_F_shotsOnGoal": int(rng.poisson(2 * share)),
                             "I_F_xGoals": 0.3 * share, "I_F_primaryAssists": int(rng.poisson(0.2 * share)),
                             "I_F_secondaryAssists": 0, "I_F_goals": g_ if sit == "all" else 0,
                             "I_F_points": g_ if sit == "all" else 0})
    return pd.DataFrame(rows)


def test_skaters_asof_uses_only_earlier_games():
    tg, _, _ = F.synthetic_season(season=2026, days=20, seed=1)
    sg = synthetic_skaters(tg)
    d = "2026-10-18"
    t = acc.skaters_asof(sg, d)
    prior = sg[(sg["gameDate"] < 20261018) & (sg["situation"] == "all")]
    assert t[t["situation"] == "all"]["games_played"].sum() == len(prior)
    assert {"team", "games_played", "icetime", "I_F_shotsOnGoal", "I_F_xGoals", "position"} <= set(t.columns)


def test_accuracy_end_to_end(tmp_path, monkeypatch):
    tg, gg, res = F.synthetic_season(season=2026, days=40, seed=3)
    sg = synthetic_skaters(tg)
    monkeypatch.setattr(data, "nhl_results", lambda season, today=None: res)
    monkeypatch.setattr(data, "team_games", lambda seasons, refresh=False: tg)
    monkeypatch.setattr(data, "goalie_games", lambda seasons, refresh=False: gg)
    monkeypatch.setattr(acc, "skater_games", lambda season: sg)
    g, p = acc.run(2026, n_sims=300, min_gp=3, today=None)
    assert len(g) > 10 and len(p) > 100
    assert g["a_5v5xg"].notna().all() and g["proj_a_sog"].notna().any()
    out = tmp_path / "acc"
    acc.write_report(g, p, "2026-11-01", str(out), 300, 3)
    text = (out / "README.md").read_text()
    for h in ("Game flow", "Player stats", "Player prop calibration", "Recent nights"):
        assert h in text
