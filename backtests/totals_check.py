"""Totals check: is the game model biased toward the Under, and which settings fix it?

    python -m backtests.totals_check                       # seasons 2024, 2025, 2026

For every game (season-to-date data as of that morning, assumed #1 goalies, like backtests/run_backtest.py)
it runs a few candidate settings and reports, per season and setting:
  * average projected total vs actual, and the forecast vs actual share of Over 5.5 / Over 6.5 / shutouts
  * exact-total and O/U 5.5 / 6.5 log loss (lower is better)
  * against saved DraftKings totals (lines/*.csv, lines/auto/*.csv): how often the model's side is the Under,
    and its average edge on each side. An unbiased model should land near half and half.

Results: backtests/results/totals_check.md and .csv. Nothing here changes the live parameters.
"""
import argparse
import datetime
import glob
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from backtests import asof, data, metrics  # noqa: E402
from backtests.run_backtest import market_lines  # noqa: E402
from model_core import DEFAULT_PARAMS, Model, implied_no_vig, pmf_over_under  # noqa: E402

OUT = os.path.join(ROOT, "backtests", "results")
OA, OH = DEFAULT_PARAMS["other_a"], DEFAULT_PARAMS["other_h"]
VARIANTS = {
    "live": {},
    "other goals x1.5": {"other_a": OA * 1.5, "other_h": OH * 1.5},
    "Poisson": {"gamma_shape": 1e6},
    "other x1.5 + Poisson": {"other_a": OA * 1.5, "other_h": OH * 1.5, "gamma_shape": 1e6},
}


def run_season(season, n_sims, min_gp, today, lines):
    results = data.nhl_results(season, today)
    tg = data.team_games([season])
    gg = data.goalie_games([season])
    gp_prev = asof.goalies_season(data.goalie_games([season - 1]))
    played = results.groupby("date").apply(lambda d: set(d["away"]) | set(d["home"])).to_dict()
    sk = asof.empty_skaters()
    rows = []
    for date_str, day in results.groupby("date", sort=True):
        teams = asof.teams_asof(tg, date_str)
        if teams.empty:
            continue
        goalies = asof.goalies_asof(gg, date_str)
        prev = (datetime.date.fromisoformat(date_str) - datetime.timedelta(days=1)).isoformat()
        b2b = played.get(prev, set())
        gp = teams[teams["situation"] == "all"].set_index("team")["games_played"]
        models = {k: Model(teams, goalies, sk, b2b, params=v, n_sims=n_sims, goalies_prev=gp_prev) for k, v in VARIANTS.items()}
        for _, res in day.iterrows():
            aa, ha, gid = res["away"], res["home"], int(res["id"])
            m0 = models["live"]
            a_mp, h_mp = m0.to_mp(aa), m0.to_mp(ha)
            if a_mp not in gp.index or h_mp not in gp.index or min(gp[a_mp], gp[h_mp]) < min_gp:
                continue
            tot = int(res["a_goals"] + res["h_goals"])
            mk = lines.get((date_str, aa, ha), {}).get("total")
            for name, m in models.items():
                try:
                    sim = m.simulate_game(aa, ha, m.get_goalie(aa), m.get_goalie(ha), seed=gid % 100000)
                except (ValueError, IndexError, KeyError, ZeroDivisionError):
                    continue
                pmf = np.asarray(sim["tot_pmf"], float)
                o55, o65 = pmf_over_under(pmf, 5.5)[0], pmf_over_under(pmf, 6.5)[0]
                row = {"season": season, "date": date_str, "id": gid, "away": aa, "home": ha, "variant": name,
                       "total": tot, "proj_tot": sim["proj_tot"], "o55": o55, "o65": o65, "shutout_p": sim["shutout"],
                       "shutout": int(res["a_goals"] == 0 or res["h_goals"] == 0),
                       "total_ll": metrics.cat_log_loss_vec([pmf[tot] if tot < len(pmf) else 0.0])[0],
                       "o55_ll": metrics.log_loss_vec([o55], [tot > 5.5])[0],
                       "o65_ll": metrics.log_loss_vec([o65], [tot > 6.5])[0],
                       "mk_line": np.nan, "mk_over": np.nan, "model_over": np.nan}
                if mk:
                    line, ov, un = mk
                    if line is not None and ov is not None and un is not None:
                        p_o, p_u, _ = pmf_over_under(pmf, line)
                        row.update(mk_line=line, mk_over=implied_no_vig(ov, un),
                                   model_over=p_o / max(p_o + p_u, 1e-9))
                rows.append(row)
        print(f"{date_str}: {len(rows)} rows", flush=True)
    return pd.DataFrame(rows)


