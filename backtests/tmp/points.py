"""Throwaway: test point-projection variants on accuracy players.csv + saved DK candidates."""
import sys, glob
import numpy as np, pandas as pd

P = pd.read_csv(sys.argv[1])
cand_dir, graded = sys.argv[2], sys.argv[3]
P = P[P["proj_pts"].notna()].copy()
P["F"] = (P["pos"] != "D")
P["hit"] = (P["pts"] >= 1).astype(float)
SPLIT = "2026-12-01"
tr = P[P["date"] < SPLIT]
pos_mean = tr.groupby("F")["pts"].mean().to_dict()
P["pm"] = P["F"].map(pos_mean)
nv = P["naive_pts"].fillna(P["pm"])
gp = P["gp"].clip(lower=0)


def shrunk_naive(n):
    return (nv * gp + P["pm"] * n) / (gp + n)


V = {"current": P["proj_pts"]}
for k in (1.05, 1.1, 1.15):
    V[f"scale x{k}"] = P["proj_pts"] * k
for n in (2, 3, 5, 10):
    V[f"shrink proj to pos avg, {n} g"] = (P["proj_pts"] * gp + P["pm"] * n) / (gp + n)
for w in (0.25, 0.5):
    V[f"blend {int(w*100)}% own pts/g (shrunk 10 g)"] = (1 - w) * P["proj_pts"] + w * shrunk_naive(10)
V["own pts/g only (shrunk 10 g)"] = shrunk_naive(10)
V["shrink 5 g + blend 50% own"] = 0.5 * ((P["proj_pts"] * gp + P["pm"] * 5) / (gp + 5)) + 0.5 * shrunk_naive(10)
V["blend 50% + shrink 10 g"] = 0.5 * ((P["proj_pts"] * gp + P["pm"] * 10) / (gp + 10)) + 0.5 * shrunk_naive(10)


def prob(lam):
    return 1 - np.exp(-np.clip(lam, 1e-6, None))


# logistic recalibration of the current projection, fit on train only
def fit_logit(x, y, it=50):
    X = np.c_[np.ones_like(x), x]
    b = np.zeros(2)
    for _ in range(it):
        p = 1 / (1 + np.exp(-X @ b))
        W = p * (1 - p)
        b += np.linalg.solve(X.T @ (X * W[:, None]) + 1e-9 * np.eye(2), X.T @ (y - p))
    return b


def ll(p, y):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())


probs = {k: prob(v) for k, v in V.items()}
lx = np.log(np.clip(P["proj_pts"], 1e-3, None))
m = P["date"] < SPLIT
b = fit_logit(lx[m].values, P["hit"][m].values)
probs["recalibrated (logit, fit pre-Dec 1)"] = pd.Series(1 / (1 + np.exp(-(b[0] + b[1] * lx))), index=P.index)
b2 = fit_logit(np.log(np.clip(V["blend 50% + shrink 10 g"], 1e-3, None))[m].values, P["hit"][m].values)
probs["blend50+shrink, recalibrated"] = pd.Series(
    1 / (1 + np.exp(-(b2[0] + b2[1] * np.log(np.clip(V["blend 50% + shrink 10 g"], 1e-3, None))))), index=P.index)

print(f"rows {len(P)}, train {m.sum()}, test {(~m).sum()}, dates {P.date.min()}..{P.date.max()}")
print(f"actual pts/g {P.pts.mean():.3f}, proj {P.proj_pts.mean():.3f}; 1+ pt rate {P.hit.mean():.3f}")
rows = []
for k, p in probs.items():
    t = ~m
    g5 = t & (P["gp"] >= 5)
    under_conf = t & (p <= 0.25)  # model says Under 0.5 at 75%+
    rows.append({"variant": k, "logloss all": ll(p, P.hit), "logloss Dec1+": ll(p[t], P.hit[t]),
                 "brier Dec1+": float(((p[t] - P.hit[t]) ** 2).mean()), "logloss Dec1+ gp5+": ll(p[g5], P.hit[g5]),
                 "U0.5 >=75% n (Dec1+)": int(under_conf.sum()),
                 "U model": float(1 - p[under_conf].mean()) if under_conf.any() else np.nan,
                 "U actual": float(1 - P.hit[under_conf].mean()) if under_conf.any() else np.nan})
R = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(R.round(4).to_string(index=False))
print("logit b:", b, "b2:", b2)

# calibration buckets for current vs best
print("gp of rows with proj_pts<0.1:", P[P.proj_pts < 0.1].gp.describe().round(1).to_dict())
edges = [0, .1, .2, .3, .4, .5, .6, .7, 1.01]
for k in ("current", "shrink proj to pos avg, 5 g", "shrink 5 g + blend 50% own"):
    p = probs[k]
    c = pd.cut(p, edges)
    print(k)
    print(P.groupby(c, observed=True).apply(lambda d: pd.Series({"n": len(d), "fc": p[d.index].mean(), "act": d.hit.mean()})).round(3).to_string())

# betting check on saved DK point candidates
C = pd.concat([pd.read_csv(f) for f in glob.glob(f"{cand_dir}/*.csv")])
C = C[C["market"] == "Pts"].drop_duplicates(["date", "pick"])
G = pd.read_csv(graded)[["date", "pick", "result", "units"]]
C = C.merge(G, on=["date", "pick"], how="inner")
C = C[C.result.isin(["hit", "miss"])]
P["key"] = P["date"] + "|" + P["name"]
C["key"] = C["date"] + "|" + C["player"]
idx = P.drop_duplicates("key").set_index("key")
C = C[C.key.isin(idx.index)]
print(f"\nDK point candidates matched: {len(C)} of saved; lines: {C.line.value_counts().to_dict()}")


def side_p(row, lam):
    from math import exp, factorial, floor
    k = floor(row.line)
    under = sum(exp(-lam) * lam ** i / factorial(i) for i in range(k + 1))
    return under if row.side == "Under" else 1 - under


def payout(o):
    return o / 100 if o > 0 else 100 / -o


out = []
lamrow = {r.key: P.index[P.key == r.key][0] for r in C.itertuples()}
for k in ["current", "scale x1.1", "shrink proj to pos avg, 3 g", "shrink proj to pos avg, 5 g",
          "blend 50% own pts/g (shrunk 10 g)", "shrink 5 g + blend 50% own", "own pts/g only (shrunk 10 g)"]:
    lam = V[k]
    for thr in (0, 5, 10):
        n = w = und = 0
        u = 0.0
        for r in C.itertuples():
            pa = side_p(r, float(lam.loc[lamrow[r.key]]))
            ea = (pa - r.imp) * 100
            eb = ((1 - pa) - (1 - r.imp)) * 100
            if max(ea, eb) <= thr:
                continue
            take_a = ea >= eb
            odds = r.odds if take_a else r.other_odds
            if pd.isna(odds):
                continue
            won = (r.result == "hit") == take_a
            side = r.side if take_a else ("Over" if r.side == "Under" else "Under")
            n += 1; w += won; und += side == "Under"
            u += payout(odds) if won else -1
        out.append({"variant": k, "min edge": thr, "bets": n, "W-L": f"{w}-{n-w}", "units": round(u, 2), "unders": und})
print(pd.DataFrame(out).to_string(index=False))
