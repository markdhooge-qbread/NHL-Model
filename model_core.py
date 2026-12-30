"""Model core: team lambdas, the Gamma-Poisson game sim, skater projections and price helpers.

Pure Python (no Streamlit), so app.py and the backtest in backtests/ run the same code.
Every tunable number lives in DEFAULT_PARAMS. app.py uses the defaults; the backtest passes
variants to test one parameter at a time. Changing a default changes the live site.
"""
import math
import re
import unicodedata

import numpy as np
import pandas as pd

N_SIMS = 10_000
MP_MAP = {"LAK": "L.A", "NJD": "N.J", "SJS": "S.J", "TBL": "T.B"}

DEFAULT_PARAMS = {
    "gamma_shape": 1e6,       # Gamma-Poisson dispersion of regulation goals; 1e5+ = plain Poisson. 18 until Nov 27 2026,
                              # 30 until Dec 1 2026 (totals check: Poisson + other goals x1.5 fixed the Under lean)
    "b2b_off": 0.94,          # 6% offensive drag for a team on a back-to-back
    "b2b_def": 1.04,          # 4% defensive fatigue penalty (opponent of a B2B team gains)
    "home_ice": 0.035,        # home 5v5 rate x (1 + this), away x (1 - this): 1.035 / 0.965
    "other_a": 0.36,          # away goals not in 5v5 or 5v4 xG (4v4, 3v3, empty net, 5v3 ...). 0.16, then 0.24 (Nov 27)
    "other_h": 0.405,         # same for the home team. 0.18, then 0.27 (Nov 27)
    "lam_floor": 0.8,         # minimum team lambda
    "ot_xg_weight": 0.60,     # OT/SO: away win chance = weight x away 5v5 xG share + base
    "ot_base": 0.20,
    "starter_prior": 60.0,    # goalie GSAx/60 regresses to 0 over this many hours of ice time (15 until Dec 2026)
    "backup_prior": 60.0,     # the same for a goalie who isn't the #1 (20 until Dec 2026)
    "backup_mean": 0.0,       # what a non-#1 goalie regresses toward (-0.18 until Dec 2026) ...
    "backup_drag": 0.0,       # ... and extra drag on him (-0.10 until Dec 2026). Goalie test: both made totals worse
    "prev_season": 1.0,       # weight of last season's ice time and GSAx in the rating (0 until Dec 2026)
    "p1_share": 0.30,         # share of regulation goals scored in the 1st period
    "f10_share": 0.48,        # share of 1st-period goals scored in its first 10 minutes
    "pts_prior_games": 5.0,   # projected points regress toward the league F / D points per game as if the player
                              # had this many extra average games (Dec 18 2026: low projections were overconfident)
}
GAMMA_SHAPE = DEFAULT_PARAMS["gamma_shape"]
B2B_OFF = DEFAULT_PARAMS["b2b_off"]
B2B_DEF = DEFAULT_PARAMS["b2b_def"]
P1_SHARE = DEFAULT_PARAMS["p1_share"]
F10_SHARE = DEFAULT_PARAMS["f10_share"]


def poisson_cdf(k, lam):
    """P(X <= k) for X ~ Poisson(lam)."""
    if k < 0:
        return 0.0
    term = total = math.exp(-lam)
    for i in range(1, int(k) + 1):
        term *= lam / i
        total += term
    return min(total, 1.0)


def line_probs(lam, line):
    """Over / under / push probabilities for a Poisson mean against a prop line."""
    if float(line).is_integer():
        k = int(line)
        under = poisson_cdf(k - 1, lam)
        push = poisson_cdf(k, lam) - under
        return 1.0 - under - push, under, push
    under = poisson_cdf(math.floor(line), lam)
    return 1.0 - under, under, 0.0


# Prop pick guards (Dec 18 2026). Jonathan Huberdeau had 1 game and 0 points in MoneyPuck's data, so his
# projected points were ~0 and the model gave U 0.5 Pts a 100% chance; that made him the Dec 17 top pick.
PROP_MIN_GP = 5        # a skater needs this many games this season before his props can be a value pick
PROP_P_CAP = 0.92      # no player prop side is rated above this chance


