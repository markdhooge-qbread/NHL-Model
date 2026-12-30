"""Which free sources carry starting goalies, lines / power-play units and scratches? Read-only; prints to the job log."""
import datetime, json, re, sys
from zoneinfo import ZoneInfo
import requests

H = {"User-Agent": "Mozilla/5.0"}
now = datetime.datetime.now(ZoneInfo("America/New_York"))
today = now.date()
days = {"today": today, "tomorrow": today + datetime.timedelta(days=1), "last week": today - datetime.timedelta(days=7),
        "last month": today - datetime.timedelta(days=32), "last season": datetime.date(2026, 1, 15)}


def get(url, **kw):
    try:
        r = requests.get(url, headers=H, timeout=25, **kw)
        print(f"\n### {url}\n{r.status_code} {len(r.content)}b {r.headers.get('content-type')}")
        return r if r.ok else None
    except Exception as e:
        print(f"\n### {url}\nERR {type(e).__name__} {str(e)[:150]}")


def shape(o, d=0, mx=3):
    if isinstance(o, dict):
        return {k: shape(v, d + 1, mx) for k, v in list(o.items())[:60]} if d < mx else "{..}"
    if isinstance(o, list):
        return [f"n={len(o)}", shape(o[0], d + 1, mx)] if o and d < mx else f"[{len(o)}]"
    return str(o)[:70]


def nxt(r):
    m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', r.text, re.S)
    return json.loads(m.group(1)) if m else None


print("now", now)
for u in ("https://www.dailyfaceoff.com/robots.txt", "https://www.rotowire.com/robots.txt"):
    r = get(u)
    if r: print(r.text[:1500])
for lbl, d in days.items():
    r = get(f"https://www.dailyfaceoff.com/starting-goalies/{d}")
    if r:
        j = nxt(r)
        pp = (j or {}).get("props", {}).get("pageProps", {})
        print(lbl, "keys", list(pp))
        data = pp.get("data")
        if isinstance(data, list) and data:
            if lbl in ("today", "last month"): print(json.dumps(shape(data[0])))
            for g in data:
                print({k: v for k, v in g.items() if re.search("(?i)goalieName|newsStrength|newsCreated|teamSlug|dateGmt", k)})
        elif j: print(json.dumps(shape(pp))[:2500])
r = get("https://www.dailyfaceoff.com/teams/toronto-maple-leafs/line-combinations")
if r:
    pp = (nxt(r) or {}).get("props", {}).get("pageProps", {})
    print(json.dumps(shape(pp, mx=4))[:5000])
    c = pp.get("combinations") or {}
    for p in c.get("players", []): print({k: p.get(k) for k in ("name", "groupIdentifier", "groupName", "categoryIdentifier", "positionIdentifier", "injuryStatus", "gameTimeDecision")})
r = get("https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/injuries")
if r: print(json.dumps(shape(r.json(), mx=5))[:3000])
for lbl in ("today", "tomorrow", "last month"):
    r = get("https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/scoreboard?dates=" + days[lbl].strftime("%Y%m%d"))
    if r:
        for ev in r.json().get("events", []):
            for c in ev["competitions"][0]["competitors"]:
                print(ev.get("shortName"), ev["status"]["type"]["name"], c["team"]["abbreviation"],
                      [(p.get("name"), (p.get("athlete") or {}).get("displayName"), p.get("status")) for p in c.get("probables", [])])
r = get("https://www.rotowire.com/hockey/nhl-lineups.php")
if r: print(re.sub(r"<[^>]+>|\s+", " ", r.text[r.text.find("lineup__main"):][:6000])[:2500])
r = get(f"https://api-web.nhle.com/v1/score/{today}")
for g in (r.json().get("games", []) if r else []):
    print(g["id"], g["awayTeam"]["abbrev"], g["homeTeam"]["abbrev"], g["gameState"], g["startTimeUTC"])
    rr = get(f"https://api-web.nhle.com/v1/gamecenter/{g['id']}/right-rail")
    if rr:
        gi = rr.json().get("gameInfo", {})
        print({s: [x.get("lastName", {}).get("default") for x in gi.get(s, {}).get("scratches", [])] for s in ("awayTeam", "homeTeam")})
    b = get(f"https://api-web.nhle.com/v1/gamecenter/{g['id']}/boxscore")
    if b:
        p = b.json().get("playerByGameStats", {})
        print({s: (sum(len(p[s].get(k, [])) for k in ("forwards", "defense")), [(x["name"]["default"], x.get("starter")) for x in p[s].get("goalies", [])]) for s in p})
