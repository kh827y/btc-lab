# Benchmark: what the lab's statistics do when the truth is known

This file reports measurements, not targets. Every number comes from
`docs/lab/benchmark_dev.json`, `docs/lab/adaptive_dev.json` and `docs/lab/centring_dev.json`,
produced on 28 November 2026
with Python 3.12.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0 and arch 9.0.0 (compute
fingerprint `113ad4f591ea46b1…`, development seeds 1000 upward). Rates are followed by 95%
Wilson intervals for the Monte Carlo error.

```
python -m lab benchmark --sims 500 --null-sims 2000 --workers 2 --out docs/lab/benchmark_dev.json
python -m lab adaptive --sims 2000 --out docs/lab/adaptive_dev.json
python -m lab centring --skip 2000 --sims 12000 --workers 2 --out docs/lab/centring_dev.json
python -m lab tables docs/lab/benchmark_dev.json docs/lab/adaptive_dev.json docs/lab/centring_dev.json
```

The first command took about 90 minutes on two cores (it was run one world kind at a time and
merged; seeds and results are the same as for a single run). The last prints the tables in §2.

Provenance of `centring_dev.json`: its 12 000 p-values were computed by a diagnostic script
before the `centring` command existed. The command is the same computation. It reproduced the
saved p-values exactly on the 200 worlds that were re-run (seeds 3000–3099 and 7000–7099), and
the report carries a hash of all the p-values so that a full rerun can be compared with it.

## 1. Design

**Worlds** (`lab/worlds.py`). 3 200 daily bars with 3% daily volatility, a drift of 0.05% a
day, six features with autoregressive persistence 0.5–0.98 (one tied to volatility) and an
observable two-state regime. Unless stated, returns have GARCH(1,1) volatility and Student-t
(5) shocks.

- Null worlds, in which nothing predicts returns from the features: `null_iid` (Gaussian,
  constant volatility), `null_garch`, `null_ar` (returns autocorrelated at 0.1),
  `null_persistent` (all features at persistence 0.995), `null_feedback` (feature shocks
  correlated ±0.8 with the same day's return shock), `null_drift` (the expected return
  switches with the regime between +0.35% and −0.25% a day, mean regime length 100 bars; no
  feature is related to the regime). In the first five, returns are unpredictable given the
  past, which is the null the lab's inference assumes. `null_drift` breaks that assumption on
  purpose and is kept out of the pooled column. It was run on its own
  (`--kinds null_drift --null-sims 2000`) and merged into `benchmark_dev.json`.
- Planted worlds, in which one mechanism shifts the conditional mean of returns: `linear`,
  `threshold`, `ushape`, `interaction`, `regime` (effect in one regime only), `delayed` (ten
  bars late), `break` (effect disappears at mid-sample, before the reserve), `missing` (linear
  effect, 10% of feature values missing in blocks, a few defective spikes). `beta` is the daily
  signal-to-noise ratio: 0.06 and 0.12 correspond to a daily R² of 0.36% and 1.44%. [J] Both
  are large by the standards of published return predictability.

**Search.** The fixed 102-configuration family of `lab.search.grid`: for each of six features
and two horizons (7 and 28 bars) a level rule on two windows, a tail rule, a U-shape rule, a
ten-bar-delayed rule and a regime-conditional rule, plus all pairwise sign interactions. It
runs on the first 2 500 bars; the last 700 are the reserve.

**Procedures.** Each maps the family's results to a set of promoted configurations at a
nominal 5%. `sign_flip` is the lab's rule (joint sign changes of batch means of the per-bar
series, max-statistic); `sign_flip_at_0.10` is the same at the policy's promotion threshold.
The rest are comparators: unadjusted t-tests (`naive_iid`, `naive_hac`), Holm and
Benjamini–Yekutieli on Newey–West p-values, the stationary-bootstrap max-T (studentised
Reality Check), a circular-shift surrogate test, the sign-flip test on overlapping
per-decision series, a per-bar sign-change test, and Holm on batch-means t-tests.

## 2. Tables

**Table 1. Null worlds: share of searches that promote at least one configuration (nominal 5%; last row 10%).** null_ar n=2000, null_drift n=2000, null_feedback n=2000, null_garch n=2000, null_iid n=2000, null_persistent n=2000

