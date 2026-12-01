"""Temporary: inspect ESPN's DraftKings prop bets feed (milestones, anytime, pair order, rosters)."""
import datetime, json, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests
import odds_feeds as of

today = datetime.datetime.now(of.EST).date().isoformat()
sb = requests.get(of.ESPN_SCOREBOARD, params={"dates": today.replace("-", "")}, timeout=20).json()
ev = sb["events"][0]
eid = ev["id"]
comp = ev["competitions"][0]
for c in comp["competitors"]:
    print("team", c["homeAway"], c["team"]["id"], c["team"]["abbreviation"])
items = requests.get(f"https://sports.core.api.espn.com/v2/sports/hockey/leagues/nhl/events/{eid}/competitions/{eid}/odds/100/propBets",
                     params={"limit": 1000}, timeout=30).json()["items"]
def short(it):
    a = (it.get("athlete") or {}).get("$ref", "").split("/athletes/")[-1].split("?")[0]
    return (a, it["type"]["name"], it["odds"].get("total", {}).get("value"), it["odds"]["american"]["value"], it["current"]["target"].get("value") if it.get("current") else None)
for name in ("Total Shots on Goal", "Shots on Goal Milestones", "Anytime Goalscorer", "Points Milestones", "Total Points"):
    sel = [short(it) for it in items if it["type"]["name"] == name]
    print(name, len(sel))
    for s in sel[:12]:
        print("   ", s)
tid = comp["competitors"][0]["team"]["id"]
r = requests.get(f"https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/teams/{tid}/roster", timeout=20).json()
print("roster keys", list(r))
ath = r.get("athletes") or []
print(json.dumps(ath[0])[:600] if ath else None)
