"""How close the model's projections come to what actually happened, this season to date.

    python -m backtests.accuracy                       # season 2026, recent window = last 7 days
    python -m backtests.accuracy --since 2026-11-24    # pick the recent window

No betting lines. For every game it rebuilds the MoneyPuck team, goalie and skater tables as of that morning
(season to date, nothing from the game itself or later), runs model_core.Model the way the site does (assumed
#1 goalies, the skaters who actually dressed), and compares the projection to the final and the box score:

  * Game flow: goals per team, total, winner, 5v5 xG, power-play xG and minutes, team shots on goal (sum of the
    skater projections), 1st-period goals, shutouts. Also run with the parameters from before PR 20
    (gamma 18, other goals +0.16/+0.18) to show what that change did.
  * Player stats: shots on goal, goals (anytime %), points (1+ point %), time on ice, against a naive
    baseline (the player's own season-to-date per-game average, no matchup adjustments).

Results go to backtests/results/accuracy/. Nothing here changes the live parameters.
"""
import argparse
import datetime
import io
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from backtests import asof, data, metrics  # noqa: E402
from model_core import Model, add_prior_season, line_probs  # noqa: E402

OUT = os.path.join(ROOT, "backtests", "results", "accuracy")
PRE_PR20 = {"gamma_shape": 18.0, "other_a": 0.16, "other_h": 0.18}
SK_COLS = ["playerId", "season", "name", "gameId", "playerTeam", "gameDate", "position", "situation", "icetime",
           "I_F_shotsOnGoal", "I_F_xGoals", "I_F_primaryAssists", "I_F_secondaryAssists", "I_F_goals", "I_F_points"]
SK_SUM = ["icetime", "I_F_shotsOnGoal", "I_F_xGoals", "I_F_primaryAssists", "I_F_secondaryAssists", "I_F_goals"]


# ----------------------------------------------------------------------------
# Skater game-by-game data (MoneyPuck, one file per player)
# ----------------------------------------------------------------------------
def skater_ids(season):
    r = data._get(f"{data.MP}/seasonSummary/{season}/regular/skaters.csv")
    if r is None:
        return []
    df = pd.read_csv(io.StringIO(r.text))
    return sorted(int(x) for x in df["playerId"].unique())


def skater_games(season, max_age_h=6):
    """Skater game rows (all / 5on5 / 5on4) for a season. Files older than max_age_h hours are refetched."""
    frames, missing = [], 0
    ids = skater_ids(season)
    print(f"{len(ids)} skaters in the {season} summary", flush=True)
    for i, pid in enumerate(ids):
        f = data._path("mp", "skaters", f"{pid}.csv")
        stale = os.path.exists(f) and time.time() - os.path.getmtime(f) > max_age_h * 3600
        if not os.path.exists(f) or stale:
            try:
                r = data._get(f"{data.MP}/careers/gameByGame/regular/skaters/{pid}.csv")
            except Exception as e:  # one bad file shouldn't sink the run
                print(f"  skater {pid}: {e}", flush=True)
                r = None
            if r is None:
                missing += 1
                continue
            with open(f, "w") as fh:
                fh.write(r.text)
            time.sleep(0.4)  # MoneyPuck rate-limits bursts
        try:
            g = pd.read_csv(f, usecols=lambda c: c in SK_COLS)
        except (pd.errors.EmptyDataError, ValueError):
            missing += 1
            continue
        frames.append(g[(g["season"] == season) & g["situation"].isin(["all", "5on5", "5on4"])])
        if i % 100 == 0:
            print(f"  skaters {i}/{len(ids)}", flush=True)
    print(f"skater files missing or unreadable: {missing}", flush=True)
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=SK_COLS)
    if "I_F_points" not in df.columns:
        df["I_F_points"] = df["I_F_goals"] + df["I_F_primaryAssists"] + df["I_F_secondaryAssists"]
    return df


def skaters_asof(sk_games, date_str):
    """Season-to-date skater table before date_str, shaped like MoneyPuck's skaters.csv."""
    prior = sk_games[sk_games["gameDate"] < asof.date_int(date_str)]
    if prior.empty:
        return asof.empty_skaters()
    out = prior.groupby(["playerId", "playerTeam", "situation"]).agg(
        name=("name", "last"), position=("position", "last"), games_played=("gameId", "nunique"),
        **{c: (c, "sum") for c in SK_SUM}).reset_index().rename(columns={"playerTeam": "team"})
    return out


