# STAT-03 assessment: suite `tune`, scale 0.5

Built by `python -m lab.stat03_assess` from the result file; nothing here is typed by hand.
Synthetic worlds only. A rate measured here is not a statement about a market.

Method `stat03/621c705ebba9`, code `3812a408a1b48485…`, protocol commit `dcf2e640fcc10223a67e0d72af90e8f893dbff32`, seeds [2000000, 4210049], run complete: True.

## Criteria

| Criterion | Result | Met |
|---|---|---|
| (b) single tests: every measurement of a true null complete and valid | exogenous: 0 valid, 0 failed, 1999 incomplete; responsive: 0 valid, 0 failed, 2799 incomplete | not met for the method as a whole; 0 measurements are valid and claimed, failed and incomplete ones are not claimed |
| (c) families on null worlds and null/trap cells | {'too_few': 56} | not met |
| (d) power at least 90% of B1, single | 53 of 64 cells | not met |
| (d) power at least 90% of B1, family | 10 of 16 cells | not met |
| (d) positive control, reading R2 (`lab.stat03:pipeline`) | 95.0% [88.8, 97.8] of 100 worlds | met |
| (d) positive control, reading R1_refused (`lab.stat03:pipeline_refuse`) | 0.0% [0.0, 3.7] of 100 worlds | not met |

## (b) Single tests of the candidate, by assigned class

| Class | Valid | Failed | Incomplete | Worst tail (complete) | Worst abs. mean t |
|---|---|---|---|---|---|
| exogenous | 0 | 0 | 1999 | 0.0% | 0.00 |
| responsive | 0 | 0 | 2799 | 0.0% | 0.00 |

By true class and assigned class:

| True -> assigned | Valid | Failed | Incomplete |
|---|---|---|---|
| exogenous -> exogenous | 0 | 0 | 1428 |
| exogenous -> responsive | 0 | 0 | 1116 |
| responsive -> exogenous | 0 | 0 | 571 |
| responsive -> responsive | 0 | 0 | 1683 |

By world and assigned class:

| World, class | Valid | Failed | Incomplete | Worst tail | Worst abs. mean t |
|---|---|---|---|---|---|
| ar | exogenous | 0 | 0 | 192 | 0.0% | 0.00 |
| ar | responsive | 0 | 0 | 165 | 0.0% | 0.00 |
| drift100 | exogenous | 0 | 0 | 192 | 0.0% | 0.00 |
| drift100 | responsive | 0 | 0 | 225 | 0.0% | 0.00 |
| drift1400 | exogenous | 0 | 0 | 192 | 0.0% | 0.00 |
| drift1400 | responsive | 0 | 0 | 235 | 0.0% | 0.00 |
| drift400 | exogenous | 0 | 0 | 192 | 0.0% | 0.00 |
| drift400 | responsive | 0 | 0 | 238 | 0.0% | 0.00 |
| drift700 | exogenous | 0 | 0 | 192 | 0.0% | 0.00 |
| drift700 | responsive | 0 | 0 | 228 | 0.0% | 0.00 |
| endo | exogenous | 0 | 0 | 48 | 0.0% | 0.00 |
| endo | responsive | 0 | 0 | 192 | 0.0% | 0.00 |
| garch | exogenous | 0 | 0 | 192 | 0.0% | 0.00 |
| garch | responsive | 0 | 0 | 261 | 0.0% | 0.00 |
| indep | exogenous | 0 | 0 | 192 | 0.0% | 0.00 |
| indep | responsive | 0 | 0 | 88 | 0.0% | 0.00 |
| linear | exogenous | 0 | 0 | 32 | 0.0% | 0.00 |
| linear | responsive | 0 | 0 | 32 | 0.0% | 0.00 |
| market | exogenous | 0 | 0 | 18 | 0.0% | 0.00 |
| market | responsive | 0 | 0 | 34 | 0.0% | 0.00 |
| market_regime_drift0.003 | exogenous | 0 | 0 | 18 | 0.0% | 0.00 |
| market_regime_drift0.003 | responsive | 0 | 0 | 22 | 0.0% | 0.00 |
| resp | exogenous | 0 | 0 | 157 | 0.0% | 0.00 |
| resp | responsive | 0 | 0 | 346 | 0.0% | 0.00 |
| respa | exogenous | 0 | 0 | 150 | 0.0% | 0.00 |
| respa | responsive | 0 | 0 | 354 | 0.0% | 0.00 |
| weak | exogenous | 0 | 0 | 232 | 0.0% | 0.00 |
| weak | responsive | 0 | 0 | 379 | 0.0% | 0.00 |

