"""Does a team score less than projected when its regulars are out? Offline, under a minute.

    python -m backtests.absence_test path/to/props_players.csv.gz     # also needs results/lineups/*.csv.gz

For each team game: points per game of regulars who didn't dress (10+ games, last played for this team), times the
share of the team's games they had played (a long absence is already in the team's season numbers). Then the
projected goals are cut by a fraction of that, chosen on the earlier seasons and judged on this one.
"""
import sys

import numpy as np
import pandas as pd

from backtests.goalie_test import goalie_table, load, losses, one_prior


def missing_points(p):
    p = p.assign(pts=p["all_g"] + p["all_a1"] + p["all_a2"]).sort_values(["gameDate", "gameId"])
    out = {}
    for (season, team), d in p.groupby(["season", "playerTeam"]):
        moved = p[(p["season"] == season)]
        first_other = moved[moved["playerTeam"] != team].groupby("playerId")["gameDate"].apply(list).to_dict()
        gp, pts, last, n = {}, {}, {}, 0
        for (date, gid), g in d.groupby(["gameDate", "gameId"], sort=True):
            dressed = set(g["playerId"])
            miss = 0.0
            for q, k in gp.items():
                if q in dressed or k < 10 or n < 10:
                    continue
                if any(last[q] < x <= date for x in first_other.get(q, [])):  # traded away
                    continue
                miss += pts[q] / k * (k / n)
            out[(gid, team)] = miss
            for r in g.itertuples():
                gp[r.playerId] = gp.get(r.playerId, 0) + 1
                pts[r.playerId] = pts.get(r.playerId, 0) + r.pts
                last[r.playerId] = date
            n += 1
    return out


def main(path):
    m = missing_points(pd.read_csv(path))
    g, gg = load(min_gp=10)
    g = g[g["season"] >= 2024].reset_index(drop=True)
    A, H = goalie_table(g, gg)
    ga, gh = one_prior(A, "act", 60, 1.0), one_prior(H, "act", 60, 1.0)
    ma = np.array([m.get((i, t), np.nan) for i, t in zip(g["id"], g["away"])])
    mh = np.array([m.get((i, t), np.nan) for i, t in zip(g["id"], g["home"])])
    ok = ~np.isnan(ma) & ~np.isnan(mh)
    print(f"{ok.sum()} games; missing points per team game: mean {np.nanmean(np.r_[ma, mh]):.2f}, 90th pct {np.nanpercentile(np.r_[ma, mh], 90):.2f}")
    ma, mh = np.nan_to_num(ma), np.nan_to_num(mh)
    ca, ch = ma - np.r_[ma, mh].mean(), mh - np.r_[ma, mh].mean()
    base = losses(g, ga, gh)
    tune, test = (g["season"] < 2026).values & ok, (g["season"] == 2026).values & ok
    for w in (0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4):
        x = losses(g.assign(a_base=g["a_base"] - w * ca, h_base=g["h_base"] - w * ch), ga, gh)
        s = f"goals lost per missing point {w:.2f}:"
        for lbl, k in (("2024-25", tune), ("this season", test)):
            for j, n in ((0, "win"), (1, "total")):
                d = (x[j] - base[j])[k]
                s += f"  {lbl} {n} {d.mean():+.4f} ±{d.std() / np.sqrt(k.sum()):.4f}"
        print(s)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
