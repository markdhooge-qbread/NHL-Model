"""Tonight's starting goalies, power-play units, injuries and scratches from free public pages. No Streamlit here.

Sources (all checked from GitHub's servers on Dec 29 2026):
  * DailyFaceoff starting goalies   one page a night, each starter marked Confirmed, Likely or unmarked
  * ESPN scoreboard                 the same thing as "probables"; the fallback when DailyFaceoff is down
  * DailyFaceoff line combinations  one page a team: lines, power-play units, injured list, game-time decisions
  * ESPN injuries                   one call for the league: Out, Injured Reserve, Day-To-Day
  * NHL right-rail                  official scratches, posted from about half an hour before puck drop

Every fetch returns None on failure, so a source that's down just leaves the old behavior in place.
"""
import json
import re

import requests

from odds_feeds import _norm as norm_name, team_abbr

UA = {"User-Agent": "Mozilla/5.0"}
DFO = "https://www.dailyfaceoff.com"
ESPN = "https://site.api.espn.com/apis/site/v2/sports/hockey/nhl"
NHL_API = "https://api-web.nhle.com/v1"
OUT_STATUSES = {"out", "injured reserve", "ir", "ir-lt", "ltir", "suspension", "suspended"}
SLUGS = {
    "ANA": "anaheim-ducks", "BOS": "boston-bruins", "BUF": "buffalo-sabres", "CGY": "calgary-flames",
    "CAR": "carolina-hurricanes", "CHI": "chicago-blackhawks", "COL": "colorado-avalanche",
    "CBJ": "columbus-blue-jackets", "DAL": "dallas-stars", "DET": "detroit-red-wings", "EDM": "edmonton-oilers",
    "FLA": "florida-panthers", "LAK": "los-angeles-kings", "MIN": "minnesota-wild", "MTL": "montreal-canadiens",
    "NSH": "nashville-predators", "NJD": "new-jersey-devils", "NYI": "new-york-islanders", "NYR": "new-york-rangers",
    "OTT": "ottawa-senators", "PHI": "philadelphia-flyers", "PIT": "pittsburgh-penguins", "SJS": "san-jose-sharks",
    "SEA": "seattle-kraken", "STL": "st-louis-blues", "TBL": "tampa-bay-lightning", "TOR": "toronto-maple-leafs",
    "UTA": "utah-mammoth", "VAN": "vancouver-canucks", "VGK": "vegas-golden-knights", "WSH": "washington-capitals",
    "WPG": "winnipeg-jets",
}
BY_SLUG = {v: k for k, v in SLUGS.items()}


def _get(url, timeout=12):
    try:
        r = requests.get(url, headers=UA, timeout=timeout)
        r.raise_for_status()
        return r
    except Exception:  # noqa: BLE001
        return None


def _page_props(html):
    m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', html or "", re.S)
    return json.loads(m.group(1))["props"]["pageProps"] if m else {}


# -- Starting goalies --------------------------------------------------------
def parse_dfo_goalies(html):
    """{team: {"name", "status"}}; status is 'confirmed', 'likely' or 'projected'."""
    out = {}
    for g in _page_props(html).get("data") or []:
        for s in ("away", "home"):
            team, name = BY_SLUG.get(g.get(f"{s}TeamSlug")), g.get(f"{s}GoalieName")
            if team and name:
                st = str(g.get(f"{s}NewsStrengthName") or "").lower()
                out[team] = {"name": name, "status": st if st in ("confirmed", "likely") else "projected",
                             "src": "DailyFaceoff"}
    return out


def parse_espn_goalies(js):
    out = {}
    for ev in js.get("events", []):
        for c in (ev.get("competitions") or [{}])[0].get("competitors", []):
            t = c.get("team") or {}
            team = team_abbr(t.get("displayName"), t.get("abbreviation"))
            for p in (c.get("probables") or [])[:1]:
                name = (p.get("athlete") or {}).get("displayName")
                if team and name:
                    ok = str((p.get("status") or {}).get("type") or "").lower() == "confirmed"
                    out[team] = {"name": name, "status": "confirmed" if ok else "projected", "src": "ESPN"}
    return out


RANK = {"confirmed": 2, "likely": 1, "projected": 0}


def merge_goalies(dfo, espn):
    """DailyFaceoff, unless only ESPN has the team or only ESPN calls its starter confirmed."""
    out = dict(espn or {})
    for team, d in (dfo or {}).items():
        e = out.get(team)
        if not (e and e["status"] == "confirmed" and d["status"] != "confirmed"):
            out[team] = d
    return out


def fetch_goalies(date_str):
    dfo = espn = None
    r = _get(f"{DFO}/starting-goalies/{date_str}")
    try:
        dfo = parse_dfo_goalies(r.text) if r else None
    except Exception:  # noqa: BLE001  (page layout changed)
        dfo = None
    r = _get(f"{ESPN}/scoreboard?dates={date_str.replace('-', '')}")
    try:
        espn = parse_espn_goalies(r.json()) if r else None
    except Exception:  # noqa: BLE001
        espn = None
    return merge_goalies(dfo, espn)


# -- Lines, power-play units, injuries ---------------------------------------
def parse_dfo_lines(html):
    """{"pp": {name key: 1 or 2}, "out": {...}, "gtd": {...}, "source", "updated"} for one team, or None."""
    c = _page_props(html).get("combinations") or {}
    if not c.get("players"):
        return None
    pp, out, gtd, lineup = {}, set(), set(), set()
    for p in c["players"]:
        k, grp = norm_name(p.get("name")), str(p.get("groupIdentifier") or "")
        if grp in ("pp1", "pp2"):
            pp[k] = min(int(grp[-1]), pp.get(k, 9))
        if re.fullmatch(r"[fd]\d", grp):
            lineup.add(k)
        if str(p.get("injuryStatus") or "").lower() in OUT_STATUSES or grp == "ir":
            out.add(k)
        if p.get("gameTimeDecision"):
            gtd.add(k)
    return {"pp": pp, "out": out, "gtd": gtd - out, "lineup": lineup, "source": c.get("sourceName") or "",
            "updated": c.get("updatedAt") or ""}


def fetch_lines(team):
    r = _get(f"{DFO}/teams/{SLUGS[team]}/line-combinations") if team in SLUGS else None
    try:
        return parse_dfo_lines(r.text) if r else None
    except Exception:  # noqa: BLE001
        return None


def parse_espn_injuries(js):
    """{team: {name key: status}} with ESPN's own status words."""
    out = {}
    for t in js.get("injuries", []):
        team = team_abbr(t.get("displayName"))
        for i in t.get("injuries", []):
            name = (i.get("athlete") or {}).get("displayName")
            if team and name:
                out.setdefault(team, {})[norm_name(name)] = str(i.get("status") or "")
    return out


def fetch_injuries():
    r = _get(f"{ESPN}/injuries")
    try:
        return parse_espn_injuries(r.json()) if r else None
    except Exception:  # noqa: BLE001
        return None


# -- Official scratches ------------------------------------------------------
def parse_scratches(js):
    """{"away": {player ids}, "home": {player ids}}; empty sets until the NHL posts them."""
    info = js.get("gameInfo") or {}
    return {s: {p["id"] for p in (info.get(f"{s}Team") or {}).get("scratches", []) if p.get("id")} for s in ("away", "home")}


def fetch_scratches(game_id):
    r = _get(f"{NHL_API}/gamecenter/{game_id}/right-rail")
    try:
        return parse_scratches(r.json()) if r else None
    except Exception:  # noqa: BLE001
        return None