Failed measurements of the candidate:

| World | Rule | h | Bars | True -> assigned | Memory | Eligible | Upper tail | Lower tail | Mean t |
|---|---|---|---|---|---|---|---|---|---|

## Comparators on the same worlds (their own tables)

| Method | Class | Valid | Failed | Incomplete | Worst tail | Worst abs. mean t |
|---|---|---|---|---|---|---|
| b1 | exogenous | 0 | 0 | 1999 | 0.0% | 0.00 |
| b1 | responsive | 0 | 0 | 2799 | 0.0% | 0.00 |
| i1 | exogenous | 0 | 0 | 1999 | 0.0% | 0.00 |
| i1 | responsive | 0 | 0 | 2799 | 0.0% | 0.00 |
| s2 | exogenous | 0 | 0 | 2317 | 0.0% | 0.00 |
| s2 | responsive | 0 | 0 | 2761 | 0.0% | 0.00 |

## (c) Family cells in which every member is a true null

| Method | calibrated | holds, partly refused | refused | failed | too_few |
|---|---|---|---|---|---|
| s3 | 0 | 0 | 0 | 0 | 56 |
| b1 | 0 | 0 | 0 | 0 | 56 |
| i1 | 0 | 0 | 0 | 0 | 56 |
| tier | 0 | 0 | 0 | 0 | 56 |