| procedure | null_ar | null_drift | null_feedback | null_garch | null_iid | null_persistent | pooled without null_drift |
|---|---|---|---|---|---|---|---|
| naive_iid | 100.0 [99.8, 100.0] | 100.0 [99.8, 100.0] | 100.0 [99.8, 100.0] | 100.0 [99.8, 100.0] | 100.0 [99.8, 100.0] | 100.0 [99.8, 100.0] | 100.0 [100.0, 100.0] |
| naive_hac | 99.0 [98.5, 99.4] | 98.9 [98.3, 99.3] | 97.1 [96.3, 97.7] | 99.2 [98.7, 99.5] | 99.2 [98.8, 99.5] | 99.2 [98.8, 99.5] | 98.8 [98.5, 99.0] |
| holm_hac | 7.1 [6.1, 8.3] | 7.1 [6.1, 8.3] | 7.1 [6.1, 8.3] | 7.4 [6.3, 8.6] | 8.7 [7.5, 10.0] | 9.6 [8.3, 10.9] | 8.0 [7.4, 8.5] |
| bootstrap_max_t | 11.3 [10.0, 12.8] | 10.2 [9.0, 11.7] | 11.9 [10.6, 13.4] | 11.1 [9.7, 12.5] | 15.8 [14.3, 17.5] | 13.0 [11.6, 14.5] | 12.6 [12.0, 13.3] |
| shift_null | 14.1 [12.6, 15.7] | 12.6 [11.2, 14.1] | 14.5 [13.0, 16.1] | 14.6 [13.1, 16.2] | 10.0 [8.8, 11.4] | 14.7 [13.2, 16.3] | 13.6 [12.9, 14.2] |
| sign_flip_per_decision | 4.4 [3.6, 5.4] | 5.5 [4.5, 6.5] | 6.6 [5.6, 7.8] | 5.7 [4.8, 6.8] | 4.8 [3.9, 5.8] | 4.3 [3.5, 5.3] | 5.2 [4.7, 5.6] |
| wild_per_bar | 14.3 [12.9, 16.0] | 10.4 [9.2, 11.9] | 5.4 [4.5, 6.5] | 4.9 [4.0, 5.9] | 5.3 [4.4, 6.4] | 4.0 [3.2, 5.0] | 6.8 [6.3, 7.3] |
| holm_batch | 3.0 [2.3, 3.8] | 2.2 [1.7, 3.0] | 2.6 [2.0, 3.4] | 3.1 [2.5, 4.0] | 4.5 [3.7, 5.5] | 2.4 [1.8, 3.2] | 3.1 [2.8, 3.5] |
| sign_flip | 5.5 [4.6, 6.6] | 4.8 [3.9, 5.8] | 5.9 [4.9, 7.0] | 5.9 [4.9, 7.0] | 5.9 [4.9, 7.0] | 5.7 [4.7, 6.7] | 5.8 [5.3, 6.3] |
| sign_flip_at_0.10 | 10.8 [9.5, 12.2] | 9.8 [8.5, 11.1] | 11.1 [9.7, 12.5] | 11.5 [10.2, 13.0] | 11.2 [9.9, 12.7] | 11.0 [9.7, 12.4] | 11.1 [10.5, 11.8] |

**Table 2. One prespecified test (persistent feature, 28-bar labels): rejection rate of a true null at nominal 5%.**

| world | i.i.d. t-test on decisions | Newey–West, normal | batch-means t on per-bar series |
|---|---|---|---|
| null_ar | 62.6 [60.5, 64.7] | 10.4 [9.1, 11.8] | 5.5 [4.5, 6.5] |
| null_drift | 62.2 [60.1, 64.3] | 10.8 [9.5, 12.2] | 5.2 [4.4, 6.3] |
| null_feedback | 62.3 [60.2, 64.4] | 8.7 [7.5, 10.0] | 4.3 [3.5, 5.3] |
| null_garch | 61.0 [58.8, 63.1] | 8.5 [7.4, 9.8] | 4.2 [3.4, 5.1] |
| null_iid | 63.2 [61.1, 65.3] | 9.8 [8.6, 11.2] | 4.5 [3.7, 5.6] |
| null_persistent | 63.4 [61.2, 65.4] | 10.4 [9.1, 11.8] | 5.2 [4.3, 6.3] |

