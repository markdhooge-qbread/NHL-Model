# Backtest results

Run 2026-12-24 · 10,000 sims per game · tuning seasons 2022-23, 2023-24, 2024-25 · held-out 2025-26 · current 2026-27 to date · games where both teams had 5+ prior games.

Every game is rebuilt from season-to-date MoneyPuck data as of that morning, with the #1 goalie by games played so far (what the site assumes before a starter is confirmed). Lower loss is better.

## 1. Model vs a plain baseline

Baseline = league average from the last season of games: home win rate for the winner, and the league total-goals distribution for totals. No team info at all.

| Split | Score | Games | Model | Baseline | Diff | SE | Verdict |
|---|---|---|---|---|---|---|---|
| tuning | win log loss | 3676 | 0.6676 | 0.6894 | -0.0218 | 0.0042 | model better |
| tuning | win Brier | 3676 | 0.2375 | 0.2481 | -0.0106 | 0.0020 | model better |
| tuning | O/U 5.5 log loss | 3676 | 0.6860 | 0.6832 | 0.0028 | 0.0027 | no clear difference |
| tuning | O/U 6.5 log loss | 3676 | 0.6920 | 0.6884 | 0.0037 | 0.0027 | no clear difference |
| tuning | exact-total log loss | 3676 | 2.1845 | 2.1759 | 0.0086 | 0.0040 | baseline better |
| tuning | 1st-period goals log loss | 3676 | 1.3685 | 1.3663 | 0.0023 | 0.0020 | no clear difference |
| tuning | goal in first 10 log loss | 3676 | 0.6790 | 0.6808 | -0.0018 | 0.0011 | no clear difference |
| held-out | win log loss | 1226 | 0.6852 | 0.6941 | -0.0088 | 0.0053 | no clear difference |
| held-out | win Brier | 1226 | 0.2460 | 0.2505 | -0.0044 | 0.0026 | no clear difference |
| held-out | O/U 5.5 log loss | 1226 | 0.6837 | 0.6835 | 0.0003 | 0.0042 | no clear difference |
| held-out | O/U 6.5 log loss | 1226 | 0.6929 | 0.6938 | -0.0009 | 0.0043 | no clear difference |
| held-out | exact-total log loss | 1226 | 2.1664 | 2.1627 | 0.0037 | 0.0065 | no clear difference |
| held-out | 1st-period goals log loss | 1226 | 1.3667 | 1.3701 | -0.0033 | 0.0035 | no clear difference |
| held-out | goal in first 10 log loss | 1226 | 0.6764 | 0.6779 | -0.0015 | 0.0017 | no clear difference |
| current | win log loss | 515 | 0.6601 | 0.6929 | -0.0328 | 0.0128 | model better |
| current | win Brier | 515 | 0.2344 | 0.2499 | -0.0155 | 0.0059 | model better |
| current | O/U 5.5 log loss | 515 | 0.6771 | 0.6725 | 0.0046 | 0.0069 | no clear difference |
| current | O/U 6.5 log loss | 515 | 0.6978 | 0.6947 | 0.0031 | 0.0070 | no clear difference |
| current | exact-total log loss | 515 | 2.1960 | 2.1854 | 0.0106 | 0.0115 | no clear difference |
| current | 1st-period goals log loss | 515 | 1.3612 | 1.3590 | 0.0022 | 0.0058 | no clear difference |
| current | goal in first 10 log loss | 515 | 0.6635 | 0.6628 | 0.0006 | 0.0028 | no clear difference |

## 2. Calibration, held-out season: Home win chance

Forecast vs what happened, by bucket.

| Bucket | Games | Forecast | Actual |
|---|---|---|---|
| 25-30% | 5 | 0.2780 | 0.0000 |
| 30-35% | 24 | 0.3324 | 0.5000 |
| 35-40% | 55 | 0.3816 | 0.4182 |
| 40-45% | 130 | 0.4265 | 0.4769 |
| 45-50% | 204 | 0.4746 | 0.4657 |
| 50-55% | 301 | 0.5258 | 0.5116 |
| 55-60% | 222 | 0.5747 | 0.5541 |
| 60-65% | 167 | 0.6235 | 0.5808 |
| 65-70% | 78 | 0.6727 | 0.6282 |
| 70-75% | 27 | 0.7175 | 0.5926 |
| 75-80% | 8 | 0.7646 | 0.8750 |

## 2. Calibration, held-out season: Over 5.5 chance

Forecast vs what happened, by bucket.

