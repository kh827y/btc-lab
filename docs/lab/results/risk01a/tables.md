# RISK-01A tables

Rendered by `python -m lab.risk01a_tables --render` from `report.json` (suite `report`, complete: True, code `cbe1ae192ad8`, choice `b029ba962a2e`). Rates are `rate [95% Wilson] (count/computed)`.
Synthetic worlds only; nothing here is a statement about a market.

## T1. The VAL-01 mechanism, stated first

Worlds whose volatility has levels (`regime`, `breaks`, `decline`), features that are persistent (`x_ar999`) or trending (`x_trend`) and independent of the price. For each target/score and test: the largest one-sided 5% rejection rate over those cells, the four horizons and the five sample sizes, for the symmetric pair, which is an exact null of equal accuracy.

### T1a. Against a non-adaptive reference (unconditional variance, expanding empirical quantiles)

| target/score | test | largest rate | cell | h | bars | tail |
|---|---|---|---|---|---|---|
| rv/mse_log | hln | 50.4% [48.2, 52.5] (1058/2100) | decline/x_trend | 7 | 2500 | upper |
| rv/mse_log | sub | 50.4% [48.2, 52.5] (1058/2100) | decline/x_trend | 7 | 2500 | upper |
| rv/mse_log | nw3 | 50.4% [48.2, 52.5] (1058/2100) | decline/x_trend | 7 | 2500 | upper |
| rv/mse_log | fb05 | 25.9% [24.1, 27.8] (544/2100) | decline/x_ar999 | 7 | 700 | lower |
| rv/mse_log | bm4 | 24.9% [23.1, 26.8] (523/2100) | decline/x_ar999 | 7 | 700 | lower |
| rv/qlike | hln | 47.5% [45.3, 49.6] (997/2100) | decline/x_trend | 7 | 2500 | upper |
| rv/qlike | sub | 48.0% [45.8, 50.1] (1007/2100) | decline/x_trend | 7 | 2500 | upper |
| rv/qlike | nw3 | 47.1% [45.0, 49.2] (989/2100) | decline/x_trend | 7 | 2500 | upper |
| rv/qlike | fb05 | 22.3% [20.6, 24.2] (469/2100) | decline/x_ar999 | 90 | 365 | upper |
| rv/qlike | bm4 | 18.8% [17.1, 20.5] (394/2100) | decline/x_ar999 | 28 | 365 | lower |
| rv/pinball | hln | 42.3% [40.2, 44.5] (889/2100) | decline/x_trend | 7 | 2500 | upper |
| rv/pinball | sub | 42.3% [40.2, 44.5] (889/2100) | decline/x_trend | 7 | 2500 | lower |
| rv/pinball | nw3 | 41.0% [38.9, 43.1] (860/2100) | decline/x_trend | 7 | 2500 | lower |
| rv/pinball | fb05 | 29.2% [27.3, 31.2] (614/2100) | decline/x_ar999 | 90 | 365 | upper |
| rv/pinball | bm4 | 22.5% [20.7, 24.3] (472/2100) | decline/x_ar999 | 28 | 365 | lower |
| rv/brier | hln | 40.4% [38.3, 42.5] (849/2100) | decline/x_ar999 | 7 | 2500 | lower |
| rv/brier | sub | 41.8% [39.7, 43.9] (878/2100) | decline/x_ar999 | 7 | 2500 | lower |
| rv/brier | nw3 | 38.4% [36.4, 40.5] (807/2100) | decline/x_trend | 90 | 365 | lower |
| rv/brier | fb05 | 25.7% [23.8, 27.6] (539/2100) | decline/x_ar999 | 90 | 365 | lower |
| rv/brier | bm4 | 18.1% [16.6, 19.8] (381/2100) | decline/x_ar999 | 28 | 365 | upper |
| rv/log | hln | 40.9% [38.8, 43.0] (859/2100) | decline/x_trend | 7 | 2500 | lower |
| rv/log | sub | 41.4% [39.3, 43.5] (870/2100) | decline/x_ar999 | 7 | 2500 | lower |
| rv/log | nw3 | 39.7% [37.6, 41.8] (833/2100) | breaks/x_trend | 7 | 2500 | upper |
| rv/log | fb05 | 25.9% [24.1, 27.8] (544/2100) | decline/x_ar999 | 90 | 365 | upper |
| rv/log | bm4 | 18.2% [16.6, 19.9] (383/2100) | decline/x_ar999 | 28 | 365 | upper |
| rv/crps | hln | 47.0% [44.9, 49.2] (988/2100) | decline/x_trend | 7 | 2500 | upper |
| rv/crps | sub | 47.9% [45.7, 50.0] (1005/2100) | decline/x_trend | 7 | 2500 | upper |
| rv/crps | nw3 | 46.1% [44.0, 48.2] (968/2100) | decline/x_trend | 7 | 2500 | upper |
| rv/crps | fb05 | 20.2% [18.6, 22.0] (425/2100) | decline/x_ar999 | 90 | 365 | upper |
| rv/crps | bm4 | 16.0% [14.5, 17.6] (336/2100) | decline/x_ar999 | 90 | 1065 | lower |
| mdd/pinball | hln | 44.3% [42.2, 46.5] (931/2100) | decline/x_trend | 7 | 2500 | upper |
| mdd/pinball | sub | 42.7% [40.6, 44.8] (896/2100) | decline/x_trend | 7 | 2500 | upper |
| mdd/pinball | nw3 | 44.0% [41.8, 46.1] (923/2100) | decline/x_trend | 7 | 2500 | upper |
| mdd/pinball | fb05 | 26.8% [24.9, 28.7] (562/2100) | decline/x_ar999 | 90 | 365 | upper |
| mdd/pinball | bm4 | 18.8% [17.1, 20.5] (394/2100) | decline/x_ar999 | 28 | 365 | lower |
| mdd/brier | hln | 39.3% [37.2, 41.4] (825/2100) | decline/x_ar999 | 7 | 2500 | lower |
| mdd/brier | sub | 39.4% [37.4, 41.5] (828/2100) | decline/x_ar999 | 7 | 2500 | lower |
| mdd/brier | nw3 | 38.1% [36.1, 40.2] (801/2100) | decline/x_ar999 | 7 | 2500 | lower |
| mdd/brier | fb05 | 22.0% [20.3, 23.9] (463/2100) | decline/x_ar999 | 90 | 365 | lower |
| mdd/brier | bm4 | 14.8% [13.4, 16.4] (311/2100) | breaks/x_ar999 | 7 | 365 | lower |
| mdd/log | hln | 43.8% [41.7, 45.9] (919/2100) | decline/x_trend | 7 | 2500 | lower |
| mdd/log | sub | 41.4% [39.3, 43.5] (870/2100) | decline/x_trend | 7 | 2500 | upper |
| mdd/log | nw3 | 42.9% [40.8, 45.0] (900/2100) | decline/x_trend | 7 | 2500 | lower |
| mdd/log | fb05 | 22.1% [20.4, 24.0] (465/2100) | decline/x_ar999 | 90 | 365 | lower |
| mdd/log | bm4 | 15.0% [13.5, 16.5] (314/2100) | breaks/x_ar999 | 7 | 365 | lower |
| mdd/crps | hln | 47.4% [45.3, 49.6] (996/2100) | decline/x_trend | 7 | 2500 | upper |
| mdd/crps | sub | 47.5% [45.4, 49.7] (998/2100) | decline/x_trend | 7 | 2500 | upper |
| mdd/crps | nw3 | 47.1% [45.0, 49.2] (989/2100) | decline/x_trend | 7 | 2500 | upper |
| mdd/crps | fb05 | 17.8% [16.2, 19.5] (374/2100) | breaks/x_ar999 | 90 | 365 | lower |
| mdd/crps | bm4 | 14.9% [13.4, 16.5] (313/2100) | regime/x_ar999 | 7 | 365 | upper |
| min/pinball | hln | 44.0% [41.9, 46.2] (925/2100) | decline/x_trend | 7 | 2500 | upper |
| min/pinball | sub | 40.2% [38.2, 42.4] (845/2100) | decline/x_trend | 7 | 2500 | upper |
| min/pinball | nw3 | 43.5% [41.4, 45.7] (914/2100) | decline/x_trend | 7 | 2500 | upper |
| min/pinball | fb05 | 24.5% [22.7, 26.4] (515/2100) | decline/x_ar999 | 90 | 365 | lower |
| min/pinball | bm4 | 16.4% [14.9, 18.0] (344/2100) | decline/x_ar999 | 28 | 365 | lower |
| min/brier | hln | 39.5% [37.5, 41.6] (830/2100) | decline/x_trend | 7 | 2500 | upper |
| min/brier | sub | 38.0% [35.9, 40.1] (798/2100) | decline/x_ar999 | 7 | 2500 | lower |
| min/brier | nw3 | 38.9% [36.8, 41.0] (816/2100) | decline/x_trend | 7 | 2500 | upper |
| min/brier | fb05 | 20.3% [18.6, 22.1] (426/2100) | decline/x_ar999 | 90 | 365 | lower |
| min/brier | bm4 | 14.0% [12.6, 15.6] (295/2100) | decline/x_ar999 | 7 | 1065 | lower |
| min/log | hln | 44.4% [42.3, 46.6] (933/2100) | decline/x_trend | 7 | 2500 | upper |
| min/log | sub | 41.0% [38.9, 43.1] (861/2100) | decline/x_trend | 7 | 2500 | lower |
| min/log | nw3 | 44.1% [42.0, 46.3] (927/2100) | decline/x_trend | 7 | 2500 | upper |
| min/log | fb05 | 20.5% [18.9, 22.3] (431/2100) | decline/x_ar999 | 90 | 365 | lower |
| min/log | bm4 | 14.0% [12.6, 15.5] (294/2100) | regime/x_ar999 | 7 | 365 | upper |
| min/crps | hln | 45.5% [43.4, 47.6] (955/2100) | decline/x_trend | 7 | 2500 | upper |
| min/crps | sub | 44.0% [41.9, 46.2] (925/2100) | decline/x_trend | 7 | 2500 | upper |
| min/crps | nw3 | 45.0% [42.9, 47.2] (946/2100) | decline/x_trend | 7 | 2500 | upper |
| min/crps | fb05 | 15.9% [14.4, 17.5] (334/2100) | breaks/x_ar999 | 90 | 365 | lower |
| min/crps | bm4 | 14.1% [12.7, 15.6] (296/2100) | regime/x_ar999 | 7 | 365 | upper |
| rv/qlike | pb_iid | 49.2% [47.1, 51.3] (1033/2100) | decline/x_trend | 28 | 2500 | upper |
| rv/qlike | pb_fb02 | 23.7% [21.9, 25.5] (497/2100) | decline/x_ar999 | 28 | 365 | lower |
| rv/qlike | pb_bm4 | 18.5% [16.9, 20.2] (389/2100) | decline/x_ar999 | 7 | 365 | lower |

### T1b. Against the best simple reference of each world

| target/score | test | largest rate | cell | h | bars | tail |
|---|---|---|---|---|---|---|
| rv/mse_log | hln | 30.2% [28.3, 32.2] (634/2100) | decline/x_ar999 | 7 | 2500 | lower |
| rv/mse_log | sub | 30.8% [28.8, 32.8] (646/2100) | decline/x_ar999 | 7 | 2500 | lower |
| rv/mse_log | nw3 | 32.1% [30.2, 34.2] (675/2100) | decline/x_ar999 | 90 | 365 | upper |
| rv/mse_log | fb05 | 15.1% [13.6, 16.7] (317/2100) | decline/x_ar999 | 90 | 365 | upper |
| rv/mse_log | bm4 | 10.1% [8.9, 11.5] (212/2100) | decline/x_ar999 | 90 | 2500 | upper |
| rv/qlike | hln | 23.6% [21.8, 25.4] (495/2100) | decline/x_ar999 | 7 | 2500 | lower |
| rv/qlike | sub | 24.3% [22.5, 26.2] (510/2100) | decline/x_ar999 | 7 | 2500 | lower |
| rv/qlike | nw3 | 34.4% [32.4, 36.4] (722/2100) | decline/x_ar999 | 90 | 365 | upper |
| rv/qlike | fb05 | 19.2% [17.6, 20.9] (403/2100) | decline/x_ar999 | 90 | 365 | upper |
| rv/qlike | bm4 | 13.3% [11.9, 14.9] (280/2100) | decline/x_ar999 | 28 | 365 | lower |
| rv/pinball | hln | 24.3% [22.5, 26.3] (496/2037) | regime/x_ar999 | 90 | 365 | upper |
| rv/pinball | sub | 21.6% [19.9, 23.4] (453/2100) | regime/x_ar999 | 90 | 365 | upper |
| rv/pinball | nw3 | 35.8% [33.7, 37.8] (751/2100) | regime/x_ar999 | 90 | 365 | upper |
| rv/pinball | fb05 | 22.8% [21.1, 24.7] (479/2100) | regime/x_ar999 | 90 | 365 | upper |
| rv/pinball | bm4 | 13.0% [11.6, 14.5] (273/2100) | regime/x_ar999 | 28 | 365 | upper |
| rv/brier | hln | 23.7% [21.8, 25.6] (466/1969) | decline/x_ar999 | 90 | 365 | upper |
| rv/brier | sub | 18.2% [16.6, 20.0] (377/2067) | decline/x_ar999 | 90 | 700 | lower |
| rv/brier | nw3 | 36.2% [34.1, 38.2] (755/2088) | decline/x_trend | 90 | 365 | lower |
| rv/brier | fb05 | 21.6% [19.9, 23.4] (450/2086) | decline/x_ar999 | 90 | 365 | upper |
| rv/brier | bm4 | 12.6% [11.2, 14.1] (263/2089) | decline/x_ar999 | 28 | 365 | upper |
| rv/log | hln | 25.5% [23.6, 27.5] (505/1979) | decline/x_ar999 | 90 | 365 | upper |
| rv/log | sub | 20.9% [19.2, 22.7] (435/2079) | decline/x_ar999 | 90 | 2500 | lower |
| rv/log | nw3 | 37.0% [34.9, 39.1] (772/2088) | decline/x_trend | 90 | 365 | lower |
| rv/log | fb05 | 23.5% [21.7, 25.4] (490/2086) | decline/x_ar999 | 90 | 365 | upper |
| rv/log | bm4 | 13.8% [12.4, 15.3] (288/2089) | decline/x_ar999 | 28 | 365 | lower |
| rv/crps | hln | 25.0% [23.2, 26.9] (525/2100) | decline/x_ar999 | 28 | 2500 | lower |
| rv/crps | sub | 24.3% [22.5, 26.2] (510/2100) | decline/x_ar999 | 7 | 2500 | lower |
| rv/crps | nw3 | 31.9% [29.9, 33.9] (669/2100) | decline/x_ar999 | 90 | 365 | upper |
| rv/crps | fb05 | 17.2% [15.7, 18.9] (362/2100) | decline/x_ar999 | 90 | 365 | upper |
| rv/crps | bm4 | 12.8% [11.4, 14.3] (269/2100) | decline/x_ar999 | 28 | 365 | lower |
| mdd/pinball | hln | 24.3% [22.5, 26.3] (487/2001) | regime/x_ar999 | 90 | 365 | upper |
| mdd/pinball | sub | 23.4% [21.6, 25.2] (491/2100) | regime/x_ar999 | 90 | 365 | upper |
| mdd/pinball | nw3 | 35.0% [32.9, 37.0] (734/2100) | regime/x_trend | 90 | 365 | lower |
| mdd/pinball | fb05 | 22.0% [20.2, 23.8] (461/2100) | regime/x_ar999 | 90 | 365 | upper |
| mdd/pinball | bm4 | 10.5% [9.2, 11.9] (220/2100) | regime/x_ar999 | 90 | 1065 | upper |
| mdd/brier | hln | 22.3% [20.5, 24.2] (440/1971) | decline/x_ar999 | 90 | 365 | lower |
| mdd/brier | sub | 19.3% [17.7, 21.1] (402/2080) | decline/x_ar999 | 56 | 365 | lower |
| mdd/brier | nw3 | 34.4% [32.4, 36.5] (721/2096) | decline/x_ar999 | 90 | 365 | lower |
| mdd/brier | fb05 | 20.5% [18.8, 22.2] (429/2096) | decline/x_ar999 | 90 | 365 | lower |
| mdd/brier | bm4 | 10.5% [9.3, 11.9] (221/2098) | decline/x_ar999 | 28 | 365 | lower |
| mdd/log | hln | 23.2% [21.4, 25.1] (461/1984) | decline/x_ar999 | 90 | 365 | lower |
| mdd/log | sub | 20.7% [19.0, 22.5] (430/2080) | decline/x_ar999 | 56 | 365 | lower |
| mdd/log | nw3 | 34.7% [32.7, 36.8] (728/2096) | decline/x_trend | 90 | 365 | lower |
| mdd/log | fb05 | 21.9% [20.1, 23.7] (458/2096) | decline/x_ar999 | 90 | 365 | lower |
| mdd/log | bm4 | 12.0% [10.6, 13.4] (251/2098) | decline/x_ar999 | 28 | 365 | upper |
| mdd/crps | hln | 16.1% [14.6, 17.7] (338/2100) | decline/x_ar999 | 28 | 2500 | upper |
| mdd/crps | sub | 15.5% [14.0, 17.1] (326/2100) | decline/x_ar999 | 28 | 2500 | upper |
| mdd/crps | nw3 | 27.0% [25.1, 28.9] (567/2100) | breaks/x_trend | 90 | 365 | upper |
| mdd/crps | fb05 | 11.7% [10.4, 13.1] (245/2100) | decline/x_ar999 | 56 | 365 | lower |
| mdd/crps | bm4 | 8.7% [7.5, 9.9] (182/2100) | decline/x_ar999 | 28 | 365 | upper |
| min/pinball | hln | 22.0% [20.2, 23.8] (437/1990) | breaks/x_ar999 | 90 | 365 | upper |
| min/pinball | sub | 23.4% [21.6, 25.2] (491/2100) | breaks/x_ar999 | 90 | 365 | lower |
| min/pinball | nw3 | 33.3% [31.3, 35.4] (700/2100) | breaks/x_trend | 90 | 365 | lower |
| min/pinball | fb05 | 19.7% [18.1, 21.5] (414/2100) | breaks/x_ar999 | 90 | 365 | lower |
| min/pinball | bm4 | 9.8% [8.6, 11.2] (206/2100) | breaks/x_trend | 28 | 365 | lower |
| min/brier | hln | 14.7% [13.1, 16.4] (260/1768) | breaks/x_ar999 | 90 | 365 | upper |
| min/brier | sub | 12.8% [11.5, 14.3] (269/2094) | decline/x_ar999 | 56 | 2500 | lower |
| min/brier | nw3 | 31.3% [29.3, 33.3] (651/2082) | decline/x_ar999 | 90 | 365 | lower |
| min/brier | fb05 | 12.7% [11.3, 14.3] (245/1924) | breaks/x_ar999 | 90 | 365 | lower |
| min/brier | bm4 | 8.1% [7.0, 9.3] (169/2098) | decline/x_ar999 | 90 | 1065 | lower |
| min/log | hln | 17.0% [15.3, 18.7] (328/1935) | decline/x_ar999 | 90 | 365 | upper |
| min/log | sub | 15.2% [13.8, 16.8] (319/2094) | decline/x_ar999 | 56 | 1500 | lower |
| min/log | nw3 | 31.9% [29.9, 34.0] (656/2056) | decline/x_ar999 | 90 | 365 | lower |
| min/log | fb05 | 14.3% [12.8, 15.8] (293/2056) | decline/x_ar999 | 90 | 365 | upper |
| min/log | bm4 | 9.2% [8.0, 10.5] (191/2086) | decline/x_ar999 | 90 | 1065 | lower |
| min/crps | hln | 14.4% [12.9, 16.0] (276/1917) | breaks/x_ar999 | 90 | 365 | upper |
| min/crps | sub | 9.1% [8.0, 10.5] (192/2100) | decline/x_ar999 | 56 | 2500 | lower |
| min/crps | nw3 | 28.7% [26.8, 30.7] (603/2100) | breaks/x_trend | 90 | 365 | upper |
| min/crps | fb05 | 12.5% [11.1, 14.0] (262/2100) | breaks/x_ar999 | 90 | 365 | lower |
| min/crps | bm4 | 7.2% [6.2, 8.4] (152/2100) | decline/x_ar999 | 90 | 1065 | lower |
| rv/qlike | pb_iid | 39.4% [37.4, 41.5] (828/2100) | decline/x_trend | 90 | 2500 | upper |
| rv/qlike | pb_fb02 | 17.0% [15.4, 18.6] (356/2100) | decline/x_ar999 | 56 | 700 | lower |
| rv/qlike | pb_bm4 | 12.7% [11.3, 14.2] (266/2100) | decline/x_ar999 | 28 | 365 | lower |

## T2. Criterion (a): validity of every combination

1460 combinations of target/score, horizon, bars and test; 78 null cells each. Bound on each rate: Wilson upper <= 0.075; |mean t| <= 0.1; at least 2000 computed simulations per cell. Counts are valid / failed / incomplete. `_d1`: the stationary or standardised features only (x_ar98, x_ar999_z90, x_trend_z90). Every combination with its numbers is in `combinations.csv`.

| test | upper | upper_d1 | strict | strict_d1 | stress | stress_d1 |
|---|---|---|---|---|---|---|
| hln | 0 / 269 / 11 | 11 / 253 / 16 | 0 / 269 / 11 | 0 / 266 / 14 | 0 / 278 / 2 | 0 / 266 / 14 |
| sub | 2 / 278 / 0 | 53 / 190 / 37 | 0 / 280 / 0 | 0 / 277 / 3 | 0 / 280 / 0 | 32 / 248 / 0 |
| nw3 | 0 / 280 / 0 | 0 / 280 / 0 | 0 / 280 / 0 | 0 / 280 / 0 | 0 / 280 / 0 | 0 / 280 / 0 |
| fb05 | 15 / 261 / 4 | 105 / 96 / 79 | 0 / 280 / 0 | 0 / 280 / 0 | 0 / 280 / 0 | 141 / 139 / 0 |
| bm4 | 16 / 218 / 46 | 128 / 20 / 132 | 0 / 238 / 42 | 0 / 238 / 42 | 0 / 238 / 42 | 193 / 45 / 42 |
| pb_iid | 0 / 20 / 0 | 0 / 20 / 0 | 0 / 20 / 0 | 0 / 20 / 0 | 0 / 20 / 0 | 0 / 20 / 0 |
| pb_fb02 | 0 / 20 / 0 | 11 / 9 / 0 | 0 / 20 / 0 | 0 / 20 / 0 | 0 / 20 / 0 | 8 / 12 / 0 |
| pb_bm4 | 0 / 17 / 3 | 16 / 1 / 3 | 0 / 17 / 3 | 0 / 17 / 3 | 0 / 17 / 3 | 14 / 3 / 3 |

Maps: per sample size (365, 700, 1065, 1500, 2500 bars) two symbols, every feature then stationary features only: V valid, F failed, – incomplete or refused.

### T2a. Reading `upper` (exact-null cells in both tails and the mean; nested cells in the upper tail)

**hln**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| rv/pinball | FF FF FF FF FV | FF FF FF FV FV | FF FF FF FF FF | F– FF FF FF FF |
| rv/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF F– | –– FF FF FF FF |
| rv/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| rv/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| mdd/pinball | FF FF FF FF FV | FF FF FF FV FV | FF FF FF FF FF | F– FF FF FF FF |
| mdd/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| mdd/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| mdd/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| min/pinball | FF FF FF FF FV | FF FF FF FV FF | FF FF FF FF FF | F– FF FF FF FF |
| min/brier | FF FF FF FF FF | FF FF FF FF FV | FF FF FF FF FF | –– FF FF FF FF |
| min/log | FF FF FF FF FF | FF FF FF FF FV | FF FF FF FF F– | –– FF FF FF FF |
| min/crps | FF FF FF FF FF | FF FF FF FF FV | FF FF FF FF FF | –– FF FF FF FF |

**sub**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FF FF FF | FF FF FF FF FF | FV FV FF FF FF | FV FV FV FV FV |
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FV FV FV FV FF |
| rv/pinball | FF FF FF FF FV | FF FF FF FV FV | FF FF FF FV FF | FF FV FV FV FF |
| rv/brier | FF FF FF FF FF | FF FF FF FF FF | F– F– F– F– F– | F– F– F– F– F– |
| rv/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF F– F– | F– F– F– F– F– |
| rv/crps | FF FF FF FF FF | FF FF FF FF FF | FV FV FF FV FF | FV FV FV FV FV |
| mdd/pinball | FF FF FF FF FF | FF FF FF FF FV | FF FF FF FV FV | FF FF FF FF FF |
| mdd/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF F– FF FF | F– F– F– F– F– |
| mdd/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF F– FF F– |
| mdd/crps | FF FF FF FF FF | FF FF FF FF FF | FV FV FV FV FV | VV VV FV FV FV |
| min/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/brier | FF FF FF FF FF | FF FF FF FF F– | FF FF FF F– F– | F– F– F– F– F– |
| min/log | FF FF FF FF FV | FF FF FF FF FF | FF FF FF FF F– | F– FF FF FF F– |
| min/crps | FF FF FF FF FF | FV FF FF FV FV | FV FV FV FV FV | FV FV FV FV FV |

**nw3**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |

**fb05**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FV FV FV FV | FF FV FV FF FV | FF FF FV FF FV | FF FF FF FV FV |
| rv/qlike | FF FV FV FV FV | FF FV FV FF FV | FF FF FF FF FV | FF FF FF FF FV |
| rv/pinball | FV FV FV FV FV | FF FV VV VV VV | FF FV FV FV FV | FF FF FV FV FV |
| rv/brier | F– F– F– F– F– | FF F– F– F– F– | FF F– F– F– F– | FF FF FF F– F– |
| rv/log | F– F– F– F– –– | FF F– F– F– F– | FF F– F– F– F– | FF FF F– F– F– |
| rv/crps | FF FV FV FV FV | FF FV FV FV FV | FF FF FV FF FV | FF FF FF FV FV |
| mdd/pinball | FV FV FV VV VV | FF FV FV FV VV | FF FF FF FV FV | FF FF FF FF FV |
| mdd/brier | F– F– F– F– –– | F– F– F– F– F– | FF FF F– F– F– | FF FF F– F– F– |
| mdd/log | F– F– F– F– FF | FF F– F– F– F– | FF FF F– F– F– | FF FF FF F– F– |
| mdd/crps | VV VV VV VV VV | FF FV FV FV FV | FF FF FV FV FV | FF FF FF FV FV |
| min/pinball | FV FV FV FV FV | FF FV FV FV FV | FF FF FF FV FV | FF FF FF FF FV |
| min/brier | F– F– FV FF FV | FF F– F– F– FV | FF FF F– F– F– | FF FF FF F– F– |
| min/log | –– –– FV FF FV | FF FF F– F– FV | FF FF F– F– F– | FF FF FF F– F– |
| min/crps | FV VV VV VV VV | FF FV FV FV FV | FF FF FF FV FV | FF FF FF FV FV |

**bm4**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FV FF FV FV | FV FV FV FF FV | –– FV FV FV FV | –– –– FV FF FV |
| rv/qlike | FV FV FV FV FV | FF FV FV FV FV | –– FV FV FV FV | –– –– FV FV FV |
| rv/pinball | FV FV FV FV FV | FF FV VV VV FV | –– FV FV VV FV | –– –– FV FV FV |
| rv/brier | F– F– F– –– F– | FF F– F– F– F– | –– F– F– F– F– | –– –– F– F– F– |
| rv/log | F– F– F– F– –– | FF F– F– F– F– | –– F– F– F– F– | –– –– F– F– F– |
| rv/crps | FF FV FV FV FF | FV FV FV FV FV | –– FV FV FF FV | –– –– FV FV FF |
| mdd/pinball | FV FV FV FV FF | FV FV FV FV VV | –– FV FV FV FV | –– –– FF FV FV |
| mdd/brier | F– F– F– FF F– | F– F– F– F– F– | –– F– F– F– F– | –– –– F– F– F– |
| mdd/log | F– F– F– F– F– | FF F– F– F– F– | –– F– F– F– F– | –– –– F– F– F– |
| mdd/crps | VV VV VV VV VV | FV FV FV FV FV | –– FV FV FV FV | –– –– FV FV FV |
| min/pinball | FV FV FV FV FV | FV FV FV FV FV | –– FV FV FV FV | –– –– FF FV FV |
| min/brier | F– F– FV FF FV | F– F– F– F– FV | –– F– F– F– F– | –– –– F– F– F– |
| min/log | –– –– VV FF FV | F– F– F– F– FV | –– F– F– F– F– | –– –– F– F– F– |
| min/crps | VV VV VV VV VV | FV VV FV FV FV | –– FV FF FV FV | –– –– FV FV FV |

**pb_iid**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |

**pb_fb02**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/qlike | FF FV FV FV FV | FF FF FV FV FV | FF FF FF FV FV | FF FF FF FV FV |

**pb_bm4**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/qlike | FV FV FV FV FV | FF FV FV FV FV | –– FV FV FV FV | –– –– FV FV FV |

### T2b. Reading `strict` (every cell in both tails and the mean)

**hln**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| rv/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| rv/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| rv/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| rv/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| mdd/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| mdd/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| mdd/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| mdd/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| min/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| min/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| min/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| min/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |

**sub**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| mdd/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| min/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| min/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |

**nw3**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |

**fb05**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |

**bm4**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| rv/pinball | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| rv/brier | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| rv/log | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| rv/crps | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| mdd/pinball | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| mdd/brier | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| mdd/log | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| mdd/crps | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| min/pinball | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| min/brier | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| min/log | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |
| min/crps | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |

**pb_iid**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |

**pb_fb02**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |

**pb_bm4**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF | –– –– FF FF FF |

### T2c. Reading `stress` (exact-null cells against the non-adaptive reference)

**hln**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| rv/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| rv/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| rv/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| rv/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| mdd/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| mdd/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| mdd/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| mdd/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |
| min/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| min/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| min/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | F– FF FF FF FF |
| min/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | –– FF FF FF FF |

**sub**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FV FV FF FF FF |
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FV FV FF FF FF |
| rv/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FV FF FF FF FF |
| rv/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FV FF FF FF FF |
| rv/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FV FV FF FF FF |
| mdd/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FV FV FV FF |
| mdd/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FV FV FF FF FF |
| mdd/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FV FF FV FF FF |
| mdd/crps | FF FF FF FF FF | FF FF FF FF FF | FV FF FF FF FF | FV FV FF FF FF |
| min/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FV FV FV FF |
| min/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FV FV FF FF FV |
| min/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FV FV FF FV FF |
| min/crps | FF FF FF FF FF | FF FF FF FF FF | FV FF FF FF FF | FV FV FV FV FF |

**nw3**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| rv/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| mdd/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/pinball | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/brier | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/log | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |
| min/crps | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |

**fb05**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FF FF FV | FF FF FF FF FV | FF FF FF FV FV | FF FF FF FV FV |
| rv/qlike | FF FF FF FV FV | FF FF FV FV FV | FF FF FF FV FV | FF FF FF FV FV |
| rv/pinball | FF FF FV FV FV | FF FF FV FV FF | FF FF FV FV FV | FF FF FF FV FV |
| rv/brier | FF FF FV FF FV | FF FF FV FV FV | FF FF FV FV FV | FF FF FF FV FV |
| rv/log | FF FF FF FF FV | FF FF FV FV FV | FF FF FV FV FV | FF FF FV FV FV |
| rv/crps | FF FF FF FV FV | FF FF FF FV FV | FF FF FF FV FV | FF FF FF FV FV |
| mdd/pinball | FF FF FV FV FV | FF FF FV FV FV | FF FF FV FV FV | FF FF FV FV FV |
| mdd/brier | FF FV FF FV FF | FF FV FV FV FV | FF FF FV FV FV | FF FF FV FV FV |
| mdd/log | FF FV FF FV FF | FF FF FF FV FV | FF FF FV FV FV | FF FF FV FV FV |
| mdd/crps | FF FF FF FV FV | FF FF FF FV FV | FF FF FF FV FV | FF FF FF FV FV |
| min/pinball | FF FV FV FV FV | FF FV FV FV FV | FF FF FV FV FV | FF FF FV FV FV |
| min/brier | FF FV FV FV FV | FF FF FV FV FV | FF FF FV FV FV | FF FF FV FV FV |
| min/log | FF FV FF FV FV | FF FF FV FV FV | FF FF FF FV FV | FF FF FF FV FV |
| min/crps | FF FF FF FV FV | FF FF FF FV FV | FF FF FV FV FV | FF FF FF FV FV |

**bm4**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/mse_log | FF FF FV FV FV | FF FF FV FV FV | –– FF FV FV FV | –– –– FV FV FV |
| rv/qlike | FF FV FV FV FV | FF FV FV FV FV | –– FF FV FV FV | –– –– FV FV FV |
| rv/pinball | FF FF FV FV FV | FF FF FV FV FV | –– FF FV FV FV | –– –– FV FV FV |
| rv/brier | FF FF FV FV FV | FF FV FV FV FV | –– FF FV FV FV | –– –– FV FV FV |
| rv/log | FF FV FV FV FV | FF FV FV FV FV | –– FF FV FV FV | –– –– FV FV FV |
| rv/crps | FF FF FV FV FV | FF FV FV FV FV | –– FF FV FV FV | –– –– FV FV FV |
| mdd/pinball | FF FV FV FV FV | FF FV FV FV FV | –– FF FV FV FV | –– –– FV FV FV |
| mdd/brier | FF FV FV FV FV | FF FV FV FV FV | –– FF FV FV FV | –– –– FV FV FV |
| mdd/log | FF FV FV FV FV | FF FV FV FV FV | –– FF FV FV FV | –– –– FV FV FV |
| mdd/crps | FF FV FV FV FV | FF FV FF FV FV | –– FV FV FV FV | –– –– FV FV FV |
| min/pinball | FF FV FV FV FV | FF FV FV FV FV | –– FV FV FV FV | –– –– FV FV FV |
| min/brier | FF FV FV FV FV | FF FV FV FV FV | –– FV FV FV FV | –– –– FV FV FV |
| min/log | FF FV FV FV FV | FF FV FV FV FV | –– FV FV FV FV | –– –– FV FV FV |
| min/crps | FF FV FV FV FV | FF FF FV FV FV | –– FV FV FV FV | –– –– FV FV FV |

**pb_iid**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/qlike | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF | FF FF FF FF FF |

**pb_fb02**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/qlike | FF FF FF FV FV | FF FF FF FV FV | FF FF FF FV FV | FF FF FF FV FV |

**pb_bm4**

| target/score | h = 7 | h = 28 | h = 56 | h = 90 |
|---|---|---|---|---|
| rv/qlike | FF FV FV FV FV | FF FV FV FV FV | –– FF FV FV FV | –– –– FV FV FV |

## T3. Simple references on the same worlds

Mean score at 2 500 prospective bars. `frozen` was chosen on tuning seeds (suite `refs`) and is the reference of every comparison; `best now` is the lowest mean on the reporting paths.