**Table 3. Planted worlds: share of searches that promote at least one true configuration / at least one false one.** `world@beta`, beta = daily signal-to-noise ratio.

| world | n | holm_hac | bootstrap_max_t | wild_per_bar | sign_flip_per_decision | sign_flip | sign_flip_at_0.10 |
|---|---|---|---|---|---|---|---|
| break@0.06 | 500 | 7.0 [5.1, 9.6] / 5.8 | 7.2 [5.2, 9.8] / 9.0 | 5.8 [4.1, 8.2] / 4.2 | 2.6 [1.5, 4.4] / 5.2 | 6.2 [4.4, 8.7] / 3.4 | 9.0 [6.8, 11.8] / 8.2 |
| break@0.12 | 500 | 32.8 [28.8, 37.0] / 6.8 | 30.6 [26.7, 34.8] / 10.6 | 35.2 [31.1, 39.5] / 6.6 | 10.4 [8.0, 13.4] / 4.4 | 27.8 [24.1, 31.9] / 4.2 | 35.4 [31.3, 39.7] / 6.6 |
| delayed@0.06 | 500 | 22.4 [19.0, 26.3] / 6.8 | 27.4 [23.7, 31.5] / 9.0 | 18.2 [15.1, 21.8] / 6.2 | 11.8 [9.3, 14.9] / 5.2 | 18.0 [14.9, 21.6] / 6.2 | 23.8 [20.3, 27.7] / 12.2 |
| delayed@0.12 | 500 | 80.6 [76.9, 83.8] / 7.2 | 81.8 [78.2, 84.9] / 10.8 | 80.6 [76.9, 83.8] / 11.0 | 54.4 [50.0, 58.7] / 4.0 | 75.0 [71.0, 78.6] / 6.2 | 81.8 [78.2, 84.9] / 12.6 |
| interaction@0.06 | 500 | 3.2 [2.0, 5.1] / 8.8 | 4.0 [2.6, 6.1] / 10.8 | 2.6 [1.5, 4.4] / 6.4 | 0.6 [0.2, 1.7] / 6.6 | 3.0 [1.8, 4.9] / 6.0 | 4.2 [2.8, 6.3] / 10.4 |
| interaction@0.12 | 500 | 16.6 [13.6, 20.1] / 8.6 | 17.6 [14.5, 21.2] / 11.4 | 16.6 [13.6, 20.1] / 8.2 | 7.6 [5.6, 10.3] / 5.6 | 13.6 [10.9, 16.9] / 5.8 | 19.0 [15.8, 22.7] / 12.6 |
| linear@0.06 | 500 | 22.2 [18.8, 26.0] / 5.2 | 27.0 [23.3, 31.1] / 7.8 | 16.8 [13.8, 20.3] / 4.6 | 8.6 [6.4, 11.4] / 3.4 | 18.0 [14.9, 21.6] / 3.0 | 25.0 [21.4, 29.0] / 7.0 |
| linear@0.12 | 500 | 84.2 [80.7, 87.1] / 5.0 | 87.8 [84.6, 90.4] / 9.2 | 85.4 [82.0, 88.2] / 7.6 | 55.8 [51.4, 60.1] / 3.4 | 80.8 [77.1, 84.0] / 3.0 | 84.6 [81.2, 87.5] / 7.6 |
| missing@0.06 | 500 | 8.0 [5.9, 10.7] / 4.0 | 7.2 [5.2, 9.8] / 3.4 | 7.8 [5.8, 10.5] / 5.4 | 6.4 [4.6, 8.9] / 4.4 | 8.8 [6.6, 11.6] / 4.6 | 13.2 [10.5, 16.4] / 8.6 |
| missing@0.12 | 500 | 52.0 [47.6, 56.3] / 4.0 | 48.6 [44.2, 53.0] / 3.4 | 59.0 [54.6, 63.2] / 11.6 | 32.8 [28.8, 37.0] / 5.0 | 52.8 [48.4, 57.1] / 5.2 | 61.2 [56.9, 65.4] / 9.6 |
| regime@0.06 | 500 | 15.2 [12.3, 18.6] / 4.0 | 16.2 [13.2, 19.7] / 7.8 | 15.6 [12.7, 19.0] / 5.0 | 6.0 [4.2, 8.4] / 6.0 | 11.4 [8.9, 14.5] / 3.2 | 17.0 [14.0, 20.5] / 6.8 |
| regime@0.12 | 500 | 61.4 [57.1, 65.6] / 4.6 | 60.2 [55.8, 64.4] / 7.6 | 71.8 [67.7, 75.6] / 9.0 | 30.6 [26.7, 34.8] / 5.2 | 52.2 [47.8, 56.5] / 3.8 | 60.6 [56.3, 64.8] / 6.4 |
| threshold@0.06 | 500 | 8.6 [6.4, 11.4] / 5.8 | 11.6 [9.1, 14.7] / 9.8 | 9.6 [7.3, 12.5] / 7.0 | 5.4 [3.7, 7.7] / 5.8 | 7.0 [5.1, 9.6] / 3.4 | 11.6 [9.1, 14.7] / 8.6 |
| threshold@0.12 | 500 | 54.4 [50.0, 58.7] / 5.6 | 60.2 [55.8, 64.4] / 10.0 | 61.2 [56.9, 65.4] / 10.4 | 28.0 [24.2, 32.1] / 6.2 | 47.0 [42.7, 51.4] / 3.4 | 56.8 [52.4, 61.1] / 8.4 |
| ushape@0.06 | 500 | 1.4 [0.7, 2.9] / 4.8 | 2.4 [1.4, 4.1] / 8.4 | 2.4 [1.4, 4.1] / 5.2 | 0.6 [0.2, 1.7] / 4.2 | 0.8 [0.3, 2.0] / 4.8 | 2.6 [1.5, 4.4] / 9.6 |
| ushape@0.12 | 500 | 18.4 [15.2, 22.0] / 5.2 | 21.8 [18.4, 25.6] / 10.0 | 21.6 [18.2, 25.4] / 5.2 | 8.0 [5.9, 10.7] / 4.6 | 15.8 [12.9, 19.3] / 4.6 | 21.4 [18.0, 25.2] / 8.6 |

