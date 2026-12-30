# Backtest results

Run 2026-12-30 · 10,000 sims per game · tuning seasons 2022-23, 2023-24, 2024-25 · held-out 2025-26 · current 2026-27 to date · games where both teams had 5+ prior games.

Every game is rebuilt from season-to-date MoneyPuck data as of that morning, with the #1 goalie by games played so far (what the site assumes before a starter is confirmed). Lower loss is better.

## 1. Model vs a plain baseline

Baseline = league average from the last season of games: home win rate for the winner, and the league total-goals distribution for totals. No team info at all.

| Split | Score | Games | Model | Baseline | Diff | SE | Verdict |
|---|---|---|---|---|---|---|---|
| tuning | win log loss | 3676 | 0.6639 | 0.6894 | -0.0255 | 0.0040 | model better |
| tuning | win Brier | 3676 | 0.2358 | 0.2481 | -0.0124 | 0.0019 | model better |
| tuning | O/U 5.5 log loss | 3676 | 0.6844 | 0.6832 | 0.0012 | 0.0024 | no clear difference |
| tuning | O/U 6.5 log loss | 3676 | 0.6908 | 0.6884 | 0.0024 | 0.0024 | no clear difference |
| tuning | exact-total log loss | 3676 | 2.1816 | 2.1759 | 0.0057 | 0.0036 | no clear difference |
| tuning | 1st-period goals log loss | 3676 | 1.3673 | 1.3663 | 0.0010 | 0.0019 | no clear difference |
| tuning | goal in first 10 log loss | 3676 | 0.6795 | 0.6808 | -0.0013 | 0.0009 | no clear difference |
| held-out | win log loss | 1226 | 0.6839 | 0.6941 | -0.0102 | 0.0049 | model better |
| held-out | win Brier | 1226 | 0.2454 | 0.2505 | -0.0050 | 0.0024 | model better |
| held-out | O/U 5.5 log loss | 1226 | 0.6818 | 0.6835 | -0.0016 | 0.0041 | no clear difference |
| held-out | O/U 6.5 log loss | 1226 | 0.6916 | 0.6938 | -0.0022 | 0.0042 | no clear difference |
| held-out | exact-total log loss | 1226 | 2.1597 | 2.1627 | -0.0029 | 0.0065 | no clear difference |
| held-out | 1st-period goals log loss | 1226 | 1.3659 | 1.3701 | -0.0042 | 0.0033 | no clear difference |
| held-out | goal in first 10 log loss | 1226 | 0.6759 | 0.6779 | -0.0020 | 0.0016 | no clear difference |
| current | win log loss | 542 | 0.6590 | 0.6920 | -0.0330 | 0.0118 | model better |
| current | win Brier | 542 | 0.2339 | 0.2494 | -0.0155 | 0.0055 | model better |
| current | O/U 5.5 log loss | 542 | 0.6728 | 0.6741 | -0.0013 | 0.0054 | no clear difference |
| current | O/U 6.5 log loss | 542 | 0.6929 | 0.6943 | -0.0015 | 0.0053 | no clear difference |
| current | exact-total log loss | 542 | 2.1809 | 2.1811 | -0.0002 | 0.0099 | no clear difference |
| current | 1st-period goals log loss | 542 | 1.3589 | 1.3596 | -0.0007 | 0.0049 | no clear difference |
| current | goal in first 10 log loss | 542 | 0.6634 | 0.6635 | -0.0001 | 0.0022 | no clear difference |

## 2. Calibration, held-out season: Home win chance

Forecast vs what happened, by bucket.

| Bucket | Games | Forecast | Actual |
|---|---|---|---|
| 25-30% | 3 | 0.2818 | 0.0000 |
| 30-35% | 15 | 0.3309 | 0.4000 |
| 35-40% | 39 | 0.3791 | 0.3077 |
| 40-45% | 120 | 0.4288 | 0.5083 |
| 45-50% | 198 | 0.4764 | 0.4949 |
| 50-55% | 289 | 0.5259 | 0.4671 |
| 55-60% | 261 | 0.5735 | 0.5287 |
| 60-65% | 183 | 0.6194 | 0.6120 |
| 65-70% | 87 | 0.6715 | 0.6552 |
| 70-75% | 21 | 0.7197 | 0.7143 |
| 75-80% | 10 | 0.7736 | 0.7000 |

## 2. Calibration, held-out season: Over 5.5 chance

Forecast vs what happened, by bucket.

| Bucket | Games | Forecast | Actual |
|---|---|---|---|
| 25-30% | 1 | 0.2768 | 1.0000 |
| 30-35% | 9 | 0.3251 | 0.2222 |
| 35-40% | 31 | 0.3799 | 0.5806 |
| 40-45% | 77 | 0.4292 | 0.5325 |
| 45-50% | 207 | 0.4774 | 0.5362 |
| 50-55% | 340 | 0.5254 | 0.5676 |
| 55-60% | 323 | 0.5732 | 0.5449 |
| 60-65% | 174 | 0.6201 | 0.7184 |
| 65-70% | 54 | 0.6688 | 0.5556 |
| 70-75% | 10 | 0.7159 | 0.9000 |