def prop_pick_probs(lam, line, gp):
    """Over / under / push for a value pick on a player prop, or None when the sample is too small.
    Each side is capped at PROP_P_CAP so a near-zero projection can't produce a near-certain side."""
    if gp is None or gp != gp or int(gp) < PROP_MIN_GP:
        return None
    over, under, push = line_probs(lam, line)
    return min(over, PROP_P_CAP), min(under, PROP_P_CAP), push


def name_key(name):
    """'Jakub Dobeš' and 'Jakub Dobes' -> 'jakubdobes'."""
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", s.lower())


def american_to_prob(odds):
    if odds is None or odds == 0 or -100 < odds < 100:
        return None
    return (-odds) / (-odds + 100.0) if odds < 0 else 100.0 / (odds + 100.0)


def prob_to_american(p):
    if p <= 0 or p >= 1:
        return "—"
    return f"{-100.0 * p / (1 - p):+.0f}" if p >= 0.5 else f"+{100.0 * (1 - p) / p:.0f}"


def unique_names(skaters):
    """{playerId: name} with teammates who share a name told apart ('Elias Pettersson' twice on VAN).

    A plain name on a DraftKings line means the forward (DK lists the defenseman as 'Elias N. Pettersson'), so
    the forward keeps the name and the others get '(D)' or '(2)', which no line can match."""
    s = skaters.assign(_d=skaters["position"] == "D").sort_values(["_d", "icetime"], ascending=[True, False])
    out, seen = {}, {}
    for pid, name, pos in zip(s["playerId"], s["name"], s["position"]):
        k = seen[name] = seen.get(name, 0) + 1
        out[pid] = name if k == 1 else f"{name} (D)" if pos == "D" and k == 2 else f"{name} ({k})"
    return out


def implied_no_vig(mine, other):
    """Implied % for my side; removes the vig when both sides are known."""
    p_m = american_to_prob(mine) if mine is not None else None
    if p_m is None:
        return None
    p_o = american_to_prob(other) if other is not None else None
    return p_m / (p_m + p_o) if p_o else p_m


def implied_3way(prices, key):
    """Implied % for one outcome of a 3-way market; vig removed when all three prices are known."""
    probs = {k: american_to_prob(v) for k, v in (prices or {}).items() if v is not None}
    probs = {k: v for k, v in probs.items() if v}
    if key not in probs:
        return None
    return probs[key] / sum(probs.values()) if len(probs) >= 3 else probs[key]


def pmf_over_under(pmf, line):
    """Over / under / push probabilities from a goals PMF."""
    ks = np.arange(len(pmf))
    over = float(pmf[ks > line].sum())
    push = float(pmf[ks == line].sum()) if float(line).is_integer() else 0.0
    return over, max(1.0 - over - push, 0.0), push


def win_prob(lam_for, lam_against, ot_share=0.5, max_goals=15):
    """Chance to win (OT/SO included) for two independent Poisson goal counts; ties split by ot_share."""
    k = np.arange(max_goals + 1)
    logf = np.array([math.lgamma(i + 1) for i in k])
    pf = np.exp(k * math.log(lam_for) - lam_for - logf)
    pa = np.exp(k * math.log(lam_against) - lam_against - logf)
    joint = np.outer(pf, pa)
    win, tie = float(np.tril(joint, -1).sum()), float(np.trace(joint))
    return win + tie * ot_share


