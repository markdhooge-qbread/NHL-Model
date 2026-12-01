# Model accuracy vs actual stats

Run 2026-12-01 · 10,000 sims per game · games where both teams had 5+ prior games · 350 games, 12447 player-games. Every projection uses only data from before that day (assumed #1 goalies, the skaters who actually dressed). No betting lines.

**bias** = projected avg minus actual avg (negative = model too low). **corr** = correlation, game by game. **baseline MAE** = error of the player's own season-to-date per-game average.

## Season to date

### Game flow

| stat | n | projected avg | actual avg | bias | MAE | corr |
|---|---|---|---|---|---|---|
| Team goals | 700 | 3.07 | 3.19 | -0.12 | 1.35 | 0.22 |
| Game total | 350 | 6.14 | 6.38 | -0.24 | 1.86 | 0.07 |
| Game total (pre-PR 20 params) | 350 | 5.97 | 6.38 | -0.41 | 1.88 | 0.07 |
| Team 5v5 xG | 700 | 2.04 | 2.05 | -0.01 | 0.51 | 0.32 |
| Team PP xG | 700 | 0.75 | 0.60 | 0.15 | 0.39 | 0.15 |
| Team PP minutes | 700 | 5.81 | 4.57 | 1.25 | 2.17 | 0.08 |
| Team shots on goal | 700 | 26.93 | 27.45 | -0.51 | 4.98 | 0.28 |
| 1st-period goals | 350 | 1.80 | 1.85 | -0.05 | 1.01 | 0.07 |


### Outcomes

| check | model | actual / baseline | note |
|---|---|---|---|
| Winner picked right (model favorite) | 0.617 | 0.517 | baseline = always pick home |
| Win Brier (lower better) | 0.234 | 0.250 | baseline = home win rate |
| Over 5.5 chance vs actual | 0.542 | 0.603 |  |
| Over 6.5 chance vs actual | 0.434 | 0.494 |  |
| Over 5.5 (pre-PR 20) | 0.512 | 0.603 |  |
| Shutout chance vs actual | 0.128 | 0.074 |  |
| Shutout (pre-PR 20) | 0.147 | 0.074 |  |
| Exact-total log loss, live vs pre-PR 20 | 2.209 | 2.227 | right column = pre-PR 20 |
| Games that went to OT/SO |  | 0.211 |  |


### Player stats

| stat | n | projected avg | actual avg | bias | MAE | corr | baseline MAE | model MAE (same rows) |
|---|---|---|---|---|---|---|---|---|
| Shots on goal | 12447 | 1.515 | 1.530 | -0.016 | 1.037 | 0.394 | 1.034 | 1.037 |
| Goals (xG) | 12447 | 0.147 | 0.176 | -0.029 | 0.259 | 0.241 | 0.271 | 0.259 |
| Points | 12447 | 0.442 | 0.475 | -0.033 | 0.525 | 0.336 | 0.531 | 0.525 |
| Time on ice (min) | 12447 | 16.479 | 16.564 | -0.085 | 1.917 | 0.835 |  |  |


### Player stats by position

| stat | n | projected avg | actual avg | bias | MAE | corr |
|---|---|---|---|---|---|---|
| D SOG | 4196 | 1.232 | 1.268 | -0.036 | 0.936 | 0.336 |
| D Goals | 4196 | 0.061 | 0.082 | -0.022 | 0.130 | 0.154 |
| D Points | 4196 | 0.335 | 0.362 | -0.027 | 0.442 | 0.306 |
| F SOG | 8251 | 1.658 | 1.664 | -0.006 | 1.088 | 0.390 |
| F Goals | 8251 | 0.191 | 0.223 | -0.033 | 0.325 | 0.196 |
| F Points | 8251 | 0.496 | 0.533 | -0.037 | 0.568 | 0.327 |


## Recent (2026-11-24 on)

### Game flow

| stat | n | projected avg | actual avg | bias | MAE | corr |
|---|---|---|---|---|---|---|
| Team goals | 102 | 3.06 | 2.97 | 0.09 | 1.41 | 0.12 |
| Game total | 51 | 6.12 | 5.94 | 0.18 | 1.91 | 0.05 |
| Game total (pre-PR 20 params) | 51 | 5.95 | 5.94 | 0.01 | 1.89 | 0.05 |
| Team 5v5 xG | 102 | 2.05 | 2.00 | 0.05 | 0.53 | 0.31 |
| Team PP xG | 102 | 0.73 | 0.53 | 0.21 | 0.38 | 0.17 |
| Team PP minutes | 102 | 5.64 | 4.36 | 1.28 | 2.24 | 0.18 |
| Team shots on goal | 102 | 26.79 | 26.70 | 0.09 | 4.82 | 0.30 |
| 1st-period goals | 51 | 1.79 | 1.61 | 0.18 | 0.89 | 0.11 |


### Outcomes

| check | model | actual / baseline | note |
|---|---|---|---|
| Winner picked right (model favorite) | 0.549 | 0.471 | baseline = always pick home |
| Win Brier (lower better) | 0.249 | 0.249 | baseline = home win rate |
| Over 5.5 chance vs actual | 0.539 | 0.490 |  |
| Over 6.5 chance vs actual | 0.431 | 0.392 |  |
| Over 5.5 (pre-PR 20) | 0.509 | 0.490 |  |
| Shutout chance vs actual | 0.122 | 0.118 |  |
| Shutout (pre-PR 20) | 0.141 | 0.118 |  |
| Exact-total log loss, live vs pre-PR 20 | 2.262 | 2.271 | right column = pre-PR 20 |
| Games that went to OT/SO |  | 0.157 |  |


### Player stats

| stat | n | projected avg | actual avg | bias | MAE | corr | baseline MAE | model MAE (same rows) |
|---|---|---|---|---|---|---|---|---|
| Shots on goal | 1826 | 1.496 | 1.486 | 0.010 | 1.001 | 0.384 | 1.001 | 1.001 |
| Goals (xG) | 1826 | 0.143 | 0.163 | -0.021 | 0.248 | 0.224 | 0.262 | 0.248 |
| Points | 1826 | 0.434 | 0.446 | -0.012 | 0.518 | 0.292 | 0.523 | 0.518 |
| Time on ice (min) | 1826 | 16.451 | 16.535 | -0.084 | 1.995 | 0.819 |  |  |


### Player stats by position

| stat | n | projected avg | actual avg | bias | MAE | corr |
|---|---|---|---|---|---|---|
| D SOG | 618 | 1.274 | 1.233 | 0.041 | 0.891 | 0.395 |
| D Goals | 618 | 0.061 | 0.083 | -0.022 | 0.131 | 0.167 |
| D Points | 618 | 0.334 | 0.367 | -0.034 | 0.448 | 0.264 |
| F SOG | 1208 | 1.610 | 1.616 | -0.005 | 1.058 | 0.359 |
| F Goals | 1208 | 0.184 | 0.204 | -0.020 | 0.308 | 0.182 |
| F Points | 1208 | 0.485 | 0.486 | -0.001 | 0.553 | 0.289 |


## Player prop calibration, season to date

| market | bucket | games | forecast | actual |
|---|---|---|---|---|
| Anytime goal | 0-10% | 5439 | 0.053 | 0.076 |
| Anytime goal | 10-20% | 4311 | 0.145 | 0.176 |
| Anytime goal | 20-30% | 2021 | 0.241 | 0.260 |
| Anytime goal | 30-40% | 605 | 0.339 | 0.340 |
| Anytime goal | 40-50% | 62 | 0.434 | 0.274 |
| Anytime goal | 50-60% | 8 | 0.535 | 0.250 |
| Anytime goal | 60-70% | 1 | 0.669 | 0.000 |
| 1+ point | 0-10% | 1331 | 0.049 | 0.170 |
| 1+ point | 10-20% | 2028 | 0.154 | 0.216 |
| 1+ point | 20-30% | 2705 | 0.251 | 0.295 |
| 1+ point | 30-40% | 2245 | 0.347 | 0.360 |
| 1+ point | 40-50% | 1761 | 0.447 | 0.441 |
| 1+ point | 50-60% | 1251 | 0.546 | 0.520 |
| 1+ point | 60-70% | 771 | 0.644 | 0.625 |
| 1+ point | 70-80% | 289 | 0.736 | 0.692 |
| 1+ point | 80-101% | 66 | 0.848 | 0.727 |
| Over 1.5 SOG | 0-10% | 811 | 0.050 | 0.194 |
| Over 1.5 SOG | 10-20% | 1444 | 0.154 | 0.253 |
| Over 1.5 SOG | 20-30% | 2130 | 0.251 | 0.295 |
| Over 1.5 SOG | 30-40% | 1942 | 0.349 | 0.360 |
| Over 1.5 SOG | 40-50% | 1776 | 0.450 | 0.427 |
| Over 1.5 SOG | 50-60% | 1501 | 0.549 | 0.519 |
| Over 1.5 SOG | 60-70% | 1228 | 0.646 | 0.603 |
| Over 1.5 SOG | 70-80% | 919 | 0.747 | 0.657 |
| Over 1.5 SOG | 80-101% | 696 | 0.864 | 0.790 |
| Over 2.5 SOG | 0-10% | 4428 | 0.049 | 0.090 |
| Over 2.5 SOG | 10-20% | 2856 | 0.146 | 0.167 |
| Over 2.5 SOG | 20-30% | 1863 | 0.245 | 0.248 |
| Over 2.5 SOG | 30-40% | 1360 | 0.347 | 0.318 |
| Over 2.5 SOG | 40-50% | 798 | 0.448 | 0.377 |
| Over 2.5 SOG | 50-60% | 563 | 0.548 | 0.465 |
| Over 2.5 SOG | 60-70% | 317 | 0.643 | 0.492 |
| Over 2.5 SOG | 70-80% | 181 | 0.746 | 0.652 |
| Over 2.5 SOG | 80-101% | 81 | 0.839 | 0.593 |


## Recent nights

| date | games | proj total avg | actual total avg | winner right | proj SOG/player | actual SOG/player | proj goals/player | actual goals/player |
|---|---|---|---|---|---|---|---|---|
| 2026-11-24 | 1 | 5.79 | 8.00 | 100% | 1.50 | 1.42 | 0.14 | 0.22 |
| 2026-11-25 | 14 | 6.19 | 6.21 | 50% | 1.52 | 1.50 | 0.14 | 0.17 |
| 2026-11-27 | 15 | 6.14 | 6.33 | 27% | 1.52 | 1.45 | 0.14 | 0.17 |
| 2026-11-28 | 13 | 6.09 | 5.54 | 85% | 1.47 | 1.52 | 0.14 | 0.15 |
| 2026-11-29 | 2 | 6.05 | 6.00 | 50% | 1.32 | 1.49 | 0.13 | 0.17 |
| 2026-11-30 | 6 | 6.04 | 4.83 | 67% | 1.49 | 1.50 | 0.14 | 0.13 |


## Biggest total misses, recent

| date | away | home | a_goals | h_goals | proj_a | proj_h | proj_tot | a_5v5xg | h_5v5xg | miss |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-30 | MTL | UTA | 0 | 1 | 3.17 | 3.54 | 6.70 | 2.74 | 1.67 | -5.70 |
| 2026-11-28 | CGY | NYR | 0 | 1 | 2.43 | 3.80 | 6.22 | 1.40 | 2.26 | -5.22 |
| 2026-11-28 | UTA | DAL | 4 | 7 | 2.66 | 3.22 | 5.89 | 3.32 | 2.41 | 5.11 |
| 2026-11-27 | UTA | NSH | 6 | 5 | 3.17 | 3.19 | 6.36 | 4.12 | 1.97 | 4.64 |
| 2026-11-27 | DET | CBJ | 2 | 0 | 2.86 | 3.29 | 6.15 | 1.84 | 3.07 | -4.15 |
| 2026-11-28 | WPG | NJD | 1 | 2 | 2.95 | 3.73 | 6.68 | 2.01 | 1.96 | -3.68 |
| 2026-11-25 | PHI | WSH | 3 | 7 | 2.99 | 3.79 | 6.78 | 1.49 | 2.70 | 3.22 |
| 2026-11-27 | NYR | CHI | 1 | 2 | 3.59 | 2.45 | 6.04 | 2.40 | 1.06 | -3.04 |

