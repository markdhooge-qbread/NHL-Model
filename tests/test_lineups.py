"""Published starters, injuries and scratches, and the goalie the model ends up using."""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import fixtures as F  # noqa: E402
import lineups as L  # noqa: E402
from model_core import Model  # noqa: E402


def page(props):
    return f'<html><script id="__NEXT_DATA__" type="application/json">{json.dumps({"props": {"pageProps": props}})}</script>'


def game(a, an, as_, h, hn, hs):
    return {"awayTeamSlug": a, "awayGoalieName": an, "awayNewsStrengthName": as_,
            "homeTeamSlug": h, "homeGoalieName": hn, "homeNewsStrengthName": hs}


def test_dailyfaceoff_goalies():
    g = L.parse_dfo_goalies(page({"data": [game("toronto-maple-leafs", "Anthony Stolarz", "Confirmed",
                                                "los-angeles-kings", "Anton Forsberg", None)]}))
    assert g["TOR"]["status"] == "confirmed" and g["LAK"] == {"name": "Anton Forsberg", "status": "projected", "src": "DailyFaceoff"}
    assert L.parse_dfo_goalies("<html>changed layout") == {}


def test_espn_goalies_and_merge():
    def side(name, ab, goalie, st):
        return {"team": {"displayName": name, "abbreviation": ab},
                "probables": [{"athlete": {"displayName": goalie}, "status": {"type": st}}]}
    e = L.parse_espn_goalies({"events": [{"competitions": [{"competitors": [
        side("Tampa Bay Lightning", "TB", "Dennis Hildeby", "confirmed"), side("New Jersey Devils", "NJ", "Jake Allen", "expected")]}]}]})
    assert e["TBL"]["status"] == "confirmed" and e["NJD"]["status"] == "projected"
    d = {"TBL": {"name": "Andrei Vasilevskiy", "status": "likely", "src": "DailyFaceoff"},
         "NJD": {"name": "Connor Hellebuyck", "status": "likely", "src": "DailyFaceoff"}}
    m = L.merge_goalies(d, e)
    assert m["TBL"]["name"] == "Dennis Hildeby" and m["NJD"]["name"] == "Connor Hellebuyck"
    assert L.merge_goalies(None, None) == {}


def test_lines_injuries_scratches():
    def p(name, grp, inj=None, gtd=False):
        return {"name": name, "groupIdentifier": grp, "injuryStatus": inj, "gameTimeDecision": gtd}
    r = L.parse_dfo_lines(page({"combinations": {"players": [
        p("William Nylander", "f1"), p("William Nylander", "pp1"), p("Max Domi", "ir", "ir"), p("John Tavares", "f2", None, True)]}}))
    assert r["pp"] == {"williamnylander": 1} and r["out"] == {"maxdomi"} and r["gtd"] == {"johntavares"}
    assert "williamnylander" in r["lineup"] and L.parse_dfo_lines(page({})) is None
    inj = L.parse_espn_injuries({"injuries": [{"displayName": "Anaheim Ducks", "injuries": [
        {"status": "Out", "athlete": {"displayName": "Ville Husso"}}]}]})
    assert inj == {"ANA": {"villehusso": "Out"}}
    assert L.parse_scratches({"gameInfo": {"awayTeam": {"scratches": [{"id": 5}]}, "homeTeam": {}}}) == {"away": {5}, "home": set()}


def test_who_starts():
    m = Model(F.teams_df(), F.goalies_df(), F.skaters_df(), set())
    top, bk = m.get_goalie("TOR"), m.get_goalie("TOR", published={"name": "TOR Backup", "status": "confirmed"})
    assert (top["name"], top["source"]) == ("TOR Starter", "projected")
    assert (bk["name"], bk["source"], bk["is_backup"]) == ("TOR Backup", "confirmed", True)
    # an unmarked name isn't trusted
    assert m.get_goalie("TOR", published={"name": "TOR Backup", "status": "projected"})["source"] == "projected"
    # back-to-back: not last night's starter, unless a starter is published
    t = m.team_goalies("TOR").set_index("name")["playerId"]
    assert m.get_goalie("TOR", not_goalie_id=t["TOR Starter"])["name"] == "TOR Backup"
    assert m.get_goalie("TOR", not_goalie_id=t["TOR Backup"])["name"] == "TOR Starter"
    assert m.get_goalie("TOR", published={"name": "TOR Starter", "status": "likely"}, not_goalie_id=t["TOR Starter"])["name"] == "TOR Starter"
    # manual override beats everything
    assert m.get_goalie("TOR", "TOR Starter", goalie_id=t["TOR Backup"])["source"] == "override"
    # called up today, no NHL games: rated league average, not swapped for the #1
    new = m.get_goalie("TOR", published={"name": "New Kid", "status": "confirmed"})
    assert new["name"] == "New Kid" and new["adj60"] == 0.0 and new["is_backup"]


def test_rating_counts_last_season():
    cur = F.goalies_df()
    prev = cur.assign(xGoals=cur["goals"] + 30.0, icetime=60 * 3600.0)
    a, b = Model(F.teams_df(), cur, F.skaters_df(), set()), Model(F.teams_df(), cur, F.skaters_df(), set(), goalies_prev=prev)
    r = cur[cur["name"] == "TOR Starter"].iloc[0]
    s, h = r["xGoals"] - r["goals"], r["icetime"] / 3600
    assert np.isclose(a.get_goalie("TOR")["adj60"], s / (h + 60))
    assert np.isclose(b.get_goalie("TOR")["adj60"], (s + 30) / (h + 60 + 60))
    # traded: last season's games were for another team
    prev2 = prev.assign(team="EDM")
    assert np.isclose(Model(F.teams_df(), cur, F.skaters_df(), set(), goalies_prev=prev2).get_goalie("TOR")["adj60"], b.get_goalie("TOR")["adj60"])
    assert Model(F.teams_df(), pd.concat([cur, prev2.assign(playerId=1, name="Traded Guy")]), F.skaters_df(), set()).get_goalie(
        "TOR", published={"name": "Traded Guy", "status": "likely"})["adj60"] > 0