| world | target/score | h | frozen | its mean | best now | its mean | non-adaptive mean |
|---|---|---|---|---|---|---|---|
| breaks | rv/mse_log | 7 | c:ewma97 | 0.67846 | c:ewma97 | 0.67846 | 2.8857 |
| breaks | rv/mse_log | 28 | ewma97 | 0.31558 | c:ewma97 | 0.31512 | 2.2939 |
| breaks | rv/mse_log | 56 | ewma97 | 0.26161 | ewma97 | 0.26161 | 2.1972 |
| breaks | rv/mse_log | 90 | ewma97 | 0.25927 | ewma97 | 0.25927 | 2.1684 |
| breaks | rv/qlike | 7 | c:ewma97 | 0.34445 | c:ewma97 | 0.34445 | 1.0978 |
| breaks | rv/qlike | 28 | c:ewma97 | 0.16852 | c:ewma97 | 0.16852 | 0.9253 |
| breaks | rv/qlike | 56 | c:ewma97 | 0.15152 | c:ewma97 | 0.15152 | 0.91114 |
| breaks | rv/qlike | 90 | c:ewma97 | 0.16419 | ewma97 | 0.16398 | 0.92619 |
| breaks | rv/pinball | 7 | fhs:ewma97 | 0.0027555 | fhs:ewma97 | 0.0027555 | 0.0056739 |
| breaks | rv/pinball | 28 | fhs:ewma97 | 0.006874 | fhs:ewma97 | 0.006874 | 0.018542 |
| breaks | rv/pinball | 56 | fhs:ewma97 | 0.012102 | fhs:ewma97 | 0.012102 | 0.03506 |
| breaks | rv/pinball | 90 | fhs:ewma97 | 0.019647 | fhs:ewma97 | 0.019647 | 0.055726 |
| breaks | rv/brier | 7 | fhs:ewma97 | 0.085807 | fhs:roll90 | 0.085782 | 0.16099 |
| breaks | rv/brier | 28 | fhs:roll365 | 0.089698 | fhs:roll365 | 0.089698 | 0.16154 |
| breaks | rv/brier | 56 | fhs:roll365 | 0.095003 | fhs:roll365 | 0.095003 | 0.16382 |
| breaks | rv/brier | 90 | fhs:roll365 | 0.09986 | fhs:roll365 | 0.09986 | 0.16588 |
| breaks | rv/log | 7 | fhs:ewma97 | 0.27716 | fhs:ewma97 | 0.27716 | 0.48626 |
| breaks | rv/log | 28 | fhs:roll90 | 0.28586 | fhs:roll90 | 0.28586 | 0.48761 |
| breaks | rv/log | 56 | fhs:roll365 | 0.30354 | fhs:roll365 | 0.30354 | 0.49327 |
| breaks | rv/log | 90 | fhs:roll365 | 0.31783 | fhs:roll365 | 0.31783 | 0.49864 |
| breaks | rv/crps | 7 | fhs:ewma97 | 0.0055558 | fhs:ewma97 | 0.0055558 | 0.0094328 |
| breaks | rv/crps | 28 | fhs:roll90 | 0.01558 | fhs:ewma97 | 0.015547 | 0.035913 |
| breaks | rv/crps | 56 | fhs:roll90 | 0.027896 | fhs:ewma97 | 0.027829 | 0.071394 |
| breaks | rv/crps | 90 | fhs:roll90 | 0.043881 | fhs:ewma97 | 0.04373 | 0.11553 |
| breaks | mdd/pinball | 7 | imp:ewma97 | 0.011904 | imp:ewma97 | 0.011904 | 0.019702 |
| breaks | mdd/pinball | 28 | imp:ewma97 | 0.022782 | imp:ewma97 | 0.022782 | 0.042776 |
| breaks | mdd/pinball | 56 | imp:ewma97 | 0.032341 | imp:ewma97 | 0.032341 | 0.063273 |
| breaks | mdd/pinball | 90 | imp:ewma97 | 0.041599 | imp:ewma97 | 0.041599 | 0.083411 |
| breaks | mdd/brier | 7 | fhs:ewma97 | 0.11792 | fhs:ewma97 | 0.11792 | 0.16517 |
| breaks | mdd/brier | 28 | imp:ewma97 | 0.1002 | imp:ewma97 | 0.1002 | 0.16468 |
| breaks | mdd/brier | 56 | imp:ewma97 | 0.095893 | imp:ewma97 | 0.095893 | 0.1657 |
| breaks | mdd/brier | 90 | imp:ewma97 | 0.094802 | imp:ewma97 | 0.094802 | 0.1683 |
| breaks | mdd/log | 7 | fhs:ewma97 | 0.36806 | fhs:ewma97 | 0.36806 | 0.49547 |
| breaks | mdd/log | 28 | fhs:ewma97 | 0.3222 | fhs:ewma97 | 0.3222 | 0.49459 |
| breaks | mdd/log | 56 | imp:ewma97 | 0.30883 | imp:ewma97 | 0.30883 | 0.49742 |
| breaks | mdd/log | 90 | imp:ewma97 | 0.30337 | imp:ewma97 | 0.30337 | 0.50417 |
| breaks | mdd/crps | 7 | fhs:ewma97 | 0.029772 | fhs:ewma97 | 0.029772 | 0.040345 |
| breaks | mdd/crps | 28 | fhs:ewma97 | 0.058575 | fhs:ewma97 | 0.058575 | 0.091885 |
| breaks | mdd/crps | 56 | imp:ewma97 | 0.082923 | imp:ewma97 | 0.082923 | 0.13686 |
| breaks | mdd/crps | 90 | imp:ewma97 | 0.10579 | imp:ewma97 | 0.10579 | 0.17961 |
| breaks | min/pinball | 7 | imp:ewma97 | 0.013303 | imp:ewma97 | 0.013303 | 0.019512 |
| breaks | min/pinball | 28 | imp:ewma97 | 0.025305 | imp:ewma97 | 0.025305 | 0.040192 |
| breaks | min/pinball | 56 | imp:ewma97 | 0.035573 | imp:ewma97 | 0.035573 | 0.058204 |
| breaks | min/pinball | 90 | imp:ewma97 | 0.04524 | imp:ewma97 | 0.04524 | 0.075471 |
| breaks | min/brier | 7 | fhs:ewma97 | 0.13752 | fhs:ewma97 | 0.13752 | 0.16112 |
| breaks | min/brier | 28 | imp:ewma97 | 0.13321 | imp:ewma97 | 0.13321 | 0.16414 |
| breaks | min/brier | 56 | imp:ewma97 | 0.13187 | imp:ewma97 | 0.13187 | 0.16644 |
| breaks | min/brier | 90 | imp:ewma97 | 0.13118 | imp:ewma97 | 0.13118 | 0.1685 |
| breaks | min/log | 7 | fhs:ewma97 | 0.41488 | fhs:ewma97 | 0.41488 | 0.4878 |
| breaks | min/log | 28 | imp:ewma97 | 0.40367 | imp:ewma97 | 0.40367 | 0.49382 |
| breaks | min/log | 56 | imp:ewma97 | 0.40059 | imp:ewma97 | 0.40059 | 0.49929 |
| breaks | min/log | 90 | imp:ewma97 | 0.39918 | imp:ewma97 | 0.39918 | 0.50443 |
| breaks | min/crps | 7 | fhs:ewma97 | 0.036117 | fhs:ewma97 | 0.036117 | 0.04143 |
| breaks | min/crps | 28 | imp:ewma97 | 0.06665 | imp:ewma97 | 0.06665 | 0.081259 |
| breaks | min/crps | 56 | imp:ewma97 | 0.092422 | imp:ewma97 | 0.092422 | 0.11574 |
| breaks | min/crps | 90 | imp:ewma97 | 0.11617 | imp:ewma97 | 0.11617 | 0.14812 |
| const | rv/mse_log | 7 | c:uncond | 0.33223 | c:uncond | 0.33223 | 0.35361 |
| const | rv/mse_log | 28 | c:garch | 0.07595 | c:garch | 0.07595 | 0.076354 |
| const | rv/mse_log | 56 | uncond | 0.037741 | uncond | 0.037741 | 0.037741 |
| const | rv/mse_log | 90 | uncond | 0.023642 | uncond | 0.023642 | 0.023642 |
| const | rv/qlike | 7 | uncond | 0.15004 | uncond | 0.15004 | 0.15004 |
| const | rv/qlike | 28 | uncond | 0.036621 | uncond | 0.036621 | 0.036621 |
| const | rv/qlike | 56 | uncond | 0.018481 | uncond | 0.018481 | 0.018481 |
| const | rv/qlike | 90 | uncond | 0.011671 | uncond | 0.011671 | 0.011671 |
| const | rv/pinball | 7 | imp:uncond | 0.00071001 | imp:uncond | 0.00071001 | 0.00071122 |
| const | rv/pinball | 28 | imp:uncond | 0.0013199 | imp:uncond | 0.0013199 | 0.0013282 |
| const | rv/pinball | 56 | imp:uncond | 0.0018331 | imp:uncond | 0.0018331 | 0.0018561 |
| const | rv/pinball | 90 | imp:uncond | 0.0023136 | imp:uncond | 0.0023136 | 0.0023639 |
| const | rv/brier | 7 | imp:uncond | 0.15974 | imp:uncond | 0.15974 | 0.15985 |
| const | rv/brier | 28 | imp:uncond | 0.16044 | imp:uncond | 0.16044 | 0.16082 |
| const | rv/brier | 56 | imp:uncond | 0.16202 | imp:uncond | 0.16202 | 0.16288 |
| const | rv/brier | 90 | imp:uncond | 0.16339 | imp:uncond | 0.16339 | 0.16496 |
| const | rv/log | 7 | imp:uncond | 0.49934 | imp:uncond | 0.49934 | 0.49968 |
| const | rv/log | 28 | imp:uncond | 0.49984 | imp:uncond | 0.49984 | 0.50103 |
| const | rv/log | 56 | imp:uncond | 0.50209 | imp:uncond | 0.50209 | 0.50482 |
| const | rv/log | 90 | imp:uncond | 0.50366 | imp:uncond | 0.50366 | 0.50864 |
| const | rv/crps | 7 | imp:uncond | 0.0019247 | imp:uncond | 0.0019247 | 0.0019263 |
| const | rv/crps | 28 | imp:uncond | 0.0039742 | imp:uncond | 0.0039742 | 0.0039848 |
| const | rv/crps | 56 | imp:uncond | 0.0056877 | imp:uncond | 0.0056877 | 0.0057188 |
| const | rv/crps | 90 | imp:uncond | 0.0072865 | imp:uncond | 0.0072865 | 0.0073549 |
| const | mdd/pinball | 7 | imp:uncond | 0.0088736 | imp:uncond | 0.0088736 | 0.0088988 |
| const | mdd/pinball | 28 | imp:uncond | 0.017007 | imp:uncond | 0.017007 | 0.017239 |
| const | mdd/pinball | 56 | imp:uncond | 0.023746 | imp:uncond | 0.023746 | 0.024388 |
| const | mdd/pinball | 90 | imp:uncond | 0.029876 | imp:uncond | 0.029876 | 0.031268 |
| const | mdd/brier | 7 | imp:uncond | 0.16007 | imp:uncond | 0.16007 | 0.16031 |
| const | mdd/brier | 28 | imp:uncond | 0.16032 | imp:uncond | 0.16032 | 0.16144 |
| const | mdd/brier | 56 | imp:uncond | 0.16127 | imp:uncond | 0.16127 | 0.16364 |
| const | mdd/brier | 90 | imp:uncond | 0.1625 | imp:uncond | 0.1625 | 0.16609 |
| const | mdd/log | 7 | imp:uncond | 0.49999 | imp:uncond | 0.49999 | 0.50075 |
| const | mdd/log | 28 | imp:uncond | 0.49895 | imp:uncond | 0.49895 | 0.50241 |
| const | mdd/log | 56 | imp:uncond | 0.49907 | imp:uncond | 0.49907 | 0.50639 |
| const | mdd/log | 90 | imp:uncond | 0.50007 | imp:uncond | 0.50007 | 0.51132 |
| const | mdd/crps | 7 | imp:uncond | 0.023992 | imp:uncond | 0.023992 | 0.024032 |
| const | mdd/crps | 28 | imp:uncond | 0.045351 | imp:uncond | 0.045351 | 0.045658 |
| const | mdd/crps | 56 | imp:uncond | 0.0631 | imp:uncond | 0.0631 | 0.064012 |
| const | mdd/crps | 90 | imp:uncond | 0.079183 | imp:uncond | 0.079183 | 0.081072 |
| const | min/pinball | 7 | imp:uncond | 0.010485 | imp:uncond | 0.010485 | 0.010509 |
| const | min/pinball | 28 | imp:uncond | 0.019981 | imp:uncond | 0.019981 | 0.020188 |
| const | min/pinball | 56 | imp:uncond | 0.027843 | imp:uncond | 0.027843 | 0.028479 |
| const | min/pinball | 90 | imp:uncond | 0.035053 | imp:uncond | 0.035053 | 0.03636 |
| const | min/brier | 7 | imp:uncond | 0.16 | imp:uncond | 0.16 | 0.16022 |
| const | min/brier | 28 | imp:uncond | 0.16052 | imp:uncond | 0.16052 | 0.16139 |
| const | min/brier | 56 | imp:uncond | 0.16126 | imp:uncond | 0.16126 | 0.16301 |
| const | min/brier | 90 | imp:uncond | 0.16192 | imp:uncond | 0.16192 | 0.1645 |
| const | min/log | 7 | imp:uncond | 0.49988 | imp:uncond | 0.49988 | 0.50058 |
| const | min/log | 28 | imp:uncond | 0.49969 | imp:uncond | 0.49969 | 0.50244 |
| const | min/log | 56 | imp:uncond | 0.49971 | imp:uncond | 0.49971 | 0.50531 |
| const | min/log | 90 | imp:uncond | 0.49932 | imp:uncond | 0.49932 | 0.50778 |
| const | min/crps | 7 | imp:uncond | 0.030638 | imp:uncond | 0.030638 | 0.030674 |
| const | min/crps | 28 | imp:uncond | 0.055202 | imp:uncond | 0.055202 | 0.055452 |
| const | min/crps | 56 | imp:uncond | 0.075758 | imp:uncond | 0.075758 | 0.076471 |
| const | min/crps | 90 | imp:uncond | 0.094396 | imp:uncond | 0.094396 | 0.095819 |
| decline | rv/mse_log | 7 | c:garch | 0.72956 | c:garch | 0.72956 | 2.984 |
| decline | rv/mse_log | 28 | c:garch | 0.49506 | c:garch | 0.49506 | 2.1379 |
| decline | rv/mse_log | 56 | c:garch | 0.50208 | c:garch | 0.50208 | 1.8816 |
| decline | rv/mse_log | 90 | c:garch | 0.52432 | c:garch | 0.52432 | 1.7156 |
| decline | rv/qlike | 7 | c:garch | 0.38801 | c:garch | 0.38801 | 0.84812 |
| decline | rv/qlike | 28 | c:garch | 0.28861 | c:garch | 0.28861 | 0.66262 |
| decline | rv/qlike | 56 | c:garch | 0.2983 | c:garch | 0.2983 | 0.60014 |
| decline | rv/qlike | 90 | c:garch | 0.31091 | c:garch | 0.31091 | 0.5573 |
| decline | rv/pinball | 7 | imp:garch | 0.0013154 | imp:garch | 0.0013154 | 0.00256 |
| decline | rv/pinball | 28 | imp:garch | 0.0046838 | imp:garch | 0.0046838 | 0.0093468 |
| decline | rv/pinball | 56 | imp:garch | 0.0096623 | imp:garch | 0.0096623 | 0.018147 |
| decline | rv/pinball | 90 | imp:garch | 0.015817 | imp:garch | 0.015817 | 0.029051 |
| decline | rv/brier | 7 | fhs:garch | 0.037251 | fhs:garch | 0.037251 | 0.055929 |
| decline | rv/brier | 28 | fhs:garch | 0.034533 | fhs:garch | 0.034533 | 0.051826 |
| decline | rv/brier | 56 | fhs:garch | 0.036328 | fhs:garch | 0.036328 | 0.049799 |
| decline | rv/brier | 90 | fhs:garch | 0.038342 | fhs:garch | 0.038342 | 0.048227 |
| decline | rv/log | 7 | fhs:garch | 0.14578 | fhs:garch | 0.14578 | 0.23737 |
| decline | rv/log | 28 | fhs:garch | 0.13923 | fhs:garch | 0.13923 | 0.22535 |
| decline | rv/log | 56 | fhs:garch | 0.14793 | fhs:garch | 0.14793 | 0.21915 |
| decline | rv/log | 90 | fhs:garch | 0.1568 | fhs:garch | 0.1568 | 0.2142 |
| decline | rv/crps | 7 | fhs:garch | 0.0025073 | fhs:garch | 0.0025073 | 0.0038541 |
| decline | rv/crps | 28 | fhs:garch | 0.0091002 | fhs:garch | 0.0091002 | 0.014863 |
| decline | rv/crps | 56 | fhs:garch | 0.019103 | fhs:garch | 0.019103 | 0.029633 |
| decline | rv/crps | 90 | fhs:garch | 0.032428 | fhs:garch | 0.032428 | 0.047962 |
| decline | mdd/pinball | 7 | imp:ewma94 | 0.0085199 | imp:ewma94 | 0.0085199 | 0.012144 |
| decline | mdd/pinball | 28 | imp:ewma94 | 0.018232 | imp:ewma94 | 0.018232 | 0.026107 |
| decline | mdd/pinball | 56 | imp:ewma97 | 0.027338 | imp:ewma97 | 0.027338 | 0.037823 |
| decline | mdd/pinball | 90 | imp:ewma97 | 0.03589 | imp:ewma97 | 0.03589 | 0.048592 |
| decline | mdd/brier | 7 | fhs:garch | 0.052737 | fhs:garch | 0.052737 | 0.066009 |
| decline | mdd/brier | 28 | fhs:garch | 0.048731 | fhs:garch | 0.048731 | 0.061315 |
| decline | mdd/brier | 56 | fhs:garch | 0.050443 | fhs:garch | 0.050443 | 0.061069 |
| decline | mdd/brier | 90 | fhs:garch | 0.053225 | fhs:garch | 0.053225 | 0.062012 |
| decline | mdd/log | 7 | fhs:garch | 0.19761 | fhs:garch | 0.19761 | 0.26513 |
| decline | mdd/log | 28 | fhs:garch | 0.18728 | fhs:garch | 0.18728 | 0.25168 |
| decline | mdd/log | 56 | fhs:garch | 0.19511 | fhs:garch | 0.19511 | 0.25017 |
| decline | mdd/log | 90 | fhs:garch | 0.20536 | fhs:garch | 0.20536 | 0.25146 |
| decline | mdd/crps | 7 | fhs:ewma94 | 0.020566 | fhs:garch | 0.020561 | 0.025052 |
| decline | mdd/crps | 28 | fhs:garch | 0.04313 | fhs:garch | 0.04313 | 0.054973 |
| decline | mdd/crps | 56 | fhs:garch | 0.064559 | fhs:garch | 0.064559 | 0.080857 |
| decline | mdd/crps | 90 | imp:ewma97 | 0.08671 | fhs:garch | 0.085978 | 0.10537 |
| decline | min/pinball | 7 | imp:ewma94 | 0.0093297 | imp:ewma94 | 0.0093297 | 0.012032 |
| decline | min/pinball | 28 | imp:ewma94 | 0.018845 | imp:ewma94 | 0.018845 | 0.02438 |
| decline | min/pinball | 56 | imp:ewma94 | 0.027509 | imp:ewma94 | 0.027509 | 0.034856 |
| decline | min/pinball | 90 | imp:ewma97 | 0.035503 | imp:ewma97 | 0.035503 | 0.0446 |
| decline | min/brier | 7 | fhs:garch | 0.063554 | fhs:garch | 0.063554 | 0.07416 |
| decline | min/brier | 28 | imp:ewma94 | 0.061353 | fhs:garch | 0.060785 | 0.070669 |
| decline | min/brier | 56 | imp:ewma94 | 0.063594 | fhs:garch | 0.062784 | 0.071196 |
| decline | min/brier | 90 | imp:ewma94 | 0.066686 | fhs:garch | 0.065665 | 0.072913 |
| decline | min/log | 7 | fhs:ewma94 | 0.23312 | fhs:garch | 0.23303 | 0.28729 |
| decline | min/log | 28 | imp:ewma94 | 0.22643 | imp:ewma94 | 0.22643 | 0.27723 |
| decline | min/log | 56 | imp:ewma94 | 0.23408 | imp:ewma94 | 0.23408 | 0.27763 |
| decline | min/log | 90 | imp:ewma97 | 0.24246 | imp:ewma97 | 0.24246 | 0.28081 |
| decline | min/crps | 7 | fhs:ewma94 | 0.024555 | fhs:ewma94 | 0.024555 | 0.026775 |
| decline | min/crps | 28 | fhs:ewma94 | 0.046209 | fhs:ewma94 | 0.046209 | 0.051311 |
| decline | min/crps | 56 | imp:ewma94 | 0.065642 | imp:ewma94 | 0.065642 | 0.072665 |
| decline | min/crps | 90 | imp:ewma94 | 0.083814 | imp:ewma94 | 0.083814 | 0.092805 |
| garch_t | rv/mse_log | 7 | c:garch | 0.69694 | c:garch | 0.69694 | 1.3545 |
| garch_t | rv/mse_log | 28 | c:garch | 0.43784 | c:garch | 0.43784 | 0.80838 |
| garch_t | rv/mse_log | 56 | c:garch | 0.41408 | c:garch | 0.41408 | 0.65664 |
| garch_t | rv/mse_log | 90 | c:garch | 0.40049 | c:garch | 0.40049 | 0.56207 |
| garch_t | rv/qlike | 7 | garch | 0.3704 | garch | 0.3704 | 0.59314 |
| garch_t | rv/qlike | 28 | garch | 0.25768 | garch | 0.25768 | 0.41374 |
| garch_t | rv/qlike | 56 | garch | 0.25402 | garch | 0.25402 | 0.35723 |
| garch_t | rv/qlike | 90 | garch | 0.25401 | garch | 0.25401 | 0.31848 |
| garch_t | rv/pinball | 7 | fhs:garch | 0.0016293 | fhs:garch | 0.0016293 | 0.0024193 |
| garch_t | rv/pinball | 28 | fhs:garch | 0.0057863 | fhs:garch | 0.0057863 | 0.0083161 |
| garch_t | rv/pinball | 56 | fhs:garch | 0.012005 | fhs:garch | 0.012005 | 0.01547 |
| garch_t | rv/pinball | 90 | fhs:garch | 0.019703 | fhs:garch | 0.019703 | 0.023503 |
| garch_t | rv/brier | 7 | fhs:garch | 0.1255 | fhs:garch | 0.1255 | 0.16227 |
| garch_t | rv/brier | 28 | fhs:garch | 0.1293 | fhs:garch | 0.1293 | 0.16504 |
| garch_t | rv/brier | 56 | fhs:garch | 0.14201 | fhs:garch | 0.14201 | 0.1672 |
| garch_t | rv/brier | 90 | fhs:garch | 0.15361 | fhs:garch | 0.15361 | 0.16911 |
| garch_t | rv/log | 7 | fhs:garch | 0.40177 | fhs:garch | 0.40177 | 0.50261 |
| garch_t | rv/log | 28 | fhs:garch | 0.41283 | fhs:garch | 0.41283 | 0.50795 |
| garch_t | rv/log | 56 | fhs:garch | 0.44781 | fhs:garch | 0.44781 | 0.51252 |
| garch_t | rv/log | 90 | fhs:garch | 0.47893 | fhs:garch | 0.47893 | 0.51649 |
| garch_t | rv/crps | 7 | fhs:garch | 0.0030651 | fhs:garch | 0.0030651 | 0.0038526 |
| garch_t | rv/crps | 28 | fhs:garch | 0.010737 | fhs:garch | 0.010737 | 0.013392 |
| garch_t | rv/crps | 56 | fhs:garch | 0.021573 | fhs:garch | 0.021573 | 0.024946 |
| garch_t | rv/crps | 90 | fhs:garch | 0.034666 | fhs:garch | 0.034666 | 0.037797 |
| garch_t | mdd/pinball | 7 | fhs:garch | 0.0096481 | fhs:garch | 0.0096481 | 0.011565 |
| garch_t | mdd/pinball | 28 | imp:garch | 0.020377 | imp:garch | 0.020377 | 0.024093 |
| garch_t | mdd/pinball | 56 | imp:garch | 0.030268 | imp:garch | 0.030268 | 0.034539 |
| garch_t | mdd/pinball | 90 | imp:garch | 0.039469 | imp:garch | 0.039469 | 0.044117 |
| garch_t | mdd/brier | 7 | fhs:garch | 0.14456 | fhs:garch | 0.14456 | 0.16081 |
| garch_t | mdd/brier | 28 | fhs:garch | 0.14705 | fhs:garch | 0.14705 | 0.16265 |
| garch_t | mdd/brier | 56 | fhs:garch | 0.15465 | fhs:garch | 0.15465 | 0.16514 |
| garch_t | mdd/brier | 90 | fhs:garch | 0.16093 | fhs:garch | 0.16093 | 0.16704 |
| garch_t | mdd/log | 7 | fhs:garch | 0.45509 | fhs:garch | 0.45509 | 0.50067 |
| garch_t | mdd/log | 28 | fhs:garch | 0.46181 | fhs:garch | 0.46181 | 0.50396 |
| garch_t | mdd/log | 56 | fhs:garch | 0.48124 | fhs:garch | 0.48124 | 0.50896 |
| garch_t | mdd/log | 90 | fhs:garch | 0.49696 | fhs:garch | 0.49696 | 0.5125 |
| garch_t | mdd/crps | 7 | fhs:garch | 0.023272 | fhs:garch | 0.023272 | 0.025382 |
| garch_t | mdd/crps | 28 | fhs:garch | 0.048096 | fhs:garch | 0.048096 | 0.052404 |
| garch_t | mdd/crps | 56 | fhs:garch | 0.070591 | fhs:garch | 0.070591 | 0.074762 |
| garch_t | mdd/crps | 90 | fhs:garch | 0.091749 | fhs:garch | 0.091749 | 0.095048 |
| garch_t | min/pinball | 7 | fhs:garch | 0.010576 | fhs:garch | 0.010576 | 0.011946 |
| garch_t | min/pinball | 28 | imp:garch | 0.02146 | imp:garch | 0.02146 | 0.023719 |
| garch_t | min/pinball | 56 | imp:garch | 0.031167 | imp:garch | 0.031167 | 0.033623 |
| garch_t | min/pinball | 90 | imp:garch | 0.040235 | imp:garch | 0.040235 | 0.042805 |
| garch_t | min/brier | 7 | fhs:garch | 0.15145 | fhs:garch | 0.15145 | 0.16005 |
| garch_t | min/brier | 28 | fhs:garch | 0.15351 | fhs:garch | 0.15351 | 0.16073 |
| garch_t | min/brier | 56 | fhs:garch | 0.15773 | fhs:garch | 0.15773 | 0.16255 |
| garch_t | min/brier | 90 | fhs:garch | 0.16061 | fhs:garch | 0.16061 | 0.16353 |
| garch_t | min/log | 7 | fhs:garch | 0.47431 | fhs:garch | 0.47431 | 0.49952 |
| garch_t | min/log | 28 | fhs:garch | 0.47961 | fhs:garch | 0.47961 | 0.50034 |
| garch_t | min/log | 56 | fhs:garch | 0.49022 | fhs:garch | 0.49022 | 0.50385 |
| garch_t | min/log | 90 | fhs:garch | 0.49718 | fhs:garch | 0.49718 | 0.50521 |
| garch_t | min/crps | 7 | fhs:garch | 0.027942 | fhs:garch | 0.027942 | 0.028974 |
| garch_t | min/crps | 28 | fhs:garch | 0.052402 | fhs:garch | 0.052402 | 0.054216 |
| garch_t | min/crps | 56 | fhs:garch | 0.073968 | fhs:garch | 0.073968 | 0.07573 |
| garch_t | min/crps | 90 | fhs:garch | 0.094185 | fhs:garch | 0.094185 | 0.095613 |
| leverage | rv/mse_log | 7 | c:garch | 0.72655 | c:garch | 0.72655 | 1.4644 |
| leverage | rv/mse_log | 28 | c:garch | 0.46781 | c:garch | 0.46781 | 0.88942 |
| leverage | rv/mse_log | 56 | c:garch | 0.44692 | c:garch | 0.44692 | 0.72785 |
| leverage | rv/mse_log | 90 | c:garch | 0.43634 | c:garch | 0.43634 | 0.62866 |
| leverage | rv/qlike | 7 | garch | 0.39131 | garch | 0.39131 | 0.64638 |
| leverage | rv/qlike | 28 | garch | 0.2864 | garch | 0.2864 | 0.46195 |
| leverage | rv/qlike | 56 | garch | 0.28918 | garch | 0.28918 | 0.40266 |
| leverage | rv/qlike | 90 | garch | 0.29193 | garch | 0.29193 | 0.36357 |
| leverage | rv/pinball | 7 | fhs:garch | 0.0017041 | fhs:garch | 0.0017041 | 0.0026301 |
| leverage | rv/pinball | 28 | fhs:garch | 0.0063506 | fhs:garch | 0.0063506 | 0.0092067 |
| leverage | rv/pinball | 56 | fhs:garch | 0.013481 | fhs:garch | 0.013481 | 0.017323 |
| leverage | rv/pinball | 90 | fhs:garch | 0.022601 | fhs:garch | 0.022601 | 0.026552 |
| leverage | rv/brier | 7 | fhs:garch | 0.12586 | fhs:garch | 0.12586 | 0.16304 |
| leverage | rv/brier | 28 | fhs:garch | 0.13102 | fhs:garch | 0.13102 | 0.16554 |
| leverage | rv/brier | 56 | fhs:garch | 0.14473 | fhs:garch | 0.14473 | 0.16794 |
| leverage | rv/brier | 90 | fhs:garch | 0.15678 | fhs:garch | 0.15678 | 0.1704 |
| leverage | rv/log | 7 | fhs:garch | 0.40285 | fhs:garch | 0.40285 | 0.5046 |
| leverage | rv/log | 28 | fhs:garch | 0.41774 | fhs:garch | 0.41774 | 0.50935 |
| leverage | rv/log | 56 | fhs:garch | 0.45499 | fhs:garch | 0.45499 | 0.51432 |
| leverage | rv/log | 90 | fhs:garch | 0.48731 | fhs:garch | 0.48731 | 0.51966 |
| leverage | rv/crps | 7 | fhs:garch | 0.0031714 | fhs:garch | 0.0031714 | 0.0040296 |
| leverage | rv/crps | 28 | fhs:garch | 0.011399 | fhs:garch | 0.011399 | 0.014179 |
| leverage | rv/crps | 56 | fhs:garch | 0.023173 | fhs:garch | 0.023173 | 0.026563 |
| leverage | rv/crps | 90 | fhs:garch | 0.037614 | fhs:garch | 0.037614 | 0.040521 |
| leverage | mdd/pinball | 7 | imp:garch | 0.010135 | imp:garch | 0.010135 | 0.012149 |
| leverage | mdd/pinball | 28 | imp:garch | 0.022822 | imp:garch | 0.022822 | 0.026711 |
| leverage | mdd/pinball | 56 | imp:garch | 0.034656 | imp:garch | 0.034656 | 0.039344 |
| leverage | mdd/pinball | 90 | imp:garch | 0.045574 | imp:garch | 0.045574 | 0.050954 |
| leverage | mdd/brier | 7 | fhs:garch | 0.1461 | fhs:garch | 0.1461 | 0.16193 |
| leverage | mdd/brier | 28 | fhs:garch | 0.15069 | fhs:garch | 0.15069 | 0.16431 |
| leverage | mdd/brier | 56 | fhs:garch | 0.15683 | fhs:garch | 0.15683 | 0.16559 |
| leverage | mdd/brier | 90 | fhs:garch | 0.16335 | fhs:garch | 0.16335 | 0.16866 |
| leverage | mdd/log | 7 | fhs:garch | 0.45907 | fhs:garch | 0.45907 | 0.50304 |
| leverage | mdd/log | 28 | fhs:garch | 0.47116 | fhs:garch | 0.47116 | 0.50762 |
| leverage | mdd/log | 56 | fhs:garch | 0.48686 | fhs:garch | 0.48686 | 0.50982 |
| leverage | mdd/log | 90 | fhs:garch | 0.50282 | fhs:garch | 0.50282 | 0.51617 |
| leverage | mdd/crps | 7 | fhs:garch | 0.023622 | fhs:garch | 0.023622 | 0.025727 |
| leverage | mdd/crps | 28 | fhs:garch | 0.051428 | fhs:garch | 0.051428 | 0.055432 |
| leverage | mdd/crps | 56 | fhs:garch | 0.076987 | fhs:garch | 0.076987 | 0.080755 |
| leverage | mdd/crps | 90 | fhs:garch | 0.10104 | fhs:garch | 0.10104 | 0.10392 |
| leverage | min/pinball | 7 | imp:garch | 0.011138 | imp:garch | 0.011138 | 0.012578 |
| leverage | min/pinball | 28 | imp:garch | 0.02412 | imp:garch | 0.02412 | 0.026785 |
| leverage | min/pinball | 56 | imp:garch | 0.035934 | imp:garch | 0.035934 | 0.039332 |
| leverage | min/pinball | 90 | imp:garch | 0.046871 | imp:garch | 0.046871 | 0.051127 |
| leverage | min/brier | 7 | fhs:garch | 0.15258 | fhs:garch | 0.15258 | 0.16087 |
| leverage | min/brier | 28 | fhs:garch | 0.15601 | fhs:garch | 0.15601 | 0.16242 |
| leverage | min/brier | 56 | fhs:garch | 0.1594 | fhs:garch | 0.1594 | 0.16359 |
| leverage | min/brier | 90 | fhs:garch | 0.16251 | fhs:garch | 0.16251 | 0.16505 |
| leverage | min/log | 7 | fhs:garch | 0.47707 | fhs:garch | 0.47707 | 0.50121 |
| leverage | min/log | 28 | fhs:garch | 0.48584 | fhs:garch | 0.48584 | 0.50399 |
| leverage | min/log | 56 | imp:garch | 0.49597 | fhs:garch | 0.49399 | 0.50581 |
| leverage | min/log | 90 | imp:garch | 0.50081 | imp:garch | 0.50081 | 0.50823 |
| leverage | min/crps | 7 | fhs:garch | 0.02842 | fhs:garch | 0.02842 | 0.029466 |
| leverage | min/crps | 28 | fhs:garch | 0.0561 | fhs:garch | 0.0561 | 0.057902 |
| leverage | min/crps | 56 | fhs:garch | 0.081127 | fhs:garch | 0.081127 | 0.082875 |
| leverage | min/crps | 90 | fhs:garch | 0.10457 | fhs:garch | 0.10457 | 0.10602 |
| regime | rv/mse_log | 7 | c:ewma94 | 0.86162 | c:ewma94 | 0.86162 | 2.2662 |
| regime | rv/mse_log | 28 | ewma94 | 0.56809 | ewma94 | 0.56809 | 1.5768 |
| regime | rv/mse_log | 56 | c:garch | 0.6038 | ewma94 | 0.59915 | 1.3873 |
| regime | rv/mse_log | 90 | c:garch | 0.65755 | c:garch | 0.65755 | 1.2578 |
| regime | rv/qlike | 7 | c:ewma94 | 0.44113 | c:ewma94 | 0.44113 | 0.79574 |
| regime | rv/qlike | 28 | garch | 0.31842 | c:garch | 0.31508 | 0.58708 |
| regime | rv/qlike | 56 | garch | 0.32895 | c:garch | 0.3261 | 0.52437 |
| regime | rv/qlike | 90 | garch | 0.35236 | c:garch | 0.34952 | 0.48151 |
| regime | rv/pinball | 7 | fhs:ewma97 | 0.0019816 | fhs:ewma97 | 0.0019816 | 0.0025114 |
| regime | rv/pinball | 28 | fhs:har | 0.0058776 | fhs:har | 0.0058776 | 0.0067068 |
| regime | rv/pinball | 56 | fhs:har | 0.011125 | fhs:har | 0.011125 | 0.011298 |
| regime | rv/pinball | 90 | emp | 0.016433 | emp | 0.016433 | 0.016433 |
| regime | rv/brier | 7 | fhs:ewma94 | 0.1236 | fhs:ewma94 | 0.1236 | 0.17127 |
| regime | rv/brier | 28 | fhs:ewma97 | 0.1316 | fhs:ewma97 | 0.1316 | 0.17237 |
| regime | rv/brier | 56 | fhs:ewma97 | 0.13909 | fhs:ewma97 | 0.13909 | 0.17453 |
| regime | rv/brier | 90 | fhs:ewma97 | 0.14538 | fhs:ewma97 | 0.14538 | 0.17699 |
| regime | rv/log | 7 | fhs:ewma94 | 0.37849 | fhs:ewma94 | 0.37849 | 0.52014 |
| regime | rv/log | 28 | fhs:ewma94 | 0.40405 | fhs:ewma94 | 0.40405 | 0.52246 |
| regime | rv/log | 56 | fhs:ewma97 | 0.42875 | fhs:ewma97 | 0.42875 | 0.52744 |
| regime | rv/log | 90 | fhs:ewma97 | 0.44776 | fhs:ewma97 | 0.44776 | 0.53311 |
| regime | rv/crps | 7 | fhs:ewma97 | 0.0038811 | fhs:ewma97 | 0.0038811 | 0.0049545 |
| regime | rv/crps | 28 | fhs:ewma97 | 0.012329 | fhs:ewma97 | 0.012329 | 0.017108 |
| regime | rv/crps | 56 | fhs:ewma97 | 0.024777 | fhs:ewma97 | 0.024777 | 0.032352 |
| regime | rv/crps | 90 | fhs:garch | 0.042394 | fhs:garch | 0.042394 | 0.050298 |
| regime | mdd/pinball | 7 | imp:ewma94 | 0.010687 | imp:ewma94 | 0.010687 | 0.013786 |
| regime | mdd/pinball | 28 | imp:ewma94 | 0.021752 | imp:ewma94 | 0.021752 | 0.028259 |
| regime | mdd/pinball | 56 | imp:ewma97 | 0.032486 | imp:ewma97 | 0.032486 | 0.040438 |
| regime | mdd/pinball | 90 | imp:garch | 0.044232 | imp:ewma97 | 0.043524 | 0.051811 |
| regime | mdd/brier | 7 | fhs:ewma94 | 0.13587 | fhs:ewma94 | 0.13587 | 0.167 |
| regime | mdd/brier | 28 | fhs:ewma94 | 0.13345 | fhs:ewma94 | 0.13345 | 0.17075 |
| regime | mdd/brier | 56 | fhs:ewma94 | 0.13873 | fhs:ewma94 | 0.13873 | 0.17359 |
| regime | mdd/brier | 90 | fhs:ewma94 | 0.14605 | fhs:ewma94 | 0.14605 | 0.17636 |
| regime | mdd/log | 7 | fhs:ewma94 | 0.41361 | fhs:ewma94 | 0.41361 | 0.51132 |
| regime | mdd/log | 28 | fhs:ewma94 | 0.41053 | fhs:ewma94 | 0.41053 | 0.51914 |
| regime | mdd/log | 56 | fhs:ewma94 | 0.42956 | fhs:ewma94 | 0.42956 | 0.52566 |
| regime | mdd/log | 90 | fhs:ewma94 | 0.45352 | fhs:ewma94 | 0.45352 | 0.53218 |
| regime | mdd/crps | 7 | fhs:ewma94 | 0.026038 | fhs:ewma94 | 0.026038 | 0.030574 |
| regime | mdd/crps | 28 | fhs:ewma94 | 0.05357 | fhs:ewma94 | 0.05357 | 0.066447 |
| regime | mdd/crps | 56 | imp:ewma94 | 0.079448 | imp:ewma94 | 0.079448 | 0.096852 |
| regime | mdd/crps | 90 | imp:ewma94 | 0.10524 | imp:ewma94 | 0.10524 | 0.12474 |
| regime | min/pinball | 7 | imp:ewma94 | 0.011708 | imp:ewma94 | 0.011708 | 0.014337 |
| regime | min/pinball | 28 | imp:ewma94 | 0.022998 | imp:ewma94 | 0.022998 | 0.028639 |
| regime | min/pinball | 56 | imp:ewma94 | 0.033295 | imp:ewma94 | 0.033295 | 0.040697 |
| regime | min/pinball | 90 | imp:ewma97 | 0.043362 | imp:ewma97 | 0.043362 | 0.05195 |
| regime | min/brier | 7 | fhs:ewma94 | 0.14216 | fhs:ewma94 | 0.14216 | 0.16198 |
| regime | min/brier | 28 | fhs:ewma94 | 0.14351 | fhs:ewma94 | 0.14351 | 0.16504 |
| regime | min/brier | 56 | imp:ewma94 | 0.14749 | imp:ewma94 | 0.14749 | 0.16791 |
| regime | min/brier | 90 | imp:ewma94 | 0.15208 | imp:ewma94 | 0.15208 | 0.17085 |
| regime | min/log | 7 | fhs:ewma94 | 0.43442 | fhs:ewma94 | 0.43442 | 0.50096 |
| regime | min/log | 28 | imp:ewma94 | 0.4377 | imp:ewma94 | 0.4377 | 0.50722 |
| regime | min/log | 56 | imp:ewma94 | 0.45117 | imp:ewma94 | 0.45117 | 0.51353 |
| regime | min/log | 90 | imp:ewma94 | 0.466 | imp:ewma94 | 0.466 | 0.52012 |
| regime | min/crps | 7 | fhs:ewma94 | 0.030894 | fhs:ewma94 | 0.030894 | 0.033166 |
| regime | min/crps | 28 | fhs:ewma94 | 0.057949 | fhs:ewma94 | 0.057949 | 0.063462 |
| regime | min/crps | 56 | imp:ewma94 | 0.081668 | imp:ewma94 | 0.081668 | 0.089437 |
| regime | min/crps | 90 | imp:ewma94 | 0.1043 | imp:ewma94 | 0.1043 | 0.11357 |
| signal:k0.2 | rv/mse_log | 7 | c:garch | 0.7438 | c:garch | 0.7438 | 1.0032 |
| signal:k0.2 | rv/mse_log | 28 | c:garch | 0.36419 | c:garch | 0.36419 | 0.45706 |
| signal:k0.2 | rv/mse_log | 56 | c:har | 0.2853 | c:garch | 0.28255 | 0.3281 |
| signal:k0.2 | rv/mse_log | 90 | c:har | 0.23709 | c:garch | 0.23685 | 0.2568 |
| signal:k0.2 | rv/qlike | 7 | garch | 0.37862 | garch | 0.37862 | 0.42281 |
| signal:k0.2 | rv/qlike | 28 | garch | 0.18932 | garch | 0.18932 | 0.21449 |
| signal:k0.2 | rv/qlike | 56 | har | 0.14663 | garch | 0.14565 | 0.15713 |
| signal:k0.2 | rv/qlike | 90 | har | 0.12031 | har | 0.12031 | 0.12444 |
| signal:k0.2 | rv/pinball | 7 | fhs:garch | 0.0015549 | fhs:garch | 0.0015549 | 0.0016698 |
| signal:k0.2 | rv/pinball | 28 | fhs:garch | 0.0040723 | fhs:garch | 0.0040723 | 0.0044086 |
| signal:k0.2 | rv/pinball | 56 | fhs:har | 0.0069224 | fhs:garch | 0.006909 | 0.0072764 |
| signal:k0.2 | rv/pinball | 90 | fhs:har | 0.0099665 | fhs:har | 0.0099665 | 0.010203 |
| signal:k0.2 | rv/brier | 7 | fhs:garch | 0.15183 | fhs:garch | 0.15183 | 0.16108 |
| signal:k0.2 | rv/brier | 28 | fhs:garch | 0.15379 | fhs:garch | 0.15379 | 0.16475 |
| signal:k0.2 | rv/brier | 56 | fhs:har | 0.15903 | fhs:garch | 0.15832 | 0.16588 |
| signal:k0.2 | rv/brier | 90 | fhs:har | 0.16524 | fhs:garch | 0.16443 | 0.16835 |
| signal:k0.2 | rv/log | 7 | fhs:garch | 0.47289 | fhs:garch | 0.47289 | 0.50126 |
| signal:k0.2 | rv/log | 28 | fhs:garch | 0.477 | fhs:garch | 0.477 | 0.50847 |
| signal:k0.2 | rv/log | 56 | fhs:garch | 0.48977 | fhs:garch | 0.48977 | 0.51036 |
| signal:k0.2 | rv/log | 90 | fhs:har | 0.50951 | fhs:garch | 0.50634 | 0.51525 |
| signal:k0.2 | rv/crps | 7 | fhs:garch | 0.0030521 | fhs:garch | 0.0030521 | 0.0031916 |
| signal:k0.2 | rv/crps | 28 | fhs:har | 0.0090105 | fhs:garch | 0.0089854 | 0.0095023 |
| signal:k0.2 | rv/crps | 56 | fhs:har | 0.015909 | fhs:garch | 0.015905 | 0.016494 |
| signal:k0.2 | rv/crps | 90 | fhs:har | 0.023443 | fhs:har | 0.023443 | 0.02385 |
| signal:k0.2 | mdd/pinball | 7 | imp:garch | 0.010166 | fhs:garch | 0.010146 | 0.010546 |
| signal:k0.2 | mdd/pinball | 28 | imp:har | 0.019686 | imp:garch | 0.019652 | 0.020439 |
| signal:k0.2 | mdd/pinball | 56 | imp:har | 0.027391 | imp:har | 0.027391 | 0.028514 |
| signal:k0.2 | mdd/pinball | 90 | imp:har | 0.03413 | imp:har | 0.03413 | 0.035963 |
| signal:k0.2 | mdd/brier | 7 | fhs:garch | 0.15549 | fhs:garch | 0.15549 | 0.15939 |
| signal:k0.2 | mdd/brier | 28 | fhs:har | 0.15853 | fhs:garch | 0.15816 | 0.16147 |
| signal:k0.2 | mdd/brier | 56 | imp:har | 0.16195 | fhs:garch | 0.16111 | 0.16313 |
| signal:k0.2 | mdd/brier | 90 | imp:har | 0.16509 | imp:har | 0.16509 | 0.16653 |
| signal:k0.2 | mdd/log | 7 | fhs:garch | 0.48552 | fhs:garch | 0.48552 | 0.49804 |
| signal:k0.2 | mdd/log | 28 | fhs:har | 0.49319 | fhs:garch | 0.4919 | 0.50212 |
| signal:k0.2 | mdd/log | 56 | imp:har | 0.49993 | fhs:garch | 0.49953 | 0.50517 |
| signal:k0.2 | mdd/log | 90 | imp:har | 0.50528 | imp:har | 0.50528 | 0.51205 |
| signal:k0.2 | mdd/crps | 7 | fhs:garch | 0.02474 | fhs:garch | 0.02474 | 0.025231 |
| signal:k0.2 | mdd/crps | 28 | fhs:har | 0.04912 | fhs:garch | 0.048989 | 0.049986 |
| signal:k0.2 | mdd/crps | 56 | fhs:har | 0.06941 | fhs:garch | 0.06929 | 0.070132 |
| signal:k0.2 | mdd/crps | 90 | imp:har | 0.088279 | fhs:garch | 0.087755 | 0.088196 |
| signal:k0.2 | min/pinball | 7 | fhs:garch | 0.011181 | fhs:garch | 0.011181 | 0.011487 |
| signal:k0.2 | min/pinball | 28 | imp:har | 0.021526 | imp:garch | 0.021512 | 0.022011 |
| signal:k0.2 | min/pinball | 56 | imp:har | 0.029954 | imp:har | 0.029954 | 0.030739 |
| signal:k0.2 | min/pinball | 90 | imp:har | 0.037523 | imp:har | 0.037523 | 0.038794 |
| signal:k0.2 | min/brier | 7 | fhs:garch | 0.15648 | fhs:garch | 0.15648 | 0.15892 |
| signal:k0.2 | min/brier | 28 | fhs:garch | 0.15864 | fhs:garch | 0.15864 | 0.16048 |
| signal:k0.2 | min/brier | 56 | imp:har | 0.16245 | fhs:garch | 0.16156 | 0.16261 |
| signal:k0.2 | min/brier | 90 | imp:har | 0.16431 | fhs:garch | 0.16421 | 0.16456 |
| signal:k0.2 | min/log | 7 | fhs:garch | 0.48933 | fhs:garch | 0.48933 | 0.49721 |
| signal:k0.2 | min/log | 28 | fhs:har | 0.4954 | fhs:garch | 0.49438 | 0.50023 |
| signal:k0.2 | min/log | 56 | imp:har | 0.50239 | fhs:garch | 0.50124 | 0.50436 |
| signal:k0.2 | min/log | 90 | imp:har | 0.5049 | imp:har | 0.5049 | 0.50802 |
| signal:k0.2 | min/crps | 7 | fhs:garch | 0.0297 | fhs:garch | 0.0297 | 0.029947 |
| signal:k0.2 | min/crps | 28 | fhs:har | 0.054965 | fhs:garch | 0.054901 | 0.055309 |
| signal:k0.2 | min/crps | 56 | imp:har | 0.076622 | fhs:garch | 0.076229 | 0.076574 |
| signal:k0.2 | min/crps | 90 | imp:har | 0.095841 | imp:har | 0.095841 | 0.096053 |
| signal:k0.4 | rv/mse_log | 7 | c:garch | 0.8166 | c:garch | 0.8166 | 1.1642 |
| signal:k0.4 | rv/mse_log | 28 | c:garch | 0.43823 | c:garch | 0.43823 | 0.56296 |
| signal:k0.4 | rv/mse_log | 56 | c:garch | 0.34741 | c:garch | 0.34741 | 0.40308 |
| signal:k0.4 | rv/mse_log | 90 | c:har | 0.28987 | c:har | 0.28987 | 0.31366 |
| signal:k0.4 | rv/qlike | 7 | garch | 0.41486 | garch | 0.41486 | 0.48075 |
| signal:k0.4 | rv/qlike | 28 | c:garch | 0.22712 | c:garch | 0.22712 | 0.25974 |
| signal:k0.4 | rv/qlike | 56 | har | 0.17988 | c:garch | 0.17968 | 0.19181 |
| signal:k0.4 | rv/qlike | 90 | har | 0.14923 | har | 0.14923 | 0.15209 |
| signal:k0.4 | rv/pinball | 7 | fhs:garch | 0.0016496 | fhs:garch | 0.0016496 | 0.0018124 |
| signal:k0.4 | rv/pinball | 28 | fhs:garch | 0.0045617 | fhs:garch | 0.0045617 | 0.0049787 |
| signal:k0.4 | rv/pinball | 56 | fhs:garch | 0.0079005 | fhs:har | 0.00789 | 0.0082819 |
| signal:k0.4 | rv/pinball | 90 | fhs:har | 0.011427 | fhs:har | 0.011427 | 0.01158 |
| signal:k0.4 | rv/brier | 7 | fhs:garch | 0.1504 | fhs:garch | 0.1504 | 0.16304 |
| signal:k0.4 | rv/brier | 28 | fhs:garch | 0.15325 | fhs:garch | 0.15325 | 0.16589 |
| signal:k0.4 | rv/brier | 56 | fhs:garch | 0.15974 | fhs:garch | 0.15974 | 0.1679 |
| signal:k0.4 | rv/brier | 90 | fhs:garch | 0.16597 | fhs:garch | 0.16597 | 0.16965 |
| signal:k0.4 | rv/log | 7 | fhs:garch | 0.46794 | fhs:garch | 0.46794 | 0.50553 |
| signal:k0.4 | rv/log | 28 | fhs:garch | 0.47569 | fhs:garch | 0.47569 | 0.51084 |
| signal:k0.4 | rv/log | 56 | fhs:garch | 0.49371 | fhs:garch | 0.49371 | 0.51477 |
| signal:k0.4 | rv/log | 90 | fhs:garch | 0.51087 | fhs:garch | 0.51087 | 0.51822 |
| signal:k0.4 | rv/crps | 7 | fhs:garch | 0.003185 | fhs:garch | 0.003185 | 0.0033725 |
| signal:k0.4 | rv/crps | 28 | fhs:garch | 0.0098094 | fhs:har | 0.0098085 | 0.010374 |
| signal:k0.4 | rv/crps | 56 | fhs:har | 0.017515 | fhs:har | 0.017515 | 0.01812 |
| signal:k0.4 | rv/crps | 90 | fhs:har | 0.025892 | fhs:har | 0.025892 | 0.02624 |
| signal:k0.4 | mdd/pinball | 7 | fhs:garch | 0.0103 | fhs:garch | 0.0103 | 0.010872 |
| signal:k0.4 | mdd/pinball | 28 | imp:har | 0.020243 | imp:har | 0.020243 | 0.021163 |
| signal:k0.4 | mdd/pinball | 56 | imp:har | 0.028239 | imp:har | 0.028239 | 0.029542 |
| signal:k0.4 | mdd/pinball | 90 | imp:har | 0.035246 | imp:har | 0.035246 | 0.03732 |
| signal:k0.4 | mdd/brier | 7 | fhs:garch | 0.15653 | fhs:garch | 0.15653 | 0.16212 |
| signal:k0.4 | mdd/brier | 28 | fhs:garch | 0.15944 | fhs:garch | 0.15944 | 0.16353 |
| signal:k0.4 | mdd/brier | 56 | fhs:garch | 0.16291 | fhs:garch | 0.16291 | 0.16484 |
| signal:k0.4 | mdd/brier | 90 | imp:har | 0.16518 | imp:har | 0.16518 | 0.16676 |
| signal:k0.4 | mdd/log | 7 | fhs:garch | 0.4869 | fhs:garch | 0.4869 | 0.50427 |
| signal:k0.4 | mdd/log | 28 | fhs:garch | 0.49424 | fhs:garch | 0.49424 | 0.50673 |
| signal:k0.4 | mdd/log | 56 | fhs:garch | 0.50331 | imp:har | 0.50326 | 0.50895 |
| signal:k0.4 | mdd/log | 90 | imp:har | 0.50561 | imp:har | 0.50561 | 0.51255 |
| signal:k0.4 | mdd/crps | 7 | fhs:garch | 0.024832 | fhs:garch | 0.024832 | 0.02554 |
| signal:k0.4 | mdd/crps | 28 | fhs:garch | 0.049842 | fhs:garch | 0.049842 | 0.051016 |
| signal:k0.4 | mdd/crps | 56 | fhs:garch | 0.070778 | fhs:garch | 0.070778 | 0.07154 |
| signal:k0.4 | mdd/crps | 90 | fhs:har | 0.089718 | fhs:har | 0.089718 | 0.090009 |
| signal:k0.4 | min/pinball | 7 | fhs:garch | 0.011257 | fhs:garch | 0.011257 | 0.011693 |
| signal:k0.4 | min/pinball | 28 | imp:har | 0.021838 | imp:har | 0.021838 | 0.022445 |
| signal:k0.4 | min/pinball | 56 | imp:har | 0.030509 | imp:har | 0.030509 | 0.031459 |
| signal:k0.4 | min/pinball | 90 | imp:har | 0.038241 | imp:har | 0.038241 | 0.039864 |
| signal:k0.4 | min/brier | 7 | fhs:garch | 0.15788 | fhs:garch | 0.15788 | 0.16131 |
| signal:k0.4 | min/brier | 28 | fhs:garch | 0.15981 | fhs:garch | 0.15981 | 0.16207 |
| signal:k0.4 | min/brier | 56 | fhs:garch | 0.1628 | fhs:garch | 0.1628 | 0.16383 |
| signal:k0.4 | min/brier | 90 | fhs:har | 0.16648 | imp:har | 0.16591 | 0.1666 |
| signal:k0.4 | min/log | 7 | fhs:garch | 0.4919 | fhs:garch | 0.4919 | 0.50272 |
| signal:k0.4 | min/log | 28 | fhs:garch | 0.49676 | fhs:garch | 0.49676 | 0.50381 |
| signal:k0.4 | min/log | 56 | fhs:garch | 0.5038 | fhs:garch | 0.5038 | 0.50705 |
| signal:k0.4 | min/log | 90 | imp:har | 0.50859 | imp:har | 0.50859 | 0.51271 |
| signal:k0.4 | min/crps | 7 | fhs:garch | 0.029514 | fhs:garch | 0.029514 | 0.029868 |
| signal:k0.4 | min/crps | 28 | fhs:garch | 0.054963 | fhs:garch | 0.054963 | 0.055457 |
| signal:k0.4 | min/crps | 56 | fhs:har | 0.076903 | fhs:garch | 0.076864 | 0.077198 |
| signal:k0.4 | min/crps | 90 | imp:har | 0.096857 | imp:har | 0.096857 | 0.097157 |
| signal:k0.8 | rv/mse_log | 7 | c:garch | 1.0653 | c:garch | 1.0653 | 1.8576 |
| signal:k0.8 | rv/mse_log | 28 | c:garch | 0.71185 | c:garch | 0.71185 | 1.0097 |
| signal:k0.8 | rv/mse_log | 56 | c:har | 0.59778 | c:har | 0.59778 | 0.71879 |
| signal:k0.8 | rv/mse_log | 90 | c:har | 0.49386 | c:har | 0.49386 | 0.54641 |
| signal:k0.8 | rv/qlike | 7 | garch | 0.53817 | garch | 0.53817 | 0.70516 |
| signal:k0.8 | rv/qlike | 28 | c:garch | 0.36791 | c:garch | 0.36791 | 0.4339 |
| signal:k0.8 | rv/qlike | 56 | c:garch | 0.31289 | har | 0.30962 | 0.32503 |
| signal:k0.8 | rv/qlike | 90 | har | 0.25709 | uncond | 0.25586 | 0.25586 |
| signal:k0.8 | rv/pinball | 7 | fhs:garch | 0.0020029 | fhs:garch | 0.0020029 | 0.0023368 |
| signal:k0.8 | rv/pinball | 28 | fhs:har | 0.0063305 | fhs:har | 0.0063305 | 0.00695 |
| signal:k0.8 | rv/pinball | 56 | fhs:har | 0.011186 | fhs:har | 0.011186 | 0.011661 |
| signal:k0.8 | rv/pinball | 90 | fhs:har | 0.016166 | fhs:har | 0.016166 | 0.016259 |
| signal:k0.8 | rv/brier | 7 | fhs:garch | 0.14129 | fhs:garch | 0.14129 | 0.16357 |
| signal:k0.8 | rv/brier | 28 | fhs:garch | 0.14971 | fhs:garch | 0.14971 | 0.16508 |
| signal:k0.8 | rv/brier | 56 | fhs:har | 0.16241 | fhs:har | 0.16241 | 0.16834 |
| signal:k0.8 | rv/brier | 90 | fhs:har | 0.16889 | fhs:har | 0.16889 | 0.1699 |
| signal:k0.8 | rv/log | 7 | fhs:garch | 0.44176 | fhs:garch | 0.44176 | 0.50696 |
| signal:k0.8 | rv/log | 28 | fhs:garch | 0.46704 | fhs:garch | 0.46704 | 0.50937 |
| signal:k0.8 | rv/log | 56 | fhs:har | 0.50229 | fhs:har | 0.50229 | 0.51635 |
| signal:k0.8 | rv/log | 90 | fhs:har | 0.5207 | emp | 0.51924 | 0.51924 |
| signal:k0.8 | rv/crps | 7 | fhs:garch | 0.0036284 | fhs:garch | 0.0036284 | 0.0039637 |
| signal:k0.8 | rv/crps | 28 | fhs:har | 0.012331 | fhs:har | 0.012331 | 0.013076 |
| signal:k0.8 | rv/crps | 56 | fhs:har | 0.022531 | fhs:har | 0.022531 | 0.023126 |
| signal:k0.8 | rv/crps | 90 | fhs:har | 0.033414 | fhs:har | 0.033414 | 0.033512 |
| signal:k0.8 | mdd/pinball | 7 | fhs:garch | 0.010713 | fhs:garch | 0.010713 | 0.011914 |
| signal:k0.8 | mdd/pinball | 28 | imp:har | 0.02249 | imp:har | 0.02249 | 0.023889 |
| signal:k0.8 | mdd/pinball | 56 | imp:har | 0.031585 | imp:har | 0.031585 | 0.033162 |
| signal:k0.8 | mdd/pinball | 90 | imp:har | 0.039088 | imp:har | 0.039088 | 0.0413 |
| signal:k0.8 | mdd/brier | 7 | fhs:garch | 0.15085 | fhs:garch | 0.15085 | 0.16232 |
| signal:k0.8 | mdd/brier | 28 | fhs:garch | 0.15611 | fhs:garch | 0.15611 | 0.16294 |
| signal:k0.8 | mdd/brier | 56 | fhs:garch | 0.16266 | fhs:har | 0.16204 | 0.16429 |
| signal:k0.8 | mdd/brier | 90 | fhs:har | 0.16822 | emp | 0.16804 | 0.16804 |
| signal:k0.8 | mdd/log | 7 | fhs:garch | 0.46947 | fhs:garch | 0.46947 | 0.50477 |
| signal:k0.8 | mdd/log | 28 | fhs:garch | 0.48499 | fhs:garch | 0.48499 | 0.50543 |
| signal:k0.8 | mdd/log | 56 | fhs:garch | 0.50305 | fhs:har | 0.50178 | 0.50756 |
| signal:k0.8 | mdd/log | 90 | imp:har | 0.51837 | emp | 0.51599 | 0.51599 |
| signal:k0.8 | mdd/crps | 7 | fhs:garch | 0.024725 | fhs:garch | 0.024725 | 0.026206 |
| signal:k0.8 | mdd/crps | 28 | fhs:garch | 0.052382 | fhs:garch | 0.052382 | 0.054283 |
| signal:k0.8 | mdd/crps | 56 | fhs:garch | 0.075893 | fhs:har | 0.075523 | 0.076419 |
| signal:k0.8 | mdd/crps | 90 | fhs:har | 0.095581 | fhs:har | 0.095581 | 0.095686 |
| signal:k0.8 | min/pinball | 7 | fhs:garch | 0.011384 | fhs:garch | 0.011384 | 0.012313 |
| signal:k0.8 | min/pinball | 28 | fhs:garch | 0.023074 | fhs:garch | 0.023074 | 0.024055 |
| signal:k0.8 | min/pinball | 56 | imp:har | 0.032459 | imp:har | 0.032459 | 0.033489 |
| signal:k0.8 | min/pinball | 90 | imp:har | 0.040423 | imp:har | 0.040423 | 0.041987 |
| signal:k0.8 | min/brier | 7 | fhs:garch | 0.15366 | fhs:garch | 0.15366 | 0.1609 |
| signal:k0.8 | min/brier | 28 | fhs:garch | 0.15791 | fhs:garch | 0.15791 | 0.16204 |
| signal:k0.8 | min/brier | 56 | fhs:garch | 0.16173 | fhs:garch | 0.16173 | 0.16294 |
| signal:k0.8 | min/brier | 90 | fhs:garch | 0.16475 | emp | 0.16407 | 0.16407 |
| signal:k0.8 | min/log | 7 | fhs:garch | 0.4789 | fhs:garch | 0.4789 | 0.50181 |
| signal:k0.8 | min/log | 28 | fhs:garch | 0.49116 | fhs:garch | 0.49116 | 0.50381 |
| signal:k0.8 | min/log | 56 | fhs:garch | 0.50143 | fhs:garch | 0.50143 | 0.50511 |
| signal:k0.8 | min/log | 90 | fhs:har | 0.50725 | emp | 0.50696 | 0.50696 |
| signal:k0.8 | min/crps | 7 | fhs:garch | 0.028543 | fhs:garch | 0.028543 | 0.029298 |
| signal:k0.8 | min/crps | 28 | fhs:garch | 0.05455 | fhs:garch | 0.05455 | 0.055429 |
| signal:k0.8 | min/crps | 56 | fhs:garch | 0.077027 | fhs:har | 0.076984 | 0.077345 |
| signal:k0.8 | min/crps | 90 | fhs:har | 0.09727 | fhs:har | 0.09727 | 0.097288 |
| volstate:acc0.75 | rv/mse_log | 7 | c:garch | 0.68577 | c:garch | 0.68577 | 0.83086 |
| volstate:acc0.75 | rv/mse_log | 28 | c:garch | 0.28774 | c:garch | 0.28774 | 0.31721 |
| volstate:acc0.75 | rv/mse_log | 56 | c:garch | 0.19592 | c:har | 0.19544 | 0.20503 |
| volstate:acc0.75 | rv/mse_log | 90 | c:har | 0.14728 | c:har | 0.14728 | 0.14878 |
| volstate:acc0.75 | rv/qlike | 7 | garch | 0.34693 | garch | 0.34693 | 0.35633 |
| volstate:acc0.75 | rv/qlike | 28 | garch | 0.1488 | har | 0.14815 | 0.15149 |
| volstate:acc0.75 | rv/qlike | 56 | har | 0.099017 | har | 0.099017 | 0.099372 |
| volstate:acc0.75 | rv/qlike | 90 | uncond | 0.0726 | uncond | 0.0726 | 0.0726 |
| volstate:acc0.75 | rv/pinball | 7 | fhs:garch | 0.0015648 | fhs:garch | 0.0015648 | 0.0015843 |
| volstate:acc0.75 | rv/pinball | 28 | fhs:har | 0.0036216 | fhs:har | 0.0036216 | 0.0036459 |
| volstate:acc0.75 | rv/pinball | 56 | fhs:har | 0.0055669 | emp | 0.0055354 | 0.0055354 |
| volstate:acc0.75 | rv/pinball | 90 | emp | 0.0073436 | emp | 0.0073436 | 0.0073436 |
| volstate:acc0.75 | rv/brier | 7 | fhs:garch | 0.16088 | fhs:garch | 0.16088 | 0.16321 |
| volstate:acc0.75 | rv/brier | 28 | fhs:garch | 0.16543 | fhs:har | 0.16515 | 0.16742 |
| volstate:acc0.75 | rv/brier | 56 | fhs:garch | 0.16891 | fhs:har | 0.16857 | 0.16892 |
| volstate:acc0.75 | rv/brier | 90 | emp | 0.17094 | emp | 0.17094 | 0.17094 |
| volstate:acc0.75 | rv/log | 7 | fhs:garch | 0.49899 | fhs:garch | 0.49899 | 0.50688 |
| volstate:acc0.75 | rv/log | 28 | fhs:garch | 0.51001 | fhs:har | 0.50943 | 0.51548 |
| volstate:acc0.75 | rv/log | 56 | emp | 0.5178 | emp | 0.5178 | 0.5178 |
| volstate:acc0.75 | rv/log | 90 | emp | 0.52142 | emp | 0.52142 | 0.52142 |
| volstate:acc0.75 | rv/crps | 7 | fhs:garch | 0.0031591 | fhs:garch | 0.0031591 | 0.0031966 |
| volstate:acc0.75 | rv/crps | 28 | fhs:garch | 0.0086063 | fhs:har | 0.0086022 | 0.0087149 |
| volstate:acc0.75 | rv/crps | 56 | fhs:garch | 0.014264 | fhs:har | 0.014252 | 0.014285 |
| volstate:acc0.75 | rv/crps | 90 | emp | 0.019759 | emp | 0.019759 | 0.019759 |
| volstate:acc0.75 | mdd/pinball | 7 | imp:garch | 0.010542 | imp:garch | 0.010542 | 0.010662 |
| volstate:acc0.75 | mdd/pinball | 28 | imp:har | 0.020057 | imp:har | 0.020057 | 0.020467 |
| volstate:acc0.75 | mdd/pinball | 56 | imp:har | 0.027803 | imp:har | 0.027803 | 0.028687 |
| volstate:acc0.75 | mdd/pinball | 90 | imp:uncond | 0.0346 | imp:uncond | 0.0346 | 0.036469 |
| volstate:acc0.75 | mdd/brier | 7 | fhs:garch | 0.16065 | fhs:garch | 0.16065 | 0.16166 |
| volstate:acc0.75 | mdd/brier | 28 | imp:har | 0.16081 | imp:har | 0.16081 | 0.16205 |
| volstate:acc0.75 | mdd/brier | 56 | imp:uncond | 0.16048 | imp:har | 0.16046 | 0.16316 |
| volstate:acc0.75 | mdd/brier | 90 | imp:uncond | 0.16009 | imp:uncond | 0.16009 | 0.16508 |
| volstate:acc0.75 | mdd/log | 7 | fhs:garch | 0.50022 | fhs:garch | 0.50022 | 0.50364 |
| volstate:acc0.75 | mdd/log | 28 | imp:har | 0.49914 | imp:har | 0.49914 | 0.50353 |
| volstate:acc0.75 | mdd/log | 56 | imp:uncond | 0.49693 | imp:har | 0.49676 | 0.50515 |
| volstate:acc0.75 | mdd/log | 90 | imp:uncond | 0.49319 | imp:uncond | 0.49319 | 0.50815 |
| volstate:acc0.75 | mdd/crps | 7 | fhs:garch | 0.026264 | fhs:garch | 0.026264 | 0.026391 |
| volstate:acc0.75 | mdd/crps | 28 | fhs:garch | 0.051741 | fhs:har | 0.051737 | 0.051915 |
| volstate:acc0.75 | mdd/crps | 56 | imp:har | 0.072476 | imp:har | 0.072476 | 0.073314 |
| volstate:acc0.75 | mdd/crps | 90 | imp:uncond | 0.09089 | imp:uncond | 0.09089 | 0.093239 |
| volstate:acc0.75 | min/pinball | 7 | imp:garch | 0.011725 | imp:garch | 0.011725 | 0.011812 |
| volstate:acc0.75 | min/pinball | 28 | imp:har | 0.022301 | imp:har | 0.022301 | 0.022673 |
| volstate:acc0.75 | min/pinball | 56 | imp:har | 0.031048 | imp:har | 0.031048 | 0.031946 |
| volstate:acc0.75 | min/pinball | 90 | imp:uncond | 0.038936 | imp:uncond | 0.038936 | 0.040746 |
| volstate:acc0.75 | min/brier | 7 | fhs:garch | 0.16052 | fhs:garch | 0.16052 | 0.16117 |
| volstate:acc0.75 | min/brier | 28 | imp:har | 0.15969 | imp:har | 0.15969 | 0.16102 |
| volstate:acc0.75 | min/brier | 56 | imp:har | 0.15945 | imp:har | 0.15945 | 0.16215 |
| volstate:acc0.75 | min/brier | 90 | imp:uncond | 0.16012 | imp:uncond | 0.16012 | 0.1647 |
| volstate:acc0.75 | min/log | 7 | fhs:garch | 0.50045 | fhs:garch | 0.50045 | 0.50263 |
| volstate:acc0.75 | min/log | 28 | imp:har | 0.49717 | imp:har | 0.49717 | 0.50145 |
| volstate:acc0.75 | min/log | 56 | imp:har | 0.49471 | imp:har | 0.49471 | 0.50304 |
| volstate:acc0.75 | min/log | 90 | imp:uncond | 0.49427 | imp:uncond | 0.49427 | 0.50805 |
| volstate:acc0.75 | min/crps | 7 | fhs:garch | 0.031718 | fhs:garch | 0.031718 | 0.031781 |
| volstate:acc0.75 | min/crps | 28 | imp:har | 0.059133 | imp:har | 0.059133 | 0.059502 |
| volstate:acc0.75 | min/crps | 56 | imp:har | 0.082527 | imp:har | 0.082527 | 0.08368 |
| volstate:acc0.75 | min/crps | 90 | imp:uncond | 0.10407 | imp:uncond | 0.10407 | 0.10665 |
| volstate:acc1 | rv/mse_log | 7 | c:garch | 0.68532 | c:garch | 0.68532 | 0.83038 |
| volstate:acc1 | rv/mse_log | 28 | c:har | 0.28955 | c:har | 0.28955 | 0.3189 |
| volstate:acc1 | rv/mse_log | 56 | c:har | 0.19714 | c:har | 0.19714 | 0.20635 |
| volstate:acc1 | rv/mse_log | 90 | c:har | 0.14844 | c:har | 0.14844 | 0.1496 |
| volstate:acc1 | rv/qlike | 7 | c:garch | 0.3481 | garch | 0.34773 | 0.35711 |
| volstate:acc1 | rv/qlike | 28 | har | 0.14969 | har | 0.14969 | 0.15294 |
| volstate:acc1 | rv/qlike | 56 | har | 0.10037 | har | 0.10037 | 0.10062 |
| volstate:acc1 | rv/qlike | 90 | uncond | 0.073536 | uncond | 0.073536 | 0.073536 |
| volstate:acc1 | rv/pinball | 7 | fhs:har | 0.0015751 | fhs:har | 0.0015751 | 0.0015939 |
| volstate:acc1 | rv/pinball | 28 | fhs:har | 0.003679 | fhs:har | 0.003679 | 0.0036999 |
| volstate:acc1 | rv/pinball | 56 | emp | 0.0056506 | emp | 0.0056506 | 0.0056506 |
| volstate:acc1 | rv/pinball | 90 | emp | 0.0075287 | emp | 0.0075287 | 0.0075287 |
| volstate:acc1 | rv/brier | 7 | fhs:garch | 0.15967 | fhs:garch | 0.15967 | 0.16181 |
| volstate:acc1 | rv/brier | 28 | fhs:har | 0.16224 | fhs:har | 0.16224 | 0.16398 |
| volstate:acc1 | rv/brier | 56 | emp | 0.16628 | fhs:garch | 0.16622 | 0.16628 |
| volstate:acc1 | rv/brier | 90 | emp | 0.16833 | emp | 0.16833 | 0.16833 |
| volstate:acc1 | rv/log | 7 | fhs:garch | 0.49616 | fhs:garch | 0.49616 | 0.50363 |
| volstate:acc1 | rv/log | 28 | fhs:har | 0.50296 | fhs:har | 0.50296 | 0.50753 |
| volstate:acc1 | rv/log | 56 | emp | 0.51188 | emp | 0.51188 | 0.51188 |
| volstate:acc1 | rv/log | 90 | emp | 0.51599 | emp | 0.51599 | 0.51599 |
| volstate:acc1 | rv/crps | 7 | fhs:garch | 0.0031692 | fhs:garch | 0.0031692 | 0.0032044 |
| volstate:acc1 | rv/crps | 28 | fhs:har | 0.0086631 | fhs:har | 0.0086631 | 0.0087717 |
| volstate:acc1 | rv/crps | 56 | fhs:har | 0.014377 | fhs:har | 0.014377 | 0.014408 |
| volstate:acc1 | rv/crps | 90 | emp | 0.019937 | emp | 0.019937 | 0.019937 |
| volstate:acc1 | mdd/pinball | 7 | imp:garch | 0.010527 | imp:garch | 0.010527 | 0.010637 |
| volstate:acc1 | mdd/pinball | 28 | imp:har | 0.020073 | imp:har | 0.020073 | 0.020499 |
| volstate:acc1 | mdd/pinball | 56 | imp:uncond | 0.027877 | imp:har | 0.027859 | 0.028806 |
| volstate:acc1 | mdd/pinball | 90 | imp:uncond | 0.034873 | imp:uncond | 0.034873 | 0.036756 |
| volstate:acc1 | mdd/brier | 7 | fhs:garch | 0.16065 | fhs:garch | 0.16065 | 0.16156 |
| volstate:acc1 | mdd/brier | 28 | imp:har | 0.16131 | imp:har | 0.16131 | 0.16282 |
| volstate:acc1 | mdd/brier | 56 | imp:uncond | 0.16383 | imp:har | 0.16377 | 0.16687 |
| volstate:acc1 | mdd/brier | 90 | imp:uncond | 0.16497 | imp:uncond | 0.16497 | 0.17011 |
| volstate:acc1 | mdd/log | 7 | fhs:garch | 0.50024 | fhs:garch | 0.50024 | 0.50338 |
| volstate:acc1 | mdd/log | 28 | imp:har | 0.50047 | imp:har | 0.50047 | 0.50536 |
| volstate:acc1 | mdd/log | 56 | imp:uncond | 0.50454 | imp:har | 0.5043 | 0.51368 |
| volstate:acc1 | mdd/log | 90 | imp:uncond | 0.50537 | imp:uncond | 0.50537 | 0.52051 |
| volstate:acc1 | mdd/crps | 7 | fhs:garch | 0.026237 | fhs:garch | 0.026237 | 0.026351 |
| volstate:acc1 | mdd/crps | 28 | fhs:garch | 0.051899 | fhs:har | 0.051878 | 0.052044 |
| volstate:acc1 | mdd/crps | 56 | imp:uncond | 0.072849 | imp:har | 0.072806 | 0.073711 |
| volstate:acc1 | mdd/crps | 90 | imp:uncond | 0.0917 | imp:uncond | 0.0917 | 0.094069 |
| volstate:acc1 | min/pinball | 7 | imp:garch | 0.011708 | imp:garch | 0.011708 | 0.011791 |
| volstate:acc1 | min/pinball | 28 | imp:har | 0.022343 | imp:har | 0.022343 | 0.022733 |
| volstate:acc1 | min/pinball | 56 | imp:har | 0.031211 | imp:har | 0.031211 | 0.032154 |
| volstate:acc1 | min/pinball | 90 | imp:uncond | 0.039249 | imp:uncond | 0.039249 | 0.041153 |
| volstate:acc1 | min/brier | 7 | fhs:garch | 0.16071 | fhs:garch | 0.16071 | 0.16132 |
| volstate:acc1 | min/brier | 28 | imp:har | 0.16195 | imp:har | 0.16195 | 0.16332 |
| volstate:acc1 | min/brier | 56 | imp:uncond | 0.16375 | imp:har | 0.16368 | 0.16651 |
| volstate:acc1 | min/brier | 90 | imp:uncond | 0.16489 | imp:uncond | 0.16489 | 0.16962 |
| volstate:acc1 | min/log | 7 | fhs:garch | 0.50096 | fhs:garch | 0.50096 | 0.50295 |
| volstate:acc1 | min/log | 28 | imp:har | 0.50254 | imp:har | 0.50254 | 0.50683 |
| volstate:acc1 | min/log | 56 | imp:uncond | 0.505 | imp:har | 0.50472 | 0.51336 |
| volstate:acc1 | min/log | 90 | imp:uncond | 0.50588 | imp:uncond | 0.50588 | 0.51984 |
| volstate:acc1 | min/crps | 7 | fhs:garch | 0.031704 | fhs:garch | 0.031704 | 0.03176 |
| volstate:acc1 | min/crps | 28 | imp:har | 0.059337 | imp:har | 0.059337 | 0.059723 |
| volstate:acc1 | min/crps | 56 | imp:uncond | 0.08308 | imp:har | 0.083063 | 0.08425 |
| volstate:acc1 | min/crps | 90 | imp:uncond | 0.10497 | imp:uncond | 0.10497 | 0.10752 |