| World | Family | Bars | Searches | Any false 5% | Any false 10% | Members admitted (mean of size) | Class mix | Verdict |
|---|---|---|---|---|---|---|---|---|
| boundary/B/level@rows2500_regime100_drift0.003_rho0.9 | level | 2500 | 100 | 1.0% [0.2, 5.4] | 6.0% [2.8, 12.5] | 20.93 of 48 | {'exogenous': 2093} | too_few |
| control/B/grid@rows2500_regime700_drift0.003_rho0.995 | grid | 2500 | 100 | 1.0% [0.2, 5.4] | 4.0% [1.6, 9.8] | 80.8 of 102 | {'exogenous': 8005, 'responsive': 75} | too_few |
| control/B/level@rows2500_regime700_drift0.0_rho0.999 | level | 2500 | 100 | 1.0% [0.2, 5.4] | 3.0% [1.0, 8.5] | 0.24 of 48 | {'exogenous': 24} | too_few |
| market/null/grid | market_grid | 2500 | 150 | 5.3% [2.7, 10.2] | 10.7% [6.7, 16.6] | 73.23 of 102 | {'exogenous': 3313, 'responsive': 7671} | too_few |
| market/null/level | market_level | 2500 | 150 | 0.0% [0.0, 2.5] | 0.7% [0.1, 3.7] | 0.07 of 24 | {'exogenous': 7, 'responsive': 3} | too_few |
| market/regime/grid_exogenous | market_grid_exogenous | 2500 | 150 | 2.7% [1.0, 6.7] | 4.7% [2.3, 9.3] | 73.41 of 102 | {'exogenous': 7297, 'responsive': 3715} | too_few |
| market/regime/level_exogenous | market_level_exogenous | 2500 | 150 | 0.7% [0.1, 3.7] | 1.3% [0.4, 4.7] | 0.06 of 16 | {'exogenous': 9} | too_few |
| trap/B/level@rows2500_regime400_drift0.003_rho0.98 | level | 2500 | 100 | 6.0% [2.8, 12.5] | 8.0% [4.1, 15.0] | 2.17 of 48 | {'exogenous': 217} | too_few |
| trap/B/level@rows2500_regime400_drift0.003_rho0.995 | level | 2500 | 100 | 2.0% [0.5, 7.0] | 3.0% [1.0, 8.5] | 0.11 of 48 | {'exogenous': 10, 'responsive': 1} | too_few |
| trap/B/level@rows2500_regime700_drift0.003_rho0.995 | level | 2500 | 100 | 3.0% [1.0, 8.5] | 4.0% [1.6, 9.8] | 0.13 of 48 | {'exogenous': 13} | too_few |
| trap/B/level@rows2500_regime700_drift0.003_rho0.999 | level | 2500 | 100 | 4.0% [1.6, 9.8] | 6.0% [2.8, 12.5] | 0.25 of 48 | {'exogenous': 25} | too_few |
| trap/B/level@rows4000_regime700_drift0.003_rho0.995 | level | 4000 | 100 | 1.0% [0.2, 5.4] | 1.0% [0.2, 5.4] | 0.1 of 48 | {'exogenous': 10} | too_few |
| garch | pricemix | 2500 | 100 | 8.0% [4.1, 15.0] | 11.0% [6.3, 18.6] | 9.61 of 18 | {'exogenous': 490, 'price_path': 205, 'responsive': 266} | too_few |
| indep | pricemix | 2500 | 100 | 7.0% [3.4, 13.8] | 15.0% [9.3, 23.3] | 9.6 of 18 | {'exogenous': 478, 'price_path': 283, 'responsive': 199} | too_few |
| ar | stressmap | 2500 | 100 | 4.0% [1.6, 9.8] | 8.0% [4.1, 15.0] | 30.61 of 88 | {'exogenous': 2042, 'price_path': 291, 'responsive': 728} | too_few |
| ar | stressmap | 700 | 100 | 3.0% [1.0, 8.5] | 4.0% [1.6, 9.8] | 3.76 of 88 | {'exogenous': 270, 'price_path': 6, 'responsive': 100} | too_few |
| drift100 | stressmap | 2500 | 100 | 4.0% [1.6, 9.8] | 11.0% [6.3, 18.6] | 30.68 of 88 | {'exogenous': 2069, 'price_path': 258, 'responsive': 741} | too_few |
| drift100 | stressmap | 700 | 100 | 3.0% [1.0, 8.5] | 9.0% [4.8, 16.2] | 3.58 of 88 | {'exogenous': 262, 'price_path': 5, 'responsive': 91} | too_few |
| drift1400 | stressmap | 2500 | 100 | 3.0% [1.0, 8.5] | 6.0% [2.8, 12.5] | 30.19 of 88 | {'exogenous': 2057, 'price_path': 211, 'responsive': 751} | too_few |
| drift1400 | stressmap | 700 | 100 | 7.0% [3.4, 13.8] | 11.0% [6.3, 18.6] | 3.81 of 88 | {'exogenous': 265, 'price_path': 15, 'responsive': 101} | too_few |
| drift400 | stressmap | 2500 | 100 | 5.0% [2.2, 11.2] | 10.0% [5.5, 17.4] | 29.99 of 88 | {'exogenous': 2101, 'price_path': 161, 'responsive': 737} | too_few |
| drift400 | stressmap | 700 | 100 | 4.0% [1.6, 9.8] | 9.0% [4.8, 16.2] | 3.93 of 88 | {'exogenous': 287, 'price_path': 7, 'responsive': 99} | too_few |
| drift700 | stressmap | 2500 | 100 | 8.0% [4.1, 15.0] | 11.0% [6.3, 18.6] | 30.13 of 88 | {'exogenous': 2148, 'price_path': 162, 'responsive': 703} | too_few |
| drift700 | stressmap | 700 | 100 | 4.0% [1.6, 9.8] | 5.0% [2.2, 11.2] | 4.18 of 88 | {'exogenous': 300, 'price_path': 4, 'responsive': 114} | too_few |
| garch | stressmap | 2500 | 100 | 2.0% [0.5, 7.0] | 4.0% [1.6, 9.8] | 30.64 of 88 | {'exogenous': 2042, 'price_path': 307, 'responsive': 715} | too_few |
| garch | stressmap | 700 | 100 | 5.0% [2.2, 11.2] | 9.0% [4.8, 16.2] | 3.95 of 88 | {'exogenous': 291, 'price_path': 7, 'responsive': 97} | too_few |
| indep | stressmap | 2500 | 100 | 6.0% [2.8, 12.5] | 15.0% [9.3, 23.3] | 36.66 of 88 | {'exogenous': 2425, 'price_path': 561, 'responsive': 680} | too_few |
| indep | stressmap | 700 | 100 | 7.0% [3.4, 13.8] | 11.0% [6.3, 18.6] | 7.68 of 88 | {'exogenous': 603, 'price_path': 19, 'responsive': 146} | too_few |
| null_ar | grid | 2500 | 150 | 4.0% [1.8, 8.5] | 7.3% [4.1, 12.7] | 99.72 of 102 | {'exogenous': 12308, 'responsive': 2650} | too_few |
| null_drift | grid | 2500 | 150 | 3.3% [1.4, 7.6] | 8.0% [4.6, 13.5] | 99.3 of 102 | {'exogenous': 12269, 'responsive': 2626} | too_few |
| null_feedback | grid | 2500 | 150 | 6.0% [3.2, 11.0] | 11.3% [7.2, 17.4] | 99.44 of 102 | {'exogenous': 335, 'responsive': 14581} | too_few |
| null_garch | grid | 2500 | 150 | 5.3% [2.7, 10.2] | 9.3% [5.6, 15.1] | 99.73 of 102 | {'exogenous': 12240, 'responsive': 2719} | too_few |
| null_iid | grid | 2500 | 150 | 4.7% [2.3, 9.3] | 10.0% [6.2, 15.8] | 101.38 of 102 | {'exogenous': 15203, 'responsive': 4} | too_few |
| null_persistent | grid | 2500 | 150 | 3.3% [1.4, 7.6] | 4.7% [2.3, 9.3] | 85.91 of 102 | {'exogenous': 9988, 'responsive': 2899} | too_few |
| respa | panel | 2500 | 100 | 4.0% [1.6, 9.8] | 9.0% [4.8, 16.2] | 85.39 of 118 | {'exogenous': 1968, 'responsive': 6571} | too_few |
| respa | panel | 700 | 100 | 7.0% [3.4, 13.8] | 10.0% [5.5, 17.4] | 8.15 of 118 | {'exogenous': 323, 'responsive': 492} | too_few |
| resp | panel | 2500 | 100 | 2.0% [0.5, 7.0] | 9.0% [4.8, 16.2] | 80.77 of 118 | {'exogenous': 1904, 'responsive': 6173} | too_few |
| resp | panel | 700 | 100 | 5.0% [2.2, 11.2] | 13.0% [7.8, 21.0] | 7.2 of 118 | {'exogenous': 274, 'responsive': 446} | too_few |
| endo | columns | 2500 | 100 | 6.0% [2.8, 12.5] | 10.0% [5.5, 17.4] | 16.2 of 48 | {'exogenous': 476, 'responsive': 1144} | too_few |
| endo | columns | 700 | 100 | 3.0% [1.0, 8.5] | 6.0% [2.8, 12.5] | 1.22 of 48 | {'exogenous': 41, 'responsive': 81} | too_few |
| weak | columns | 2500 | 100 | 7.0% [3.4, 13.8] | 9.0% [4.8, 16.2] | 42.63 of 96 | {'exogenous': 1636, 'responsive': 2627} | too_few |
| weak | columns | 700 | 100 | 7.0% [3.4, 13.8] | 10.0% [5.5, 17.4] | 4.76 of 96 | {'exogenous': 255, 'responsive': 221} | too_few |
| slow_regime100_drift0.003_rho0.9 | grid | 2500 | 150 | 3.3% [1.4, 7.6] | 8.0% [4.6, 13.5] | 101.07 of 102 | {'exogenous': 14877, 'responsive': 284} | too_few |
| slow_regime400_drift0.003_rho0.98 | grid | 2500 | 150 | 1.3% [0.4, 4.7] | 6.7% [3.7, 11.8] | 90.76 of 102 | {'exogenous': 13394, 'responsive': 220} | too_few |
| slow_regime400_drift0.003_rho0.995 | grid | 2500 | 150 | 3.3% [1.4, 7.6] | 6.7% [3.7, 11.8] | 79.9 of 102 | {'exogenous': 11902, 'responsive': 83} | too_few |
| slow_regime700_drift0.003_rho0.995 | grid | 2500 | 150 | 4.0% [1.8, 8.5] | 9.3% [5.6, 15.1] | 80.44 of 102 | {'exogenous': 11841, 'responsive': 225} | too_few |
| slow_regime700_drift0.003_rho0.995 | grid | 4000 | 150 | 4.0% [1.8, 8.5] | 8.0% [4.6, 13.5] | 94.43 of 102 | {'exogenous': 13976, 'responsive': 188} | too_few |
| slow_regime700_drift0.003_rho0.999 | grid | 2500 | 150 | 4.0% [1.8, 8.5] | 7.3% [4.1, 12.7] | 74.55 of 102 | {'exogenous': 11058, 'responsive': 125} | too_few |
| slow_regime700_drift0.0_rho0.999 | grid | 2500 | 150 | 6.0% [3.2, 11.0] | 9.3% [5.6, 15.1] | 72.85 of 102 | {'exogenous': 10757, 'responsive': 170} | too_few |
| slow_regime100_drift0.003_rho0.9 | level | 2500 | 150 | 1.3% [0.4, 4.7] | 9.3% [5.6, 15.1] | 20.57 of 48 | {'exogenous': 3064, 'responsive': 21} | too_few |
| slow_regime400_drift0.003_rho0.98 | level | 2500 | 150 | 4.0% [1.8, 8.5] | 8.0% [4.6, 13.5] | 2.25 of 48 | {'exogenous': 327, 'responsive': 10} | too_few |
| slow_regime400_drift0.003_rho0.995 | level | 2500 | 150 | 0.7% [0.1, 3.7] | 1.3% [0.4, 4.7] | 0.11 of 48 | {'exogenous': 17} | too_few |
| slow_regime700_drift0.003_rho0.995 | level | 2500 | 150 | 0.7% [0.1, 3.7] | 0.7% [0.1, 3.7] | 0.12 of 48 | {'exogenous': 18} | too_few |
| slow_regime700_drift0.003_rho0.995 | level | 4000 | 150 | 2.7% [1.0, 6.7] | 5.3% [2.7, 10.2] | 0.27 of 48 | {'exogenous': 40} | too_few |
| slow_regime700_drift0.003_rho0.999 | level | 2500 | 150 | 4.7% [2.3, 9.3] | 4.7% [2.3, 9.3] | 0.23 of 48 | {'exogenous': 34} | too_few |
| slow_regime700_drift0.0_rho0.999 | level | 2500 | 150 | 1.3% [0.4, 4.7] | 2.0% [0.7, 5.7] | 0.23 of 48 | {'exogenous': 33, 'responsive': 2} | too_few |

