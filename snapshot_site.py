"""Open the site on a schedule, so lines and picks are saved even on nights nobody opens it.

    GITHUB_TOKEN=... python snapshot_site.py

Runs app.py once, headless (Streamlit's AppTest), with the real MoneyPuck, NHL, ESPN and DraftKings feeds,
exactly as a visit to the site would. A visit already does all the saving, to the picks-data branch:
  * lines/auto/DATE.csv          free-feed DK lines for every game that hasn't started (a game that has
                                 started keeps its last pregame lines, so the last run before puck drop
                                 leaves the closing line)
  * picks/top_picks.csv          tonight's top pick, kept current until the first puck drop, then locked
  * picks/candidates/DATE.csv    every Best bets candidate at pick time (for CLV)
  * picks/clv_log.csv            closing line value for finished nights
Running the app itself, rather than a copy of its logic, means the scheduled saves always match the site.

Writes a short report (what's saved for today) to stdout and, in GitHub Actions, the job summary.
Exits 1 only if the app raised an exception; a feed that's down is reported, not failed, because the
next run will try again.
"""
import argparse
import base64
import datetime
import io
import os
import sys
from zoneinfo import ZoneInfo

import pandas as pd
import requests

import clv

ROOT = os.path.dirname(os.path.abspath(__file__))
EST = ZoneInfo("America/New_York")
GH_API = "https://api.github.com/repos/{repo}/contents/{path}"
PICKS_BRANCH = "picks-data"


def visit(token, timeout=900):
    """Run the whole app once with this GitHub token in its secrets. Returns the finished AppTest."""
    import streamlit as st
    from streamlit.testing.v1 import AppTest

    st.cache_data.clear()  # a fresh look every time, like a new visitor (matters only when run twice in a process)
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=timeout)
    if token:
        at.secrets["GITHUB_TOKEN"] = token
    at.run()
    return at


def page_text(at):
    """Every message the app showed (errors, warnings, captions, markdown), for the report."""
    out = []
    for kind in ("error", "warning", "info", "caption", "markdown"):
        for el in getattr(at, kind, []):
            out.append((kind, str(el.value)))
    return out


def _branch_csv(repo, path, token):
    if not token:
        return None
    try:
        r = requests.request("GET", GH_API.format(repo=repo, path=path), params={"ref": PICKS_BRANCH}, timeout=20,
                             headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    except requests.RequestException:
        return None
    if r.status_code != 200:
        return None
    return pd.read_csv(io.StringIO(base64.b64decode(r.json()["content"]).decode()), dtype=str).fillna("")


def report(at, token, repo, today):
    lines = [f"## Scheduled site visit, {datetime.datetime.now(EST):%Y-%m-%d %-I:%M %p} ET", ""]
    if at.exception:
        lines += ["**The app raised an exception:**", ""] + [f"    {e.value}" for e in at.exception] + [""]
    msgs = page_text(at)
    for kind, text in msgs:
        if kind in ("error", "warning") or "Couldn't save" in text or "Could not" in text:
            lines.append(f"- {kind}: {text}")
    if any("No games scheduled" in t for _, t in msgs):
        lines.append(f"- No games on {today}.")
        return "\n".join(lines)
    snap = _branch_csv(repo, f"lines/auto/{today}.csv", token)
    if snap is None:
        lines.append(f"- lines/auto/{today}.csv: not saved yet (feeds may not have posted lines)")
    else:
        games = snap["game"].nunique()
        n_game = int(snap["market"].isin(["ML", "TOTAL", "PL"]).sum())
        lines.append(f"- lines/auto/{today}.csv: {games} games, {n_game} game lines, {len(snap) - n_game} props")
    cands = _branch_csv(repo, f"picks/candidates/{today}.csv", token)
    lines.append(f"- picks/candidates/{today}.csv: " + ("not saved" if cands is None else f"{len(cands)} candidates"))
    picks = _branch_csv(repo, "picks/top_picks.csv", token)
    top = None if picks is None else picks[picks["date"] == today]
    if top is not None and len(top):
        t = top.iloc[0]
        lines.append(f"- Model's top pick (testing): {t['pick']} ({t['market']}, {t['odds']}), saved {t['saved_at']}")
    else:
        lines.append("- Model's top pick: none saved for today")
    if cands is not None:
        bet = clv.bet_of(cands.to_dict("records"))
        lines.append("- Tonight's bet: " + (f"{bet['pick']} ({bet['odds']})" if bet else "no bet"))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "markdhooge-qbread/NHL-Model"))
    ap.add_argument("--timeout", type=int, default=900, help="seconds the app may take")
    args = ap.parse_args(argv)
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("No GITHUB_TOKEN: the app will save to local disk only.", file=sys.stderr)
    at = visit(token, args.timeout)
    today = datetime.datetime.now(EST).date().isoformat()
    text = report(at, token, args.repo, today)
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write(text + "\n")
    return 1 if at.exception else 0


if __name__ == "__main__":
    sys.exit(main())