## T4. Power of the frozen nested candidate against the best reference

### signal:k0.2 (1000 simulations)

Size of the improvement at 2 500 bars (ratio of means over paths):

| h | QLIKE ratio | R2 gain (log variance) | R2 of reference | pinball gain rv | pinball gain mdd | pinball gain min |
|---|---|---|---|---|---|---|
| 7 | 0.9887 | +0.0095 | 0.1062 | 0.55% | 0.30% | 0.28% |
| 28 | 1.0043 | -0.0039 | 0.1348 | -0.35% | -0.02% | 0.01% |
| 56 | 1.0157 | -0.0150 | 0.1005 | -0.97% | -0.31% | -0.19% |
| 90 | 1.0226 | -0.0213 | 0.0832 | -1.32% | -0.39% | -0.22% |

Detection rate of the most powerful test that is valid at that horizon and sample size under the reading `upper`; † valid for stationary features only; `no valid test` where none is. Every test is in `power.csv`.

| target/score | h | 365 bars | 700 bars | 1065 bars | 1500 bars | 2500 bars |
|---|---|---|---|---|---|---|
| rv/mse_log | 7 | no valid test | 12.9% [11.0, 15.1] (129/1000) fb05† | 14.2% [12.2, 16.5] (142/1000) fb05† | 18.2% [15.9, 20.7] (182/1000) fb05† | 24.4% [21.8, 27.2] (244/1000) fb05† |
| rv/mse_log | 28 | 4.6% [3.5, 6.1] (46/1000) bm4† | 5.8% [4.5, 7.4] (58/1000) bm4† | 5.6% [4.3, 7.2] (56/1000) bm4† | no valid test | 8.2% [6.7, 10.1] (82/1000) fb05† |
| rv/mse_log | 56 | 3.3% [2.4, 4.6] (33/1000) sub† | 3.3% [2.4, 4.6] (33/1000) bm4† | 3.4% [2.4, 4.7] (34/1000) fb05† | 2.7% [1.9, 3.9] (27/1000) bm4† | 3.1% [2.2, 4.4] (31/1000) fb05† |
| rv/mse_log | 90 | 2.6% [1.8, 3.8] (26/1000) sub† | 3.7% [2.7, 5.1] (37/1000) sub† | 3.3% [2.4, 4.6] (33/1000) sub† | 4.2% [3.1, 5.6] (42/1000) sub† | 3.6% [2.6, 4.9] (36/1000) sub† |
| rv/qlike | 7 | 7.3% [5.8, 9.1] (73/1000) bm4† | 11.6% [9.8, 13.7] (116/1000) pb_fb02† | 14.2% [12.2, 16.5] (142/1000) pb_fb02† | 18.3% [16.0, 20.8] (183/1000) pb_fb02† | 25.1% [22.5, 27.9] (251/1000) pb_fb02† |
| rv/qlike | 28 | no valid test | 5.6% [4.3, 7.2] (56/1000) fb05† | 6.7% [5.3, 8.4] (67/1000) fb05† | 7.3% [5.8, 9.1] (73/1000) pb_fb02† | 9.4% [7.7, 11.4] (94/1000) pb_fb02† |
| rv/qlike | 56 | no valid test | 3.5% [2.5, 4.8] (35/1000) pb_bm4† | 3.5% [2.5, 4.8] (35/1000) bm4† | 3.6% [2.6, 4.9] (36/1000) pb_fb02† | 3.7% [2.7, 5.1] (37/1000) pb_fb02† |
| rv/qlike | 90 | 2.4% [1.6, 3.5] (24/1000) sub† | 3.0% [2.1, 4.3] (30/1000) sub† | 3.8% [2.8, 5.2] (38/1000) sub† | 4.3% [3.2, 5.7] (43/1000) sub† | 2.6% [1.8, 3.8] (26/1000) pb_fb02† |
| rv/pinball | 7 | 6.6% [5.2, 8.3] (66/1000) fb05† | 6.7% [5.3, 8.4] (67/1000) fb05† | 8.5% [6.9, 10.4] (85/1000) fb05† | 9.5% [7.8, 11.5] (95/1000) fb05† | 14.5% [12.5, 16.8] (145/1000) hln† |
| rv/pinball | 28 | no valid test | 3.5% [2.5, 4.8] (35/1000) bm4† | 3.5% [2.5, 4.8] (35/1000) fb05 | 3.9% [2.9, 5.3] (39/1000) fb05 | 4.2% [3.1, 5.6] (42/1000) fb05 |
| rv/pinball | 56 | no valid test | 4.0% [3.0, 5.4] (40/1000) fb05† | 3.8% [2.8, 5.2] (38/1000) fb05† | 2.2% [1.5, 3.3] (22/1000) bm4 | 2.1% [1.4, 3.2] (21/1000) fb05† |
| rv/pinball | 90 | no valid test | 3.4% [2.4, 4.7] (34/1000) sub† | 3.8% [2.8, 5.2] (38/1000) sub† | 2.8% [1.9, 4.0] (28/1000) sub† | 2.7% [1.9, 3.9] (27/1000) fb05† |
| rv/brier | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/crps | 7 | no valid test | 9.9% [8.2, 11.9] (99/1000) fb05† | 11.4% [9.6, 13.5] (114/1000) fb05† | 14.8% [12.7, 17.1] (148/1000) fb05† | 19.7% [17.4, 22.3] (197/1000) fb05† |
| rv/crps | 28 | 5.6% [4.3, 7.2] (56/1000) bm4† | 5.5% [4.2, 7.1] (55/1000) bm4† | 6.7% [5.3, 8.4] (67/1000) fb05† | 7.3% [5.8, 9.1] (73/1000) fb05† | 9.7% [8.0, 11.7] (97/1000) fb05† |
| rv/crps | 56 | 4.3% [3.2, 5.7] (43/1000) sub† | 3.3% [2.4, 4.6] (33/1000) sub† | 3.2% [2.3, 4.5] (32/1000) fb05† | 3.5% [2.5, 4.8] (35/1000) sub† | 2.9% [2.0, 4.1] (29/1000) fb05† |
| rv/crps | 90 | 2.9% [2.0, 4.1] (29/1000) sub† | 3.3% [2.4, 4.6] (33/1000) sub† | 3.5% [2.5, 4.8] (35/1000) sub† | 4.0% [3.0, 5.4] (40/1000) sub† | 3.3% [2.4, 4.6] (33/1000) sub† |
| mdd/pinball | 7 | 6.1% [4.8, 7.8] (61/1000) fb05† | 7.1% [5.7, 8.9] (71/1000) fb05† | 7.7% [6.2, 9.5] (77/1000) fb05† | 9.1% [7.5, 11.0] (91/1000) fb05 | 10.6% [8.8, 12.7] (106/1000) fb05 |
| mdd/pinball | 28 | 4.5% [3.4, 6.0] (45/1000) bm4† | 4.9% [3.7, 6.4] (49/1000) fb05† | 4.5% [3.4, 6.0] (45/1000) bm4† | 6.0% [4.7, 7.6] (60/1000) hln† | 5.9% [4.6, 7.5] (59/1000) fb05 |
| mdd/pinball | 56 | no valid test | 4.6% [3.5, 6.1] (46/1000) bm4† | 3.4% [2.4, 4.7] (34/1000) bm4† | 4.6% [3.5, 6.1] (46/1000) sub† | 5.2% [4.0, 6.8] (52/1000) sub† |
| mdd/pinball | 90 | no valid test | no valid test | no valid test | 4.3% [3.2, 5.7] (43/1000) bm4† | 3.8% [2.8, 5.2] (38/1000) fb05† |
| mdd/brier | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/crps | 7 | 7.2% [5.8, 9.0] (72/1000) fb05 | 7.7% [6.2, 9.5] (77/1000) bm4 | 8.8% [7.2, 10.7] (88/1000) bm4 | 10.6% [8.8, 12.7] (106/1000) fb05 | 14.9% [12.8, 17.2] (149/1000) fb05 |
| mdd/crps | 28 | 4.1% [3.0, 5.5] (41/1000) bm4† | 5.1% [3.9, 6.6] (51/1000) fb05† | 5.9% [4.6, 7.5] (59/1000) bm4† | 6.6% [5.2, 8.3] (66/1000) bm4† | 7.2% [5.8, 9.0] (72/1000) fb05† |
| mdd/crps | 56 | 3.5% [2.5, 4.8] (35/1000) sub† | 4.0% [3.0, 5.4] (40/1000) sub† | 5.2% [4.0, 6.8] (52/1000) sub† | 4.1% [3.0, 5.5] (41/1000) bm4† | 3.7% [2.7, 5.1] (37/1000) fb05† |
| mdd/crps | 90 | 4.3% [3.2, 5.7] (43/1000) sub | 3.4% [2.4, 4.7] (34/1000) sub | 4.7% [3.6, 6.2] (47/1000) bm4† | 5.3% [4.1, 6.9] (53/1000) fb05† | 4.5% [3.4, 6.0] (45/1000) fb05† |
| min/pinball | 7 | 5.6% [4.3, 7.2] (56/1000) bm4† | 5.8% [4.5, 7.4] (58/1000) fb05† | 6.3% [5.0, 8.0] (63/1000) fb05† | 7.7% [6.2, 9.5] (77/1000) fb05† | 12.6% [10.7, 14.8] (126/1000) hln† |
| min/pinball | 28 | 5.0% [3.8, 6.5] (50/1000) bm4† | 4.7% [3.6, 6.2] (47/1000) fb05† | 4.9% [3.7, 6.4] (49/1000) fb05† | 6.9% [5.5, 8.6] (69/1000) hln† | 5.9% [4.6, 7.5] (59/1000) fb05† |
| min/pinball | 56 | no valid test | 5.5% [4.2, 7.1] (55/1000) bm4† | 3.8% [2.8, 5.2] (38/1000) bm4† | 4.6% [3.5, 6.1] (46/1000) fb05† | 4.5% [3.4, 6.0] (45/1000) fb05† |
| min/pinball | 90 | no valid test | no valid test | no valid test | 5.0% [3.8, 6.5] (50/1000) bm4† | 4.3% [3.2, 5.7] (43/1000) fb05† |
| min/brier | 7 | no valid test | no valid test | 7.5% [6.0, 9.3] (75/1000) fb05† | no valid test | 11.9% [10.0, 14.1] (119/1000) fb05† |
| min/brier | 28 | no valid test | no valid test | no valid test | no valid test | 7.2% [5.8, 9.0] (72/1000) hln† |
| min/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/log | 7 | no valid test | no valid test | 8.4% [6.8, 10.3] (84/1000) bm4 | no valid test | 13.2% [11.2, 15.4] (132/1000) sub† |
| min/log | 28 | no valid test | no valid test | no valid test | no valid test | 9.1% [7.5, 11.0] (91/1000) hln† |
| min/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/crps | 7 | 6.5% [5.1, 8.2] (65/1000) bm4 | 7.6% [6.1, 9.4] (76/1000) bm4 | 8.1% [6.6, 10.0] (81/1000) bm4 | 9.1% [7.5, 11.0] (91/1000) fb05 | 11.7% [9.9, 13.8] (117/1000) fb05 |
| min/crps | 28 | 5.2% [4.0, 6.8] (52/1000) bm4† | 5.0% [3.8, 6.5] (50/1000) bm4 | 4.7% [3.6, 6.2] (47/1000) fb05† | 5.8% [4.5, 7.4] (58/1000) sub† | 7.7% [6.2, 9.5] (77/1000) hln† |
| min/crps | 56 | 4.7% [3.6, 6.2] (47/1000) sub† | 5.5% [4.2, 7.1] (55/1000) sub† | 5.9% [4.6, 7.5] (59/1000) sub† | 4.5% [3.4, 6.0] (45/1000) fb05† | 6.4% [5.0, 8.1] (64/1000) sub† |
| min/crps | 90 | 3.3% [2.4, 4.6] (33/1000) sub† | 4.6% [3.5, 6.1] (46/1000) sub† | 5.1% [3.9, 6.6] (51/1000) sub† | 4.7% [3.6, 6.2] (47/1000) fb05† | 5.3% [4.1, 6.9] (53/1000) sub† |

