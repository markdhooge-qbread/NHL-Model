# Backtest results

Run 2026-12-30 · 10,000 sims per game · tuning seasons 2022-23, 2023-24, 2024-25 · held-out 2025-26 · current 2026-27 to date · games where both teams had 5+ prior games.

Every game is rebuilt from season-to-date MoneyPuck data as of that morning, with the #1 goalie by games played so far (what the site assumes before a starter is confirmed). Lower loss is better.

## 1. Model vs a plain baseline

Baseline = league average from the last season of games: home win rate for the winner, and the league total-goals distribution for totals. No team info at all.

| Split | Score | Games | Model | Baseline | Diff | SE | Verdict |
|---|---|---|---|---|---|---|---|
| tuning | win log loss | 3676 | 0.6645 | 0.6894 | -0.0249 | 0.0042 | model better |
| tuning | win Brier | 3676 | 0.2360 | 0.2481 | -0.0121 | 0.0019 | model better |
| tuning | O/U 5.5 log loss | 3676 | 0.6855 | 0.6832 | 0.0023 | 0.0024 | no clear difference |
| tuning | O/U 6.5 log loss | 3676 | 0.6915 | 0.6884 | 0.0031 | 0.0024 | no clear difference |
| tuning | exact-total log loss | 3676 | 2.1823 | 2.1759 | 0.0064 | 0.0037 | no clear difference |
| tuning | 1st-period goals log loss | 3676 | 1.3671 | 1.3663 | 0.0009 | 0.0019 | no clear difference |
| tuning | goal in first 10 log loss | 3676 | 0.6795 | 0.6808 | -0.0013 | 0.0010 | no clear difference |
| held-out | win log loss | 1226 | 0.6840 | 0.6941 | -0.0100 | 0.0050 | model better |
| held-out | win Brier | 1226 | 0.2455 | 0.2505 | -0.0049 | 0.0024 | model better |
| held-out | O/U 5.5 log loss | 1226 | 0.6825 | 0.6835 | -0.0009 | 0.0041 | no clear difference |
| held-out | O/U 6.5 log loss | 1226 | 0.6924 | 0.6938 | -0.0014 | 0.0043 | no clear difference |
| held-out | exact-total log loss | 1226 | 2.1616 | 2.1627 | -0.0011 | 0.0065 | no clear difference |
| held-out | 1st-period goals log loss | 1226 | 1.3653 | 1.3701 | -0.0048 | 0.0033 | no clear difference |
| held-out | goal in first 10 log loss | 1226 | 0.6764 | 0.6779 | -0.0015 | 0.0016 | no clear difference |
| current | win log loss | 540 | 0.6590 | 0.6920 | -0.0330 | 0.0120 | model better |
| current | win Brier | 540 | 0.2339 | 0.2494 | -0.0155 | 0.0056 | model better |
| current | O/U 5.5 log loss | 540 | 0.6730 | 0.6746 | -0.0016 | 0.0054 | no clear difference |
| current | O/U 6.5 log loss | 540 | 0.6934 | 0.6942 | -0.0008 | 0.0053 | no clear difference |
| current | exact-total log loss | 540 | 2.1813 | 2.1802 | 0.0011 | 0.0100 | no clear difference |
| current | 1st-period goals log loss | 540 | 1.3603 | 1.3598 | 0.0005 | 0.0050 | no clear difference |
| current | goal in first 10 log loss | 540 | 0.6638 | 0.6641 | -0.0004 | 0.0022 | no clear difference |

## 2. Calibration, held-out season: Home win chance

Forecast vs what happened, by bucket.

| Bucket | Games | Forecast | Actual |
|---|---|---|---|
| 20-25% | 1 | 0.2451 | 0.0000 |
| 25-30% | 2 | 0.2853 | 0.0000 |
| 30-35% | 17 | 0.3306 | 0.3529 |
| 35-40% | 53 | 0.3809 | 0.3774 |
| 40-45% | 126 | 0.4292 | 0.5000 |
| 45-50% | 212 | 0.4763 | 0.4906 |
| 50-55% | 291 | 0.5258 | 0.4777 |
| 55-60% | 260 | 0.5742 | 0.5385 |
| 60-65% | 163 | 0.6199 | 0.6442 |
| 65-70% | 75 | 0.6729 | 0.5867 |
| 70-75% | 17 | 0.7201 | 0.8235 |
| 75-80% | 9 | 0.7716 | 0.6667 |

## 2. Calibration, held-out season: Over 5.5 chance

Forecast vs what happened, by bucket.

| Bucket | Games | Forecast | Actual |
|---|---|---|---|
| 25-30% | 2 | 0.2923 | 0.5000 |
| 30-35% | 11 | 0.3298 | 0.2727 |
| 35-40% | 32 | 0.3848 | 0.5625 |
| 40-45% | 72 | 0.4271 | 0.5417 |
| 45-50% | 221 | 0.4771 | 0.5520 |
| 50-55% | 341 | 0.5251 | 0.5543 |
| 55-60% | 327 | 0.5742 | 0.5657 |
| 60-65% | 157 | 0.6202 | 0.7006 |
| 65-70% | 51 | 0.6732 | 0.5686 |
| 70-75% | 11 | 0.7138 | 0.8182 |
| 75-80% | 1 | 0.7525 | 1.0000 |

