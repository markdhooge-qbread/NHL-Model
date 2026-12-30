"""How often is each way of naming the starter right? Offline: uses results/lineups/*.csv.gz.

    python -m backtests.starter_check

"Right" = the goalie who played the most in that game (so an early pull counts as a miss). The published names are
each page's last state, with DailyFaceoff's own time stamp for when it was posted.
"""
import os
import sys

import numpy as np
import pandas as pd

from backtests.goalie_test import D, goalie_table, load
from model_core import name_key
from odds_feeds import team_abbr


def main():
    g, gg = load()
    A, H = goalie_table(g, gg)
    P = pd.concat([A.assign(nhl=g["a_nhl"].values, b2b=g["a_b2b"].values, season=g["season"].values),
                   H.assign(nhl=g["h_nhl"].values, b2b=g["h_b2b"].values, season=g["season"].values)], ignore_index=True)
    st = gg.sort_values("icetime", ascending=False).drop_duplicates(["gameId", "playerTeam"]).sort_values("gameDate")
    hist = {k: (d["gameDate"].values, d["playerId"].values) for k, d in st.groupby(["season", "playerTeam"])}

    def b2b_rule(r):
        if not r.b2b:
            return r.top
        dates, ids = hist[(r.season, r.team)]
        n = np.searchsorted(dates, int(r.date.replace("-", "")))
        d = gg[(gg["season"] == r.season) & (gg["playerTeam"] == r.team) & (gg["gameDate"] < int(r.date.replace("-", "")))]
        rest = d[d["playerId"] != ids[n - 1]]["playerId"].value_counts()
        return rest.index[0] if len(rest) else r.top
    P["rule"] = [b2b_rule(r) for r in P.itertuples()]
    P["top_ok"], P["rule_ok"] = P["top"] == P["act"], P["rule"] == P["act"]
    print("Share of starters named right without any news\n", P.groupby(["season", "b2b"])[["top_ok", "rule_ok"]].mean().round(3))
    print(P.groupby("season")[["top_ok", "rule_ok"]].mean().round(3))
    n = pd.read_csv(os.path.join(D, "named.csv.gz"))
    n["nhl"] = n["team"].map(team_abbr)
    P["act_name"] = P["act"].map(gg.drop_duplicates("playerId").set_index("playerId")["name"].map(name_key))
    last = P[P["season"] == P["season"].max()]
    for src, d in n.groupby("src"):
        x = last.merge(d, on=["date", "nhl"])
        x["ok"] = x["goalie"].fillna("").map(name_key) == x["act_name"]
        x["lead"] = (pd.to_datetime(x["start"], format="ISO8601", utc=True)
                     - pd.to_datetime(x["at"], format="ISO8601", utc=True)).dt.total_seconds() / 3600
        c = x[x["status"] == "Confirmed"]
        print(f"\n{src}, this season: {len(x)} of {len(last)} starts, {len(c)} confirmed, {c['ok'].mean():.1%} right")
        if c["lead"].notna().any():
            print("  posted at least this many hours before the game:", {h: f"{(c['lead'] >= h).mean():.0%}" for h in (0.25, 0.5, 1, 3, 5, 8)})


if __name__ == "__main__":
    sys.exit(main())
