"""Would knowing tonight's power-play units improve player shots and points? Offline, about a minute.

    python -m backtests.pp_unit_test path/to/props_players.csv.gz

Old pregame lineup pages aren't archived, so the units are rebuilt from ice time (a team's five highest 5-on-4 minutes):
  * last game   the units from the team's previous game: known before puck drop, and what lineup sites show by default
  * tonight     the units actually used that night: a ceiling that perfect lineup news could reach, not a real test
A player's power-play minutes move from his season average toward his unit's usual minutes by a weight chosen on
the earlier seasons; shots and points move by the extra minutes times his own regressed power-play rates.
"""
import sys

import numpy as np
import pandas as pd


def main(path):
    d = pd.read_csv(path)
    d["D"] = d["position"] == "D"
    d = d.sort_values(["gameDate", "gameId"])
    d["rank"] = d.groupby(["gameId", "playerTeam"])["pp_toi"].rank(ascending=False, method="first")
    d["unit"] = np.where((d["pp_toi"] > 0) & (d["rank"] <= 5), 1, np.where((d["pp_toi"] > 0) & (d["rank"] <= 10), 2, 0))
    d["team_pp"] = d.groupby(["gameId", "playerTeam"])["pp_toi"].transform("sum") / 5
    # the team's previous game: a player who sat out keeps his own last unit
    d["unit_last"] = d.groupby(["playerId", "season"])["unit"].shift(1)
    # usual share of the team's PP minutes by unit, from the tuning seasons
    last = d["season"].max()
    tune = d["season"] < last
    share = d[tune & (d["team_pp"] > 1)].assign(s=lambda x: x.pp_toi / x.team_pp).groupby("unit")["s"].mean()
    team = d.drop_duplicates(["gameId", "playerTeam"]).sort_values("gameDate")
    team["tpp"] = team.groupby(["season", "playerTeam"])["team_pp"].transform(lambda s: s.shift(1).expanding().mean())
    d = d.merge(team[["gameId", "playerTeam", "tpp"]], on=["gameId", "playerTeam"])
    d["ok"] = (d["gp"] >= 10) & d["unit_last"].notna() & d["tpp"].notna()
    tune = d["season"] < last
    gp = d["gp"].clip(lower=1)
    d["pp_avg"] = d["s_pp_toi"] / gp
    d["pts"] = d["all_g"] + d["all_a1"] + d["all_a2"]
    for c, col in (("sog", ["sog"]), ("pts", ["g", "a1", "a2"])):
        ev = sum(d[f"s_all_{x}"] for x in col)
        pp = sum(d[f"s_pp_{x}"] for x in col)
        pos = d[tune].groupby("D").apply(lambda x: sum(x[f"pp_{y}"].sum() for y in col) / x["pp_toi"].sum(), include_groups=False)
        prior = d["D"].map(pos)
        d[f"rate_{c}"] = (pp + prior * 60) / (d["s_pp_toi"] + 60)            # per PP minute, 60-minute prior
        lg = d[tune].groupby("D")[["all_sog" if c == "sog" else "pts"]].mean().iloc[:, 0]
        d[f"base_{c}"] = (ev + d["D"].map(lg) * 5) / (gp + 5)
    print("share of PP minutes by unit:", share.round(2).to_dict(), "| last game's unit = tonight's:",
          round((d.unit == d.unit_last)[d.ok].mean(), 3), "| PP1 last game, still PP1:", round((d.unit == 1)[d.ok & (d.unit_last == 1)].mean(), 3))
    act = {"sog": d["all_sog"].astype(int).values, "pts": d["pts"].astype(int).values}

    def proj(c, unit, w):
        exp = d["tpp"] * d[unit].map(share)
        return (d[f"base_{c}"] + w * (exp - d["pp_avg"]) * d[f"rate_{c}"]).clip(lower=0.03).values

    def hit(lam, c, line):
        k = act[c] > line
        p = 1 - sum(np.exp(-lam) * lam ** i / [1, 1, 2, 6][i] for i in range(int(line) + 1))
        p = np.clip(p, 0.01, 0.99)
        return -np.log(np.where(k, p, 1 - p))
    moved = (d["unit_last"] != d.groupby(["playerId", "season"])["unit"].shift(2)) & d.ok
    for unit in ("unit_last", "unit"):
        for c, line in (("sog", 1.5), ("sog", 2.5), ("pts", 0.5)):
            ws = np.arange(0, 1.51, 0.25)
            t = (tune & d.ok).values
            base = hit(proj(c, unit, 0.0), c, line)
            tab = [hit(proj(c, unit, w), c, line)[t].mean() for w in ws]
            w = ws[int(np.argmin(tab))]
            new = hit(proj(c, unit, w), c, line)
            out = f"{unit:9s} {c} over {line}: weight {w:.2f} (tuning {min(tab) - tab[0]:+.5f})"
            for n, m in (("this season", (~tune & d.ok).values), ("  just changed unit", (~tune & moved).values)):
                x = (new - base)[m]
                out += f" | {n}: {x.mean():+.5f} ±{x.std() / np.sqrt(m.sum()):.5f} of {base[m].mean():.4f}, n {m.sum()}"
            print(out)
    for u in ("unit_last", "unit"):
        e = d["tpp"] * d[u].map(share)
        m = d.ok & ~tune
        print(u, "PP minutes MAE: season avg", round((d.pp_avg - d.pp_toi).abs()[m].mean(), 3), "unit", round((e - d.pp_toi).abs()[m].mean(), 3),
              "half/half", round(((e + d.pp_avg) / 2 - d.pp_toi).abs()[m].mean(), 3))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
