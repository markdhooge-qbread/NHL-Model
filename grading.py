"""Grade saved picks against NHL box scores, nightly, without the site being opened.

    python grading.py --picks-dir picks            # grades every saved pick through yesterday

Reads, from the picks-data branch checkout:
  * picks/top_picks.csv          the top pick of each night
  * picks/candidates/DATE.csv    every Best bets candidate saved that night
and writes:
  * picks/graded.csv             one row per saved pick: result (hit / miss / push / void), units at 1u flat
  * picks/graded_summary.md      top pick record and units, Best bets record, by market, last 7 nights

Uses the same grading rules as the Record tab (clv.grade). Rows already graded are kept as they are;
only picks with no result yet are fetched again. Pure Python, no Streamlit.
"""
import argparse
import datetime
import os
import sys
from zoneinfo import ZoneInfo

import pandas as pd
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clv  # noqa: E402

NHL_API = "https://api-web.nhle.com/v1"
EST = ZoneInfo("America/New_York")
FINAL_STATES = ("FINAL", "OFF")
GRADED_COLS = ["date", "is_top", "pick", "market", "game", "odds", "p", "edge", "result", "units", "graded_at"]


# ----------------------------------------------------------------------------
# NHL API
# ----------------------------------------------------------------------------
def _get(url):
    r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    return r.json()


def p1_result(landing, aa, ha):
    """1st-period goals per team and the earliest goal time (minutes) from the landing feed; None if missing."""
    scoring = ((landing or {}).get("summary") or {}).get("scoring")
    if scoring is None:
        return None
    a1 = h1 = 0
    first = None
    for per in scoring:
        if (per.get("periodDescriptor") or {}).get("number") != 1:
            continue
        for gl in per.get("goals") or []:
            team = gl.get("teamAbbrev")
            team = team.get("default") if isinstance(team, dict) else team
            is_home = gl.get("isHome")
            if is_home is None:
                is_home = team == ha
            if is_home:
                h1 += 1
            else:
                a1 += 1
            try:
                mm, ss = str(gl.get("timeInPeriod", "20:00")).split(":")
                t = int(mm) + int(ss) / 60.0
            except ValueError:
                t = 20.0
            first = t if first is None else min(first, t)
    return {"a1": a1, "h1": h1, "first": first}


def final_from_box(box, landing=None, away=None, home=None):
    """The `fin` dict clv.grade expects, from a boxscore (and landing, for 1st-period markets). None if not final."""
    if not box or box.get("gameState") not in FINAL_STATES:
        return None
    players = {}
    for side in ("awayTeam", "homeTeam"):
        for grp in ("forwards", "defense"):
            for p in (box.get("playerByGameStats") or {}).get(side, {}).get(grp, []):
                nm = (p.get("name") or {}).get("default") if isinstance(p.get("name"), dict) else p.get("name")
                players[clv.short_key(nm or "")] = {"g": p.get("goals", 0), "pts": p.get("points", 0),
                                                   "sog": p.get("sog", 0)}
    return {"a": box.get("awayTeam", {}).get("score") or 0, "h": box.get("homeTeam", {}).get("score") or 0,
            "p1": p1_result(landing, away, home) if landing else None, "players": players}


class Finals:
    """Fetches and caches finals by (date, away, home)."""

    def __init__(self, get=_get):
        self.get = get
        self.days, self.cache = {}, {}

    def game_id(self, date_str, away, home):
        if date_str not in self.days:
            try:
                js = self.get(f"{NHL_API}/score/{date_str}")
                self.days[date_str] = {(g["awayTeam"]["abbrev"], g["homeTeam"]["abbrev"]): g["id"]
                                       for g in js.get("games", [])}
            except Exception:  # noqa: BLE001
                self.days[date_str] = {}
        return self.days[date_str].get((away, home))

    def final(self, date_str, away, home, need_p1=False):
        key = (date_str, away, home, need_p1)
        if key not in self.cache:
            gid = self.game_id(date_str, away, home)
            fin = None
            if gid is not None:
                try:
                    box = self.get(f"{NHL_API}/gamecenter/{gid}/boxscore")
                    landing = self.get(f"{NHL_API}/gamecenter/{gid}/landing") if need_p1 else None
                    fin = final_from_box(box, landing, away, home)
                except Exception:  # noqa: BLE001
                    fin = None
            self.cache[key] = fin
        return self.cache[key]


# ----------------------------------------------------------------------------
# Grading
# ----------------------------------------------------------------------------
def units(result, odds):
    try:
        o = float(odds)
    except (TypeError, ValueError):
        return None
    if result == "hit":
        return round(o / 100.0 if o > 0 else 100.0 / -o, 4)
    if result == "miss":
        return -1.0
    if result in ("push", "void"):
        return 0.0
    return None


def saved_picks(picks_dir):
    """Every saved pick: candidates files plus top picks (top picks from nights with no candidates file too)."""
    frames = []
    cdir = os.path.join(picks_dir, "candidates")
    if os.path.isdir(cdir):
        for f in sorted(os.listdir(cdir)):
            if f.endswith(".csv"):
                frames.append(pd.read_csv(os.path.join(cdir, f), dtype=str).fillna(""))
    cands = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=clv.CAND_COLS)
    tp_path = os.path.join(picks_dir, "top_picks.csv")
    if os.path.exists(tp_path):
        tops = pd.read_csv(tp_path, dtype=str).fillna("")
        have = set(cands["date"]) if len(cands) else set()
        extra = [clv.top_pick_as_candidate(r) for _, r in tops.iterrows() if r["date"] not in have]
        if extra:
            cands = pd.concat([cands, pd.DataFrame(extra).astype(str)], ignore_index=True)
        # the top_picks file is the record of the top pick: make sure each night's top row is flagged
        for _, r in tops.iterrows():
            m = (cands["date"] == r["date"]) & (cands["pick"] == r["pick"])
            cands.loc[m, "is_top"] = "1"
    return cands.reindex(columns=clv.CAND_COLS).fillna("")


