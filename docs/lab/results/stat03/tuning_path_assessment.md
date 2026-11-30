# STAT-03 assessment: suite `tune`, scale 1

Built by `python -m lab.stat03_assess` from the result file; nothing here is typed by hand.
Synthetic worlds only. A rate measured here is not a statement about a market.

Method `stat03/621c705ebba9`, code `3812a408a1b48485…`, protocol commit `9adc707e8eaba12cbd7ca2a76c074125592fd2e8`, seeds [2100000, 2200149], run complete: True.

## Criteria

| Criterion | Result | Met |
|---|---|---|
| (b) single tests: every measurement of a true null complete and valid | price_path: 0 valid, 0 failed, 168 incomplete | not met for the method as a whole; 0 measurements are valid and claimed, failed and incomplete ones are not claimed |
| (c) families on null worlds and null/trap cells | {} | not met |
| (d) power at least 90% of B1, single | 0 of 0 cells | not met |
| (d) power at least 90% of B1, family | 0 of 0 cells | not met |

## (b) Single tests of the candidate, by assigned class

| Class | Valid | Failed | Incomplete | Worst tail (complete) | Worst abs. mean t |
|---|---|---|---|---|---|
| price_path | 0 | 0 | 168 | 0.0% | 0.00 |

By true class and assigned class:

| True -> assigned | Valid | Failed | Incomplete |
|---|---|---|---|
| price_path -> price_path | 0 | 0 | 168 |

By world and assigned class:

| World, class | Valid | Failed | Incomplete | Worst tail | Worst abs. mean t |
|---|---|---|---|---|---|
| endo | price_path | 0 | 0 | 24 | 0.0% | 0.00 |
| garch | price_path | 0 | 0 | 24 | 0.0% | 0.00 |
| lev | price_path | 0 | 0 | 24 | 0.0% | 0.00 |
| market | price_path | 0 | 0 | 24 | 0.0% | 0.00 |
| null_garch | price_path | 0 | 0 | 24 | 0.0% | 0.00 |
| skew | price_path | 0 | 0 | 24 | 0.0% | 0.00 |
| svjump | price_path | 0 | 0 | 24 | 0.0% | 0.00 |

Failed measurements of the candidate:

| World | Rule | h | Bars | True -> assigned | Memory | Eligible | Upper tail | Lower tail | Mean t |
|---|---|---|---|---|---|---|---|---|---|

## Comparators on the same worlds (their own tables)

| Method | Class | Valid | Failed | Incomplete | Worst tail | Worst abs. mean t |
|---|---|---|---|---|---|---|
| b1 | price_path | 0 | 0 | 168 | 0.0% | 0.00 |
| i1 | price_path | 0 | 0 | 168 | 0.0% | 0.00 |
| s2 | price_path | 0 | 0 | 168 | 0.0% | 0.00 |
| s2flip | price_path | 0 | 0 | 72 | 0.0% | 0.00 |

## (c) Family cells in which every member is a true null

| Method | calibrated | holds, partly refused | refused | failed | too_few |
|---|---|---|---|---|---|
| s3 | 0 | 0 | 0 | 0 | 0 |
| b1 | 0 | 0 | 0 | 0 | 0 |
| i1 | 0 | 0 | 0 | 0 | 0 |
| tier | 0 | 0 | 0 | 0 | 0 |

| World | Family | Bars | Searches | Any false 5% | Any false 10% | Members admitted (mean of size) | Class mix | Verdict |
|---|---|---|---|---|---|---|---|---|

## Probes A and B