**Table 4. Reserve check of the in-sample winner when it was promoted at adjusted p ≤ 0.10 (700 reserve bars, one-sided 5%).** Estimates are median timing covariances in basis points per decision, signed by the exploration estimate.

| world | winner is | n | replicated | contradicted | explore estimate | reserve estimate |
|---|---|---|---|---|---|---|
| null_ar@0 | false | 216 | 5.1 [2.9, 8.9] | 5.1 [2.9, 8.9] | 67.0 | -0.7 |
| null_drift@0 | false | 195 | 4.1 [2.1, 7.9] | 4.6 [2.4, 8.5] | 70.7 | -1.4 |
| null_feedback@0 | false | 221 | 5.0 [2.8, 8.7] | 4.5 [2.5, 8.1] | 63.4 | -0.1 |
| null_garch@0 | false | 230 | 5.2 [3.0, 8.9] | 3.9 [2.1, 7.3] | 56.4 | 0.7 |
| null_iid@0 | false | 225 | 6.7 [4.1, 10.7] | 3.6 [1.8, 6.9] | 60.7 | 2.0 |
| null_persistent@0 | false | 220 | 5.0 [2.8, 8.7] | 6.4 [3.8, 10.4] | 71.0 | -4.9 |
| break@0.06 | false | 36 | 2.8 [0.5, 14.2] | 5.6 [1.5, 18.1] | 75.9 | -0.9 |
| break@0.06 | true | 43 | 4.7 [1.3, 15.5] | 2.3 [0.4, 12.1] | 57.1 | -3.4 |
| break@0.12 | false | 25 | 4.0 [0.7, 19.5] | 16.0 [6.4, 34.7] | 60.0 | -5.5 |
| break@0.12 | true | 173 | 5.8 [3.2, 10.3] | 3.5 [1.6, 7.4] | 60.6 | 0.4 |
| delayed@0.06 | false | 49 | 2.0 [0.4, 10.7] | 4.1 [1.1, 13.7] | 69.8 | -0.8 |
| delayed@0.06 | true | 114 | 29.8 [22.2, 38.8] | 0.9 [0.2, 4.8] | 76.8 | 38.1 |
| delayed@0.12 | false | 17 | 0.0 [0.0, 18.4] | 11.8 [3.3, 34.3] | 52.3 | 3.0 |
| delayed@0.12 | true | 404 | 63.1 [58.3, 67.7] | 0.0 [0.0, 0.9] | 85.1 | 74.1 |
| interaction@0.06 | false | 51 | 5.9 [2.0, 15.9] | 3.9 [1.1, 13.2] | 55.2 | -4.6 |
| interaction@0.06 | true | 20 | 15.0 [5.2, 36.0] | 0.0 [0.0, 16.1] | 47.7 | 13.1 |
| interaction@0.12 | false | 53 | 11.3 [5.3, 22.6] | 5.7 [1.9, 15.4] | 55.0 | -4.4 |
| interaction@0.12 | true | 93 | 34.4 [25.5, 44.5] | 0.0 [0.0, 4.0] | 50.5 | 29.5 |
| linear@0.06 | false | 30 | 16.7 [7.3, 33.6] | 6.7 [1.8, 21.3] | 49.3 | 4.0 |
| linear@0.06 | true | 124 | 25.0 [18.2, 33.3] | 0.8 [0.1, 4.4] | 54.6 | 27.2 |
| linear@0.12 | false | 12 | 0.0 [0.0, 24.2] | 0.0 [0.0, 24.2] | 53.0 | -12.4 |
| linear@0.12 | true | 418 | 62.4 [57.7, 66.9] | 0.0 [0.0, 0.9] | 71.5 | 59.1 |
| missing@0.06 | false | 43 | 0.0 [0.0, 8.2] | 0.0 [0.0, 8.2] | 72.9 | 0.0 |
| missing@0.06 | true | 63 | 9.5 [4.4, 19.3] | 0.0 [0.0, 5.7] | 61.8 | 19.5 |
| missing@0.12 | false | 24 | 0.0 [0.0, 13.8] | 0.0 [0.0, 13.8] | 77.6 | 2.9 |
| missing@0.12 | true | 303 | 35.3 [30.1, 40.8] | 0.0 [0.0, 1.3] | 75.6 | 52.3 |
| regime@0.06 | false | 30 | 10.0 [3.5, 25.6] | 10.0 [3.5, 25.6] | 74.8 | 0.4 |
| regime@0.06 | true | 84 | 16.7 [10.2, 26.1] | 2.4 [0.7, 8.3] | 65.6 | 31.5 |
| regime@0.12 | false | 16 | 0.0 [0.0, 19.4] | 6.2 [1.1, 28.3] | 84.0 | -19.9 |
| regime@0.12 | true | 297 | 47.1 [41.5, 52.8] | 0.0 [0.0, 1.3] | 96.4 | 67.4 |
| threshold@0.06 | false | 40 | 0.0 [0.0, 8.8] | 7.5 [2.6, 19.9] | 60.7 | 8.4 |
| threshold@0.06 | true | 58 | 24.1 [15.0, 36.5] | 0.0 [0.0, 6.2] | 50.5 | 26.7 |
| threshold@0.12 | false | 22 | 4.5 [0.8, 21.8] | 4.5 [0.8, 21.8] | 55.6 | 8.8 |
| threshold@0.12 | true | 276 | 47.1 [41.3, 53.0] | 0.0 [0.0, 1.4] | 59.7 | 44.5 |
| ushape@0.06 | false | 48 | 4.2 [1.2, 14.0] | 2.1 [0.4, 10.9] | 50.7 | 2.2 |
| ushape@0.06 | true | 11 | 45.5 [21.3, 72.0] | 0.0 [0.0, 25.9] | 34.1 | 19.7 |
| ushape@0.12 | false | 38 | 2.6 [0.5, 13.5] | 0.0 [0.0, 9.2] | 62.3 | 3.7 |
| ushape@0.12 | true | 100 | 33.0 [24.6, 42.7] | 0.0 [0.0, 3.7] | 42.7 | 29.1 |