| Bucket | Games | Forecast | Actual |
|---|---|---|---|
| 30-35% | 8 | 0.3366 | 0.6250 |
| 35-40% | 14 | 0.3764 | 0.3571 |
| 40-45% | 73 | 0.4297 | 0.4932 |
| 45-50% | 172 | 0.4799 | 0.5872 |
| 50-55% | 307 | 0.5256 | 0.5440 |
| 55-60% | 333 | 0.5746 | 0.5886 |
| 60-65% | 216 | 0.6224 | 0.5880 |
| 65-70% | 79 | 0.6700 | 0.6709 |
| 70-75% | 22 | 0.7147 | 0.6364 |
| 75-80% | 2 | 0.7587 | 1.0000 |

## 3. Goal-total distribution, all seasons

Share of games with each final total (shootout winner counts as a goal, like the books).

| Total | Forecast | Actual |
|---|---|---|
| 0 | 0.0000 | 0.0000 |
| 1 | 0.0170 | 0.0126 |
| 2 | 0.0219 | 0.0138 |
| 3 | 0.1069 | 0.1019 |
| 4 | 0.0818 | 0.0785 |
| 5 | 0.2018 | 0.2195 |
| 6 | 0.1104 | 0.1124 |
| 7 | 0.1842 | 0.2058 |
| 8 | 0.0788 | 0.0777 |
| 9 | 0.1000 | 0.1058 |
| 10+ | 0.0965 | 0.0720 |

| Event | Forecast | Actual |
|---|---|---|
| A team is shut out | 0.1016 | 0.0989 |
| 7+ total goals | 0.4603 | 0.4613 |
| Goes past regulation | NA | 0.2248 |
| Average total goals | 6.2849 | 6.2391 |
| Over 5.5 (forecast = average chance) | 0.5707 | 0.5737 |
| Over 6.5 (forecast = average chance) | 0.4603 | 0.4613 |
| Games the model leans under 5.5 | 0.1918 | NA |
| Games the model leans under 6.5 | 0.6961 | NA |

## 4. By games played so far (win log loss, all seasons)

How the season-to-date stats do early on. Feeds Fix 6.

| Fewer team GP | Games | Model | Baseline | Diff | SE |
|---|---|---|---|---|---|
| 1-4 | 332 | 0.6886 | 0.6891 | -0.0005 | 0.0264 |
| 5-9 | 409 | 0.6853 | 0.6891 | -0.0037 | 0.0150 |
| 10-29 | 1616 | 0.6755 | 0.6947 | -0.0192 | 0.0063 |
| 30+ | 3392 | 0.6669 | 0.6891 | -0.0222 | 0.0041 |

## 5. Assumed #1 goalie vs the goalie who actually started

Negative = knowing the real starter helps. This is the cost of locking a pick on an assumed goalie (Fix 3).

| Split | Score | Games | Actual - assumed | SE |
|---|---|---|---|---|
| tuning | win log loss | 3676 | -0.0004 | 0.0015 |
| tuning | exact-total log loss | 3676 | 0.0058 | 0.0023 |
| held-out | win log loss | 1226 | -0.0018 | 0.0027 |
| held-out | exact-total log loss | 1226 | -0.0054 | 0.0043 |

## 6. Parameters, one at a time

Each row moves one parameter, everything else at the live value. Diff = change in the judged score vs live (negative = better), with its standard error. Rule set before running: suggest a change only if the best tuning value also beats live on the held-out season by more than 2 SE. The backup-goalie rows use the goalie who actually started (otherwise no backup ever plays). Moving one parameter at a time can't separate parameters that push the same way. **No live parameter was changed.**

