import numpy as np
import pandas as pd

from model_core import PROP_P_CAP, line_probs, prop_pick_probs


def test_small_sample_is_skipped():
    assert prop_pick_probs(0.0, 0.5, 1) is None
    assert prop_pick_probs(0.5, 0.5, 4) is None


def test_zero_projection_is_capped():
    over, under, push = prop_pick_probs(0.0, 0.5, 20)
    assert under == PROP_P_CAP and over == 0.0 and push == 0.0


def test_normal_projection_unchanged():
    assert prop_pick_probs(0.34, 0.5, 32) == line_probs(0.34, 0.5)



def test_points_shrink_toward_position_average():
    from model_core import Model
    from tests import fixtures as fx
    sk = fx.skaters_df()
    sk["I_F_goals"] = sk["I_F_xGoals"]
    # one forward with a single scoreless game: his projection should sit near the forward average, not at 0
    new = sk[sk["playerId"] == sk["playerId"].iloc[0]].copy()
    new["playerId"], new["name"], new["games_played"] = 9999999, "One Game", 1
    for c in ("I_F_xGoals", "I_F_goals", "I_F_primaryAssists", "I_F_secondaryAssists", "I_F_shotsOnGoal"):
        new[c] = 0.0
    sk = pd.concat([sk, new], ignore_index=True)
    teams, goalies = fx.teams_df(), fx.goalies_df()
    m = Model(teams, goalies, sk, set(), n_sims=200)
    m0 = Model(teams, goalies, sk, set(), params={"pts_prior_games": 0}, n_sims=200)
    one = m.project_skaters("TOR", "BOS", True, 0.0).set_index("name").loc["One Game"]
    assert m0.project_skaters("TOR", "BOS", True, 0.0).set_index("name").loc["One Game", "pts"] == 0
    f_avg = m.position_points_pg()["F"]
    assert 0.7 * f_avg < one["pts"] < f_avg
    assert abs(one["pt_p"] - (1 - np.exp(-one["pts"])) * 100) < 1e-9
