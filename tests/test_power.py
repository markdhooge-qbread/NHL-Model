import os
import sys

import numpy as np

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import fixtures as F  # noqa: E402
from model_core import Model, win_prob  # noqa: E402


def test_win_prob_symmetry_and_order():
    assert np.isclose(win_prob(3.0, 3.0), 0.5, atol=1e-6)
    assert np.isclose(win_prob(3.4, 2.8) + win_prob(2.8, 3.4), 1.0, atol=1e-6)
    assert win_prob(3.4, 2.8) > 0.5 > win_prob(2.8, 3.4)


def test_team_rating_pieces_add_up():
    m = Model(F.teams_df(), F.goalies_df(), F.skaters_df(), set())
    other = (m.p["other_a"] + m.p["other_h"]) / 2
    for t in ("TOR", "TBL", "EDM"):
        r = m.team_rating(t)
        assert np.isclose(r["gf"], r["ev_gf"] + r["pp_gf"] + other)
        assert np.isclose(r["ga"], r["ev_ga"] + r["pk_ga"] - r["gsax_g"] + other)
        assert np.isclose(r["gd"], r["gf"] - r["ga"])
        assert 0 < r["cf_pct"] < 100 and 0 < r["hdcf_pct"] < 100


def test_better_goalie_raises_rating():
    m = Model(F.teams_df(), F.goalies_df(), F.skaters_df(), set())
    base = m.team_rating("TOR")
    hot = m.team_rating("TOR", {**base["goalie"], "adj60": base["gsax_g"] + 0.3})
    assert np.isclose(hot["gd"] - base["gd"], 0.3)


def _g(i, d, a, h, ag, hg, last="REG"):
    return {"id": i, "date": d, "away": a, "home": h, "a_goals": ag, "h_goals": hg, "last": last}


def test_team_form_records_and_last10():
    from power import team_form
    finals = [_g(1, "2026-10-10", "TOR", "BOS", 3, 2), _g(2, "2026-10-12", "BOS", "TOR", 4, 3, "OT"),
              _g(3, "2026-10-14", "TOR", "EDM", 1, 5)]
    f = team_form(finals, n=2)
    assert f["TOR"]["rec"] == (1, 1, 1) and f["TOR"]["pts"] == 3
    assert f["TOR"]["l10"] == (0, 1, 1) and f["TOR"]["l10_n"] == 2
    assert f["TOR"]["l10_gd"] == ((3 - 4) + (1 - 5)) / 2
    assert f["BOS"]["rec"] == (1, 1, 0)


def test_power_rankings_cover_every_team_and_blend_form():
    from power import power_rankings, team_form
    m = Model(F.teams_df(), F.goalies_df(), F.skaters_df(), set())
    plain = {r["team"]: r for r in power_rankings(m, {})}
    assert len(plain) == len(F.TEAMS) and "TBL" in plain  # MoneyPuck T.B shows as TBL
    assert [r["rank"] for r in sorted(plain.values(), key=lambda r: r["rank"])] == list(range(1, len(F.TEAMS) + 1))
    finals = [_g(i, f"2026-10-{10 + i}", "TOR", "BOS", 6, 1) for i in range(10)]
    default = {r["team"]: r for r in power_rankings(m, team_form(finals))}
    assert np.isclose(default["TOR"]["power"], plain["TOR"]["power"])  # default: form shown, not in the rating
    hot = {r["team"]: r for r in power_rankings(m, team_form(finals), form_weight=0.25)}
    exp = 0.75 * plain["TOR"]["gd"] + 0.25 * 5.0
    assert np.isclose(hot["TOR"]["power"], exp)
    assert hot["TOR"]["win_avg"] > plain["TOR"]["win_avg"] and hot["BOS"]["power"] < plain["BOS"]["power"]
