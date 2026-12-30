"""Does knowing tonight's starter help, and what goalie rating makes the most of it? Offline, about a minute.

    python -m backtests.goalie_test            # needs backtests/results/lineups/*.csv.gz from lineup_data.py

Exact Poisson math instead of simulation, so there is no sampling noise. Settings are picked on 2022-24 only,
then judged on 2025-26 and on this season.
"""
import os
import sys

import numpy as np
import pandas as pd
from math import lgamma

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "lineups")
K = np.arange(16)
LG = np.array([lgamma(i + 1) for i in K])
SPLITS = {"2022-24 (tuning)": (2022, 2023, 2024), "2025-26 season": (2025,), "2026-27 so far": (2026,)}


def load(min_gp=5):
    g = pd.read_csv(os.path.join(D, "games.csv.gz"))
    gg = pd.read_csv(os.path.join(D, "goalies.csv.gz"))
    gg = gg[gg["icetime"] > 0].sort_values(["gameDate", "gameId"])
    return g[g["gp_min"] >= min_gp].reset_index(drop=True), gg


def goalie_table(g, gg):
    """For each game side: season-to-date line of the assumed #1 and of the actual starter, plus last season's."""
    st = gg.sort_values("icetime", ascending=False).drop_duplicates(["gameId", "playerTeam"])
    actual = {(r.gameId, r.playerTeam): r.playerId for r in st.itertuples()}
    full = gg.groupby(["season", "playerId"]).agg(h=("icetime", "sum"), x=("xGoals", "sum"), a=("goals", "sum"))
    full = {k: (v.h / 3600, v.x - v.a) for k, v in zip(full.index, full.itertuples())}
    by_team = {k: d for k, d in gg.groupby(["season", "playerTeam"])}
    by_g = {k: d for k, d in gg.groupby(["season", "playerId"])}
    out = []
    for r in g.itertuples():
        di = int(r.date.replace("-", ""))
        for s, team in (("a", r.away), ("h", r.home)):
            t = by_team[(r.season, team)]
            t = t[t["gameDate"] < di]
            gp = t.groupby("playerId").agg(gp=("gameId", "nunique"), h=("icetime", "sum"), x=("xGoals", "sum"),
                                           a=("goals", "sum"))
            gp = gp.sort_values(["gp"], ascending=False, kind="stable")
            top = gp.index[0]
            act = actual.get((r.id, team))
            rec = {"i": r.Index, "side": s, "date": r.date, "team": team, "top": top, "act": act, "share_top": gp.gp.iloc[0] / gp.gp.sum()}
            for lbl, pid in (("top", top), ("act", act)):
                tm = gp.loc[pid] if pid in gp.index else None
                rec[f"{lbl}_team_h"] = tm.h / 3600 if tm is not None else 0.0
                rec[f"{lbl}_team_s"] = tm.x - tm.a if tm is not None else 0.0
                b = by_g.get((r.season, pid))
                b = b[b["gameDate"] < di] if b is not None else None
                rec[f"{lbl}_h"] = b["icetime"].sum() / 3600 if b is not None else 0.0
                rec[f"{lbl}_s"] = (b["xGoals"] - b["goals"]).sum() if b is not None else 0.0
                rec[f"{lbl}_ph"], rec[f"{lbl}_ps"] = full.get((r.season - 1, pid), (0.0, 0.0))
            out.append(rec)
    t = pd.DataFrame(out)
    return t[t.side == "a"].set_index("i"), t[t.side == "h"].set_index("i")


def live_adj(t, who):
    """The site's rating: #1 toward 0 over 15 h; anyone else toward -0.18 over 20 h, then -0.10. A goalie with no
    games for the team isn't in the site's table, so it falls back to the #1."""
    known = (t[f"{who}_team_h"] > 0) if who == "act" else pd.Series(True, index=t.index)
    top = t["top_team_s"] / (t["top_team_h"] + 15)
    bk = (t[f"{who}_team_s"] - 0.18 * 20) / (t[f"{who}_team_h"] + 20) - 0.10
    is_top = (t[who] == t["top"]) if who == "act" else known
    return np.where(is_top | ~known, top, bk)