| Parameter | Value | Judged on | Tuning diff | SE | Held-out diff | SE |
|---|---|---|---|---|---|---|
| gamma_shape | 6 | exact-total log loss | 0.0567 | 0.0037 | 0.0596 | 0.0068 |
| gamma_shape | 10 | exact-total log loss | 0.0294 | 0.0026 | 0.0313 | 0.0047 |
| gamma_shape | 18 | exact-total log loss | 0.0134 | 0.0018 | 0.0117 | 0.0031 |
| gamma_shape | 30 | exact-total log loss | 0.0074 | 0.0012 | 0.0051 | 0.0023 |
| gamma_shape | 60 | exact-total log loss | 0.0029 | 0.0009 | 0.0019 | 0.0017 |
| gamma_shape | Poisson (live) | exact-total log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| b2b_off | 0.9 | win log loss | -0.0004 | 0.0002 | -0.0000 | 0.0004 |
| b2b_off | 0.94 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| b2b_off | 0.97 | win log loss | 0.0004 | 0.0002 | 0.0000 | 0.0003 |
| b2b_off | 1 | win log loss | 0.0009 | 0.0003 | 0.0006 | 0.0006 |
| b2b_def | 1 | win log loss | 0.0007 | 0.0002 | 0.0004 | 0.0004 |
| b2b_def | 1.02 | win log loss | 0.0003 | 0.0001 | 0.0002 | 0.0002 |
| b2b_def | 1.04 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| b2b_def | 1.06 | win log loss | -0.0001 | 0.0001 | -0.0002 | 0.0002 |
| home_ice | 0 | win log loss | 0.0018 | 0.0008 | 0.0003 | 0.0014 |
| home_ice | 0.02 | win log loss | 0.0004 | 0.0004 | -0.0001 | 0.0006 |
| home_ice | 0.035 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| home_ice | 0.05 | win log loss | -0.0001 | 0.0004 | 0.0007 | 0.0006 |
| other_goals | 0 | exact-total log loss | 0.0415 | 0.0052 | 0.0633 | 0.0091 |
| other_goals | 0.5 | exact-total log loss | 0.0070 | 0.0026 | 0.0156 | 0.0047 |
| other_goals | 1 (live) | exact-total log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| other_goals | 1.5 | exact-total log loss | 0.0153 | 0.0024 | 0.0035 | 0.0044 |
| ot_xg_weight | 0 | win log loss | 0.0001 | 0.0002 | 0.0002 | 0.0003 |
| ot_xg_weight | 0.3 | win log loss | 0.0000 | 0.0001 | 0.0001 | 0.0002 |
| ot_xg_weight | 0.6 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| ot_xg_weight | 0.9 | win log loss | 0.0000 | 0.0001 | -0.0000 | 0.0002 |
| starter_prior | 5 | win log loss | 0.0043 | 0.0007 | 0.0043 | 0.0013 |
| starter_prior | 15 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| starter_prior | 30 | win log loss | -0.0017 | 0.0005 | -0.0013 | 0.0009 |
| starter_prior | 60 | win log loss | -0.0026 | 0.0008 | -0.0026 | 0.0015 |
| backup_prior | 10 | win log loss | 0.0017 | 0.0004 | 0.0022 | 0.0007 |
| backup_prior | 20 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| backup_prior | 40 | win log loss | -0.0006 | 0.0003 | -0.0014 | 0.0006 |
| backup_mean | 0 | win log loss | -0.0003 | 0.0005 | 0.0008 | 0.0008 |
| backup_mean | -0.18 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| backup_mean | -0.3 | win log loss | 0.0007 | 0.0003 | -0.0000 | 0.0005 |
| backup_drag | 0 | win log loss | -0.0002 | 0.0004 | 0.0008 | 0.0006 |
| backup_drag | -0.1 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| backup_drag | -0.2 | win log loss | 0.0008 | 0.0004 | -0.0002 | 0.0006 |
| p1_share | 0.27 | 1st-period goals log loss | 0.0024 | 0.0022 | 0.0059 | 0.0038 |
| p1_share | 0.3 (live) | 1st-period goals log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| p1_share | 0.33 | 1st-period goals log loss | 0.0137 | 0.0020 | 0.0100 | 0.0035 |
| f10_share | 0.42 | goal in first 10 log loss | 0.0033 | 0.0016 | 0.0070 | 0.0027 |
| f10_share | 0.48 (live) | goal in first 10 log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| f10_share | 0.54 | goal in first 10 log loss | 0.0051 | 0.0015 | 0.0010 | 0.0026 |

### Recommendation per parameter

| Parameter | Live | Best on tuning | Recommendation |
|---|---|---|---|
| gamma_shape | 1e+06 | Poisson | Keep: nothing beat the live value on the tuning seasons. |
| b2b_off | 0.94 | 0.9 | Weak: 0.9 was a little better on both, but within noise. Keep. |
| b2b_def | 1.04 | 1.06 | Weak: 1.06 was a little better on both, but within noise. Keep. |
| home_ice | 0.035 | 0.05 | Keep: 0.05 won on tuning but not on the held-out season. |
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

200 priced outcomes. This is far too few to say anything; it's here so it grows over the season.

| Market | Games | Model log loss | DK no-vig log loss |
|---|---|---|---|
| ML | 100 | 0.7094 | 0.6969 |
| Total 5.5 | 23 | 0.7054 | 0.6779 |
| Total 6.5 | 77 | 0.7080 | 0.6893 |