## 3. Goal-total distribution, all seasons

Share of games with each final total (shootout winner counts as a goal, like the books).

| Total | Forecast | Actual |
|---|---|---|
| 0 | 0.0000 | 0.0000 |
| 1 | 0.0166 | 0.0125 |
| 2 | 0.0215 | 0.0138 |
| 3 | 0.1058 | 0.1018 |
| 4 | 0.0814 | 0.0786 |
| 5 | 0.2019 | 0.2199 |
| 6 | 0.1106 | 0.1124 |
| 7 | 0.1852 | 0.2059 |
| 8 | 0.0791 | 0.0777 |
| 9 | 0.1007 | 0.1053 |
| 10+ | 0.0963 | 0.0722 |

| Event | Forecast | Actual |
|---|---|---|
| A team is shut out | 0.0999 | 0.0988 |
| 7+ total goals | 0.4622 | 0.4611 |
| Goes past regulation | NA | 0.2248 |
| Average total goals | 6.2943 | 6.2384 |
| Over 5.5 (forecast = average chance) | 0.5728 | 0.5735 |
| Over 6.5 (forecast = average chance) | 0.4622 | 0.4611 |
| Games the model leans under 5.5 | 0.1510 | NA |
| Games the model leans under 6.5 | 0.7076 | NA |

## 4. By games played so far (win log loss, all seasons)

How the season-to-date stats do early on. Feeds Fix 6.

| Fewer team GP | Games | Model | Baseline | Diff | SE |
|---|---|---|---|---|---|
| 1-4 | 332 | 0.6754 | 0.6891 | -0.0137 | 0.0248 |
| 5-9 | 409 | 0.6744 | 0.6891 | -0.0147 | 0.0150 |
| 10-29 | 1616 | 0.6723 | 0.6947 | -0.0224 | 0.0062 |
| 30+ | 3419 | 0.6650 | 0.6890 | -0.0240 | 0.0037 |

## 5. Assumed #1 goalie vs the goalie who actually started

Negative = knowing the real starter helps. This is the cost of locking a pick on an assumed goalie (Fix 3).

| Split | Score | Games | Actual - assumed | SE |
|---|---|---|---|---|
| tuning | win log loss | 3676 | -0.0003 | 0.0007 |
| tuning | exact-total log loss | 3676 | 0.0012 | 0.0010 |
| held-out | win log loss | 1226 | -0.0013 | 0.0014 |
| held-out | exact-total log loss | 1226 | -0.0046 | 0.0023 |

## 6. Parameters, one at a time

Each row moves one parameter, everything else at the live value. Diff = change in the judged score vs live (negative = better), with its standard error. Rule set before running: suggest a change only if the best tuning value also beats live on the held-out season by more than 2 SE. The backup-goalie rows use the goalie who actually started (otherwise no backup ever plays). Moving one parameter at a time can't separate parameters that push the same way. **No live parameter was changed.**

