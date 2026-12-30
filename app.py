"""NHL Game Flow & Player Prop Model (Streamlit).

Streamlit port of notebooks/player_model.ipynb. Four tabs, main items first, details in drop-downs:
  1. Tonight - last night's result, tonight's top pick, Best bets vs DK; all picks behind a toggle
  2. Games   - every game: 10,000-iteration Monte Carlo projection before puck drop, live/final box score
               after; power rankings and head to head in a drop-down
  3. Props   - player search and line check, SOG / anytime goal / 1+ point projections
  4. Record  - top pick, CLV, Best bets, daily top 50 and team winner records, one drop-down each
"""

import base64
import datetime
import io
import math
import os
import re
import unicodedata
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st

import clv
import lineups
from power import FORM_GAMES, FORM_WEIGHT, fmt_rec, power_rankings, team_form
import odds_feeds
from model_core import (  # model math lives in model_core.py so the backtest runs the same code
    B2B_DEF, B2B_OFF, GAMMA_SHAPE, N_SIMS, Model, add_prior_season, american_to_prob, implied_3way, implied_no_vig, line_probs,
    prop_pick_probs,
    pmf_over_under, prob_to_american, win_prob,
)

# ----------------------------------------------------------------------------
# Config
# ----------------------------------------------------------------------------
SEASON = 2026
HEADERS = {"User-Agent": "Mozilla/5.0"}
EST = ZoneInfo("America/New_York")
MP_BASE = "https://moneypuck.com/moneypuck/playerData/seasonSummary"
NHL_API = "https://api-web.nhle.com/v1"
SEASON_START = datetime.date(SEASON, 10, 1)
DK_NHL_URL = "https://sportsbook.draftkings.com/leagues/hockey/nhl"
LINES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lines")
ODDS_API = "https://api.the-odds-api.com/v4/sports/icehockey_nhl"
GH_REPO = "markdhooge-qbread/NHL-Model"
PICKS_BRANCH = "picks-data"      # snapshots live on their own branch so saving one doesn't redeploy the app
PICKS_PATH = "picks/top_picks.csv"
PICKS_LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "picks", "top_picks.csv")
AUTO_LINES_DIR = "lines/auto"     # free-feed pregame snapshots, also on the picks branch
AUTO_LINES_LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lines", "auto")
FEED_TTL = 3600                  # refetch the free feeds at most hourly, and only for games not started
APP_DIR = os.path.dirname(os.path.abspath(__file__))
CANDS_DIR = "picks/candidates"       # pick-time snapshot of every Best bets candidate, per day (picks branch)
CLV_PATH = "picks/clv_log.csv"       # append-only closing line value log (picks branch)
PICK_COLS = ["date", "pick", "market", "game", "odds", "p", "imp", "edge", "saved_at"]
TOP_MIN_EDGE, TOP_MIN_P = 3.0, 0.35  # same defaults as the Best bets board
BET_RULE_START = "2026-12-24"  # first night of the "no bet unless it beats DK's cut" rule (clv.bet_check)
TEAM_ABBR = {
    "Anaheim Ducks": "ANA", "Boston Bruins": "BOS", "Buffalo Sabres": "BUF", "Calgary Flames": "CGY",
    "Carolina Hurricanes": "CAR", "Chicago Blackhawks": "CHI", "Colorado Avalanche": "COL",
    "Columbus Blue Jackets": "CBJ", "Dallas Stars": "DAL", "Detroit Red Wings": "DET", "Edmonton Oilers": "EDM",
    "Florida Panthers": "FLA", "Los Angeles Kings": "LAK", "Minnesota Wild": "MIN", "Montreal Canadiens": "MTL",
    "Montréal Canadiens": "MTL", "Nashville Predators": "NSH", "New Jersey Devils": "NJD",
    "New York Islanders": "NYI", "New York Rangers": "NYR", "Ottawa Senators": "OTT",
    "Philadelphia Flyers": "PHI", "Pittsburgh Penguins": "PIT", "San Jose Sharks": "SJS", "Seattle Kraken": "SEA",
    "St Louis Blues": "STL", "St. Louis Blues": "STL", "Tampa Bay Lightning": "TBL", "Toronto Maple Leafs": "TOR",
    "Utah Mammoth": "UTA", "Utah Hockey Club": "UTA", "Vancouver Canucks": "VAN", "Vegas Golden Knights": "VGK",
    "Washington Capitals": "WSH", "Winnipeg Jets": "WPG",
}

st.set_page_config(page_title="NHL Game Flow Model", page_icon="🏒", layout="centered")


def st_html(content):
    """Render HTML via st.markdown. Lines are left-stripped and blank lines dropped so Markdown
    never treats indented HTML as a code block (which shows raw tags)."""
    lines = [ln.strip() for ln in str(content).splitlines()]
    st.markdown("\n".join(ln for ln in lines if ln), unsafe_allow_html=True)

st_html(
    """
    <style>
      .block-container {padding-top: 1.2rem; padding-left: 0.8rem; padding-right: 0.8rem;}
      .card {background:#0f172a;border:1px solid #334155;border-radius:10px;padding:10px;
             margin-bottom:12px;font-family:-apple-system,sans-serif;color:#f8fafc;}
      .card-head {display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;
                  gap:4px;margin-bottom:6px;}
      .card-title {font-size:15px;font-weight:800;}
      .card-sub {font-size:11px;color:#94a3b8;font-weight:400;}
      .summary {display:flex;flex-wrap:wrap;gap:6px 14px;justify-content:space-between;
                background:#1e293b;padding:8px 10px;border-radius:6px;margin-bottom:8px;font-size:13px;}
      .tbl-wrap {overflow-x:auto;}
      .tbl {width:100%;border-collapse:collapse;font-size:12px;color:#cbd5e1;}
      .tbl th {color:#94a3b8;background:#1e293b;padding:4px;font-weight:600;}
      .tbl td {padding:4px;text-align:center;border-bottom:1px solid #334155;}
      .tbl td:first-child, .tbl th:first-child {text-align:left;}
      .badge {padding:1px 5px;border-radius:4px;font-size:10px;font-weight:700;white-space:nowrap;}
      .b2b {background:#b45309;color:#fde68a;}
      .conf {background:#14532d;color:#86efac;}
      .backup {background:#991b1b;color:#fecaca;}
      .track {background:#7f1d1d;color:#fca5a5;}
      .lowev {background:#1e3a8a;color:#93c5fd;}
      .bal {background:#334155;color:#cbd5e1;}
      .section {font-size:13px;font-weight:800;color:#38bdf8;margin:4px 0;}
      .meta {color:#94a3b8;font-size:12px;margin-bottom:8px;}
      .dot {display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;vertical-align:middle;}
      .dot.live {background:#22c55e;box-shadow:0 0 0 0 rgba(34,197,94,.7);animation:pulse 1.6s infinite;}
      .dot.final {background:#ef4444;}
      .dot.sched {background:#64748b;}
      @keyframes pulse {0% {box-shadow:0 0 0 0 rgba(34,197,94,.7);} 70% {box-shadow:0 0 0 7px rgba(34,197,94,0);} 100% {box-shadow:0 0 0 0 rgba(34,197,94,0);}}
    </style>
    """)

B2B_BADGE = " <span class='badge b2b'>B2B</span>"
BACKUP_BADGE = " <span class='badge backup'>BACKUP</span>"
SMALL_SAMPLE_BADGE = " <span class='badge bal'>&lt;5 GP</span>"
CONFIRMED_BADGE = " <span class='badge conf'>✓ CONFIRMED</span>"
LIKELY_BADGE = " <span class='badge lowev'>LIKELY</span>"
EXPECTED_BADGE = " <span class='badge bal'>NOT CONFIRMED</span>"


def goalie_badges(gl):
    src = {"confirmed": CONFIRMED_BADGE, "likely": LIKELY_BADGE, "projected": EXPECTED_BADGE, "b2b": EXPECTED_BADGE}
    return src.get(gl.get("source"), "") + (BACKUP_BADGE if gl["is_backup"] else "")


# ----------------------------------------------------------------------------
# Data loading
# ----------------------------------------------------------------------------
@st.cache_data(ttl=86400, show_spinner=False)
def _fetch_skaters(season):
    resp = requests.get(f"{MP_BASE}/{season}/regular/skaters.csv", headers=HEADERS, timeout=20)
    resp.raise_for_status()
    return pd.read_csv(io.StringIO(resp.text))


def load_last_season_skaters(season):
    """Last season's skater totals steady the player projections. Without them the site still works, on this
    season alone; a failed download isn't cached, so it's retried."""
    try:
        return _fetch_skaters(season)
    except Exception:  # noqa: BLE001
        return None


@st.cache_data(ttl=1800, show_spinner="Loading MoneyPuck data...")
def load_moneypuck(season):
    out = {}
    for name in ("teams", "goalies", "skaters"):
        url = f"{MP_BASE}/{season}/regular/{name}.csv"
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        out[name] = pd.read_csv(io.StringIO(resp.text))
    last = load_last_season_skaters(season - 1)
    if last is not None:
        out["skaters"] = add_prior_season(out["skaters"], last)
    return out["teams"], out["goalies"], out["skaters"]


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _prev_goalies(season):
    resp = requests.get(f"{MP_BASE}/{season - 1}/regular/goalies.csv", headers=HEADERS, timeout=20)
    resp.raise_for_status()
    return pd.read_csv(io.StringIO(resp.text))


def load_prev_goalies(season):
    """Last season's goalie table, for the goalie rating. None if it can't load (then this season only)."""
    try:
        return _prev_goalies(season)
    except Exception:  # noqa: BLE001  (not cached, so the next visit tries again)
        return None


@st.cache_data(ttl=600, show_spinner=False)
def load_published_goalies(date_str):
    """Starters published by DailyFaceoff and ESPN: {team: {name, status, src}}. Empty if both are down."""
    return lineups.fetch_goalies(date_str)