def one_prior(t, who, prior, carry=0.0, nontop=0.0):
    """Same rule for every goalie: season-to-date plus `carry` of last season, toward 0 over `prior` hours.
    nontop = extra goals/60 (negative = worse) for a goalie who isn't the #1."""
    h, s = t[f"{who}_h"] + carry * t[f"{who}_ph"], t[f"{who}_s"] + carry * t[f"{who}_ps"]
    return s / (h + prior) + np.where(t[who] == t["top"], 0.0, nontop)


def losses(g, a_adj, h_adj):
    la = np.maximum(g["a_base"].values - np.asarray(h_adj), 0.8)
    lh = np.maximum(g["h_base"].values - np.asarray(a_adj), 0.8)
    pa = np.exp(np.outer(np.log(la), K) - la[:, None] - LG)
    ph = np.exp(np.outer(np.log(lh), K) - lh[:, None] - LG)
    cum = np.cumsum(pa, 1) - pa
    tie = (pa * ph).sum(1)
    hw = (ph * cum).sum(1) + tie * (1 - g["ot_a"].values)
    y = (g["h_goals"] > g["a_goals"]).values
    win = -np.log(np.where(y, hw, 1 - hw))
    tot = (g["a_goals"] + g["h_goals"]).values
    reg = np.zeros((len(g), 31))
    for i in K:
        reg[:, i:i + 16] += pa[:, [i]] * ph
    for i in K[:15]:                       # ties go to OT: one more goal
        m = pa[:, i] * ph[:, i]
        reg[:, 2 * i] -= m
        reg[:, 2 * i + 1] += m
    ex = -np.log(np.maximum(reg[np.arange(len(g)), tot], 1e-9))
    o6 = reg[:, 7:].sum(1) + reg[:, 6] * 0
    return win, ex, hw, o6, (reg * np.arange(31)).sum(1)


def row(g, lbl, L, R):
    out = {"variant": lbl}
    for n, ss in SPLITS.items():
        m = g["season"].isin(ss).values
        for j, k in ((0, "win"), (1, "total")):
            d = (L[j] - R[j])[m]
            out[f"{n} {k}"] = f"{d.mean():+.4f} ±{d.std() / np.sqrt(m.sum()):.4f}"
    return out


def main():
    g, gg = load()
    A, H = goalie_table(g, gg)
    ref = losses(g, live_adj(A, "top"), live_adj(H, "top"))
    for n, ss in SPLITS.items():
        m = g["season"].isin(ss).values
        same = np.concatenate([(A.top == A.act)[m], (H.top == H.act)[m]])
        print(f"{n}: {m.sum()} games, assumed #1 started {same.mean():.1%}, both right {((A.top == A.act) & (H.top == H.act))[m].mean():.1%}, "
              f"win loss {ref[0][m].mean():.4f}, total loss {ref[1][m].mean():.4f}, proj total {ref[4][m].mean():.2f} vs {(g.a_goals + g.h_goals)[m].mean():.2f}")
    rows = [row(g, "site rating, actual starter", losses(g, live_adj(A, "act"), live_adj(H, "act")), ref)]
    for who in ("top", "act"):
        for prior in (15, 30, 60, 100, 200):
            for carry in (0, 0.5, 1.0):
                for nt in ((0,) if who == "top" else (0, -0.1, -0.2)):
                    rows.append(row(g, f"{who} prior {prior} carry {carry} nontop {nt}",
                                    losses(g, one_prior(A, who, prior, carry, nt), one_prior(H, who, prior, carry, nt)), ref))
    t = pd.DataFrame(rows)
    pd.set_option("display.width", 250, "display.max_rows", 200, "display.max_columns", 20, "display.max_colwidth", 60)
    print(t.to_string(index=False))


if __name__ == "__main__":
    sys.exit(main())