# ----------------------------------------------------------------------------
# The run
# ----------------------------------------------------------------------------
def team_actual(tg_idx, gid, team, sit, col):
    try:
        return float(tg_idx.loc[(gid, team, sit), col])
    except KeyError:
        return np.nan


def run(season, n_sims, min_gp, today):
    results = data.nhl_results(season, today)
    tg = data.team_games([season], refresh=True)
    gg = data.goalie_games([season], refresh=True)
    g_prev = asof.goalies_season(data.goalie_games([season - 1]))
    sg = skater_games(season)
    last = skater_games(season - 1)
    last = last.groupby(["playerId", "situation"])[SK_SUM].sum().reset_index() if len(last) else None
    print(f"{len(results)} finals, {tg['gameId'].nunique()} MoneyPuck team games, {len(sg)} skater rows", flush=True)
    tg_idx = tg.set_index(["gameId", "playerTeam", "situation"]).sort_index()
    sk_all = sg[sg["situation"] == "all"]
    played = results.groupby("date").apply(lambda d: set(d["away"]) | set(d["home"])).to_dict()

    games, players = [], []
    for date_str, day in results.groupby("date", sort=True):
        teams = asof.teams_asof(tg, date_str)
        if teams.empty:
            continue
        goalies = asof.goalies_asof(gg, date_str)
        skaters = skaters_asof(sg, date_str)
        if last is not None and len(skaters):
            skaters = add_prior_season(skaters, last)
        prev = (datetime.date.fromisoformat(date_str) - datetime.timedelta(days=1)).isoformat()
        b2b = played.get(prev, set())
        gp = teams[teams["situation"] == "all"].set_index("team")["games_played"]
        m = Model(teams, goalies, skaters, b2b, n_sims=n_sims, goalies_prev=g_prev)
        m_old = Model(teams, goalies, skaters, b2b, params=PRE_PR20, n_sims=n_sims)
        # naive per-game averages for the player baseline
        sk_pg = skaters[skaters["situation"] == "all"].set_index(["playerId", "team"])
        for _, res in day.iterrows():
            aa, ha, gid = res["away"], res["home"], int(res["id"])
            a_mp, h_mp = m.to_mp(aa), m.to_mp(ha)
            if a_mp not in gp.index or h_mp not in gp.index or min(gp[a_mp], gp[h_mp]) < min_gp:
                continue
            try:
                ag, hg = m.get_goalie(aa), m.get_goalie(ha)
                sim = m.simulate_game(aa, ha, ag, hg, seed=gid % 100000)
                old = m_old.simulate_game(aa, ha, m_old.get_goalie(aa), m_old.get_goalie(ha), seed=gid % 100000)
            except (ValueError, IndexError, KeyError, ZeroDivisionError):
                continue
            box = sk_all[sk_all["gameId"] == gid]
            proj_sog = {}
            for side, team, opp, mp, home, opp_g in (("a", aa, ha, a_mp, False, hg), ("h", ha, aa, h_mp, True, ag)):
                dressed = box[(box["playerTeam"] == mp) & (box["icetime"] > 0)]
                ids = [int(x) for x in dressed["playerId"]]
                proj_sog[side] = np.nan
                if not ids:
                    continue
                try:
                    pdf = m.project_skaters(team, opp, home, opp_g["adj60"], player_ids=ids)
                except (ValueError, KeyError, IndexError):
                    continue
                pdf = pdf[pdf["playerId"].isin(ids)]
                proj_sog[side] = float(pdf["sog"].sum()) if len(pdf) else np.nan
                act = dressed.set_index("playerId")
                for p in pdf.itertuples():
                    a = act.loc[p.playerId]
                    nv = sk_pg.loc[(p.playerId, mp)] if (p.playerId, mp) in sk_pg.index else None
                    ngp = max(int(nv["games_played"]), 1) if nv is not None else 1
                    players.append({
                        "date": date_str, "id": gid, "team": team, "opp": opp, "playerId": int(p.playerId),
                        "name": p.name, "pos": p.pos, "gp": p.gp,
                        "proj_toi": p.toi, "proj_sog": p.sog, "proj_xg": p.xg, "proj_pts": p.pts,
                        "atg_p": p.atg / 100, "pt_p": p.pt_p / 100,
                        "o15_p": line_probs(p.sog, 1.5)[0], "o25_p": line_probs(p.sog, 2.5)[0],
                        "naive_sog": (nv["I_F_shotsOnGoal"] / ngp) if nv is not None else np.nan,
                        "naive_g": (nv["I_F_goals"] / ngp) if nv is not None else np.nan,
                        "naive_pts": ((nv["I_F_goals"] + nv["I_F_primaryAssists"] + nv["I_F_secondaryAssists"]) / ngp)
                        if nv is not None else np.nan,
                        "toi": float(a["icetime"]) / 60, "sog": int(a["I_F_shotsOnGoal"]), "g": int(a["I_F_goals"]),
                        "pts": int(a["I_F_points"]),
                    })
            ta = lambda team, sit, col: team_actual(tg_idx, gid, team, sit, col)  # noqa: E731
            pmf = np.asarray(sim["tot_pmf"], float)
            tot = int(res["a_goals"] + res["h_goals"])
            games.append({
                "date": date_str, "id": gid, "away": aa, "home": ha, "a_b2b": sim["a_b2b"], "h_b2b": sim["h_b2b"],
                "last": res["last"],
                "a_goals": int(res["a_goals"]), "h_goals": int(res["h_goals"]), "total": tot,
                "proj_a": sim["proj_a"], "proj_h": sim["proj_h"], "proj_tot": sim["proj_tot"],
                "proj_tot_old": old["proj_tot"], "h_win": sim["h_win"], "h_win_old": old["h_win"],
                "o55": float(pmf[6:].sum()), "o65": float(pmf[7:].sum()),
                "o55_old": float(np.asarray(old["tot_pmf"])[6:].sum()),
                "o65_old": float(np.asarray(old["tot_pmf"])[7:].sum()),
                "shutout_p": sim["shutout"], "shutout_p_old": old["shutout"],
                "p_tot_actual": float(pmf[tot]) if tot < len(pmf) else 0.0,
                "p_tot_actual_old": float(old["tot_pmf"][tot]) if tot < len(old["tot_pmf"]) else 0.0,
                "proj_a_5v5xg": sim["a_5v5"], "proj_h_5v5xg": sim["h_5v5"],
                "a_5v5xg": ta(a_mp, "5on5", "xGoalsFor"), "h_5v5xg": ta(h_mp, "5on5", "xGoalsFor"),
                "proj_a_ppxg": sim["a_pp"], "proj_h_ppxg": sim["h_pp"],
                "a_ppxg": ta(a_mp, "5on4", "xGoalsFor"), "h_ppxg": ta(h_mp, "5on4", "xGoalsFor"),
                "proj_a_ppmin": sim["app_m"], "proj_h_ppmin": sim["hpp_m"],
                "a_ppmin": ta(a_mp, "5on4", "iceTime") / 60, "h_ppmin": ta(h_mp, "5on4", "iceTime") / 60,
                "a_xg_all": ta(a_mp, "all", "xGoalsFor"), "h_xg_all": ta(h_mp, "all", "xGoalsFor"),
                "proj_a_sog": proj_sog["a"], "proj_h_sog": proj_sog["h"],
                "a_sog": float(box[box["playerTeam"] == a_mp]["I_F_shotsOnGoal"].sum()) if len(box) else np.nan,
                "h_sog": float(box[box["playerTeam"] == h_mp]["I_F_shotsOnGoal"].sum()) if len(box) else np.nan,
                "proj_p1": sim["p1_tot"], "p1": (res["p1_a"] + res["p1_h"]) if not pd.isna(res.get("p1_a")) else np.nan,
            })
        print(f"{date_str}: {len(games)} games, {len(players)} player-games", flush=True)
    return pd.DataFrame(games), pd.DataFrame(players)


