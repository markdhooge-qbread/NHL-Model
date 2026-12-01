"""Temporary: check what the free prop feeds return from a cloud server."""
import datetime, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests
import odds_feeds as of

today = datetime.datetime.now(of.EST).date().isoformat()
print("date", today)
for url in (of.DK_LEAGUE, "https://sportsbook-nash.draftkings.com/api/sportscontent/dkusoh/v1/leagues/42133",
            "https://sportsbook-nash.draftkings.com/api/sportscontent/dkuscopa/v1/leagues/42133"):
    try:
        r = requests.get(url, headers=of.BROWSER_HEADERS, timeout=20)
        print("DK", url, r.status_code, len(r.content), r.text[:300].replace("\n", " "))
        if r.status_code == 200:
            js = r.json()
            names = sorted({(c.get("id"), c.get("name")) for lst in of._walk(js, "categories") for c in lst if isinstance(c, dict)}, key=str)
            print("  categories:", names[:60])
            subs = sorted({(s.get("categoryId"), s.get("id"), s.get("name")) for lst in of._walk(js, "subcategories") for s in lst if isinstance(s, dict)}, key=str)
            print("  subcategories:", subs[:120])
            print("  top keys:", list(js)[:20])
    except Exception as e:
        print("DK", url, "ERR", e)
rows, err = of.fetch_dk_props(today)
print("fetch_dk_props:", len(rows), err, rows[:3])
# ESPN core API prop bets
try:
    sb = requests.get(of.ESPN_SCOREBOARD, params={"dates": today.replace("-", "")}, timeout=20).json()
    ev = sb["events"][0]
    eid = ev["id"]
    print("ESPN event", eid, ev.get("name"))
    base = f"https://sports.core.api.espn.com/v2/sports/hockey/leagues/nhl/events/{eid}/competitions/{eid}/odds"
    o = requests.get(base, timeout=20).json()
    for it in o.get("items", [])[:5]:
        print("  provider", it.get("provider", {}).get("id"), it.get("provider", {}).get("name"))
    for pid in ("100", "40", "58", "1004", "1002"):
        r = requests.get(f"{base}/{pid}/propBets", params={"limit": 50}, timeout=20)
        print("  propBets", pid, r.status_code, r.text[:400].replace("\n", " "))
except Exception as e:
    print("ESPN ERR", e)