class Model:
    def __init__(self, teams_df, goalies_df, skaters_df, b2b_teams, params=None, n_sims=N_SIMS, goalies_prev=None):
        self.p = {**DEFAULT_PARAMS, **(params or {})}
        self.n_sims = n_sims
        self.teams_df = teams_df
        self.goalies_df = goalies_df
        self.goalies_prev = goalies_prev  # last season's goalies.csv; None = this season only
        self.skaters_df = skaters_df
        self.b2b = b2b_teams
        lg_5v5 = teams_df[teams_df["situation"] == "5on5"]
        lg_hrs = lg_5v5["iceTime"].sum() / 3600.0
        self.LG_XG5 = lg_5v5["xGoalsFor"].sum() / lg_hrs
        self.LG_CA60 = lg_5v5["shotAttemptsAgainst"].sum() / lg_hrs
        lg_pp = teams_df[teams_df["situation"] == "5on4"]
        self.LG_XGPP = lg_pp["xGoalsFor"].sum() / (lg_pp["iceTime"].sum() / 3600.0)

    def to_mp(self, abbr):
        return abbr if abbr in self.teams_df["team"].values else MP_MAP.get(abbr, abbr)

    # -- Teams --------------------------------------------------------------
    def get_team(self, abbr):
        t = self.teams_df[self.teams_df["team"] == self.to_mp(abbr)]
        if t.empty:
            raise ValueError(f"No MoneyPuck team data for {abbr}")
        s5, spp, spk, sall = [t[t["situation"] == s].iloc[0] for s in ("5on5", "5on4", "4on5", "all")]
        toi5, toipp, toipk, toiall = [max(x["iceTime"] / 3600.0, 0.05) for x in (s5, spp, spk, sall)]
        xgf_c = "scoreVenueAdjustedxGoalsFor" if "scoreVenueAdjustedxGoalsFor" in s5.index else "xGoalsFor"
        xga_c = "scoreVenueAdjustedxGoalsAgainst" if "scoreVenueAdjustedxGoalsAgainst" in s5.index else "xGoalsAgainst"
        hdcf, hdca = s5["highDangerShotsFor"] / toi5, s5["highDangerShotsAgainst"] / toi5
        return {
            "xgf60": s5[xgf_c] / toi5, "xga60": s5[xga_c] / toi5,
            "cf60": s5["shotAttemptsFor"] / toi5, "ca60": s5["shotAttemptsAgainst"] / toi5,
            "hdcf_pct": (hdcf / max(hdcf + hdca, 0.1)) * 100,
            "pp_xgf60": spp["xGoalsFor"] / toipp, "pk_xga60": spk["xGoalsAgainst"] / toipk,
            "drawn60": sall["penaltiesAgainst"] / toiall, "taken60": sall["penaltiesFor"] / toiall,
        }

    # -- Goalies ------------------------------------------------------------
    def team_goalies(self, abbr):
        g = self.goalies_df
        return g[(g["situation"] == "all") & (g["team"] == self.to_mp(abbr))].sort_values("games_played", ascending=False)

    def _goalie_totals(self, df, row):
        """(hours, GSAx) in a goalies table for one goalie, all teams together."""
        if df is None or df.empty:
            return 0.0, 0.0
        key = "playerId" if "playerId" in df.columns and row.get("playerId") is not None else "name"
        d = df[(df["situation"] == "all") & (df[key] == row[key])]
        return float(d["icetime"].sum()) / 3600.0, float((d["xGoals"] - d["goals"]).sum())

    def _find_goalie(self, team_g, name=None, pid=None):
        """A goalie's row: his team's table first, then the whole league (just traded), then last season's."""
        for df in (team_g, self.goalies_df, self.goalies_prev):
            if df is None or df.empty:
                continue
            d = df[df["situation"] == "all"]
            if pid is not None:
                hit = d[d["playerId"] == pid] if "playerId" in d.columns else d.iloc[:0]
            else:
                hit = d[d["name"].map(name_key) == name_key(name)]
            if not hit.empty:
                return hit.iloc[0].to_dict()
        return None

    def get_goalie(self, abbr, goalie_name=None, goalie_id=None, published=None, not_goalie_id=None):
        """Tonight's goalie and his rating: goals saved above expected per 60, this season plus last season,
        regressed toward 0 (see DEFAULT_PARAMS).
        Who starts, best information first: goalie_name (manual override), goalie_id (NHL box score),
        published = {"name", "status"} (DailyFaceoff / ESPN, 'confirmed' or 'likely'), then on a back-to-back the
        most-used goalie other than not_goalie_id (last night's starter), then the most-used goalie."""
        P = self.p
        team_g = self.team_goalies(abbr)
        top = team_g.iloc[0].to_dict() if not team_g.empty else None
        row, source = None, "projected"
        if goalie_name:
            row, source = self._find_goalie(team_g, name=goalie_name), "override"
        if row is None and goalie_id is not None:
            row, source = self._find_goalie(team_g, pid=goalie_id), "confirmed"
        if row is None and published and published.get("status") in ("confirmed", "likely"):
            source = published["status"]
            row = self._find_goalie(team_g, name=published["name"]) or {"name": published["name"], "games_played": 0}
        if row is None and not_goalie_id is not None and not team_g.empty and "playerId" in team_g.columns:
            rest = team_g[team_g["playerId"] != not_goalie_id]
            if not rest.empty:
                row, source = rest.iloc[0].to_dict(), "b2b"
        if row is None:
            row, source = top, "projected"
        if row is None:
            return {"name": "Unknown", "label": "Unknown", "adj60": 0.0, "is_backup": False, "source": "projected"}
        is_backup = top is not None and name_key(row["name"]) != name_key(top["name"])
        h, s = self._goalie_totals(self.goalies_df, row)
        ph, ps = self._goalie_totals(self.goalies_prev, row)
        h, s = h + P["prev_season"] * ph, s + P["prev_season"] * ps
        if is_backup:
            adj60 = (s + P["backup_mean"] * P["backup_prior"]) / (h + P["backup_prior"]) + P["backup_drag"]
        else:
            adj60 = s / (h + P["starter_prior"])
        g = self.goalies_df
        here = g[(g["situation"] == "all") & (g["name"] == row["name"])] if g is not None and not g.empty else None
        gp = int(here["games_played"].sum()) if here is not None else 0
        return {"name": row["name"], "label": f"{row['name']} ({gp} GP)", "adj60": adj60, "is_backup": is_backup,
                "source": source}

    # -- Game simulation ----------------------------------------------------
    def simulate_game(self, aa, ha, ag, hg, seed=42):
        P = self.p
        B2B_OFF, B2B_DEF, shape = P["b2b_off"], P["b2b_def"], P["gamma_shape"]
        a, h = self.get_team(aa), self.get_team(ha)
        a_b2b, h_b2b = aa in self.b2b, ha in self.b2b

        app_m = float(np.clip(5.2 + (a["drawn60"] - 3.3) * 0.65 + (h["taken60"] - 3.3) * 0.65, 2.5, 9.5))
        hpp_m = float(np.clip(5.2 + (h["drawn60"] - 3.3) * 0.65 + (a["taken60"] - 3.3) * 0.65, 2.5, 9.5))
        ev_m = max(60.0 - app_m - hpp_m, 42.0)

        a5_rate = a["xgf60"] * (h["xga60"] / self.LG_XG5) * (1 - P["home_ice"]) * (B2B_OFF if a_b2b else 1.0) * (B2B_DEF if h_b2b else 1.0)
        h5_rate = h["xgf60"] * (a["xga60"] / self.LG_XG5) * (1 + P["home_ice"]) * (B2B_OFF if h_b2b else 1.0) * (B2B_DEF if a_b2b else 1.0)
        a_5v5, h_5v5 = a5_rate * (ev_m / 60.0), h5_rate * (ev_m / 60.0)
        a_pp = a["pp_xgf60"] * (h["pk_xga60"] / self.LG_XGPP) * (app_m / 60.0)
        h_pp = h["pp_xgf60"] * (a["pk_xga60"] / self.LG_XGPP) * (hpp_m / 60.0)

        alam = max(a_5v5 + a_pp - hg["adj60"] + P["other_a"], P["lam_floor"])
        hlam = max(h_5v5 + h_pp - ag["adj60"] + P["other_h"], P["lam_floor"])

        rng = np.random.default_rng(seed)
        if shape >= 1e5:  # plain Poisson
            ar, hr = rng.poisson(alam, self.n_sims), rng.poisson(hlam, self.n_sims)
        else:
            ar = rng.poisson(rng.gamma(shape, alam / shape, self.n_sims))
            hr = rng.poisson(rng.gamma(shape, hlam / shape, self.n_sims))
        ties = ar == hr
        af, hf = ar.copy(), hr.copy()
        if ties.sum() > 0:
            away_ot = rng.random(ties.sum()) < (P["ot_xg_weight"] * (a5_rate / (a5_rate + h5_rate)) + P["ot_base"])
            idx = np.where(ties)[0]
            af[idx[away_ot]] += 1
            hf[idx[~away_ot]] += 1
        tot = af + hf
        # 1st period: thin each team's regulation goals to the 1st period, then to its first 10 minutes.
        a1, h1 = rng.binomial(ar, P["p1_share"]), rng.binomial(hr, P["p1_share"])
        t1 = a1 + h1
        f10 = rng.binomial(t1, P["f10_share"])

        return {
            "a": a, "h": h, "a_b2b": a_b2b, "h_b2b": h_b2b,
            "app_m": app_m, "hpp_m": hpp_m, "ev_m": ev_m,
            "a_5v5": a_5v5, "h_5v5": h_5v5, "a_pp": a_pp, "h_pp": h_pp,
            "alam": alam, "hlam": hlam,
            "proj_a": af.mean(), "proj_h": hf.mean(), "proj_tot": tot.mean(),
            "a_win": (af > hf).mean(), "h_win": (hf > af).mean(),
            "o55": (tot > 5.5).mean(),
            "shutout": ((af == 0) | (hf == 0)).mean(),
            "tot_pmf": np.bincount(tot) / len(tot),
            "p1_a": a1.mean(), "p1_h": h1.mean(), "p1_tot": t1.mean(),
            "p1_pmf": np.bincount(t1, minlength=3) / len(t1),
            "p1_a_win": (a1 > h1).mean(), "p1_h_win": (h1 > a1).mean(), "p1_tie": (a1 == h1).mean(),
            "f10": (f10 > 0).mean(),
        }

    # -- Power rating -------------------------------------------------------
    def team_rating(self, abbr, goalie=None):
        """Per-game goals for / against at neutral ice vs a league-average opponent, from the same pieces as
        simulate_game: 5v5 xG (score/venue adjusted), PP and PK xG over projected penalty minutes, the
        regressed #1 goalie, and the average of the 'other goals' terms. No B2B, no home ice."""
        P = self.p
        t = self.get_team(abbr)
        g = goalie or self.get_goalie(abbr)
        pp_m = float(np.clip(5.2 + (t["drawn60"] - 3.3) * 0.65, 2.5, 9.5))
        pk_m = float(np.clip(5.2 + (t["taken60"] - 3.3) * 0.65, 2.5, 9.5))
        ev_m = max(60.0 - pp_m - pk_m, 42.0)
        other = (P["other_a"] + P["other_h"]) / 2.0
        ev_gf, ev_ga = t["xgf60"] * ev_m / 60.0, t["xga60"] * ev_m / 60.0
        pp_gf, pk_ga = t["pp_xgf60"] * pp_m / 60.0, t["pk_xga60"] * pk_m / 60.0
        gf = max(ev_gf + pp_gf + other, P["lam_floor"])
        ga = max(ev_ga + pk_ga - g["adj60"] + other, P["lam_floor"])
        return {
            "team": abbr, "gf": gf, "ga": ga, "gd": gf - ga,
            "ev_gf": ev_gf, "ev_ga": ev_ga, "pp_gf": pp_gf, "pk_ga": pk_ga, "gsax_g": g["adj60"],
            "pp_m": pp_m, "pk_m": pk_m, "goalie": g,
            "cf_pct": t["cf60"] / max(t["cf60"] + t["ca60"], 0.1) * 100,
            "xgf_pct": t["xgf60"] / max(t["xgf60"] + t["xga60"], 0.01) * 100,
            "hdcf_pct": t["hdcf_pct"],
        }

    # -- Player props -------------------------------------------------------
    def position_points_pg(self):
        """League points per game for forwards and defensemen, from the skater table's 'all' rows."""
        if getattr(self, "_pos_pts", None) is not None:
            return self._pos_pts
        sk = self.skaters_df
        a = sk[sk["situation"] == "all"]
        out = {"F": None, "D": None}
        if "I_F_points" in a:
            pts = a["I_F_points"]
        elif "I_F_goals" in a:
            pts = a["I_F_goals"] + a["I_F_primaryAssists"] + a["I_F_secondaryAssists"]
        else:
            pts = None
        if pts is not None:
            for key, mask in (("D", a["position"] == "D"), ("F", a["position"] != "D")):
                g = a.loc[mask, "games_played"].sum()
                out[key] = float(pts[mask].sum() / g) if g > 0 else None
        self._pos_pts = out
        return out

    def project_skaters(self, team_abbr, opp_abbr, is_home, opp_gsax60, apply_b2b=True, player_ids=None):
        opp = self.get_team(opp_abbr)
        is_b2b = apply_b2b and team_abbr in self.b2b
        opp_b2b = apply_b2b and opp_abbr in self.b2b
        P = self.p
        B2B_OFF, B2B_DEF = P["b2b_off"], P["b2b_def"]
        venue = (1 + P["home_ice"]) if is_home else (1 - P["home_ice"])

        pace_mult = (opp["ca60"] / self.LG_CA60) * venue * (0.95 if is_b2b else 1.0)
        xg_mult = (opp["xga60"] / self.LG_XG5) * venue * (B2B_OFF if is_b2b else 1.0) * (B2B_DEF if opp_b2b else 1.0)
        pp_mult = opp["pk_xga60"] / self.LG_XGPP
        goalie_mult = max(1.0 - (opp_gsax60 / 3.0), 0.75)

        sk = self.skaters_df
        pool = sk[(sk["team"] == self.to_mp(team_abbr)) & (sk["games_played"] >= 1)]
        names = unique_names(pool[pool["situation"] == "all"])
        if player_ids:
            in_lineup = pool[pool["playerId"].isin(player_ids)]
            if not in_lineup.empty:
                pool = in_lineup
        s_all = pool[pool["situation"] == "all"]
        s_5v5 = pool[pool["situation"] == "5on5"].set_index("playerId")
        s_pp = pool[pool["situation"] == "5on4"].set_index("playerId")

        pos_pts = self.position_points_pg()
        prior_g = P["pts_prior_games"]

        rows = []
        for _, p in s_all.iterrows():
            pid, gp = p["playerId"], max(int(p["games_played"]), 1)
            toi_pg = (p["icetime"] / 60.0) / gp
            p5 = s_5v5.loc[pid] if pid in s_5v5.index else None
            ppp = s_pp.loc[pid] if pid in s_pp.index else None
            ev_pg = ((p5["icetime"] / 60.0) / gp) if p5 is not None else toi_pg * 0.85
            pp_pg = ((ppp["icetime"] / 60.0) / gp) if ppp is not None else 0.0
            all_hrs = max(p["icetime"] / 3600.0, 0.1)

            sog = (p["I_F_shotsOnGoal"] / all_hrs) * (toi_pg / 60.0) * pace_mult
            ixg_5v5 = (p5["I_F_xGoals"] / max(p5["icetime"] / 3600.0, 0.1)) if p5 is not None else 0.0
            ixg_pp = (ppp["I_F_xGoals"] / max(ppp["icetime"] / 3600.0, 0.05)) if (ppp is not None and ppp["icetime"] > 60) else 0.0
            xg = ((ixg_5v5 * (ev_pg / 60.0) * xg_mult) + (ixg_pp * (pp_pg / 60.0) * pp_mult)) * goalie_mult
            ast = ((p["I_F_primaryAssists"] + p["I_F_secondaryAssists"]) / all_hrs) * (toi_pg / 60.0) * xg_mult
            pts = xg + ast
            prior = pos_pts["D" if p["position"] == "D" else "F"]
            if prior is not None and prior_g > 0:
                pts = (pts * gp + prior * prior_g) / (gp + prior_g)
            rows.append({
                "playerId": pid, "name": names.get(pid, p["name"]), "pos": p["position"], "gp": gp,
                "toi": toi_pg, "pp": pp_pg, "sog": sog, "xg": xg,
                "atg": (1 - np.exp(-xg)) * 100, "pts": pts, "pt_p": (1 - np.exp(-pts)) * 100,
            })
        cols = ["playerId", "name", "pos", "gp", "toi", "pp", "sog", "xg", "atg", "pts", "pt_p"]
        return pd.DataFrame(rows, columns=cols).sort_values("pts", ascending=False)