@st.cache_data(ttl=1800, show_spinner=False)
def load_team_news(teams):
    """(DailyFaceoff lines by team, ESPN injuries by team) for tonight's teams."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        lines = dict(zip(teams, ex.map(lineups.fetch_lines, teams)))
    return lines, lineups.fetch_injuries() or {}


@st.cache_data(ttl=300, show_spinner=False)
def load_scratches(game_id):
    return lineups.fetch_scratches(game_id) or {}


@st.cache_data(ttl=300, show_spinner=False)
def load_schedule(date_str):
    resp = requests.get(f"{NHL_API}/schedule/{date_str}", timeout=15)
    resp.raise_for_status()
    return resp.json()


@st.cache_data(ttl=30, show_spinner=False)
def load_boxscore(game_id):
    resp = requests.get(f"{NHL_API}/gamecenter/{game_id}/boxscore", timeout=15)
    resp.raise_for_status()
    return resp.json()


@st.cache_data(ttl=20, show_spinner=False)
def load_scores(date_str):
    """Live scoreboard for a date: state, score, SOG, period and clock for every game, keyed by game id."""
    resp = requests.get(f"{NHL_API}/score/{date_str}", timeout=15)
    resp.raise_for_status()
    return {g["id"]: g for g in resp.json().get("games", [])}


@st.cache_data(ttl=3600, show_spinner=False)
def load_roster(abbr):
    """Current NHL roster skater ids for a team, or None if unavailable."""
    try:
        resp = requests.get(f"{NHL_API}/roster/{abbr}/current", timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except Exception:  # noqa: BLE001
        return None
    ids = {p.get("id") for grp in ("forwards", "defensemen") for p in data.get(grp, [])}
    ids.discard(None)
    return ids or None


def dressed_ids(box, side):
    """Skater ids who dressed for one side ('awayTeam'/'homeTeam'), or None before the game."""
    team = box.get("playerByGameStats", {}).get(side, {})
    ids = {p.get("playerId") for grp in ("forwards", "defense") for p in team.get(grp, [])}
    ids.discard(None)
    return ids or None


def starter_goalie_id(box, side):
    """NHL-confirmed starting goalie id for 'awayTeam'/'homeTeam', or None."""
    if not box:
        return None
    for p in box.get("playerByGameStats", {}).get(side, {}).get("goalies", []):
        if p.get("starter"):
            return p.get("playerId")
    if box.get("gameState") in ("FINAL", "OFF"):   # flag missing on a finished game: the goalie who played the most
        mins = {p.get("playerId"): int(str(p.get("toi") or "0").split(":")[0] or 0)
                for p in box.get("playerByGameStats", {}).get(side, {}).get("goalies", [])}
        if mins and max(mins.values()) > 0:
            return max(mins, key=mins.get)
    return None




@st.cache_data(ttl=3600, show_spinner="Loading season results...")
def load_season_games(start_str, end_str):
    """Completed regular-season games between two dates, plus teams that played each day."""
    start = datetime.date.fromisoformat(start_str)
    end = datetime.date.fromisoformat(end_str)
    finals, played = {}, {}
    d = start
    while d <= end:
        try:
            resp = requests.get(f"{NHL_API}/schedule/{d.isoformat()}", timeout=15)
            resp.raise_for_status()
            week = resp.json().get("gameWeek", [])
        except Exception:  # noqa: BLE001
            week = []
        for day in week:
            ds = day.get("date")
            for g in day.get("games", []):
                played.setdefault(ds, set()).update({g["awayTeam"]["abbrev"], g["homeTeam"]["abbrev"]})
                if g.get("gameType", 2) != 2 or g.get("gameState") not in ("FINAL", "OFF"):
                    continue
                if not (start_str <= ds <= end_str):
                    continue
                finals[g["id"]] = {
                    "id": g["id"], "date": ds,
                    "away": g["awayTeam"]["abbrev"], "home": g["homeTeam"]["abbrev"],
                    "a_goals": g["awayTeam"].get("score", 0) or 0, "h_goals": g["homeTeam"].get("score", 0) or 0,
                    "last": (g.get("gameOutcome") or {}).get("lastPeriodType", "REG"),
                }
        d += datetime.timedelta(days=7)
    return sorted(finals.values(), key=lambda x: (x["date"], x["id"])), played


@st.cache_data(ttl=3600, show_spinner="Grading the model on this season's games...")
def season_record(season, start_str, end_str):
    teams_df, goalies_df, skaters_df = load_moneypuck(season)
    finals, played = load_season_games(start_str, end_str)
    rows = []
    for g in finals:
        prev = (datetime.date.fromisoformat(g["date"]) - datetime.timedelta(days=1)).isoformat()
        m = Model(teams_df, goalies_df, skaters_df, played.get(prev, set()), goalies_prev=load_prev_goalies(season))
        try:
            sim = m.simulate_game(g["away"], g["home"], m.get_goalie(g["away"]), m.get_goalie(g["home"]), seed=g["id"] % 100000)
        except Exception:  # noqa: BLE001
            continue
        pick = g["away"] if sim["a_win"] > sim["h_win"] else g["home"]
        winner = g["away"] if g["a_goals"] > g["h_goals"] else g["home"]
        act_tot = g["a_goals"] + g["h_goals"]
        rows.append({
            "date": g["date"], "away": g["away"], "home": g["home"],
            "proj_a": sim["proj_a"], "proj_h": sim["proj_h"], "proj_tot": sim["proj_tot"],
            "a_goals": g["a_goals"], "h_goals": g["h_goals"], "act_tot": act_tot, "last": g["last"],
            "pick": pick, "pick_p": max(sim["a_win"], sim["h_win"]), "hit": pick == winner,
            "o55_p": sim["o55"], "o55_hit": (sim["o55"] >= 0.5) == (act_tot > 5.5),
            "tot_err": act_tot - sim["proj_tot"],
        })
    return pd.DataFrame(rows)


def games_on(sched, date_str):
    games = []
    for d in sched.get("gameWeek", []):
        if d.get("date") != date_str:
            continue
        for g in d.get("games", []):
            start = datetime.datetime.fromisoformat(g["startTimeUTC"].replace("Z", "+00:00")).astimezone(EST)
            games.append({
                "id": g["id"],
                "away": g["awayTeam"]["abbrev"],
                "home": g["homeTeam"]["abbrev"],
                "state": g.get("gameState", "FUT"),
                "time": start.strftime("%-I:%M %p ET"),
                "start": start,
            })
    return games


def teams_played_on(sched, date_str):
    return {
        g[k]["abbrev"]
        for d in sched.get("gameWeek", []) if d.get("date") == date_str
        for g in d.get("games", [])
        for k in ("awayTeam", "homeTeam")
    }


# ----------------------------------------------------------------------------
# Rendering helpers
# ----------------------------------------------------------------------------
def pace_tag(comb_cf, total):
    if comb_cf >= 122 and total >= 6.2:
        return "<span class='badge track'>🔥 TRACK MEET</span>"
    if comb_cf <= 112 and total <= 5.6:
        return "<span class='badge lowev'>🧱 LOW-EVENT</span>"
    return "<span class='badge bal'>⚖️ BALANCED</span>"


def dk_game_rows(aa, ha, sim, dk):
    """DK moneyline and total rows for a slate card (NA when no line)."""
    def edge_txt(p, imp):
        if imp is None:
            return ""
        e = (p - imp) * 100
        color = "#86efac" if e >= 3 else ("#fca5a5" if e <= -3 else "#cbd5e1")
        return f" <b style='color:{color}'>{e:+.0f}</b>"

    ml = (dk or {}).get("ml", {}).get((aa, ha), {})
    a_o, h_o = ml.get(aa), ml.get(ha)
    a_cell = f"{fmt_odds(a_o)}{edge_txt(sim['a_win'], implied_no_vig(a_o, h_o))}" if a_o is not None else "NA"
    h_cell = f"{fmt_odds(h_o)}{edge_txt(sim['h_win'], implied_no_vig(h_o, a_o))}" if h_o is not None else "NA"
    tot = (dk or {}).get("total", {}).get((aa, ha))
    if tot and tot.get("line") is not None:
        p_o, p_u, _ = pmf_over_under(sim["tot_pmf"], tot["line"])
        o_cell = f"O{tot['line']:g} {fmt_odds(tot.get('over'))}{edge_txt(p_o, implied_no_vig(tot.get('over'), tot.get('under')))}"
        u_cell = f"U{tot['line']:g} {fmt_odds(tot.get('under'))}{edge_txt(p_u, implied_no_vig(tot.get('under'), tot.get('over')))}"
        tot_row = f"<tr><td>DK total (edge)</td><td>{o_cell}</td><td>{u_cell}</td></tr>"
    else:
        tot_row = "<tr><td>DK total (edge)</td><td colspan='2'>NA</td></tr>"
    p1m = (dk or {}).get("p1ml", {}).get((aa, ha), {})
    p1t = (dk or {}).get("p1total", {}).get((aa, ha))
    f10 = (dk or {}).get("f10", {}).get((aa, ha))
    p1pl = (dk or {}).get("p1pl", {}).get((aa, ha), {})
    p1tnb = (dk or {}).get("p1tnb", {}).get((aa, ha), {})
    if not (p1m or p1t or f10 or p1pl or p1tnb):
        p1_rows = "<tr><td>DK 1st period</td><td colspan='2'>NA</td></tr>"
    else:
        def m3(k, p):
            o = p1m.get(k)
            return f"{fmt_odds(o)}{edge_txt(p, implied_3way(p1m, k))}" if o is not None else "NA"
        p1_rows = ""
        if p1m:
            p1_rows += (f"<tr><td>DK 1st ML (tie {m3('TIE', sim['p1_tie'])})</td>"
                        f"<td>{m3(aa, sim['p1_a_win'])}</td><td>{m3(ha, sim['p1_h_win'])}</td></tr>")
        cells = {}
        for mkt, cands in p1_extra_cands(aa, ha, sim, dk, "").items():
            for label, side, p, odds, other in cands:
                team = side[0] if mkt == "P1 PL" else side
                pre = f"{side[1]:+g} " if mkt == "P1 PL" else ""
                cells[(mkt, team)] = f"{pre}{fmt_odds(odds)}{edge_txt(p, implied_no_vig(odds, other))}"
        for mkt, lbl in (("P1 PL", "DK 1st puck line"), ("P1 TNB", "DK 1st tie no bet")):
            if any(k[0] == mkt for k in cells):
                p1_rows += (f"<tr><td>{lbl}</td><td>{cells.get((mkt, aa), 'NA')}</td>"
                            f"<td>{cells.get((mkt, ha), 'NA')}</td></tr>")
        if p1t and p1t.get("line") is not None:
            q_o, q_u, _ = pmf_over_under(sim["p1_pmf"], p1t["line"])
            p1_rows += (f"<tr><td>DK 1st total</td>"
                        f"<td>O{p1t['line']:g} {fmt_odds(p1t.get('over'))}{edge_txt(q_o, implied_no_vig(p1t.get('over'), p1t.get('under')))}</td>"
                        f"<td>U{p1t['line']:g} {fmt_odds(p1t.get('under'))}{edge_txt(q_u, implied_no_vig(p1t.get('under'), p1t.get('over')))}</td></tr>")
        else:
            p1_rows += "<tr><td>DK 1st total</td><td colspan='2'>NA</td></tr>"
        if f10:
            p1_rows += (f"<tr><td>DK goal first 10</td>"
                        f"<td>Yes {fmt_odds(f10.get('over'))}{edge_txt(sim['f10'], implied_no_vig(f10.get('over'), f10.get('under')))}</td>"
                        f"<td>No {fmt_odds(f10.get('under'))}{edge_txt(1 - sim['f10'], implied_no_vig(f10.get('under'), f10.get('over')))}</td></tr>")
        else:
            p1_rows += "<tr><td>DK goal first 10</td><td colspan='2'>NA</td></tr>"
    return f"<tr><td>DK ML (edge)</td><td>{a_cell}</td><td>{h_cell}</td></tr>{tot_row}{p1_rows}"


def p1_summary(aa, ha, sim):
    o15 = pmf_over_under(sim["p1_pmf"], 1.5)[0]
    return (f"<div><b>1st:</b> {aa} {sim['p1_a']:.2f} — {ha} {sim['p1_h']:.2f} · "
            f"win {aa} {sim['p1_a_win']*100:.0f}% / tie {sim['p1_tie']*100:.0f}% / {ha} {sim['p1_h_win']*100:.0f}%</div>"
            f"<div><b>1st O1.5:</b> {o15*100:.0f}% · <b>Goal in first 10:</b> {sim['f10']*100:.0f}%</div>")


def slate_card(g, sim, ag, hg, dk=None):
    aa, ha, a, h = g["away"], g["home"], sim["a"], sim["h"]
    tag = pace_tag(a["cf60"] + h["cf60"], sim["proj_tot"])
    a_b = B2B_BADGE if sim["a_b2b"] else ""
    h_b = B2B_BADGE if sim["h_b2b"] else ""
    ag_b = goalie_badges(ag)
    hg_b = goalie_badges(hg)
    return f"""
    <div class='card'>
      <div class='card-head'>
        <div class='card-title'>{aa}{a_b} @ {ha}{h_b} <span class='card-sub'>({g['time']})</span></div>
        <div>{tag}</div>
      </div>
      <div class='summary'>
        <div><b>Proj:</b> {aa} {sim['proj_a']:.2f} — {ha} {sim['proj_h']:.2f}</div>
        <div><b>Win:</b> {aa} {sim['a_win']*100:.0f}% | {ha} {sim['h_win']*100:.0f}%</div>
        <div><b>Tot:</b> {sim['proj_tot']:.2f} (O5.5: {sim['o55']*100:.0f}%)</div>
        {p1_summary(aa, ha, sim)}
      </div>
      <div class='tbl-wrap'><table class='tbl'>
        <tr><th>Per-Game</th><th>{aa}</th><th>{ha}</th></tr>
        <tr><td>5v5 xG ({sim['ev_m']:.0f}m)</td><td><b>{sim['a_5v5']:.2f}</b></td><td><b>{sim['h_5v5']:.2f}</b></td></tr>
        <tr><td>PP xG (PP mins)</td><td><b>{sim['a_pp']:.2f}</b> ({sim['app_m']:.1f}m)</td><td><b>{sim['h_pp']:.2f}</b> ({sim['hpp_m']:.1f}m)</td></tr>
        <tr><td>Pace CF/60 | HDCF%</td><td>{a['cf60']:.1f} | {a['hdcf_pct']:.0f}%</td><td>{h['cf60']:.1f} | {h['hdcf_pct']:.0f}%</td></tr>
        <tr><td>Goalie GSAx/Game</td><td><b>{ag['label']}</b>{ag_b} ({ag['adj60']:+.2f})</td><td><b>{hg['label']}</b>{hg_b} ({hg['adj60']:+.2f})</td></tr>
        {dk_game_rows(aa, ha, sim, dk)}
      </table></div>
    </div>
    """


def props_card(title, df, dk=None, game=None):
    rows = "".join(
        f"<tr><td><b>{r['name']}</b> <span class='card-sub'>({r['pos']})</span>"
        f"{SMALL_SAMPLE_BADGE if r['gp'] < 5 else ''}</td>"
        f"<td>{r['toi']:.1f}m <span style='color:#38bdf8;font-size:10px;'>({r['pp']:.1f} PP)</span></td>"
        f"<td><b>{r['sog']:.2f}</b></td>"
        f"<td>{r['xg']:.2f} ({r['atg']:.0f}%)</td>"
        f"<td><b>{r['pts']:.2f}</b> ({r['pt_p']:.0f}%)</td>"
        f"<td>{dk_cell(dk_player(dk, r['name'], 'Pts', game or r.get('game')), r['pts'], 'Pts')}</td></tr>"
        for _, r in df.iterrows()
    )
    return f"""
    <div class='card'>
      <div class='section'>{title}</div>
      <div class='tbl-wrap'><table class='tbl'>
        <tr><th>Player</th><th>TOI (PP)</th><th>SOG</th><th>xG (ATG%)</th><th>Pts (1+%)</th><th>DK Pts</th></tr>{rows}
      </table></div>
    </div>
    """


def ranked_card(title, rows_df, dk=None, mkt="Pts", key="pts"):
    rows = "".join(
        f"<tr><td>{i}</td>"
        f"<td><b>{r['name']}</b> <span class='card-sub'>({r['pos']}) {r['team']} vs {r['opp']}</span>"
        f"{SMALL_SAMPLE_BADGE if r['gp'] < 5 else ''}</td>"
        f"<td><b>{r['sog']:.2f}</b></td>"
        f"<td>{r['xg']:.2f} ({r['atg']:.0f}%)</td>"
        f"<td><b>{r['pts']:.2f}</b> ({r['pt_p']:.0f}%)</td>"
        f"<td>{dk_cell(dk_player(dk, r['name'], mkt, r.get('game')), r[key], mkt)}</td></tr>"
        for i, (_, r) in enumerate(rows_df.iterrows(), start=1)
    )
    return f"""
    <div class='card'>
      <div class='section'>{title}</div>
      <div class='tbl-wrap'><table class='tbl'>
        <tr><th>#</th><th>Player</th><th>SOG</th><th>xG (ATG%)</th><th>Pts (1+%)</th><th>DK {mkt}</th></tr>{rows}
      </table></div>
    </div>
    """


@st.cache_data(ttl=86400, show_spinner=False)
def load_final_boxscore(game_id):
    """Box score for a finished game (cached for a day, since it no longer changes)."""
    resp = requests.get(f"{NHL_API}/gamecenter/{game_id}/boxscore", timeout=15)
    resp.raise_for_status()
    return resp.json()


@st.cache_data(ttl=21600, show_spinner="Grading that slate's top projected players...")
def daily_top_players(season, date_str, top_n=50):
    """Top-N projected-points skaters on a past slate, with their actual box score lines."""
    teams_df, goalies_df, skaters_df = load_moneypuck(season)
    day = datetime.date.fromisoformat(date_str)
    prev = (day - datetime.timedelta(days=1)).isoformat()
    day_games = [g for g in games_on(load_schedule(date_str), date_str)]
    m = Model(teams_df, goalies_df, skaters_df, teams_played_on(load_schedule(prev), prev), goalies_prev=load_prev_goalies(season))
    rows = []
    for g in day_games:
        try:
            box = load_final_boxscore(g["id"])
        except Exception:  # noqa: BLE001
            continue
        if box.get("gameState") not in ("FINAL", "OFF"):
            continue
        actual = parse_box_players(box)
        aa, ha = g["away"], g["home"]
        try:
            ag = m.get_goalie(aa, goalie_id=starter_goalie_id(box, "awayTeam"))
            hg = m.get_goalie(ha, goalie_id=starter_goalie_id(box, "homeTeam"))
            df_a = m.project_skaters(aa, ha, False, hg["adj60"], player_ids=dressed_ids(box, "awayTeam"))
            df_h = m.project_skaters(ha, aa, True, ag["adj60"], player_ids=dressed_ids(box, "homeTeam"))
        except Exception:  # noqa: BLE001
            continue
        for df, team, opp in ((df_a, aa, ha), (df_h, ha, aa)):
            for _, r in df.iterrows():
                act = actual.get(r["playerId"])
                if act is None:
                    continue
                rows.append({**{k: r[k] for k in ("name", "pos", "sog", "xg", "atg", "pts", "pt_p")},
                             "team": team, "opp": opp, "act_pts": act["pts"], "act_g": act["g"],
                             "act_a": act["a"], "act_sog": act["sog"]})
    cols = ["name", "pos", "team", "opp", "sog", "xg", "atg", "pts", "pt_p", "act_pts", "act_g", "act_a", "act_sog"]
    df = pd.DataFrame(rows, columns=cols)
    return df.sort_values("pts", ascending=False).head(top_n).reset_index(drop=True)


def parse_box_players(box):
    out = {}
    stats = box.get("playerByGameStats", {})
    for side in ("awayTeam", "homeTeam"):
        for group in ("forwards", "defense"):
            for p in stats.get(side, {}).get(group, []):
                out[p.get("playerId")] = {
                    "g": p.get("goals", 0), "a": p.get("assists", 0),
                    "pts": p.get("points", 0), "sog": p.get("sog", 0),
                }
    return out


def backtest_rows(df, actual):
    html = ""
    for _, r in df.iterrows():
        act = actual.get(r["playerId"])
        if act is None:
            continue
        html += (
            f"<tr><td><b>{r['name']}</b></td>"
            f"<td>{r['sog']:.1f} vs <b>{act['sog']}</b></td>"
            f"<td>{r['pts']:.2f} vs <b>{act['pts']}</b> ({act['g']}G {act['a']}A)</td></tr>"
        )
    return html


LIVE_STATES = ("LIVE", "CRIT")
FINAL_STATES = ("FINAL", "OFF")
STATUS_ORDER = {"live": 0, "sched": 1, "final": 2}


def _ordinal(n):
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def _period_label(pdesc):
    num = pdesc.get("number") or 0
    ptype = pdesc.get("periodType", "REG")
    if ptype == "SO":
        return "SO"
    if ptype == "OT" or num > 3:
        n_ot = max(num - 3, 1)
        return "OT" if n_ot == 1 else f"{n_ot}OT"
    return f"P{num}" if num else ""


def game_status(g, box):
    """Status dot kind ('live'/'final'/'sched') and display text, e.g. 'P2 · 12:34'."""
    box = box or {}
    state = box.get("gameState", g["state"])
    pdesc = box.get("periodDescriptor", {}) or {}
    clock = box.get("clock", {}) or {}
    if state in LIVE_STATES:
        if clock.get("inIntermission"):
            num = pdesc.get("number") or 0
            text = f"{_ordinal(num)} INT" + (f" · {clock.get('timeRemaining')}" if clock.get("timeRemaining") else "")
        else:
            label = _period_label(pdesc)
            text = f"{label} · {clock.get('timeRemaining', '')}".strip(" ·") if label != "SO" else "Shootout"
        return {"kind": "live", "label": "LIVE", "text": text, "state": state}
    if state in FINAL_STATES:
        label = _period_label(pdesc)
        suffix = f"/{label}" if label in ("SO",) or "OT" in label else ""
        return {"kind": "final", "label": f"FINAL{suffix}", "text": "", "state": state}
    return {"kind": "sched", "label": g["time"], "text": "", "state": state}


def live_card(g, box, status, sim, dk=None, p1=None):
    aa, ha = g["away"], g["home"]
    box = box or {}
    started = status["kind"] != "sched"
    act_a = (box.get("awayTeam", {}).get("score") or 0) if started else None
    act_h = (box.get("homeTeam", {}).get("score") or 0) if started else None
    sog_a = box.get("awayTeam", {}).get("sog") or 0
    sog_h = box.get("homeTeam", {}).get("sog") or 0

    dot = f"<span class='dot {status['kind']}'></span>"
    status_txt = f"<b>{status['label']}</b>" + (f" <span class='card-sub'>{status['text']}</span>" if status["text"] else "")
    a_b = B2B_BADGE if sim["a_b2b"] else ""
    h_b = B2B_BADGE if sim["h_b2b"] else ""

    pred_w = aa if sim["proj_a"] > sim["proj_h"] else ha
    if status["kind"] == "final":
        act_w = aa if act_a > act_h else (ha if act_h > act_a else "TIE")
        call = "✅ HIT" if pred_w == act_w else "❌ MISS"
    elif status["kind"] == "live":
        leader = aa if act_a > act_h else (ha if act_h > act_a else None)
        call = "⏳ TIED" if leader is None else ("⏳ ON TRACK" if leader == pred_w else "⏳ TRAILING")
    else:
        call = "🕒 PREGAME"

    if started:
        act_tot = act_a + act_h
        score = f"{aa}{a_b} <b>{act_a}</b> — <b>{act_h}</b> {ha}{h_b}"
        table = f"""
          <div class='tbl-wrap'><table class='tbl' style='font-size:13px;'>
            <tr><th>Metric</th><th>Proj</th><th>Actual</th><th>Diff</th></tr>
            <tr><td><b>{aa} Goals</b></td><td>{sim['proj_a']:.2f}</td><td><b>{act_a}</b></td><td>{act_a - sim['proj_a']:+.2f}</td></tr>
            <tr><td><b>{ha} Goals</b></td><td>{sim['proj_h']:.2f}</td><td><b>{act_h}</b></td><td>{act_h - sim['proj_h']:+.2f}</td></tr>
            <tr><td><b>Total Goals</b></td><td>{sim['proj_tot']:.2f}</td><td><b>{act_tot}</b></td><td>{act_tot - sim['proj_tot']:+.2f}</td></tr>
            {p1_live_row(sim, p1)}
            <tr><td><b>Shots on Goal</b></td><td>Pace {sim['a']['ca60']:.0f} / {sim['h']['ca60']:.0f}</td><td><b>{sog_a} — {sog_h}</b></td><td>{ha} {sog_h - sog_a:+d}</td></tr>
          </table></div>"""
    else:
        score = f"{aa}{a_b} @ {ha}{h_b}"
        table = f"""
          <div class='summary'>
            <div><b>Proj:</b> {aa} {sim['proj_a']:.2f} — {ha} {sim['proj_h']:.2f}</div>
            <div><b>Win:</b> {aa} {sim['a_win']*100:.0f}% | {ha} {sim['h_win']*100:.0f}%</div>
            <div><b>Tot:</b> {sim['proj_tot']:.2f}</div>
            {p1_summary(aa, ha, sim)}
          </div>"""
    return f"""
    <div class='card' style='margin-bottom:4px;'>
      <div class='card-head'>
        <div style='font-size:12px;'>{dot}{status_txt}</div>
        <div class='badge bal' style='font-size:11px;'>Model pick {pred_w}: {call}</div>
      </div>
      <div class='card-title' style='margin-bottom:8px;'>{score}</div>
      {table}
      <div class='tbl-wrap'><table class='tbl' style='font-size:13px;'>
        <tr><th>Pregame DK</th><th>{aa}</th><th>{ha}</th></tr>
        {dk_game_rows(aa, ha, sim, dk)}
      </table></div>
    </div>
    """


def p1_live_row(sim, p1):
    proj = f"{sim['p1_a']:.2f} — {sim['p1_h']:.2f}"
    if not p1:
        return f"<tr><td><b>1st Period</b></td><td>{proj}</td><td>NA</td><td></td></tr>"
    a1, h1 = p1["a1"], p1["h1"]
    f10 = "goal by 10:00 ✅" if p1["first"] is not None and p1["first"] < 10 else "no goal by 10:00"
    return (f"<tr><td><b>1st Period</b></td><td>{proj}</td><td><b>{a1} — {h1}</b></td>"
            f"<td><span class='card-sub'>{f10}</span></td></tr>")


def live_label(g, box, status):
    """One-line collapsed row: status dot, clock, and score (or start time)."""
    aa, ha = g["away"], g["home"]
    box = box or {}
    if status["kind"] == "sched":
        return f"⚪ {g['time']} · **{aa} @ {ha}**"
    a = box.get("awayTeam", {}).get("score") or 0
    h = box.get("homeTeam", {}).get("score") or 0
    if status["kind"] == "live":
        clock = f" {status['text']}" if status["text"] else ""
        return f"🟢 LIVE{clock} · **{aa} {a} – {h} {ha}**"
    return f"🔴 {status['label']} · **{aa} {a} – {h} {ha}**"


def slate_label(g, sim):
    """One-line collapsed row for a game that hasn't started: time, projected score, favourite, total."""
    aa, ha = g["away"], g["home"]
    fav = aa if sim["a_win"] >= sim["h_win"] else ha
    fav_p = max(sim["a_win"], sim["h_win"]) * 100
    b2b = " · B2B" if (sim["a_b2b"] or sim["h_b2b"]) else ""
    return (f"⚪ {g['time']} · **{aa} @ {ha}** · {sim['proj_a']:.1f}–{sim['proj_h']:.1f}"
            f" · {fav} {fav_p:.0f}% · Tot {sim['proj_tot']:.1f}{b2b}")


def skater_compare_card(aa, a_df, ha, h_df, actual):
    empty = "<tr><td colspan='3'>No box score yet</td></tr>"
    a_rows = backtest_rows(a_df, actual) or empty
    h_rows = backtest_rows(h_df, actual) or empty
    return f"""
    <div class='card'>
      <div class='section'>{aa} Skaters (Proj vs Actual)</div>
      <div class='tbl-wrap'><table class='tbl' style='margin-bottom:10px;'>
        <tr><th>Player</th><th>SOG</th><th>Points</th></tr>{a_rows}
      </table></div>
      <div class='section'>{ha} Skaters (Proj vs Actual)</div>
      <div class='tbl-wrap'><table class='tbl'>
        <tr><th>Player</th><th>SOG</th><th>Points</th></tr>{h_rows}
      </table></div>
    </div>
    """


# ----------------------------------------------------------------------------
# DraftKings lines: lines/{date}.csv in the repo, The Odds API (optional key), manual edits
# ----------------------------------------------------------------------------
LINE_MARKETS = {"ML": "ML", "TOTAL": "TOT", "TOT": "TOT", "SOG": "SOG", "PTS": "Pts", "POINTS": "Pts",
                "GOAL": "Goal", "ATG": "Goal", "P1TOTAL": "P1TOT", "P1TOT": "P1TOT", "P1ML": "P1ML",
                "P13WAY": "P1ML", "F10": "F10", "GOAL10": "F10", "P1PL": "P1PL", "P1PUCK": "P1PL",
                "P1TNB": "P1TNB"}


def norm_name(name):
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", s.lower())


def dk_player(dk, name, mkt, game=None):
    """DK prop for a player: game-specific entry first, then name-only (two players can share a name)."""
    players = (dk or {}).get("player", {})
    nm = norm_name(name)
    if game and (game[0], game[1], nm, mkt) in players:
        return players[(game[0], game[1], nm, mkt)]
    return players.get((nm, mkt))


def _odds(v):
    try:
        if v is None or (isinstance(v, float) and math.isnan(v)) or str(v).strip() == "":
            return None
        return int(float(str(v).replace("+", "")))
    except ValueError:
        return None


def _line(v):
    try:
        if v is None or str(v).strip() == "" or (isinstance(v, float) and math.isnan(v)):
            return None
        return float(v)
    except ValueError:
        return None


def empty_lines():
    # "src": (away, home, market) -> where that game's line came from (ESPN, DK, screenshot, Odds API)
    return {"ml": {}, "total": {}, "player": {}, "p1total": {}, "p1ml": {}, "f10": {}, "p1pl": {}, "p1tnb": {},
            "src": {}}