| Probe A rule | h | Bars | Seen | Eligible | Dropped | Upper | Lower | Mean t | Status |
|---|---|---|---|---|---|---|---|---|---|
| trend_z200 | 7 | 700 | 300 | 299 | {'no usable rows': 1} | 8.0% [5.5, 11.7] | 5.4% [3.3, 8.5] | 0.0204 | incomplete |
| trend_z200 | 7 | 2500 | 300 | 300 | {} | 8.7% [6.0, 12.4] | 3.3% [1.8, 6.0] | 0.1164 | incomplete |
| mom_ret90 | 7 | 700 | 300 | 300 | {} | 6.3% [4.1, 9.7] | 6.0% [3.8, 9.3] | 0.0335 | incomplete |
| mom_ret90 | 7 | 2500 | 300 | 300 | {} | 8.3% [5.7, 12.0] | 5.0% [3.1, 8.1] | 0.0603 | incomplete |
| dip_rank365 | 7 | 700 | 300 | 226 | {'no usable rows': 72, 'reference': 2} | 5.8% [3.4, 9.6] | 4.4% [2.4, 8.0] | -0.0519 | incomplete |
| dip_rank365 | 7 | 2500 | 300 | 300 | {} | 3.3% [1.8, 6.0] | 8.7% [6.0, 12.4] | -0.1052 | incomplete |
| dip_ret30 | 7 | 700 | 300 | 300 | {} | 4.0% [2.3, 6.9] | 5.0% [3.1, 8.1] | -0.0298 | incomplete |
| dip_ret30 | 7 | 2500 | 300 | 300 | {} | 5.0% [3.1, 8.1] | 6.7% [4.4, 10.1] | -0.0783 | incomplete |
| trend_z200 | 28 | 700 | 300 | 299 | {'no usable rows': 1} | 6.0% [3.8, 9.3] | 6.4% [4.1, 9.7] | -0.0147 | incomplete |
| trend_z200 | 28 | 2500 | 300 | 300 | {} | 7.0% [4.6, 10.5] | 5.0% [3.1, 8.1] | 0.1024 | incomplete |
| mom_ret90 | 28 | 700 | 300 | 300 | {} | 4.7% [2.8, 7.7] | 3.0% [1.6, 5.6] | 0.0292 | incomplete |
| mom_ret90 | 28 | 2500 | 300 | 300 | {} | 7.3% [4.9, 10.9] | 4.3% [2.5, 7.3] | 0.0645 | incomplete |
| dip_rank365 | 28 | 700 | 300 | 223 | {'no usable rows': 75, 'reference': 2} | 3.6% [1.8, 6.9] | 3.6% [1.8, 6.9] | -0.0005 | incomplete |
| dip_rank365 | 28 | 2500 | 300 | 300 | {} | 2.7% [1.4, 5.2] | 7.3% [4.9, 10.9] | -0.1243 | incomplete |
| dip_ret30 | 28 | 700 | 300 | 300 | {} | 5.7% [3.6, 8.9] | 6.0% [3.8, 9.3] | -0.0387 | incomplete |
| dip_ret30 | 28 | 2500 | 300 | 300 | {} | 6.3% [4.1, 9.7] | 7.3% [4.9, 10.9] | -0.0808 | incomplete |
| trend_z200 | 90 | 700 | 300 | 297 | {'no usable rows': 3} | 7.1% [4.7, 10.6] | 5.1% [3.1, 8.2] | 0.0175 | incomplete |
| trend_z200 | 90 | 2500 | 300 | 300 | {} | 6.3% [4.1, 9.7] | 4.0% [2.3, 6.9] | 0.0843 | incomplete |
| mom_ret90 | 90 | 700 | 300 | 300 | {} | 7.0% [4.6, 10.5] | 3.3% [1.8, 6.0] | 0.0669 | incomplete |
| mom_ret90 | 90 | 2500 | 300 | 300 | {} | 6.0% [3.8, 9.3] | 3.0% [1.6, 5.6] | 0.0723 | incomplete |
| dip_rank365 | 90 | 700 | 300 | 211 | {'no usable rows': 86, 'reference': 3} | 2.4% [1.0, 5.4] | 4.7% [2.6, 8.5] | 0.0008 | incomplete |
| dip_rank365 | 90 | 2500 | 300 | 300 | {} | 3.3% [1.8, 6.0] | 5.3% [3.3, 8.5] | -0.0579 | incomplete |
| dip_ret30 | 90 | 700 | 300 | 300 | {} | 4.7% [2.8, 7.7] | 5.3% [3.3, 8.5] | -0.0163 | incomplete |
| dip_ret30 | 90 | 2500 | 300 | 300 | {} | 7.0% [4.6, 10.5] | 7.7% [5.2, 11.2] | -0.0294 | incomplete |

| Probe B cell | Family | Bars | Searches | Any false 5% | Any false 10% | Admitted | Verdict |
|---|---|---|---|---|---|---|---|

## (d) Power

| Method | Cells at or above 90% of B1 | By bars: cells at or above, cells, lowest ratio |
|---|---|---|
| single, s3 | 0 of 0 | {} |
| single, i1 | 0 of 0 | {} |
| single, s2 | 0 of 0 | {} |
| family, s3 | 0 of 0 | |
| family, s3_refuse | 0 of 0 | |
| family, i1 | 0 of 0 | |
| family, tier | 0 of 0 | |

| Tournament cell | Pipeline | Worlds | Found a true rule | False claim | Any false 5% | Any false 10% |
|---|---|---|---|---|---|---|

## Cost

| Test | Tests or searches | Seconds each | Recomputations of the rule |
|---|---|---|---|
| single | price path | b1 | 57600 | 0.00013 | 0.0 |
| single | price path | i1 | 57600 | 0.000102 | 0.0 |
| single | price path | rgs | 57600 | 0.066622 | 110.3 |
| single | price path | s2 | 57600 | 4.7e-05 | 0.0 |
| single | price path | s2flip | 21600 | 0.044809 | 99.0 |
| single | price path | s3 | 57600 | 0.06804 | 122.9 |
