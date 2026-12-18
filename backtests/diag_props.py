"""Temporary: print MoneyPuck rows and projections for named skaters."""
import io, sys, requests, pandas as pd
sys.path.insert(0, ".")
from model_core import Model
B = "https://moneypuck.com/moneypuck/playerData/seasonSummary/2026/regular"
H = {"User-Agent": "Mozilla/5.0"}
d = {n: pd.read_csv(io.StringIO(requests.get(f"{B}/{n}.csv", headers=H, timeout=30).text)) for n in ("teams", "goalies", "skaters")}
sk = d["skaters"]
cols = ["playerId", "name", "team", "situation", "games_played", "icetime", "I_F_xGoals", "I_F_primaryAssists", "I_F_secondaryAssists", "I_F_shotsOnGoal", "I_F_points"]
for who in ("Huberdeau", "Nazar"):
    print(sk[sk["name"].str.contains(who)][[c for c in cols if c in sk]].to_string())
m = Model(d["teams"], d["goalies"], d["skaters"], set())
for t, o, h in (("CGY", "TBL", False), ("CHI", "OTT", False)):
    df = m.project_skaters(t, o, h, 0.0)
    print(t, "lowest pts:"); print(df.sort_values("pts").head(6).to_string())
    print(df[df["name"].str.contains("Huberdeau|Nazar")].to_string())
# League-wide: any skater with zero projection
allp = pd.concat([m.project_skaters(t, "TBL", False, 0.0).assign(team=t) for t in ("CGY", "CHI")])
print("pts<0.02:", allp[allp.pts < 0.02].to_string())
