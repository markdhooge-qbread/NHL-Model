# Starting goalies, power-play units and injuries: what past games say

Run Dec 29, 2026. Loss changes are per game vs the live site (assumed #1 goalie, old rating); negative = better, ± is one standard error.
Settings were chosen on 2022-24 only. Rerun: `python -m backtests.lineup_data` (Actions > Lineup data), then the scripts named below.

## 1. Who starts (`starter_check.py`)

| Way of naming the starter | Right |
|---|---|
| Live site: most games played | 56% this season (32% on a back-to-back) |
| New fallback: on a back-to-back, not last night's goalie | 63% this season (80% on a back-to-back) |
| DailyFaceoff "Confirmed" | 97% this season |
| ESPN "Confirmed" | 97% this season |

"Right" = played the most in the game, so an early pull counts as a miss. The archived pages show their last state, not what they said at each hour.
This season 98% of DailyFaceoff's last confirmations were stamped 15+ minutes before the game, 68% 30+ minutes, 53% 5+ hours.

## 2. Does the right goalie help? (`goalie_test.py`)

| Change | Score | 2022-24 (3,676 games, tuning) | 2025-26 (1,226) | 2026-27 so far (540) |
|---|---|---|---|---|
| Right goalie, old rating | win | -0.0003 ±0.0015 | -0.0019 ±0.0027 | +0.0009 ±0.0043 |
| Right goalie, old rating | exact total | +0.0064 ±0.0022 | -0.0040 ±0.0040 | +0.0010 ±0.0064 |
| New rating, assumed goalie | win | -0.0040 ±0.0011 | -0.0012 ±0.0021 | -0.0027 ±0.0035 |
| New rating, assumed goalie | exact total | -0.0012 ±0.0014 | -0.0029 ±0.0027 | -0.0086 ±0.0042 |
| **New rating, right goalie** | win | -0.0045 ±0.0014 | -0.0025 ±0.0026 | -0.0036 ±0.0040 |
| **New rating, right goalie** | exact total | -0.0001 ±0.0017 | -0.0060 ±0.0033 | -0.0121 ±0.0051 |

Both held-out seasons together: win -0.0028 ±0.0022, exact total -0.0079 ±0.0028. The share of winners picked right did not improve
(56.7% before, 55.7% after). Most of the gain is from the rating; the right goalie on top of it adds -0.0012 ±0.0011 (win) and -0.0032 ±0.0016 (total).

Old rating: #1 toward 0 over 15 hours; others toward -0.18 over 20 hours, then -0.10. New rating: every goalie toward 0 over 60 hours, with last season counted.
These tests use the goalie who actually played, so they assume the published name is right.

## 3. Power-play units (`pp_unit_test.py`)

Old pregame lineup pages aren't archived, so units were rebuilt from ice time. Judged on this season, 14,936 skater games, log loss:

| Units used | Over 1.5 shots | Over 2.5 shots | 1+ point |
|---|---|---|---|
| Team's last game (known pregame) | -0.00033 ±0.00030 | +0.00006 ±0.00015 | -0.00012 ±0.00013 |
| Tonight's actual units (perfect news, a ceiling) | -0.00121 ±0.00062 | -0.00074 ±0.00046 | -0.00045 ±0.00041 |

Even perfect news is worth about 0.2% of the loss, so units are not used in the projections.

## 4. Injuries and scratches

- Of 1,728 saved player picks, 13 were on a player who didn't dress (those bets are void). Removing injured players tidies the board; it won't change results much.
- Cutting a team's goals for missing regulars (`absence_test.py`): no reliable gain on 2024-25 (win -0.0006 ±0.0006, total +0.0006 ±0.0008 at the 0.10 setting). Not used.
