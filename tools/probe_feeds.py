"""Temporary: run the new props fetch from a cloud server."""
import datetime, sys, os, time, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import odds_feeds as of

today = datetime.datetime.now(of.EST).date().isoformat()
t = time.time()
rows, err = of.fetch_props(today)
print("fetch_props", today, len(rows), err, f"{time.time()-t:.1f}s")
print(collections.Counter((r["game"], r["market"]) for r in rows))
for r in rows[:15]:
    print(r)
