# Backtest results

Run 2026-12-30 · 10,000 sims per game · tuning seasons 2022-23, 2023-24, 2024-25 · held-out 2025-26 · current 2026-27 to date · games where both teams had 5+ prior games.

Every game is rebuilt from season-to-date MoneyPuck data as of that morning, with the #1 goalie by games played so far (what the site assumes before a starter is confirmed). Lower loss is better.

## 1. Model vs a plain baseline

Baseline = league average from the last season of games: home win rate for the winner, and the league total-goals distribution for totals. No team info at all.

| Split | Score | Games | Model | Baseline | Diff | SE | Verdict |
|---|---|---|---|---|---|---|---|
| tuning | win log loss | 3676 | 0.6670 | 0.6894 | -0.0224 | 0.0041 | model better |
| tuning | win Brier | 3676 | 0.2372 | 0.2481 | -0.0109 | 0.0019 | model better |
| tuning | O/U 5.5 log loss | 3676 | 0.6848 | 0.6832 | 0.0016 | 0.0026 | no clear difference |
| tuning | O/U 6.5 log loss | 3676 | 0.6912 | 0.6884 | 0.0028 | 0.0026 | no clear difference |
| tuning | exact-total log loss | 3676 | 2.1824 | 2.1759 | 0.0065 | 0.0039 | no clear difference |
| tuning | 1st-period goals log loss | 3676 | 1.3687 | 1.3663 | 0.0024 | 0.0020 | no clear difference |
| tuning | goal in first 10 log loss | 3676 | 0.6790 | 0.6808 | -0.0018 | 0.0010 | no clear difference |
| held-out | win log loss | 1226 | 0.6851 | 0.6941 | -0.0090 | 0.0053 | no clear difference |
| held-out | win Brier | 1226 | 0.2460 | 0.2505 | -0.0045 | 0.0025 | no clear difference |
| held-out | O/U 5.5 log loss | 1226 | 0.6828 | 0.6835 | -0.0006 | 0.0042 | no clear difference |
| held-out | O/U 6.5 log loss | 1226 | 0.6919 | 0.6938 | -0.0019 | 0.0042 | no clear difference |
| held-out | exact-total log loss | 1226 | 2.1623 | 2.1627 | -0.0004 | 0.0064 | no clear difference |
| held-out | 1st-period goals log loss | 1226 | 1.3670 | 1.3701 | -0.0030 | 0.0035 | no clear difference |
| held-out | goal in first 10 log loss | 1226 | 0.6762 | 0.6779 | -0.0017 | 0.0017 | no clear difference |
| current | win log loss | 540 | 0.6616 | 0.6920 | -0.0304 | 0.0122 | model better |
| current | win Brier | 540 | 0.2351 | 0.2494 | -0.0143 | 0.0056 | model better |
| current | O/U 5.5 log loss | 540 | 0.6796 | 0.6746 | 0.0050 | 0.0067 | no clear difference |
| current | O/U 6.5 log loss | 540 | 0.6961 | 0.6942 | 0.0019 | 0.0068 | no clear difference |
| current | exact-total log loss | 540 | 2.1891 | 2.1802 | 0.0089 | 0.0112 | no clear difference |
| current | 1st-period goals log loss | 540 | 1.3619 | 1.3598 | 0.0021 | 0.0056 | no clear difference |
| current | goal in first 10 log loss | 540 | 0.6654 | 0.6641 | 0.0013 | 0.0027 | no clear difference |

## 2. Calibration, held-out season: Home win chance

Forecast vs what happened, by bucket.

| Bucket | Games | Forecast | Actual |
|---|---|---|---|
| 25-30% | 5 | 0.2815 | 0.0000 |
| 30-35% | 18 | 0.3313 | 0.4444 |
| 35-40% | 50 | 0.3805 | 0.4400 |
| 40-45% | 125 | 0.4275 | 0.4400 |
| 45-50% | 195 | 0.4761 | 0.4462 |
| 50-55% | 283 | 0.5268 | 0.5371 |
| 55-60% | 242 | 0.5740 | 0.5455 |
| 60-65% | 172 | 0.6231 | 0.5581 |
| 65-70% | 89 | 0.6709 | 0.6629 |
| 70-75% | 32 | 0.7162 | 0.5625 |
| 75-80% | 10 | 0.7682 | 0.9000 |

## 2. Calibration, held-out season: Over 5.5 chance

Forecast vs what happened, by bucket.

| Bucket | Games | Forecast | Actual |
|---|---|---|---|
| 25-30% | 1 | 0.2975 | 1.0000 |
| 30-35% | 2 | 0.3427 | 0.5000 |
| 35-40% | 21 | 0.3747 | 0.4286 |
| 40-45% | 69 | 0.4312 | 0.4348 |
| 45-50% | 163 | 0.4797 | 0.6196 |
| 50-55% | 299 | 0.5253 | 0.5552 |
| 55-60% | 352 | 0.5759 | 0.5511 |
| 60-65% | 211 | 0.6226 | 0.6256 |
| 65-70% | 90 | 0.6684 | 0.6778 |
| 70-75% | 16 | 0.7159 | 0.5625 |
| 75-80% | 2 | 0.7555 | 1.0000 |

