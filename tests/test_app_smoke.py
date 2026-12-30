"""Runs the whole Streamlit app against fake MoneyPuck / NHL / GitHub responses (no network).

Checks the app renders without errors, saves tonight's Best bets candidates with the top pick before
the first puck drop, and appends yesterday's top pick to the CLV log using that day's saved feed lines.
"""
import base64
import datetime
import hashlib
import json
import os
import sys
from zoneinfo import ZoneInfo

import pytest
import requests

streamlit = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
import fixtures as F  # noqa: E402

EST = ZoneInfo("America/New_York")


class Resp:
    def __init__(self, status=200, payload=None, text=None):
        self.status_code = status
        self._payload = payload
        self.text = text if text is not None else json.dumps(payload if payload is not None else {})
        self.content = self.text.encode()

    def json(self):
        return self._payload if self._payload is not None else json.loads(self.text)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


def _sched_game(gid, away, home, start, state):
    return {"id": gid, "gameType": 2, "gameState": state, "startTimeUTC": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "awayTeam": {"abbrev": away, "score": 4 if state == "OFF" else None},
            "homeTeam": {"abbrev": home, "score": 3 if state == "OFF" else None},
            "gameOutcome": {"lastPeriodType": "REG"}}


@pytest.fixture
def fake_world(monkeypatch):
    streamlit.cache_data.clear()  # each test has its own fake GitHub
    now = datetime.datetime.now(EST)
    today, yday = now.date().isoformat(), (now.date() - datetime.timedelta(days=1)).isoformat()
    utc = datetime.timezone.utc
    later = (now + datetime.timedelta(hours=3)).astimezone(utc)
    games = {
        today: [_sched_game(2026020500, "DAL", "STL", later, "FUT"), _sched_game(2026020501, "TOR", "BOS", later, "FUT")],
        yday: [_sched_game(2026020400, "EDM", "TBL", (now - datetime.timedelta(days=1)).astimezone(utc), "OFF")],
    }
    csvs = {"teams": F.teams_df().to_csv(index=False), "goalies": F.goalies_df().to_csv(index=False),
            "skaters": F.skaters_df().to_csv(index=False)}
    store = {
        "picks/top_picks.csv": ("date,pick,market,game,odds,p,imp,edge,saved_at\n"
                                f"{yday},EDM @ TBL O 5.5,Total,EDM @ TBL,-105,0.58,0.5,8.0,12:00 ET\n"),
        f"lines/auto/{yday}.csv": ("game,market,player,line,over_odds,under_odds,source\n"
                                   "EDM@TBL,TOTAL,,5.5,-120,+100,ESPN\nEDM@TBL,ML,EDM,,-130,,ESPN\nEDM@TBL,ML,TBL,,+110,,ESPN\n"),
        f"lines/auto/{today}.csv": ("game,market,player,line,over_odds,under_odds,source\n"
                                    "DAL@STL,ML,DAL,,+250,,ESPN\nDAL@STL,ML,STL,,-300,,ESPN\n"
                                    "DAL@STL,TOTAL,,5.5,+150,-180,ESPN\nTOR@BOS,ML,TOR,,+220,,ESPN\n"
                                    "TOR@BOS,ML,BOS,,-260,,ESPN\nTOR@BOS,TOTAL,,6.5,-200,+165,ESPN\n"),
    }

    def fake_get(url, *a, **kw):
        if "moneypuck.com" in url:
            return Resp(text=csvs[url.rsplit("/", 1)[1][:-4]])
        if "/schedule/" in url:
            d = url.rsplit("/", 1)[1]
            return Resp(payload={"gameWeek": [{"date": d, "games": games.get(d, [])}]})
        if "/score/" in url:
            return Resp(payload={"games": []})
        if url.endswith("/boxscore"):
            gid = int(url.split("/")[-2])
            g = next((x for v in games.values() for x in v if x["id"] == gid), None)
            if g and g["gameState"] == "OFF":
                return Resp(payload={"gameState": "OFF", "awayTeam": {"score": 4}, "homeTeam": {"score": 3},
                                     "playerByGameStats": {}})
            return Resp(payload={"gameState": "FUT"})
        if url.endswith("/landing"):
            return Resp(payload={})
        raise requests.ConnectionError("offline in tests")

    def fake_request(method, url, *a, **kw):
        path = url.split("/repos/", 1)[1].split("/", 2)[2]
        if path.startswith("branches/"):
            return Resp(payload={"name": "picks-data"})
        if not path.startswith("contents/"):
            return Resp(status=404)
        p = path[len("contents/"):]
        if method == "PUT":
            store[p] = base64.b64decode(kw["json"]["content"]).decode()
            return Resp(status=201, payload={})
        if p in store:
            return Resp(payload={"content": base64.b64encode(store[p].encode()).decode(),
                                 "sha": hashlib.sha1(store[p].encode()).hexdigest()})
        kids = [k for k in store if k.startswith(p + "/")]
        if kids:
            return Resp(payload=[{"name": k.rsplit("/", 1)[1]} for k in kids])
        return Resp(status=404)

    monkeypatch.setattr(requests, "get", fake_get)
    monkeypatch.setattr(requests, "request", fake_request)
    return store, today, yday


def test_app_runs_and_logs_clv(fake_world):
    store, today, yday = fake_world
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=180)
    at.secrets["GITHUB_TOKEN"] = "test"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    text = " ".join(m.value for m in at.markdown)
    drop_downs = [e.label for e in at.expander]
    assert any(lbl.startswith("📉 Closing line value") for lbl in drop_downs)
    assert "Power rankings" in text and "Head to head" in text and "DAL @ STL" in text
    # tonight: candidates saved with the top pick
    assert f"picks/candidates/{today}.csv" in store
    cands = store[f"picks/candidates/{today}.csv"]
    assert "is_top" in cands.splitlines()[0] and len(cands.splitlines()) >= 2
    # yesterday: top pick appended to the CLV log with the last pregame price
    log = store["picks/clv_log.csv"].splitlines()
    assert len(log) == 2 and yday in log[1] and "EDM @ TBL O 5.5" in log[1]
    assert ",-120," in log[1]  # close price of the over
    # a second visit doesn't append the same day again
    at.run()
    assert len(store["picks/clv_log.csv"].splitlines()) == 2


def test_scheduled_visit_saves_lines_and_pick(fake_world):
    """snapshot_site.py (the scheduled GitHub Action) saves what a site visit saves and reports it."""
    import snapshot_site

    store, today, yday = fake_world
    at = snapshot_site.visit("test", timeout=180)
    assert not at.exception, [e.value for e in at.exception]
    assert f"picks/candidates/{today}.csv" in store
    assert today in store["picks/top_picks.csv"]
    text = snapshot_site.report(at, "test", "markdhooge-qbread/NHL-Model", today)
    assert f"lines/auto/{today}.csv: 2 games" in text
    assert "top pick: none" not in text and "candidates" in text
    assert "Tonight's bet: " in text


def test_bets_tab_shows_last_night(fake_world):
    """The Bets tab opens with last night's top pick result, that night's candidates record and the season record."""
    store, today, yday = fake_world
    store[f"picks/candidates/{yday}.csv"] = (
        "date,saved_at,is_top,pick,market,game,ref_mkt,away,home,side,line,player,odds,other_odds,imp,p,edge\n"
        f"{yday},12:00 ET,1,EDM @ TBL O 5.5,Total,EDM @ TBL,TOT,EDM,TBL,Over,5.5,,-105,-115,0.5,0.58,8.0\n"
        f"{yday},12:00 ET,0,EDM ML,ML,EDM @ TBL,ML,EDM,TBL,EDM,,,-130,110,0.55,0.62,7.0\n")
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=180)
    at.secrets["GITHUB_TOKEN"] = "test"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    card = next(m.value for m in at.markdown if "Last night" in m.value)
    assert "EDM @ TBL O 5.5" in card and "✅" in card and "+0.95u" in card
    assert "All 2 candidates: <b>2-0</b>" in card and "+1.72u" in card
    assert "Top pick season:" in card and "<b>1-0</b>" in card


def test_simple_layout(fake_world):
    """Four tabs; tonight's bet up top; game rows, power rankings and record details sit in drop-downs."""
    store, today, yday = fake_world
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=180)
    at.secrets["GITHUB_TOKEN"] = "test"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert [t.label for t in at.tabs] == ["Tonight", "Games", "Props", "Record"]
    assert any("Tonight's bet" in m.value for m in at.markdown)
    labels = [e.label for e in at.expander]
    assert labels[0].startswith("⚙️ Settings")
    assert any("**DAL @ STL**" in lbl for lbl in labels) and any("**TOR @ BOS**" in lbl for lbl in labels)
    assert "🏆 Power rankings & head to head" in labels
    assert any(lbl.startswith("🎯 Top pick: 1-0") for lbl in labels)
    for prefix in ("🔥 Best bets", "📋 Daily top 50", "🏆 Team winner picks"):
        assert any(lbl.startswith(prefix) for lbl in labels), prefix
    # all picks stay hidden until the toggle is on
    assert not any(s.key == "bets_min_p" for s in at.slider)
    at.toggle(key="bets_show_all").set_value(True).run()
    assert not at.exception, [e.value for e in at.exception]
    assert any(s.key == "bets_min_p" for s in at.slider)