def lines_from_df(df, default_src):
    """Lines dict from rows in the lines-file format (game,market,player,line,over_odds,under_odds[,source])."""
    out = empty_lines()
    n = 0
    for _, r in df.iterrows():
        mkt = LINE_MARKETS.get(r.get("market", "").strip().upper())
        game = r.get("game", "").replace(" ", "").upper()
        away, _, home = game.partition("@")
        if not mkt:
            continue
        n_before = n
        if mkt == "ML" and away and home:
            odds = _odds(r.get("over_odds"))
            if odds is not None:
                out["ml"].setdefault((away, home), {})[r.get("player", "").strip().upper()] = odds
                n += 1
        elif mkt == "TOT" and away and home:
            out["total"][(away, home)] = {"line": _line(r.get("line")), "over": _odds(r.get("over_odds")),
                                         "under": _odds(r.get("under_odds"))}
            n += 1
        elif mkt == "P1TOT" and away and home:
            out["p1total"][(away, home)] = {"line": _line(r.get("line")), "over": _odds(r.get("over_odds")),
                                           "under": _odds(r.get("under_odds"))}
            n += 1
        elif mkt == "P1ML" and away and home:
            odds = _odds(r.get("over_odds"))
            side = r.get("player", "").strip().upper()
            side = "TIE" if side in ("TIE", "DRAW", "X", "") else side
            if odds is not None:
                out["p1ml"].setdefault((away, home), {})[side] = odds
                n += 1
        elif mkt == "P1PL" and away and home:
            line, odds = _line(r.get("line")), _odds(r.get("over_odds"))
            if line is not None and odds is not None:
                out["p1pl"].setdefault((away, home), {})[r.get("player", "").strip().upper()] = {"line": line, "odds": odds}
                n += 1
        elif mkt == "P1TNB" and away and home:
            odds = _odds(r.get("over_odds"))
            if odds is not None:
                out["p1tnb"].setdefault((away, home), {})[r.get("player", "").strip().upper()] = odds
                n += 1
        elif mkt == "F10" and away and home:
            out["f10"][(away, home)] = {"line": 0.5, "over": _odds(r.get("over_odds")), "under": _odds(r.get("under_odds"))}
            n += 1
        elif r.get("player"):
            line = _line(r.get("line"))
            rec = {"line": 0.5 if (mkt == "Goal" and line is None) else line,
                   "over": _odds(r.get("over_odds")), "under": _odds(r.get("under_odds"))}
            nm = norm_name(r["player"])
            if away and home:
                out["player"][(away, home, nm, mkt)] = rec
            out["player"].setdefault((nm, mkt), rec)
            n += 1
        if n > n_before and away and home:
            out["src"][(away, home, mkt)] = (r.get("source") or "").strip() or default_src
    return out, n


@st.cache_data(ttl=300, show_spinner=False)
def load_file_lines(date_str):
    """DK lines transcribed from screenshots into lines/{date}.csv."""
    path = os.path.join(LINES_DIR, f"{date_str}.csv")
    if not os.path.exists(path):
        return empty_lines(), 0
    df = pd.read_csv(path, dtype=str).fillna("")
    return lines_from_df(df.drop(columns=["source"], errors="ignore"), "screenshot")


# ----------------------------------------------------------------------------
# Free feeds (ESPN game lines, DK props), saved as a pregame snapshot per day
# ----------------------------------------------------------------------------
def _gh_token():
    try:
        return st.secrets.get("GITHUB_TOKEN")
    except Exception:  # noqa: BLE001
        return None


def _gh(method, path, token, **kw):
    return requests.request(method, f"https://api.github.com/repos/{GH_REPO}/{path}", timeout=15,
                            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}, **kw)


def _ensure_branch(token):
    if _gh("GET", f"branches/{PICKS_BRANCH}", token).status_code == 200:
        return
    main_sha = _gh("GET", "git/ref/heads/main", token).json()["object"]["sha"]
    _gh("POST", "git/refs", token, json={"ref": f"refs/heads/{PICKS_BRANCH}", "sha": main_sha})


def _auto_path(date_str):
    return f"{AUTO_LINES_DIR}/{date_str}.csv"


@st.cache_data(ttl=600, show_spinner=False)
def load_auto_snapshot(token, date_str):
    """Saved free-feed lines for a date: (DataFrame, sha). GitHub picks branch if a token is set, else local disk."""
    text, sha = None, None
    if token:
        try:
            r = _gh("GET", f"contents/{_auto_path(date_str)}", token, params={"ref": PICKS_BRANCH})
            if r.status_code == 200:
                j = r.json()
                text, sha = base64.b64decode(j["content"]).decode(), j["sha"]
        except Exception:  # noqa: BLE001
            pass
    local = os.path.join(AUTO_LINES_LOCAL, f"{date_str}.csv")
    if text is None and os.path.exists(local):
        with open(local) as f:
            text = f.read()
    df = pd.read_csv(io.StringIO(text), dtype=str).fillna("") if text else pd.DataFrame(columns=odds_feeds.SNAP_COLS)
    return df.reindex(columns=odds_feeds.SNAP_COLS).fillna(""), sha


