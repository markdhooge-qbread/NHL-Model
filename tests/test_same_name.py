"""Two Vancouver players are named Elias Pettersson: a forward and a defenseman."""
import clv
import grading
from model_core import Model, unique_names
from tests import fixtures as fx


def _p(name, g, pts, sog):
    return {"name": {"default": name}, "goals": g, "points": pts, "sog": sog}


BOX = {"gameState": "OFF",
       "awayTeam": {"abbrev": "VAN", "score": 2}, "homeTeam": {"abbrev": "ANA", "score": 4},
       "playerByGameStats": {"awayTeam": {"forwards": [_p("E. Pettersson", 1, 2, 4)],
                                          "defense": [_p("E. Pettersson", 0, 0, 1), _p("J. Smith", 0, 0, 0)]},
                             "homeTeam": {"forwards": [_p("J. Smith", 1, 1, 5)]}}}


def _grade(pick, market):
    ref = {**clv.ref_from_label(pick, market, "VAN @ ANA"), "team": clv.pick_team(pick)}
    return clv.grade(ref, grading.final_from_box(BOX))


def test_same_name_teammates_are_graded_on_the_forward():
    assert _grade("Elias Pettersson (VAN) U 0.5 Pts", "Pts") == "miss"
    assert _grade("Elias Pettersson (VAN) O 1.5 SOG", "SOG") == "hit"


def test_same_short_name_on_the_other_team():
    assert _grade("Jake Smith (ANA) O 0.5 Pts", "Pts") == "hit"
    assert _grade("John Smith (VAN) O 0.5 Pts", "Pts") == "miss"


def test_only_the_forward_keeps_the_plain_name():
    sk = fx.skaters_df()
    tor = sk[(sk["team"] == "TOR") & (sk["situation"] == "all")]
    f, d = tor[tor["position"] != "D"]["playerId"].iloc[0], tor[tor["position"] == "D"]["playerId"].iloc[0]
    sk.loc[sk["playerId"].isin([f, d]), "name"] = "Elias Pettersson"
    names = unique_names(sk[(sk["team"] == "TOR") & (sk["situation"] == "all")])
    assert names[f] == "Elias Pettersson" and names[d] == "Elias Pettersson (D)"
    m = Model(fx.teams_df(), fx.goalies_df(), sk, set(), n_sims=200)
    # still told apart when only the defenseman dresses
    assert list(m.project_skaters("TOR", "BOS", True, 0.0, player_ids={d})["name"]) == ["Elias Pettersson (D)"]