def summarize(df):
    out = []
    for (season, var), d in df.groupby(["season", "variant"], sort=False):
        mk = d.dropna(subset=["mk_over"])
        under = mk["model_over"] < mk["mk_over"]
        out.append({
            "season": season, "variant": var, "games": len(d),
            "proj total": d["proj_tot"].mean(), "actual total": d["total"].mean(),
            "O5.5 forecast": d["o55"].mean(), "O5.5 actual": (d["total"] > 5.5).mean(),
            "O6.5 forecast": d["o65"].mean(), "O6.5 actual": (d["total"] > 6.5).mean(),
            "shutout forecast": d["shutout_p"].mean(), "shutout actual": d["shutout"].mean(),
            "total LL": d["total_ll"].mean(), "O/U 5.5 LL": d["o55_ll"].mean(), "O/U 6.5 LL": d["o65_ll"].mean(),
            "DK games": len(mk), "model sides Under": under.mean() if len(mk) else np.nan,
            "avg Under edge": ((mk["mk_over"] - mk["model_over"])[under]).mean() * 100 if under.any() else np.nan,
            "Under edge 8+": int(((mk["mk_over"] - mk["model_over"]) >= 0.08).sum()) if len(mk) else 0,
            "Over edge 8+": int(((mk["model_over"] - mk["mk_over"]) >= 0.08).sum()) if len(mk) else 0,
            "actual Over vs DK line": ((mk["total"] > mk["mk_line"]).mean()) if len(mk) else np.nan,
        })
    return pd.DataFrame(out)


def paired(df, a, b, col="total_ll"):
    x = df[df["variant"] == a].set_index("id")[col]
    y = df[df["variant"] == b].set_index("id")[col]
    idx = x.index.intersection(y.index)
    return metrics.paired_diff(y.loc[idx], x.loc[idx])


def md(df):
    cols = list(df.columns)
    s = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    for _, r in df.iterrows():
        s += "| " + " | ".join(f"{v:.3f}" if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |\n"
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seasons", type=int, nargs="+", default=[2024, 2025, 2026])
    ap.add_argument("--n-sims", type=int, default=6000)
    ap.add_argument("--min-gp", type=int, default=5)
    a = ap.parse_args(argv)
    today = datetime.date.today()
    data.prefetch(a.seasons, current=max(a.seasons), today=today)
    lines = market_lines(sorted(glob.glob(os.path.join(ROOT, "lines", "20*.csv")) +
                                glob.glob(os.path.join(ROOT, "lines", "auto", "20*.csv"))))
    df = pd.concat([run_season(s, a.n_sims, a.min_gp, today, lines) for s in a.seasons], ignore_index=True)
    s = summarize(df)
    s.to_csv(os.path.join(OUT, "totals_check.csv"), index=False)
    txt = ["# Totals check", "", f"Run {today} · {a.n_sims:,} sims per game · season-to-date data as of each morning · "
           "assumed #1 goalies. LL = log loss (lower is better).", "", md(s), "",
           "## Paired difference vs live (negative = better), per season", "",
           "| season | variant | exact-total LL diff | SE | O/U 6.5 LL diff | SE |", "|---|---|---|---|---|---|"]
    for season in a.seasons:
        d = df[df["season"] == season]
        for v in list(VARIANTS)[1:]:
            t, ts = paired(d, "live", v)
            o, os_ = paired(d, "live", v, "o65_ll")
            txt.append(f"| {season} | {v} | {t:+.4f} | {ts:.4f} | {o:+.4f} | {os_:.4f} |")
    with open(os.path.join(OUT, "totals_check.md"), "w") as fh:
        fh.write("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