**Table 5. Two-stage adaptive search on `null_garch` (2000 searches, 82 of 432 configurations visited): rejection of a true global null.**

| nominal | adjust over visited only | re-run the procedure under the null | adjust over the full space |
|---|---|---|---|
| 0.05 | 14.0 [12.5, 15.6] | 5.2 [4.3, 6.2] | 4.8 [4.0, 5.9] |
| 0.10 | 25.2 [23.3, 27.1] | 9.8 [8.6, 11.2] | 9.8 [8.6, 11.2] |

**Table 6. Family sign-flip test on 12000 further `null_iid` worlds (seeds 3000–14999): rejection of a true global null, by how returns are centred.**

| nominal | sample mean (the engine) | true drift (simulation only) |
|---|---|---|
| 0.01 | 1.1 [0.9, 1.3] | 1.1 [0.9, 1.3] |
| 0.05 | 5.2 [4.8, 5.6] | 5.1 [4.7, 5.5] |
| 0.10 | 10.4 [9.8, 10.9] | 10.2 [9.7, 10.8] |

## 3. Reading the tables

### 3.1 False promotions (Tables 1 and 2)

- Ignoring the overlap of labels is disqualifying: a plain t-test rejected a true null in
  61–63% of single tests, and every null search had "significant" configurations.