# ----------------------------------------------------------------------------
# Report
# ----------------------------------------------------------------------------
def _corr(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = ~(np.isnan(x) | np.isnan(y))
    return float(np.corrcoef(x[ok], y[ok])[0, 1]) if ok.sum() > 2 else np.nan


def stat_row(label, proj, actual, baseline=None):
    proj, actual = np.asarray(proj, float), np.asarray(actual, float)
    ok = ~(np.isnan(proj) | np.isnan(actual))
    p, a = proj[ok], actual[ok]
    row = {"stat": label, "n": int(ok.sum()), "projected avg": p.mean(), "actual avg": a.mean(),
           "bias": p.mean() - a.mean(), "MAE": np.abs(p - a).mean(), "corr": _corr(p, a)}
    if baseline is not None:
        b = np.asarray(baseline, float)[ok]
        okb = ~np.isnan(b)
        row["baseline MAE"] = np.abs(b[okb] - a[okb]).mean() if okb.any() else np.nan
        row["model MAE (same rows)"] = np.abs(p[okb] - a[okb]).mean() if okb.any() else np.nan
    return row


def game_flow_table(g):
    team = lambda c: np.concatenate([g[f"a_{c}"].values, g[f"h_{c}"].values])  # noqa: E731
    pteam = lambda c: np.concatenate([g[f"proj_a_{c}"].values, g[f"proj_h_{c}"].values])  # noqa: E731
    rows = [
        stat_row("Team goals", np.concatenate([g["proj_a"], g["proj_h"]]), np.concatenate([g["a_goals"], g["h_goals"]])),
        stat_row("Game total", g["proj_tot"], g["total"]),
        stat_row("Game total (pre-PR 20 params)", g["proj_tot_old"], g["total"]),
        stat_row("Team 5v5 xG", pteam("5v5xg"), team("5v5xg")),
        stat_row("Team PP xG", pteam("ppxg"), team("ppxg")),
        stat_row("Team PP minutes", pteam("ppmin"), team("ppmin")),
        stat_row("Team shots on goal", pteam("sog"), team("sog")),
        stat_row("1st-period goals", g["proj_p1"], g["p1"]),
    ]
    return pd.DataFrame(rows)


def outcome_table(g):
    hw = (g["h_goals"] > g["a_goals"]).astype(float)
    fav_right = ((g["h_win"] >= 0.5) == (hw == 1)).mean()
    out = [
        {"check": "Winner picked right (model favorite)", "model": fav_right, "actual / baseline": float(hw.mean()),
         "note": "baseline = always pick home"},
        {"check": "Win Brier (lower better)", "model": metrics.brier_vec(g["h_win"], hw).mean(),
         "actual / baseline": metrics.brier_vec(np.full(len(g), hw.mean()), hw).mean(), "note": "baseline = home win rate"},
        {"check": "Over 5.5 chance vs actual", "model": g["o55"].mean(), "actual / baseline": float((g["total"] > 5.5).mean()), "note": ""},
        {"check": "Over 6.5 chance vs actual", "model": g["o65"].mean(), "actual / baseline": float((g["total"] > 6.5).mean()), "note": ""},
        {"check": "Over 5.5 (pre-PR 20)", "model": g["o55_old"].mean(), "actual / baseline": float((g["total"] > 5.5).mean()), "note": ""},
        {"check": "Shutout chance vs actual", "model": g["shutout_p"].mean(),
         "actual / baseline": float(((g["a_goals"] == 0) | (g["h_goals"] == 0)).mean()), "note": ""},
        {"check": "Shutout (pre-PR 20)", "model": g["shutout_p_old"].mean(),
         "actual / baseline": float(((g["a_goals"] == 0) | (g["h_goals"] == 0)).mean()), "note": ""},
        {"check": "Exact-total log loss, live vs pre-PR 20", "model": metrics.cat_log_loss_vec(g["p_tot_actual"]).mean(),
         "actual / baseline": metrics.cat_log_loss_vec(g["p_tot_actual_old"]).mean(), "note": "right column = pre-PR 20"},
        {"check": "Games that went to OT/SO", "model": np.nan, "actual / baseline": float((g["last"] != "REG").mean()), "note": ""},
    ]
    return pd.DataFrame(out)


def player_table(p):
    rows = [
        stat_row("Shots on goal", p["proj_sog"], p["sog"], p["naive_sog"]),
        stat_row("Goals (xG)", p["proj_xg"], p["g"], p["naive_g"]),
        stat_row("Points", p["proj_pts"], p["pts"], p["naive_pts"]),
        stat_row("Time on ice (min)", p["proj_toi"], p["toi"]),
    ]
    return pd.DataFrame(rows)


def player_calibration(p):
    out = []
    for label, col, hit in (("Anytime goal", "atg_p", p["g"] >= 1), ("1+ point", "pt_p", p["pts"] >= 1),
                            ("Over 1.5 SOG", "o15_p", p["sog"] >= 2), ("Over 2.5 SOG", "o25_p", p["sog"] >= 3)):
        edges = [0, .1, .2, .3, .4, .5, .6, .7, .8, 1.01]
        t = metrics.calibration_table(p[col], hit, edges)
        t.insert(0, "market", label)
        out.append(t)
    return pd.concat(out, ignore_index=True)


def by_position(p):
    rows = []
    for pos, d in p.groupby(p["pos"].map(lambda x: "D" if x == "D" else "F")):
        for label, pc, ac in (("SOG", "proj_sog", "sog"), ("Goals", "proj_xg", "g"), ("Points", "proj_pts", "pts")):
            r = stat_row(label, d[pc], d[ac])
            r["stat"] = f"{pos} {label}"
            rows.append(r)
    return pd.DataFrame(rows)


def by_date(g, p):
    rows = []
    for d, gd in g.groupby("date"):
        pd_ = p[p["date"] == d]
        rows.append({"date": d, "games": len(gd), "proj total avg": gd["proj_tot"].mean(), "actual total avg": gd["total"].mean(),
                     "winner right": ((gd["h_win"] >= 0.5) == (gd["h_goals"] > gd["a_goals"])).mean(),
                     "proj SOG/player": pd_["proj_sog"].mean() if len(pd_) else np.nan,
                     "actual SOG/player": pd_["sog"].mean() if len(pd_) else np.nan,
                     "proj goals/player": pd_["proj_xg"].mean() if len(pd_) else np.nan,
                     "actual goals/player": pd_["g"].mean() if len(pd_) else np.nan})
    return pd.DataFrame(rows)


def biggest_misses(g, n=8):
    g = g.assign(miss=g["total"] - g["proj_tot"])
    return g.reindex(g["miss"].abs().sort_values(ascending=False).index).head(n)[
        ["date", "away", "home", "a_goals", "h_goals", "proj_a", "proj_h", "proj_tot", "a_5v5xg", "h_5v5xg", "miss"]]


def md(df, nd=2):
    if df is None or df.empty:
        return "_no rows_\n"
    cols = list(df.columns)
    out = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, (float, np.floating)):
                cells.append("" if np.isnan(v) else (f"{v:.0%}" if c in ("winner right",) else f"{v:.{nd}f}"))
            else:
                cells.append(str(v))
        out += "| " + " | ".join(cells) + " |\n"
    return out


