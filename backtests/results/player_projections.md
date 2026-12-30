# Player projections: before and after (Dec 30 2026)

Every projection uses only games played before that day. Settings were fitted on 2024-25 and 2025-26, then
checked on 2026-27 (through Dec 28), which was not used to fit them. Players with 5+ games.
Inputs come from `python -m backtests.props_data`. The live code was then replayed on this season's 540 games
(`backtests/accuracy.py`) and matches these numbers; see [accuracy/README.md](accuracy/README.md).

## What was wrong

| Suspected problem | Still true? | Evidence (this season) |
|---|---|---|
| Too much power-play time | Yes | 5.72 minutes per team projected, 4.47 actual; about the same miss in both earlier seasons |
| Shots matchup adds nothing | Yes | same accuracy as the player's own average (log loss 0.7767 vs 0.7766) |
| Scorers too low | Yes | goals 0.146 projected, 0.175 actual per player-game |
| Also found: too extreme at both ends | - | players rated 60-70% for 3+ shots got there 55% of the time; those rated 0-10% for 2+ shots, 17% |

## What changed

* Each player's shots, goals and points rate is pulled toward the average for his position; the fewer minutes he has, the stronger the pull.
* Last season counts too (40% weight for shots, 55% for goals and points).
* Goals mix his actual finishing with his expected goals, and count every situation, not only 5v5 and 5v4.
* The opponent adjustment is applied at about two thirds strength; home ice, back-to-backs and goalies were refitted.
* Power-play minutes are cut to match actual. "Other goals" goes up 0.05 per team so game totals stay where they were.

## Accuracy, log loss (lower is better)

| Prop | Old, 2 fit seasons | New, 2 fit seasons | Old, this season | New, this season | Change this season (± 1 SE) |
|---|---|---|---|---|---|
| 2+ shots | 0.6234 | 0.6121 | 0.6345 | 0.6145 | -0.0200 ± 0.0016 |
| 3+ shots | 0.4710 | 0.4621 | 0.4781 | 0.4610 | -0.0171 ± 0.0016 |
| 1+ goal | 0.4015 | 0.3941 | 0.4108 | 0.4036 | -0.0072 ± 0.0010 |
| 1+ point | 0.6014 | 0.5948 | 0.6101 | 0.6003 | -0.0098 ± 0.0011 |

## Against DraftKings (2,902 saved SOG and points lines, 14 nights)

| | DraftKings | Old model | New model |
|---|---|---|---|
| Log loss, points | 0.6599 | 0.6688 | 0.6608 |
| Log loss, shots | 0.6810 | 0.6916 | 0.6841 |
| Betting every line with a 3+ point edge | - | 1,760 bets, -101.3u | 1,288 bets, -35.2u |
| Betting every line with a 10+ point edge | - | 442 bets, -47.9u | 155 bets, -19.5u |

The new model is much closer to DraftKings' prices but still behind them, and its biggest "edges" still lose. These numbers use the goalie
who actually played, which was not always known when the line was saved, so they flatter the new model slightly.

## Game model, with the power-play fix (paired change in log loss, this season)

Win -0.0002 ± 0.0010, over 5.5 +0.0008 ± 0.0008, over 6.5 -0.0006 ± 0.0008: no real difference. Average projected total 6.43
(6.44 before), actual 6.36.

## Known limits

* Shots run about 2% low this season (1.52 projected, 1.56 actual). The two fit seasons were level, so it was left alone.
* Weighting recent ice time more helped very little (under 0.0005 this season) and needs another data source, so it was left out.
* Average absolute error on goals reads slightly higher than before (0.272 vs 0.258). That measure rewards guessing low on rare events; log
  loss and the calibration table are the right checks for a goal chance, and both improved.