## 3. Goal-total distribution, all seasons

Share of games with each final total (shootout winner counts as a goal, like the books).

| Total | Forecast | Actual |
|---|---|---|
| 0 | 0.0000 | 0.0000 |
| 1 | 0.0168 | 0.0125 |
| 2 | 0.0217 | 0.0138 |
| 3 | 0.1064 | 0.1018 |
| 4 | 0.0817 | 0.0786 |
| 5 | 0.2022 | 0.2200 |
| 6 | 0.1106 | 0.1125 |
| 7 | 0.1850 | 0.2058 |
| 8 | 0.0788 | 0.0777 |
| 9 | 0.1002 | 0.1053 |
| 10+ | 0.0958 | 0.0720 |

| Event | Forecast | Actual |
|---|---|---|
| A team is shut out | 0.1006 | 0.0989 |
| 7+ total goals | 0.4606 | 0.4609 |
| Goes past regulation | NA | 0.2249 |
| Average total goals | 6.2842 | 6.2374 |
| Over 5.5 (forecast = average chance) | 0.5712 | 0.5733 |
| Over 6.5 (forecast = average chance) | 0.4606 | 0.4609 |
| Games the model leans under 5.5 | 0.1637 | NA |
| Games the model leans under 6.5 | 0.7143 | NA |

## 4. By games played so far (win log loss, all seasons)

How the season-to-date stats do early on. Feeds Fix 6.

| Fewer team GP | Games | Model | Baseline | Diff | SE |
|---|---|---|---|---|---|
| 1-4 | 332 | 0.6900 | 0.6891 | 0.0009 | 0.0271 |
| 5-9 | 409 | 0.6778 | 0.6891 | -0.0113 | 0.0153 |
| 10-29 | 1616 | 0.6722 | 0.6947 | -0.0225 | 0.0063 |
| 30+ | 3417 | 0.6654 | 0.6890 | -0.0236 | 0.0038 |

## 5. Assumed #1 goalie vs the goalie who actually started

Negative = knowing the real starter helps. This is the cost of locking a pick on an assumed goalie (Fix 3).

| Split | Score | Games | Actual - assumed | SE |
|---|---|---|---|---|
| tuning | win log loss | 3676 | -0.0006 | 0.0007 |
| tuning | exact-total log loss | 3676 | 0.0011 | 0.0011 |
| held-out | win log loss | 1226 | -0.0011 | 0.0014 |
| held-out | exact-total log loss | 1226 | -0.0039 | 0.0024 |

## 6. Parameters, one at a time

Each row moves one parameter, everything else at the live value. Diff = change in the judged score vs live (negative = better), with its standard error. Rule set before running: suggest a change only if the best tuning value also beats live on the held-out season by more than 2 SE. The backup-goalie rows use the goalie who actually started (otherwise no backup ever plays). Moving one parameter at a time can't separate parameters that push the same way. **No live parameter was changed.**