- The usual repairs did not hold their level at this sample size. Newey–West with normal
  critical values: 8.5–10.4% for one test. Holm on those p-values: 8.0% of null searches. The
  stationary-bootstrap max-T: 12.6%. The circular-shift surrogate: 13.6%.
- The lab's rule promoted something in 5.8% [5.3, 6.3] of null searches at a nominal 5% and in
  11.1% [10.5, 11.8] at the policy threshold of 10%. It is close to nominal, the five worlds
  do not differ, and it is somewhat too high (next item).
- That excess is small and its source is not identified. In `null_iid` the test is exact in
  theory apart from the centring of returns by their sample mean. Table 6 repeats the family
  test on 12 000 further `null_iid` worlds: 5.2% [4.8, 5.6] at a nominal 5% and 10.4%
  [9.8, 10.9] at 10%. With the true drift in place of the sample mean the figures are 5.1%
  and 10.2%, a difference of 13 and 19 searches in 12 000. So centring is not the cause, and
  the 5.9% of the first 2 000 Gaussian worlds was partly chance. In the other four worlds of
  the pooled column the rate is 5.8% [5.3, 6.3] of 8 000 searches; over all 22 000 searches
  in which returns are unpredictable it is 5.5% [5.2, 5.8] at 5% and 10.7% [10.3, 11.1] at
  10%. That is a real excess of about half a point (task S4).
- Holm on batch-means t-tests is conservative (3.1%) and the per-decision sign-flip test is
  near nominal (5.2%); both find fewer true effects (§3.2).
- The per-bar sign-change test held its level in four null worlds and failed in the fifth:
  14.3% when returns were autocorrelated.
- `null_drift` tests the assumption the method leans on. With an expected return that
  switches between +0.35% and −0.25% a day in regimes of about 100 bars, the rule promoted in
  4.8% [3.9, 5.8] of 2 000 searches at a nominal 5% and 9.8% [8.5, 11.1] at 10%; the single
  test rejected in 5.2%. The per-bar sign-change test rose to 10.4%. Regime-dependent drift
  of this size, unrelated to the features, did not disturb the batch rule. Not measured:
  longer regimes, near-unit-root features combined with drift, and features that are
  themselves functions of price (drawdown, trailing return, valuation).

### 3.2 Finding planted effects (Table 3)

- At the policy threshold the search promoted a true configuration in 82–85% of searches for
  the strongest simple effects (`linear`, `delayed` at beta 0.12), in 57–61% for `threshold`,
  `regime` and `missing`, in 35% for an effect that stopped at mid-sample, and in about 20%
  for the interaction and the U-shape, which the thresholded rules capture poorly.
- At beta 0.06 it found the effect in at most 25% of searches. [J] Seven years of daily data
  and a hundred configurations cannot reliably detect effects of that size; smaller effects
  are invisible to this search. This is a property of the sample, and no promotion rule in
  the table escapes it.
- In planted worlds the rule also promoted an unrelated configuration in 6–13% of searches at
  the 10% threshold. Promotions are candidates, not findings.