## 3. Goal-total distribution, all seasons

Share of games with each final total (shootout winner counts as a goal, like the books).

| Total | Forecast | Actual |
|---|---|---|
| 0 | 0.0000 | 0.0000 |
| 1 | 0.0168 | 0.0125 |
| 2 | 0.0217 | 0.0138 |
| 3 | 0.1061 | 0.1018 |
| 4 | 0.0814 | 0.0786 |
| 5 | 0.2015 | 0.2200 |
| 6 | 0.1105 | 0.1125 |
| 7 | 0.1846 | 0.2058 |
| 8 | 0.0791 | 0.0777 |
| 9 | 0.1005 | 0.1053 |
| 10+ | 0.0971 | 0.0720 |

| Event | Forecast | Actual |
|---|---|---|
| A team is shut out | 0.1008 | 0.0989 |
| 7+ total goals | 0.4621 | 0.4609 |
| Goes past regulation | NA | 0.2249 |
| Average total goals | 6.2955 | 6.2374 |
| Over 5.5 (forecast = average chance) | 0.5725 | 0.5733 |
| Over 6.5 (forecast = average chance) | 0.4621 | 0.4609 |
| Games the model leans under 5.5 | 0.1810 | NA |
| Games the model leans under 6.5 | 0.6893 | NA |

## 4. By games played so far (win log loss, all seasons)

How the season-to-date stats do early on. Feeds Fix 6.

| Fewer team GP | Games | Model | Baseline | Diff | SE |
|---|---|---|---|---|---|
| 1-4 | 332 | 0.6735 | 0.6891 | -0.0156 | 0.0243 |
| 5-9 | 409 | 0.6816 | 0.6891 | -0.0074 | 0.0147 |
| 10-29 | 1616 | 0.6754 | 0.6947 | -0.0193 | 0.0061 |
| 30+ | 3417 | 0.6669 | 0.6890 | -0.0221 | 0.0040 |

## 5. Assumed #1 goalie vs the goalie who actually started

Negative = knowing the real starter helps. This is the cost of locking a pick on an assumed goalie (Fix 3).

| Split | Score | Games | Actual - assumed | SE |
|---|---|---|---|---|
| tuning | win log loss | 3676 | -0.0001 | 0.0015 |
| tuning | exact-total log loss | 3676 | 0.0074 | 0.0022 |
| held-out | win log loss | 1226 | -0.0016 | 0.0027 |
| held-out | exact-total log loss | 1226 | -0.0037 | 0.0040 |

## 6. Parameters, one at a time

Each row moves one parameter, everything else at the live value. Diff = change in the judged score vs live (negative = better), with its standard error. Rule set before running: suggest a change only if the best tuning value also beats live on the held-out season by more than 2 SE. The backup-goalie rows use the goalie who actually started (otherwise no backup ever plays). Moving one parameter at a time can't separate parameters that push the same way. **No live parameter was changed.**