| Parameter | Value | Judged on | Tuning diff | SE | Held-out diff | SE |
|---|---|---|---|---|---|---|
| gamma_shape | 6 | exact-total log loss | 0.0581 | 0.0037 | 0.0630 | 0.0065 |
| gamma_shape | 10 | exact-total log loss | 0.0297 | 0.0026 | 0.0340 | 0.0046 |
| gamma_shape | 18 | exact-total log loss | 0.0153 | 0.0017 | 0.0164 | 0.0029 |
| gamma_shape | 30 | exact-total log loss | 0.0086 | 0.0012 | 0.0080 | 0.0022 |
| gamma_shape | 60 | exact-total log loss | 0.0040 | 0.0009 | 0.0017 | 0.0017 |
| gamma_shape | Poisson (live) | exact-total log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| b2b_off | 0.9 | win log loss | -0.0005 | 0.0002 | -0.0002 | 0.0004 |
| b2b_off | 0.94 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| b2b_off | 0.97 | win log loss | 0.0003 | 0.0002 | 0.0003 | 0.0003 |
| b2b_off | 1 | win log loss | 0.0008 | 0.0003 | 0.0005 | 0.0006 |
| b2b_def | 1 | win log loss | 0.0006 | 0.0002 | 0.0003 | 0.0004 |
| b2b_def | 1.02 | win log loss | 0.0003 | 0.0001 | 0.0000 | 0.0002 |
| b2b_def | 1.04 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| b2b_def | 1.06 | win log loss | -0.0003 | 0.0001 | -0.0000 | 0.0002 |
| home_ice | 0 | win log loss | 0.0018 | 0.0008 | 0.0001 | 0.0014 |
| home_ice | 0.02 | win log loss | 0.0006 | 0.0004 | -0.0001 | 0.0006 |
| home_ice | 0.035 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| home_ice | 0.05 | win log loss | -0.0001 | 0.0004 | 0.0009 | 0.0006 |
| other_goals | 0 | exact-total log loss | 0.0373 | 0.0051 | 0.0756 | 0.0089 |
| other_goals | 0.5 | exact-total log loss | 0.0057 | 0.0025 | 0.0266 | 0.0046 |
| other_goals | 1 (live) | exact-total log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| other_goals | 1.5 | exact-total log loss | 0.0179 | 0.0024 | -0.0020 | 0.0043 |
| ot_xg_weight | 0 | win log loss | -0.0001 | 0.0002 | 0.0001 | 0.0003 |
| ot_xg_weight | 0.3 | win log loss | -0.0001 | 0.0001 | 0.0000 | 0.0002 |
| ot_xg_weight | 0.6 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| ot_xg_weight | 0.9 | win log loss | 0.0001 | 0.0001 | -0.0000 | 0.0002 |
| starter_prior | 15 | win log loss | 0.0008 | 0.0006 | 0.0021 | 0.0010 |
| starter_prior | 30 | win log loss | 0.0003 | 0.0003 | 0.0008 | 0.0006 |
| starter_prior | 60 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| starter_prior | 100 | win log loss | -0.0002 | 0.0002 | -0.0006 | 0.0004 |
| backup_prior | 20 | win log loss | 0.0004 | 0.0004 | 0.0010 | 0.0007 |
| backup_prior | 40 | win log loss | 0.0001 | 0.0002 | 0.0004 | 0.0003 |
| backup_prior | 60 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| backup_prior | 100 | win log loss | -0.0001 | 0.0002 | -0.0002 | 0.0003 |
| backup_mean | 0 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| backup_mean | -0.18 | win log loss | -0.0004 | 0.0004 | -0.0011 | 0.0008 |
| backup_mean | -0.3 | win log loss | -0.0001 | 0.0007 | -0.0013 | 0.0013 |
| backup_drag | 0 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| backup_drag | -0.1 | win log loss | -0.0003 | 0.0004 | -0.0008 | 0.0007 |
| backup_drag | -0.2 | win log loss | -0.0001 | 0.0007 | -0.0013 | 0.0013 |
| prev_season | 0 | win log loss | 0.0006 | 0.0008 | -0.0013 | 0.0011 |
| prev_season | 0.5 | win log loss | -0.0002 | 0.0003 | -0.0006 | 0.0005 |
| prev_season | 1 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| p1_share | 0.27 | 1st-period goals log loss | 0.0012 | 0.0022 | 0.0083 | 0.0037 |
| p1_share | 0.3 (live) | 1st-period goals log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| p1_share | 0.33 | 1st-period goals log loss | 0.0144 | 0.0020 | 0.0072 | 0.0034 |
| f10_share | 0.42 | goal in first 10 log loss | 0.0029 | 0.0016 | 0.0080 | 0.0027 |
| f10_share | 0.48 (live) | goal in first 10 log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| f10_share | 0.54 | goal in first 10 log loss | 0.0056 | 0.0015 | -0.0002 | 0.0025 |

### Recommendation per parameter

| Parameter | Live | Best on tuning | Recommendation |
|---|---|---|---|
| gamma_shape | 1e+06 | Poisson | Keep: nothing beat the live value on the tuning seasons. |
| b2b_off | 0.94 | 0.9 | Weak: 0.9 was a little better on both, but within noise. Keep. |
| b2b_def | 1.04 | 1.06 | Weak: 1.06 was a little better on both, but within noise. Keep. |
| home_ice | 0.035 | 0.05 | Keep: 0.05 won on tuning but not on the held-out season. |
| other_goals | 1 | 1 | Keep: nothing beat the live value on the tuning seasons. |
| ot_xg_weight | 0.6 | 0.3 | Keep: 0.3 won on tuning but not on the held-out season. |
| starter_prior | 60 | 100 | Weak: 100 was a little better on both, but within noise. Keep. |
| backup_prior | 60 | 100 | Weak: 100 was a little better on both, but within noise. Keep. |
| backup_mean | 0 | -0.18 | Weak: -0.18 was a little better on both, but within noise. Keep. |
| backup_drag | 0 | -0.1 | Weak: -0.1 was a little better on both, but within noise. Keep. |
| prev_season | 1 | 0.5 | Weak: 0.5 was a little better on both, but within noise. Keep. |
| p1_share | 0.3 | 0.3 | Keep: nothing beat the live value on the tuning seasons. |
| f10_share | 0.48 | 0.48 | Keep: nothing beat the live value on the tuning seasons. |

Not tested here: the 3-point edge floor and the 35% model floor. They choose bets against prices, and there are no free historical DraftKings prices, so they can only be judged on the nights the site has saved lines (see section 7 and the CLV log).

## 7. Against DraftKings (nights with saved lines)

250 priced outcomes. This is far too few to say anything; it's here so it grows over the season.

| Market | Games | Model log loss | DK no-vig log loss |
|---|---|---|---|
| ML | 125 | 0.6996 | 0.6953 |
| Total 5.5 | 26 | 0.6885 | 0.6799 |
| Total 6.5 | 99 | 0.6931 | 0.6883 |
