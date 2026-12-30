"""Closing-line saver: save times, merge rules, a full simulated evening on a fake clock, and CLV timing."""
import base64
import datetime
import io
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import closing_lines as cl  # noqa: E402
import clv  # noqa: E402
import odds_feeds as of  # noqa: E402

D = "2026-12-30"


def t(h, m=0):
    return datetime.datetime(2026, 12, 30, h, m, tzinfo=of.EST)


def ml(game, odds, src="ESPN"):
    return of._row(game, "ML", game.split("@")[0], None, odds, None, src)


def test_next_target():
    starts = {"A@B": t(19), "C@D": t(19, 30)}
    assert cl.next_target(starts, t(12)) == t(18, 30)
    assert cl.next_target(starts, t(18, 30)) == t(18, 55)
    assert cl.next_target(starts, t(19)) == t(19, 25)
    assert cl.next_target(starts, t(19, 25)) is None


def test_merge_rules():
    starts = {"A@B": t(19), "C@D": t(22)}
    empty = pd.DataFrame(columns=of.ROW_COLS)
    sog = [of._row("C@D", "SOG", p, 2.5, -110, -110, "DK") for p in ("P1", "P2")]
    s1 = of.merge_snapshot(empty, [ml("A@B", 110), ml("C@D", 120), *sog], starts, t(18, 55), t(18, 55))
    assert set(s1["mins_before"]) == {"5", "185"}
    # A@B has started: kept. C@D ML moves, its SOG market is missing from this fetch: kept.
    s2 = of.merge_snapshot(s1, [ml("A@B", 900), ml("C@D", 130)], starts, t(21, 55), t(21, 55))
    assert s2[s2.market == "ML"]["over_odds"].tolist() == ["+110", "+130"] and (s2.market == "SOG").sum() == 2
    # A player dropped from a market that is still posted goes away.
    s3 = of.merge_snapshot(s2, sog[:1], starts, t(21, 56), t(21, 56))
    assert s3[s3.market == "SOG"]["player"].tolist() == ["P1"]
    # The site's hour-old fetch can't overwrite newer prices; the same fetch again changes nothing.
    assert of.merge_snapshot(s3, [ml("C@D", 120)], starts, t(21), t(21, 57)).equals(s3)
    # Files saved before the timestamp columns existed are treated as older.
    old = s1[of.ROW_COLS]
    assert "+130" in of.merge_snapshot(old, [ml("C@D", 130)], starts, t(21), t(21))["over_odds"].tolist()


class World:
    """Fake clock, feeds and GitHub file."""
    def __init__(self, monkeypatch, begin, starts):
        self.now, self.text, self.sha, self.saves, self.fail_feed, self.conflicts = begin, None, 0, [], 0, 0
        monkeypatch.setattr(cl, "now_et", lambda: self.now)
        monkeypatch.setattr(cl.time, "sleep", self.sleep)
        monkeypatch.setattr(cl, "games_today", lambda d: dict(starts))
        monkeypatch.setattr(of, "fetch_espn", self.espn)
        monkeypatch.setattr(of, "fetch_props", lambda d: ([], None))
        monkeypatch.setattr(cl, "_gh", self.gh)
        self.games = starts

    def sleep(self, s):
        self.now += datetime.timedelta(seconds=s)

    def espn(self, d):
        if self.fail_feed:
            self.fail_feed -= 1
            return [], "ESPN HTTP 503"
        return [ml(g, 100 + self.now.hour * 60 + self.now.minute) for g in self.games], None

    def gh(self, method, repo, path, token, params=None, json=None):
        world = self

        class R:
            status_code = 200

            def json(self):
                return {"sha": str(world.sha), "content": base64.b64encode(world.text.encode()).decode()}
        r = R()
        if method == "GET":
            r.status_code = 200 if self.text else 404
        elif self.conflicts:
            self.conflicts -= 1
            r.status_code = 409
        else:
            assert json.get("sha") == (str(self.sha) if self.text else None)
            self.text, self.sha = base64.b64decode(json["content"]).decode(), self.sha + 1
            self.saves.append(self.now.strftime("%H:%M"))
        return r


def test_full_evening_leaves_five_minute_closes(monkeypatch):
    w = World(monkeypatch, t(16), {"A@B": t(19), "C@D": t(19), "E@F": t(22)})
    assert cl.run("r", "tok", 600) is False
    assert w.saves == ["16:00", "18:30", "18:55", "21:30", "21:55"]
    df = pd.read_csv(io.StringIO(w.text), dtype=str)
    assert df["mins_before"].tolist() == ["5", "5", "5"]


def test_outage_and_conflict_are_retried(monkeypatch):
    w = World(monkeypatch, t(18, 50), {"A@B": t(19)})
    real, w.conflicts = w.espn, 1

    def flaky(d):
        if w.now >= t(18, 55) and not getattr(w, "hit", False):
            w.hit = True
            return [], "ESPN HTTP 503"
        return real(d)
    monkeypatch.setattr(of, "fetch_espn", flaky)
    assert cl.run("r", "tok", 600) is False
    assert w.saves == ["18:50", "18:55"]
    assert pd.read_csv(io.StringIO(w.text), dtype=str)["mins_before"].tolist() == ["4"]


def test_hands_off_at_time_limit_and_skips_far_games(monkeypatch):
    w = World(monkeypatch, t(5), {"A@B": t(19)})
    assert cl.run("r", "tok", 320) is True and w.now == t(10, 20)
    w = World(monkeypatch, t(0, 5), {"A@B": t(19)})
    assert cl.run("r", "tok", 320) is False
    w = World(monkeypatch, t(23), {"A@B": t(19)})
    assert cl.run("r", "tok", 320) is False and not w.saves


def test_clv_knows_how_late_the_close_was():
    snap = of.merge_snapshot(pd.DataFrame(columns=of.ROW_COLS), [of._row("A@B", "TOTAL", "", 5.5, -110, -110, "ESPN")],
                             {"A@B": t(19)}, t(18, 55), t(18, 55))
    mins = clv.close_minutes(snap)
    assert mins == {("A", "B", "TOT"): 5}
    row = {**{c: "" for c in clv.CAND_COLS}, "date": D, "pick": "x", "ref_mkt": "TOT", "away": "A", "home": "B",
           "side": "Over", "line": 5.5, "odds": 100, "imp": 0.48, "p": 0.6}
    dk = {"total": {("A", "B"): {"line": 5.5, "over": -110, "under": -110}}}
    new = clv.with_close(pd.DataFrame([row]), dk, "now", mins)
    old = clv.with_close(pd.DataFrame([{**row, "date": "2026-12-01"}]), dk, "now")
    log = pd.concat([old, new], ignore_index=True)
    assert clv.true_closes(log)["date"].tolist() == [D]
    assert clv.close_minutes(snap[of.ROW_COLS]) == {}