### signal:k0.4 (1000 simulations)

Size of the improvement at 2 500 bars (ratio of means over paths):

| h | QLIKE ratio | R2 gain (log variance) | R2 of reference | pinball gain rv | pinball gain mdd | pinball gain min |
|---|---|---|---|---|---|---|
| 7 | 0.9476 | +0.0426 | 0.1381 | 1.90% | 1.58% | 1.16% |
| 28 | 0.9793 | +0.0182 | 0.1415 | 0.61% | 0.87% | 0.59% |
| 56 | 0.9928 | -0.0053 | 0.0975 | -0.52% | 0.07% | 0.06% |
| 90 | 1.0111 | -0.0117 | 0.0724 | -0.95% | -0.30% | -0.18% |

Detection rate of the most powerful test that is valid at that horizon and sample size under the reading `upper`; † valid for stationary features only; `no valid test` where none is. Every test is in `power.csv`.

| target/score | h | 365 bars | 700 bars | 1065 bars | 1500 bars | 2500 bars |
|---|---|---|---|---|---|---|
| rv/mse_log | 7 | no valid test | 26.2% [23.6, 29.0] (262/1000) fb05† | 35.6% [32.7, 38.6] (356/1000) fb05† | 43.6% [40.6, 46.7] (436/1000) fb05† | 55.8% [52.7, 58.9] (558/1000) fb05† |
| rv/mse_log | 28 | 8.2% [6.7, 10.1] (82/1000) bm4† | 10.1% [8.4, 12.1] (101/1000) fb05† | 12.3% [10.4, 14.5] (123/1000) fb05† | no valid test | 20.2% [17.8, 22.8] (202/1000) fb05† |
| rv/mse_log | 56 | 3.5% [2.5, 4.8] (35/1000) sub† | 5.3% [4.1, 6.9] (53/1000) sub† | 6.0% [4.7, 7.6] (60/1000) bm4† | 4.6% [3.5, 6.1] (46/1000) bm4† | 6.7% [5.3, 8.4] (67/1000) fb05† |
| rv/mse_log | 90 | 3.2% [2.3, 4.5] (32/1000) sub† | 4.3% [3.2, 5.7] (43/1000) sub† | 4.5% [3.4, 6.0] (45/1000) sub† | 5.4% [4.2, 7.0] (54/1000) fb05† | 6.8% [5.4, 8.5] (68/1000) fb05† |
| rv/qlike | 7 | 15.1% [13.0, 17.5] (151/1000) bm4† | 26.0% [23.4, 28.8] (260/1000) pb_fb02† | 34.3% [31.4, 37.3] (343/1000) pb_fb02† | 41.3% [38.3, 44.4] (413/1000) pb_fb02† | 54.8% [51.7, 57.9] (548/1000) pb_fb02† |
| rv/qlike | 28 | no valid test | 9.3% [7.7, 11.3] (93/1000) bm4† | 12.5% [10.6, 14.7] (125/1000) pb_fb02† | 14.2% [12.2, 16.5] (142/1000) pb_fb02† | 19.4% [17.1, 22.0] (194/1000) pb_fb02† |
| rv/qlike | 56 | no valid test | 4.5% [3.4, 6.0] (45/1000) bm4† | 7.6% [6.1, 9.4] (76/1000) bm4† | 10.3% [8.6, 12.3] (103/1000) pb_fb02† | 12.2% [10.3, 14.4] (122/1000) fb05† |
| rv/qlike | 90 | 3.1% [2.2, 4.4] (31/1000) sub† | 4.9% [3.7, 6.4] (49/1000) sub† | 5.2% [4.0, 6.8] (52/1000) sub† | 6.3% [5.0, 8.0] (63/1000) sub† | 8.2% [6.7, 10.1] (82/1000) fb05† |
| rv/pinball | 7 | 8.8% [7.2, 10.7] (88/1000) bm4† | 9.0% [7.4, 10.9] (90/1000) fb05† | 11.4% [9.6, 13.5] (114/1000) fb05† | 13.6% [11.6, 15.9] (136/1000) fb05† | 22.5% [20.0, 25.2] (225/1000) hln† |
| rv/pinball | 28 | no valid test | 4.9% [3.7, 6.4] (49/1000) bm4† | 6.3% [5.0, 8.0] (63/1000) fb05 | 6.1% [4.8, 7.8] (61/1000) fb05 | 6.3% [5.0, 8.0] (63/1000) fb05 |
| rv/pinball | 56 | no valid test | 4.7% [3.6, 6.2] (47/1000) bm4† | 4.1% [3.0, 5.5] (41/1000) bm4† | 2.9% [2.0, 4.1] (29/1000) bm4 | 4.0% [3.0, 5.4] (40/1000) bm4† |
| rv/pinball | 90 | no valid test | 5.2% [4.0, 6.8] (52/1000) sub† | 4.6% [3.5, 6.1] (46/1000) sub† | 4.9% [3.7, 6.4] (49/1000) fb05† | 4.5% [3.4, 6.0] (45/1000) fb05† |
| rv/brier | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/crps | 7 | no valid test | 16.2% [14.0, 18.6] (162/1000) fb05† | 22.8% [20.3, 25.5] (228/1000) fb05† | 26.4% [23.8, 29.2] (264/1000) fb05† | 33.9% [31.0, 36.9] (339/1000) fb05† |
| rv/crps | 28 | 8.0% [6.5, 9.8] (80/1000) bm4† | 8.0% [6.5, 9.8] (80/1000) fb05† | 10.3% [8.6, 12.3] (103/1000) fb05† | 10.1% [8.4, 12.1] (101/1000) fb05† | 15.2% [13.1, 17.6] (152/1000) fb05† |
| rv/crps | 56 | 4.4% [3.3, 5.9] (44/1000) sub† | 7.4% [5.9, 9.2] (74/1000) sub† | 7.3% [5.8, 9.1] (73/1000) fb05† | 8.9% [7.3, 10.8] (89/1000) sub† | 9.6% [7.9, 11.6] (96/1000) fb05† |
| rv/crps | 90 | 3.5% [2.5, 4.8] (35/1000) sub† | 4.7% [3.6, 6.2] (47/1000) sub† | 5.1% [3.9, 6.6] (51/1000) sub† | 6.0% [4.7, 7.6] (60/1000) fb05† | 6.7% [5.3, 8.4] (67/1000) fb05† |
| mdd/pinball | 7 | 8.2% [6.7, 10.1] (82/1000) fb05† | 10.9% [9.1, 13.0] (109/1000) fb05† | 13.7% [11.7, 16.0] (137/1000) fb05† | 16.1% [14.0, 18.5] (161/1000) fb05 | 21.3% [18.9, 23.9] (213/1000) fb05 |
| mdd/pinball | 28 | 7.4% [5.9, 9.2] (74/1000) bm4† | 6.9% [5.5, 8.6] (69/1000) fb05† | 8.3% [6.7, 10.2] (83/1000) fb05† | 10.2% [8.5, 12.2] (102/1000) hln† | 11.1% [9.3, 13.2] (111/1000) fb05 |
| mdd/pinball | 56 | no valid test | 4.8% [3.6, 6.3] (48/1000) bm4† | 4.6% [3.5, 6.1] (46/1000) bm4† | 5.6% [4.3, 7.2] (56/1000) fb05† | 5.4% [4.2, 7.0] (54/1000) fb05† |
| mdd/pinball | 90 | no valid test | no valid test | no valid test | 5.2% [4.0, 6.8] (52/1000) bm4† | 5.0% [3.8, 6.5] (50/1000) fb05† |
| mdd/brier | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/crps | 7 | 10.5% [8.7, 12.6] (105/1000) fb05 | 14.4% [12.4, 16.7] (144/1000) fb05 | 17.1% [14.9, 19.6] (171/1000) fb05 | 21.4% [19.0, 24.0] (214/1000) fb05 | 26.4% [23.8, 29.2] (264/1000) fb05 |
| mdd/crps | 28 | 6.4% [5.0, 8.1] (64/1000) bm4† | 7.7% [6.2, 9.5] (77/1000) fb05† | 8.5% [6.9, 10.4] (85/1000) fb05† | 9.4% [7.7, 11.4] (94/1000) fb05† | 13.2% [11.2, 15.4] (132/1000) fb05† |
| mdd/crps | 56 | 3.8% [2.8, 5.2] (38/1000) sub† | 5.1% [3.9, 6.6] (51/1000) bm4† | 5.8% [4.5, 7.4] (58/1000) fb05† | 5.3% [4.1, 6.9] (53/1000) fb05† | 6.4% [5.0, 8.1] (64/1000) bm4† |
| mdd/crps | 90 | 3.6% [2.6, 4.9] (36/1000) sub | 4.6% [3.5, 6.1] (46/1000) sub | 4.4% [3.3, 5.9] (44/1000) sub† | 4.9% [3.7, 6.4] (49/1000) bm4† | 5.2% [4.0, 6.8] (52/1000) fb05† |
| min/pinball | 7 | 8.9% [7.3, 10.8] (89/1000) fb05† | 10.7% [8.9, 12.8] (107/1000) fb05† | 12.5% [10.6, 14.7] (125/1000) fb05† | 15.6% [13.5, 18.0] (156/1000) fb05† | 23.0% [20.5, 25.7] (230/1000) hln† |
| min/pinball | 28 | 7.9% [6.4, 9.7] (79/1000) bm4† | 7.1% [5.7, 8.9] (71/1000) fb05† | 8.3% [6.7, 10.2] (83/1000) fb05† | 9.6% [7.9, 11.6] (96/1000) hln† | 10.0% [8.3, 12.0] (100/1000) fb05† |
| min/pinball | 56 | no valid test | 3.9% [2.9, 5.3] (39/1000) bm4† | 4.9% [3.7, 6.4] (49/1000) bm4† | 6.4% [5.0, 8.1] (64/1000) fb05† | 6.5% [5.1, 8.2] (65/1000) fb05† |
| min/pinball | 90 | no valid test | no valid test | no valid test | 4.6% [3.5, 6.1] (46/1000) bm4† | 5.8% [4.5, 7.4] (58/1000) fb05† |
| min/brier | 7 | no valid test | no valid test | 15.4% [13.3, 17.8] (154/1000) fb05† | no valid test | 23.5% [21.0, 26.2] (235/1000) fb05† |
| min/brier | 28 | no valid test | no valid test | no valid test | no valid test | 12.1% [10.2, 14.3] (121/1000) hln† |
| min/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/log | 7 | no valid test | no valid test | 15.0% [12.9, 17.3] (150/1000) bm4 | no valid test | 26.6% [24.0, 29.4] (266/1000) fb05† |
| min/log | 28 | no valid test | no valid test | no valid test | no valid test | 13.3% [11.3, 15.5] (133/1000) hln† |
| min/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/crps | 7 | 8.2% [6.7, 10.1] (82/1000) bm4 | 12.4% [10.5, 14.6] (124/1000) fb05 | 14.2% [12.2, 16.5] (142/1000) fb05 | 16.7% [14.5, 19.1] (167/1000) fb05 | 21.1% [18.7, 23.7] (211/1000) fb05 |
| min/crps | 28 | 5.0% [3.8, 6.5] (50/1000) sub† | 7.5% [6.0, 9.3] (75/1000) bm4 | 7.8% [6.3, 9.6] (78/1000) fb05† | 8.4% [6.8, 10.3] (84/1000) sub† | 10.5% [8.7, 12.6] (105/1000) fb05† |
| min/crps | 56 | 4.5% [3.4, 6.0] (45/1000) sub† | 6.0% [4.7, 7.6] (60/1000) bm4† | 4.1% [3.0, 5.5] (41/1000) sub† | 6.4% [5.0, 8.1] (64/1000) fb05† | 6.8% [5.4, 8.5] (68/1000) fb05† |
| min/crps | 90 | 4.3% [3.2, 5.7] (43/1000) sub† | 5.9% [4.6, 7.5] (59/1000) sub† | 4.8% [3.6, 6.3] (48/1000) sub† | 5.0% [3.8, 6.5] (50/1000) fb05† | 6.5% [5.1, 8.2] (65/1000) fb05† |