def grade_all(cands, previous, finals, today, now_str):
    """graded rows for every saved pick dated before today. Earlier results are reused."""
    prev = {}
    if previous is not None and len(previous):
        prev = {(r["date"], r["pick"]): r for _, r in previous.iterrows() if r["result"] not in ("", "nan")}
    rows = []
    for _, c in cands.iterrows():
        if c["date"] >= today:
            continue
        key = (c["date"], c["pick"])
        base = {k: c[k] for k in ("date", "is_top", "pick", "market", "game", "odds", "p", "edge")}
        if key in prev:
            rows.append({**base, "result": prev[key]["result"], "units": prev[key]["units"],
                         "graded_at": prev[key]["graded_at"]})
            continue
        ref = {k: c[k] for k in ("ref_mkt", "away", "home", "side", "line", "player")}
        if not ref["ref_mkt"]:
            ref = clv.ref_from_label(c["pick"], c["market"], c["game"]) or ref
        need_p1 = str(ref.get("ref_mkt", "")).startswith("P1") or ref.get("ref_mkt") == "F10"
        fin = finals.final(c["date"], ref.get("away"), ref.get("home"), need_p1)
        res = clv.grade(ref, fin)
        if res is None and fin is not None and ref.get("ref_mkt") in ("SOG", "Pts", "Goal"):
            res = "void"  # final is in but the player didn't dress
        rows.append({**base, "result": res or "", "units": units(res, c["odds"]) if res else "",
                     "graded_at": now_str if res else ""})
    return pd.DataFrame(rows, columns=GRADED_COLS)


def _record(d):
    d = d[d["result"].isin(["hit", "miss", "push"])]
    w, l, p = (d["result"] == "hit").sum(), (d["result"] == "miss").sum(), (d["result"] == "push").sum()
    u = pd.to_numeric(d["units"], errors="coerce").sum()
    n = w + l
    return f"{w}-{l}" + (f"-{p}" if p else ""), (f"{w / n * 100:.0f}%" if n else "—"), f"{u:+.2f}u", int(len(d))


def _fmt_u(u):
    try:
        return f"{float(u):+.2f}u"
    except (TypeError, ValueError):
        return ""


def summary_md(g, today):
    out = ["# Graded picks", "", f"Updated {today}. 1 unit flat at the saved DK price. Graded on NHL box scores.", ""]
    if g.empty:
        return "\n".join(out + ["No graded picks yet.", ""])
    tops = g[g["is_top"].astype(str) == "1"]
    out += ["| Group | Record | Hit % | Units | Bets |", "|---|---|---|---|---|"]
    for lbl, d in (("Top pick", tops), ("All Best bets candidates", g)):
        rec, hit, u, n = _record(d)
        out.append(f"| {lbl} | {rec} | {hit} | {u} | {n} |")
    for mkt, d in g.groupby("market"):
        rec, hit, u, n = _record(d)
        out.append(f"| {mkt} | {rec} | {hit} | {u} | {n} |")
    side = g["pick"].str.extract(r"\s([OU])\s[\d.]+(?:\s|$)")[0]
    for lbl, m in (("Totals: Overs", side == "O"), ("Totals: Unders", side == "U")):
        d = g[m.fillna(False) & (g["market"] == "Total")]
        if len(d):
            rec, hit, u, n = _record(d)
            out.append(f"| {lbl} | {rec} | {hit} | {u} | {n} |")
    out += ["", "## Top picks", "", "| Date | Pick | Odds | Result | Units |", "|---|---|---|---|---|"]
    for _, r in tops.sort_values("date", ascending=False).iterrows():
        out.append(f"| {r['date']} | {r['pick']} | {r['odds']} | {r['result'] or 'pending'} | {_fmt_u(r['units'])} |")
    out += ["", "## By night", "", "| Date | Record | Units |", "|---|---|---|"]
    for d, dd in g.groupby("date"):
        rec, _, u, _ = _record(dd)
        out.append(f"| {d} | {rec} | {u} |")
    return "\n".join(out + [""])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--picks-dir", default="picks")
    a = ap.parse_args(argv)
    now = datetime.datetime.now(EST)
    today, now_str = now.date().isoformat(), now.strftime("%Y-%m-%d %H:%M ET")
    cands = saved_picks(a.picks_dir)
    gpath = os.path.join(a.picks_dir, "graded.csv")
    previous = pd.read_csv(gpath, dtype=str).fillna("") if os.path.exists(gpath) else None
    g = grade_all(cands, previous, Finals(), today, now_str)
    g.to_csv(gpath, index=False)
    with open(os.path.join(a.picks_dir, "graded_summary.md"), "w") as fh:
        fh.write(summary_md(g, today))
    print(open(os.path.join(a.picks_dir, "graded_summary.md")).read())


if __name__ == "__main__":
    main()
