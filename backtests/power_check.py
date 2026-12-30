"""How the Power tab's rankings did on a night's games, rebuilt as of that morning.

Rankings come from power.power_rankings (same code as the Power tab) on MoneyPuck team and goalie
tables rebuilt from game-by-game rows before the date, plus last-10 form from NHL finals before the
date. Head to head = neutral Model.simulate_game with the real home team and each team's #1 goalie,
as the Power tab does. Also scores every game of the season the same way for context.

Run: python -m backtests.power_check --date 2026-12-15
"""
import argparse
import datetime
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backtests import asof, data  # noqa: E402
from model_core import Model  # noqa: E402
from power import power_rankings, team_form  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "power_check")


def night(tg, gg, finals_df, date_str, n_sims, played=None, gp_prev=None):
    teams = asof.teams_asof(tg, date_str)
    if teams.empty:
        return [], []
    goalies = asof.goalies_asof(gg, date_str)
    m = Model(teams, goalies, asof.empty_skaters(), set(), n_sims=n_sims, goalies_prev=gp_prev)
    prior = finals_df[finals_df["date"] < date_str].to_dict("records")
    ranks = power_rankings(m, team_form(prior))
    by = {r["team"]: r for r in ranks}
    prev = (datetime.date.fromisoformat(date_str) - datetime.timedelta(days=1)).isoformat()
    b2b = (played or {}).get(prev, set())
    mb = Model(teams, goalies, asof.empty_skaters(), b2b, n_sims=n_sims, goalies_prev=gp_prev)
    rows = []
    for g in finals_df[finals_df["date"] == date_str].itertuples():
        a, h = g.away, g.home
        if a not in by or h not in by:
            continue
        try:
            sim = m.simulate_game(a, h, by[a]["goalie"], by[h]["goalie"], seed=int(g.id) % 100000)
        except (ValueError, IndexError, KeyError, ZeroDivisionError):
            continue
        try:
            full = mb.simulate_game(a, h, mb.get_goalie(a), mb.get_goalie(h), seed=int(g.id) % 100000)
        except (ValueError, IndexError, KeyError, ZeroDivisionError):
            full = sim
        fa, fh = by[a]["form"] or {}, by[h]["form"] or {}
        winner = a if g.a_goals > g.h_goals else h
        fav_rank = a if by[a]["rank"] < by[h]["rank"] else h
        fav_h2h = a if sim["a_win"] >= sim["h_win"] else h
        rows.append({"date": date_str, "away": a, "home": h, "a_rank": by[a]["rank"], "h_rank": by[h]["rank"],
                     "a_pow": by[a]["power"], "h_pow": by[h]["power"], "a_win": sim["a_win"], "h_win": sim["h_win"],
                     "score": f"{a} {g.a_goals}-{g.h_goals} {h}" + ("" if g.last == "REG" else f" ({g.last})"),
                     "winner": winner, "rank_ok": fav_rank == winner, "h2h_ok": fav_h2h == winner,
                     "fav_p": max(sim["a_win"], sim["h_win"]),
                     "p_winner": sim["a_win"] if winner == a else sim["h_win"],
                     "a_gd": by[a]["gd"], "h_gd": by[h]["gd"], "a_l10": fa.get("l10_gd", 0.0), "h_l10": fh.get("l10_gd", 0.0),
                     "a_l10n": fa.get("l10_n", 0), "h_l10n": fh.get("l10_n", 0), "a_gp": fa.get("gp", 0), "h_gp": fh.get("gp", 0),
                     "a_pts": fa.get("pts", 0), "h_pts": fh.get("pts", 0),
                     "a_b2b": a in b2b, "h_b2b": h in b2b, "full_a_win": full["a_win"], "full_h_win": full["h_win"],
                     "a_goals": g.a_goals, "h_goals": g.h_goals, "last": g.last,
                     "rank_gap": abs(by[a]["rank"] - by[h]["rank"])})
    return rows, ranks


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=(datetime.date.today() - datetime.timedelta(days=1)).isoformat())
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--n-sims", type=int, default=10_000)
    a = ap.parse_args(argv)
    today = datetime.date.fromisoformat(a.date) + datetime.timedelta(days=1)
    finals = data.nhl_results(a.season, today)
    tg = data.team_games([a.season], refresh=True)
    gg = data.goalie_games([a.season], refresh=True)
    gp_prev = asof.goalies_season(data.goalie_games([a.season - 1]))
    print(f"{len(finals)} finals through {a.date}; MoneyPuck last team game {tg['gameDate'].max()}", flush=True)

    played = finals.groupby("date").apply(lambda d: set(d["away"]) | set(d["home"])).to_dict()
    rows, ranks = night(tg, gg, finals, a.date, a.n_sims, played, gp_prev)
    season = []
    for d in sorted(finals["date"].unique()):
        if d >= "2026-10-20" and d <= a.date:  # skip the first ~2 weeks (tiny samples)
            season += night(tg, gg, finals, d, 2000, played, gp_prev)[0]

    L = [f"# Power rankings vs results, {a.date}", "",
         f"Rankings rebuilt as of the morning of {a.date} (MoneyPuck game-by-game before that date, last-10 form from NHL finals). "
         f"MoneyPuck data through {tg['gameDate'].max()}.", ""]
    n = len(rows)
    if n:
        L += [f"**Higher-ranked team won {sum(r['rank_ok'] for r in rows)} of {n}.** "
              f"H2H favorite won {sum(r['h2h_ok'] for r in rows)} of {n}. "
              f"Avg H2H win% of the favorite {np.mean([r['fav_p'] for r in rows]):.0%}; "
              f"Brier {np.mean([(r['a_win'] - (r['winner'] == r['away'])) ** 2 for r in rows]):.3f} (coin flip 0.250).", "",
              "| Game (away @ home) | Ranks | H2H win% (away/home) | Final | Rank fav | H2H fav |", "|---|---|---|---|---|---|"]
        for r in rows:
            L.append(f"| {r['away']} @ {r['home']} | #{r['a_rank']} / #{r['h_rank']} | {r['a_win']:.0%} / {r['h_win']:.0%} | "
                     f"{r['score']} | {'✅' if r['rank_ok'] else '❌'} | {'✅' if r['h2h_ok'] else '❌'} |")
    else:
        L.append("No finals found for that date.")
    if season:
        s = season
        big = [r for r in s if r["rank_gap"] >= 10]
        L += ["", f"## Season to date (Oct 20 – {a.date}, {len(s)} games, same method each morning, 2,000 sims)", "",
              f"- Higher-ranked team won {np.mean([r['rank_ok'] for r in s]):.1%}",
              f"- H2H favorite won {np.mean([r['h2h_ok'] for r in s]):.1%}; "
              f"Brier {np.mean([(r['a_win'] - (r['winner'] == r['away'])) ** 2 for r in s]):.3f}",
              f"- Rank gap 10+: higher-ranked won {np.mean([r['rank_ok'] for r in big]):.1%} of {len(big)}" if big else "",
              f"- Home teams won {np.mean([r['winner'] == r['home'] for r in s]):.1%}"]
        for lo, hi in ((0.5, 0.55), (0.55, 0.6), (0.6, 0.65), (0.65, 1.01)):
            b = [r for r in s if lo <= r["fav_p"] < hi]
            if b:
                L.append(f"- H2H fav {lo:.0%}–{min(hi, 1):.0%}: predicted {np.mean([r['fav_p'] for r in b]):.1%}, "
                         f"won {np.mean([r['h2h_ok'] for r in b]):.1%} ({len(b)} games)")
    L += ["", f"## Rankings the morning of {a.date}", "", "| # | Team | Power | Model GD | L10 GD |", "|---|---|---|---|---|"]
    for r in ranks:
        f = r["form"]
        L.append(f"| {r['rank']} | {r['team']} | {r['power']:+.2f} | {r['gd']:+.2f} | "
                 f"{(f['l10_gd'] if f else 0):+.1f} |")
    os.makedirs(OUT, exist_ok=True)
    import pandas as pd
    pd.DataFrame(season).to_csv(os.path.join(OUT, "season_games.csv"), index=False)
    with open(os.path.join(OUT, "README.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