def _bet_card(at):
    return next(m.value for m in at.markdown if "Tonight's bet" in m.value)


def _visit():
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=180)
    at.secrets["GITHUB_TOKEN"] = "test"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def test_no_bet_tonight_but_raw_picks_are_saved(fake_world):
    store, today, yday = fake_world
    store[f"lines/auto/{today}.csv"] = ("game,market,player,line,over_odds,under_odds,source\n"
                                        "DAL@STL,ML,DAL,,-110,,ESPN\nDAL@STL,ML,STL,,-110,,ESPN\n"
                                        "DAL@STL,TOTAL,,6.5,-110,-110,ESPN\n")
    card = _bet_card(_visit())
    assert "No bet tonight" in card and "Closest:" in card and "needed to break even" in card
    assert len(store[f"picks/candidates/{today}.csv"].splitlines()) >= 2 and today in store["picks/top_picks.csv"]


def test_bet_shows_when_it_beats_the_cut(fake_world):
    """A tiny DK cut on a price the model strongly disagrees with is a bet; the saved picks give the same one."""
    import csv
    import io

    import clv

    store, today, yday = fake_world
    store[f"lines/auto/{today}.csv"] = ("game,market,player,line,over_odds,under_odds,source\n"
                                        "DAL@STL,ML,DAL,,+600,,ESPN\nDAL@STL,ML,STL,,-650,,ESPN\n")
    card = _bet_card(_visit())
    assert "No bet tonight" not in card and "DAL ML" in card and "EV +$" in card
    saved = clv.bet_of(list(csv.DictReader(io.StringIO(store[f"picks/candidates/{today}.csv"]))))
    assert saved["pick"].startswith("DAL ML")


def test_bets_record_counts_only_picks_that_beat_the_cut(fake_world, monkeypatch):
    store, today, yday = fake_world
    store[f"picks/candidates/{yday}.csv"] = (
        "date,saved_at,is_top,pick,market,game,ref_mkt,away,home,side,line,player,odds,other_odds,imp,p,edge\n"
        f"{yday},12:00 ET,1,EDM @ TBL O 5.5,Total,EDM @ TBL,TOT,EDM,TBL,Over,5.5,,100,-104,0.495,0.90,40.5\n")
    src = open(os.path.join(ROOT, "app.py")).read().replace('BET_RULE_START = "2026-12-24"', 'BET_RULE_START = "2020-01-01"')
    path = os.path.join(ROOT, "_app_rule_test.py")
    try:
        with open(path, "w") as f:
            f.write(src)
        at = AppTest.from_file(path, default_timeout=180)
        at.secrets["GITHUB_TOKEN"] = "test"
        at.run()
    finally:
        os.remove(path)
    assert not at.exception, [e.value for e in at.exception]
    assert any(e.label == "💵 Bets: 1-0 · +1.00u" for e in at.expander)
    assert "Bet: <b>EDM @ TBL O 5.5 +100</b>" in next(m.value for m in at.markdown if "Last night" in m.value)


def test_published_starter_and_injuries_reach_the_page(fake_world, monkeypatch):
    """A confirmed backup from DailyFaceoff replaces the assumed #1, and an injured skater drops out of the props."""
    base = requests.get

    def page(props):
        return Resp(text='<script id="__NEXT_DATA__" type="application/json">'
                         + json.dumps({"props": {"pageProps": props}}) + "</script>")

    def get(url, *a, **kw):
        if "dailyfaceoff.com/starting-goalies" in url:
            return page({"data": [{"awayTeamSlug": "toronto-maple-leafs", "awayGoalieName": "TOR Backup",
                                   "awayNewsStrengthName": "Confirmed", "homeTeamSlug": "boston-bruins",
                                   "homeGoalieName": "BOS Starter", "homeNewsStrengthName": None}]})
        if url.endswith("toronto-maple-leafs/line-combinations"):
            return page({"combinations": {"players": [
                {"name": "TOR Skater0", "groupIdentifier": "ir", "injuryStatus": "ir"},
                {"name": "TOR Skater1", "groupIdentifier": "f1", "injuryStatus": None}]}})
        return base(url, *a, **kw)

    monkeypatch.setattr(requests, "get", get)
    import streamlit as st
    st.cache_data.clear()
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=180)
    at.secrets["GITHUB_TOKEN"] = "test"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    text = " ".join(m.value for m in at.markdown)
    assert "TOR Backup (4 GP)" in text and "CONFIRMED" in text
    assert any("1 of 4 confirmed" in c.value for c in at.caption)
    players = at.selectbox(key="search_player").options
    assert any("TOR Skater1" in p for p in players) and not any("TOR Skater0" in p for p in players)
    st.cache_data.clear()
