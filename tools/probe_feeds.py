"""Temporary: inspect ESPN's DraftKings prop bets feed."""
import datetime, json, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests
import odds_feeds as of

today = datetime.datetime.now(of.EST).date().isoformat()
sb = requests.get(of.ESPN_SCOREBOARD, params={"dates": today.replace("-", "")}, timeout=20).json()
ev = sb["events"][0]
eid = ev["id"]
print("event", eid, ev.get("name"), [c["team"]["abbreviation"] for c in ev["competitions"][0]["competitors"]])
base = f"https://sports.core.api.espn.com/v2/sports/hockey/leagues/nhl/events/{eid}/competitions/{eid}/odds/100/propBets"
r = requests.get(base, params={"limit": 1000}, timeout=30).json()
items = r.get("items", [])
print("count", r.get("count"), "got", len(items), "pages", r.get("pageCount"))
for it in items[:4]:
    print(json.dumps(it)[:1500])
types = collections.Counter(json.dumps(it.get("type"))[:120] for it in items)
for t, n in types.most_common(40):
    print(n, t)
# keys beyond type
print(collections.Counter(tuple(sorted(it)) for it in items).most_common(3))
# one athlete ref
a = items[0]["athlete"]["$ref"]
aj = requests.get(a.replace("http://", "https://"), timeout=20).json()
print("athlete", aj.get("id"), aj.get("displayName"), aj.get("fullName"), json.dumps(aj.get("team"))[:200])
s = requests.get("https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/summary", params={"event": eid}, timeout=20).json()
print("summary keys", list(s))
ro = s.get("rosters") or []
print("rosters", len(ro), json.dumps(ro[0])[:800] if ro else None)
bx = (s.get("boxscore") or {}).get("players") or []
print("box players", len(bx))
