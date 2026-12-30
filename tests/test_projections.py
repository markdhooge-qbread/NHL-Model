import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fixtures as F  # noqa: E402
from model_core import Model, add_prior_season  # noqa: E402

STATS = ["I_F_xGoals", "I_F_goals", "I_F_primaryAssists", "I_F_secondaryAssists", "I_F_shotsOnGoal"]


def skaters(gp=20, scale=1.0):
    """Fixture skaters plus 'Test Guy' (TOR forward) with gp games at `scale` x an average line."""
    sk = F.skaters_df()
    sk["I_F_goals"] = sk["I_F_xGoals"]
    new = sk[sk["playerId"] == sk["playerId"].iloc[0]].copy()
    assert new["team"].iloc[0] == "TOR"
    for c in STATS + ["icetime"]:
        new[c] *= gp / 20
    for c in STATS:
        new[c] *= scale
    new["playerId"], new["name"], new["games_played"] = 9999999, "Test Guy", gp
    return pd.concat([sk, new], ignore_index=True)


def project(sk, goalie=0.0, b2b=(), home=True):
    m = Model(F.teams_df(), F.goalies_df(), sk, set(b2b), n_sims=50)
    return m.project_skaters("TOR", "BOS", home, goalie).set_index("name").loc["Test Guy"]


def test_one_scoreless_game_projects_near_average_not_zero():
    r = project(skaters(gp=1, scale=0.0))
    avg = project(skaters(gp=20, scale=1.0))
    for c in ("sog", "xg", "pts"):
        assert 0.3 * avg[c] < r[c] < 1.7 * avg[c]
    assert abs(r["pt_p"] - (1 - np.exp(-r["pts"])) * 100) < 1e-9


def test_more_games_mean_more_trust():
    cold = [project(skaters(gp=g, scale=0.2))["pts"] for g in (2, 20, 60)]
    assert cold[0] > cold[1] > cold[2] > 0


def test_last_season_moves_the_projection():
    sk = skaters(gp=5, scale=0.0)
    last = sk[sk["playerId"] == 9999999].copy()
    last["icetime"] = 80 * 18 * 60.0
    for c in STATS:
        last[c] = 80 * 5.0
    none, star = project(sk), project(add_prior_season(sk, last))
    for c in ("sog", "xg", "pts"):
        assert star[c] > none[c]


def test_add_prior_season_keeps_rows_and_fills_missing():
    sk = skaters()
    out = add_prior_season(sk, sk[sk["playerId"] == 9999999])
    assert len(out) == len(sk) and out["playerId"].tolist() == sk["playerId"].tolist()
    assert (out.loc[out["playerId"] != 9999999, "prior_icetime"] == 0).all()
    assert len(add_prior_season(out, sk).columns) == len(out.columns)  # safe to run twice


def test_matchup_directions():
    sk = skaters()
    base = project(sk)
    assert project(sk, goalie=0.6)["xg"] < base["xg"] and project(sk, goalie=0.6)["pts"] < base["pts"]
    assert project(sk, b2b=["TOR"])["sog"] < base["sog"]
    assert project(sk, home=False)["pts"] < base["pts"]


def test_missing_goals_column_still_works():
    r = project(skaters().drop(columns="I_F_goals"))
    assert r["xg"] > 0 and r["pts"] > 0


def test_pp_minutes():
    m = Model(F.teams_df(), F.goalies_df(), F.skaters_df(), set(), n_sims=50)
    assert m.pp_minutes(3.3, 3.3, 0) == pytest.approx(4.05)
    assert m.pp_minutes(4.3, 3.3, 1) == pytest.approx(4.72)
    assert m.pp_minutes(99, 99, 1) == 7.5 and m.pp_minutes(0, 0, 0) == 2.5