def write_report(g, p, since, out, n_sims, min_gp):
    os.makedirs(out, exist_ok=True)
    g.to_csv(os.path.join(out, "games.csv"), index=False)
    p.to_csv(os.path.join(out, "players.csv"), index=False)
    windows = [("Season to date", g, p), (f"Recent ({since} on)", g[g["date"] >= since], p[p["date"] >= since])]
    txt = ["# Model accuracy vs actual stats", "",
           f"Run {datetime.date.today()} · {n_sims:,} sims per game · games where both teams had {min_gp}+ prior games · "
           f"{len(g)} games, {len(p)} player-games. Every projection uses only data from before that day "
           "(assumed #1 goalies, the skaters who actually dressed). No betting lines.", "",
           "**bias** = projected avg minus actual avg (negative = model too low). **corr** = correlation, game by game. "
           "**baseline MAE** = error of the player's own season-to-date per-game average.", ""]
    for name, gw, pw in windows:
        txt += [f"## {name}", "", "### Game flow", "", md(game_flow_table(gw)), "", "### Outcomes", "",
                md(outcome_table(gw), 3), "", "### Player stats", "", md(player_table(pw), 3), "",
                "### Player stats by position", "", md(by_position(pw), 3), ""]
        game_flow_table(gw).to_csv(os.path.join(out, f"game_flow_{'season' if gw is g else 'recent'}.csv"), index=False)
        player_table(pw).to_csv(os.path.join(out, f"player_stats_{'season' if gw is g else 'recent'}.csv"), index=False)
    pc = player_calibration(p)
    pc.to_csv(os.path.join(out, "player_calibration.csv"), index=False)
    bd = by_date(g[g["date"] >= since], p[p["date"] >= since])
    bd.to_csv(os.path.join(out, "by_date_recent.csv"), index=False)
    txt += ["## Player prop calibration, season to date", "", md(pc, 3), "",
            "## Recent nights", "", md(bd, 2), "",
            "## Biggest total misses, recent", "", md(biggest_misses(g[g["date"] >= since]), 2), ""]
    with open(os.path.join(out, "README.md"), "w") as fh:
        fh.write("\n".join(txt))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--since", default=None, help="start of the recent window (default: 7 days ago)")
    ap.add_argument("--n-sims", type=int, default=10_000)
    ap.add_argument("--min-gp", type=int, default=5)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--export", action="store_true",
                    help="also write the per-game pregame inputs (props_data.py)")
    a = ap.parse_args(argv)
    if a.export:
        from backtests import props_data
        props_data.main([])
    today = datetime.date.today()
    since = a.since or (today - datetime.timedelta(days=7)).isoformat()
    g, p = run(a.season, a.n_sims, a.min_gp, today)
    write_report(g, p, since, a.out, a.n_sims, a.min_gp)
    print(open(os.path.join(a.out, "README.md")).read())


if __name__ == "__main__":
    main()
