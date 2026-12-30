"""Temporary: open the site headless with the real feeds and no token (saves nothing), and print what it used."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import snapshot_site, lineups, datetime
from zoneinfo import ZoneInfo
t = time.time()
at = snapshot_site.visit(None)
print("seconds", round(time.time() - t), "exceptions", [e.value for e in at.exception])
import re
for k, x in snapshot_site.page_text(at):
    if k in ("error", "warning") or "Starting goalies" in x or "GSAx/Game" in x:
        print(k, "|", re.sub(r"<[^>]+>|\s+", " ", x)[:1500])
d = datetime.datetime.now(ZoneInfo("America/New_York")).date()
for ds in (d, d + datetime.timedelta(days=1)):
    print(ds, lineups.fetch_goalies(ds.isoformat()))
inj = lineups.fetch_injuries()
for tm in ("TBL", "BOS", "UTA", "STL", "COL"):
    l = lineups.fetch_lines(tm)
    print(tm, l and (l["source"], l["updated"], "pp1", [k for k, v in l["pp"].items() if v == 1], "out", l["out"], "gtd", l["gtd"], len(l["lineup"])), "espn", (inj or {}).get(tm))
import requests
for i in (2026020604, 2026020626):
    for _ in range(5):
        r = requests.get(f"https://api-web.nhle.com/v1/gamecenter/{i}/boxscore")
        if r.ok: break
        print(r.status_code); time.sleep(15)
    b = r.json()
    print(i, b["gameState"], [(p["name"]["default"], p.get("starter"), p.get("toi")) for s in ("awayTeam", "homeTeam") for p in b["playerByGameStats"][s]["goalies"]])