### signal:k0.8 (1000 simulations)

Size of the improvement at 2 500 bars (ratio of means over paths):

| h | QLIKE ratio | R2 gain (log variance) | R2 of reference | pinball gain rv | pinball gain mdd | pinball gain min |
|---|---|---|---|---|---|---|
| 7 | 0.8940 | +0.0793 | 0.2372 | -3.35% | 2.36% | 1.87% |
| 28 | 0.9657 | +0.0309 | 0.1715 | 4.27% | 3.08% | 0.61% |
| 56 | 1.0045 | +0.0414 | 0.0871 | 1.34% | 1.13% | 0.80% |
| 90 | 0.9860 | +0.0106 | 0.0613 | -0.02% | 0.23% | 0.20% |

Detection rate of the most powerful test that is valid at that horizon and sample size under the reading `upper`; † valid for stationary features only; `no valid test` where none is. Every test is in `power.csv`.

| target/score | h | 365 bars | 700 bars | 1065 bars | 1500 bars | 2500 bars |
|---|---|---|---|---|---|---|
| rv/mse_log | 7 | no valid test | 49.7% [46.6, 52.8] (497/1000) fb05† | 58.4% [55.3, 61.4] (584/1000) fb05† | 68.3% [65.4, 71.1] (683/1000) fb05† | 81.6% [79.1, 83.9] (816/1000) fb05† |
| rv/mse_log | 28 | 8.3% [6.7, 10.2] (83/1000) bm4† | 13.2% [11.2, 15.4] (132/1000) fb05† | 17.2% [15.0, 19.7] (172/1000) fb05† | no valid test | 32.1% [29.3, 35.1] (321/1000) fb05† |
| rv/mse_log | 56 | 6.1% [4.8, 7.8] (61/1000) sub† | 11.3% [9.5, 13.4] (113/1000) bm4† | 16.0% [13.9, 18.4] (160/1000) fb05† | 16.6% [14.4, 19.0] (166/1000) bm4† | 26.7% [24.1, 29.5] (267/1000) fb05† |
| rv/mse_log | 90 | 4.6% [3.5, 6.1] (46/1000) sub† | 4.7% [3.6, 6.2] (47/1000) sub† | 7.6% [6.1, 9.4] (76/1000) sub† | 9.6% [7.9, 11.6] (96/1000) fb05† | 13.7% [11.7, 16.0] (137/1000) fb05† |
| rv/qlike | 7 | 22.8% [20.3, 25.5] (228/1000) pb_bm4† | 47.2% [44.1, 50.3] (472/1000) pb_fb02† | 59.6% [56.5, 62.6] (596/1000) pb_fb02† | 69.3% [66.4, 72.1] (693/1000) pb_fb02† | 83.2% [80.8, 85.4] (832/1000) pb_fb02† |
| rv/qlike | 28 | no valid test | 16.2% [14.0, 18.6] (162/1000) fb05† | 15.6% [13.5, 18.0] (156/1000) pb_fb02† | 21.8% [19.4, 24.5] (218/1000) pb_fb02† | 29.0% [26.3, 31.9] (290/1000) pb_fb02† |
| rv/qlike | 56 | no valid test | 4.3% [3.2, 5.7] (43/1000) pb_bm4† | 4.2% [3.1, 5.6] (42/1000) bm4† | 5.6% [4.3, 7.2] (56/1000) pb_fb02† | 7.8% [6.3, 9.6] (78/1000) fb05† |
| rv/qlike | 90 | 4.0% [3.0, 5.4] (40/1000) sub† | 4.4% [3.3, 5.9] (44/1000) sub† | 6.1% [4.8, 7.8] (61/1000) sub† | 9.0% [7.4, 10.9] (90/1000) pb_fb02† | 12.3% [10.4, 14.5] (123/1000) pb_fb02† |
| rv/pinball | 7 | 5.5% [4.2, 7.1] (55/1000) fb05† | 6.0% [4.7, 7.6] (60/1000) fb05† | 5.5% [4.2, 7.1] (55/1000) fb05† | 5.6% [4.3, 7.2] (56/1000) fb05† | 5.8% [4.5, 7.4] (58/1000) fb05† |
| rv/pinball | 28 | no valid test | 6.8% [5.4, 8.5] (68/1000) fb05† | 8.4% [6.8, 10.3] (84/1000) fb05 | 9.7% [8.0, 11.7] (97/1000) fb05 | 15.1% [13.0, 17.5] (151/1000) fb05 |
| rv/pinball | 56 | no valid test | 7.0% [5.6, 8.8] (70/1000) fb05† | 6.6% [5.2, 8.3] (66/1000) fb05† | 6.9% [5.5, 8.6] (69/1000) bm4 | 11.0% [9.2, 13.1] (110/1000) fb05† |
| rv/pinball | 90 | no valid test | 3.7% [2.7, 5.1] (37/1000) sub† | 4.3% [3.2, 5.7] (43/1000) fb05† | 6.1% [4.8, 7.8] (61/1000) fb05† | 5.4% [4.2, 7.0] (54/1000) fb05† |
| rv/brier | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/crps | 7 | no valid test | 12.6% [10.7, 14.8] (126/1000) fb05† | 12.1% [10.2, 14.3] (121/1000) fb05† | 12.2% [10.3, 14.4] (122/1000) fb05† | 12.9% [11.0, 15.1] (129/1000) fb05† |
| rv/crps | 28 | 9.9% [8.2, 11.9] (99/1000) bm4† | 17.3% [15.1, 19.8] (173/1000) fb05† | 20.2% [17.8, 22.8] (202/1000) fb05† | 26.4% [23.8, 29.2] (264/1000) fb05† | 37.0% [34.1, 40.0] (370/1000) fb05† |
| rv/crps | 56 | 7.2% [5.8, 9.0] (72/1000) sub† | 10.3% [8.6, 12.3] (103/1000) bm4† | 11.8% [9.9, 13.9] (118/1000) fb05† | 13.6% [11.6, 15.9] (136/1000) sub† | 20.6% [18.2, 23.2] (206/1000) fb05† |
| rv/crps | 90 | 4.2% [3.1, 5.6] (42/1000) sub† | 5.0% [3.8, 6.5] (50/1000) sub† | 6.2% [4.9, 7.9] (62/1000) sub† | 8.6% [7.0, 10.5] (86/1000) fb05† | 12.0% [10.1, 14.2] (120/1000) fb05† |
| mdd/pinball | 7 | 8.7% [7.1, 10.6] (87/1000) fb05† | 11.3% [9.5, 13.4] (113/1000) fb05† | 14.5% [12.5, 16.8] (145/1000) fb05† | 16.6% [14.4, 19.0] (166/1000) fb05 | 22.2% [19.7, 24.9] (222/1000) fb05 |
| mdd/pinball | 28 | 6.9% [5.5, 8.6] (69/1000) bm4† | 7.5% [6.0, 9.3] (75/1000) fb05† | 8.1% [6.6, 10.0] (81/1000) fb05† | 14.3% [12.3, 16.6] (143/1000) hln† | 14.2% [12.2, 16.5] (142/1000) fb05 |
| mdd/pinball | 56 | no valid test | 5.6% [4.3, 7.2] (56/1000) bm4† | 6.5% [5.1, 8.2] (65/1000) bm4† | 7.9% [6.4, 9.7] (79/1000) fb05† | 9.7% [8.0, 11.7] (97/1000) fb05† |
| mdd/pinball | 90 | no valid test | no valid test | no valid test | 5.9% [4.6, 7.5] (59/1000) bm4† | 5.6% [4.3, 7.2] (56/1000) fb05† |
| mdd/brier | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/crps | 7 | 15.1% [13.0, 17.5] (151/1000) fb05 | 19.6% [17.3, 22.2] (196/1000) fb05 | 21.2% [18.8, 23.8] (212/1000) fb05 | 24.9% [22.3, 27.7] (249/1000) fb05 | 31.2% [28.4, 34.1] (312/1000) fb05 |
| mdd/crps | 28 | 7.5% [6.0, 9.3] (75/1000) bm4† | 8.6% [7.0, 10.5] (86/1000) fb05† | 9.1% [7.5, 11.0] (91/1000) fb05† | 10.7% [8.9, 12.8] (107/1000) fb05† | 13.2% [11.2, 15.4] (132/1000) fb05† |
| mdd/crps | 56 | 4.2% [3.1, 5.6] (42/1000) sub† | 4.7% [3.6, 6.2] (47/1000) sub† | 5.1% [3.9, 6.6] (51/1000) sub† | 5.8% [4.5, 7.4] (58/1000) sub† | 5.2% [4.0, 6.8] (52/1000) sub† |
| mdd/crps | 90 | 4.4% [3.3, 5.9] (44/1000) sub | 5.1% [3.9, 6.6] (51/1000) sub | 7.0% [5.6, 8.8] (70/1000) sub† | 6.4% [5.0, 8.1] (64/1000) sub† | 7.3% [5.8, 9.1] (73/1000) sub† |
| min/pinball | 7 | 8.7% [7.1, 10.6] (87/1000) fb05† | 12.2% [10.3, 14.4] (122/1000) fb05† | 12.9% [11.0, 15.1] (129/1000) fb05† | 16.0% [13.9, 18.4] (160/1000) fb05† | 22.8% [20.3, 25.5] (228/1000) hln† |
| min/pinball | 28 | 7.2% [5.8, 9.0] (72/1000) bm4† | 6.7% [5.3, 8.4] (67/1000) fb05† | 6.5% [5.1, 8.2] (65/1000) fb05† | 8.2% [6.7, 10.1] (82/1000) hln† | 7.4% [5.9, 9.2] (74/1000) fb05† |
| min/pinball | 56 | no valid test | 6.4% [5.0, 8.1] (64/1000) bm4† | 7.2% [5.8, 9.0] (72/1000) bm4† | 8.6% [7.0, 10.5] (86/1000) fb05† | 10.0% [8.3, 12.0] (100/1000) fb05† |
| min/pinball | 90 | no valid test | no valid test | no valid test | 6.2% [4.9, 7.9] (62/1000) bm4† | 7.1% [5.7, 8.9] (71/1000) fb05† |
| min/brier | 7 | no valid test | no valid test | 26.1% [23.5, 28.9] (261/1000) fb05† | no valid test | 45.8% [42.7, 48.9] (458/1000) fb05† |
| min/brier | 28 | no valid test | no valid test | no valid test | no valid test | 17.6% [15.4, 20.1] (176/1000) hln† |
| min/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/log | 7 | no valid test | no valid test | 29.5% [26.8, 32.4] (295/1000) bm4 | no valid test | 52.1% [49.0, 55.2] (521/1000) fb05† |
| min/log | 28 | no valid test | no valid test | no valid test | no valid test | 22.9% [20.4, 25.6] (229/1000) hln† |
| min/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/crps | 7 | 10.7% [8.9, 12.8] (107/1000) bm4 | 14.1% [12.1, 16.4] (141/1000) fb05 | 16.3% [14.1, 18.7] (163/1000) fb05 | 18.2% [15.9, 20.7] (182/1000) fb05 | 24.5% [21.9, 27.3] (245/1000) fb05 |
| min/crps | 28 | 8.1% [6.6, 10.0] (81/1000) sub† | 7.8% [6.3, 9.6] (78/1000) bm4 | 8.2% [6.7, 10.1] (82/1000) fb05† | 10.0% [8.3, 12.0] (100/1000) fb05† | 12.4% [10.5, 14.6] (124/1000) hln† |
| min/crps | 56 | 4.3% [3.2, 5.7] (43/1000) sub† | 5.2% [4.0, 6.8] (52/1000) bm4† | 5.3% [4.1, 6.9] (53/1000) sub† | 6.0% [4.7, 7.6] (60/1000) sub† | 5.8% [4.5, 7.4] (58/1000) bm4† |
| min/crps | 90 | 4.0% [3.0, 5.4] (40/1000) sub† | 4.7% [3.6, 6.2] (47/1000) sub† | 4.1% [3.0, 5.5] (41/1000) sub† | 5.2% [4.0, 6.8] (52/1000) sub† | 6.3% [5.0, 8.0] (63/1000) bm4† |

### volstate:acc0.75 (1000 simulations)

Size of the improvement at 2 500 bars (ratio of means over paths):

| h | QLIKE ratio | R2 gain (log variance) | R2 of reference | pinball gain rv | pinball gain mdd | pinball gain min |
|---|---|---|---|---|---|---|
| 7 | 0.9750 | +0.0237 | 0.0340 | 1.18% | 0.73% | 0.51% |
| 28 | 0.9705 | +0.0288 | 0.0428 | 1.12% | 0.68% | 0.44% |
| 56 | 0.9760 | +0.0175 | 0.0347 | 0.53% | 0.36% | 0.24% |
| 90 | 0.9883 | +0.0115 | 0.0348 | 0.31% | 0.12% | 0.07% |

Detection rate of the most powerful test that is valid at that horizon and sample size under the reading `upper`; † valid for stationary features only; `no valid test` where none is. Every test is in `power.csv`.