| Parameter | Value | Judged on | Tuning diff | SE | Held-out diff | SE |
|---|---|---|---|---|---|---|
| gamma_shape | 6 | exact-total log loss | 0.0581 | 0.0037 | 0.0637 | 0.0063 |
| gamma_shape | 10 | exact-total log loss | 0.0301 | 0.0026 | 0.0351 | 0.0044 |
| gamma_shape | 18 | exact-total log loss | 0.0137 | 0.0018 | 0.0161 | 0.0029 |
| gamma_shape | 30 | exact-total log loss | 0.0088 | 0.0012 | 0.0082 | 0.0021 |
| gamma_shape | 60 | exact-total log loss | 0.0044 | 0.0009 | 0.0048 | 0.0016 |
| gamma_shape | Poisson (live) | exact-total log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| b2b_off | 0.9 | win log loss | -0.0004 | 0.0002 | -0.0002 | 0.0004 |
| b2b_off | 0.94 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| b2b_off | 0.97 | win log loss | 0.0003 | 0.0002 | 0.0003 | 0.0003 |
| b2b_off | 1 | win log loss | 0.0008 | 0.0003 | 0.0006 | 0.0006 |
| b2b_def | 1 | win log loss | 0.0006 | 0.0002 | 0.0004 | 0.0004 |
| b2b_def | 1.02 | win log loss | 0.0004 | 0.0001 | 0.0001 | 0.0002 |
| b2b_def | 1.04 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| b2b_def | 1.06 | win log loss | -0.0003 | 0.0001 | 0.0001 | 0.0002 |
| home_ice | 0 | win log loss | 0.0013 | 0.0008 | -0.0003 | 0.0015 |
| home_ice | 0.02 | win log loss | 0.0002 | 0.0004 | -0.0006 | 0.0007 |
| home_ice | 0.035 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| home_ice | 0.05 | win log loss | 0.0000 | 0.0004 | 0.0010 | 0.0006 |
| other_goals | 0 | exact-total log loss | 0.0480 | 0.0058 | 0.0934 | 0.0102 |
| other_goals | 0.5 | exact-total log loss | 0.0076 | 0.0028 | 0.0280 | 0.0050 |
| other_goals | 1 (live) | exact-total log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| other_goals | 1.5 | exact-total log loss | 0.0232 | 0.0027 | 0.0013 | 0.0048 |
| ot_xg_weight | 0 | win log loss | -0.0001 | 0.0002 | -0.0000 | 0.0003 |
| ot_xg_weight | 0.3 | win log loss | -0.0001 | 0.0001 | -0.0000 | 0.0002 |
| ot_xg_weight | 0.6 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| ot_xg_weight | 0.9 | win log loss | 0.0001 | 0.0001 | 0.0000 | 0.0002 |
| starter_prior | 15 | win log loss | 0.0011 | 0.0006 | 0.0022 | 0.0010 |
| starter_prior | 30 | win log loss | 0.0003 | 0.0003 | 0.0014 | 0.0006 |
| starter_prior | 60 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| starter_prior | 100 | win log loss | -0.0002 | 0.0002 | -0.0005 | 0.0004 |
| backup_prior | 20 | win log loss | 0.0002 | 0.0004 | 0.0009 | 0.0007 |
| backup_prior | 40 | win log loss | -0.0001 | 0.0002 | 0.0004 | 0.0003 |
| backup_prior | 60 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| backup_prior | 100 | win log loss | -0.0002 | 0.0002 | -0.0003 | 0.0003 |
| backup_mean | 0 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| backup_mean | -0.18 | win log loss | -0.0005 | 0.0004 | -0.0011 | 0.0008 |
| backup_mean | -0.3 | win log loss | -0.0003 | 0.0007 | -0.0013 | 0.0012 |
| backup_drag | 0 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| backup_drag | -0.1 | win log loss | -0.0006 | 0.0004 | -0.0007 | 0.0007 |
| backup_drag | -0.2 | win log loss | -0.0001 | 0.0007 | -0.0009 | 0.0013 |
| prev_season | 0 | win log loss | 0.0005 | 0.0008 | -0.0015 | 0.0011 |
| prev_season | 0.5 | win log loss | -0.0001 | 0.0003 | -0.0006 | 0.0005 |
| prev_season | 1 (live) | win log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| p1_share | 0.27 | 1st-period goals log loss | 0.0010 | 0.0022 | 0.0078 | 0.0037 |
| p1_share | 0.3 (live) | 1st-period goals log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| p1_share | 0.33 | 1st-period goals log loss | 0.0149 | 0.0020 | 0.0076 | 0.0035 |
| f10_share | 0.42 | goal in first 10 log loss | 0.0027 | 0.0016 | 0.0080 | 0.0027 |
| f10_share | 0.48 (live) | goal in first 10 log loss | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| f10_share | 0.54 | goal in first 10 log loss | 0.0060 | 0.0015 | 0.0005 | 0.0025 |

### Recommendation per parameter

| Parameter | Live | Best on tuning | Recommendation |
|---|---|---|---|
| gamma_shape | 1e+06 | Poisson | Keep: nothing beat the live value on the tuning seasons. |
| b2b_off | 0.94 | 0.9 | Weak: 0.9 was a little better on both, but within noise. Keep. |
| b2b_def | 1.04 | 1.06 | Keep: 1.06 won on tuning but not on the held-out season. |
| home_ice | 0.035 | 0.035 | Keep: nothing beat the live value on the tuning seasons. |
| other_goals | 1 | 1 | Keep: nothing beat the live value on the tuning seasons. |
| ot_xg_weight | 0.6 | 0 | Weak: 0 was a little better on both, but within noise. Keep. |
| starter_prior | 60 | 100 | Weak: 100 was a little better on both, but within noise. Keep. |
| backup_prior | 60 | 100 | Weak: 100 was a little better on both, but within noise. Keep. |
| backup_mean | 0 | -0.18 | Weak: -0.18 was a little better on both, but within noise. Keep. |
| backup_drag | 0 | -0.1 | Weak: -0.1 was a little better on both, but within noise. Keep. |
| prev_season | 1 | 0.5 | Weak: 0.5 was a little better on both, but within noise. Keep. |
| p1_share | 0.3 | 0.3 | Keep: nothing beat the live value on the tuning seasons. |
| f10_share | 0.48 | 0.48 | Keep: nothing beat the live value on the tuning seasons. |

Not tested here: the 3-point edge floor and the 35% model floor. They choose bets against prices, and there are no free historical DraftKings prices, so they can only be judged on the nights the site has saved lines (see section 7 and the CLV log).

## 7. Against DraftKings (nights with saved lines)

254 priced outcomes. This is far too few to say anything; it's here so it grows over the season.

| Market | Games | Model log loss | DK no-vig log loss |
|---|---|---|---|
| ML | 127 | 0.6968 | 0.6919 |
| Total 5.5 | 27 | 0.6907 | 0.6844 |
| Total 6.5 | 100 | 0.6873 | 0.6885 |