## Probes A and B

| Probe A rule | h | Bars | Seen | Eligible | Dropped | Upper | Lower | Mean t | Status |
|---|---|---|---|---|---|---|---|---|---|

| Probe B cell | Family | Bars | Searches | Any false 5% | Any false 10% | Admitted | Verdict |
|---|---|---|---|---|---|---|---|
| boundary/B/level@rows2500_regime100_drift0.003_rho0.9 | level | 2500 | 100 | 1.0% [0.2, 5.4] | 6.0% [2.8, 12.5] | 20.93 of 48 | too_few |
| control/B/grid@rows2500_regime700_drift0.003_rho0.995 | grid | 2500 | 100 | 1.0% [0.2, 5.4] | 4.0% [1.6, 9.8] | 80.8 of 102 | too_few |
| control/B/level@rows2500_regime700_drift0.0_rho0.999 | level | 2500 | 100 | 1.0% [0.2, 5.4] | 3.0% [1.0, 8.5] | 0.24 of 48 | too_few |
| trap/B/level@rows2500_regime400_drift0.003_rho0.98 | level | 2500 | 100 | 6.0% [2.8, 12.5] | 8.0% [4.1, 15.0] | 2.17 of 48 | too_few |
| trap/B/level@rows2500_regime400_drift0.003_rho0.995 | level | 2500 | 100 | 2.0% [0.5, 7.0] | 3.0% [1.0, 8.5] | 0.11 of 48 | too_few |
| trap/B/level@rows2500_regime700_drift0.003_rho0.995 | level | 2500 | 100 | 3.0% [1.0, 8.5] | 4.0% [1.6, 9.8] | 0.13 of 48 | too_few |
| trap/B/level@rows2500_regime700_drift0.003_rho0.999 | level | 2500 | 100 | 4.0% [1.6, 9.8] | 6.0% [2.8, 12.5] | 0.25 of 48 | too_few |
| trap/B/level@rows4000_regime700_drift0.003_rho0.995 | level | 4000 | 100 | 1.0% [0.2, 5.4] | 1.0% [0.2, 5.4] | 0.1 of 48 | too_few |
| slow_regime100_drift0.003_rho0.9 | grid | 2500 | 150 | 3.3% [1.4, 7.6] | 8.0% [4.6, 13.5] | 101.07 of 102 | too_few |
| slow_regime400_drift0.003_rho0.98 | grid | 2500 | 150 | 1.3% [0.4, 4.7] | 6.7% [3.7, 11.8] | 90.76 of 102 | too_few |
| slow_regime400_drift0.003_rho0.995 | grid | 2500 | 150 | 3.3% [1.4, 7.6] | 6.7% [3.7, 11.8] | 79.9 of 102 | too_few |
| slow_regime700_drift0.003_rho0.995 | grid | 2500 | 150 | 4.0% [1.8, 8.5] | 9.3% [5.6, 15.1] | 80.44 of 102 | too_few |
| slow_regime700_drift0.003_rho0.995 | grid | 4000 | 150 | 4.0% [1.8, 8.5] | 8.0% [4.6, 13.5] | 94.43 of 102 | too_few |
| slow_regime700_drift0.003_rho0.999 | grid | 2500 | 150 | 4.0% [1.8, 8.5] | 7.3% [4.1, 12.7] | 74.55 of 102 | too_few |
| slow_regime700_drift0.0_rho0.999 | grid | 2500 | 150 | 6.0% [3.2, 11.0] | 9.3% [5.6, 15.1] | 72.85 of 102 | too_few |
| slow_regime100_drift0.003_rho0.9 | level | 2500 | 150 | 1.3% [0.4, 4.7] | 9.3% [5.6, 15.1] | 20.57 of 48 | too_few |
| slow_regime400_drift0.003_rho0.98 | level | 2500 | 150 | 4.0% [1.8, 8.5] | 8.0% [4.6, 13.5] | 2.25 of 48 | too_few |
| slow_regime400_drift0.003_rho0.995 | level | 2500 | 150 | 0.7% [0.1, 3.7] | 1.3% [0.4, 4.7] | 0.11 of 48 | too_few |
| slow_regime700_drift0.003_rho0.995 | level | 2500 | 150 | 0.7% [0.1, 3.7] | 0.7% [0.1, 3.7] | 0.12 of 48 | too_few |
| slow_regime700_drift0.003_rho0.995 | level | 4000 | 150 | 2.7% [1.0, 6.7] | 5.3% [2.7, 10.2] | 0.27 of 48 | too_few |
| slow_regime700_drift0.003_rho0.999 | level | 2500 | 150 | 4.7% [2.3, 9.3] | 4.7% [2.3, 9.3] | 0.23 of 48 | too_few |
| slow_regime700_drift0.0_rho0.999 | level | 2500 | 150 | 1.3% [0.4, 4.7] | 2.0% [0.7, 5.7] | 0.23 of 48 | too_few |

## (d) Power

| Method | Cells at or above 90% of B1 | By bars: cells at or above, cells, lowest ratio |
|---|---|---|
| single, s3 | 53 of 64 | {'700': [7, 16, 0.6875], '1200': [14, 16, 0.8684], '2500': [16, 16, 1.0], '4000': [16, 16, 1.0]} |
| single, i1 | 35 of 64 | {'700': [0, 16, 0.2143], '1200': [5, 16, 0.6974], '2500': [15, 16, 0.856], '4000': [15, 16, 0.8857]} |
| single, s2 | 38 of 64 | {'700': [1, 16, 0.6047], '1200': [6, 16, 0.6974], '2500': [15, 16, 0.856], '4000': [16, 16, 0.92]} |
| family, s3 | 10 of 16 | |
| family, s3_refuse | 10 of 16 | |
| family, i1 | 5 of 16 | |
| family, tier | 8 of 16 | |

| Tournament cell | Pipeline | Worlds | Found a true rule | False claim | Any false 5% | Any false 10% |
|---|---|---|---|---|---|---|
| decoy/features_shift/linear@3 | baseline | 50 | 0.0% [0.0, 7.1] | 22.0% [12.8, 35.2] | 16.0% [8.3, 28.5] | 22.0% [12.8, 35.2] |
| decoy/features_shift/linear@3 | lab.stat02:pipeline | 50 | 0.0% [0.0, 7.1] | 10.0% [4.3, 21.4] | 4.0% [1.1, 13.5] | 10.0% [4.3, 21.4] |
| decoy/features_shift/linear@3 | lab.stat03:pipeline | 50 | 0.0% [0.0, 7.1] | 4.0% [1.1, 13.5] | 4.0% [1.1, 13.5] | 4.0% [1.1, 13.5] |
| decoy/returns_shift/linear@3 | baseline | 50 | 0.0% [0.0, 7.1] | 6.0% [2.1, 16.2] | 0.0% [0.0, 7.1] | 6.0% [2.1, 16.2] |
| decoy/returns_shift/linear@3 | lab.stat02:pipeline | 50 | 0.0% [0.0, 7.1] | 6.0% [2.1, 16.2] | 6.0% [2.1, 16.2] | 6.0% [2.1, 16.2] |
| decoy/returns_shift/linear@3 | lab.stat03:pipeline | 50 | 0.0% [0.0, 7.1] | 4.0% [1.1, 13.5] | 4.0% [1.1, 13.5] | 4.0% [1.1, 13.5] |
| decoy/returns_sign/linear@3 | baseline | 50 | 0.0% [0.0, 7.1] | 14.0% [7.0, 26.2] | 8.0% [3.2, 18.8] | 14.0% [7.0, 26.2] |
| decoy/returns_sign/linear@3 | lab.stat02:pipeline | 50 | 0.0% [0.0, 7.1] | 8.0% [3.2, 18.8] | 6.0% [2.1, 16.2] | 8.0% [3.2, 18.8] |
| decoy/returns_sign/linear@3 | lab.stat03:pipeline | 50 | 0.0% [0.0, 7.1] | 6.0% [2.1, 16.2] | 4.0% [1.1, 13.5] | 6.0% [2.1, 16.2] |
| effect/linear@1 | baseline | 50 | 4.0% [1.1, 13.5] | 10.0% [4.3, 21.4] | 6.0% [2.1, 16.2] | 10.0% [4.3, 21.4] |
| effect/linear@1 | i1_candidate | 50 | 0.0% [0.0, 7.1] | 12.0% [5.6, 23.8] | 8.0% [3.2, 18.8] | 12.0% [5.6, 23.8] |
| effect/linear@1 | lab.stat02:pipeline | 50 | 8.0% [3.2, 18.8] | 14.0% [7.0, 26.2] | 8.0% [3.2, 18.8] | 14.0% [7.0, 26.2] |
| effect/linear@1 | lab.stat03:pipeline | 50 | 14.0% [7.0, 26.2] | 12.0% [5.6, 23.8] | 6.0% [2.1, 16.2] | 12.0% [5.6, 23.8] |
| effect/linear@1 | lab.stat03:pipeline_refuse | 50 | 0.0% [0.0, 7.1] | 12.0% [5.6, 23.8] | 8.0% [3.2, 18.8] | 12.0% [5.6, 23.8] |
| effect/linear@3 | baseline | 100 | 91.0% [83.8, 95.2] | 13.0% [7.8, 21.0] | 5.0% [2.2, 11.2] | 13.0% [7.8, 21.0] |
| effect/linear@3 | i1_candidate | 100 | 0.0% [0.0, 3.7] | 6.0% [2.8, 12.5] | 2.0% [0.5, 7.0] | 6.0% [2.8, 12.5] |
| effect/linear@3 | lab.stat02:pipeline | 100 | 87.0% [79.0, 92.2] | 11.0% [6.3, 18.6] | 8.0% [4.1, 15.0] | 11.0% [6.3, 18.6] |
| effect/linear@3 | lab.stat03:pipeline | 100 | 95.0% [88.8, 97.8] | 9.0% [4.8, 16.2] | 7.0% [3.4, 13.8] | 9.0% [4.8, 16.2] |
| effect/linear@3 | lab.stat03:pipeline_refuse | 100 | 0.0% [0.0, 3.7] | 9.0% [4.8, 16.2] | 5.0% [2.2, 11.2] | 9.0% [4.8, 16.2] |

## Cost

| Test | Tests or searches | Seconds each | Recomputations of the rule |
|---|---|---|---|
| single | batch | b1 | 772000 | 0.000282 | 0.0 |
| single | batch | i1 | 772000 | 0.000423 | 0.0 |
| single | batch | s2 | 772000 | 0.000111 | 0.0 |
| single | batch | s3 | 772000 | 0.001196 | 0.0 |
| family | columns | b1 | 400 | 0.03344 |  |
| family | columns | i1 | 400 | 0.04836 |  |
| family | columns | s3 | 400 | 0.09916 |  |
| family | columns | tier | 400 | 0.04235 |  |
| family | grid | b1 | 3250 | 0.10675 |  |
| family | grid | i1 | 3250 | 0.17888 |  |
| family | grid | s3 | 3250 | 0.39944 |  |
| family | grid | s3_refuse | 1200 | 0.38066 |  |
| family | grid | tier | 3250 | 0.10333 |  |
| family | level | b1 | 1750 | 0.03623 |  |
| family | level | i1 | 1750 | 0.06062 |  |
| family | level | s3 | 1750 | 0.12412 |  |
| family | level | tier | 1750 | 0.03789 |  |
| family | market_grid | b1 | 150 | 0.0671 |  |
| family | market_grid | i1 | 150 | 0.11486 |  |
| family | market_grid | s3 | 150 | 0.20918 |  |
| family | market_grid | tier | 150 | 0.11723 |  |
| family | market_grid_exogenous | b1 | 150 | 0.0718 |  |
| family | market_grid_exogenous | i1 | 150 | 0.12403 |  |
| family | market_grid_exogenous | s3 | 150 | 0.27065 |  |
| family | market_grid_exogenous | tier | 150 | 0.11667 |  |
| family | market_level | b1 | 150 | 0.01559 |  |
| family | market_level | i1 | 150 | 0.02746 |  |
| family | market_level | s3 | 150 | 0.05527 |  |
| family | market_level | tier | 150 | 0.02149 |  |
| family | market_level_exogenous | b1 | 150 | 0.01488 |  |
| family | market_level_exogenous | i1 | 150 | 0.02498 |  |
| family | market_level_exogenous | s3 | 150 | 0.0508 |  |
| family | market_level_exogenous | tier | 150 | 0.01695 |  |
| family | panel | b1 | 400 | 0.05113 |  |
| family | panel | i1 | 400 | 0.09524 |  |
| family | panel | s3 | 400 | 0.17266 |  |
| family | panel | tier | 400 | 0.06446 |  |
| family | pricemix | b1 | 200 | 0.00543 |  |
| family | pricemix | i1 | 200 | 0.00722 |  |
| family | pricemix | s3 | 200 | 0.02732 |  |
| family | pricemix | s3_rec | 200 | 0.80875 |  |
| family | pricemix | tier | 200 | 0.00856 |  |
| family | stressmap | b1 | 1400 | 0.03698 |  |
| family | stressmap | i1 | 1400 | 0.0563 |  |
| family | stressmap | s3 | 1400 | 0.12846 |  |
| family | stressmap | tier | 1400 | 0.04735 |  |
