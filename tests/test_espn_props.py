import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import odds_feeds as of  # noqa: E402


def item(aid, typ, odds, target=None):
    it = {"athlete": {"$ref": f"http://sports.core.api.espn.com/v2/sports/hockey/leagues/nhl/seasons/2027/athletes/{aid}?lang=en"},
          "type": {"id": "1", "name": typ}, "odds": {"american": {"value": odds}}}
    if target is not None:
        it["current"] = {"target": {"value": target}}
        it["odds"]["total"] = {"value": str(target)}
    return it


NAMES = {"1": "Mikael Backlund", "2": "Dylan Larkin", "3": "Lucas Raymond"}


def test_parse_espn_props_ou_milestones_and_anytime():
    items = [
        item("1", "Total Shots on Goal", "-190", 1.5), item("1", "Total Shots on Goal", "+140", 1.5),
        item("1", "Shots on Goal Milestones", "-190", 2.0), item("1", "Shots on Goal Milestones", "+155", 3.0),
        # listed under-first: the 3+ milestone price (+120) shows +120 is the Over
        item("2", "Total Shots on Goal", "-160", 2.5), item("2", "Total Shots on Goal", "+120", 2.5),
        item("2", "Shots on Goal Milestones", "+120", 3.0),
        # milestones only -> the step closest to even
        item("3", "Shots on Goal Milestones", "-400", 1.0), item("3", "Shots on Goal Milestones", "+105", 2.0),
        item("3", "Shots on Goal Milestones", "+300", 3.0),
        item("1", "Total Points", "+140", 0.5), item("1", "Total Points", "-190", 0.5),
        item("2", "Anytime Goalscorer", "+190"),
        item("9", "Anytime Goalscorer", "+500"),  # unknown athlete: dropped
        item("1", "First Goalscorer", "+900"),     # market we don't price: dropped
    ]
    rows = of.parse_espn_props(items, "CGY@DET", NAMES)
    got = {(r["market"], r["player"]): (r["line"], r["over_odds"], r["under_odds"]) for r in rows}
    assert got[("SOG", "Mikael Backlund")] == ("1.5", "-190", "+140")
    assert got[("SOG", "Dylan Larkin")] == ("2.5", "+120", "-160")
    assert got[("SOG", "Lucas Raymond")] == ("1.5", "+105", "")
    assert got[("Pts", "Mikael Backlund")] == ("0.5", "+140", "-190")
    assert got[("Goal", "Dylan Larkin")] == ("0.5", "+190", "")
    assert len(rows) == 5
    assert all(r["game"] == "CGY@DET" and r["source"] == of.SRC_DK for r in rows)


def test_espn_events_and_roster_names():
    sb = {"events": [{"id": "401", "date": "2026-12-02T00:00Z", "competitions": [{"date": "2026-12-02T00:00Z", "competitors": [
        {"homeAway": "home", "team": {"id": "5", "abbreviation": "DET", "displayName": "Detroit Red Wings"}},
        {"homeAway": "away", "team": {"id": "3", "abbreviation": "CGY", "displayName": "Calgary Flames"}}]}]}]}
    assert of.espn_events(sb, "2026-12-01") == [("401", "CGY@DET", {"5": "DET", "3": "CGY"})]
    roster = {"athletes": [{"position": "Centers", "items": [{"id": "3942043", "fullName": "Mason Appleton"}]}]}
    assert of.espn_roster_names(roster) == {"3942043": "Mason Appleton"}


def test_fetch_props_falls_back_and_never_raises(monkeypatch):
    monkeypatch.setattr(of, "fetch_espn_props", lambda d, t=15: ([], None))
    monkeypatch.setattr(of, "fetch_dk_props", lambda d, t=15: ([], "DK blocked or down (HTTP 403)"))
    assert of.fetch_props("2026-12-01") == ([], "no props posted yet")
    monkeypatch.setattr(of, "fetch_dk_props", lambda d, t=15: ([{"game": "A@B"}], None))
    assert of.fetch_props("2026-12-01") == ([{"game": "A@B"}], None)