@st.cache_data(ttl=3600, show_spinner=False)
def auto_snapshot_dates(token):
    """Dates that have a saved free-feed snapshot."""
    names = []
    if token:
        try:
            r = _gh("GET", f"contents/{AUTO_LINES_DIR}", token, params={"ref": PICKS_BRANCH})
            if r.status_code == 200:
                names = [f["name"] for f in r.json() if isinstance(f, dict)]
        except Exception:  # noqa: BLE001
            pass
    if os.path.isdir(AUTO_LINES_LOCAL):
        names += os.listdir(AUTO_LINES_LOCAL)
    return sorted({n[:-4] for n in names if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.csv", n)})


def save_auto_snapshot(date_str, df, sha):
    """Write the day's snapshot. Returns None on success, else an error string."""
    text = df.reindex(columns=odds_feeds.SNAP_COLS).to_csv(index=False)
    token, err = _gh_token(), None
    if token:
        try:
            _ensure_branch(token)
            body = {"message": f"Free-feed DK lines {date_str}", "branch": PICKS_BRANCH,
                    "content": base64.b64encode(text.encode()).decode()}
            if sha:
                body["sha"] = sha
            r = _gh("PUT", f"contents/{_auto_path(date_str)}", token, json=body)
            if r.status_code not in (200, 201):
                err = f"GitHub save failed ({r.status_code})"
        except Exception as exc:  # noqa: BLE001
            err = f"GitHub save failed ({exc})"
    else:
        err = "no GITHUB_TOKEN"
    if err:
        os.makedirs(AUTO_LINES_LOCAL, exist_ok=True)
        with open(os.path.join(AUTO_LINES_LOCAL, f"{date_str}.csv"), "w") as f:
            f.write(text)
    load_auto_snapshot.clear()
    auto_snapshot_dates.clear()
    return err


@st.cache_data(ttl=FEED_TTL, show_spinner="Fetching free DraftKings odds...")
def fetch_free_feeds(date_str, bust=0):
    """ESPN game lines and DK props. Cached an hour, so reloads don't refetch."""
    at = datetime.datetime.now(EST)  # before the calls, so prices are never dated later than they were read
    espn_rows, espn_err = odds_feeds.fetch_espn(date_str)
    dk_rows, dk_err = odds_feeds.fetch_props(date_str)
    return espn_rows, espn_err, dk_rows, dk_err, at


def auto_lines(date_str, games, now):
    """Free-feed lines for the slate. Games not started yet take the latest fetch; a game that has
    started keeps its last pregame lines, so live odds never replace them. A failed feed leaves the
    saved lines alone. Returns (lines, count, status dict)."""
    token = _gh_token()
    snap, sha = load_auto_snapshot(token, date_str)
    status = {"espn": None, "dk": None, "fetched": None, "saved": None}
    starts = {f"{g['away']}@{g['home']}": g["start"] for g in games}
    pregame = {k for k, t in starts.items() if t > now}
    if pregame and date_str >= now.date().isoformat():
        espn_rows, espn_err, dk_rows, dk_err, fetched_at = fetch_free_feeds(date_str, st.session_state.get("feed_bust", 0))
        status.update(espn=espn_err or f"{len(espn_rows)} game prices", dk=dk_err or f"{len(dk_rows)} props",
                      fetched=fetched_at.strftime("%-I:%M %p ET"))
        new = odds_feeds.merge_snapshot(snap, espn_rows + dk_rows, starts, fetched_at, now)
        old = snap.astype(str).sort_values(["game", "market", "player"], kind="stable").reset_index(drop=True)
        if not new.equals(old):
            status["saved"] = save_auto_snapshot(date_str, new, sha) or "ok"
            snap = new
    lines, n = lines_from_df(snap, "feed")
    return lines, n, status


@st.cache_data(ttl=900, show_spinner="Fetching DraftKings odds...")
def load_odds_api(api_key, date_str, include_props):
    """DraftKings lines from The Odds API. Returns (lines, count, error)."""
    out, n = empty_lines(), 0
    base = {"apiKey": api_key, "regions": "us", "bookmakers": "draftkings", "oddsFormat": "american"}
    try:
        resp = requests.get(f"{ODDS_API}/odds", params={**base, "markets": "h2h,totals"}, timeout=20)
        resp.raise_for_status()
        events = resp.json()
    except Exception as exc:  # noqa: BLE001
        return out, 0, str(exc)
    keep = []
    for ev in events:
        start = datetime.datetime.fromisoformat(ev["commence_time"].replace("Z", "+00:00")).astimezone(EST)
        if start.strftime("%Y-%m-%d") != date_str:
            continue
        away, home = TEAM_ABBR.get(ev.get("away_team")), TEAM_ABBR.get(ev.get("home_team"))
        if not (away and home):
            continue
        keep.append((ev["id"], away, home))
        for bk in ev.get("bookmakers", []):
            for m in bk.get("markets", []):
                if m["key"] == "h2h":
                    for o in m["outcomes"]:
                        ab = TEAM_ABBR.get(o["name"])
                        if ab:
                            out["ml"].setdefault((away, home), {})[ab] = int(o["price"])
                            n += 1
                elif m["key"] == "totals":
                    t = {"line": None, "over": None, "under": None}
                    for o in m["outcomes"]:
                        t["line"] = float(o.get("point")) if o.get("point") is not None else t["line"]
                        t["over" if o["name"] == "Over" else "under"] = int(o["price"])
                    out["total"][(away, home)] = t
                    n += 1
        out["src"][(away, home, "ML")] = out["src"][(away, home, "TOT")] = "Odds API"
    if include_props:
        prop_map = {"player_shots_on_goal": "SOG", "player_points": "Pts", "player_goal_scorer_anytime": "Goal"}
        for eid, away, home in keep:
            try:
                resp = requests.get(f"{ODDS_API}/events/{eid}/odds",
                                    params={**base, "markets": ",".join(prop_map)}, timeout=20)
                resp.raise_for_status()
                ev = resp.json()
            except Exception:  # noqa: BLE001
                continue
            for bk in ev.get("bookmakers", []):
                for m in bk.get("markets", []):
                    mkt = prop_map.get(m["key"])
                    if not mkt:
                        continue
                    for o in m["outcomes"]:
                        player = o.get("description") or o.get("name")
                        rec = out["player"].setdefault((away, home, norm_name(player), mkt),
                                                       {"line": 0.5 if mkt == "Goal" else None, "over": None, "under": None})
                        out["player"].setdefault((norm_name(player), mkt), rec)
                        if o.get("point") is not None:
                            rec["line"] = float(o["point"])
                        side = "under" if o.get("name") in ("Under", "No") else "over"
                        rec[side] = int(o["price"])
                        n += 1
    return out, n, None


def saved_lines(date_str):
    """A past slate's pregame lines: the free-feed snapshot, with screenshot lines on top."""
    file_l, n_file = load_file_lines(date_str)
    try:
        snap, _ = load_auto_snapshot(_gh_token(), date_str)
        auto_l, n_auto = lines_from_df(snap, "feed")
    except Exception:  # noqa: BLE001
        auto_l, n_auto = empty_lines(), 0
    return merge_lines(auto_l, file_l), n_file + n_auto


def merge_lines(*sources):
    """Later sources win where two have the same line."""
    out = empty_lines()
    for src in sources:
        for k in out:
            for key, val in src.get(k, {}).items():
                if k in ("ml", "p1ml", "p1pl", "p1tnb"):
                    out[k].setdefault(key, {}).update(val)
                else:
                    out[k][key] = val
    return out


def side_price(dk_rec, line, side):
    """DK odds for one side, only if the DK line matches the line being priced."""
    if not dk_rec or dk_rec.get("line") is None or line is None or abs(dk_rec["line"] - line) > 1e-9:
        return None, None
    mine = dk_rec.get("over" if side == "Over" else "under")
    other = dk_rec.get("under" if side == "Over" else "over")
    return mine, other



@st.cache_data(ttl=30, show_spinner=False)
def load_landing(game_id):
    resp = requests.get(f"{NHL_API}/gamecenter/{game_id}/landing", timeout=15)
    resp.raise_for_status()
    return resp.json()


def p1_result(landing, aa, ha):
    """1st-period goals per team and the earliest goal time (minutes) from the NHL landing feed; None if missing."""
    scoring = ((landing or {}).get("summary") or {}).get("scoring")
    if scoring is None:
        return None
    a1 = h1 = 0
    first = None
    for per in scoring:
        if (per.get("periodDescriptor") or {}).get("number") != 1:
            continue
        for gl in per.get("goals") or []:
            team = gl.get("teamAbbrev")
            team = team.get("default") if isinstance(team, dict) else team
            is_home = gl.get("isHome")
            if is_home is None:
                is_home = team == ha
            if is_home:
                h1 += 1
            else:
                a1 += 1
            try:
                mm, ss = str(gl.get("timeInPeriod", "20:00")).split(":")
                t = int(mm) + int(ss) / 60.0
            except ValueError:
                t = 20.0
            first = t if first is None else min(first, t)
    return {"a1": a1, "h1": h1, "first": first}


def p1_progress(live):
    """(share of the 1st period played or None before puck drop, 1st period over?, minutes played in it)."""
    if not live or live.get("gameState") not in LIVE_STATES + FINAL_STATES:
        return None, False, 0.0
    if live.get("gameState") in FINAL_STATES:
        return 1.0, True, 20.0
    num = (live.get("periodDescriptor") or {}).get("number") or 1
    clock = live.get("clock") or {}
    if num > 1 or clock.get("inIntermission"):
        return 1.0, True, 20.0
    try:
        mm, ss = str(clock.get("timeRemaining", "20:00")).split(":")
        mins = 20.0 - (int(mm) + int(ss) / 60.0)
    except ValueError:
        mins = 0.0
    mins = max(min(mins, 20.0), 0.0)
    return mins / 20.0, False, mins


def p1_ml_status(pick, aa, a1, h1, done):
    """pick is a team abbreviation or 'TIE'."""
    if pick == "TIE":
        if done:
            return "hit" if a1 == h1 else "miss"
        return "on" if a1 == h1 else "off"
    mine, theirs = (a1, h1) if pick == aa else (h1, a1)
    if done:
        return "hit" if mine > theirs else "miss"
    return "on" if mine > theirs else ("off" if mine < theirs else "tied")


P1_MARKETS = ("P1 Total", "P1 ML", "F10", "P1 PL", "P1 TNB")


def p1_extra_cands(aa, ha, sim, dk, game_lbl):
    """DK-priced 1st-period puck line (+/-0.5) and tie-no-bet candidates, per market, for value_side."""
    out = {}
    win = {aa: sim["p1_a_win"], ha: sim["p1_h_win"]}
    pl = (dk or {}).get("p1pl", {}).get((aa, ha), {})
    cands = []
    for team, opp in ((aa, ha), (ha, aa)):
        rec = pl.get(team)
        if rec:
            p = win[team] + (sim["p1_tie"] if rec["line"] > 0 else 0.0)
            cands.append((f"{team} {rec['line']:+g} 1st period ({game_lbl})", (team, rec["line"]), p,
                          rec["odds"], (pl.get(opp) or {}).get("odds")))
    if cands:
        out["P1 PL"] = cands
    tnb = (dk or {}).get("p1tnb", {}).get((aa, ha), {})
    decided = max(win[aa] + win[ha], 1e-9)
    cands = [(f"{team} 1st period, tie no bet ({game_lbl})", team, win[team] / decided, tnb.get(team), tnb.get(opp))
             for team, opp in ((aa, ha), (ha, aa)) if tnb.get(team) is not None]
    if cands:
        out["P1 TNB"] = cands
    return out


def p1_extra_status(market, side, aa, a1, h1, done):
    team, line = side if market == "P1 PL" else (side, 0.0)
    mine, theirs = (a1, h1) if team == aa else (h1, a1)
    if market == "P1 TNB" and done and mine == theirs:
        return "push"
    margin = mine - theirs + line
    if done:
        return "hit" if margin > 0 else "miss"
    if market == "P1 TNB" and mine == theirs:
        return "tied"
    return "on" if margin > 0 else "off"


def f10_status(side, first, mins, done):
    """'Over' = yes, a goal in the first 10:00 of the game."""
    scored = first is not None and first < 10.0
    if scored or mins >= 10.0 or done:
        return "hit" if scored == (side == "Over") else "miss"
    return "on" if side == "Under" else "off"


def fmt_odds(o):
    return f"{o:+d}" if o is not None else "NA"


def dk_cell(dk_rec, mean, market_label):
    """Compact 'O0.5 -180 · edge +4' for a player table, or NA."""
    if not dk_rec or dk_rec.get("line") is None or dk_rec.get("over") is None:
        return "<span class='card-sub'>NA</span>"
    p_o, p_u, _ = line_probs(float(mean), dk_rec["line"])
    side = "Over" if p_o >= p_u else "Under"
    mine, other = side_price(dk_rec, dk_rec["line"], side)
    imp = implied_no_vig(mine, other)
    if imp is None:
        return f"O{dk_rec['line']:g} {fmt_odds(dk_rec['over'])}"
    p = p_o if side == "Over" else p_u
    edge = (p - imp) * 100
    color = "#86efac" if edge >= 3 else ("#fca5a5" if edge <= -3 else "#cbd5e1")
    return f"{side[0]}{dk_rec['line']:g} {fmt_odds(mine)} · <b style='color:{color}'>{edge:+.0f}</b>"


# ----------------------------------------------------------------------------
# Bets board helpers
# ----------------------------------------------------------------------------
STATUS_ICON = {"pregame": "⚪", "on": "🟢", "off": "🟠", "tied": "🟡", "hit": "✅", "miss": "❌", "push": "➖", "na": "❔"}
STATUS_TEXT = {"pregame": "Pregame", "on": "On pace", "off": "Off pace", "tied": "Tied",
               "hit": "Hit", "miss": "Miss", "push": "Push", "na": "No period data yet"}



def default_total_line(proj_tot):
    return 6.5 if proj_tot >= 6.0 else 5.5


def default_sog_line(mean):
    return 1.5 if mean < 2.2 else (2.5 if mean < 3.4 else 3.5)


def elapsed_fraction(live):
    """Share of regulation played (0-1) from a scoreboard entry; None before puck drop."""
    if not live or live.get("gameState") not in LIVE_STATES + FINAL_STATES:
        return None
    if live.get("gameState") in FINAL_STATES:
        return 1.0
    pdesc = live.get("periodDescriptor", {}) or {}
    clock = live.get("clock", {}) or {}
    num = pdesc.get("number") or 1
    if num > 3 or pdesc.get("periodType") in ("OT", "SO"):
        return 1.0
    if clock.get("inIntermission"):
        return min(num * 20.0 / 60.0, 1.0)
    try:
        mm, ss = str(clock.get("timeRemaining", "20:00")).split(":")
        remaining = int(mm) + int(ss) / 60.0
    except ValueError:
        remaining = 20.0
    return max(min(((num - 1) * 20.0 + (20.0 - remaining)) / 60.0, 1.0), 0.0)


def grade_count(side, line, current, final, frac):
    """Status for an over/under on a counting stat (goals, SOG, points)."""
    if frac is None:
        return "pregame", None
    pace = current / max(frac, 0.08) if frac < 1.0 else float(current)
    if side == "Over" and current > line:
        return "hit", pace
    if side == "Under" and current > line:
        return "miss", pace
    if final:
        if current == line:
            return "push", pace
        return ("hit" if side == "Under" else "miss"), pace
    return ("on" if (pace > line) == (side == "Over") else "off"), pace


def choose_side(p_over, p_under, odds_over, odds_under):
    """Pick the side with the higher model chance; return side, model %, odds, implied %, edge.
    Implied % is no-vig when both sides' odds are known."""
    if p_over >= p_under:
        side, p, odds, other = "Over", p_over, odds_over, odds_under
    else:
        side, p, odds, other = "Under", p_under, odds_under, odds_over
    imp = implied_no_vig(odds, other)
    edge = (p - imp) * 100 if imp else None
    return side, p, odds, imp, edge


def price_pick(p_over, p_under, line, ov, dk_rec):
    """Choose the model's side and price it: manual odds win, else DK odds at a matching line, else NA."""
    side = "Over" if p_over >= p_under else "Under"
    if "odds" in ov:
        side, p, odds, imp, edge = choose_side(p_over, p_under, ov["odds"], ov["odds"])
        imp = american_to_prob(odds)
        return side, p, odds, imp, ((p - imp) * 100 if imp else None), "Manual"
    o_over, o_under = side_price(dk_rec, line, "Over")
    side, p, odds, imp, edge = choose_side(p_over, p_under, o_over, o_under)
    return side, p, odds, imp, edge, "DK"


def ev_per_100(p, odds):
    """Expected profit on a $100 stake at American odds, given the model's win chance."""
    if odds is None:
        return None
    win = odds if odds > 0 else 10000.0 / abs(odds)
    return p * win - (1 - p) * 100


def value_side(cands):
    """Best-edge side among (label, side, p, odds, other_odds) candidates priced by DK; None if no odds."""
    best = None
    for c in cands:
        label, side, p, odds, other = c[:5]
        imp = c[5] if len(c) > 5 else implied_no_vig(odds, other)
        if imp is None:
            continue
        edge = (p - imp) * 100
        if best is None or edge > best["edge"]:
            best = {"pick": label, "side": side, "p": p, "odds": odds, "other": other, "imp": imp, "edge": edge,
                    "ev": ev_per_100(p, odds)}
    return best


def bet_row_label(b):
    icon = STATUS_ICON[b["status"]]
    if b["odds"] is not None:
        price = f" · {b['src']} {fmt_odds(b['odds'])}"
        price += f" · edge {b['edge']:+.0f}" if b["edge"] is not None else ""
    else:
        price = " · DK NA"
    return f"{icon} **{b['pick']}** · {b['p']*100:.0f}%{price} · {b['now']}"


def bet_detail_card(b):
    odds_txt = f"{b['src']} {fmt_odds(b['odds'])}" if b["odds"] is not None else "DK NA"
    imp_txt = f"{b['imp']*100:.1f}%" if b["imp"] else "NA"
    edge_txt = f"{b['edge']:+.1f}%" if b["edge"] is not None else "NA"
    return f"""
    <div class='card'>
      <div class='section'>{b['pick']} <span class='card-sub'>· {b['game']} · {b['time']}</span></div>
      <div class='tbl-wrap'><table class='tbl'>
        <tr><th>Pregame (locked)</th><th>Live / result</th></tr>
        <tr><td>Proj {b['proj_txt']}<br>Model {b['p']*100:.1f}% · fair {prob_to_american(b['p'])}</td>
            <td>{STATUS_ICON[b['status']]} {STATUS_TEXT[b['status']]}<br>{b['now']}</td></tr>
        <tr><td>Line {b['line_txt']} · {odds_txt}</td><td>Implied {imp_txt} · Edge {edge_txt}</td></tr>
      </table></div>
    </div>
    """


# ----------------------------------------------------------------------------
# App
# ----------------------------------------------------------------------------
st_html("<div style='font-size:22px;font-weight:800;margin:0 0 4px'>🏒 NHL Game Flow Model</div>")

est_now = datetime.datetime.now(EST)
# Date, goalie swaps and DK line sources live in one collapsed box; a warning shows above it only when needed.
alert_box = st.container()
settings = st.expander("⚙️ Settings: date, goalies, DK lines")
with settings:
    slate_date = st.date_input("Slate date (ET)", value=est_now.date())
date_str = slate_date.strftime("%Y-%m-%d")
prev_str = (slate_date - datetime.timedelta(days=1)).strftime("%Y-%m-%d")

try:
    teams_df, goalies_df, skaters_df = load_moneypuck(SEASON)
    sched = load_schedule(date_str)
    sched_prev = load_schedule(prev_str)
except Exception as exc:  # noqa: BLE001
    st.error(f"Could not load data: {exc}")
    st.stop()

games = games_on(sched, date_str)
b2b_teams = teams_played_on(sched_prev, prev_str)
model = Model(teams_df, goalies_df, skaters_df, b2b_teams, goalies_prev=load_prev_goalies(SEASON))

st_html(
    f"<div class='meta'>📅 <b>{slate_date:%a %b %-d}</b> · {len(games)} games"
    + (f" · B2B: <b>{', '.join(sorted(b2b_teams))}</b>" if b2b_teams else "") + "</div>")

if not games:
    st.info("No games scheduled for this date.")
    st.stop()

# Goalie overrides (shared by Games and Props tabs)
if "goalie_overrides" not in st.session_state:
    st.session_state.goalie_overrides = {}
overrides = st.session_state.goalie_overrides

slate_teams = sorted({g["away"] for g in games} | {g["home"] for g in games})
with settings:
    st_html("<div class='section'>🥅 Goalie overrides</div>")
    c1, c2 = st.columns(2)
    sel_team = c1.selectbox("Team", slate_teams, key="ovr_team")
    options = model.team_goalies(sel_team)["name"].tolist()
    current = overrides.get(sel_team, options[0] if options else None)
    sel_goalie = c2.selectbox(
        "Goalie", options, index=options.index(current) if current in options else 0, key=f"ovr_goalie_{sel_team}"
    )
    b1, b2 = st.columns(2)
    if b1.button("Swap & re-sim", type="primary", width="stretch") and sel_goalie:
        overrides[sel_team] = sel_goalie
    if b2.button("Reset all", width="stretch"):
        overrides.clear()
    if overrides:
        st.caption("Active: " + ", ".join(f"{t}: {n}" for t, n in sorted(overrides.items())))

# Box scores for games at or past warmups: confirmed starting goalies and dressed lineups.
boxes = {}
_soon = datetime.datetime.now(EST) + datetime.timedelta(minutes=45)
for g in games:
    if g["state"] != "FUT" or g["start"] <= _soon:
        try:
            boxes[g["id"]] = load_boxscore(g["id"])
        except Exception:  # noqa: BLE001
            pass


# Published starters, injuries and scratches: only for tonight and later. Past nights use the box score.
published_goalies, team_news, league_injuries, last_starters = {}, {}, {}, {}
if slate_date >= est_now.date():
    published_goalies = load_published_goalies(date_str)
    team_news, league_injuries = load_team_news(tuple(slate_teams))
    for pg in games_on(sched_prev, prev_str):       # who started last night, for teams on a back-to-back
        need = {t for t in (pg["away"], pg["home"]) if t in slate_teams
                and (published_goalies.get(t) or {}).get("status") not in ("confirmed", "likely")}
        if need:
            try:
                pbox = load_final_boxscore(pg["id"])
            except Exception:  # noqa: BLE001
                continue
            for s_, k_ in (("away", "awayTeam"), ("home", "homeTeam")):
                last_starters[pg[s_]] = starter_goalie_id(pbox, k_)


def resolve_goalie(g, side, use_override=True):
    """Manual override > NHL box score > published starter > on a back-to-back, not last night's starter > most GP."""
    abbr = g[side]
    box_side = "awayTeam" if side == "away" else "homeTeam"
    return model.get_goalie(
        abbr,
        overrides.get(abbr) if use_override else None,
        starter_goalie_id(boxes.get(g["id"]), box_side),
        published=published_goalies.get(abbr),
        not_goalie_id=last_starters.get(abbr) if abbr in b2b_teams else None,
    )


def ruled_out(team):
    """Name keys of a team's skaters listed as injured. DailyFaceoff's current lines beat an ESPN 'Out'."""
    news = team_news.get(team) or {}
    espn = {k for k, st_ in league_injuries.get(team, {}).items() if st_.lower() in lineups.OUT_STATUSES}
    return set(news.get("out", ())) | (espn - set(news.get("lineup", ())))


with settings:
    if slate_date >= est_now.date():
        n_conf = sum(1 for t in slate_teams if (published_goalies.get(t) or {}).get("status") == "confirmed")
        n_lines = sum(1 for t in slate_teams if team_news.get(t))
        st.caption(f"{'✅' if published_goalies else '❌'} Starting goalies: {n_conf} of {len(slate_teams)} confirmed "
                   f"(DailyFaceoff, ESPN)  \n{'✅' if n_lines or league_injuries else '❌'} Injuries: "
                   f"{n_lines} of {len(slate_teams)} team pages, ESPN {'ok' if league_injuries else 'down'}")


# DraftKings lines: free feeds (ESPN game lines, DK props), then the screenshot lines file, then The Odds API
# if a key is set. Later sources win where two have the same line, so screenshots fill or fix feed gaps.
try:
    auto, n_auto, feed_status = auto_lines(date_str, games, datetime.datetime.now(EST))
except Exception as exc:  # noqa: BLE001
    auto, n_auto, feed_status = empty_lines(), 0, {"espn": f"error ({exc})", "dk": None, "fetched": None, "saved": None}
try:
    file_lines, n_file = load_file_lines(date_str)
except Exception:  # noqa: BLE001
    file_lines, n_file = empty_lines(), 0
try:
    odds_key = st.secrets.get("ODDS_API_KEY")
except Exception:  # noqa: BLE001
    odds_key = None
api_lines, n_api, api_err = empty_lines(), 0, None
dk_lines = merge_lines(auto, file_lines)


def feed_ok(msg):
    return bool(msg) and msg[0].isdigit()


def lines_source_summary(dk):
    """One row per game: where its game lines and props came from."""
    rows = []
    for g in games:
        k = (g["away"], g["home"])
        gsrc = sorted({dk["src"][(*k, m)] for m in ("ML", "TOT") if (*k, m) in dk["src"]})
        psrc = sorted({dk["src"][(*k, m)] for m in ("SOG", "Pts", "Goal") if (*k, m) in dk["src"]})
        n_props = sum(1 for key in dk["player"] if len(key) == 4 and key[:2] == k)
        rows.append(f"<tr><td><b>{g['away']} @ {g['home']}</b></td>"
                    f"<td>{' + '.join(gsrc) or 'NA'}</td>"
                    f"<td>{(' + '.join(psrc) + f' ({n_props})') if psrc else 'NA'}</td></tr>")
    return ("<div class='tbl-wrap'><table class='tbl'><tr><th>Game</th><th>ML / total</th><th>Props</th></tr>"
            + "".join(rows) + "</table></div>")


feeds_down = not (feed_ok(feed_status.get("espn")) and feed_ok(feed_status.get("dk")))
if feed_status.get("fetched") and feeds_down:
    alert_box.warning("⚠️ The free DK feeds are down: send DK screenshots. Details in ⚙️ Settings.")
with settings:
    st_html("<div class='section'>📈 DraftKings lines</div>")
    if feed_status.get("fetched"):
        st.caption(f"Free feeds, checked {feed_status['fetched']} (refetched hourly until each game starts, "
                   "then that game's pregame lines are kept)")
        st_html(f"<div class='meta'>{'✅' if feed_ok(feed_status['espn']) else '❌'} Game lines from ESPN: "
                f"{feed_status['espn']}<br>{'✅' if feed_ok(feed_status['dk']) else '❌'} Props from DraftKings: "
                f"{feed_status['dk']}<br>📸 Screenshot file: {f'{n_file} lines' if n_file else 'none'}</div>")
        if feed_status.get("saved") not in (None, "ok", "no GITHUB_TOKEN"):
            st.caption(f"Couldn't save the lines snapshot: {feed_status['saved']}")
    else:
        st.caption(f"Saved pregame lines: {n_auto} from the free feeds, {n_file} from screenshots.")
    if games:
        st_html(lines_source_summary(dk_lines))
    if odds_key:
        want_props = st.toggle("Also fetch DK player props from The Odds API (uses credits)", value=False, key="odds_props")
        api_lines, n_api, api_err = load_odds_api(odds_key, date_str, want_props)
        st.caption(f"The Odds API: {n_api} prices" if not api_err else f"The Odds API error: {api_err}")
        dk_lines = merge_lines(dk_lines, api_lines)
    st.caption("Picks without a DK line show NA. Screenshot lines win where both have the same line.")
    c1, c2 = st.columns(2)
    if c1.button("↻ Refresh odds", width="stretch", key="feed_refresh"):
        st.session_state["feed_bust"] = st.session_state.get("feed_bust", 0) + 1
        st.rerun()
    c2.link_button("Open NHL on DraftKings ↗", DK_NHL_URL, width="stretch")

tab_bets, tab_games, tab_props, tab_rec = st.tabs(["Tonight", "Games", "Props", "Record"])
with tab_games:
    games_box = st.container()     # every game: projection before puck drop, live score after (filled below)
    power_box = st.container()     # power rankings and head to head, in a drop-down under the games

# ----------------------------------------------------------------------------
# Power rankings + head to head
# ----------------------------------------------------------------------------
def _signed(x, d=2):
    return f"{x:+.{d}f}"


def _tone(x, good=0.0, scale=1.0):
    """Green for good, red for bad, grey near zero."""
    if x >= good + 0.15 * scale:
        return "#86efac"
    if x <= good - 0.15 * scale:
        return "#fca5a5"
    return "#cbd5e1"


def power_table_html(rows, view):
    if view == "Ranking":
        head = "<tr><th>#</th><th>Team</th><th>Power</th><th>Win% vs avg</th><th>Record</th><th>L10</th></tr>"
        body = ""
        for r in rows:
            f = r["form"]
            trend = " 🔥" if r["hot"] >= 0.6 else (" 🧊" if r["hot"] <= -0.6 else "")
            body += (f"<tr><td>{r['rank']}</td><td><b>{r['team']}</b>{trend}</td>"
                     f"<td><b style='color:{_tone(r['power'])}'>{_signed(r['power'])}</b></td>"
                     f"<td>{r['win_avg']*100:.0f}%</td>"
                     f"<td>{fmt_rec(f['rec']) if f else '—'}</td>"
                     f"<td>{(fmt_rec(f['l10']) + f' ({_signed(f['l10_gd'], 1)})') if f else '—'}</td></tr>")
    else:
        head = ("<tr><th>#</th><th>Team</th><th>5v5 xGF</th><th>5v5 xGA</th><th>PP xG</th><th>PK xGA</th>"
                "<th>G GSAx</th><th>CF%</th><th>HDCF%</th></tr>")
        body = ""
        for r in rows:
            body += (f"<tr><td>{r['rank']}</td><td><b>{r['team']}</b></td><td>{r['ev_gf']:.2f}</td><td>{r['ev_ga']:.2f}</td>"
                     f"<td>{r['pp_gf']:.2f}</td><td>{r['pk_ga']:.2f}</td>"
                     f"<td style='color:{_tone(r['gsax_g'], scale=0.5)}'>{_signed(r['gsax_g'])}</td>"
                     f"<td>{r['cf_pct']:.1f}</td><td>{r['hdcf_pct']:.1f}</td></tr>")
    return f"<div class='card'><div class='tbl-wrap'><table class='tbl'>{head}{body}</table></div></div>"


def h2h_html(ra, rb, sim, away, home, form):
    """Side-by-side metrics for two teams, better side in green, plus the model's game projection."""
    a_is_away = ra["team"] == away
    pa, ph = (sim["a_win"], sim["h_win"])
    p_a, p_b = (pa, ph) if a_is_away else (ph, pa)
    g_a, g_b = (sim["proj_a"], sim["proj_h"]) if a_is_away else (sim["proj_h"], sim["proj_a"])
    ta, tb = ra["team"], rb["team"]

    def row(label, va, vb, fmt, higher_better=True):
        if va is None or vb is None:
            ca = cb = "#cbd5e1"
        elif abs(va - vb) < 1e-9:
            ca = cb = "#cbd5e1"
        else:
            a_better = (va > vb) == higher_better
            ca, cb = ("#86efac", "#cbd5e1") if a_better else ("#cbd5e1", "#86efac")
        sa = fmt(va) if va is not None else "—"
        sb = fmt(vb) if vb is not None else "—"
        return f"<tr><td style='color:{ca}'><b>{sa}</b></td><td>{label}</td><td style='color:{cb};text-align:right'><b>{sb}</b></td></tr>"

    fa, fb = form.get(ta), form.get(tb)
    pct = lambda x: f"{x:.1f}%"  # noqa: E731
    two = lambda x: f"{x:.2f}"  # noqa: E731
    sgn = lambda x: _signed(x)  # noqa: E731
    rows = (
        row("Power rank", -ra["rank"], -rb["rank"], lambda x: f"#{-x}")
        + row("Power (goal diff / game)", ra["power"], rb["power"], sgn)
        + row("Win% vs average team", ra["win_avg"] * 100, rb["win_avg"] * 100, lambda x: f"{x:.0f}%")
        + row("Points", fa["pts"] if fa else None, fb["pts"] if fb else None,
              lambda x: f"{x}")
        + row(f"Last {FORM_GAMES} goal diff / game", fa["l10_gd"] if fa else None, fb["l10_gd"] if fb else None,
              lambda x: _signed(x, 1))
        + row("5v5 xGF / game", ra["ev_gf"], rb["ev_gf"], two)
        + row("5v5 xGA / game", ra["ev_ga"], rb["ev_ga"], two, higher_better=False)
        + row("xGF% (5v5)", ra["xgf_pct"], rb["xgf_pct"], pct)
        + row("CF% (5v5)", ra["cf_pct"], rb["cf_pct"], pct)
        + row("HDCF% (5v5)", ra["hdcf_pct"], rb["hdcf_pct"], pct)
        + row("PP xG / game", ra["pp_gf"], rb["pp_gf"], two)
        + row("PK xGA / game", ra["pk_ga"], rb["pk_ga"], two, higher_better=False)
        + row("Goalie GSAx / game", ra["gsax_g"], rb["gsax_g"], sgn)
    )
    rec_a = f" · {fmt_rec(fa['rec'])}" if fa else ""
    rec_b = f" · {fmt_rec(fb['rec'])}" if fb else ""
    ga_lbl = f"{ra['goalie']['name']}"
    gb_lbl = f"{rb['goalie']['name']}"
    series = ""
    if fa:
        meet = [x for x in fa["games"] if x["opp"] == tb]
        for x in meet:
            sfx = "" if x["last"] == "REG" else f" {x['last']}"
            ag_, hg_ = (x["gf"], x["ga"]) if x["away"] == ta else (x["ga"], x["gf"])
            series += f"<tr><td>{x['date'][5:]}</td><td>{x['away']} @ {x['home']}</td><td><b>{ag_}–{hg_}</b>{sfx}</td></tr>"
    series_html = (f"<div class='card'><div class='section'>Season series</div><div class='tbl-wrap'><table class='tbl'>"
                   f"<tr><th>Date</th><th>Game</th><th>Final</th></tr>{series}</table></div></div>") if series else ""
    return f"""
    <div class='card'>
      <div class='card-head'><div class='card-title'>{away} @ {home}</div>
        <div class='card-sub'>model sim · projected #1 goalies · no B2B</div></div>
      <div class='summary'>
        <span><b>{ta}</b> {p_a*100:.1f}% ({prob_to_american(p_a)})</span>
        <span><b>{tb}</b> {p_b*100:.1f}% ({prob_to_american(p_b)})</span>
      </div>
      <div class='summary'>
        <span>Proj {ta} {g_a:.2f} – {tb} {g_b:.2f}</span>
        <span>Total {sim['proj_tot']:.2f} · O5.5 {sim['o55']*100:.0f}%</span>
      </div>
      <div class='tbl-wrap'><table class='tbl'>
        <tr><th>{ta}{rec_a}</th><th></th><th style='text-align:right'>{tb}{rec_b}</th></tr>
        {rows}
        <tr><td>{ga_lbl}</td><td>Goalie</td><td style='text-align:right'>{gb_lbl}</td></tr>
      </table></div>
    </div>
    {series_html}
    """


with power_box:
    with st.expander("🏆 Power rankings & head to head"):
        try:
            _end = min(slate_date, est_now.date()) - datetime.timedelta(days=1)
            finals_pw = load_season_games(SEASON_START.isoformat(), _end.isoformat())[0] if _end >= SEASON_START else []
        except Exception:  # noqa: BLE001
            finals_pw = []
        form = team_form(finals_pw)
        neutral = Model(teams_df, goalies_df, skaters_df, set(), goalies_prev=load_prev_goalies(SEASON))   # no B2B: these are season-long ratings
        ranks = power_rankings(neutral, form)
        by_team = {r["team"]: r for r in ranks}

        st_html("<div class='section'>⚔️ Head to head</div>")
        team_list = [r["team"] for r in ranks]
        alpha = sorted(team_list)
        first = games[0] if games else None
        da = first["away"] if first and first["away"] in by_team else alpha[0]
        db = first["home"] if first and first["home"] in by_team else alpha[1]
        c1, c2 = st.columns(2)
        t_a = c1.selectbox("Team A", alpha, index=alpha.index(da), key="h2h_a")
        t_b = c2.selectbox("Team B", alpha, index=alpha.index(db), key="h2h_b")
        venue = st.radio("Home ice", [f"{t_b} home", f"{t_a} home"], horizontal=True, key="h2h_venue")
        if t_a == t_b:
            st.info("Pick two different teams.")
        else:
            away, home = (t_a, t_b) if venue.startswith(t_b) else (t_b, t_a)
            try:
                ra, rb = by_team[t_a], by_team[t_b]
                sim = neutral.simulate_game(away, home, by_team[away]["goalie"], by_team[home]["goalie"])
                st_html(h2h_html(ra, rb, sim, away, home, form))
            except Exception as exc:  # noqa: BLE001
                st.error(f"Could not compare {t_a} and {t_b}: {exc}")

        st.divider()
        st_html("<div class='section'>🏆 Power rankings</div>")
        pv = st.radio("Show", ["Ranking", "Underlying metrics"], horizontal=True, key="power_view")
        st_html(power_table_html(ranks, pv))
        st.caption(
            f"Power = projected goal differential per game at neutral ice vs a league-average team, built from the "
            f"game model (score/venue-adjusted 5v5 xG, PP and PK xG over projected penalty minutes, the #1 goalie's "
            f"regressed GSAx, other goals)"
            + (f", with {FORM_WEIGHT:.0%} from actual goal differential over the last {FORM_GAMES} games" if FORM_WEIGHT else
               f". Last {FORM_GAMES} is shown for context but not counted: this season it didn't help predict results")
            + f". Win% vs avg includes OT. 🔥/🧊 = last {FORM_GAMES} running 0.6+ goals/game above or "
            "below the model. Metrics are per game. Head to head uses the game model alone (no form), the same "
            "sims as the Games tab, minus B2B.")


def project_game(g):
    """Goalies and skater projections for one game, using the best available lineup."""
    aa, ha = g["away"], g["home"]
    box = boxes.get(g["id"])
    a_ids, h_ids = dressed_ids(box, "awayTeam") if box else None, dressed_ids(box, "homeTeam") if box else None
    lineup_src = "tonight's dressed lineups" if (a_ids and h_ids) else "current NHL rosters"
    if not (a_ids and h_ids) and g["start"] <= _soon:   # official scratches, posted shortly before puck drop
        scr = load_scratches(g["id"])
    else:
        scr = {}
    a_drop = set() if a_ids else ruled_out(aa)
    h_drop = set() if h_ids else ruled_out(ha)
    a_ids = a_ids or (load_roster(aa) or set()) - scr.get("away", set())
    h_ids = h_ids or (load_roster(ha) or set()) - scr.get("home", set())
    if a_drop or h_drop:
        lineup_src = "current NHL rosters minus injured players"
    if not (a_ids and h_ids):
        lineup_src = "MoneyPuck season data (roster unavailable)"
    ag, hg = resolve_goalie(g, "away"), resolve_goalie(g, "home")
    df_a = model.project_skaters(aa, ha, False, hg["adj60"], player_ids=a_ids)
    df_h = model.project_skaters(ha, aa, True, ag["adj60"], player_ids=h_ids)
    if a_drop:
        df_a = df_a[~df_a["name"].map(norm_name).isin(a_drop)]
    if h_drop:
        df_h = df_h[~df_h["name"].map(norm_name).isin(h_drop)]
    return ag, hg, df_a, df_h, lineup_src


with tab_props:
    # -- Player search + prop line checker --------------------------------
    st_html("<div class='section'>🔎 Player search</div>")
    index = []
    for g in games:
        try:
            ag, hg, df_a, df_h, _ = project_game(g)
        except Exception:  # noqa: BLE001
            continue
        for df, team, opp, opp_g in ((df_a, g["away"], g["home"], hg), (df_h, g["home"], g["away"], ag)):
            for _, r in df.iterrows():
                index.append({**r.to_dict(), "team": team, "opp": opp, "opp_goalie": opp_g, "time": g["time"],
                              "game": (g["away"], g["home"])})
    index.sort(key=lambda r: r["name"])
    labels_ix = [f"{r['name']} ({r['team']} vs {r['opp']})" for r in index]
    sel = st.selectbox("Player", labels_ix, index=None, placeholder="Type a name: anyone playing tonight", key="search_player")
    if sel:
        r = index[labels_ix.index(sel)]
        st_html(
            props_card(f"{r['name']} · {r['team']} vs {r['opp']} ({r['time']}) · opp G {r['opp_goalie']['name']}{goalie_badges(r['opp_goalie'])}",
                       pd.DataFrame([r]), dk_lines))
        with st.expander("🧮 Check a line: model % and edge vs any odds"):
            markets = {"Shots on Goal": ("sog", 2.5), "Points": ("pts", 0.5), "Goals": ("xg", 0.5)}
            c1, c2 = st.columns(2)
            market = c1.selectbox("Market", list(markets), key="lc_market")
            key, default_line = markets[market]
            line = c2.number_input("Line", min_value=0.0, max_value=15.0, value=default_line, step=0.5, key=f"lc_line_{key}")
            c3, c4 = st.columns(2)
            o_odds = c3.number_input("Over odds (American)", value=-110, step=5, key="lc_over")
            u_odds = c4.number_input("Under odds (American)", value=-110, step=5, key="lc_under")

            lam = float(r[key])
            p_over, p_under, p_push = line_probs(lam, line)
            imp_o, imp_u = american_to_prob(o_odds), american_to_prob(u_odds)
            if imp_o and imp_u:
                vig = imp_o + imp_u
                imp_o, imp_u = imp_o / vig, imp_u / vig
            # Edge vs. no-vig market, using probabilities that exclude pushes.
            settled = max(p_over + p_under, 1e-9)
            m_o, m_u = p_over / settled, p_under / settled
            edge_o = (m_o - imp_o) * 100 if imp_o else None
            edge_u = (m_u - imp_u) * 100 if imp_u else None

            def edge_cell(e):
                if e is None:
                    return "—"
                color = "#86efac" if e >= 3 else ("#fca5a5" if e <= -3 else "#cbd5e1")
                return f"<b style='color:{color}'>{e:+.1f}%</b>"

            push_txt = f" · Push {p_push*100:.0f}%" if p_push > 0 else ""
            st_html(
                f"""
                <div class='card'>
                  <div class='section'>{market} {line:g} · model mean {lam:.2f}{push_txt}</div>
                  <div class='tbl-wrap'><table class='tbl'>
                    <tr><th>Side</th><th>Model %</th><th>Fair odds</th><th>Market (no-vig)</th><th>Edge</th></tr>
                    <tr><td><b>Over</b></td><td>{p_over*100:.1f}%</td><td>{prob_to_american(m_o)}</td><td>{f"{imp_o*100:.1f}%" if imp_o else "—"}</td><td>{edge_cell(edge_o)}</td></tr>
                    <tr><td><b>Under</b></td><td>{p_under*100:.1f}%</td><td>{prob_to_american(m_u)}</td><td>{f"{imp_u*100:.1f}%" if imp_u else "—"}</td><td>{edge_cell(edge_u)}</td></tr>
                  </table></div>
                </div>
                """)
            st.caption("Model % assumes a Poisson count around the projected mean. Edge is the model's chance minus the market's no-vig chance; green ≥ +3%.")
            st.link_button("Open NHL player props on DraftKings ↗", DK_NHL_URL, width="stretch")

    st.divider()

    view = st.radio("View", ["All players (ranked)", "By game"], horizontal=True, key="props_view")

    if view == "All players (ranked)":
        sort_opts = {"Points": "pts", "Shots on Goal": "sog", "Goals (xG)": "xg"}
        c1, c2 = st.columns(2)
        sort_by = c1.selectbox("Rank by", list(sort_opts), key="rank_by")
        top = c2.selectbox("Show", ["Top 25", "Top 50", "All"], index=1, key="rank_top")
        ranked = pd.DataFrame(index).sort_values(sort_opts[sort_by], ascending=False) if index else pd.DataFrame()
        if ranked.empty:
            st.info("No skater projections available for this slate.")
        else:
            if top != "All":
                ranked = ranked.head(int(top.split()[1]))
            st.caption(f"{len(ranked)} of {len(index)} skaters across {len(games)} games, ranked by projected {sort_by.lower()}.")
            mkt_key = {"Points": ("Pts", "pts"), "Shots on Goal": ("SOG", "sog"), "Goals (xG)": ("Goal", "xg")}[sort_by]
            st_html(ranked_card(f"Tonight's top projected {sort_by.lower()}", ranked, dk_lines, *mkt_key))

    else:
        # -- Full matchup board --------------------------------------------
        labels = [f"{g['away']} @ {g['home']} ({g['time']})" for g in games]
        pick = st.selectbox("Matchup", labels, key="props_game")
        g = games[labels.index(pick)]
        aa, ha = g["away"], g["home"]
        show = st.radio("Show", ["All", "Top 8", "Top 12"], horizontal=True, key="props_show")
        try:
            ag, hg, df_a, df_h, lineup_src = project_game(g)
            if show != "All":
                n = int(show.split()[1])
                df_a, df_h = df_a.head(n), df_h.head(n)
            st.caption(f"{len(df_a)} {aa} and {len(df_h)} {ha} skaters, from {lineup_src}. Sorted by projected points.")
            a_b = B2B_BADGE if aa in b2b_teams else ""
            h_b = B2B_BADGE if ha in b2b_teams else ""
            st_html(
                props_card(f"{aa}{a_b} Skaters (vs {hg['name']}{goalie_badges(hg)})", df_a, dk_lines, (aa, ha))
                + props_card(f"{ha}{h_b} Skaters (vs {ag['name']}{goalie_badges(ag)})", df_h, dk_lines, (aa, ha)))
        except Exception as exc:  # noqa: BLE001
            st.error(f"Could not project {aa} @ {ha}: {exc}")


def build_bets(scores, bet_overrides, dk):
    """Every game (ML, total) and player (SOG, points, goal) pick on the slate, with status.
    Also returns value picks: for each DK-priced market, the side (either one) with the biggest edge vs DK."""
    bets, values = [], []

    def add_value(v, base):
        if v:
            values.append({**base, **v})
    for g in games:
        aa, ha, gid = g["away"], g["home"], g["id"]
        live = scores.get(gid, {})
        frac = elapsed_fraction(live)
        final = live.get("gameState") in FINAL_STATES
        a_now = (live.get("awayTeam", {}) or {}).get("score") or 0
        h_now = (live.get("homeTeam", {}) or {}).get("score") or 0
        status_txt = game_status(g, live or None)
        clock_txt = status_txt["text"] if status_txt["kind"] == "live" else ("Final" if final else g["time"])
        game_lbl = f"{aa} @ {ha}"
        try:
            ag, hg, df_a, df_h, _ = project_game(g)
            sim = model.simulate_game(aa, ha, ag, hg)
        except Exception:  # noqa: BLE001
            continue

        # Moneyline: model's side; manual odds > DK odds > NA.
        bid = f"{gid}-ML"
        ov = bet_overrides.get(bid, {})
        pick_team = aa if sim["a_win"] >= sim["h_win"] else ha
        opp_team = ha if pick_team == aa else aa
        p = max(sim["a_win"], sim["h_win"])
        dk_ml = dk["ml"].get((aa, ha), {})
        if "odds" in ov:
            odds, other, src = ov["odds"], None, "Manual"
        else:
            odds, other, src = dk_ml.get(pick_team), dk_ml.get(opp_team), "DK"
        imp = implied_no_vig(odds, other)

        def ml_status(team):
            if frac is None:
                return "pregame"
            mine, theirs = (a_now, h_now) if team == aa else (h_now, a_now)
            if final:
                return "hit" if mine > theirs else "miss"
            return "on" if mine > theirs else ("off" if mine < theirs else "tied")

        status = ml_status(pick_team)
        now = g["time"] if frac is None else f"{aa} {a_now}–{h_now} {ha} · {clock_txt}"
        v = value_side([(f"{aa} ML", aa, sim["a_win"], dk_ml.get(aa), dk_ml.get(ha)),
                        (f"{ha} ML", ha, sim["h_win"], dk_ml.get(ha), dk_ml.get(aa))])
        if v:
            v["pick"] = f"{v['pick']} ({game_lbl})"
            add_value(v, {"kind": "Game", "market": "ML", "game": game_lbl, "time": g["time"],
                          "status": ml_status(v["side"]), "now": now, "ref": clv.make_ref("ML", game_lbl, v["side"]),
                          "proj_txt": f"{aa} {sim['proj_a']:.2f} – {sim['proj_h']:.2f} {ha}"})
        bets.append({"id": bid, "kind": "Game", "market": "ML", "pick": f"{pick_team} ML ({game_lbl})",
                     "game": game_lbl, "time": g["time"], "p": p, "odds": odds, "imp": imp, "src": src,
                     "edge": (p - imp) * 100 if imp else None, "line": None, "line_txt": "ML",
                     "proj_txt": f"{aa} {sim['proj_a']:.2f} – {sim['proj_h']:.2f} {ha}",
                     "status": status, "now": now})

        # Game total
        bid = f"{gid}-TOT"
        ov = bet_overrides.get(bid, {})
        dk_tot = dk["total"].get((aa, ha))
        line = ov.get("line", (dk_tot or {}).get("line") or default_total_line(sim["proj_tot"]))
        p_o, p_u, _ = pmf_over_under(sim["tot_pmf"], line)
        side, p, odds, imp, edge, src = price_pick(p_o, p_u, line, ov, dk_tot)
        status, pace = grade_count(side, line, a_now + h_now, final, frac)
        now = g["time"] if frac is None else f"{a_now + h_now} goals · {clock_txt}" + (f" · pace {pace:.1f}" if not final else "")
        if dk_tot and dk_tot.get("line") is not None:
            tl = dk_tot["line"]
            to, tu, _ = pmf_over_under(sim["tot_pmf"], tl)
            v = value_side([(f"{game_lbl} O {tl:g}", "Over", to, dk_tot.get("over"), dk_tot.get("under")),
                            (f"{game_lbl} U {tl:g}", "Under", tu, dk_tot.get("under"), dk_tot.get("over"))])
            if v:
                vs, _ = grade_count(v["side"], tl, a_now + h_now, final, frac)
                add_value(v, {"kind": "Game", "market": "Total", "game": game_lbl, "time": g["time"],
                              "status": vs, "now": now, "proj_txt": f"{sim['proj_tot']:.2f} goals",
                              "ref": clv.make_ref("Total", game_lbl, v["side"], tl)})
        bets.append({"id": bid, "kind": "Game", "market": "Total", "pick": f"{game_lbl} {side[0]} {line:g}",
                     "game": game_lbl, "time": g["time"], "p": p, "odds": odds, "imp": imp, "edge": edge, "src": src,
                     "line": line, "line_txt": f"{side} {line:g}", "proj_txt": f"{sim['proj_tot']:.2f} goals",
                     "status": status, "now": now})

        # 1st period: total, 3-way, goal in the first 10 minutes
        f1, p1_done, p1_mins = p1_progress(live)
        p1 = None
        if f1 is not None:
            try:
                p1 = p1_result(load_landing(gid), aa, ha)
            except Exception:  # noqa: BLE001
                p1 = None
        a1, h1 = (p1["a1"], p1["h1"]) if p1 else (0, 0)
        p1_now = g["time"] if f1 is None else (
            f"1st: {aa} {a1}–{h1} {ha} · {clock_txt}" if p1 else "No 1st-period data yet")
        p1_proj = f"1st: {aa} {sim['p1_a']:.2f} – {sim['p1_h']:.2f} {ha}"
        base = {"kind": "Game", "game": game_lbl, "time": g["time"], "now": p1_now}

        bid = f"{gid}-P1TOT"
        ov = bet_overrides.get(bid, {})
        dk_p1t = dk.get("p1total", {}).get((aa, ha))
        line = ov.get("line", (dk_p1t or {}).get("line") or 1.5)
        p_o, p_u, _ = pmf_over_under(sim["p1_pmf"], line)
        side, p, odds, imp, edge, src = price_pick(p_o, p_u, line, ov, dk_p1t)
        status = grade_count(side, line, a1 + h1, p1_done, f1)[0] if (p1 or f1 is None) else "na"
        bets.append({**base, "id": bid, "market": "P1 Total", "pick": f"{game_lbl} 1st period {side[0]} {line:g}",
                     "p": p, "odds": odds, "imp": imp, "edge": edge, "src": src, "line": line,
                     "line_txt": f"1st period {side} {line:g}", "proj_txt": f"{sim['p1_tot']:.2f} 1st-period goals",
                     "status": status})
        if dk_p1t and dk_p1t.get("line") is not None:
            tl = dk_p1t["line"]
            to, tu, _ = pmf_over_under(sim["p1_pmf"], tl)
            v = value_side([(f"{game_lbl} 1st period O {tl:g}", "Over", to, dk_p1t.get("over"), dk_p1t.get("under")),
                            (f"{game_lbl} 1st period U {tl:g}", "Under", tu, dk_p1t.get("under"), dk_p1t.get("over"))])
            if v:
                vs = grade_count(v["side"], tl, a1 + h1, p1_done, f1)[0] if (p1 or f1 is None) else "na"
                add_value(v, {**base, "market": "P1 Total", "status": vs,
                              "proj_txt": f"{sim['p1_tot']:.2f} 1st-period goals",
                              "ref": clv.make_ref("P1 Total", game_lbl, v["side"], tl)})

        bid = f"{gid}-P1ML"
        ov = bet_overrides.get(bid, {})
        dk_p1m = dk.get("p1ml", {}).get((aa, ha), {})
        outcomes = [(aa, sim["p1_a_win"]), (ha, sim["p1_h_win"]), ("TIE", sim["p1_tie"])]
        pick, p = max(outcomes, key=lambda o: o[1])
        if "odds" in ov:
            odds, imp, src = ov["odds"], american_to_prob(ov["odds"]), "Manual"
        else:
            odds, imp, src = dk_p1m.get(pick), implied_3way(dk_p1m, pick), "DK"
        def p1_lbl(k):
            return f"1st period tie ({game_lbl})" if k == "TIE" else f"{k} wins 1st period ({game_lbl})"
        status = p1_ml_status(pick, aa, a1, h1, p1_done) if f1 is not None and p1 else ("pregame" if f1 is None else "na")
        bets.append({**base, "id": bid, "market": "P1 ML", "pick": p1_lbl(pick), "p": p, "odds": odds, "imp": imp,
                     "edge": (p - imp) * 100 if imp else None, "src": src, "line": None, "line_txt": "1st period 3-way",
                     "proj_txt": p1_proj, "status": status})
        v = value_side([(p1_lbl(k), k, pk, dk_p1m.get(k), None, implied_3way(dk_p1m, k)) for k, pk in outcomes])
        if v:
            vs = p1_ml_status(v["side"], aa, a1, h1, p1_done) if f1 is not None and p1 else ("pregame" if f1 is None else "na")
            add_value(v, {**base, "market": "P1 ML", "status": vs, "proj_txt": p1_proj,
                          "ref": clv.make_ref("P1 ML", game_lbl, v["side"])})

        bid = f"{gid}-F10"
        ov = bet_overrides.get(bid, {})
        dk_f10 = dk.get("f10", {}).get((aa, ha))
        side, p, odds, imp, edge, src = price_pick(sim["f10"], 1 - sim["f10"], 0.5, ov, dk_f10)
        first = p1["first"] if p1 else None
        def f10_lbl(sd):
            return f"{game_lbl} goal in first 10 min: {'Yes' if sd == 'Over' else 'No'}"
        status = f10_status(side, first, p1_mins, p1_done) if f1 is not None and p1 else ("pregame" if f1 is None else "na")
        f10_proj = f"{sim['f10']*100:.0f}% chance of a goal by 10:00"
        bets.append({**base, "id": bid, "market": "F10", "pick": f10_lbl(side), "p": p, "odds": odds, "imp": imp,
                     "edge": edge, "src": src, "line": 0.5, "line_txt": "Goal in first 10 min",
                     "proj_txt": f10_proj, "status": status})
        if dk_f10:
            v = value_side([(f10_lbl("Over"), "Over", sim["f10"], dk_f10.get("over"), dk_f10.get("under")),
                            (f10_lbl("Under"), "Under", 1 - sim["f10"], dk_f10.get("under"), dk_f10.get("over"))])
            if v:
                vs = f10_status(v["side"], first, p1_mins, p1_done) if f1 is not None and p1 else ("pregame" if f1 is None else "na")
                add_value(v, {**base, "market": "F10", "status": vs, "proj_txt": f10_proj,
                              "ref": clv.make_ref("F10", game_lbl, v["side"], 0.5)})

        for mkt, cands in p1_extra_cands(aa, ha, sim, dk, game_lbl).items():
            v = value_side(cands)
            if v:
                vs = (p1_extra_status(mkt, v["side"], aa, a1, h1, p1_done) if f1 is not None and p1
                      else ("pregame" if f1 is None else "na"))
                add_value(v, {**base, "market": mkt, "status": vs, "proj_txt": p1_proj,
                              "ref": clv.make_ref(mkt, game_lbl, v["side"])})
                bets.append({**base, "id": f"{gid}-{mkt}", "market": mkt, "pick": v["pick"], "p": v["p"],
                             "odds": v["odds"], "imp": v["imp"], "edge": v["edge"], "src": "DK", "line": None,
                             "line_txt": "1st period puck line" if mkt == "P1 PL" else "1st period tie no bet",
                             "proj_txt": p1_proj, "status": vs})

        # Players
        box = boxes.get(gid)
        actual = parse_box_players(box) if box else {}
        for df, team in ((df_a, aa), (df_h, ha)):
            for _, r in df.iterrows():
                act = actual.get(r["playerId"], {"g": 0, "a": 0, "pts": 0, "sog": 0})
                last = r["name"].split()[-1] if isinstance(r["name"], str) else r["name"]
                markets = (
                    ("SOG", "sog", default_sog_line(r["sog"]), act["sog"], None),
                    ("Pts", "pts", 0.5, act["pts"], None),
                    ("Goal", "xg", 0.5, act["g"], None),
                )
                for mkt, key, dline, cur, dodds in markets:
                    bid = f"{gid}-{r['playerId']}-{mkt}"
                    ov = bet_overrides.get(bid, {})
                    dk_p = dk_player(dk, r["name"], mkt, (aa, ha))
                    line = ov.get("line", (dk_p or {}).get("line") or dline)
                    p_o, p_u, _ = line_probs(float(r[key]), line)
                    if mkt == "Goal":
                        side, p = "Over", p_o
                        if "odds" in ov:
                            odds, src, other = ov["odds"], "Manual", None
                        else:
                            odds, other = side_price(dk_p, line, "Over")
                            src = "DK"
                        imp = implied_no_vig(odds, other)
                        edge = (p - imp) * 100 if imp else None
                        pick = f"{r['name']} ({team}) anytime goal"
                        line_txt = "Anytime goal"
                    else:
                        side, p, odds, imp, edge, src = price_pick(p_o, p_u, line, ov, dk_p)
                        pick = f"{r['name']} ({team}) {side[0]} {line:g} {mkt}"
                        line_txt = f"{side} {line:g} {mkt}"
                    in_lineup = (r["playerId"] in actual) if actual else True
                    status, pace = grade_count(side, line, cur, final, frac if in_lineup else None)
                    if frac is None or not in_lineup:
                        now = g["time"] if in_lineup else "Not in lineup"
                    else:
                        now = f"{cur} {mkt} · {clock_txt}" + (f" · pace {pace:.1f}" if not final else "")
                    vp = prop_pick_probs(float(r[key]), dk_p["line"], r["gp"]) if dk_p and dk_p.get("line") is not None else None
                    if vp:
                        dl = dk_p["line"]
                        vo, vu, _ = vp
                        who = f"{r['name']} ({team})"
                        if mkt == "Goal":
                            cands = [(f"{who} anytime goal", "Over", vo, dk_p.get("over"), dk_p.get("under"))]
                        else:
                            cands = [(f"{who} O {dl:g} {mkt}", "Over", vo, dk_p.get("over"), dk_p.get("under")),
                                     (f"{who} U {dl:g} {mkt}", "Under", vu, dk_p.get("under"), dk_p.get("over"))]
                        v = value_side(cands)
                        if v:
                            vs, _ = grade_count(v["side"], dl, cur, final, frac if in_lineup else None)
                            add_value(v, {"kind": "Player", "market": mkt, "game": game_lbl, "time": g["time"],
                                          "status": vs, "now": now, "proj_txt": f"{float(r[key]):.2f} {mkt}",
                                          "ref": clv.make_ref(mkt, game_lbl, v["side"], dl, r["name"])})
                    bets.append({"id": bid, "kind": "Player", "market": mkt, "pick": pick, "game": game_lbl,
                                 "time": g["time"], "p": p, "odds": odds, "imp": imp, "edge": edge,
                                 "src": src, "line": line, "line_txt": line_txt,
                                 "proj_txt": f"{float(r[key]):.2f} {mkt}", "status": status, "now": now})
    return bets, values


SRC_KEY = {"Total": "TOT", "P1 Total": "P1TOT", "P1 ML": "P1ML", "P1 PL": "P1PL", "P1 TNB": "P1TNB"}


def line_source(dk, v):
    """Where a pick's DK price came from (ESPN, DK, screenshot), or ''."""
    away, _, home = v.get("game", "").replace(" ", "").partition("@")
    return (dk or {}).get("src", {}).get((away, home, SRC_KEY.get(v["market"], v["market"])), "")


def best_bets_card(rows, dk=None):
    trs = ""
    for v in rows:
        src = line_source(dk, v)
        color = "#86efac" if v["edge"] >= 5 else "#cbd5e1"
        chk = clv.bet_check(v["p"], v["imp"], v["odds"])
        ev = f"{chk[2]*100:+.0f}" if chk else "NA"
        trs += (f"<tr><td>{STATUS_ICON[v['status']]} <b>{v['pick']}</b><br>"
                f"<span class='card-sub'>{v['time']} · proj {v['proj_txt']}</span></td>"
                f"<td><b>{fmt_odds(v['odds'])}</b>{f'<br><span class=card-sub>{src}</span>' if src else ''}</td>"
                f"<td>{v['p']*100:.0f}% <span class='card-sub'>vs {v['imp']*100:.0f}%</span></td>"
                f"<td><b style='color:{color}'>{v['edge']:+.1f}</b><br><span class='card-sub'>EV {ev}</span></td></tr>")
    return f"""
    <div class='card'>
      <div class='tbl-wrap'><table class='tbl'>
        <tr><th>Pick</th><th>DK</th><th>Model vs DK</th><th>Edge</th></tr>
        {trs}
      </table></div>
    </div>
    """


def best_bets_section(values):
    st_html("<div class='section'>🔬 Model's picks vs DK (testing, not bets)</div>")
    if not values:
        st.info("No DraftKings lines for this date yet. They load automatically once DK posts them; "
                "if a warning at the top says screenshots are needed, send DK screenshots.")
        return
    with st.expander("Filters"):
        c1, c2, c3 = st.columns(3)
        mkts = c1.selectbox("Market", ["All", "Games", "1st period", "SOG", "Points", "Goals"], key="best_mkt")
        min_edge = c2.selectbox("Min edge", [2, 3, 5, 8], index=1, key="best_edge")
        n_best = c3.selectbox("Show", [5, 10, 20], index=0, key="best_n")
        long_shots = st.toggle("Include long shots (model under 35%)", value=False, key="best_long")
    want = {"Games": ("ML", "Total"), "1st period": P1_MARKETS, "SOG": ("SOG",), "Points": ("Pts",), "Goals": ("Goal",)}.get(mkts)
    rows = [v for v in values
            if v["edge"] >= min_edge and (long_shots or v["p"] >= 0.35) and (want is None or v["market"] in want)]
    rows.sort(key=lambda v: v["edge"], reverse=True)
    rows = rows[:n_best]
    if not rows:
        st.caption("Nothing clears that edge right now. Try a lower minimum edge or include long shots.")
        return
    settled = [v for v in rows if v["status"] in ("hit", "miss")]
    rec = f" · {sum(v['status'] == 'hit' for v in settled)}-{sum(v['status'] == 'miss' for v in settled)} settled" if settled else ""
    st_html(best_bets_card(rows, dk_lines))
    with st.expander("How to read this"):
        st.caption(f"Either side of every DK line, ranked by edge (model % minus DK's no-vig %). "
                   f"EV = expected profit per $100 counting the model {clv.MODEL_WEIGHT*100:.0f}% and DK "
                   f"{100 - clv.MODEL_WEIGHT*100:.0f}%{rec}. These raw edges haven't made money so far. "
                   "1st-period picks are noisier: few goals, so one bounce decides them, and the model's period split "
                   "is a league average, not team-specific. "
                   "Anytime goal has no DK 'no' price, so its edge is vs DK's price with the vig left in. "
                   "A huge edge usually means the model is missing news (injury, scratch, line change), so check before betting.")


# ----------------------------------------------------------------------------
# Top pick of the night: pregame snapshot store
# ----------------------------------------------------------------------------
@st.cache_data(ttl=60, show_spinner=False)
def load_top_picks(token):
    """Saved snapshots: the picks branch on GitHub when a token is set, else a local file (lost on app restart)."""
    text, sha = None, None
    if token:
        try:
            r = _gh("GET", f"contents/{PICKS_PATH}", token, params={"ref": PICKS_BRANCH})
            if r.status_code == 200:
                j = r.json()
                text, sha = base64.b64decode(j["content"]).decode(), j["sha"]
        except Exception:  # noqa: BLE001
            pass
    if text is None and os.path.exists(PICKS_LOCAL):
        with open(PICKS_LOCAL) as f:
            text = f.read()
    df = pd.read_csv(io.StringIO(text)) if text else pd.DataFrame(columns=PICK_COLS)
    return df.reindex(columns=PICK_COLS), sha


def save_top_pick(row):
    """Upsert one day's snapshot. Returns None on success, else an error string."""
    token = _gh_token()
    df, sha = load_top_picks(token)
    df = pd.concat([df[df["date"] != row["date"]], pd.DataFrame([row])]).sort_values("date")
    text = df.reindex(columns=PICK_COLS).to_csv(index=False)
    err = None
    if token:
        try:
            _ensure_branch(token)
            body = {"message": f"Top pick snapshot {row['date']}", "branch": PICKS_BRANCH,
                    "content": base64.b64encode(text.encode()).decode()}
            if sha:
                body["sha"] = sha
            r = _gh("PUT", f"contents/{PICKS_PATH}", token, json=body)
            if r.status_code not in (200, 201):
                err = f"GitHub save failed ({r.status_code})"
        except Exception as exc:  # noqa: BLE001
            err = f"GitHub save failed ({exc})"
    else:
        err = "no GITHUB_TOKEN"
    if err:
        os.makedirs(os.path.dirname(PICKS_LOCAL), exist_ok=True)
        with open(PICKS_LOCAL, "w") as f:
            f.write(text)
    load_top_picks.clear()
    return err


def _load_branch_csv(path, token, cols):
    """(DataFrame, sha) for a CSV on the picks branch, else the local copy, else empty."""
    text, sha = None, None
    if token:
        try:
            r = _gh("GET", f"contents/{path}", token, params={"ref": PICKS_BRANCH})
            if r.status_code == 200:
                j = r.json()
                text, sha = base64.b64decode(j["content"]).decode(), j["sha"]
        except Exception:  # noqa: BLE001
            pass
    local = os.path.join(APP_DIR, path)
    if text is None and os.path.exists(local):
        with open(local) as f:
            text = f.read()
    df = pd.read_csv(io.StringIO(text), dtype=str).fillna("") if text else pd.DataFrame(columns=cols)
    return df.reindex(columns=cols).fillna(""), sha


def _save_branch_csv(path, df, cols, message, sha=None):
    """Write a CSV to the picks branch (local disk without a token). Returns None on success, else an error."""
    text = df.reindex(columns=cols).to_csv(index=False)
    token, err = _gh_token(), None
    if token:
        try:
            _ensure_branch(token)
            body = {"message": message, "branch": PICKS_BRANCH, "content": base64.b64encode(text.encode()).decode()}
            if sha:
                body["sha"] = sha
            r = _gh("PUT", f"contents/{path}", token, json=body)
            if r.status_code not in (200, 201):
                err = f"GitHub save failed ({r.status_code})"
        except Exception as exc:  # noqa: BLE001
            err = f"GitHub save failed ({exc})"
    else:
        err = "no GITHUB_TOKEN"
    if err:
        local = os.path.join(APP_DIR, path)
        os.makedirs(os.path.dirname(local), exist_ok=True)
        with open(local, "w") as f:
            f.write(text)
    return err


@st.cache_data(ttl=600, show_spinner=False)
def load_candidates(token, date_str):
    return _load_branch_csv(f"{CANDS_DIR}/{date_str}.csv", token, clv.CAND_COLS)


def save_candidates(date_str, values, top, saved_at):
    """Pick-time snapshot of tonight's Best bets candidates. Only called before the first puck drop."""
    _, sha = load_candidates(_gh_token(), date_str)
    df = clv.candidates_snapshot(values, top, date_str, saved_at, TOP_MIN_EDGE, TOP_MIN_P)
    err = _save_branch_csv(f"{CANDS_DIR}/{date_str}.csv", df, clv.CAND_COLS, f"Best bets candidates {date_str}", sha)
    load_candidates.clear()
    return err


@st.cache_data(ttl=60, show_spinner=False)
def load_clv_log(token):
    return _load_branch_csv(CLV_PATH, token, clv.LOG_COLS)


@st.cache_data(ttl=3600, show_spinner=False)
def candidate_dates(token):
    """Dates with a candidates snapshot on the picks branch (or on local disk)."""
    names = []
    if token:
        try:
            r = _gh("GET", f"contents/{CANDS_DIR}", token, params={"ref": PICKS_BRANCH})
            if r.status_code == 200:
                names = [f["name"] for f in r.json() if isinstance(f, dict)]
        except Exception:  # noqa: BLE001
            pass
    local = os.path.join(APP_DIR, CANDS_DIR)
    if os.path.isdir(local):
        names += os.listdir(local)
    return sorted({n[:-4] for n in names if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.csv", n)})


def update_clv_log(today):
    """Append CLV rows for finished dates not yet in the log. The last pregame price is that day's saved
    free-feed snapshot, which stops updating for a game once it starts. Returns (rows added, error)."""
    token = _gh_token()
    log, sha = load_clv_log(token)
    have = set(log["date"].astype(str))
    picks, _ = load_top_picks(token)
    dates = set(candidate_dates(token)) | set(picks["date"].astype(str))
    todo = sorted(d for d in dates if d < today.isoformat() and d not in have)
    if not todo:
        return 0, None
    new = []
    for d in todo:
        cands, _ = load_candidates(token, d)
        top = picks[picks["date"].astype(str) == d]
        if len(top) and not (cands["is_top"].astype(str) == "1").any():
            cands = pd.concat([pd.DataFrame([clv.top_pick_as_candidate(top.iloc[0])]), cands], ignore_index=True)
        if cands.empty:
            continue
        snap, _ = load_auto_snapshot(token, d)
        dk_close = lines_from_df(snap, "feed")[0] if len(snap) else None
        new.append(clv.with_close(cands, dk_close, datetime.datetime.now(EST).strftime("%Y-%m-%d %H:%M ET"),
                                  clv.close_minutes(snap)))
    if not new:
        return 0, None
    log2, added = clv.append_log(log, pd.concat(new, ignore_index=True))
    if not added:
        return 0, None
    err = _save_branch_csv(CLV_PATH, log2, clv.LOG_COLS, f"CLV log through {todo[-1]}", sha)
    load_clv_log.clear()
    return added, err


def top_value_pick(values):
    rows = bet_candidates(values)
    return max(rows, key=lambda v: v["edge"]) if rows else None


def bet_candidates(values):
    return [v for v in values if v["edge"] is not None and v["edge"] >= TOP_MIN_EDGE and v["p"] >= TOP_MIN_P]


def bet_label(rows):
    """(pick, odds) of the night's bet, or None for no bet: what has to match between the page and the save."""
    b = clv.bet_of(rows)
    return (str(b["pick"]), int(float(b["odds"]))) if b else None


def tonight_bet_card(values, date_str, now):
    """Tonight's bet, or "No bet tonight" unless a pick still beats DK's price at 10% model / 90% DK.
    Before the first puck drop it follows the current lines; after it, the picks saved pregame decide."""
    started = bool(games) and now >= min(g["start"] for g in games)
    use_saved = started or date_str < now.date().isoformat()
    rows = load_candidates(_gh_token(), date_str)[0].to_dict("records") if use_saved else bet_candidates(values)
    best = clv.closest_bet(rows)
    head = "<div class='card'><div class='section'>🎯 Tonight's bet</div>"
    if not best:
        msg = "No picks were saved before the first puck drop." if use_saved else \
            "Nothing to judge yet. Check back once DK lines are up."
        st_html(f"{head}<div class='card-title'>No bet tonight</div><div class='card-sub'>{msg}</div></div>")
        return
    r, (q, need, ev) = best
    odds = int(float(r["odds"]))
    pick = f"{r['pick']} {fmt_odds(odds)}"
    chance = f"{q*100:.1f}% chance vs {need*100:.1f}% needed to break even"
    note = "locked at puck drop" if use_saved else "updates until the first puck drop"
    if ev > 0:
        live = next((v for v in values if v["pick"] == r["pick"]), {})
        st_html(f"{head}<div class='card-title'>{STATUS_ICON.get(live.get('status', 'pregame'), '⚪')} {pick}</div>"
                f"<div class='card-sub'>{'' if r['game'] in r['pick'] else r['game'] + ' · '}{chance} · "
                f"EV +${ev*100:.1f} per $100<br>{note}</div></div>")
    else:
        st_html(f"{head}<div class='card-title'>No bet tonight</div>"
                f"<div class='card-sub'>No pick beats DraftKings' cut. Closest: {pick}, {chance}<br>{note}</div></div>")


def maybe_snapshot_top_pick(values, games, date_str, now):
    """Before the slate's first puck drop, keep today's snapshot current; after it, the pick is locked."""
    if not games or date_str != now.date().isoformat():
        return None
    if now >= min(g["start"] for g in games):
        return "locked"
    v = top_value_pick(values)
    if not v:
        return None
    bet = bet_label(bet_candidates(values))
    key = (date_str, v["pick"], v["odds"], bet)
    if st.session_state.get("top_pick_saved") == key:
        return None
    saved_at = now.strftime("%H:%M ET")
    saved, _ = load_top_picks(_gh_token())
    same = saved[(saved["date"] == date_str) & (saved["pick"] == v["pick"])]
    if len(same) and int(same.iloc[0]["odds"]) == int(v["odds"]):
        st.session_state["top_pick_saved"] = key
        cands = load_candidates(_gh_token(), date_str)[0]
        if cands.empty or bet_label(cands.to_dict("records")) != bet:  # not saved yet, or tonight's bet changed
            save_candidates(date_str, values, v, saved_at)
        return None
    st.session_state["top_pick_saved"] = key
    save_candidates(date_str, values, v, saved_at)
    return save_top_pick({"date": date_str, "pick": v["pick"], "market": v["market"], "game": v["game"],
                          "odds": int(v["odds"]), "p": round(v["p"], 4), "imp": round(v["imp"], 4),
                          "edge": round(v["edge"], 2), "saved_at": saved_at})


with tab_bets:
    last_night_box = st.container()
    if "bet_overrides" not in st.session_state:
        st.session_state.bet_overrides = {}
    bet_overrides = st.session_state.bet_overrides

    try:
        scores_now = load_scores(date_str)
    except Exception:  # noqa: BLE001
        scores_now = {}
    all_bets, value_bets = build_bets(scores_now, bet_overrides, dk_lines)
    snap = maybe_snapshot_top_pick(value_bets, games, date_str, datetime.datetime.now(EST))
    if snap and snap not in ("locked", "no GITHUB_TOKEN"):
        st.caption(f"Couldn't save tonight's top pick: {snap}")
    try:
        tonight_bet_card(value_bets, date_str, datetime.datetime.now(EST))
    except Exception:  # noqa: BLE001
        pass
    best_bets_section(value_bets)

    st.divider()
    if st.toggle("📋 Show all picks (every game and player, with live status)", key="bets_show_all"):
        c1, c2 = st.columns(2)
        bet_kind = c1.radio("Show", ["All", "Games", "1st period", "Players"], horizontal=True, key="bets_kind")
        min_p = c2.slider("Min model %", 50, 80, 55, step=1, key="bets_min_p")
        c3, c4 = st.columns(2)
        n_show = c3.selectbox("How many", [15, 25, 50, 100], index=1, key="bets_n")
        status_f = c4.selectbox("Status", ["Any", "Pregame", "Live", "Settled"], key="bets_status")


        def keep(b):
            is_p1 = b["market"] in P1_MARKETS
            if bet_kind == "Games" and (b["kind"] != "Game" or is_p1):
                return False
            if bet_kind == "1st period" and not is_p1:
                return False
            if bet_kind == "Players" and b["kind"] != "Player":
                return False
            if b["p"] * 100 < min_p:
                return False
            if status_f == "Pregame" and b["status"] != "pregame":
                return False
            if status_f == "Live" and b["status"] not in ("on", "off", "tied"):
                return False
            if status_f == "Settled" and b["status"] not in ("hit", "miss", "push"):
                return False
            return True

        rank_by = st.radio("Rank by", ["Model %", "Edge (odds entered)"], horizontal=True, key="bets_rank")

        def rank_key(b):
            if rank_by.startswith("Edge"):
                return (b["edge"] is not None, b["edge"] if b["edge"] is not None else b["p"] * 100)
            return (True, b["p"] * 100)

        shown = sorted((b for b in all_bets if keep(b)), key=rank_key, reverse=True)[:n_show]
        settled = [b for b in shown if b["status"] in ("hit", "miss")]
        live_n = sum(b["status"] in ("on", "off", "tied") for b in shown)
        on_n = sum(b["status"] == "on" for b in shown)
        summary = f"{len(shown)} picks"
        if live_n:
            summary += f" · {on_n}/{live_n} live on pace"
        if settled:
            summary += f" · {sum(b['status'] == 'hit' for b in settled)}-{sum(b['status'] == 'miss' for b in settled)} settled"
        st.caption(summary + ". ⚪ pregame · 🟢 on pace · 🟠 off pace · 🟡 tied · ✅ hit · ❌ miss")

        if not shown:
            st.info("No picks match these filters. Try lowering the minimum model %.")
        for b in shown:
            with st.expander(bet_row_label(b)):
                st_html(bet_detail_card(b))

        with st.expander("✏️ Edit lines & odds"):
            st.caption("Type the book's line and American odds for any pick. Edge = model % minus the odds' implied %; "
                       "picks without odds show model % only.")
            ed = pd.DataFrame([{"id": b["id"], "Pick": b["pick"], "Line": b["line"], "Odds": b["odds"]} for b in shown])
            if not ed.empty:
                edited = st.data_editor(
                    ed, key="bets_editor", hide_index=True, width="stretch",
                    column_config={
                        "id": None,
                        "Pick": st.column_config.TextColumn(disabled=True),
                        "Line": st.column_config.NumberColumn(step=0.5, min_value=0.0, max_value=15.0),
                        "Odds": st.column_config.NumberColumn(step=5, min_value=-2000, max_value=5000),
                    },
                )
                changed = False
                for (_, before), (_, after) in zip(ed.iterrows(), edited.iterrows()):
                    ov = dict(bet_overrides.get(after["id"], {}))
                    for col, key in (("Line", "line"), ("Odds", "odds")):
                        new, old = after[col], before[col]
                        if pd.isna(new) and pd.isna(old):
                            continue
                        if pd.isna(new) or pd.isna(old) or float(new) != float(old):
                            if pd.isna(new):
                                ov.pop(key, None)
                            else:
                                ov[key] = float(new) if key == "line" else int(new)
                            changed = True
                    bet_overrides[after["id"]] = ov
                if changed:
                    # Rows can re-rank after an edit, so drop the editor's row-indexed edits before re-rendering.
                    st.session_state.pop("bets_editor", None)
                    st.rerun()
            if st.button("Reset all lines", key="bets_reset"):
                bet_overrides.clear()
                st.session_state.pop("bets_editor", None)
                st.rerun()
            st.link_button("Open NHL lines on DraftKings ↗", DK_NHL_URL, width="stretch")

with games_box:
    now_et = datetime.datetime.now(EST)

    def has_started(g, state):
        return state not in ("FUT", "PRE") or g["start"] <= now_et

    # The schedule is cached for 5 minutes, so also treat any game past its start time as possibly live.
    any_live = any(
        g["state"] in LIVE_STATES or (g["state"] not in FINAL_STATES and g["start"] <= now_et) for g in games
    )

    st.toggle("Expand all games", key="live_expand_all")

    @st.fragment(run_every=60 if any_live else None)
    def live_tracker():
        c1, c2 = st.columns([3, 1])
        c1.caption("Live scores refresh every 60s." if any_live else
                   "Tap a game for the full projection. Once it starts, it shows the live score.")
        live_open = st.session_state.get("live_expand_all", False)
        if c2.button("Refresh", width="stretch", key="live_refresh"):
            load_scores.clear()
            load_boxscore.clear()

        try:
            scores = load_scores(date_str)
            score_err = None
        except Exception as exc:  # noqa: BLE001
            scores, score_err = {}, exc

        # Uses the NHL-confirmed starter when known (no manual overrides) and no player B2B, as in the notebook.
        entries, box_errs = [], []
        for g in games:
            live = scores.get(g["id"], {})
            state = live.get("gameState", g["state"])
            box = dict(live) if live else None
            if has_started(g, state):
                try:
                    full = load_boxscore(g["id"])
                    boxes[g["id"]] = full
                    box = {**(box or {}), **full}
                    # The scoreboard updates faster than the box score for state and clock.
                    for k in ("gameState", "clock", "periodDescriptor"):
                        if k in live:
                            box[k] = live[k]
                    for side in ("awayTeam", "homeTeam"):
                        live_side = live.get(side, {})
                        merged = dict(full.get(side, {}))
                        merged.update({k: live_side[k] for k in ("score", "sog") if k in live_side})
                        box[side] = merged
                except Exception as exc:  # noqa: BLE001
                    box_errs.append(f"{g['away']}@{g['home']}: {exc}")
            entries.append((g, box, game_status(g, box)))
        entries.sort(key=lambda e: (STATUS_ORDER[e[2]["kind"]], games.index(e[0])))

        if score_err and box_errs:
            st.warning(f"Live data unavailable from the NHL API right now ({score_err}). Showing projections only.")
        elif box_errs:
            st.caption("Box score not available yet for " + ", ".join(e.split(":")[0] for e in box_errs) + ".")

        for g, box, status in entries:
            aa, ha = g["away"], g["home"]
            try:
                if status["kind"] == "sched":
                    # Pregame: the full projection card, with any goalie swaps from Settings.
                    ag, hg = resolve_goalie(g, "away"), resolve_goalie(g, "home")
                    sim = model.simulate_game(aa, ha, ag, hg)
                    with st.expander(slate_label(g, sim), expanded=live_open):
                        st_html(slate_card(g, sim, ag, hg, dk_lines))
                    continue
                ag, hg = resolve_goalie(g, "away", use_override=False), resolve_goalie(g, "home", use_override=False)
                sim = model.simulate_game(aa, ha, ag, hg)
                with st.expander(live_label(g, box, status), expanded=live_open):
                    p1 = None
                    if status["kind"] != "sched":
                        try:
                            p1 = p1_result(load_landing(g["id"]), aa, ha)
                        except Exception:  # noqa: BLE001
                            p1 = None
                    st_html(live_card(g, box, status, sim, dk_lines, p1))
                    if box and status["kind"] != "sched":
                        actual = parse_box_players(box)
                        a_df = model.project_skaters(aa, ha, False, hg["adj60"], apply_b2b=False, player_ids=dressed_ids(box, "awayTeam"))
                        h_df = model.project_skaters(ha, aa, True, ag["adj60"], apply_b2b=False, player_ids=dressed_ids(box, "homeTeam"))
                        st_html(skater_compare_card(aa, a_df, ha, h_df, actual))
            except Exception as exc:  # noqa: BLE001
                st.error(f"Could not load {aa} @ {ha}: {exc}")

    live_tracker()

def units_won(odds, result):
    """Profit in units on a 1-unit flat stake."""
    if result == "hit":
        return odds / 100.0 if odds > 0 else 100.0 / abs(odds)
    return -1.0 if result == "miss" else 0.0


@st.cache_data(ttl=900, show_spinner="Grading best bets against that day's DK lines...")
def grade_best_bets(season, date_str, today_str):
    """Every DK-priced market on a past slate: the side with the biggest edge vs DK, graded on the final box score."""
    dk, n = saved_lines(date_str)
    if not n:
        return pd.DataFrame()
    teams_df, goalies_df, skaters_df = load_moneypuck(season)
    day = datetime.date.fromisoformat(date_str)
    prev = (day - datetime.timedelta(days=1)).isoformat()
    m = Model(teams_df, goalies_df, skaters_df, teams_played_on(load_schedule(prev), prev), goalies_prev=load_prev_goalies(season))
    rows = []
    for g in games_on(load_schedule(date_str), date_str):
        try:
            box = (load_boxscore if date_str >= today_str else load_final_boxscore)(g["id"])
        except Exception:  # noqa: BLE001
            continue
        if box.get("gameState") not in FINAL_STATES:
            continue
        aa, ha = g["away"], g["home"]
        a_sc = box.get("awayTeam", {}).get("score") or 0
        h_sc = box.get("homeTeam", {}).get("score") or 0
        game_lbl = f"{aa} @ {ha}"
        try:
            ag = m.get_goalie(aa, goalie_id=starter_goalie_id(box, "awayTeam"))
            hg = m.get_goalie(ha, goalie_id=starter_goalie_id(box, "homeTeam"))
            sim = m.simulate_game(aa, ha, ag, hg)
            df_a = m.project_skaters(aa, ha, False, hg["adj60"], player_ids=dressed_ids(box, "awayTeam"))
            df_h = m.project_skaters(ha, aa, True, ag["adj60"], player_ids=dressed_ids(box, "homeTeam"))
        except Exception:  # noqa: BLE001
            continue

        def add(v, market, result):
            if v:
                rows.append({"date": date_str, "game": game_lbl, "market": market, "pick": v["pick"],
                             "p": v["p"], "odds": v["odds"], "imp": v["imp"], "edge": v["edge"],
                             "result": result, "units": units_won(v["odds"], result)})

        ml = dk["ml"].get((aa, ha), {})
        v = value_side([(f"{aa} ML", aa, sim["a_win"], ml.get(aa), ml.get(ha)),
                        (f"{ha} ML", ha, sim["h_win"], ml.get(ha), ml.get(aa))])
        if v:
            won = aa if a_sc > h_sc else ha
            v["pick"] = f"{v['pick']} ({game_lbl})"
            add(v, "ML", "hit" if v["side"] == won else "miss")
        tot = dk["total"].get((aa, ha))
        if tot and tot.get("line") is not None:
            tl = tot["line"]
            to, tu, _ = pmf_over_under(sim["tot_pmf"], tl)
            v = value_side([(f"{game_lbl} O {tl:g}", "Over", to, tot.get("over"), tot.get("under")),
                            (f"{game_lbl} U {tl:g}", "Under", tu, tot.get("under"), tot.get("over"))])
            if v:
                add(v, "Total", grade_count(v["side"], tl, a_sc + h_sc, True, 1.0)[0])
        p1t, p1m, f10 = dk["p1total"].get((aa, ha)), dk["p1ml"].get((aa, ha), {}), dk["f10"].get((aa, ha))
        p1 = None
        extra = p1_extra_cands(aa, ha, sim, dk, game_lbl)
        if p1t or p1m or f10 or extra:
            try:
                p1 = p1_result(load_landing(g["id"]), aa, ha)
            except Exception:  # noqa: BLE001
                p1 = None
        if p1:
            a1, h1 = p1["a1"], p1["h1"]
            if p1t and p1t.get("line") is not None:
                tl = p1t["line"]
                q_o, q_u, _ = pmf_over_under(sim["p1_pmf"], tl)
                v = value_side([(f"{game_lbl} 1st period O {tl:g}", "Over", q_o, p1t.get("over"), p1t.get("under")),
                                (f"{game_lbl} 1st period U {tl:g}", "Under", q_u, p1t.get("under"), p1t.get("over"))])
                if v:
                    add(v, "P1 Total", grade_count(v["side"], tl, a1 + h1, True, 1.0)[0])
            if p1m:
                outs = [(aa, sim["p1_a_win"]), (ha, sim["p1_h_win"]), ("TIE", sim["p1_tie"])]
                v = value_side([(f"{'1st period tie' if k == 'TIE' else k + ' wins 1st period'} ({game_lbl})", k, pk,
                                 p1m.get(k), None, implied_3way(p1m, k)) for k, pk in outs])
                if v:
                    add(v, "P1 ML", p1_ml_status(v["side"], aa, a1, h1, True))
            if f10:
                v = value_side([(f"{game_lbl} goal in first 10 min: Yes", "Over", sim["f10"], f10.get("over"), f10.get("under")),
                                (f"{game_lbl} goal in first 10 min: No", "Under", 1 - sim["f10"], f10.get("under"), f10.get("over"))])
                if v:
                    add(v, "F10", f10_status(v["side"], p1["first"], 20.0, True))
            for mkt, cands in extra.items():
                v = value_side(cands)
                if v:
                    add(v, mkt, p1_extra_status(mkt, v["side"], aa, a1, h1, True))
        actual = parse_box_players(box)
        for df, team in ((df_a, aa), (df_h, ha)):
            for _, r in df.iterrows():
                act = actual.get(r["playerId"])
                if act is None:
                    continue
                for mkt, key, cur in (("SOG", "sog", act["sog"]), ("Pts", "pts", act["pts"]), ("Goal", "xg", act["g"])):
                    dk_p = dk_player(dk, r["name"], mkt, (aa, ha))
                    if not dk_p or dk_p.get("line") is None:
                        continue
                    dl = dk_p["line"]
                    vp = prop_pick_probs(float(r[key]), dl, r["gp"])
                    if not vp:
                        continue
                    vo, vu, _ = vp
                    who = f"{r['name']} ({team})"
                    if mkt == "Goal":
                        cands = [(f"{who} anytime goal", "Over", vo, dk_p.get("over"), dk_p.get("under"))]
                    else:
                        cands = [(f"{who} O {dl:g} {mkt}", "Over", vo, dk_p.get("over"), dk_p.get("under")),
                                 (f"{who} U {dl:g} {mkt}", "Under", vu, dk_p.get("under"), dk_p.get("over"))]
                    v = value_side(cands)
                    if v:
                        add(v, mkt, grade_count(v["side"], dl, cur, True, 1.0)[0])
    return pd.DataFrame(rows)


def lines_dates():
    """Dates with DK lines: screenshot files in the repo plus saved free-feed snapshots."""
    try:
        names = os.listdir(LINES_DIR)
    except OSError:
        names = []
    dates = {n[:-4] for n in names if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.csv", n)}
    try:
        dates |= set(auto_snapshot_dates(_gh_token()))
    except Exception:  # noqa: BLE001
        pass
    return sorted(dates, reverse=True)


def best_bets_record_section(today):
    dates = [d for d in lines_dates() if d <= today.isoformat()]
    if not dates:
        st.expander("🔥 Best bets record: no DK lines yet").info(
            "No DK lines files yet. Once a slate with DK lines finishes, its best bets are graded here.")
        return
    # The filters sit inside the drop-down, but the label shows the record, so read them before drawing it.
    min_edge = st.session_state.get("rec_best_edge", 3)
    top_n = st.session_state.get("rec_best_n", 10)
    long_shots = st.session_state.get("rec_best_long", False)
    frames = []
    for d in dates[:30]:
        try:
            df = grade_best_bets(SEASON, d, today.isoformat())
        except Exception:  # noqa: BLE001
            continue
        if df.empty:
            continue
        df = df[(df["edge"] >= min_edge) & (long_shots | (df["p"] >= 0.35))].sort_values("edge", ascending=False)
        frames.append(df if top_n == "All" else df.head(int(top_n)))
    graded = pd.concat(frames) if frames else pd.DataFrame()
    if graded.empty:
        label = "🔥 Best bets record: nothing graded yet"
    else:
        w, l = int((graded["result"] == "hit").sum()), int((graded["result"] == "miss").sum())
        pushes = int((graded["result"] == "push").sum())
        units = graded["units"].sum()
        label = f"🔥 Best bets: {w}-{l}" + (f"-{pushes}" if pushes else "") + f" · {units:+.2f}u"
    with st.expander(label):
        c1, c2, c3 = st.columns(3)
        c1.selectbox("Min edge", [2, 3, 5, 8], index=1, key="rec_best_edge")
        c2.selectbox("Top per day", [5, 10, 20, "All"], index=1, key="rec_best_n")
        c3.toggle("Long shots", value=False, key="rec_best_long")
        if graded.empty:
            st.info("No finished slates with DK lines clear these filters yet. Tonight's games are graded once they're final.")
            return
        c1, c2 = st.columns(2)
        c1.metric("Record", f"{w}-{l}" + (f"-{pushes}" if pushes else ""),
                  f"{w / max(w + l, 1) * 100:.0f}% hit · model expected {graded['p'].mean()*100:.0f}%", delta_color="off")
        c2.metric("Units (1u flat)", f"{units:+.2f}u", f"ROI {units / len(graded) * 100:+.1f}% on {len(graded)} bets", delta_color="off")
        by_mkt = ""
        for mkt, sub in graded.groupby("market"):
            sw, sl = int((sub["result"] == "hit").sum()), int((sub["result"] == "miss").sum())
            by_mkt += (f"<tr><td>{mkt}</td><td>{sw}-{sl}</td><td>{sub['p'].mean()*100:.0f}%</td>"
                       f"<td><b>{sub['units'].sum():+.2f}u</b></td></tr>")
        by_day = ""
        for d, sub in graded.groupby("date", sort=False):
            sw, sl = int((sub["result"] == "hit").sum()), int((sub["result"] == "miss").sum())
            by_day += f"<tr><td>{d[5:]}</td><td>{sw}-{sl}</td><td><b>{sub['units'].sum():+.2f}u</b></td></tr>"
        st_html(f"""
        <div class='card'><div class='tbl-wrap'><table class='tbl'>
          <tr><th>Market</th><th>W-L</th><th>Avg model %</th><th>Units</th></tr>{by_mkt}
        </table></div></div>
        <div class='card'><div class='tbl-wrap'><table class='tbl'>
          <tr><th>Slate</th><th>W-L</th><th>Units</th></tr>{by_day}
        </table></div></div>
        """)
        picks = "".join(
            f"<tr><td>{STATUS_ICON[r['result']]} <b>{r['pick']}</b><br><span class='card-sub'>{r['date'][5:]}</span></td>"
            f"<td>{fmt_odds(int(r['odds']))}</td><td>{r['p']*100:.0f}% <span class='card-sub'>vs {r['imp']*100:.0f}%</span></td>"
            f"<td>{r['edge']:+.1f}<br><span class='card-sub'>{r['units']:+.2f}u</span></td></tr>"
            for _, r in graded.iterrows())
        st_html(f"""
        <div class='section'>All {len(graded)} graded best bets</div>
        <div class='card'><div class='tbl-wrap'><table class='tbl'>
          <tr><th>Pick</th><th>DK</th><th>Model vs DK</th><th>Edge / result</th></tr>{picks}
        </table></div></div>
        """)
        st.caption("Same picks the Best bets board would show, graded against the DK lines saved for each day. "
                   "Projections use today's season stats and the confirmed goalies and lineups, so this runs a bit optimistic.")


def graded_top_picks(picks, today):
    """[(row, result, units)] for saved top picks, newest first. Result is 'pregame' for today or later."""
    out = []
    for _, r in picks.sort_values("date", ascending=False).iterrows():
        res = "pregame" if r["date"] >= today.isoformat() else "na"
        if r["date"] <= today.isoformat():
            try:
                direct = None
                if r["date"] < today.isoformat():  # grade the pick as saved, whatever the model would pick now
                    c = clv.top_pick_as_candidate(r)
                    key = (str(r["date"]), str(r["pick"])) + tuple(
                        str(c[k]) for k in ("ref_mkt", "away", "home", "side", "line", "player"))
                    direct = grade_log_rows((key,)).get(key[:2])
                if direct:
                    res = direct
                else:
                    df = grade_best_bets(SEASON, r["date"], today.isoformat())
                    hit = df[df["pick"] == r["pick"]] if not df.empty else df
                    if len(hit):
                        res = hit.iloc[0]["result"]
            except Exception:  # noqa: BLE001
                pass
        u = units_won(int(r["odds"]), res) if res in ("hit", "miss", "push") else 0.0
        out.append((r, res, u))
    return out


def top_pick_totals(graded):
    """(wins, losses, units) over graded top picks."""
    w = sum(res == "hit" for _, res, _ in graded)
    l = sum(res == "miss" for _, res, _ in graded)
    return w, l, sum(u for _, _, u in graded)


def last_night_card(today):
    """Tonight tab header: the most recent finished night's top pick result, that night's candidates record,
    and the season top-pick record. Same grading as the Record tab."""
    token = _gh_token()
    picks, _ = load_top_picks(token)
    past = picks[picks["date"] < today.isoformat()] if not picks.empty else picks
    if past.empty:
        return
    graded = graded_top_picks(past, today)
    r, res, u = graded[0]
    night = str(r["date"])
    w, l, units = top_pick_totals(graded)
    label = "Last night" if night == (today - datetime.timedelta(days=1)).isoformat() else \
        datetime.date.fromisoformat(night).strftime("%a %b %-d")
    res_txt = f"{u:+.2f}u" if res in ("hit", "miss", "push") else "result not in yet"

    night_line = ""
    cands, _ = load_candidates(token, night)
    if night >= BET_RULE_START and not cands.empty:
        bet = bet_label(cands.to_dict("records"))
        bet_txt = f"Bet: <b>{bet[0]} {fmt_odds(bet[1])}</b> &nbsp;|&nbsp; " if bet else "<b>No bet</b> &nbsp;|&nbsp; "
    else:
        bet_txt = ""
    if not cands.empty:
        key = tuple((str(c["date"]), str(c["pick"]), str(c["ref_mkt"]), str(c["away"]), str(c["home"]),
                     str(c["side"]), str(c["line"]), str(c["player"])) for _, c in cands.iterrows())
        results = grade_log_rows(key)
        cw = cl = cp = 0
        cu = 0.0
        for _, c in cands.iterrows():
            cres = results.get((str(c["date"]), str(c["pick"])))
            if cres in ("hit", "miss", "push"):
                cw += cres == "hit"
                cl += cres == "miss"
                cp += cres == "push"
                cu += units_won(int(float(c["odds"])), cres)
        if cw + cl + cp:
            night_line = (f"All {len(cands)} candidates: <b>{cw}-{cl}" + (f"-{cp}" if cp else "") +
                          f"</b> · {cu:+.2f}u" + (f" ({cw + cl + cp} graded)" if cw + cl + cp < len(cands) else ""))
        else:
            night_line = f"All {len(cands)} candidates: not graded yet"

    st_html(f"""
    <div class='card'>
      <div class='section'>🌙 {label}: {STATUS_ICON.get(res, '❔')} {r['pick']} {fmt_odds(int(r['odds']))}
        <b>{res_txt}</b></div>
      <div class='card-sub'>{bet_txt}{night_line + ' &nbsp;|&nbsp; ' if night_line else ''}Top pick season:
        <b>{w}-{l}</b> · {units:+.2f}u</div>
    </div>
    """)


def top_pick_record_section(today):
    token = _gh_token()
    picks, _ = load_top_picks(token)
    if picks.empty:
        with st.expander("🎯 Top pick: none saved yet"):
            st.info("No top picks saved yet. The site saves the #1 best bet each day before the first puck drop, "
                    "then locks it at puck drop.")
            if not token:
                st.caption("Add a GITHUB_TOKEN (contents: read & write on this repo) to Streamlit secrets so saved "
                           "picks survive app restarts.")
        return
    graded = graded_top_picks(picks, today)
    w, l, units = top_pick_totals(graded)
    rows = []
    for r, res, u in graded:
        rows.append(f"<tr><td>{STATUS_ICON.get(res, '❔')} <b>{r['pick']}</b><br>"
                    f"<span class='card-sub'>{r['date'][5:]} · saved {r['saved_at']}</span></td>"
                    f"<td>{fmt_odds(int(r['odds']))}</td><td>{float(r['p'])*100:.0f}% "
                    f"<span class='card-sub'>vs {float(r['imp'])*100:.0f}%</span></td>"
                    f"<td>{float(r['edge']):+.1f}<br><span class='card-sub'>"
                    f"{(f'{u:+.2f}u') if res in ('hit', 'miss', 'push') else STATUS_TEXT.get(res, '')}</span></td></tr>")
    n = w + l
    with st.expander(f"🎯 Top pick: {w}-{l} · {units:+.2f}u"):
        c1, c2 = st.columns(2)
        c1.metric("Top pick record", f"{w}-{l}", f"{w / max(n, 1) * 100:.0f}% hit" if n else "no results yet", delta_color="off")
        c2.metric("Units (1u flat)", f"{units:+.2f}u", f"ROI {units / max(n, 1) * 100:+.1f}%" if n else "", delta_color="off")
        st_html(f"""
        <div class='card'><div class='tbl-wrap'><table class='tbl'>
          <tr><th>Pick</th><th>DK</th><th>Model vs DK</th><th>Edge / result</th></tr>{''.join(rows)}
        </table></div></div>
        """)
        st.caption(f"The model's #1 raw pick, tracked for testing, not a bet (edge {TOP_MIN_EDGE:g}+ and model {TOP_MIN_P*100:.0f}%+, all markets), saved "
                   "pregame and locked at the first puck drop. Graded on the final box score; ❔ means the result "
                   "isn't available yet or the player didn't dress.")
        if not token:
            st.caption("⚠️ No GITHUB_TOKEN in Streamlit secrets, so picks are saved on the app server only and are lost "
                       "when it restarts.")


def final_for(date_str, away, home, need_p1=False):
    """Final score, 1st period and skater stats for one game, for grading logged picks; None if not final."""
    try:
        g = next((x for x in games_on(load_schedule(date_str), date_str) if x["away"] == away and x["home"] == home), None)
        if g is None:
            return None
        box = load_final_boxscore(g["id"])
    except Exception:  # noqa: BLE001
        return None
    if box.get("gameState") not in FINAL_STATES:
        return None
    p1 = None
    if need_p1:
        try:
            p1 = p1_result(load_landing(g["id"]), away, home)
        except Exception:  # noqa: BLE001
            p1 = None
    return {"a": box.get("awayTeam", {}).get("score") or 0, "h": box.get("homeTeam", {}).get("score") or 0,
            "p1": p1, "players": clv.box_players(box)}


@st.cache_data(ttl=1800, show_spinner="Grading logged picks...")
def grade_log_rows(rows_key):
    """{(date, pick): result} for logged picks. rows_key: tuple of (date, pick, ref fields...)."""
    out = {}
    for date_str, pick, ref_mkt, away, home, side, line, player in rows_key:
        ref = {"ref_mkt": ref_mkt, "away": away, "home": home, "side": side, "line": line, "player": player,
               "team": clv.pick_team(pick)}
        fin = final_for(date_str, away, home, need_p1=ref_mkt.startswith("P1") or ref_mkt == "F10")
        out[(date_str, pick)] = clv.grade(ref, fin)
    return out


def _clv_cell(x, suffix=""):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "NA"
    color = "#86efac" if v > 0 else ("#fca5a5" if v < 0 else "#cbd5e1")
    return f"<b style='color:{color}'>{v:+.1f}{suffix}</b>"


def bets_record_section(log, results):
    """Record of the actual bets since the no-bet rule started: at most one a night, most nights none."""
    nights = log[log["date"].astype(str) >= BET_RULE_START]
    if nights.empty:
        return
    rows, w, l, units = [], 0, 0, 0.0
    by_night = [(d, clv.bet_of(x.to_dict("records"))) for d, x in nights.groupby("date")]
    for d, b in reversed(by_night):
        if not b:
            continue
        res, odds = results.get((str(d), str(b["pick"]))), int(float(b["odds"]))
        u = units_won(odds, res) if res in ("hit", "miss", "push") else 0.0
        w, l, units = w + (res == "hit"), l + (res == "miss"), units + u
        rows.append(f"<tr><td>{STATUS_ICON.get(res, '❔')} <b>{b['pick']}</b><br><span class='card-sub'>{d}</span></td>"
                    f"<td>{fmt_odds(odds)}</td><td>{u:+.2f}u</td></tr>")
    with st.expander(f"💵 Bets: {w}-{l} · {units:+.2f}u"):
        st.caption(f"{len(rows)} bets in {len(by_night)} nights since {BET_RULE_START}. A pick is a bet only if it beats "
                   f"DraftKings' price counting the model {clv.MODEL_WEIGHT*100:.0f}% and DraftKings the rest.")
        if rows:
            st_html("<div class='card'><div class='tbl-wrap'><table class='tbl'><tr><th>Bet</th><th>DK</th>"
                    f"<th>Result</th></tr>{''.join(rows)}</table></div></div>")


def clv_record_section(today):
    added, err = update_clv_log(today)
    if err and err != "no GITHUB_TOKEN":
        st.caption(f"Couldn't save the CLV log: {err}")
    log, _ = load_clv_log(_gh_token())
    if log.empty:
        with st.expander("📉 Closing line value: nothing logged yet"):
            st.info("Each night's top pick and Best bets candidates are saved with their price before the first "
                    "puck drop, then compared with DraftKings' last pregame price the next day.")
        return
    key = tuple((str(r["date"]), str(r["pick"]), str(r["ref_mkt"]), str(r["away"]), str(r["home"]), str(r["side"]),
                 str(r["line"]), str(r["player"])) for _, r in log.iterrows())
    results = grade_log_rows(key)
    bets_record_section(log, results)
    tops = log[log["is_top"].astype(str) == "1"]
    s_all, s_top = clv.summary(log, results), clv.summary(tops, results)

    def fmt_pct(x, nd=1, mult=100):
        return "NA" if x is None or pd.isna(x) else f"{x * mult:.{nd}f}%"

    top_clv = "NA" if s_top["avg_pts"] is None else f"{s_top['avg_pts']:+.1f} pts"
    with st.expander(f"📉 Closing line value: top picks {top_clv} avg"):
        c1, c2 = st.columns(2)
        c1.metric("Top picks: avg CLV", "NA" if s_top["avg_pts"] is None else f"{s_top['avg_pts']:+.1f} pts",
                  f"{s_top['n']} with a last pregame price · beat close {fmt_pct(s_top['beat_close'], 0)}", delta_color="off")
        px = "NA" if s_all["avg_price_pct"] is None or pd.isna(s_all["avg_price_pct"]) else f"{s_all['avg_price_pct']:+.1f}%"
        c2.metric("All candidates: avg CLV", "NA" if s_all["avg_pts"] is None else f"{s_all['avg_pts']:+.1f} pts",
                  f"{s_all['n']} bets · price CLV {px}", delta_color="off")
        s_true = clv.summary(clv.true_closes(log))
        if s_true["n"]:
            st.caption(f"**True closing prices only** (read within {clv.TRUE_CLOSE_MINS} min of puck drop): {s_true['n']} bets, "
                       f"avg CLV {s_true['avg_pts']:+.1f} pts, beat close {fmt_pct(s_true['beat_close'], 0)}. Trust this line most.")
        by_sign = "".join(
            f"<tr><td>{b['group']}</td><td>{b['bets']}</td><td>{b['graded']}</td>"
            f"<td><b>{fmt_pct(b['hit_rate'], 0)}</b></td></tr>" for b in s_all["by_sign"])
        if by_sign:
            st_html(f"""
            <div class='card'><div class='tbl-wrap'><table class='tbl'>
              <tr><th>All candidates</th><th>Bets</th><th>Graded</th><th>Hit rate</th></tr>{by_sign}
            </table></div></div>
            """)
        rows = ""
        for _, r in log.sort_values(["date", "is_top"], ascending=[False, False]).head(40).iterrows():
            res = results.get((str(r["date"]), str(r["pick"])))
            icon = STATUS_ICON.get(res, "❔") if res else "❔"
            top = " 🎯" if str(r["is_top"]) == "1" else ""
            close = fmt_odds(int(float(r["close_odds"]))) if str(r["close_odds"]) not in ("", "nan") else "NA"
            pick_px = fmt_odds(int(float(r["odds"]))) if str(r["odds"]) not in ("", "nan") else "NA"
            imp_p = f"{float(r['imp'])*100:.0f}%" if str(r["imp"]) not in ("", "nan") else "NA"
            imp_c = f"{float(r['close_imp'])*100:.0f}%" if str(r["close_imp"]) not in ("", "nan") else "NA"
            rows += (f"<tr><td>{icon} <b>{r['pick']}</b>{top}<br><span class='card-sub'>{str(r['date'])[5:]} · "
                     f"picked {r['saved_at']} · model {float(r['p'])*100:.0f}%</span></td>"
                     f"<td>{pick_px} → {close}</td><td>{imp_p} → {imp_c}</td>"
                     f"<td>{_clv_cell(r['clv_pts'])}<br><span class='card-sub'>{_clv_cell(r['clv_price_pct'], '%')}</span></td></tr>")
        st_html(f"""
        <div class='section'>CLV log ({len(log)} bets, 🎯 = top pick)</div>
        <div class='card'><div class='tbl-wrap'><table class='tbl'>
          <tr><th>Pick</th><th>Price → last</th><th>No-vig → last</th><th>CLV pts / price</th></tr>{rows}
        </table></div></div>
        """)
        st.caption("CLV = DraftKings' last pregame no-vig chance minus the no-vig chance when the pick was saved "
                   "(positive = the market moved toward us). Price CLV = the return you'd expect if the last pregame "
                   "price is fair. From Dec 30 on, prices are saved about 30 and 5 minutes before each puck drop; "
                   "earlier nights' last prices can be hours old. NA = no saved feed price or the line moved. "
                   "A few dozen bets say very little: CLV and hit rates swing a lot until there are a few hundred.")


with last_night_box:
    try:
        last_night_card(est_now.date())
    except Exception:  # noqa: BLE001
        pass

with tab_rec:
    top_pick_record_section(est_now.date())
    clv_record_section(est_now.date())
    best_bets_record_section(est_now.date())

    # -- Daily top-50 player review ---------------------------------------
    last_done = max(min(slate_date, est_now.date()) - datetime.timedelta(days=1), SEASON_START)
    review_d = st.session_state.get("review_date", last_done)
    if not (SEASON_START <= review_d <= last_done):
        review_d = last_done
        st.session_state.pop("review_date", None)
    top50_err = None
    try:
        top50 = daily_top_players(SEASON, review_d.isoformat())
    except Exception as exc:  # noqa: BLE001
        top50, top50_err = pd.DataFrame(), exc
    top50_lbl = (f"📋 Daily top 50 ({review_d:%b %-d}): " +
                 (f"{(top50['act_pts'] >= 1).mean()*100:.0f}% got a point" if not top50.empty else "no games"))
    exp_top50 = st.expander(top50_lbl)
with tab_rec, exp_top50:
    st.date_input("Slate to review", value=review_d, max_value=last_done, min_value=SEASON_START, key="review_date")
    if top50_err:
        st.error(f"Could not grade {review_d}: {top50_err}")
    if top50.empty:
        st.info(f"No completed games found for {review_d}.")
    else:
        hit = (top50["act_pts"] >= 1)
        c1, c2 = st.columns(2)
        c1.metric("1+ point hit rate", f"{hit.mean()*100:.0f}%  ({int(hit.sum())}/{len(top50)})",
                  f"model expected {top50['pt_p'].mean():.0f}%", delta_color="off")
        c2.metric("Points: proj vs actual", f"{top50['pts'].sum():.1f} vs {int(top50['act_pts'].sum())}",
                  f"{top50['act_pts'].sum() - top50['pts'].sum():+.1f} total", delta_color="off")
        c3, c4 = st.columns(2)
        scored = (top50["act_g"] >= 1)
        c3.metric("Scored a goal", f"{scored.mean()*100:.0f}%", f"model ATG {top50['atg'].mean():.0f}%", delta_color="off")
        c4.metric("SOG: proj vs actual", f"{top50['sog'].mean():.2f} vs {top50['act_sog'].mean():.2f}", "per player", delta_color="off")
        rows = "".join(
            f"<tr><td>{i}</td><td><b>{r['name']}</b> <span class='card-sub'>{r['team']} vs {r['opp']}</span></td>"
            f"<td>{r['pts']:.2f} ({r['pt_p']:.0f}%)</td>"
            f"<td><b>{int(r['act_pts'])}</b> ({int(r['act_g'])}G {int(r['act_a'])}A) {'✅' if r['act_pts'] >= 1 else '❌'}</td>"
            f"<td>{r['sog']:.1f} vs <b>{int(r['act_sog'])}</b></td></tr>"
            for i, (_, r) in enumerate(top50.iterrows(), start=1)
        )
        st_html(f"""
        <div class='section'>All {len(top50)} players for {review_d:%b %-d}</div>
        <div class='card'><div class='tbl-wrap'><table class='tbl'>
          <tr><th>#</th><th>Player</th><th>Proj pts (1+%)</th><th>Actual</th><th>SOG</th></tr>{rows}
        </table></div></div>
        """)

    if st.button("Grade the last 7 slates", width="stretch", key="grade_week"):
        hist = ""
        d = last_done
        graded = 0
        while graded < 7 and d >= SEASON_START:
            try:
                day_df = daily_top_players(SEASON, d.isoformat())
            except Exception:  # noqa: BLE001
                day_df = pd.DataFrame()
            if not day_df.empty:
                h = (day_df["act_pts"] >= 1)
                hist += (f"<tr><td>{d:%a %b %-d}</td><td>{len(day_df)}</td>"
                         f"<td><b>{h.mean()*100:.0f}%</b></td><td>{day_df['pt_p'].mean():.0f}%</td>"
                         f"<td>{day_df['act_pts'].sum() - day_df['pts'].sum():+.1f}</td></tr>")
                graded += 1
            d -= datetime.timedelta(days=1)
        if hist:
            st_html(f"""
            <div class='card'><div class='section'>Top-50 hit rate by slate</div>
            <div class='tbl-wrap'><table class='tbl'>
              <tr><th>Slate</th><th>Players</th><th>1+ pt hit</th><th>Model exp.</th><th>Pts vs proj</th></tr>{hist}
            </table></div></div>
            """)
        else:
            st.info("No completed slates found in that range.")
    st.caption(
        "Re-projected with today's season-to-date stats, the NHL-confirmed starting goalies, and only players who "
        "dressed, so this runs a bit optimistic versus true pregame picks."
    )

with tab_rec:
    end_d = min(slate_date, est_now.date()) - datetime.timedelta(days=1)
    rec, rec_err = pd.DataFrame(), None
    if end_d >= SEASON_START:
        try:
            rec = season_record(SEASON, SEASON_START.isoformat(), end_d.isoformat())
        except Exception as exc:  # noqa: BLE001
            rec_err = exc
    rec_lbl = ("🏆 Team winner picks: " + (f"{int(rec['hit'].sum())}-{len(rec) - int(rec['hit'].sum())} "
               f"({rec['hit'].mean()*100:.0f}%)" if not rec.empty else "no games yet"))
    with st.expander(rec_lbl):
        if rec_err:
            st.error(f"Could not build the season record: {rec_err}")
        elif rec.empty:
            st.info("No completed games yet this season." if end_d < SEASON_START else "No completed games found.")
        else:
            wins = int(rec["hit"].sum())
            c1, c2 = st.columns(2)
            c1.metric("Winner picks", f"{wins}-{len(rec) - wins}", f"{rec['hit'].mean()*100:.1f}% hit rate", delta_color="off")
            c2.metric("Total goals error", f"{rec['tot_err'].abs().mean():.2f} per game",
                      f"bias {rec['tot_err'].mean():+.2f} (actual − proj)", delta_color="off")
            c3, c4 = st.columns(2)
            c3.metric("O/U 5.5 calls", f"{rec['o55_hit'].mean()*100:.1f}%", f"{len(rec)} games", delta_color="off")
            team_err = pd.concat([(rec["a_goals"] - rec["proj_a"]).abs(), (rec["h_goals"] - rec["proj_h"]).abs()]).mean()
            c4.metric("Team goals error", f"{team_err:.2f} per team", f"avg proj total {rec['proj_tot'].mean():.2f}", delta_color="off")

            bins = [(0.5, 0.55, "50–55%"), (0.55, 0.60, "55–60%"), (0.60, 0.65, "60–65%"), (0.65, 1.01, "65%+")]
            conf_rows = ""
            for lo, hi, lab in bins:
                sub = rec[(rec["pick_p"] >= lo) & (rec["pick_p"] < hi)]
                if len(sub):
                    conf_rows += f"<tr><td>{lab}</td><td>{len(sub)}</td><td>{sub['pick_p'].mean()*100:.0f}%</td><td><b>{sub['hit'].mean()*100:.0f}%</b></td></tr>"
            last7 = rec[rec["date"] > (end_d - datetime.timedelta(days=7)).isoformat()]
            l7 = f"{int(last7['hit'].sum())}-{len(last7) - int(last7['hit'].sum())}" if len(last7) else "—"
            recent = ""
            for _, r in rec.sort_values(["date"], ascending=False).head(20).iterrows():
                sfx = "" if r["last"] == "REG" else f" ({r['last']})"
                recent += (
                    f"<tr><td>{r['date'][5:]}</td><td>{r['away']} @ {r['home']}</td>"
                    f"<td>{r['proj_a']:.1f}–{r['proj_h']:.1f}</td><td><b>{r['a_goals']}–{r['h_goals']}</b>{sfx}</td>"
                    f"<td>{r['pick']} {'✅' if r['hit'] else '❌'}</td></tr>"
                )
            st_html(
                f"""
                <div class='card'>
                  <div class='section'>By confidence · last 7 days {l7}</div>
                  <div class='tbl-wrap'><table class='tbl'>
                    <tr><th>Pick win %</th><th>Games</th><th>Avg model %</th><th>Hit rate</th></tr>{conf_rows}
                  </table></div>
                </div>
                <div class='card'>
                  <div class='section'>Recent results</div>
                  <div class='tbl-wrap'><table class='tbl'>
                    <tr><th>Date</th><th>Game</th><th>Proj</th><th>Final</th><th>Pick</th></tr>{recent}
                  </table></div>
                </div>
                """)
            st.caption(
                "Graded with today's season-to-date MoneyPuck stats and each team's #1 goalie, so earlier games are "
                "partly in-sample and this record runs a bit optimistic. Shootout wins count for the winner."
            )

st.caption(
    f"MoneyPuck {SEASON} season summary · NHL API schedule & box scores · "
    + (f"{N_SIMS:,} Poisson sims" if GAMMA_SHAPE >= 1e5 else f"{N_SIMS:,} Gamma-Poisson sims (shape {GAMMA_SHAPE:g})") + f" · B2B {B2B_OFF:.2f} off / {B2B_DEF:.2f} def"
)