| Parameter | Value | Judged on | Tuning diff | SE | Held-out diff | SE |
|---|---|---|---|---|---|---|
| gamma_shape | 6 | exact-total log loss | 0.0576 | 0.0037 | 0.0631 | 0.0064 |
| gamma_shape | 10 | exact-total log loss | 0.0303 | 0.0026 | 0.0326 | 0.0044 |
| gamma_shape | 18 | exact-total log loss | 0.0155 | 0.0017 | 0.0167 | 0.0029 |
| gamma_shape | 30 | exact-total log loss | 0.0082 | 0.0012 | 0.0087 | 0.0022 |
| gamma_shape | 60 | exact-total log loss | 0.0036 | 0.0009 | 0.0029 | 0.0017 |
| gamma_shape | Poisson (live) | exact-total log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| b2b_off | 0.9 | win log loss | -0.0003 | 0.0002 | -0.0002 | 0.0004 |
| b2b_off | 0.94 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| b2b_off | 0.97 | win log loss | 0.0004 | 0.0002 | 0.0001 | 0.0003 |
| b2b_off | 1 | win log loss | 0.0009 | 0.0003 | 0.0003 | 0.0006 |
| b2b_def | 1 | win log loss | 0.0006 | 0.0002 | 0.0002 | 0.0004 |
| b2b_def | 1.02 | win log loss | 0.0003 | 0.0001 | -0.0001 | 0.0002 |
| b2b_def | 1.04 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| b2b_def | 1.06 | win log loss | -0.0002 | 0.0001 | -0.0002 | 0.0002 |
| home_ice | 0 | win log loss | 0.0013 | 0.0008 | -0.0004 | 0.0015 |
| home_ice | 0.02 | win log loss | 0.0005 | 0.0004 | -0.0006 | 0.0006 |
| home_ice | 0.035 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| home_ice | 0.05 | win log loss | 0.0003 | 0.0004 | 0.0009 | 0.0006 |
| other_goals | 0 | exact-total log loss | 0.0540 | 0.0059 | 0.0835 | 0.0104 |
| other_goals | 0.5 | exact-total log loss | 0.0098 | 0.0029 | 0.0241 | 0.0051 |
| other_goals | 1 (live) | exact-total log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| other_goals | 1.5 | exact-total log loss | 0.0207 | 0.0027 | 0.0084 | 0.0048 |
| ot_xg_weight | 0 | win log loss | 0.0001 | 0.0002 | 0.0001 | 0.0003 |
| ot_xg_weight | 0.3 | win log loss | 0.0000 | 0.0001 | 0.0000 | 0.0002 |
| ot_xg_weight | 0.6 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| ot_xg_weight | 0.9 | win log loss | 0.0000 | 0.0001 | 0.0000 | 0.0002 |
| starter_prior | 5 | win log loss | 0.0041 | 0.0007 | 0.0047 | 0.0013 |
| starter_prior | 15 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| starter_prior | 30 | win log loss | -0.0018 | 0.0005 | -0.0018 | 0.0009 |
| starter_prior | 60 | win log loss | -0.0027 | 0.0008 | -0.0028 | 0.0015 |
| backup_prior | 10 | win log loss | 0.0013 | 0.0004 | 0.0022 | 0.0007 |
| backup_prior | 20 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| backup_prior | 40 | win log loss | -0.0008 | 0.0003 | -0.0015 | 0.0006 |
| backup_mean | 0 | win log loss | -0.0006 | 0.0004 | 0.0005 | 0.0008 |
| backup_mean | -0.18 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| backup_mean | -0.3 | win log loss | 0.0005 | 0.0003 | -0.0000 | 0.0005 |
| backup_drag | 0 | win log loss | -0.0004 | 0.0004 | 0.0004 | 0.0007 |
| backup_drag | -0.1 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| backup_drag | -0.2 | win log loss | 0.0005 | 0.0004 | 0.0000 | 0.0006 |
| p1_share | 0.27 | 1st-period goals log loss | 0.0017 | 0.0022 | 0.0054 | 0.0037 |
| p1_share | 0.3 (live) | 1st-period goals log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| p1_share | 0.33 | 1st-period goals log loss | 0.0141 | 0.0020 | 0.0100 | 0.0035 |
| f10_share | 0.42 | goal in first 10 log loss | 0.0030 | 0.0016 | 0.0068 | 0.0027 |
| f10_share | 0.48 (live) | goal in first 10 log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| f10_share | 0.54 | goal in first 10 log loss | 0.0054 | 0.0015 | 0.0017 | 0.0026 |

### Recommendation per parameter

| Parameter | Live | Best on tuning | Recommendation |
|---|---|---|---|
| gamma_shape | 1e+06 | Poisson | Keep: nothing beat the live value on the tuning seasons. |
| b2b_off | 0.94 | 0.9 | Weak: 0.9 was a little better on both, but within noise. Keep. |
| b2b_def | 1.04 | 1.06 | Weak: 1.06 was a little better on both, but within noise. Keep. |
| home_ice | 0.035 | 0.035 | Keep: nothing beat the live value on the tuning seasons. |
| other_goals | 1 | 1 | Keep: nothing beat the live value on the tuning seasons. |
| ot_xg_weight | 0.6 | 0.6 | Keep: nothing beat the live value on the tuning seasons. |
| starter_prior | 15 | 60 | Weak: 60 was a little better on both, but within noise. Keep. |
| backup_prior | 20 | 40 | Evidence for 40: better on tuning and on the held-out season by more than 2 SE. Your call. |
| backup_mean | -0.18 | 0 | Keep: 0 won on tuning but not on the held-out season. |
| backup_drag | -0.1 | 0 | Keep: 0 won on tuning but not on the held-out season. |
| p1_share | 0.3 | 0.3 | Keep: nothing beat the live value on the tuning seasons. |
| f10_share | 0.48 | 0.48 | Keep: nothing beat the live value on the tuning seasons. |

Not tested here: the 3-point edge floor and the 35% model floor. They choose bets against prices, and there are no free historical DraftKings prices, so they can only be judged on the nights the site has saved lines (see section 7 and the CLV log).

## 7. Against DraftKings (nights with saved lines)

250 priced outcomes. This is far too few to say anything; it's here so it grows over the season.

| Market | Games | Model log loss | DK no-vig log loss |
|---|---|---|---|
| ML | 125 | 0.7076 | 0.6953 |
| Total 5.5 | 26 | 0.7022 | 0.6799 |
| Total 6.5 | 99 | 0.6996 | 0.6883 |
