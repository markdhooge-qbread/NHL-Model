import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import grading as G  # noqa: E402


def box(a, h, players=()):
    return {"gameState": "OFF", "awayTeam": {"score": a, "abbrev": "VGK"}, "homeTeam": {"score": h, "abbrev": "EDM"},
            "playerByGameStats": {"awayTeam": {"forwards": [{"name": {"default": n}, "goals": g, "points": p, "sog": s}
                                                            for n, g, p, s in players]}, "homeTeam": {}}}


def fake_get(url):
    if "/score/" in url:
        return {"games": [{"id": 1, "awayTeam": {"abbrev": "DAL"}, "homeTeam": {"abbrev": "STL"}},
                          {"id": 2, "awayTeam": {"abbrev": "VGK"}, "homeTeam": {"abbrev": "EDM"}}]}
    if "/1/boxscore" in url:
        return box(5, 3)
    if "/2/boxscore" in url:
        return box(2, 6, [("S. Theodore", 0, 1, 2)])
    raise AssertionError(url)


def test_grade_all_and_summary(tmp_path):
    (tmp_path / "candidates").mkdir()
    pd.DataFrame([
        {"date": "2026-11-27", "saved_at": "", "is_top": "1", "pick": "DAL @ STL U 5.5", "market": "Total",
         "game": "DAL @ STL", "ref_mkt": "TOT", "away": "DAL", "home": "STL", "side": "Under", "line": "5.5",
         "player": "", "odds": "-102", "other_odds": "", "imp": "", "p": "", "edge": ""},
        {"date": "2026-11-27", "saved_at": "", "is_top": "0", "pick": "DAL ML (DAL @ STL)", "market": "ML",
         "game": "DAL @ STL", "ref_mkt": "ML", "away": "DAL", "home": "STL", "side": "DAL", "line": "",
         "player": "", "odds": "+120", "other_odds": "", "imp": "", "p": "", "edge": ""},
    ]).to_csv(tmp_path / "candidates" / "2026-11-27.csv", index=False)
    pd.DataFrame([{"date": "2026-11-24", "pick": "Shea Theodore (VGK) U 0.5 Pts", "market": "Pts", "game": "VGK @ EDM",
                   "odds": "-210", "p": "", "imp": "", "edge": "", "saved_at": ""},
                  {"date": "2026-11-27", "pick": "DAL @ STL U 5.5", "market": "Total", "game": "DAL @ STL",
                   "odds": "-102", "p": "", "imp": "", "edge": "", "saved_at": ""}]).to_csv(tmp_path / "top_picks.csv", index=False)
    cands = G.saved_picks(str(tmp_path))
    g = G.grade_all(cands, None, G.Finals(get=fake_get), "2026-12-01", "now")
    res = dict(zip(g["pick"], g["result"]))
    assert res == {"DAL @ STL U 5.5": "miss", "DAL ML (DAL @ STL)": "hit", "Shea Theodore (VGK) U 0.5 Pts": "miss"}
    assert float(g.set_index("pick").loc["DAL ML (DAL @ STL)", "units"]) == 1.2
    # earlier results are kept without refetching
    g2 = G.grade_all(cands, g.astype(str), G.Finals(get=lambda u: (_ for _ in ()).throw(AssertionError(u))), "2026-12-01", "later")
    assert list(g2["result"]) == list(g["result"])
    md = G.summary_md(g, "2026-12-01")
    assert "| Top pick | 0-2 |" in md and "Totals: Unders" in md