- The bootstrap and the per-bar test look more powerful. Part of that is their higher false
  promotion rate; they were not adopted for the reasons in §3.1.

### 3.3 What a reserve check says about a promoted winner (Table 4)

- A false winner was called `replicated` in 4.1–6.7% of cases on the null worlds, which is
  the level of the one-sided test, and `contradicted` about as often. Its exploration estimate
  was 56–71 basis points; its reserve estimate was about zero (−5 to +2). The whole in-sample estimate of a
  false winner is selection.
- A true winner was called `replicated` in 25% (`linear`, beta 0.06) to 62–63% (`linear`,
  `delayed`, beta 0.12) of cases and almost never `contradicted`. Its exploration estimate was
  also inflated: 55 against 27 basis points at beta 0.06, 72 against 59 at beta 0.12.
- In the `break` world, where the effect ended before the reserve, "true" winners replicated
  at the 5% level. The reserve reports whether an effect persisted, which is the question that
  matters for use.
- [J] One verdict moves belief modestly: `replicated` is five to twelve times more likely for
  a true effect of this size than for a false one, and `inconclusive` is the most common
  verdict for both. With 700 bars the reserve is informative about a batch of candidates and
  weak about any single one.

### 3.4 Adaptive search (Table 5)

A two-stage search tried 12 base rules and refined the best two groups, visiting 82 of 432
possible configurations. Adjusting over the 82 visited configurations as if they had been
fixed in advance rejected a true null in 14.0% of searches at a nominal 5% and 25.2% at 10%.
Re-running the whole search under each sign pattern, or adjusting over all 432, gave 5.2% and
4.8%. This is why a family declares its search mode before any outcome exists and why an
adaptive family is never promoted automatically.

## 4. What these numbers establish, and what they do not

They establish how each procedure behaves on worlds of this kind and size: which ones promote
false configurations far more often than they claim, how much power the search has, how much
the winner's estimate is inflated, and what a reserve check can distinguish.

They do not establish:

- that any relationship exists in the Bitcoin market, or that a promoted candidate on real
  data is real;
- error rates on real data. Market returns may depart from every world here: jumps, long
  memory in volatility, drift regimes longer or stronger than in `null_drift`, features
  computed from the price itself, features with errors and revisions;
- behaviour at other sample sizes, horizons, frequencies or family sizes. A change in any of
  them needs its own run;
- anything about targets and signal kinds not in the search (path-dependent targets,
  walk-forward models, controls baselines);
- control across many families. A thousand null families at this threshold yield about a
  hundred and ten families with a promoted candidate.

A passing test suite shows that the code does what it is written to do. It is not evidence
that the method is valid for investment decisions.

## 5. Development and protected suites

The development suite uses public sequential seeds. Anything tuned on it (generators, search
strategies, thresholds, the statistics themselves) can overfit it. The protected suite draws
its seeds from a key held by the owner (`--suite protected --key-file …`) and returns
aggregates only; it is the check for a method that was tuned on development worlds. No
protected run has been made, because no key exists yet. The same harness compares anything
that produces promotions: add a procedure to `lab.benchmark.one_world`, or run a different
generator's family through it, and read the same tables.

## 6. End-to-end demo (`python -m lab demo`)

Actual output on 28 November 2026, development seed 1000, beta 0.15 in the planted world:

- **Null world.** 102 configurations completed. A naive analysis found 29 with p < 0.05, the
  smallest at 0.00017. The best selection-adjusted p-value was 0.78; nothing was promoted.
- **Planted world.** 41 configurations with naive p < 0.05. Two candidates of the planted
  feature were promoted at grade E2 (best adjusted p 0.0004), three further configurations of
  the same concept were held as redundant, both candidates were frozen and each used one
  reserve check: `replicated`, grade R1.
- **Rejected and recorded:** execution on the decision bar, a negative lag, a lead operator,
  an exploratory spec addressed to the reserve, a configuration outside the declared universe,
  an unknown column, a path used as a dataset name, an exploration worker handed a protected
  snapshot, and a plugin that standardised with full-sample statistics (caught by the
  truncation test: 1 411 signal values changed when later data were removed). A repeated
  request was recorded as a duplicate and not executed.
- **Ledger.** 434 records, hash chain verified, replay of a completed trial reproduced its
  result hash.
