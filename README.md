# NHL Model

NHL game flow and player prop model, synced from Google Colab.

## What's here

`notebooks/player_model.ipynb` has three cells:

1. **Team slate sim.** Runs 10,000 Gamma-Poisson Monte Carlo sims for each game on today's slate (America/New_York date). It uses MoneyPuck 5v5 and special-teams xG, B2B fatigue, and regressed goalie GSAx (this season plus last). Starters come from DailyFaceoff and ESPN once confirmed (`lineups.py`); until then the site assumes the most-used goalie, or on a back-to-back the one who didn't play last night. You can still swap a goalie by hand. Injured and scratched skaters are left out of the props.
2. **Player props.** Projects SOG, xG / anytime goal %, and points / 1+ point % for the top 8 skaters on each team in a chosen matchup.
3. **Box score backtest.** Compares model projections to the live or final NHL API box score for a chosen game.

Each cell is self-contained and pulls fresh data from MoneyPuck (`SEASON = 2026`) and `api-web.nhle.com`.

## Streamlit app

`app.py` is a Streamlit version of the notebook, with the same three views as tabs (Slate, Player Props, Live Tracker, Record). It also has a date picker and a goalie override panel that applies to both the slate and props.

- Run locally: `pip install -r requirements.txt`, then `streamlit run app.py`
- Deploy: on Streamlit Community Cloud, create an app from this repo, choose branch `main`, and set the main file to `app.py`.

## Power rankings

The **Power** tab rates all 32 teams by projected goal differential per game at neutral ice against a league-average team, using the game model's own inputs (score/venue-adjusted 5v5 xG, PP and PK xG, the #1 goalie's regressed GSAx), with 25% from actual goal differential over the last 10 games (`power.py`). Its head-to-head view picks any two teams and shows the model's win probability and projected score next to their per-game metrics and season series.

## DraftKings lines

Each pick is compared with the DraftKings price: line, odds, implied % and edge. Picks without a line show **NA**.

- **Lines file:** add `lines/YYYY-MM-DD.csv`. The columns are explained in `lines/README.md`, and `lines/TEMPLATE.csv` has an example of each market.
- **The Odds API (optional):** add `ODDS_API_KEY = "..."` in the app's Streamlit Cloud settings under **Secrets**, and DraftKings lines load automatically.
- **Saved automatically:** a GitHub Action (`.github/workflows/snapshot.yml`, Actions tab › Save lines and picks) opens the site headless every 30 minutes from 10 AM ET and every 15 minutes from 5 PM ET to midnight. Each run saves the free-feed lines (`lines/auto/DATE.csv`), tonight's top pick and Best bets candidates, and the CLV log to the `picks-data` branch, just like a visit would, so nights are saved even when nobody opens the site.
- **Closing lines:** GitHub starts only a few of those scheduled runs a day, often hours late. So a second Action (`.github/workflows/closing_lines.yml`, Actions tab › Save closing lines) runs `closing_lines.py`, which stays up through the evening and saves DraftKings prices about 30 and 5 minutes before every puck drop. It saves lines only, never the pick. Each saved price carries when it was read (`fetched_at`) and how long before puck drop (`mins_before`).
- **Manual:** type a line and odds in **Bets › Edit lines & odds**. These edits last only for your browser session.

## Backtest and CLV

- `backtests/` rebuilds past seasons game by game from data available that morning and scores the simulation. See `backtests/README.md` to rerun it (Actions tab › Backtest › Run workflow) and `backtests/results/README.md` for the latest results.
- **Tonight's bet** counts the model 10% and DraftKings 90%, and says "No bet tonight" unless a pick still beats DraftKings' price. Raw model picks are still saved every night for testing.
- The Record tab's **Closing line value** section compares each night's top pick and Best bets candidates with DraftKings' last pregame price. The logs live on the `picks-data` branch: `picks/candidates/DATE.csv` (pick-time snapshot) and `picks/clv_log.csv` (append-only).
- Tests: `pip install numpy pandas requests pytest streamlit`, then `python -m pytest tests`.

## Notebook

Open the notebook in Google Colab and run the cells, or run it locally in Jupyter after `pip install -r requirements.txt`.

If you change the model in the notebook, make the same change in `model_core.py` (the model math the site and the backtest share). The two are separate copies of the logic.

## Syncing from Colab

1. Open the notebook in Google Colab.
2. Go to **File > Save a copy in GitHub**.
3. Choose repository `markdhooge-qbread/NHL-Model`, branch `main`, and file path `notebooks/player_model.ipynb`.
4. Add a commit message and click **OK**.

Repeat these steps any time the notebook changes. You can also download the `.ipynb` and upload it to the repo on github.com.
