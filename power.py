"""Power rankings: every team rated per game from the game model, blended with recent form.

Pure Python (no Streamlit) so tests can run it. app.py renders the Power tab from these rows.
"""
from model_core import MP_MAP, win_prob

FORM_WEIGHT = 0.0    # share of the power rating from actual goal diff over the last FORM_GAMES. Was 0.25 (PR 22);
                     # Dec 16 season check (406 games): every bit of last-10 weight made picks and log loss worse.
FORM_GAMES = 10
MP_TO_NHL = {v: k for k, v in MP_MAP.items()}


def team_form(finals, n=FORM_GAMES):
    """Season record (W-L-OTL) and last-n games (record, goals for/against) per NHL abbreviation."""
    by_team = {}
    for g in sorted(finals, key=lambda x: (x["date"], x["id"])):
        extra = g["last"] in ("OT", "SO")
        for me, opp, gf, ga in ((g["away"], g["home"], g["a_goals"], g["h_goals"]),
                                (g["home"], g["away"], g["h_goals"], g["a_goals"])):
            res = "W" if gf > ga else ("OTL" if extra else "L")
            by_team.setdefault(me, []).append({"date": g["date"], "opp": opp, "gf": gf, "ga": ga, "res": res,
                                               "away": g["away"], "home": g["home"], "last": g["last"]})
    out = {}
    for t, gl in by_team.items():
        last = gl[-n:]

        def rec(xs):
            return (sum(x["res"] == "W" for x in xs), sum(x["res"] == "L" for x in xs), sum(x["res"] == "OTL" for x in xs))
        w, l, o = rec(gl)
        out[t] = {"gp": len(gl), "rec": (w, l, o), "pts": 2 * w + o, "games": gl,
                  "l10": rec(last), "l10_n": len(last), "l10_gd": sum(x["gf"] - x["ga"] for x in last) / max(len(last), 1)}
    return out


def fmt_rec(r):
    return f"{r[0]}-{r[1]}-{r[2]}"


def power_rankings(m, form, form_weight=FORM_WEIGHT):
    """Every MoneyPuck team rated per game at neutral ice vs an average opponent, blended with recent form."""
    rows = []
    for mp_abbr in sorted(m.teams_df["team"].unique()):
        abbr = MP_TO_NHL.get(mp_abbr, mp_abbr)
        try:
            r = m.team_rating(abbr)
        except Exception:  # noqa: BLE001
            continue
        f = form.get(abbr)
        model_gd = r["gd"]
        if f and f["l10_n"]:
            w = form_weight * f["l10_n"] / FORM_GAMES
            power = (1 - w) * model_gd + w * f["l10_gd"]
        else:
            power = model_gd
        shift = (power - model_gd) / 2.0   # form moves goals for and against by half each
        gf, ga = max(r["gf"] + shift, 0.5), max(r["ga"] - shift, 0.5)
        rows.append({**r, "power": power, "win_avg": win_prob(gf, ga), "form": f,
                     "hot": (f["l10_gd"] - model_gd) if f and f["l10_n"] >= 5 else 0.0})
    rows.sort(key=lambda x: x["power"], reverse=True)
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows
