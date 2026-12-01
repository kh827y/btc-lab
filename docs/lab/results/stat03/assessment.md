# STAT-03 assessment: suite `report`, scale 1

Built by `python -m lab.stat03_assess` from the result file; nothing here is typed by hand.
Synthetic worlds only. A rate measured here is not a statement about a market.

Method `stat03/45b5838ef7e0`, code `0799859f7424a0d6…`, protocol commit `cd6303cbcc08a51f96e36d17afa8c5abdcbe5d86`, seeds [50000000, 52211999], run complete: True.

## Criteria

| Criterion | Result | Met |
|---|---|---|
| (b) single tests: every measurement of a true null complete and valid | exogenous: 1150 valid, 8 failed, 868 incomplete; price_path: 161 valid, 7 failed, 0 incomplete; responsive: 803 valid, 72 failed, 2136 incomplete | not met for the method as a whole; 2114 measurements are valid and claimed, failed and incomplete ones are not claimed |
| (c) families on null worlds and null/trap cells | {'calibrated': 20, 'failed': 1, 'holds, partly refused': 10, 'refused': 25} | not met |
| (d) power at least 90% of B1, single | 57 of 64 cells | not met |
| (d) power at least 90% of B1, family | 12 of 16 cells | not met |
| (d) positive control, reading R2 (`lab.stat03:pipeline`) | 94.6% [92.3, 96.3] of 500 worlds | met |
| (d) positive control, reading R1_refused (`lab.stat03:pipeline_refuse`) | 0.0% [0.0, 0.8] of 500 worlds | not met |

## (b) Single tests of the candidate, by assigned class

| Class | Valid | Failed | Incomplete | Worst tail (complete) | Worst abs. mean t |
|---|---|---|---|---|---|
| exogenous | 1150 | 8 | 868 | 6.9% | 0.09 |
| price_path | 161 | 7 | 0 | 7.6% | 0.13 |
| responsive | 803 | 72 | 2136 | 10.5% | 0.27 |

By true class and assigned class:

| True -> assigned | Valid | Failed | Incomplete |
|---|---|---|---|
| exogenous -> exogenous | 1039 | 7 | 382 |
| exogenous -> responsive | 0 | 0 | 1318 |
| price_path -> price_path | 161 | 7 | 0 |
| responsive -> exogenous | 111 | 1 | 486 |
| responsive -> responsive | 803 | 72 | 818 |

By world and assigned class:

| World, class | Valid | Failed | Incomplete | Worst tail | Worst abs. mean t |
|---|---|---|---|---|---|
| ar | exogenous | 135 | 0 | 57 | 6.2% | 0.06 |
| ar | responsive | 6 | 0 | 182 | 5.4% | 0.05 |
| drift100 | exogenous | 133 | 2 | 57 | 6.6% | 0.06 |
| drift100 | responsive | 42 | 8 | 206 | 6.8% | 0.13 |
| drift1400 | exogenous | 134 | 0 | 58 | 6.2% | 0.07 |
| drift1400 | responsive | 43 | 6 | 203 | 6.9% | 0.10 |
| drift400 | exogenous | 129 | 5 | 58 | 6.9% | 0.05 |
| drift400 | responsive | 28 | 21 | 203 | 8.4% | 0.14 |
| drift700 | exogenous | 135 | 0 | 57 | 6.4% | 0.07 |
| drift700 | responsive | 42 | 8 | 206 | 7.1% | 0.11 |
| endo | exogenous | 31 | 0 | 25 | 6.0% | 0.05 |
| endo | price_path | 19 | 5 | 0 | 7.6% | 0.13 |
| endo | responsive | 94 | 18 | 80 | 10.5% | 0.27 |
| garch | exogenous | 134 | 0 | 58 | 6.4% | 0.07 |
| garch | price_path | 24 | 0 | 0 | 5.6% | 0.04 |
| garch | responsive | 48 | 5 | 215 | 7.2% | 0.13 |
| indep | exogenous | 135 | 0 | 57 | 6.2% | 0.04 |
| indep | responsive | 49 | 1 | 117 | 6.1% | 0.12 |
| lev | price_path | 24 | 0 | 0 | 5.9% | 0.03 |
| linear | exogenous | 0 | 0 | 32 | 0.0% | 0.00 |
| linear | responsive | 0 | 0 | 32 | 0.0% | 0.00 |
| market | exogenous | 12 | 0 | 6 | 5.9% | 0.04 |
| market | price_path | 24 | 0 | 0 | 5.7% | 0.03 |
| market | responsive | 14 | 0 | 20 | 6.3% | 0.10 |
| market_regime_drift0.003 | exogenous | 12 | 0 | 6 | 5.8% | 0.04 |
| market_regime_drift0.003 | responsive | 4 | 0 | 18 | 6.2% | 0.06 |
| null_garch | price_path | 24 | 0 | 0 | 5.5% | 0.04 |
| resp | exogenous | 37 | 0 | 122 | 6.3% | 0.09 |
| resp | responsive | 147 | 1 | 206 | 6.6% | 0.05 |
| respa | exogenous | 35 | 1 | 123 | 6.6% | 0.05 |
| respa | responsive | 144 | 1 | 209 | 6.7% | 0.08 |
| skew | price_path | 22 | 2 | 0 | 6.9% | 0.07 |
| svjump | price_path | 24 | 0 | 0 | 6.3% | 0.04 |
| weak | exogenous | 88 | 0 | 152 | 6.2% | 0.07 |
| weak | responsive | 142 | 3 | 239 | 6.5% | 0.10 |

Failed measurements of the candidate:

| World | Rule | h | Bars | True -> assigned | Memory | Eligible | Upper tail | Lower tail | Mean t |
|---|---|---|---|---|---|---|---|---|---|
| resp | cum60_z90 | 28 | 2500 | responsive -> responsive | 49.329 | 2200 | 5.6% [4.7, 6.6] | 6.6% [5.6, 7.7] | -0.021 |
| respa | volm_raw | 28 | 2500 | responsive -> responsive | 72.537 | 2193 | 6.7% [5.8, 7.9] | 3.9% [3.2, 4.8] | +0.080 |
| respa | e90_raw | 28 | 700 | exogenous -> exogenous | 39.764 | 2100 | 6.6% [5.6, 7.8] | 5.1% [4.3, 6.2] | +0.047 |
| endo | absr_raw | 7 | 2500 | responsive -> responsive | 22.19 | 2600 | 6.8% [5.9, 7.8] | 4.3% [3.6, 5.1] | +0.075 |
| endo | ma200_z90 | 7 | 2500 | responsive -> responsive | 141.251 | 2176 | 2.6% [2.0, 3.4] | 10.5% [9.3, 11.8] | -0.262 |
| endo | ma200_z90 | 7 | 4000 | responsive -> responsive | 169.353 | 2493 | 4.2% [3.5, 5.1] | 8.6% [7.6, 9.8] | -0.142 |
| endo | lag3_raw | 28 | 700 | responsive -> responsive | 61.493 | 2074 | 3.6% [2.9, 4.5] | 5.9% [4.9, 7.0] | -0.106 |
| endo | lag3_raw | 28 | 1200 | responsive -> responsive | 77.58 | 2302 | 3.9% [3.2, 4.7] | 6.3% [5.3, 7.3] | -0.110 |
| endo | cum_raw | 28 | 2500 | responsive -> responsive | 141.722 | 2238 | 3.9% [3.2, 4.8] | 6.7% [5.7, 7.8] | -0.106 |
| endo | ma200_z90 | 28 | 2500 | responsive -> responsive | 148.765 | 2104 | 3.0% [2.3, 3.8] | 9.4% [8.2, 10.7] | -0.269 |
| endo | ma200_z90 | 28 | 4000 | responsive -> responsive | 178.363 | 2458 | 4.1% [3.4, 5.0] | 8.6% [7.5, 9.8] | -0.139 |
| endo | lag3_raw | 56 | 1200 | responsive -> responsive | 92.019 | 2075 | 3.7% [2.9, 4.6] | 6.8% [5.8, 8.0] | -0.132 |
| endo | lag3_raw | 56 | 4000 | responsive -> responsive | 130.661 | 2573 | 3.5% [2.9, 4.3] | 6.8% [5.9, 7.8] | -0.085 |
| endo | lag10_raw | 56 | 1200 | responsive -> responsive | 92.557 | 2022 | 3.6% [2.9, 4.5] | 6.4% [5.4, 7.5] | -0.077 |
| endo | cum_raw | 56 | 2500 | responsive -> responsive | 156.036 | 2089 | 3.5% [2.8, 4.4] | 7.2% [6.2, 8.4] | -0.122 |
| endo | cum_raw | 56 | 4000 | responsive -> responsive | 190.347 | 2405 | 4.0% [3.2, 4.8] | 6.6% [5.6, 7.6] | -0.063 |
| endo | cum_z90 | 56 | 2500 | responsive -> responsive | 71.959 | 2599 | 3.7% [3.0, 4.4] | 6.8% [5.9, 7.8] | -0.059 |
| endo | ma200_z90 | 56 | 4000 | responsive -> responsive | 189.46 | 2396 | 3.9% [3.2, 4.8] | 8.7% [7.6, 9.9] | -0.152 |
| endo | lag3_z90 | 90 | 1200 | responsive -> responsive | 81.734 | 2553 | 4.8% [4.1, 5.7] | 6.5% [5.6, 7.6] | -0.027 |
| endo | absr_raw | 90 | 1200 | responsive -> responsive | 88.739 | 2294 | 6.7% [5.7, 7.8] | 4.1% [3.4, 5.0] | +0.085 |
| endo | ma200_z90 | 90 | 4000 | responsive -> responsive | 203.467 | 2323 | 3.5% [2.8, 4.3] | 8.5% [7.5, 9.7] | -0.158 |
| weak | w20_98_raw | 7 | 700 | responsive -> responsive | 50.474 | 2006 | 4.9% [4.1, 6.0] | 6.4% [5.4, 7.5] | -0.041 |
| weak | w40_98_raw | 7 | 700 | responsive -> responsive | 50.419 | 2344 | 4.5% [3.7, 5.4] | 6.5% [5.6, 7.6] | -0.033 |
| weak | w20_98_raw | 56 | 1200 | responsive -> responsive | 92.643 | 2071 | 4.5% [3.7, 5.5] | 6.5% [5.5, 7.7] | -0.101 |
| drift100 | fb995_raw | 7 | 4000 | responsive -> responsive | 199.003 | 2179 | 3.8% [3.1, 4.7] | 6.6% [5.6, 7.7] | -0.115 |
| drift100 | fb98_z90 | 7 | 700 | responsive -> responsive | 38.462 | 2589 | 4.8% [4.0, 5.6] | 6.6% [5.7, 7.7] | -0.017 |
| drift100 | fb995_raw | 28 | 4000 | responsive -> responsive | 215.362 | 2033 | 3.4% [2.7, 4.3] | 6.7% [5.7, 7.9] | -0.135 |
| drift100 | fb98_z90 | 28 | 700 | responsive -> responsive | 51.007 | 2541 | 4.7% [4.0, 5.6] | 6.8% [5.9, 7.8] | -0.028 |
| drift100 | vol_raw | 28 | 700 | responsive -> exogenous | 59.268 | 2050 | 5.6% [4.7, 6.7] | 6.5% [5.5, 7.6] | -0.025 |
| drift100 | fb90_raw | 56 | 1200 | responsive -> responsive | 67.196 | 2518 | 4.8% [4.0, 5.7] | 6.8% [5.8, 7.8] | -0.055 |
| drift100 | fb98_z90 | 56 | 700 | responsive -> responsive | 62.398 | 2336 | 4.8% [4.0, 5.7] | 6.5% [5.5, 7.5] | -0.013 |
| drift100 | x98_z90 | 90 | 1200 | exogenous -> exogenous | 81.876 | 2493 | 6.6% [5.7, 7.7] | 4.7% [4.0, 5.6] | +0.051 |
| drift100 | fb90_raw | 90 | 1200 | responsive -> responsive | 89.56 | 2272 | 4.6% [3.8, 5.6] | 6.8% [5.8, 7.9] | -0.057 |
| drift100 | vol_raw | 90 | 4000 | responsive -> responsive | 146.565 | 2035 | 4.8% [3.9, 5.8] | 6.4% [5.4, 7.5] | -0.032 |
| drift1400 | fb98_raw | 7 | 4000 | responsive -> responsive | 83.019 | 2600 | 4.7% [3.9, 5.5] | 6.8% [5.9, 7.8] | -0.045 |
| drift1400 | fb995_raw | 7 | 4000 | responsive -> responsive | 199.412 | 2212 | 3.7% [3.0, 4.6] | 6.8% [5.8, 7.9] | -0.097 |
| drift1400 | fb98_raw | 28 | 1200 | responsive -> responsive | 78.273 | 2321 | 4.4% [3.7, 5.4] | 6.7% [5.7, 7.8] | -0.049 |
| drift1400 | fb995_raw | 28 | 4000 | responsive -> responsive | 215.466 | 2057 | 3.5% [2.8, 4.4] | 6.9% [5.9, 8.1] | -0.102 |
| drift1400 | fb98_raw | 56 | 1200 | responsive -> responsive | 91.625 | 2058 | 4.0% [3.3, 5.0] | 6.4% [5.4, 7.5] | -0.088 |
| drift1400 | fb90_raw | 90 | 4000 | responsive -> responsive | 106.987 | 2598 | 5.1% [4.3, 6.0] | 6.7% [5.8, 7.8] | -0.043 |
| drift400 | x98_raw | 7 | 2500 | exogenous -> exogenous | 78.844 | 2560 | 6.7% [5.8, 7.7] | 6.1% [5.3, 7.1] | +0.033 |
| drift400 | x98_raw | 7 | 4000 | exogenous -> exogenous | 82.958 | 2586 | 6.8% [5.9, 7.8] | 6.4% [5.5, 7.4] | +0.019 |
| drift400 | fb98_raw | 7 | 1200 | responsive -> responsive | 64.278 | 2470 | 5.1% [4.3, 6.0] | 7.2% [6.2, 8.3] | -0.048 |
| drift400 | fb98_raw | 7 | 2500 | responsive -> responsive | 78.009 | 2592 | 4.6% [3.9, 5.5] | 7.1% [6.2, 8.2] | -0.072 |
| drift400 | fb995_raw | 7 | 4000 | responsive -> responsive | 198.512 | 2256 | 5.4% [4.5, 6.4] | 8.4% [7.3, 9.6] | -0.135 |
| drift400 | x98_raw | 28 | 4000 | exogenous -> exogenous | 105.507 | 2570 | 6.7% [5.8, 7.7] | 6.1% [5.3, 7.1] | +0.010 |
| drift400 | fb90_raw | 28 | 700 | responsive -> responsive | 40.019 | 2562 | 4.1% [3.4, 5.0] | 6.6% [5.7, 7.7] | -0.070 |
| drift400 | fb98_raw | 28 | 700 | responsive -> responsive | 61.79 | 2001 | 3.4% [2.7, 4.3] | 6.4% [5.4, 7.6] | -0.102 |
| drift400 | fb98_raw | 28 | 1200 | responsive -> responsive | 78.84 | 2298 | 4.0% [3.2, 4.8] | 6.4% [5.5, 7.5] | -0.071 |
| drift400 | fb98_raw | 28 | 2500 | responsive -> responsive | 99.073 | 2565 | 4.6% [3.9, 5.5] | 6.9% [5.9, 7.9] | -0.070 |
| drift400 | fb98_raw | 28 | 4000 | responsive -> responsive | 105.44 | 2597 | 5.2% [4.4, 6.1] | 6.7% [5.8, 7.7] | -0.061 |
| drift400 | fb995_raw | 28 | 4000 | responsive -> responsive | 215.305 | 2111 | 4.6% [3.8, 5.6] | 8.1% [7.1, 9.4] | -0.140 |
| drift400 | vol_raw | 28 | 4000 | responsive -> responsive | 89.651 | 2068 | 6.8% [5.8, 7.9] | 5.5% [4.6, 6.5] | +0.021 |
| drift400 | x98_raw | 56 | 4000 | exogenous -> exogenous | 130.857 | 2568 | 6.5% [5.6, 7.5] | 6.4% [5.5, 7.4] | -0.002 |
| drift400 | fb90_raw | 56 | 700 | responsive -> responsive | 58.824 | 2358 | 4.0% [3.3, 4.9] | 6.7% [5.7, 7.7] | -0.069 |
| drift400 | fb90_raw | 56 | 1200 | responsive -> responsive | 66.675 | 2532 | 3.8% [3.1, 4.6] | 6.8% [5.8, 7.8] | -0.081 |
| drift400 | fb90_raw | 56 | 2500 | responsive -> responsive | 71.536 | 2598 | 4.2% [3.5, 5.0] | 7.0% [6.0, 8.0] | -0.100 |
| drift400 | fb98_raw | 56 | 1200 | responsive -> responsive | 92.997 | 2042 | 3.6% [2.9, 4.5] | 6.4% [5.4, 7.5] | -0.088 |
| drift400 | fb98_raw | 56 | 2500 | responsive -> responsive | 120.888 | 2503 | 4.2% [3.5, 5.1] | 6.8% [5.9, 7.9] | -0.064 |
| drift400 | x98_raw | 90 | 4000 | exogenous -> exogenous | 159.134 | 2533 | 5.8% [4.9, 6.7] | 6.9% [6.0, 8.0] | -0.005 |
| drift400 | fb90_raw | 90 | 1200 | responsive -> responsive | 88.672 | 2284 | 3.7% [3.0, 4.5] | 7.7% [6.6, 8.8] | -0.096 |
| drift400 | fb90_raw | 90 | 2500 | responsive -> responsive | 103.864 | 2560 | 3.5% [2.9, 4.3] | 7.0% [6.1, 8.0] | -0.111 |
| drift400 | fb90_raw | 90 | 4000 | responsive -> responsive | 107.21 | 2595 | 4.7% [3.9, 5.5] | 7.1% [6.1, 8.1] | -0.071 |
| drift400 | fb98_raw | 90 | 2500 | responsive -> responsive | 142.423 | 2365 | 3.7% [3.0, 4.5] | 6.9% [5.9, 7.9] | -0.077 |
| drift400 | fb98_raw | 90 | 4000 | responsive -> responsive | 159.293 | 2555 | 4.1% [3.4, 5.0] | 6.8% [5.9, 7.9] | -0.077 |
| drift400 | vol_raw | 90 | 4000 | responsive -> responsive | 144.619 | 2045 | 6.6% [5.6, 7.8] | 4.2% [3.4, 5.2] | +0.035 |
| drift700 | fb98_raw | 7 | 4000 | responsive -> responsive | 83.739 | 2598 | 4.9% [4.1, 5.7] | 6.5% [5.7, 7.6] | -0.056 |
| drift700 | fb995_raw | 7 | 4000 | responsive -> responsive | 198.783 | 2211 | 4.9% [4.1, 5.9] | 7.1% [6.1, 8.3] | -0.075 |
| drift700 | vol_raw | 7 | 2500 | responsive -> responsive | 57.945 | 2002 | 6.5% [5.5, 7.7] | 5.8% [4.9, 7.0] | +0.008 |
| drift700 | fb98_raw | 28 | 700 | responsive -> responsive | 62.02 | 2040 | 3.3% [2.6, 4.2] | 6.2% [5.2, 7.3] | -0.111 |
| drift700 | fb995_raw | 28 | 4000 | responsive -> responsive | 215.751 | 2068 | 4.4% [3.6, 5.4] | 6.7% [5.7, 7.8] | -0.068 |
| drift700 | fb90_raw | 56 | 700 | responsive -> responsive | 59.296 | 2343 | 4.7% [3.9, 5.6] | 6.5% [5.6, 7.6] | -0.058 |
| drift700 | fb90_raw | 56 | 2500 | responsive -> responsive | 72.164 | 2595 | 4.0% [3.3, 4.8] | 6.6% [5.7, 7.6] | -0.074 |
| drift700 | fb90_raw | 90 | 2500 | responsive -> responsive | 104.038 | 2556 | 3.9% [3.2, 4.7] | 6.7% [5.7, 7.7] | -0.074 |
| garch | value_low | 7 | 2500 | responsive -> responsive | 109.173 | 2084 | 7.2% [6.2, 8.4] | 3.7% [3.0, 4.6] | +0.134 |
| garch | fb98_raw | 28 | 700 | responsive -> responsive | 61.925 | 2045 | 3.9% [3.2, 4.8] | 6.0% [5.1, 7.1] | -0.110 |
| garch | value_low | 28 | 4000 | responsive -> responsive | 170.537 | 2388 | 6.8% [5.9, 7.9] | 4.6% [3.8, 5.5] | +0.089 |
| garch | value_low | 56 | 4000 | responsive -> responsive | 185.546 | 2312 | 7.0% [6.0, 8.1] | 4.4% [3.6, 5.3] | +0.099 |
| garch | value_low | 90 | 4000 | responsive -> responsive | 202.138 | 2216 | 6.6% [5.6, 7.7] | 4.4% [3.6, 5.4] | +0.094 |
| indep | value_low | 7 | 2500 | responsive -> responsive | 114.139 | 2125 | 5.8% [4.9, 6.9] | 3.2% [2.5, 4.0] | +0.125 |
| skew | dip_rank365 | 7 | 700 | price_path -> price_path | 41.01 | 2415 | 6.5% [5.6, 7.6] | 3.9% [3.2, 4.8] | +0.039 |
| skew | dip_ret30 | 28 | 2500 | price_path -> price_path | 52.337 | 2200 | 6.9% [5.9, 8.0] | 4.3% [3.5, 5.2] | +0.058 |
| endo | dip_rank365 | 7 | 2500 | price_path -> price_path | 125.078 | 2196 | 7.0% [6.0, 8.2] | 4.3% [3.6, 5.3] | +0.103 |
| endo | dip_ret30 | 7 | 700 | price_path -> price_path | 29.402 | 2198 | 6.8% [5.8, 7.9] | 3.5% [2.8, 4.3] | +0.134 |
| endo | dip_ret30 | 7 | 2500 | price_path -> price_path | 37.92 | 2200 | 7.4% [6.4, 8.6] | 3.8% [3.1, 4.7] | +0.117 |
| endo | dip_rank365 | 28 | 2500 | price_path -> price_path | 145.695 | 2196 | 7.6% [6.5, 8.7] | 4.6% [3.8, 5.6] | +0.096 |
| endo | dip_ret30 | 28 | 700 | price_path -> price_path | 44.943 | 2194 | 6.0% [5.1, 7.1] | 3.4% [2.7, 4.3] | +0.121 |

## Comparators on the same worlds (their own tables)

| Method | Class | Valid | Failed | Incomplete | Worst tail | Worst abs. mean t |
|---|---|---|---|---|---|---|
| b1 | exogenous | 1251 | 292 | 483 | 16.4% | 0.09 |
| b1 | price_path | 0 | 147 | 21 | 15.4% | 0.84 |
| b1 | responsive | 414 | 787 | 1810 | 19.0% | 0.91 |
| i1 | exogenous | 1061 | 5 | 960 | 7.1% | 0.09 |
| i1 | price_path | 0 | 0 | 168 | 0.0% | 0.00 |
| i1 | responsive | 185 | 10 | 2816 | 7.1% | 0.19 |
| s2 | exogenous | 1402 | 23 | 903 | 7.3% | 0.15 |
| s2 | price_path | 10 | 60 | 98 | 12.7% | 0.45 |
| s2 | responsive | 356 | 319 | 2324 | 11.6% | 0.42 |
| s2flip | price_path | 9 | 9 | 30 | 8.0% | 0.23 |

## (c) Family cells in which every member is a true null

| Method | calibrated | holds, partly refused | refused | failed | too_few |
|---|---|---|---|---|---|
| s3 | 20 | 10 | 25 | 1 | 0 |
| b1 | 6 | 0 | 0 | 0 | 0 |
| i1 | 6 | 0 | 0 | 0 | 0 |
| tier | 19 | 13 | 23 | 1 | 0 |

| World | Family | Bars | Searches | Any false 5% | Any false 10% | Members admitted (mean of size) | Class mix | Verdict |
|---|---|---|---|---|---|---|---|---|
| boundary/B/level@rows2500_regime100_drift0.003_rho0.9 | level | 2500 | 2000 | 3.8% [3.0, 4.7] | 8.9% [7.8, 10.3] | 20.93 of 48 | {'exogenous': 41210, 'responsive': 654} | holds, partly refused |
| control/B/grid@rows2500_regime700_drift0.003_rho0.995 | grid | 2500 | 2000 | 3.6% [2.9, 4.5] | 7.5% [6.4, 8.7] | 80.28 of 102 | {'exogenous': 158324, 'responsive': 2235} | calibrated |
| control/B/level@rows2500_regime700_drift0.0_rho0.999 | level | 2500 | 2000 | 2.1% [1.5, 2.8] | 3.5% [2.8, 4.4] | 0.24 of 48 | {'exogenous': 484, 'responsive': 5} | refused |
| market/null/grid | market_grid | 2500 | 2000 | 4.0% [3.2, 5.0] | 9.3% [8.1, 10.7] | 72.73 of 102 | {'exogenous': 43377, 'responsive': 102086} | calibrated |
| market/null/level | market_level | 2500 | 2000 | 0.7% [0.4, 1.2] | 1.2% [0.8, 1.8] | 0.07 of 24 | {'exogenous': 106, 'responsive': 40} | refused |
| market/regime/grid_exogenous | market_grid_exogenous | 2500 | 2000 | 4.0% [3.3, 5.0] | 8.0% [6.8, 9.2] | 73.32 of 102 | {'exogenous': 97291, 'responsive': 49358} | calibrated |
| market/regime/level_exogenous | market_level_exogenous | 2500 | 2000 | 0.5% [0.3, 1.0] | 1.1% [0.7, 1.6] | 0.05 of 16 | {'exogenous': 91, 'responsive': 1} | refused |
| trap/B/level@rows2500_regime400_drift0.003_rho0.98 | level | 2500 | 2000 | 3.9% [3.1, 4.8] | 7.6% [6.5, 8.8] | 2.28 of 48 | {'exogenous': 4506, 'responsive': 47} | refused |
| trap/B/level@rows2500_regime400_drift0.003_rho0.995 | level | 2500 | 2000 | 1.7% [1.2, 2.4] | 2.6% [2.0, 3.5] | 0.14 of 48 | {'exogenous': 275, 'responsive': 1} | refused |
| trap/B/level@rows2500_regime700_drift0.003_rho0.995 | level | 2500 | 2000 | 1.9% [1.4, 2.6] | 3.0% [2.4, 3.9] | 0.13 of 48 | {'exogenous': 265, 'responsive': 2} | refused |
| trap/B/level@rows2500_regime700_drift0.003_rho0.999 | level | 2500 | 2000 | 5.5% [4.6, 6.6] | 7.2% [6.1, 8.4] | 0.25 of 48 | {'exogenous': 500, 'responsive': 4} | refused |
| trap/B/level@rows4000_regime700_drift0.003_rho0.995 | level | 4000 | 2000 | 1.8% [1.3, 2.5] | 2.9% [2.2, 3.7] | 0.17 of 48 | {'exogenous': 331, 'responsive': 1} | refused |
| garch | pricemix | 2500 | 2000 | 4.6% [3.8, 5.6] | 8.4% [7.3, 9.7] | 9.76 of 18 | {'exogenous': 9546, 'price_path': 4173, 'responsive': 5793} | calibrated |
| indep | pricemix | 2500 | 2000 | 5.0% [4.1, 6.0] | 9.0% [7.9, 10.4] | 9.58 of 18 | {'exogenous': 9590, 'price_path': 5563, 'responsive': 4002} | calibrated |
| ar | stressmap | 2500 | 2000 | 4.0% [3.2, 5.0] | 8.2% [7.1, 9.5] | 30.59 of 88 | {'exogenous': 40827, 'price_path': 6114, 'responsive': 14234} | holds, partly refused |
| ar | stressmap | 700 | 2000 | 2.9% [2.3, 3.8] | 7.3% [6.2, 8.5] | 3.92 of 88 | {'exogenous': 5725, 'price_path': 93, 'responsive': 2020} | refused |
| drift100 | stressmap | 2500 | 2000 | 5.5% [4.5, 6.5] | 10.0% [8.7, 11.3] | 30.21 of 88 | {'exogenous': 41279, 'price_path': 4695, 'responsive': 14452} | holds, partly refused |
| drift100 | stressmap | 700 | 2000 | 5.1% [4.2, 6.1] | 9.3% [8.1, 10.7] | 4.07 of 88 | {'exogenous': 5968, 'price_path': 76, 'responsive': 2088} | refused |
| drift1400 | stressmap | 2500 | 2000 | 4.1% [3.3, 5.1] | 8.1% [6.9, 9.3] | 29.6 of 88 | {'exogenous': 40959, 'price_path': 4005, 'responsive': 14231} | holds, partly refused |
| drift1400 | stressmap | 700 | 2000 | 4.2% [3.5, 5.2] | 9.2% [8.0, 10.5] | 3.95 of 88 | {'exogenous': 5842, 'price_path': 169, 'responsive': 1892} | refused |
| drift400 | stressmap | 2500 | 2000 | 4.9% [4.0, 5.9] | 8.9% [7.8, 10.3] | 29.56 of 88 | {'exogenous': 41467, 'price_path': 3443, 'responsive': 14214} | holds, partly refused |
| drift400 | stressmap | 700 | 2000 | 4.4% [3.6, 5.4] | 8.9% [7.8, 10.3] | 3.94 of 88 | {'exogenous': 5803, 'price_path': 140, 'responsive': 1944} | refused |
| drift700 | stressmap | 2500 | 2000 | 3.5% [2.8, 4.5] | 7.2% [6.2, 8.5] | 29.66 of 88 | {'exogenous': 41328, 'price_path': 3589, 'responsive': 14409} | holds, partly refused |
| drift700 | stressmap | 700 | 2000 | 4.6% [3.8, 5.6] | 8.8% [7.6, 10.1] | 3.94 of 88 | {'exogenous': 5654, 'price_path': 150, 'responsive': 2070} | refused |
| garch | stressmap | 2500 | 2000 | 4.8% [3.9, 5.8] | 9.2% [8.0, 10.5] | 30.51 of 88 | {'exogenous': 40891, 'price_path': 5882, 'responsive': 14252} | holds, partly refused |
| garch | stressmap | 700 | 2000 | 3.8% [3.0, 4.7] | 7.8% [6.7, 9.0] | 3.95 of 88 | {'exogenous': 5841, 'price_path': 79, 'responsive': 1972} | refused |
| indep | stressmap | 2500 | 2000 | 4.9% [4.0, 5.9] | 9.9% [8.7, 11.3] | 36.91 of 88 | {'exogenous': 48823, 'price_path': 11380, 'responsive': 13625} | holds, partly refused |
| indep | stressmap | 700 | 2000 | 4.8% [3.9, 5.8] | 10.9% [9.7, 12.4] | 7.72 of 88 | {'exogenous': 11960, 'price_path': 425, 'responsive': 3046} | refused |
| null_ar | grid | 2500 | 2000 | 4.8% [3.9, 5.8] | 8.4% [7.3, 9.7] | 99.69 of 102 | {'exogenous': 164425, 'responsive': 34954} | calibrated |
| null_drift | grid | 2500 | 2000 | 4.4% [3.6, 5.4] | 9.2% [8.0, 10.5] | 99.82 of 102 | {'exogenous': 164768, 'responsive': 34877} | calibrated |
| null_feedback | grid | 2500 | 2000 | 5.1% [4.2, 6.1] | 9.7% [8.5, 11.1] | 99.81 of 102 | {'exogenous': 4477, 'responsive': 195133} | calibrated |
| null_garch | grid | 2500 | 2000 | 5.2% [4.4, 6.3] | 10.3% [9.1, 11.8] | 99.83 of 102 | {'exogenous': 162950, 'responsive': 36714} | calibrated |
| null_iid | grid | 2500 | 2000 | 4.3% [3.5, 5.3] | 10.4% [9.1, 11.8] | 101.42 of 102 | {'exogenous': 202810, 'responsive': 36} | calibrated |
| null_persistent | grid | 2500 | 2000 | 4.7% [3.9, 5.7] | 8.7% [7.5, 10.0] | 85.84 of 102 | {'exogenous': 135797, 'responsive': 35881} | calibrated |
| respa | panel | 2500 | 2000 | 4.3% [3.5, 5.3] | 7.8% [6.8, 9.1] | 84.88 of 118 | {'exogenous': 39208, 'responsive': 130551} | calibrated |
| respa | panel | 700 | 2000 | 5.3% [4.4, 6.4] | 10.7% [9.4, 12.1] | 8.87 of 118 | {'exogenous': 6780, 'responsive': 10965} | refused |
| resp | panel | 2500 | 2000 | 4.4% [3.6, 5.4] | 9.7% [8.4, 11.0] | 80.98 of 118 | {'exogenous': 38006, 'responsive': 123951} | calibrated |
| resp | panel | 700 | 2000 | 4.7% [3.8, 5.7] | 8.3% [7.2, 9.6] | 8.09 of 118 | {'exogenous': 6411, 'responsive': 9759} | refused |
| endo | columns | 2500 | 2000 | 6.3% [5.4, 7.5] | 10.1% [8.9, 11.5] | 16.55 of 48 | {'exogenous': 9774, 'responsive': 23324} | failed |
| endo | columns | 700 | 2000 | 2.8% [2.1, 3.6] | 5.5% [4.6, 6.6] | 1.32 of 48 | {'exogenous': 998, 'responsive': 1640} | refused |
| weak | columns | 2500 | 2000 | 4.0% [3.3, 5.0] | 8.8% [7.6, 10.1] | 42.74 of 96 | {'exogenous': 33898, 'responsive': 51573} | holds, partly refused |
| weak | columns | 700 | 2000 | 4.0% [3.3, 5.0] | 7.9% [6.8, 9.2] | 4.41 of 96 | {'exogenous': 4467, 'responsive': 4352} | refused |
| slow_regime100_drift0.003_rho0.9 | grid | 2500 | 2000 | 4.9% [4.0, 5.9] | 9.0% [7.9, 10.4] | 100.99 of 102 | {'exogenous': 199676, 'responsive': 2305} | calibrated |
| slow_regime400_drift0.003_rho0.98 | grid | 2500 | 2000 | 4.8% [3.9, 5.8] | 10.0% [8.8, 11.4] | 91.43 of 102 | {'exogenous': 180389, 'responsive': 2468} | calibrated |
| slow_regime400_drift0.003_rho0.995 | grid | 2500 | 2000 | 4.0% [3.2, 5.0] | 8.0% [6.8, 9.2] | 80.5 of 102 | {'exogenous': 158318, 'responsive': 2677} | calibrated |
| slow_regime700_drift0.003_rho0.995 | grid | 2500 | 2000 | 4.0% [3.3, 5.0] | 7.2% [6.2, 8.5] | 80.49 of 102 | {'exogenous': 158414, 'responsive': 2574} | calibrated |
| slow_regime700_drift0.003_rho0.995 | grid | 4000 | 2000 | 4.3% [3.5, 5.3] | 7.3% [6.3, 8.6] | 93.72 of 102 | {'exogenous': 186624, 'responsive': 806} | calibrated |
| slow_regime700_drift0.003_rho0.999 | grid | 2500 | 2000 | 4.2% [3.5, 5.2] | 7.8% [6.8, 9.1] | 72.66 of 102 | {'exogenous': 142874, 'responsive': 2436} | calibrated |
| slow_regime700_drift0.0_rho0.999 | grid | 2500 | 2000 | 5.5% [4.6, 6.6] | 10.6% [9.3, 12.0] | 72.42 of 102 | {'exogenous': 142812, 'responsive': 2036} | calibrated |
| slow_regime100_drift0.003_rho0.9 | level | 2500 | 2000 | 5.7% [4.7, 6.7] | 11.6% [10.2, 13.0] | 20.95 of 48 | {'exogenous': 41330, 'responsive': 567} | holds, partly refused |
| slow_regime400_drift0.003_rho0.98 | level | 2500 | 2000 | 4.4% [3.6, 5.4] | 7.1% [6.1, 8.4] | 2.3 of 48 | {'exogenous': 4515, 'responsive': 88} | refused |
| slow_regime400_drift0.003_rho0.995 | level | 2500 | 2000 | 2.2% [1.6, 2.9] | 3.4% [2.7, 4.3] | 0.15 of 48 | {'exogenous': 302, 'responsive': 6} | refused |
| slow_regime700_drift0.003_rho0.995 | level | 2500 | 2000 | 2.0% [1.5, 2.7] | 3.0% [2.4, 3.9] | 0.14 of 48 | {'exogenous': 285, 'responsive': 3} | refused |
| slow_regime700_drift0.003_rho0.995 | level | 4000 | 2000 | 2.2% [1.7, 3.0] | 3.3% [2.6, 4.2] | 0.18 of 48 | {'exogenous': 364, 'responsive': 2} | refused |
| slow_regime700_drift0.003_rho0.999 | level | 2500 | 2000 | 4.7% [3.9, 5.7] | 6.6% [5.5, 7.7] | 0.24 of 48 | {'exogenous': 465, 'responsive': 10} | refused |
| slow_regime700_drift0.0_rho0.999 | level | 2500 | 2000 | 2.4% [1.8, 3.1] | 4.2% [3.4, 5.1] | 0.26 of 48 | {'exogenous': 512, 'responsive': 2} | refused |

## Probes A and B

| Probe A rule | h | Bars | Seen | Eligible | Dropped | Upper | Lower | Mean t | Status |
|---|---|---|---|---|---|---|---|---|---|
| trend_z200 | 7 | 700 | 2200 | 2184 | {'no usable rows': 16} | 5.4% [4.5, 6.4] | 4.7% [3.9, 5.7] | 0.0031 | valid |
| trend_z200 | 7 | 2500 | 2200 | 2200 | {} | 4.8% [4.0, 5.7] | 4.9% [4.1, 5.9] | 0.0256 | valid |
| mom_ret90 | 7 | 700 | 2200 | 2200 | {} | 4.9% [4.0, 5.8] | 4.3% [3.5, 5.2] | 0.0084 | valid |
| mom_ret90 | 7 | 2500 | 2200 | 2200 | {} | 5.3% [4.4, 6.3] | 5.2% [4.4, 6.2] | 0.0078 | valid |
| dip_rank365 | 7 | 700 | 3400 | 2554 | {'no usable rows': 822, 'reference': 24} | 5.4% [4.6, 6.3] | 5.2% [4.4, 6.2] | 0.041 | valid |
| dip_rank365 | 7 | 2500 | 2200 | 2196 | {'no usable rows': 4} | 4.7% [3.9, 5.7] | 4.7% [3.9, 5.7] | 0.0084 | valid |
| dip_ret30 | 7 | 700 | 2200 | 2200 | {} | 5.5% [4.7, 6.6] | 5.0% [4.2, 6.0] | 0.0288 | valid |
| dip_ret30 | 7 | 2500 | 2200 | 2200 | {} | 5.4% [4.5, 6.4] | 5.3% [4.5, 6.3] | -0.0024 | valid |
| trend_z200 | 28 | 700 | 2200 | 2180 | {'no usable rows': 20} | 5.3% [4.4, 6.3] | 5.4% [4.5, 6.4] | -0.0035 | valid |
| trend_z200 | 28 | 2500 | 2200 | 2200 | {} | 4.8% [4.0, 5.8] | 5.2% [4.3, 6.2] | 0.0086 | valid |
| mom_ret90 | 28 | 700 | 2200 | 2200 | {} | 4.7% [3.9, 5.6] | 4.4% [3.6, 5.3] | -0.0107 | valid |
| mom_ret90 | 28 | 2500 | 2200 | 2200 | {} | 4.9% [4.1, 5.9] | 5.1% [4.2, 6.1] | 0.0012 | valid |
| dip_rank365 | 28 | 700 | 3400 | 2470 | {'no usable rows': 902, 'reference': 28} | 4.9% [4.1, 5.8] | 4.8% [4.0, 5.7] | 0.0344 | valid |
| dip_rank365 | 28 | 2500 | 2200 | 2196 | {'no usable rows': 4} | 5.1% [4.2, 6.1] | 4.6% [3.8, 5.6] | 0.0042 | valid |
| dip_ret30 | 28 | 700 | 2200 | 2200 | {} | 4.6% [3.8, 5.6] | 5.0% [4.2, 6.0] | 0.0248 | valid |
| dip_ret30 | 28 | 2500 | 2200 | 2200 | {} | 5.4% [4.5, 6.4] | 5.4% [4.5, 6.4] | 0.0077 | valid |
| trend_z200 | 90 | 700 | 2200 | 2163 | {'no usable rows': 37} | 4.9% [4.0, 5.8] | 4.7% [3.9, 5.6] | 0.0085 | valid |
| trend_z200 | 90 | 2500 | 2200 | 2200 | {} | 4.8% [4.0, 5.8] | 5.0% [4.2, 6.0] | 0.0174 | valid |
| mom_ret90 | 90 | 700 | 2200 | 2200 | {} | 4.8% [4.0, 5.8] | 4.9% [4.0, 5.8] | 0.0006 | valid |
| mom_ret90 | 90 | 2500 | 2200 | 2200 | {} | 5.1% [4.3, 6.1] | 4.8% [4.0, 5.7] | 0.0248 | valid |
| dip_rank365 | 90 | 700 | 3400 | 2253 | {'no usable rows': 1105, 'reference': 42} | 5.5% [4.6, 6.5] | 4.6% [3.8, 5.5] | 0.033 | valid |
| dip_rank365 | 90 | 2500 | 2200 | 2195 | {'no usable rows': 5} | 5.2% [4.3, 6.2] | 4.9% [4.1, 5.9] | 0.0026 | valid |
| dip_ret30 | 90 | 700 | 2200 | 2199 | {'no usable rows': 1} | 5.3% [4.5, 6.3] | 5.1% [4.2, 6.1] | 0.0406 | valid |
| dip_ret30 | 90 | 2500 | 2200 | 2200 | {} | 4.2% [3.4, 5.1] | 4.9% [4.0, 5.8] | -0.0109 | valid |

| Probe B cell | Family | Bars | Searches | Any false 5% | Any false 10% | Admitted | Verdict |
|---|---|---|---|---|---|---|---|
| boundary/B/level@rows2500_regime100_drift0.003_rho0.9 | level | 2500 | 2000 | 3.8% [3.0, 4.7] | 8.9% [7.8, 10.3] | 20.93 of 48 | holds, partly refused |
| control/B/grid@rows2500_regime700_drift0.003_rho0.995 | grid | 2500 | 2000 | 3.6% [2.9, 4.5] | 7.5% [6.4, 8.7] | 80.28 of 102 | calibrated |
| control/B/level@rows2500_regime700_drift0.0_rho0.999 | level | 2500 | 2000 | 2.1% [1.5, 2.8] | 3.5% [2.8, 4.4] | 0.24 of 48 | refused |
| trap/B/level@rows2500_regime400_drift0.003_rho0.98 | level | 2500 | 2000 | 3.9% [3.1, 4.8] | 7.6% [6.5, 8.8] | 2.28 of 48 | refused |
| trap/B/level@rows2500_regime400_drift0.003_rho0.995 | level | 2500 | 2000 | 1.7% [1.2, 2.4] | 2.6% [2.0, 3.5] | 0.14 of 48 | refused |
| trap/B/level@rows2500_regime700_drift0.003_rho0.995 | level | 2500 | 2000 | 1.9% [1.4, 2.6] | 3.0% [2.4, 3.9] | 0.13 of 48 | refused |
| trap/B/level@rows2500_regime700_drift0.003_rho0.999 | level | 2500 | 2000 | 5.5% [4.6, 6.6] | 7.2% [6.1, 8.4] | 0.25 of 48 | refused |
| trap/B/level@rows4000_regime700_drift0.003_rho0.995 | level | 4000 | 2000 | 1.8% [1.3, 2.5] | 2.9% [2.2, 3.7] | 0.17 of 48 | refused |
| slow_regime100_drift0.003_rho0.9 | grid | 2500 | 2000 | 4.9% [4.0, 5.9] | 9.0% [7.9, 10.4] | 100.99 of 102 | calibrated |
| slow_regime400_drift0.003_rho0.98 | grid | 2500 | 2000 | 4.8% [3.9, 5.8] | 10.0% [8.8, 11.4] | 91.43 of 102 | calibrated |
| slow_regime400_drift0.003_rho0.995 | grid | 2500 | 2000 | 4.0% [3.2, 5.0] | 8.0% [6.8, 9.2] | 80.5 of 102 | calibrated |
| slow_regime700_drift0.003_rho0.995 | grid | 2500 | 2000 | 4.0% [3.3, 5.0] | 7.2% [6.2, 8.5] | 80.49 of 102 | calibrated |
| slow_regime700_drift0.003_rho0.995 | grid | 4000 | 2000 | 4.3% [3.5, 5.3] | 7.3% [6.3, 8.6] | 93.72 of 102 | calibrated |
| slow_regime700_drift0.003_rho0.999 | grid | 2500 | 2000 | 4.2% [3.5, 5.2] | 7.8% [6.8, 9.1] | 72.66 of 102 | calibrated |
| slow_regime700_drift0.0_rho0.999 | grid | 2500 | 2000 | 5.5% [4.6, 6.6] | 10.6% [9.3, 12.0] | 72.42 of 102 | calibrated |
| slow_regime100_drift0.003_rho0.9 | level | 2500 | 2000 | 5.7% [4.7, 6.7] | 11.6% [10.2, 13.0] | 20.95 of 48 | holds, partly refused |
| slow_regime400_drift0.003_rho0.98 | level | 2500 | 2000 | 4.4% [3.6, 5.4] | 7.1% [6.1, 8.4] | 2.3 of 48 | refused |
| slow_regime400_drift0.003_rho0.995 | level | 2500 | 2000 | 2.2% [1.6, 2.9] | 3.4% [2.7, 4.3] | 0.15 of 48 | refused |
| slow_regime700_drift0.003_rho0.995 | level | 2500 | 2000 | 2.0% [1.5, 2.7] | 3.0% [2.4, 3.9] | 0.14 of 48 | refused |
| slow_regime700_drift0.003_rho0.995 | level | 4000 | 2000 | 2.2% [1.7, 3.0] | 3.3% [2.6, 4.2] | 0.18 of 48 | refused |
| slow_regime700_drift0.003_rho0.999 | level | 2500 | 2000 | 4.7% [3.9, 5.7] | 6.6% [5.5, 7.7] | 0.24 of 48 | refused |
| slow_regime700_drift0.0_rho0.999 | level | 2500 | 2000 | 2.4% [1.8, 3.1] | 4.2% [3.4, 5.1] | 0.26 of 48 | refused |

## (d) Power

| Method | Cells at or above 90% of B1 | By bars: cells at or above, cells, lowest ratio |
|---|---|---|
| single, s3 | 57 of 64 | {'700': [9, 16, 0.7714], '1200': [16, 16, 0.9303], '2500': [16, 16, 1.0132], '4000': [16, 16, 1.0015]} |
| single, i1 | 36 of 64 | {'700': [0, 16, 0.2655], '1200': [5, 16, 0.7488], '2500': [15, 16, 0.8905], '4000': [16, 16, 0.9349]} |
| single, s2 | 36 of 64 | {'700': [0, 16, 0.5855], '1200': [6, 16, 0.744], '2500': [14, 16, 0.8905], '4000': [16, 16, 0.9349]} |
| family, s3 | 12 of 16 | |
| family, s3_refuse | 14 of 16 | |
| family, i1 | 7 of 16 | |
| family, tier | 11 of 16 | |

| Tournament cell | Pipeline | Worlds | Found a true rule | False claim | Any false 5% | Any false 10% |
|---|---|---|---|---|---|---|
| decoy/features_shift/linear@3 | baseline | 2000 | 0.0% [0.0, 0.2] | 11.8% [10.5, 13.3] | 6.0% [5.0, 7.1] | 11.8% [10.5, 13.3] |
| decoy/features_shift/linear@3 | lab.stat02:pipeline | 2000 | 0.0% [0.0, 0.2] | 9.9% [8.7, 11.3] | 5.0% [4.1, 6.0] | 9.9% [8.7, 11.3] |
| decoy/features_shift/linear@3 | lab.stat03:pipeline | 2000 | 0.0% [0.0, 0.2] | 10.5% [9.3, 12.0] | 5.2% [4.3, 6.3] | 10.5% [9.3, 12.0] |
| decoy/returns_shift/linear@3 | baseline | 2000 | 0.0% [0.0, 0.2] | 11.1% [9.8, 12.5] | 5.2% [4.4, 6.3] | 11.1% [9.8, 12.5] |
| decoy/returns_shift/linear@3 | lab.stat02:pipeline | 2000 | 0.0% [0.0, 0.2] | 8.9% [7.7, 10.2] | 4.2% [3.4, 5.2] | 8.9% [7.7, 10.2] |
| decoy/returns_shift/linear@3 | lab.stat03:pipeline | 2000 | 0.0% [0.0, 0.2] | 9.0% [7.8, 10.3] | 4.5% [3.6, 5.4] | 9.0% [7.8, 10.3] |
| decoy/returns_sign/linear@3 | baseline | 2000 | 0.0% [0.0, 0.2] | 9.5% [8.3, 10.9] | 4.7% [3.8, 5.7] | 9.5% [8.3, 10.9] |
| decoy/returns_sign/linear@3 | lab.stat02:pipeline | 2000 | 0.0% [0.0, 0.2] | 9.3% [8.2, 10.7] | 5.0% [4.1, 6.0] | 9.3% [8.2, 10.7] |
| decoy/returns_sign/linear@3 | lab.stat03:pipeline | 2000 | 0.0% [0.0, 0.2] | 9.4% [8.2, 10.8] | 5.0% [4.1, 6.0] | 9.4% [8.2, 10.8] |
| effect/conditional@1 | baseline | 500 | 7.0% [5.1, 9.6] | 11.4% [8.9, 14.5] | 6.4% [4.6, 8.9] | 11.4% [8.9, 14.5] |
| effect/conditional@1 | i1_candidate | 500 | 0.2% [0.0, 1.1] | 11.2% [8.7, 14.3] | 4.0% [2.6, 6.1] | 11.2% [8.7, 14.3] |
| effect/conditional@1 | lab.stat02:pipeline | 500 | 6.8% [4.9, 9.4] | 10.0% [7.7, 12.9] | 4.6% [3.1, 6.8] | 10.0% [7.7, 12.9] |
| effect/conditional@1 | lab.stat03:pipeline | 500 | 8.8% [6.6, 11.6] | 10.0% [7.7, 12.9] | 6.2% [4.4, 8.7] | 10.0% [7.7, 12.9] |
| effect/conditional@1 | lab.stat03:pipeline_refuse | 500 | 0.0% [0.0, 0.8] | 11.0% [8.5, 14.0] | 6.4% [4.6, 8.9] | 11.0% [8.5, 14.0] |
| effect/linear@0.2 | baseline | 500 | 1.0% [0.4, 2.3] | 10.2% [7.8, 13.2] | 4.8% [3.2, 7.0] | 10.2% [7.8, 13.2] |
| effect/linear@0.2 | i1_candidate | 500 | 0.0% [0.0, 0.8] | 8.0% [5.9, 10.7] | 3.2% [2.0, 5.1] | 8.0% [5.9, 10.7] |
| effect/linear@0.2 | lab.stat02:pipeline | 500 | 1.0% [0.4, 2.3] | 6.4% [4.6, 8.9] | 3.6% [2.3, 5.6] | 6.4% [4.6, 8.9] |
| effect/linear@0.2 | lab.stat03:pipeline | 500 | 1.6% [0.8, 3.1] | 8.6% [6.4, 11.4] | 4.6% [3.1, 6.8] | 8.6% [6.4, 11.4] |
| effect/linear@0.2 | lab.stat03:pipeline_refuse | 500 | 0.0% [0.0, 0.8] | 10.0% [7.7, 12.9] | 4.6% [3.1, 6.8] | 10.0% [7.7, 12.9] |
| effect/linear@0.5 | baseline | 500 | 3.0% [1.8, 4.9] | 9.0% [6.8, 11.8] | 4.4% [2.9, 6.6] | 9.0% [6.8, 11.8] |
| effect/linear@0.5 | i1_candidate | 500 | 0.0% [0.0, 0.8] | 10.8% [8.4, 13.8] | 5.8% [4.1, 8.2] | 10.8% [8.4, 13.8] |
| effect/linear@0.5 | lab.stat02:pipeline | 500 | 3.4% [2.1, 5.4] | 9.2% [7.0, 12.1] | 5.2% [3.6, 7.5] | 9.2% [7.0, 12.1] |
| effect/linear@0.5 | lab.stat03:pipeline | 500 | 3.6% [2.3, 5.6] | 8.6% [6.4, 11.4] | 4.2% [2.8, 6.3] | 8.6% [6.4, 11.4] |
| effect/linear@0.5 | lab.stat03:pipeline_refuse | 500 | 0.0% [0.0, 0.8] | 10.0% [7.7, 12.9] | 5.8% [4.1, 8.2] | 10.0% [7.7, 12.9] |
| effect/linear@1 | baseline | 500 | 12.2% [9.6, 15.4] | 8.6% [6.4, 11.4] | 4.6% [3.1, 6.8] | 8.6% [6.4, 11.4] |
| effect/linear@1 | i1_candidate | 500 | 0.0% [0.0, 0.8] | 8.8% [6.6, 11.6] | 3.8% [2.4, 5.9] | 8.8% [6.6, 11.6] |
| effect/linear@1 | lab.stat02:pipeline | 500 | 11.6% [9.1, 14.7] | 7.2% [5.2, 9.8] | 3.0% [1.8, 4.9] | 7.2% [5.2, 9.8] |
| effect/linear@1 | lab.stat03:pipeline | 500 | 18.0% [14.9, 21.6] | 7.2% [5.2, 9.8] | 2.8% [1.7, 4.6] | 7.2% [5.2, 9.8] |
| effect/linear@1 | lab.stat03:pipeline_refuse | 500 | 0.0% [0.0, 0.8] | 9.4% [7.1, 12.3] | 4.6% [3.1, 6.8] | 9.4% [7.1, 12.3] |
| effect/linear@3 | baseline | 500 | 92.2% [89.5, 94.2] | 7.6% [5.6, 10.3] | 4.6% [3.1, 6.8] | 7.6% [5.6, 10.3] |
| effect/linear@3 | i1_candidate | 500 | 0.0% [0.0, 0.8] | 11.2% [8.7, 14.3] | 4.2% [2.8, 6.3] | 11.2% [8.7, 14.3] |
| effect/linear@3 | lab.stat02:pipeline | 500 | 91.8% [89.1, 93.9] | 7.6% [5.6, 10.3] | 4.4% [2.9, 6.6] | 7.6% [5.6, 10.3] |
| effect/linear@3 | lab.stat03:pipeline | 500 | 94.6% [92.3, 96.3] | 7.2% [5.2, 9.8] | 3.6% [2.3, 5.6] | 7.2% [5.2, 9.8] |
| effect/linear@3 | lab.stat03:pipeline_refuse | 500 | 0.0% [0.0, 0.8] | 9.4% [7.1, 12.3] | 5.0% [3.4, 7.3] | 9.4% [7.1, 12.3] |
| effect/single_regime@1 | baseline | 500 | 5.6% [3.9, 8.0] | 8.4% [6.3, 11.2] | 4.2% [2.8, 6.3] | 8.4% [6.3, 11.2] |
| effect/single_regime@1 | i1_candidate | 500 | 0.0% [0.0, 0.8] | 9.4% [7.1, 12.3] | 4.8% [3.2, 7.0] | 9.4% [7.1, 12.3] |
| effect/single_regime@1 | lab.stat02:pipeline | 500 | 5.0% [3.4, 7.3] | 9.8% [7.5, 12.7] | 4.6% [3.1, 6.8] | 9.8% [7.5, 12.7] |
| effect/single_regime@1 | lab.stat03:pipeline | 500 | 8.6% [6.4, 11.4] | 6.6% [4.7, 9.1] | 3.8% [2.4, 5.9] | 6.6% [4.7, 9.1] |
| effect/single_regime@1 | lab.stat03:pipeline_refuse | 500 | 0.0% [0.0, 0.8] | 9.4% [7.1, 12.3] | 5.4% [3.7, 7.7] | 9.4% [7.1, 12.3] |
| effect/threshold@1 | baseline | 500 | 2.6% [1.5, 4.4] | 7.6% [5.6, 10.3] | 3.4% [2.1, 5.4] | 7.6% [5.6, 10.3] |
| effect/threshold@1 | i1_candidate | 500 | 1.8% [0.9, 3.4] | 9.0% [6.8, 11.8] | 3.4% [2.1, 5.4] | 9.0% [6.8, 11.8] |
| effect/threshold@1 | lab.stat02:pipeline | 500 | 0.8% [0.3, 2.0] | 8.4% [6.3, 11.2] | 4.2% [2.8, 6.3] | 8.4% [6.3, 11.2] |
| effect/threshold@1 | lab.stat03:pipeline | 500 | 1.6% [0.8, 3.1] | 7.6% [5.6, 10.3] | 3.8% [2.4, 5.9] | 7.6% [5.6, 10.3] |
| effect/threshold@1 | lab.stat03:pipeline_refuse | 500 | 2.8% [1.7, 4.6] | 8.2% [6.1, 10.9] | 4.6% [3.1, 6.8] | 8.2% [6.1, 10.9] |

## Cost

| Test | Tests or searches | Seconds each | Recomputations of the rule |
|---|---|---|---|
| single | batch | b1 | 8374400 | 0.000153 | 0.0 |
| single | batch | i1 | 8374400 | 0.00023 | 0.0 |
| single | batch | s2 | 8374400 | 5.5e-05 | 0.0 |
| single | batch | s3 | 8374400 | 0.000625 | 0.0 |
| single | price path | b1 | 384000 | 8.4e-05 | 0.0 |
| single | price path | i1 | 384000 | 7e-05 | 0.0 |
| single | price path | s2 | 384000 | 2.6e-05 | 0.0 |
| single | price path | s2flip | 105600 | 0.027814 | 99.0 |
| single | price path | s3 | 409200 | 0.042803 | 123.9 |
| family | columns | s3 | 8000 | 0.06226 |  |
| family | columns | tier | 8000 | 0.03604 |  |
| family | grid | b1 | 20000 | 0.07454 |  |
| family | grid | i1 | 20000 | 0.12917 |  |
| family | grid | s3 | 36000 | 0.22206 |  |
| family | grid | s3_refuse | 8000 | 0.24942 |  |
| family | grid | tier | 36000 | 0.09012 |  |
| family | level | s3 | 28000 | 0.0885 |  |
| family | level | tier | 28000 | 0.04282 |  |
| family | market_grid | s3 | 2000 | 0.20429 |  |
| family | market_grid | tier | 2000 | 0.1129 |  |
| family | market_grid_exogenous | s3 | 2000 | 0.22933 |  |
| family | market_grid_exogenous | tier | 2000 | 0.11715 |  |
| family | market_level | s3 | 2000 | 0.05928 |  |
| family | market_level | tier | 2000 | 0.02743 |  |
| family | market_level_exogenous | s3 | 2000 | 0.05484 |  |
| family | market_level_exogenous | tier | 2000 | 0.02152 |  |
| family | panel | s3 | 8000 | 0.11677 |  |
| family | panel | tier | 8000 | 0.0695 |  |
| family | pricemix | s3 | 4000 | 0.03645 |  |
| family | pricemix | tier | 4000 | 0.01671 |  |
| family | stressmap | s3 | 28000 | 0.07122 |  |
| family | stressmap | tier | 28000 | 0.03993 |  |
