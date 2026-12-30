# Model accuracy vs actual stats

Run 2026-12-30 · 10,000 sims per game · games where both teams had 5+ prior games · 540 games, 19242 player-games. Every projection uses only data from before that day (assumed #1 goalies, the skaters who actually dressed). No betting lines.

**bias** = projected avg minus actual avg (negative = model too low). **corr** = correlation, game by game. **baseline MAE** = error of the player's own season-to-date per-game average.

## Season to date

### Game flow

| stat | n | projected avg | actual avg | bias | MAE | corr |
|---|---|---|---|---|---|---|
| Team goals | 1080 | 3.20 | 3.18 | 0.02 | 1.37 | 0.23 |
| Game total | 540 | 6.40 | 6.36 | 0.04 | 1.84 | 0.09 |
| Game total (pre-PR 20 params) | 540 | 5.91 | 6.36 | -0.45 | 1.87 | 0.09 |
| Team 5v5 xG | 1080 | 2.15 | 2.07 | 0.08 | 0.52 | 0.30 |
| Team PP xG | 1080 | 0.58 | 0.58 | 0.00 | 0.34 | 0.18 |
| Team PP minutes | 1080 | 4.50 | 4.47 | 0.03 | 1.80 | 0.12 |
| Team shots on goal | 1080 | 26.64 | 27.52 | -0.87 | 4.79 | 0.31 |
| 1st-period goals | 540 | 1.88 | 1.88 | -0.00 | 1.02 | 0.08 |


### Outcomes

| check | model | actual / baseline | note |
|---|---|---|---|
| Winner picked right (model favorite) | 0.587 | 0.528 | baseline = always pick home |
| Win Brier (lower better) | 0.234 | 0.249 | baseline = home win rate |
| Over 5.5 chance vs actual | 0.591 | 0.600 |  |
| Over 6.5 chance vs actual | 0.480 | 0.489 |  |
| Over 5.5 (pre-PR 20) | 0.504 | 0.600 |  |
| Shutout chance vs actual | 0.097 | 0.080 |  |
| Shutout (pre-PR 20) | 0.146 | 0.080 |  |
| Exact-total log loss, live vs pre-PR 20 | 2.180 | 2.213 | right column = pre-PR 20 |
| Games that went to OT/SO |  | 0.231 |  |


### Player stats

| stat | n | projected avg | actual avg | bias | MAE | corr | baseline MAE | model MAE (same rows) |
|---|---|---|---|---|---|---|---|---|
| Shots on goal | 19242 | 1.495 | 1.534 | -0.038 | 0.998 | 0.445 | 1.029 | 0.998 |
| Goals (xG) | 19242 | 0.171 | 0.175 | -0.004 | 0.272 | 0.272 | 0.271 | 0.272 |
| Points | 19242 | 0.462 | 0.472 | -0.010 | 0.529 | 0.380 | 0.527 | 0.529 |
| Time on ice (min) | 19242 | 16.499 | 16.568 | -0.068 | 1.894 | 0.837 |  |  |


### Player stats by position

| stat | n | projected avg | actual avg | bias | MAE | corr |
|---|---|---|---|---|---|---|
| D SOG | 6497 | 1.233 | 1.292 | -0.059 | 0.905 | 0.411 |
| D Goals | 6497 | 0.076 | 0.083 | -0.007 | 0.143 | 0.173 |
| D Points | 6497 | 0.348 | 0.359 | -0.011 | 0.456 | 0.336 |
| F SOG | 12745 | 1.629 | 1.657 | -0.028 | 1.046 | 0.439 |
| F Goals | 12745 | 0.220 | 0.223 | -0.003 | 0.338 | 0.237 |
| F Points | 12745 | 0.519 | 0.529 | -0.010 | 0.567 | 0.376 |


## Recent (2026-12-23 on)

### Game flow

| stat | n | projected avg | actual avg | bias | MAE | corr |
|---|---|---|---|---|---|---|
| Team goals | 50 | 3.20 | 2.94 | 0.26 | 1.34 | 0.23 |
| Game total | 25 | 6.41 | 5.88 | 0.53 | 1.54 | 0.32 |
| Game total (pre-PR 20 params) | 25 | 5.90 | 5.88 | 0.02 | 1.42 | 0.35 |
| Team 5v5 xG | 50 | 2.16 | 2.11 | 0.06 | 0.41 | 0.32 |
| Team PP xG | 50 | 0.57 | 0.51 | 0.06 | 0.34 | 0.19 |
| Team PP minutes | 50 | 4.38 | 4.59 | -0.21 | 1.85 | 0.43 |
| Team shots on goal | 50 | 26.73 | 27.10 | -0.37 | 4.37 | 0.50 |
| 1st-period goals | 25 | 1.88 | 1.68 | 0.20 | 0.91 | -0.04 |


### Outcomes

| check | model | actual / baseline | note |
|---|---|---|---|
| Winner picked right (model favorite) | 0.480 | 0.720 | baseline = always pick home |
| Win Brier (lower better) | 0.241 | 0.202 | baseline = home win rate |
| Over 5.5 chance vs actual | 0.592 | 0.480 |  |
| Over 6.5 chance vs actual | 0.481 | 0.360 |  |
| Over 5.5 (pre-PR 20) | 0.501 | 0.480 |  |
| Shutout chance vs actual | 0.093 | 0.080 |  |
| Shutout (pre-PR 20) | 0.143 | 0.080 |  |
| Exact-total log loss, live vs pre-PR 20 | 2.039 | 2.033 | right column = pre-PR 20 |
| Games that went to OT/SO |  | 0.240 |  |


### Player stats

| stat | n | projected avg | actual avg | bias | MAE | corr | baseline MAE | model MAE (same rows) |
|---|---|---|---|---|---|---|---|---|
| Shots on goal | 898 | 1.488 | 1.506 | -0.017 | 0.977 | 0.502 | 1.001 | 0.977 |
| Goals (xG) | 898 | 0.170 | 0.161 | 0.008 | 0.261 | 0.283 | 0.262 | 0.261 |
| Points | 898 | 0.462 | 0.438 | 0.025 | 0.493 | 0.414 | 0.487 | 0.493 |
| Time on ice (min) | 898 | 16.550 | 16.518 | 0.032 | 1.825 | 0.846 |  |  |


### Player stats by position

| stat | n | projected avg | actual avg | bias | MAE | corr |
|---|---|---|---|---|---|---|
| D SOG | 306 | 1.263 | 1.261 | 0.002 | 0.906 | 0.501 |
| D Goals | 306 | 0.078 | 0.078 | -0.001 | 0.140 | 0.173 |
| D Points | 306 | 0.356 | 0.327 | 0.029 | 0.440 | 0.258 |
| F SOG | 592 | 1.604 | 1.632 | -0.027 | 1.013 | 0.488 |
| F Goals | 592 | 0.217 | 0.204 | 0.013 | 0.324 | 0.260 |
| F Points | 592 | 0.517 | 0.495 | 0.022 | 0.520 | 0.442 |


## Player prop calibration, season to date

| market | bucket | games | forecast | actual |
|---|---|---|---|---|
| Anytime goal | 0-10% | 6706 | 0.062 | 0.062 |
| Anytime goal | 10-20% | 7225 | 0.148 | 0.152 |
| Anytime goal | 20-30% | 3864 | 0.243 | 0.242 |
| Anytime goal | 30-40% | 1275 | 0.339 | 0.352 |
| Anytime goal | 40-50% | 170 | 0.429 | 0.465 |
| Anytime goal | 50-60% | 2 | 0.506 | 0.500 |
| 1+ point | 0-10% | 83 | 0.091 | 0.072 |
| 1+ point | 10-20% | 2821 | 0.165 | 0.169 |
| 1+ point | 20-30% | 5457 | 0.251 | 0.241 |
| 1+ point | 30-40% | 4566 | 0.347 | 0.350 |
| 1+ point | 40-50% | 3003 | 0.448 | 0.464 |
| 1+ point | 50-60% | 1989 | 0.546 | 0.566 |
| 1+ point | 60-70% | 1019 | 0.643 | 0.679 |
| 1+ point | 70-80% | 261 | 0.736 | 0.785 |
| 1+ point | 80-101% | 43 | 0.833 | 0.930 |
| Over 1.5 SOG | 0-10% | 129 | 0.083 | 0.140 |
| Over 1.5 SOG | 10-20% | 1780 | 0.161 | 0.174 |
| Over 1.5 SOG | 20-30% | 3976 | 0.254 | 0.264 |
| Over 1.5 SOG | 30-40% | 4035 | 0.348 | 0.355 |
| Over 1.5 SOG | 40-50% | 3137 | 0.448 | 0.446 |
| Over 1.5 SOG | 50-60% | 2538 | 0.547 | 0.534 |
| Over 1.5 SOG | 60-70% | 2011 | 0.647 | 0.673 |
| Over 1.5 SOG | 70-80% | 1049 | 0.743 | 0.733 |
| Over 1.5 SOG | 80-101% | 587 | 0.842 | 0.867 |
| Over 2.5 SOG | 0-10% | 5961 | 0.063 | 0.071 |
| Over 2.5 SOG | 10-20% | 5746 | 0.144 | 0.160 |
| Over 2.5 SOG | 20-30% | 3225 | 0.246 | 0.267 |
| Over 2.5 SOG | 30-40% | 2082 | 0.348 | 0.376 |
| Over 2.5 SOG | 40-50% | 1207 | 0.444 | 0.432 |
| Over 2.5 SOG | 50-60% | 554 | 0.548 | 0.583 |
| Over 2.5 SOG | 60-70% | 388 | 0.643 | 0.655 |
| Over 2.5 SOG | 70-80% | 77 | 0.728 | 0.675 |
| Over 2.5 SOG | 80-101% | 2 | 0.802 | 1.000 |


## Recent nights

| date | games | proj total avg | actual total avg | winner right | proj SOG/player | actual SOG/player | proj goals/player | actual goals/player |
|---|---|---|---|---|---|---|---|---|
| 2026-12-26 | 11 | 6.54 | 6.00 | 55% | 1.51 | 1.53 | 0.17 | 0.16 |
| 2026-12-27 | 7 | 6.16 | 5.29 | 14% | 1.44 | 1.49 | 0.16 | 0.15 |
| 2026-12-28 | 7 | 6.45 | 6.29 | 71% | 1.51 | 1.48 | 0.17 | 0.18 |


## Biggest total misses, recent

| date | away | home | a_goals | h_goals | proj_a | proj_h | proj_tot | a_5v5xg | h_5v5xg | miss |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-26 | VAN | CGY | 1 | 2 | 3.00 | 3.99 | 6.98 | 1.14 | 2.12 | -3.98 |
| 2026-12-26 | CBJ | WSH | 4 | 6 | 2.62 | 4.08 | 6.70 | 3.22 | 2.97 | 3.30 |
| 2026-12-27 | OTT | NYI | 1 | 2 | 3.10 | 2.83 | 5.93 | 2.52 | 1.63 | -2.93 |
| 2026-12-26 | PIT | CAR | 2 | 8 | 2.64 | 4.49 | 7.13 | 1.59 | 2.49 | 2.87 |
| 2026-12-26 | DET | NSH | 1 | 3 | 3.10 | 3.41 | 6.51 | 1.68 | 1.95 | -2.51 |
| 2026-12-26 | UTA | LAK | 0 | 4 | 3.29 | 3.13 | 6.41 | 2.50 | 1.89 | -2.41 |
| 2026-12-27 | PHI | CHI | 1 | 3 | 3.15 | 3.00 | 6.15 | 1.53 | 2.01 | -2.15 |
| 2026-12-28 | SJS | WPG | 5 | 0 | 2.98 | 3.79 | 6.76 | 1.64 | 2.05 | -1.76 |

