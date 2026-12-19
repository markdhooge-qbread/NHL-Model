"""One-off: run today's slate with a goalie override (default BOS -> DiPietro) and print the results.

Part 1 simulates every game with model_core (projected #1 goalies, plus the override), and shows the
override game both ways. Part 2 runs app.py headless with the override in session state, with NO
GitHub token so nothing is saved to picks-data, and prints the Bets tab text.
"""
import datetime
import html
import io
import os
import re
import sys
from zoneinfo import ZoneInfo

import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from model_core import Model  # noqa: E402

EST = ZoneInfo("America/New_York")
TEAM = os.environ.get("OVR_TEAM", "BOS")
GOALIE_Q = os.environ.get("OVR_GOALIE", "DiPietro").lower()
MP = "https://moneypuck.com/moneypuck/playerData/seasonSummary/2026/regular/{}.csv"
NHL = "https://api-web.nhle.com/v1"

today = datetime.datetime.now(EST).date()
ds, prev = today.isoformat(), (today - datetime.timedelta(days=1)).isoformat()
dfs = [pd.read_csv(io.StringIO(requests.get(MP.format(n), headers={"User-Agent": "Mozilla/5.0"}, timeout=30).text))
       for n in ("teams", "goalies", "skaters")]


def sched(d):
    return requests.get(f"{NHL}/schedule/{d}", timeout=20).json()


def games(s, d):
    return [g for w in s.get("gameWeek", []) if w["date"] == d for g in w["games"]]


b2b = {g[k]["abbrev"] for g in games(sched(prev), prev) for k in ("awayTeam", "homeTeam")}
gs = games(sched(ds), ds)
m = Model(*dfs, b2b)
tg = m.team_goalies(TEAM)
print(f"# Slate {ds} ({len(gs)} games), B2B: {', '.join(sorted(b2b)) or 'none'}\n")
print(f"{TEAM} goalies in MoneyPuck:")
for _, r in tg.iterrows():
    print(f"  {r['name']}: {int(r['games_played'])} GP, GSAx {r['xGoals'] - r['goals']:+.1f}")
match = [n for n in tg["name"] if GOALIE_Q in n.lower()]
ovr = match[0] if match else None
print(f"Override goalie: {ovr}\n")


def line(aa, ha, ag, hg, s):
    return (f"{aa} @ {ha}: {aa} {s['a_win']:.1%} / {ha} {s['h_win']:.1%} | score {s['proj_a']:.2f}-{s['proj_h']:.2f} | "
            f"total {s['proj_tot']:.2f}, o5.5 {s['o55']:.1%} | G {ag['name']} ({ag['adj60']:+.2f}) v {hg['name']} ({hg['adj60']:+.2f})")


for g in gs:
    aa, ha = g["awayTeam"]["abbrev"], g["homeTeam"]["abbrev"]
    seed = g["id"] % 100000
    ag0, hg0 = m.get_goalie(aa), m.get_goalie(ha)
    if TEAM in (aa, ha) and ovr:
        print("BASE   " + line(aa, ha, ag0, hg0, m.simulate_game(aa, ha, ag0, hg0, seed)))
        ag1 = m.get_goalie(aa, ovr) if aa == TEAM else ag0
        hg1 = m.get_goalie(ha, ovr) if ha == TEAM else hg0
        print("SWAP   " + line(aa, ha, ag1, hg1, m.simulate_game(aa, ha, ag1, hg1, seed)))
    else:
        print("       " + line(aa, ha, ag0, hg0, m.simulate_game(aa, ha, ag0, hg0, seed)))

if not ovr:
    sys.exit(0)

print("\n# App run with override (Bets tab text)\n")
os.environ.pop("GITHUB_TOKEN", None)
from streamlit.testing.v1 import AppTest  # noqa: E402

at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=900)
at.session_state["goalie_overrides"] = {TEAM: ovr}
at.run()
for e in at.exception:
    print("EXCEPTION:", e.value)
for tab_i, tab in enumerate(at.tabs[:2]):
    print(f"\n## Tab {tab_i}: {tab.label}\n")
    for el in tab.markdown:
        t = re.sub(r"<(br|/tr|/div|/h\d)[^>]*>", "\n", str(el.value))
        t = html.unescape(re.sub(r"<[^>]+>", " ", t))
        t = "\n".join(re.sub(r"\s+", " ", x).strip() for x in t.splitlines())
        t = re.sub(r"\n+", "\n", t).strip()
        if t:
            print(t + "\n")
    for el in tab.dataframe:
        print(el.value.to_string(max_rows=60))
