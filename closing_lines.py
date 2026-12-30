"""Save DraftKings lines about 30 and 5 minutes before every puck drop, so the last saved price is a real close.

    GITHUB_TOKEN=... python closing_lines.py            # stay up and save before each of today's puck drops
    GITHUB_TOKEN=... python closing_lines.py --once     # save once now and stop

GitHub starts only a few scheduled runs a day, hours late, so a schedule alone can't hit puck drop. Instead one
run stays up: it reads the NHL schedule, sleeps until the next save, saves, and stops after the last puck drop.
A GitHub job can last 6 hours at most, so a run that reaches --max-minutes with saves left writes handoff=true
for the workflow, which starts the next run.

It writes only lines/auto/DATE.csv on the picks-data branch. It never touches the top pick or the candidates:
re-saving those minutes before puck drop would move the pick price onto the closing price and make CLV zero.
"""
import argparse
import base64
import datetime
import io
import os
import sys
import time

import pandas as pd
import requests

import odds_feeds
from odds_feeds import EST

NHL_SCHEDULE = "https://api-web.nhle.com/v1/schedule/{date}"
GH_API = "https://api.github.com/repos/{repo}/contents/{path}"
PICKS_BRANCH = "picks-data"
LEADS = (30, 5)          # minutes before puck drop
MAX_WAIT_HOURS = 16      # a run that starts longer than this before the next save leaves it to a later run
RECHECK_MIN = 30         # re-read the schedule at least this often while waiting (start times move)
RETRY_SEC = 45


def now_et():
    return datetime.datetime.now(EST)


def games_today(date_str):
    """{'AWY@HOM': start datetime} for a date, without postponed or cancelled games."""
    r = requests.get(NHL_SCHEDULE.format(date=date_str), timeout=20)
    r.raise_for_status()
    out = {}
    for d in r.json().get("gameWeek", []):
        if d.get("date") != date_str:
            continue
        for g in d.get("games", []):
            if g.get("gameScheduleState", "OK") in ("PPD", "CNCL", "SUSP"):
                continue
            start = datetime.datetime.fromisoformat(g["startTimeUTC"].replace("Z", "+00:00")).astimezone(EST)
            out[f"{g['awayTeam']['abbrev']}@{g['homeTeam']['abbrev']}"] = start
    return out


def next_target(starts, after):
    """The next save time later than `after`, or None when none are left."""
    times = [s - datetime.timedelta(minutes=m) for s in starts.values() for m in LEADS]
    return min((t for t in times if t > after), default=None)


def _gh(method, repo, path, token, **kw):
    return requests.request(method, GH_API.format(repo=repo, path=path), timeout=20,
                            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}, **kw)


def save_lines(repo, token, date_str, starts, tries=4):
    """Fetch both feeds once and merge them into the day's file. Returns (saved?, message)."""
    fetched_at = now_et()
    espn_rows, espn_err = odds_feeds.fetch_espn(date_str)
    prop_rows, prop_err = odds_feeds.fetch_props(date_str)
    now = now_et()  # after the fetch: a game that started meanwhile may already show live odds
    note = f"{len(espn_rows)} game prices, {len(prop_rows)} props"
    errs = "; ".join(e for e in (espn_err, prop_err) if e)
    rows = [r for r in espn_rows + prop_rows if starts.get(r["game"], now) > now]
    if not rows:
        return False, f"nothing to save ({note}{'; ' + errs if errs else ''})"
    path = f"lines/auto/{date_str}.csv"
    err = ""
    for i in range(tries):
        if i:
            time.sleep(2 * i)
        r = _gh("GET", repo, path, token, params={"ref": PICKS_BRANCH})
        if r.status_code not in (200, 404):
            err = f"read failed (HTTP {r.status_code})"
            continue
        sha, snap = None, pd.DataFrame(columns=odds_feeds.SNAP_COLS)
        if r.status_code == 200:
            sha = r.json()["sha"]
            snap = pd.read_csv(io.StringIO(base64.b64decode(r.json()["content"]).decode()), dtype=str).fillna("")
        new = odds_feeds.merge_snapshot(snap, rows, starts, fetched_at, now)
        body = {"message": f"DK lines before puck drop {date_str} {fetched_at:%H:%M} ET", "branch": PICKS_BRANCH,
                "content": base64.b64encode(new.to_csv(index=False).encode()).decode()}
        if sha:
            body["sha"] = sha
        r = _gh("PUT", repo, path, token, json=body)
        if r.status_code in (200, 201):
            return not errs, f"saved {note}{'; ' + errs if errs else ''}"
        err = f"write failed (HTTP {r.status_code})"  # 409: the site saved in between, so read again and re-merge
    return False, err


def attempt(fn):
    try:
        return fn(), None
    except Exception as exc:  # noqa: BLE001  one bad response must not end the night
        return None, f"{type(exc).__name__}: {exc}"


def save_with_retry(repo, token, date_str, starts, give_up):
    """Save, retrying until `give_up` so a brief feed outage doesn't cost a closing line."""
    while True:
        res, exc = attempt(lambda: save_lines(repo, token, date_str, starts))
        ok, msg = res if res else (False, exc)
        print(f"{now_et():%H:%M:%S} ET  {msg}", flush=True)
        if ok or now_et() + datetime.timedelta(seconds=RETRY_SEC) >= give_up:
            return ok
        time.sleep(RETRY_SEC)


def run(repo, token, max_minutes, once=False):
    """Returns True when the run hit its time limit with saves still to do."""
    begun = now_et()
    deadline = begun + datetime.timedelta(minutes=max_minutes)
    date_str = begun.date().isoformat()
    starts, last = None, None
    while True:
        got, exc = attempt(lambda: games_today(date_str))
        if got is not None:
            starts = got
        elif starts is None:
            print(f"Schedule failed ({exc}); trying again.", flush=True)
            if now_et() - begun > datetime.timedelta(minutes=20):
                raise RuntimeError("NHL schedule unavailable")
            time.sleep(60)
            continue
        now = now_et()
        if last is None:
            print(f"{date_str}: {len(starts)} games, {sum(s > now for s in starts.values())} not started", flush=True)
            last = now
            if any(s > now for s in starts.values()):
                save_with_retry(repo, token, date_str, starts, now)
            if once:
                return False
            continue
        target = next_target(starts, last)
        if target is None:
            print("No saves left today.", flush=True)
            return False
        if target <= now:
            save_with_retry(repo, token, date_str, starts, target + datetime.timedelta(minutes=min(LEADS)))
            last = target
            continue
        if target - now > datetime.timedelta(hours=MAX_WAIT_HOURS):
            print(f"Next save is {target:%H:%M} ET, too far off; a later run will take it.", flush=True)
            return False
        if now >= deadline:
            print(f"Time limit reached; next save is {target:%H:%M} ET.", flush=True)
            return True
        print(f"{now:%H:%M} ET  next save {target:%H:%M} ET", flush=True)
        wake = min(target, deadline, now + datetime.timedelta(minutes=RECHECK_MIN))
        time.sleep(max(1.0, (wake - now).total_seconds()))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "markdhooge-qbread/NHL-Model"))
    ap.add_argument("--max-minutes", type=float, default=320)
    ap.add_argument("--once", action="store_true")
    args = ap.parse_args(argv)
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("GITHUB_TOKEN is needed to save.", file=sys.stderr)
        return 2
    more = run(args.repo, token, args.max_minutes, args.once)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"handoff={'true' if more else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