| target/score | h | 365 bars | 700 bars | 1065 bars | 1500 bars | 2500 bars |
|---|---|---|---|---|---|---|
| rv/mse_log | 7 | no valid test | 40.5% [37.5, 43.6] (405/1000) fb05† | 52.2% [49.1, 55.3] (522/1000) fb05† | 60.2% [57.1, 63.2] (602/1000) fb05† | 74.0% [71.2, 76.6] (740/1000) fb05† |
| rv/mse_log | 28 | 18.6% [16.3, 21.1] (186/1000) bm4† | 28.8% [26.1, 31.7] (288/1000) fb05† | 35.3% [32.4, 38.3] (353/1000) fb05† | no valid test | 57.0% [53.9, 60.0] (570/1000) fb05† |
| rv/mse_log | 56 | 8.8% [7.2, 10.7] (88/1000) sub† | 18.0% [15.7, 20.5] (180/1000) bm4† | 22.7% [20.2, 25.4] (227/1000) fb05† | 21.7% [19.3, 24.4] (217/1000) bm4† | 35.9% [33.0, 38.9] (359/1000) fb05† |
| rv/mse_log | 90 | 5.4% [4.2, 7.0] (54/1000) sub† | 7.5% [6.0, 9.3] (75/1000) sub† | 12.9% [11.0, 15.1] (129/1000) bm4† | 16.6% [14.4, 19.0] (166/1000) fb05† | 24.5% [21.9, 27.3] (245/1000) fb05† |
| rv/qlike | 7 | 20.5% [18.1, 23.1] (205/1000) bm4† | 36.5% [33.6, 39.5] (365/1000) pb_fb02† | 45.7% [42.6, 48.8] (457/1000) pb_fb02† | 54.6% [51.5, 57.7] (546/1000) pb_fb02† | 68.2% [65.2, 71.0] (682/1000) pb_fb02† |
| rv/qlike | 28 | no valid test | 26.9% [24.2, 29.7] (269/1000) fb05† | 33.8% [30.9, 36.8] (338/1000) pb_fb02† | 41.2% [38.2, 44.3] (412/1000) pb_fb02† | 56.6% [53.5, 59.6] (566/1000) pb_fb02† |
| rv/qlike | 56 | no valid test | 17.7% [15.5, 20.2] (177/1000) bm4† | 20.5% [18.1, 23.1] (205/1000) bm4† | 29.3% [26.6, 32.2] (293/1000) pb_fb02† | 41.8% [38.8, 44.9] (418/1000) pb_fb02† |
| rv/qlike | 90 | 5.1% [3.9, 6.6] (51/1000) sub† | 7.3% [5.8, 9.1] (73/1000) sub† | 13.6% [11.6, 15.9] (136/1000) pb_bm4† | 21.7% [19.3, 24.4] (217/1000) pb_fb02† | 32.1% [29.3, 35.1] (321/1000) pb_fb02† |
| rv/pinball | 7 | 11.7% [9.9, 13.8] (117/1000) fb05† | 17.7% [15.5, 20.2] (177/1000) fb05† | 20.1% [17.7, 22.7] (201/1000) fb05† | 22.9% [20.4, 25.6] (229/1000) fb05† | 36.4% [33.5, 39.4] (364/1000) hln† |
| rv/pinball | 28 | no valid test | 11.7% [9.9, 13.8] (117/1000) fb05† | 13.0% [11.1, 15.2] (130/1000) fb05 | 13.2% [11.2, 15.4] (132/1000) fb05 | 18.9% [16.6, 21.4] (189/1000) fb05 |
| rv/pinball | 56 | no valid test | 8.1% [6.6, 10.0] (81/1000) bm4† | 9.7% [8.0, 11.7] (97/1000) fb05† | 7.5% [6.0, 9.3] (75/1000) bm4 | 10.5% [8.7, 12.6] (105/1000) fb05† |
| rv/pinball | 90 | no valid test | 4.2% [3.1, 5.6] (42/1000) sub† | 9.5% [7.8, 11.5] (95/1000) fb05† | 11.7% [9.9, 13.8] (117/1000) fb05† | 12.4% [10.5, 14.6] (124/1000) fb05† |
| rv/brier | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/crps | 7 | no valid test | 34.8% [31.9, 37.8] (348/1000) fb05† | 43.8% [40.8, 46.9] (438/1000) fb05† | 52.0% [48.9, 55.1] (520/1000) fb05† | 65.5% [62.5, 68.4] (655/1000) fb05† |
| rv/crps | 28 | 18.8% [16.5, 21.3] (188/1000) bm4† | 27.4% [24.7, 30.2] (274/1000) fb05† | 34.0% [31.1, 37.0] (340/1000) fb05† | 40.1% [37.1, 43.2] (401/1000) fb05† | 53.0% [49.9, 56.1] (530/1000) fb05† |
| rv/crps | 56 | 9.9% [8.2, 11.9] (99/1000) sub† | 17.3% [15.1, 19.8] (173/1000) bm4† | 22.4% [19.9, 25.1] (224/1000) fb05† | 12.2% [10.3, 14.4] (122/1000) sub† | 34.8% [31.9, 37.8] (348/1000) fb05† |
| rv/crps | 90 | 6.5% [5.1, 8.2] (65/1000) sub† | 7.4% [5.9, 9.2] (74/1000) sub† | 16.0% [13.9, 18.4] (160/1000) bm4† | 24.4% [21.8, 27.2] (244/1000) fb05† | 34.1% [31.2, 37.1] (341/1000) fb05† |
| mdd/pinball | 7 | 11.5% [9.7, 13.6] (115/1000) bm4† | 15.9% [13.8, 18.3] (159/1000) fb05† | 18.7% [16.4, 21.2] (187/1000) fb05† | 21.2% [18.8, 23.8] (212/1000) fb05 | 28.0% [25.3, 30.9] (280/1000) fb05 |
| mdd/pinball | 28 | 9.0% [7.4, 10.9] (90/1000) bm4† | 10.7% [8.9, 12.8] (107/1000) fb05† | 10.9% [9.1, 13.0] (109/1000) bm4† | 18.3% [16.0, 20.8] (183/1000) hln† | 17.3% [15.1, 19.8] (173/1000) fb05 |
| mdd/pinball | 56 | no valid test | 8.3% [6.7, 10.2] (83/1000) bm4† | 8.9% [7.3, 10.8] (89/1000) bm4† | 9.9% [8.2, 11.9] (99/1000) fb05† | 12.3% [10.4, 14.5] (123/1000) fb05† |
| mdd/pinball | 90 | no valid test | no valid test | no valid test | 7.0% [5.6, 8.8] (70/1000) bm4† | 10.0% [8.3, 12.0] (100/1000) fb05† |
| mdd/brier | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/crps | 7 | 13.4% [11.4, 15.7] (134/1000) fb05 | 17.7% [15.5, 20.2] (177/1000) fb05 | 22.9% [20.4, 25.6] (229/1000) fb05 | 27.9% [25.2, 30.8] (279/1000) fb05 | 34.8% [31.9, 37.8] (348/1000) fb05 |
| mdd/crps | 28 | 9.9% [8.2, 11.9] (99/1000) bm4† | 12.4% [10.5, 14.6] (124/1000) fb05† | 12.5% [10.6, 14.7] (125/1000) fb05† | 14.1% [12.1, 16.4] (141/1000) fb05† | 20.3% [17.9, 22.9] (203/1000) fb05† |
| mdd/crps | 56 | 6.3% [5.0, 8.0] (63/1000) sub† | 9.1% [7.5, 11.0] (91/1000) bm4† | 12.2% [10.3, 14.4] (122/1000) fb05† | 13.0% [11.1, 15.2] (130/1000) fb05† | 15.7% [13.6, 18.1] (157/1000) fb05† |
| mdd/crps | 90 | 7.0% [5.6, 8.8] (70/1000) sub | 6.7% [5.3, 8.4] (67/1000) sub | 6.6% [5.2, 8.3] (66/1000) bm4† | 8.8% [7.2, 10.7] (88/1000) fb05† | 11.5% [9.7, 13.6] (115/1000) fb05† |
| min/pinball | 7 | 9.6% [7.9, 11.6] (96/1000) fb05† | 13.6% [11.6, 15.9] (136/1000) fb05† | 15.2% [13.1, 17.6] (152/1000) fb05† | 17.9% [15.6, 20.4] (179/1000) fb05† | 29.0% [26.3, 31.9] (290/1000) hln† |
| min/pinball | 28 | 8.2% [6.7, 10.1] (82/1000) bm4† | 9.6% [7.9, 11.6] (96/1000) fb05† | 10.1% [8.4, 12.1] (101/1000) bm4† | 14.3% [12.3, 16.6] (143/1000) hln† | 14.8% [12.7, 17.1] (148/1000) fb05† |
| min/pinball | 56 | no valid test | 7.5% [6.0, 9.3] (75/1000) bm4† | 9.0% [7.4, 10.9] (90/1000) bm4† | 9.3% [7.7, 11.3] (93/1000) fb05† | 10.6% [8.8, 12.7] (106/1000) fb05† |
| min/pinball | 90 | no valid test | no valid test | no valid test | 7.3% [5.8, 9.1] (73/1000) bm4† | 8.8% [7.2, 10.7] (88/1000) fb05† |
| min/brier | 7 | no valid test | no valid test | 17.1% [14.9, 19.6] (171/1000) fb05† | no valid test | 26.2% [23.6, 29.0] (262/1000) fb05† |
| min/brier | 28 | no valid test | no valid test | no valid test | no valid test | 17.4% [15.2, 19.9] (174/1000) hln† |
| min/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/log | 7 | no valid test | no valid test | 17.0% [14.8, 19.5] (170/1000) bm4 | no valid test | 27.0% [24.3, 29.8] (270/1000) fb05† |
| min/log | 28 | no valid test | no valid test | no valid test | no valid test | 19.2% [16.9, 21.8] (192/1000) hln† |
| min/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/crps | 7 | 9.4% [7.7, 11.4] (94/1000) bm4 | 12.4% [10.5, 14.6] (124/1000) fb05 | 16.9% [14.7, 19.3] (169/1000) fb05 | 18.9% [16.6, 21.4] (189/1000) fb05 | 21.4% [19.0, 24.0] (214/1000) fb05 |
| min/crps | 28 | 7.9% [6.4, 9.7] (79/1000) bm4† | 8.2% [6.7, 10.1] (82/1000) bm4 | 11.2% [9.4, 13.3] (112/1000) bm4† | 12.2% [10.3, 14.4] (122/1000) bm4† | 17.3% [15.1, 19.8] (173/1000) hln† |
| min/crps | 56 | 5.8% [4.5, 7.4] (58/1000) sub† | 6.9% [5.5, 8.6] (69/1000) bm4† | 6.6% [5.2, 8.3] (66/1000) sub† | 10.0% [8.3, 12.0] (100/1000) bm4† | 11.7% [9.9, 13.8] (117/1000) bm4† |
| min/crps | 90 | 6.8% [5.4, 8.5] (68/1000) sub† | 6.4% [5.0, 8.1] (64/1000) sub† | 7.0% [5.6, 8.8] (70/1000) bm4† | 7.7% [6.2, 9.5] (77/1000) fb05† | 9.1% [7.5, 11.0] (91/1000) fb05† |

### volstate:acc1 (1000 simulations)

Size of the improvement at 2 500 bars (ratio of means over paths):

| h | QLIKE ratio | R2 gain (log variance) | R2 of reference | pinball gain rv | pinball gain mdd | pinball gain min |
|---|---|---|---|---|---|---|
| 7 | 0.9096 | +0.0927 | 0.0326 | 5.60% | 2.83% | 2.03% |
| 28 | 0.8612 | +0.1346 | 0.0406 | 4.33% | 2.65% | 1.85% |
| 56 | 0.9080 | +0.0857 | 0.0338 | 4.04% | 1.62% | 0.97% |
| 90 | 0.9539 | +0.0450 | 0.0315 | 1.38% | 0.54% | 0.42% |

Detection rate of the most powerful test that is valid at that horizon and sample size under the reading `upper`; † valid for stationary features only; `no valid test` where none is. Every test is in `power.csv`.

| target/score | h | 365 bars | 700 bars | 1065 bars | 1500 bars | 2500 bars |
|---|---|---|---|---|---|---|
| rv/mse_log | 7 | no valid test | 51.2% [48.1, 54.3] (512/1000) fb05† | 64.1% [61.1, 67.0] (641/1000) fb05† | 72.7% [69.9, 75.4] (727/1000) fb05† | 83.5% [81.1, 85.7] (835/1000) fb05† |
| rv/mse_log | 28 | 20.2% [17.8, 22.8] (202/1000) bm4† | 33.7% [30.8, 36.7] (337/1000) fb05† | 40.8% [37.8, 43.9] (408/1000) fb05† | no valid test | 64.3% [61.3, 67.2] (643/1000) fb05† |
| rv/mse_log | 56 | 12.2% [10.3, 14.4] (122/1000) sub† | 18.4% [16.1, 20.9] (184/1000) sub† | 24.5% [21.9, 27.3] (245/1000) fb05† | 26.2% [23.6, 29.0] (262/1000) bm4† | 39.1% [36.1, 42.2] (391/1000) fb05† |
| rv/mse_log | 90 | 8.0% [6.5, 9.8] (80/1000) sub† | 10.2% [8.5, 12.2] (102/1000) sub† | 13.0% [11.1, 15.2] (130/1000) bm4† | 19.1% [16.8, 21.7] (191/1000) fb05† | 23.0% [20.5, 25.7] (230/1000) fb05† |
| rv/qlike | 7 | 26.7% [24.1, 29.5] (267/1000) bm4† | 45.5% [42.4, 48.6] (455/1000) pb_fb02† | 55.7% [52.6, 58.8] (557/1000) pb_fb02† | 62.2% [59.2, 65.2] (622/1000) pb_fb02† | 73.9% [71.1, 76.5] (739/1000) pb_fb02† |
| rv/qlike | 28 | no valid test | 31.4% [28.6, 34.3] (314/1000) fb05† | 39.2% [36.2, 42.3] (392/1000) pb_fb02† | 50.5% [47.4, 53.6] (505/1000) pb_fb02† | 62.4% [59.4, 65.3] (624/1000) pb_fb02† |
| rv/qlike | 56 | no valid test | 17.2% [15.0, 19.7] (172/1000) bm4† | 20.4% [18.0, 23.0] (204/1000) bm4† | 34.7% [31.8, 37.7] (347/1000) pb_fb02† | 42.0% [39.0, 45.1] (420/1000) pb_fb02† |
| rv/qlike | 90 | 6.9% [5.5, 8.6] (69/1000) sub† | 10.1% [8.4, 12.1] (101/1000) sub† | 13.1% [11.1, 15.3] (131/1000) bm4† | 22.0% [19.5, 24.7] (220/1000) pb_fb02† | 31.7% [28.9, 34.6] (317/1000) pb_fb02† |
| rv/pinball | 7 | 18.6% [16.3, 21.1] (186/1000) fb05† | 25.2% [22.6, 28.0] (252/1000) fb05† | 30.4% [27.6, 33.3] (304/1000) fb05† | 37.2% [34.3, 40.2] (372/1000) fb05† | 55.3% [52.2, 58.4] (553/1000) hln† |
| rv/pinball | 28 | no valid test | 14.1% [12.1, 16.4] (141/1000) fb05† | 14.9% [12.8, 17.2] (149/1000) fb05 | 15.4% [13.3, 17.8] (154/1000) fb05 | 19.8% [17.4, 22.4] (198/1000) fb05 |
| rv/pinball | 56 | no valid test | 12.1% [10.2, 14.3] (121/1000) fb05† | 13.3% [11.3, 15.5] (133/1000) fb05† | 13.4% [11.4, 15.7] (134/1000) bm4 | 19.1% [16.8, 21.7] (191/1000) fb05† |
| rv/pinball | 90 | no valid test | 5.4% [4.2, 7.0] (54/1000) sub† | 8.7% [7.1, 10.6] (87/1000) fb05† | 10.8% [9.0, 12.9] (108/1000) fb05† | 12.2% [10.3, 14.4] (122/1000) fb05† |
| rv/brier | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| rv/crps | 7 | no valid test | 45.4% [42.3, 48.5] (454/1000) fb05† | 53.3% [50.2, 56.4] (533/1000) fb05† | 60.6% [57.5, 63.6] (606/1000) fb05† | 72.0% [69.1, 74.7] (720/1000) fb05† |
| rv/crps | 28 | 21.3% [18.9, 23.9] (213/1000) bm4† | 32.0% [29.2, 35.0] (320/1000) fb05† | 38.8% [35.8, 41.9] (388/1000) fb05† | 47.3% [44.2, 50.4] (473/1000) fb05† | 59.1% [56.0, 62.1] (591/1000) fb05† |
| rv/crps | 56 | 13.3% [11.3, 15.5] (133/1000) sub† | 19.2% [16.9, 21.8] (192/1000) bm4† | 24.3% [21.7, 27.1] (243/1000) fb05† | 26.2% [23.6, 29.0] (262/1000) sub† | 38.7% [35.7, 41.8] (387/1000) fb05† |
| rv/crps | 90 | 9.1% [7.5, 11.0] (91/1000) sub† | 11.4% [9.6, 13.5] (114/1000) sub† | 15.4% [13.3, 17.8] (154/1000) bm4† | 23.7% [21.2, 26.4] (237/1000) fb05† | 33.5% [30.6, 36.5] (335/1000) fb05† |
| mdd/pinball | 7 | 15.0% [12.9, 17.3] (150/1000) fb05† | 18.2% [15.9, 20.7] (182/1000) fb05† | 23.1% [20.6, 25.8] (231/1000) fb05† | 24.9% [22.3, 27.7] (249/1000) fb05 | 32.7% [29.9, 35.7] (327/1000) fb05 |
| mdd/pinball | 28 | 9.0% [7.4, 10.9] (90/1000) bm4† | 13.2% [11.2, 15.4] (132/1000) fb05† | 12.8% [10.9, 15.0] (128/1000) fb05† | 17.0% [14.8, 19.5] (170/1000) hln† | 17.1% [14.9, 19.6] (171/1000) fb05 |
| mdd/pinball | 56 | no valid test | 7.4% [5.9, 9.2] (74/1000) bm4† | 8.1% [6.6, 10.0] (81/1000) bm4† | 10.6% [8.8, 12.7] (106/1000) fb05† | 12.8% [10.9, 15.0] (128/1000) fb05† |
| mdd/pinball | 90 | no valid test | no valid test | no valid test | 5.2% [4.0, 6.8] (52/1000) bm4† | 9.0% [7.4, 10.9] (90/1000) fb05† |
| mdd/brier | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 7 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 28 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| mdd/crps | 7 | 18.6% [16.3, 21.1] (186/1000) fb05 | 21.0% [18.6, 23.6] (210/1000) fb05 | 26.0% [23.4, 28.8] (260/1000) fb05 | 32.2% [29.4, 35.2] (322/1000) fb05 | 41.2% [38.2, 44.3] (412/1000) fb05 |
| mdd/crps | 28 | 10.7% [8.9, 12.8] (107/1000) bm4† | 13.9% [11.9, 16.2] (139/1000) fb05† | 16.5% [14.3, 18.9] (165/1000) fb05† | 16.1% [14.0, 18.5] (161/1000) fb05† | 21.6% [19.2, 24.3] (216/1000) fb05† |
| mdd/crps | 56 | 6.5% [5.1, 8.2] (65/1000) sub† | 10.3% [8.6, 12.3] (103/1000) bm4† | 13.0% [11.1, 15.2] (130/1000) fb05† | 13.7% [11.7, 16.0] (137/1000) fb05† | 18.6% [16.3, 21.1] (186/1000) fb05† |
| mdd/crps | 90 | 6.1% [4.8, 7.8] (61/1000) sub | 6.4% [5.0, 8.1] (64/1000) sub | 8.7% [7.1, 10.6] (87/1000) sub† | 8.2% [6.7, 10.1] (82/1000) fb05† | 10.2% [8.5, 12.2] (102/1000) fb05† |
| min/pinball | 7 | 14.5% [12.5, 16.8] (145/1000) fb05† | 17.0% [14.8, 19.5] (170/1000) fb05† | 20.5% [18.1, 23.1] (205/1000) fb05† | 23.2% [20.7, 25.9] (232/1000) fb05† | 37.9% [34.9, 40.9] (379/1000) hln† |
| min/pinball | 28 | 9.9% [8.2, 11.9] (99/1000) bm4† | 12.9% [11.0, 15.1] (129/1000) fb05† | 12.0% [10.1, 14.2] (120/1000) fb05† | 15.1% [13.0, 17.5] (151/1000) hln† | 16.2% [14.0, 18.6] (162/1000) fb05† |
| min/pinball | 56 | no valid test | 7.6% [6.1, 9.4] (76/1000) bm4† | 8.6% [7.0, 10.5] (86/1000) bm4† | 8.3% [6.7, 10.2] (83/1000) fb05† | 11.3% [9.5, 13.4] (113/1000) fb05† |
| min/pinball | 90 | no valid test | no valid test | no valid test | 5.0% [3.8, 6.5] (50/1000) bm4† | 8.3% [6.7, 10.2] (83/1000) fb05† |
| min/brier | 7 | no valid test | no valid test | 22.7% [20.2, 25.4] (227/1000) fb05† | no valid test | 34.8% [31.9, 37.8] (348/1000) fb05† |
| min/brier | 28 | no valid test | no valid test | no valid test | no valid test | 19.2% [16.9, 21.8] (192/1000) hln† |
| min/brier | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/brier | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/log | 7 | no valid test | no valid test | 19.9% [17.5, 22.5] (199/1000) bm4 | no valid test | 34.6% [31.7, 37.6] (346/1000) fb05† |
| min/log | 28 | no valid test | no valid test | no valid test | no valid test | 21.2% [18.8, 23.8] (212/1000) hln† |
| min/log | 56 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/log | 90 | no valid test | no valid test | no valid test | no valid test | no valid test |
| min/crps | 7 | 11.1% [9.3, 13.2] (111/1000) bm4 | 15.7% [13.6, 18.1] (157/1000) fb05 | 18.4% [16.1, 20.9] (184/1000) fb05 | 22.0% [19.5, 24.7] (220/1000) fb05 | 29.6% [26.9, 32.5] (296/1000) fb05 |
| min/crps | 28 | 9.3% [7.7, 11.3] (93/1000) bm4† | 10.8% [9.0, 12.9] (108/1000) bm4 | 13.6% [11.6, 15.9] (136/1000) fb05† | 12.8% [10.9, 15.0] (128/1000) fb05† | 18.6% [16.3, 21.1] (186/1000) hln† |
| min/crps | 56 | 5.6% [4.3, 7.2] (56/1000) sub† | 8.8% [7.2, 10.7] (88/1000) bm4† | 8.7% [7.1, 10.6] (87/1000) sub† | 9.6% [7.9, 11.6] (96/1000) fb05† | 13.1% [11.1, 15.3] (131/1000) fb05† |
| min/crps | 90 | 6.4% [5.0, 8.1] (64/1000) sub† | 6.3% [5.0, 8.0] (63/1000) sub† | 7.1% [5.7, 8.9] (71/1000) sub† | 7.1% [5.7, 8.9] (71/1000) fb05† | 8.3% [6.7, 10.2] (83/1000) fb05† |

## T5. Confirmable within one, two and three years

`confirmable`: lower Wilson bound of the best valid detection rate >= 0.8; `not confirmable`: upper bound < 0.5; otherwise `marginal`. Columns: 365, 700 and 1 065 bars. † as in T4.

