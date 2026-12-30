# Model accuracy vs actual stats

Run 2026-12-30 · 10,000 sims per game · games where both teams had 5+ prior games · 540 games, 19242 player-games. Every projection uses only data from before that day (assumed #1 goalies, the skaters who actually dressed). No betting lines.

**bias** = projected avg minus actual avg (negative = model too low). **corr** = correlation, game by game. **baseline MAE** = error of the player's own season-to-date per-game average.

## Season to date

### Game flow

| stat | n | projected avg | actual avg | bias | MAE | corr |
|---|---|---|---|---|---|---|
| Team goals | 1080 | 3.19 | 3.18 | 0.01 | 1.37 | 0.22 |
| Game total | 540 | 6.39 | 6.36 | 0.02 | 1.85 | 0.06 |
| Game total (pre-PR 20 params) | 540 | 5.96 | 6.36 | -0.40 | 1.88 | 0.07 |
| Team 5v5 xG | 1080 | 2.05 | 2.07 | -0.02 | 0.51 | 0.30 |
| Team PP xG | 1080 | 0.74 | 0.58 | 0.16 | 0.39 | 0.17 |
| Team PP minutes | 1080 | 5.72 | 4.47 | 1.24 | 2.16 | 0.09 |
| Team shots on goal | 1080 | 26.93 | 27.52 | -0.58 | 5.05 | 0.30 |
| 1st-period goals | 540 | 1.87 | 1.88 | -0.01 | 1.03 | 0.06 |


### Outcomes

| check | model | actual / baseline | note |
|---|---|---|---|
| Winner picked right (model favorite) | 0.600 | 0.528 | baseline = always pick home |
| Win Brier (lower better) | 0.236 | 0.249 | baseline = home win rate |
| Over 5.5 chance vs actual | 0.588 | 0.600 |  |
| Over 6.5 chance vs actual | 0.477 | 0.489 |  |
| Over 5.5 (pre-PR 20) | 0.510 | 0.600 |  |
| Shutout chance vs actual | 0.100 | 0.080 |  |
| Shutout (pre-PR 20) | 0.146 | 0.080 |  |
| Exact-total log loss, live vs pre-PR 20 | 2.189 | 2.224 | right column = pre-PR 20 |
| Games that went to OT/SO |  | 0.231 |  |


### Player stats

| stat | n | projected avg | actual avg | bias | MAE | corr | baseline MAE | model MAE (same rows) |
|---|---|---|---|---|---|---|---|---|
| Shots on goal | 19242 | 1.512 | 1.534 | -0.022 | 1.029 | 0.405 | 1.029 | 1.029 |
| Goals (xG) | 19242 | 0.146 | 0.175 | -0.029 | 0.258 | 0.249 | 0.271 | 0.258 |
| Points | 19242 | 0.455 | 0.472 | -0.016 | 0.540 | 0.345 | 0.527 | 0.540 |
| Time on ice (min) | 19242 | 16.499 | 16.568 | -0.068 | 1.894 | 0.837 |  |  |


### Player stats by position

| stat | n | projected avg | actual avg | bias | MAE | corr |
|---|---|---|---|---|---|---|
| D SOG | 6497 | 1.248 | 1.292 | -0.044 | 0.934 | 0.368 |
| D Goals | 6497 | 0.061 | 0.083 | -0.022 | 0.131 | 0.167 |
| D Points | 6497 | 0.345 | 0.359 | -0.014 | 0.458 | 0.311 |
| F SOG | 12745 | 1.646 | 1.657 | -0.010 | 1.077 | 0.398 |
| F Goals | 12745 | 0.189 | 0.223 | -0.033 | 0.323 | 0.206 |
| F Points | 12745 | 0.512 | 0.529 | -0.017 | 0.582 | 0.336 |


## Recent (2026-12-23 on)

### Game flow

| stat | n | projected avg | actual avg | bias | MAE | corr |
|---|---|---|---|---|---|---|
| Team goals | 50 | 3.18 | 2.94 | 0.24 | 1.38 | 0.16 |
| Game total | 25 | 6.36 | 5.88 | 0.48 | 1.52 | 0.22 |
| Game total (pre-PR 20 params) | 25 | 5.93 | 5.88 | 0.05 | 1.44 | 0.20 |
| Team 5v5 xG | 50 | 2.07 | 2.11 | -0.04 | 0.40 | 0.32 |
| Team PP xG | 50 | 0.72 | 0.51 | 0.21 | 0.40 | 0.13 |
| Team PP minutes | 50 | 5.51 | 4.59 | 0.92 | 2.20 | 0.25 |
| Team shots on goal | 50 | 27.14 | 27.10 | 0.04 | 4.48 | 0.50 |
| 1st-period goals | 25 | 1.86 | 1.68 | 0.18 | 0.91 | -0.05 |


### Outcomes

| check | model | actual / baseline | note |
|---|---|---|---|
| Winner picked right (model favorite) | 0.480 | 0.720 | baseline = always pick home |
| Win Brier (lower better) | 0.258 | 0.202 | baseline = home win rate |
| Over 5.5 chance vs actual | 0.583 | 0.480 |  |
| Over 6.5 chance vs actual | 0.472 | 0.360 |  |
| Over 5.5 (pre-PR 20) | 0.505 | 0.480 |  |
| Shutout chance vs actual | 0.097 | 0.080 |  |
| Shutout (pre-PR 20) | 0.144 | 0.080 |  |
| Exact-total log loss, live vs pre-PR 20 | 2.045 | 2.054 | right column = pre-PR 20 |
| Games that went to OT/SO |  | 0.240 |  |


### Player stats

| stat | n | projected avg | actual avg | bias | MAE | corr | baseline MAE | model MAE (same rows) |
|---|---|---|---|---|---|---|---|---|
| Shots on goal | 898 | 1.511 | 1.506 | 0.006 | 0.993 | 0.482 | 1.001 | 0.993 |
| Goals (xG) | 898 | 0.144 | 0.161 | -0.018 | 0.247 | 0.256 | 0.262 | 0.247 |
| Points | 898 | 0.453 | 0.438 | 0.015 | 0.501 | 0.381 | 0.487 | 0.501 |
| Time on ice (min) | 898 | 16.550 | 16.518 | 0.032 | 1.825 | 0.846 |  |  |


### Player stats by position

| stat | n | projected avg | actual avg | bias | MAE | corr |
|---|---|---|---|---|---|---|
| D SOG | 306 | 1.289 | 1.261 | 0.028 | 0.917 | 0.480 |
| D Goals | 306 | 0.061 | 0.078 | -0.017 | 0.127 | 0.181 |
| D Points | 306 | 0.350 | 0.327 | 0.023 | 0.438 | 0.247 |
| F SOG | 592 | 1.626 | 1.632 | -0.006 | 1.032 | 0.467 |
| F Goals | 592 | 0.186 | 0.204 | -0.018 | 0.310 | 0.221 |
| F Points | 592 | 0.506 | 0.495 | 0.011 | 0.534 | 0.405 |


## Player prop calibration, season to date

| market | bucket | games | forecast | actual |
|---|---|---|---|---|
| Anytime goal | 0-10% | 8403 | 0.054 | 0.074 |
| Anytime goal | 10-20% | 6779 | 0.147 | 0.176 |
| Anytime goal | 20-30% | 3123 | 0.240 | 0.268 |
| Anytime goal | 30-40% | 860 | 0.336 | 0.355 |
| Anytime goal | 40-50% | 68 | 0.433 | 0.294 |
| Anytime goal | 50-60% | 8 | 0.535 | 0.250 |
| Anytime goal | 60-70% | 1 | 0.668 | 0.000 |
| 1+ point | 0-10% | 84 | 0.092 | 0.179 |
| 1+ point | 10-20% | 2245 | 0.162 | 0.185 |
| 1+ point | 20-30% | 5305 | 0.254 | 0.247 |
| 1+ point | 30-40% | 5459 | 0.347 | 0.334 |
| 1+ point | 40-50% | 3328 | 0.446 | 0.466 |
| 1+ point | 50-60% | 1898 | 0.545 | 0.564 |
| 1+ point | 60-70% | 766 | 0.639 | 0.704 |
| 1+ point | 70-80% | 135 | 0.729 | 0.778 |
| 1+ point | 80-101% | 22 | 0.851 | 1.000 |
| Over 1.5 SOG | 0-10% | 1144 | 0.053 | 0.181 |
| Over 1.5 SOG | 10-20% | 2171 | 0.155 | 0.245 |
| Over 1.5 SOG | 20-30% | 3359 | 0.251 | 0.289 |
| Over 1.5 SOG | 30-40% | 3020 | 0.349 | 0.365 |
| Over 1.5 SOG | 40-50% | 2795 | 0.449 | 0.430 |
| Over 1.5 SOG | 50-60% | 2417 | 0.549 | 0.523 |
| Over 1.5 SOG | 60-70% | 1980 | 0.647 | 0.608 |
| Over 1.5 SOG | 70-80% | 1399 | 0.746 | 0.678 |
| Over 1.5 SOG | 80-101% | 957 | 0.861 | 0.799 |
| Over 2.5 SOG | 0-10% | 6746 | 0.050 | 0.085 |
| Over 2.5 SOG | 10-20% | 4464 | 0.146 | 0.165 |
| Over 2.5 SOG | 20-30% | 2976 | 0.246 | 0.254 |
| Over 2.5 SOG | 30-40% | 2131 | 0.347 | 0.331 |
| Over 2.5 SOG | 40-50% | 1304 | 0.446 | 0.403 |
| Over 2.5 SOG | 50-60% | 817 | 0.547 | 0.460 |
| Over 2.5 SOG | 60-70% | 466 | 0.644 | 0.534 |
| Over 2.5 SOG | 70-80% | 249 | 0.744 | 0.655 |
| Over 2.5 SOG | 80-101% | 89 | 0.839 | 0.607 |


## Recent nights

| date | games | proj total avg | actual total avg | winner right | proj SOG/player | actual SOG/player | proj goals/player | actual goals/player |
|---|---|---|---|---|---|---|---|---|
| 2026-12-26 | 11 | 6.52 | 6.00 | 55% | 1.54 | 1.53 | 0.15 | 0.16 |
| 2026-12-27 | 7 | 6.05 | 5.29 | 14% | 1.44 | 1.49 | 0.13 | 0.15 |
| 2026-12-28 | 7 | 6.41 | 6.29 | 71% | 1.54 | 1.48 | 0.14 | 0.18 |


## Biggest total misses, recent

| date | away | home | a_goals | h_goals | proj_a | proj_h | proj_tot | a_5v5xg | h_5v5xg | miss |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-26 | VAN | CGY | 1 | 2 | 3.06 | 3.91 | 6.97 | 1.14 | 2.12 | -3.97 |
| 2026-12-26 | CBJ | WSH | 4 | 6 | 2.79 | 3.80 | 6.59 | 3.22 | 2.97 | 3.41 |
| 2026-12-26 | PIT | CAR | 2 | 8 | 2.41 | 4.44 | 6.84 | 1.59 | 2.49 | 3.16 |
| 2026-12-26 | UTA | LAK | 0 | 4 | 3.44 | 3.28 | 6.72 | 2.50 | 1.89 | -2.72 |
| 2026-12-26 | DET | NSH | 1 | 3 | 2.87 | 3.74 | 6.61 | 1.68 | 1.95 | -2.61 |
| 2026-12-27 | OTT | NYI | 1 | 2 | 2.99 | 2.43 | 5.43 | 2.52 | 1.63 | -2.43 |
| 2026-12-27 | PHI | CHI | 1 | 3 | 3.36 | 2.92 | 6.28 | 1.53 | 2.01 | -2.28 |
| 2026-12-28 | LAK | VAN | 3 | 2 | 3.98 | 2.84 | 6.82 | 2.51 | 1.99 | -1.82 |