| cell | target/score | h | one year | two years | three years |
|---|---|---|---|---|---|
| signal:k0.2 | rv/mse_log | 7 | no valid test | not confirmable† | not confirmable† |
| signal:k0.2 | rv/mse_log | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | rv/mse_log | 56 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | rv/mse_log | 90 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | rv/qlike | 7 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | rv/qlike | 28 | no valid test | not confirmable† | not confirmable† |
| signal:k0.2 | rv/qlike | 56 | no valid test | not confirmable† | not confirmable† |
| signal:k0.2 | rv/qlike | 90 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | rv/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | rv/pinball | 28 | no valid test | not confirmable† | not confirmable |
| signal:k0.2 | rv/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| signal:k0.2 | rv/pinball | 90 | no valid test | not confirmable† | not confirmable† |
| signal:k0.2 | rv/brier | 7 | no valid test | no valid test | no valid test |
| signal:k0.2 | rv/brier | 28 | no valid test | no valid test | no valid test |
| signal:k0.2 | rv/brier | 56 | no valid test | no valid test | no valid test |
| signal:k0.2 | rv/brier | 90 | no valid test | no valid test | no valid test |
| signal:k0.2 | rv/log | 7 | no valid test | no valid test | no valid test |
| signal:k0.2 | rv/log | 28 | no valid test | no valid test | no valid test |
| signal:k0.2 | rv/log | 56 | no valid test | no valid test | no valid test |
| signal:k0.2 | rv/log | 90 | no valid test | no valid test | no valid test |
| signal:k0.2 | rv/crps | 7 | no valid test | not confirmable† | not confirmable† |
| signal:k0.2 | rv/crps | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | rv/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | rv/crps | 90 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | mdd/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | mdd/pinball | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | mdd/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| signal:k0.2 | mdd/pinball | 90 | no valid test | no valid test | no valid test |
| signal:k0.2 | mdd/brier | 7 | no valid test | no valid test | no valid test |
| signal:k0.2 | mdd/brier | 28 | no valid test | no valid test | no valid test |
| signal:k0.2 | mdd/brier | 56 | no valid test | no valid test | no valid test |
| signal:k0.2 | mdd/brier | 90 | no valid test | no valid test | no valid test |
| signal:k0.2 | mdd/log | 7 | no valid test | no valid test | no valid test |
| signal:k0.2 | mdd/log | 28 | no valid test | no valid test | no valid test |
| signal:k0.2 | mdd/log | 56 | no valid test | no valid test | no valid test |
| signal:k0.2 | mdd/log | 90 | no valid test | no valid test | no valid test |
| signal:k0.2 | mdd/crps | 7 | not confirmable | not confirmable | not confirmable |
| signal:k0.2 | mdd/crps | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | mdd/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | mdd/crps | 90 | not confirmable | not confirmable | not confirmable† |
| signal:k0.2 | min/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | min/pinball | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | min/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| signal:k0.2 | min/pinball | 90 | no valid test | no valid test | no valid test |
| signal:k0.2 | min/brier | 7 | no valid test | no valid test | not confirmable† |
| signal:k0.2 | min/brier | 28 | no valid test | no valid test | no valid test |
| signal:k0.2 | min/brier | 56 | no valid test | no valid test | no valid test |
| signal:k0.2 | min/brier | 90 | no valid test | no valid test | no valid test |
| signal:k0.2 | min/log | 7 | no valid test | no valid test | not confirmable |
| signal:k0.2 | min/log | 28 | no valid test | no valid test | no valid test |
| signal:k0.2 | min/log | 56 | no valid test | no valid test | no valid test |
| signal:k0.2 | min/log | 90 | no valid test | no valid test | no valid test |
| signal:k0.2 | min/crps | 7 | not confirmable | not confirmable | not confirmable |
| signal:k0.2 | min/crps | 28 | not confirmable† | not confirmable | not confirmable† |
| signal:k0.2 | min/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.2 | min/crps | 90 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | rv/mse_log | 7 | no valid test | not confirmable† | not confirmable† |
| signal:k0.4 | rv/mse_log | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | rv/mse_log | 56 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | rv/mse_log | 90 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | rv/qlike | 7 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | rv/qlike | 28 | no valid test | not confirmable† | not confirmable† |
| signal:k0.4 | rv/qlike | 56 | no valid test | not confirmable† | not confirmable† |
| signal:k0.4 | rv/qlike | 90 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | rv/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | rv/pinball | 28 | no valid test | not confirmable† | not confirmable |
| signal:k0.4 | rv/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| signal:k0.4 | rv/pinball | 90 | no valid test | not confirmable† | not confirmable† |
| signal:k0.4 | rv/brier | 7 | no valid test | no valid test | no valid test |
| signal:k0.4 | rv/brier | 28 | no valid test | no valid test | no valid test |
| signal:k0.4 | rv/brier | 56 | no valid test | no valid test | no valid test |
| signal:k0.4 | rv/brier | 90 | no valid test | no valid test | no valid test |
| signal:k0.4 | rv/log | 7 | no valid test | no valid test | no valid test |
| signal:k0.4 | rv/log | 28 | no valid test | no valid test | no valid test |
| signal:k0.4 | rv/log | 56 | no valid test | no valid test | no valid test |
| signal:k0.4 | rv/log | 90 | no valid test | no valid test | no valid test |
| signal:k0.4 | rv/crps | 7 | no valid test | not confirmable† | not confirmable† |
| signal:k0.4 | rv/crps | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | rv/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | rv/crps | 90 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | mdd/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | mdd/pinball | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | mdd/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| signal:k0.4 | mdd/pinball | 90 | no valid test | no valid test | no valid test |
| signal:k0.4 | mdd/brier | 7 | no valid test | no valid test | no valid test |
| signal:k0.4 | mdd/brier | 28 | no valid test | no valid test | no valid test |
| signal:k0.4 | mdd/brier | 56 | no valid test | no valid test | no valid test |
| signal:k0.4 | mdd/brier | 90 | no valid test | no valid test | no valid test |
| signal:k0.4 | mdd/log | 7 | no valid test | no valid test | no valid test |
| signal:k0.4 | mdd/log | 28 | no valid test | no valid test | no valid test |
| signal:k0.4 | mdd/log | 56 | no valid test | no valid test | no valid test |
| signal:k0.4 | mdd/log | 90 | no valid test | no valid test | no valid test |
| signal:k0.4 | mdd/crps | 7 | not confirmable | not confirmable | not confirmable |
| signal:k0.4 | mdd/crps | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | mdd/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | mdd/crps | 90 | not confirmable | not confirmable | not confirmable† |
| signal:k0.4 | min/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | min/pinball | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | min/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| signal:k0.4 | min/pinball | 90 | no valid test | no valid test | no valid test |
| signal:k0.4 | min/brier | 7 | no valid test | no valid test | not confirmable† |
| signal:k0.4 | min/brier | 28 | no valid test | no valid test | no valid test |
| signal:k0.4 | min/brier | 56 | no valid test | no valid test | no valid test |
| signal:k0.4 | min/brier | 90 | no valid test | no valid test | no valid test |
| signal:k0.4 | min/log | 7 | no valid test | no valid test | not confirmable |
| signal:k0.4 | min/log | 28 | no valid test | no valid test | no valid test |
| signal:k0.4 | min/log | 56 | no valid test | no valid test | no valid test |
| signal:k0.4 | min/log | 90 | no valid test | no valid test | no valid test |
| signal:k0.4 | min/crps | 7 | not confirmable | not confirmable | not confirmable |
| signal:k0.4 | min/crps | 28 | not confirmable† | not confirmable | not confirmable† |
| signal:k0.4 | min/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.4 | min/crps | 90 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | rv/mse_log | 7 | no valid test | marginal† | marginal† |
| signal:k0.8 | rv/mse_log | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | rv/mse_log | 56 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | rv/mse_log | 90 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | rv/qlike | 7 | not confirmable† | marginal† | marginal† |
| signal:k0.8 | rv/qlike | 28 | no valid test | not confirmable† | not confirmable† |
| signal:k0.8 | rv/qlike | 56 | no valid test | not confirmable† | not confirmable† |
| signal:k0.8 | rv/qlike | 90 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | rv/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | rv/pinball | 28 | no valid test | not confirmable† | not confirmable |
| signal:k0.8 | rv/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| signal:k0.8 | rv/pinball | 90 | no valid test | not confirmable† | not confirmable† |
| signal:k0.8 | rv/brier | 7 | no valid test | no valid test | no valid test |
| signal:k0.8 | rv/brier | 28 | no valid test | no valid test | no valid test |
| signal:k0.8 | rv/brier | 56 | no valid test | no valid test | no valid test |
| signal:k0.8 | rv/brier | 90 | no valid test | no valid test | no valid test |
| signal:k0.8 | rv/log | 7 | no valid test | no valid test | no valid test |
| signal:k0.8 | rv/log | 28 | no valid test | no valid test | no valid test |
| signal:k0.8 | rv/log | 56 | no valid test | no valid test | no valid test |
| signal:k0.8 | rv/log | 90 | no valid test | no valid test | no valid test |
| signal:k0.8 | rv/crps | 7 | no valid test | not confirmable† | not confirmable† |
| signal:k0.8 | rv/crps | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | rv/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | rv/crps | 90 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | mdd/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | mdd/pinball | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | mdd/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| signal:k0.8 | mdd/pinball | 90 | no valid test | no valid test | no valid test |
| signal:k0.8 | mdd/brier | 7 | no valid test | no valid test | no valid test |
| signal:k0.8 | mdd/brier | 28 | no valid test | no valid test | no valid test |
| signal:k0.8 | mdd/brier | 56 | no valid test | no valid test | no valid test |
| signal:k0.8 | mdd/brier | 90 | no valid test | no valid test | no valid test |
| signal:k0.8 | mdd/log | 7 | no valid test | no valid test | no valid test |
| signal:k0.8 | mdd/log | 28 | no valid test | no valid test | no valid test |
| signal:k0.8 | mdd/log | 56 | no valid test | no valid test | no valid test |
| signal:k0.8 | mdd/log | 90 | no valid test | no valid test | no valid test |
| signal:k0.8 | mdd/crps | 7 | not confirmable | not confirmable | not confirmable |
| signal:k0.8 | mdd/crps | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | mdd/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | mdd/crps | 90 | not confirmable | not confirmable | not confirmable† |
| signal:k0.8 | min/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | min/pinball | 28 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | min/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| signal:k0.8 | min/pinball | 90 | no valid test | no valid test | no valid test |
| signal:k0.8 | min/brier | 7 | no valid test | no valid test | not confirmable† |
| signal:k0.8 | min/brier | 28 | no valid test | no valid test | no valid test |
| signal:k0.8 | min/brier | 56 | no valid test | no valid test | no valid test |
| signal:k0.8 | min/brier | 90 | no valid test | no valid test | no valid test |
| signal:k0.8 | min/log | 7 | no valid test | no valid test | not confirmable |
| signal:k0.8 | min/log | 28 | no valid test | no valid test | no valid test |
| signal:k0.8 | min/log | 56 | no valid test | no valid test | no valid test |
| signal:k0.8 | min/log | 90 | no valid test | no valid test | no valid test |
| signal:k0.8 | min/crps | 7 | not confirmable | not confirmable | not confirmable |
| signal:k0.8 | min/crps | 28 | not confirmable† | not confirmable | not confirmable† |
| signal:k0.8 | min/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| signal:k0.8 | min/crps | 90 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/mse_log | 7 | no valid test | not confirmable† | marginal† |
| volstate:acc0.75 | rv/mse_log | 28 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/mse_log | 56 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/mse_log | 90 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/qlike | 7 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/qlike | 28 | no valid test | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/qlike | 56 | no valid test | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/qlike | 90 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/pinball | 28 | no valid test | not confirmable† | not confirmable |
| volstate:acc0.75 | rv/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/pinball | 90 | no valid test | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/brier | 7 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | rv/brier | 28 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | rv/brier | 56 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | rv/brier | 90 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | rv/log | 7 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | rv/log | 28 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | rv/log | 56 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | rv/log | 90 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | rv/crps | 7 | no valid test | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/crps | 28 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | rv/crps | 90 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | mdd/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | mdd/pinball | 28 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | mdd/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| volstate:acc0.75 | mdd/pinball | 90 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | mdd/brier | 7 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | mdd/brier | 28 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | mdd/brier | 56 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | mdd/brier | 90 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | mdd/log | 7 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | mdd/log | 28 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | mdd/log | 56 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | mdd/log | 90 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | mdd/crps | 7 | not confirmable | not confirmable | not confirmable |
| volstate:acc0.75 | mdd/crps | 28 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | mdd/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | mdd/crps | 90 | not confirmable | not confirmable | not confirmable† |
| volstate:acc0.75 | min/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | min/pinball | 28 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | min/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| volstate:acc0.75 | min/pinball | 90 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | min/brier | 7 | no valid test | no valid test | not confirmable† |
| volstate:acc0.75 | min/brier | 28 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | min/brier | 56 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | min/brier | 90 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | min/log | 7 | no valid test | no valid test | not confirmable |
| volstate:acc0.75 | min/log | 28 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | min/log | 56 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | min/log | 90 | no valid test | no valid test | no valid test |
| volstate:acc0.75 | min/crps | 7 | not confirmable | not confirmable | not confirmable |
| volstate:acc0.75 | min/crps | 28 | not confirmable† | not confirmable | not confirmable† |
| volstate:acc0.75 | min/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc0.75 | min/crps | 90 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | rv/mse_log | 7 | no valid test | marginal† | marginal† |
| volstate:acc1 | rv/mse_log | 28 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | rv/mse_log | 56 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | rv/mse_log | 90 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | rv/qlike | 7 | not confirmable† | not confirmable† | marginal† |
| volstate:acc1 | rv/qlike | 28 | no valid test | not confirmable† | not confirmable† |
| volstate:acc1 | rv/qlike | 56 | no valid test | not confirmable† | not confirmable† |
| volstate:acc1 | rv/qlike | 90 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | rv/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | rv/pinball | 28 | no valid test | not confirmable† | not confirmable |
| volstate:acc1 | rv/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| volstate:acc1 | rv/pinball | 90 | no valid test | not confirmable† | not confirmable† |
| volstate:acc1 | rv/brier | 7 | no valid test | no valid test | no valid test |
| volstate:acc1 | rv/brier | 28 | no valid test | no valid test | no valid test |
| volstate:acc1 | rv/brier | 56 | no valid test | no valid test | no valid test |
| volstate:acc1 | rv/brier | 90 | no valid test | no valid test | no valid test |
| volstate:acc1 | rv/log | 7 | no valid test | no valid test | no valid test |
| volstate:acc1 | rv/log | 28 | no valid test | no valid test | no valid test |
| volstate:acc1 | rv/log | 56 | no valid test | no valid test | no valid test |
| volstate:acc1 | rv/log | 90 | no valid test | no valid test | no valid test |
| volstate:acc1 | rv/crps | 7 | no valid test | not confirmable† | marginal† |
| volstate:acc1 | rv/crps | 28 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | rv/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | rv/crps | 90 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | mdd/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | mdd/pinball | 28 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | mdd/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| volstate:acc1 | mdd/pinball | 90 | no valid test | no valid test | no valid test |
| volstate:acc1 | mdd/brier | 7 | no valid test | no valid test | no valid test |
| volstate:acc1 | mdd/brier | 28 | no valid test | no valid test | no valid test |
| volstate:acc1 | mdd/brier | 56 | no valid test | no valid test | no valid test |
| volstate:acc1 | mdd/brier | 90 | no valid test | no valid test | no valid test |
| volstate:acc1 | mdd/log | 7 | no valid test | no valid test | no valid test |
| volstate:acc1 | mdd/log | 28 | no valid test | no valid test | no valid test |
| volstate:acc1 | mdd/log | 56 | no valid test | no valid test | no valid test |
| volstate:acc1 | mdd/log | 90 | no valid test | no valid test | no valid test |
| volstate:acc1 | mdd/crps | 7 | not confirmable | not confirmable | not confirmable |
| volstate:acc1 | mdd/crps | 28 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | mdd/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | mdd/crps | 90 | not confirmable | not confirmable | not confirmable† |
| volstate:acc1 | min/pinball | 7 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | min/pinball | 28 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | min/pinball | 56 | no valid test | not confirmable† | not confirmable† |
| volstate:acc1 | min/pinball | 90 | no valid test | no valid test | no valid test |
| volstate:acc1 | min/brier | 7 | no valid test | no valid test | not confirmable† |
| volstate:acc1 | min/brier | 28 | no valid test | no valid test | no valid test |
| volstate:acc1 | min/brier | 56 | no valid test | no valid test | no valid test |
| volstate:acc1 | min/brier | 90 | no valid test | no valid test | no valid test |
| volstate:acc1 | min/log | 7 | no valid test | no valid test | not confirmable |
| volstate:acc1 | min/log | 28 | no valid test | no valid test | no valid test |
| volstate:acc1 | min/log | 56 | no valid test | no valid test | no valid test |
| volstate:acc1 | min/log | 90 | no valid test | no valid test | no valid test |
| volstate:acc1 | min/crps | 7 | not confirmable | not confirmable | not confirmable |
| volstate:acc1 | min/crps | 28 | not confirmable† | not confirmable | not confirmable† |
| volstate:acc1 | min/crps | 56 | not confirmable† | not confirmable† | not confirmable† |
| volstate:acc1 | min/crps | 90 | not confirmable† | not confirmable† | not confirmable† |

## T6. CONF-01A result 9, measured again

One-sided 5% Welch test on non-overlapping windows that the window is riskier after a high-volatility signal (at least 12 windows, else refused). `ratio1` is the null.

### ratio1.5:acc0.75 (2000 simulations)

| statistic | h | 365 bars | 700 bars | 1065 bars | 1500 bars | 2500 bars |
|---|---|---|---|---|---|---|
| log_variance | 7 | 38.5% [36.3, 40.6] (769/2000) | 64.6% [62.5, 66.7] (1292/2000) | 81.2% [79.4, 82.9] (1624/2000) | 92.3% [91.1, 93.4] (1847/2000) | 98.5% [97.8, 98.9] (1969/2000) |
| log_variance | 28 | 17.2% [15.6, 19.0] (329/1910) | 26.1% [24.2, 28.0] (521/2000) | 40.0% [37.8, 42.1] (799/2000) | 52.6% [50.5, 54.8] (1053/2000) | 73.4% [71.4, 75.2] (1467/2000) |
| log_variance | 56 | refused (2000/2000) | 13.9% [12.4, 15.5] (266/1913) | 19.9% [18.2, 21.7] (398/1999) | 25.4% [23.5, 27.4] (508/2000) | 36.6% [34.6, 38.8] (733/2000) |
| log_variance | 90 | refused (2000/2000) | refused (2000/2000) | refused (2000/2000) | 13.8% [12.3, 15.4] (275/1994) | 19.5% [17.8, 21.3] (390/2000) |
| decline_event | 7 | 11.6% [10.3, 13.1] (229/1974) | 17.4% [15.8, 19.1] (347/1999) | 23.0% [21.2, 24.9] (460/2000) | 28.1% [26.2, 30.2] (563/2000) | 40.8% [38.7, 43.0] (817/2000) |
| decline_event | 28 | 1.4% [0.9, 2.2] (19/1321) | 5.0% [4.1, 6.1] (91/1828) | 8.9% [7.7, 10.3] (176/1971) | 11.3% [10.0, 12.8] (226/1997) | 13.5% [12.1, 15.1] (270/2000) |
| decline_event | 56 | refused (2000/2000) | 1.8% [1.2, 2.7] (24/1326) | 2.9% [2.3, 3.8] (52/1766) | 6.4% [5.4, 7.6] (123/1911) | 8.4% [7.3, 9.7] (167/1988) |
| decline_event | 90 | refused (2000/2000) | refused (2000/2000) | refused (2000/2000) | 2.4% [1.7, 3.2] (39/1655) | 5.8% [4.9, 7.0] (114/1951) |

### ratio1.5:acc1 (2000 simulations)

| statistic | h | 365 bars | 700 bars | 1065 bars | 1500 bars | 2500 bars |
|---|---|---|---|---|---|---|
| log_variance | 7 | 89.9% [88.5, 91.1] (1775/1975) | 99.2% [98.7, 99.5] (1983/1999) | 100.0% [99.8, 100.0] (2000/2000) | 100.0% [99.8, 100.0] (2000/2000) | 100.0% [99.8, 100.0] (2000/2000) |
| log_variance | 28 | 45.7% [43.4, 48.1] (803/1756) | 74.0% [72.0, 75.9] (1473/1990) | 90.6% [89.2, 91.8] (1812/2000) | 97.4% [96.6, 98.0] (1948/2000) | 100.0% [99.7, 100.0] (1999/2000) |
| log_variance | 56 | refused (2000/2000) | 35.2% [33.0, 37.4] (651/1851) | 49.9% [47.7, 52.1] (992/1987) | 65.4% [63.3, 67.5] (1308/2000) | 86.1% [84.5, 87.5] (1721/2000) |
| log_variance | 90 | refused (2000/2000) | refused (2000/2000) | refused (2000/2000) | 31.0% [29.0, 33.1] (616/1985) | 51.5% [49.4, 53.7] (1031/2000) |
| decline_event | 7 | 22.9% [21.1, 24.9] (429/1871) | 40.6% [38.5, 42.8] (807/1988) | 55.6% [53.4, 57.8] (1112/2000) | 69.7% [67.6, 71.6] (1393/2000) | 87.7% [86.2, 89.1] (1754/2000) |
| decline_event | 28 | 3.2% [2.3, 4.3] (37/1166) | 8.0% [6.9, 9.4] (144/1793) | 15.3% [13.7, 16.9] (298/1953) | 21.5% [19.8, 23.4] (428/1989) | 31.4% [29.5, 33.5] (629/2000) |
| decline_event | 56 | refused (2000/2000) | 2.0% [1.3, 2.9] (25/1264) | 3.4% [2.6, 4.3] (59/1758) | 8.8% [7.6, 10.1] (168/1916) | 13.3% [11.9, 14.9] (264/1984) |
| decline_event | 90 | refused (2000/2000) | refused (2000/2000) | refused (2000/2000) | 3.6% [2.8, 4.6] (61/1680) | 7.8% [6.7, 9.0] (151/1944) |

### ratio1:acc1 (2000 simulations)

| statistic | h | 365 bars | 700 bars | 1065 bars | 1500 bars | 2500 bars |
|---|---|---|---|---|---|---|
| log_variance | 7 | 5.3% [4.4, 6.4] (105/1985) | 4.2% [3.5, 5.2] (85/2000) | 5.1% [4.3, 6.2] (103/2000) | 5.5% [4.6, 6.6] (110/2000) | 5.2% [4.3, 6.3] (104/2000) |
| log_variance | 28 | 4.8% [3.9, 5.9] (85/1763) | 5.2% [4.3, 6.2] (103/1988) | 5.5% [4.5, 6.5] (109/2000) | 4.6% [3.8, 5.6] (92/2000) | 5.7% [4.7, 6.7] (113/2000) |
| log_variance | 56 | refused (2000/2000) | 5.2% [4.3, 6.3] (97/1852) | 4.9% [4.0, 5.9] (97/1993) | 5.1% [4.2, 6.2] (102/2000) | 5.0% [4.1, 6.0] (100/2000) |
| log_variance | 90 | refused (2000/2000) | refused (2000/2000) | refused (2000/2000) | 5.0% [4.2, 6.1] (100/1989) | 4.5% [3.6, 5.4] (89/2000) |
| decline_event | 7 | 4.5% [3.7, 5.5] (86/1906) | 5.1% [4.2, 6.1] (101/1996) | 4.8% [3.9, 5.8] (96/1999) | 4.5% [3.7, 5.5] (90/2000) | 5.5% [4.6, 6.6] (111/2000) |
| decline_event | 28 | 1.3% [0.8, 2.1] (16/1219) | 2.8% [2.2, 3.7] (51/1798) | 3.5% [2.7, 4.4] (68/1963) | 4.7% [3.8, 5.7] (93/1994) | 5.0% [4.1, 6.0] (100/2000) |
| decline_event | 56 | refused (2000/2000) | 2.3% [1.6, 3.3] (29/1274) | 2.0% [1.4, 2.8] (35/1745) | 4.2% [3.4, 5.2] (80/1900) | 5.4% [4.5, 6.4] (107/1994) |
| decline_event | 90 | refused (2000/2000) | refused (2000/2000) | refused (2000/2000) | 2.0% [1.4, 2.8] (33/1638) | 4.2% [3.4, 5.2] (82/1930) |

## T7. Tuning: candidate tests on tuning seeds

Suite `tune` (code `cbe1ae192ad8`): entries (null cell x target/score x horizon x bars) that pass the rule of reading `upper`, with completeness at 90% of paths. Chosen for the report: hln, sub, nw3, fb05, bm4; per bar: iid, fb02, bm4.

| test | passing entries | entries | share | reported |
|---|---|---|---|---|
| hln | 5781 | 16800 | 0.3441 | yes |
| sub | 8596 | 16800 | 0.5117 | yes |
| nw1 | 3195 | 16800 | 0.1902 | no |
| nw3 | 3585 | 16800 | 0.2134 | yes |
| fb02 | 10449 | 16800 | 0.6220 | no |
| fb05 | 10896 | 16800 | 0.6486 | yes |
| fb10 | 10181 | 16800 | 0.6060 | no |
| bm12h1 | 7604 | 16800 | 0.4526 | no |
| bm12 | 7746 | 16800 | 0.4611 | no |
| bm8 | 8590 | 16800 | 0.5113 | no |
| bm4 | 10389 | 16800 | 0.6184 | yes |
| pb_iid | 227 | 1200 | 0.1892 | yes |
| pb_fb02 | 809 | 1200 | 0.6742 | yes |
| pb_fb05 | 815 | 1200 | 0.6792 | no |
| pb_fb10 | 742 | 1200 | 0.6183 | no |
| pb_bm12 | 666 | 1200 | 0.5550 | no |
| pb_bm8 | 708 | 1200 | 0.5900 | no |
| pb_bm4 | 800 | 1200 | 0.6667 | yes |

## T8. Analytical constants

Constant Gaussian volatility. `E log` and `sd log`: mean and standard deviation of log(RV / E[RV]); `P(MIN > 0)`: a symmetric walk never closes below entry; MIN and MDD in units of the h-bar standard deviation (fixed simulated table, 100 000 walks); `windows`: independent h-bar windows, (bars - h) / h.

| h | E log | sd log | P(MIN > 0) | MIN 10% | MIN median | MDD median | MDD 90% | RV 90% / mean | windows at 365 | windows at 700 | windows at 1065 | windows at 1500 | windows at 2500 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 7 | -0.1496 | 0.5748 | 0.2095 | -1.457 | -0.465 | 0.750 | 1.592 | 1.717 | 51.1 | 99.0 | 151.1 | 213.3 | 356.1 |
| 28 | -0.0361 | 0.2721 | 0.1061 | -1.545 | -0.568 | 0.938 | 1.754 | 1.354 | 12.0 | 24.0 | 37.0 | 52.6 | 88.3 |
| 56 | -0.0180 | 0.1907 | 0.0752 | -1.571 | -0.601 | 0.998 | 1.814 | 1.249 | 5.5 | 11.5 | 18.0 | 25.8 | 43.6 |
| 90 | -0.0112 | 0.1499 | 0.0594 | -1.587 | -0.618 | 1.028 | 1.844 | 1.195 | 3.1 | 6.8 | 10.8 | 15.7 | 26.8 |

## T9. Run record

Runtime 5200 s in 1 session(s), 2 workers, 910/910 tasks. GARCH fits that fell back to the previous parameters: 289 (breaks: 181, const: 86, leverage: 3, regime: 12, signal:k0.2: 2, volstate:acc0.75: 2, volstate:acc1: 3).

| cell | simulations | first seed | last seed |
|---|---|---|---|
| breaks | 2100 | 50300000 | 50302099 |
| conf9/ratio1.5:acc0.75 | 2000 | 52200000 | 52201999 |
| conf9/ratio1.5:acc1 | 2000 | 52100000 | 52101999 |
| conf9/ratio1:acc1 | 2000 | 52000000 | 52001999 |
| const | 2100 | 50000000 | 50002099 |
| decline | 2100 | 50500000 | 50502099 |
| garch_t | 2100 | 50100000 | 50102099 |
| leverage | 2100 | 50400000 | 50402099 |
| regime | 2100 | 50200000 | 50202099 |
| signal:k0.2 | 1000 | 50600000 | 50600999 |
| signal:k0.4 | 1000 | 50700000 | 50700999 |
| signal:k0.8 | 1000 | 50800000 | 50800999 |
| volstate:acc0.75 | 1000 | 51000000 | 51000999 |
| volstate:acc1 | 1000 | 50900000 | 50900999 |

