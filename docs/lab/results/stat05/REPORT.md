# STAT-05 report: conditional randomisation of the feature

Synthetic study only. Nothing here is evidence about a market, activates a policy or authorises
research on real outcomes. Protocol: `PROTOCOL.md`, frozen by commit `c3bc05f`; code hash
`4d4fb30411c2`; reporting seeds of namespace 129 (50 100 000 – 50 289 999 by section, 51 000 000 –
51 000 499 for the tournament), none of them drawn before the protocol commit. Result:
`report.json`; decisions: `assessment.json` (`python -m lab.stat05_run --assess`); ICD-G:
`measurements.json` (`own`), `measurements_hold.json`. Full tables with counts and Wilson bounds:
`REPORT_TABLES.md` (written by `report_tables.py` from `report.json`).

## 1. Outcome

**The acceptance criteria are not met.** Criteria (b), (c) and (d) are "not met" by the committed
decision rules; (e), (f) and (g) are met.

| Criterion | Result on reporting seeds | Status |
|---|---|---|
| (b) one-sided 5% rates, mean null statistic, claimed class `exogenous` | 412 of 414 complete records pass. 2 fail. 126 records are incomplete (fewer than 2 000 eligible simulations) and 116 refused; none of those is validated | **not met** |
| (c) family any-false-promotion | 32 of 33 complete cells pass, 1 fails; 6 cells of `family_power` have 500 searches by plan and are reported as rates only | **not met** |
| (d) power against B1 | single tests: 52 of 64 cells at or above 0.9 of B1; pooled by signal and length 0.918 – 0.981. Family: 4 of 4 cells at or above 0.9 (1.00 – 1.02) | **not met** (single cells) |
| (d) positive control, one-sided evidence only | `own`, upper claims: a true claim in 0 of 500 worlds | **not met** |
| (d) positive control, responsive members promoted on a two-sided family result | `hold` (alternative mode, not claimed): 446 of 500 worlds, 89.2% (86.2 – 91.6) | above 80%, by a mode that is not valid under hidden drift |
| (e) one missing price bar | unit test `test_one_missing_price_changes_a_trial_only_locally` passes | met |
| (f) seeds | 16 ranges, all inside the reporting block of namespace 129; tuning and reporting blocks disjoint (`SEEDS.md`) | met |
| (g) estimand and rule-level check | estimand in the protocol commit; 338 claimed-class records in worlds with predictable returns (266 pass, 2 fail, 42 incomplete, 28 refused) and 180 whose true class differs from the assigned one (16 pass, 0 fail, 64 incomplete, 100 refused) | met |

No criterion was relaxed and nothing was changed after the reporting draws.

## 2. The failures, exactly

Criterion (b), two failing records of 414 complete ones (both true class `exogenous`):

| Record | Eligible | Upper tail | Lower tail (95% interval) | Mean t |
|---|---|---|---|---|
| `map`, world `ar`, rule `x50_raw`, horizon 7, 700 rows | 2 122 | 4.2% | 136, 6.41% (5.44 – 7.53) | −0.025 |
| `map`, world `drift400`, rule `x90_z90_in_state`, horizon 90, 700 rows | 2 024 | 4.6% | 137, 6.77% (5.75 – 7.95) | −0.040 |

The largest absolute mean statistic of a complete record is 0.074 (limit 0.1). Pooled over rules
and horizons the one-sided rates of `own` are between 4 and 6% in every world and length
(`REPORT_TABLES.md`, table `null`).

Criterion (c), one failing cell of 33: probe B, drift regime of mean length 700 against features
of persistence 0.999, level rules, two-sided family at 5%: 128 of 2 000 searches, 6.40% (5.41 –
7.56). The same cell passes at 10% (236, 11.8%, upper bound 13.3%) and in each one-sided family
(upper 111, lower 114 of 2 000).

Reading, which does not change the status: with 828 one-sided rates and 66 family rates judged, a
test of exactly nominal size is expected to miss a bound of this kind once or twice (a rate of
6.4% on 2 100 simulations is 2.9 standard errors above 5%). The three misses are of that size and
show no common world, rule or tail. They cannot be told from a small true excess with these
counts, and the criterion asks for every record. A larger run on the coordinator's seeds
(namespace 130) would settle the three cells; this task does not redraw.

## 3. What is not validated

- **Incomplete records (126).** `x999_raw` (persistence 0.999) and `vol_raw` at 700 rows in every
  stress world and `x999_raw` at 2 500 rows in `ar`: the rule is usable on too few surrogate
  columns or the column is refused in part of the worlds. Columns of `weak` with a response near
  the limit of the screen (`w10`, `w20`): refused in part of the worlds. The eight null cells of
  `power` (`linear@0`): 2 000 simulations were planned, a few are refused, so no cell reaches 2 000
  eligible ones; their pooled rates are 4.6 – 5.3%. That is a shortfall of the plan (2 200 would
  have been needed), stated here and not repaired after the fact.
- **Refused by design.** Every rule of class `responsive` or `price_path` (901 records outside the
  claim, all refused, none let through), and `exogenous`-class rules whose column is not
  randomised. In `null_feedback` the family has no eligible member in any of 2 000 searches.
- **`hold` (not claimed).** 1 000 simulations per cell by plan, so nothing can pass. Responsive
  rules under `drift400`: lower tail 16.8% at 700 rows and 56.3% at 2 500 rows; near nominal
  (4.3 – 5.5%) under `garch` and in the market world without drift. This confirms the tuning result.

## 4. Side by side with the comparators (same worlds, same seeds)

Criterion (b) applied to each method on its own eligible simulations, class `exogenous`:

| Method | Complete records passing | Failing | Incomplete | Worst one-sided rate | Worst abs mean t |
|---|---|---|---|---|---|
| STAT-05 `own` | 412 of 414 | 2 | 126 | 6.8% | 0.074 |
| B1 | 342 of 491 | 149 | 301 | 15.1% | 0.354 |
| I1 | 256 of 266 | 10 | 526 | 7.3% | 0.166 |
| STAT-02 candidate | 272 of 284 | 12 | 508 | 7.1% | 0.159 |

(The record sets differ: the comparators also ran in the `hold` sections, with 1 000 simulations
by plan, and I1 and STAT-02 refuse or reclassify more simulations; hence their incomplete counts.
The table compares statuses, not identical sets of simulations.)

Criterion (c), complete family cells passing: STAT-05 32 of 33, B1 20 of 33, I1 28 of 33, STAT-02
tiered 33 of 33.

Power, one-sided 5% rejection of the planted direction as a ratio to B1 (2 000 simulations per
cell, pooled over two rules and four horizons):

| Signal, rows | B1 | STAT-05 | I1 | STAT-02 |
|---|---|---|---|---|
| 0.06, 700 | 17.2% | 0.918 | 0.788 | 0.843 |
| 0.06, 1200 | 24.0% | 0.931 | 0.877 | 0.897 |
| 0.06, 2500 | 37.5% | 0.955 | 0.954 | 0.958 |
| 0.06, 4000 | 49.1% | 0.974 | 0.973 | 0.975 |
| 0.12, 700 | 34.8% | 0.935 | 0.801 | 0.845 |
| 0.12, 1200 | 48.9% | 0.927 | 0.891 | 0.905 |
| 0.12, 2500 | 67.9% | 0.963 | 0.961 | 0.962 |
| 0.12, 4000 | 80.2% | 0.981 | 0.982 | 0.984 |

Cells at or above 0.9 of B1: STAT-05 52 of 64, I1 39, STAT-02 41. The loss of STAT-05 is 2 – 8%
pooled; the twelve cells below 0.9 are at 700 and 1 200 rows and at horizon 90 with 2 500 rows.
Likely contributors, not separated on reporting seeds: the 99 surrogates (on development seeds
199 gave 0.939 against 0.924 of B1 at 700 rows) and the refusal of a few percent of simulations.

Family power, searches with a true member promoted at 10% (500 searches): `linear` upper 441 (B1
440, I1 412, STAT-02 410), two-sided 418 (411, 381, 381); `delayed` upper 445 (442, 393, 412),
two-sided 429 (423, 357, 379).

Positive control, tournament cell `effect/linear@3`, 500 worlds:

| Pipeline | Worlds with a true claim | Worlds with a false claim |
|---|---|---|
| B1 | 443, 88.6% (85.5 – 91.1) | 50, 10.0% |
| I1 | 0 | 47, 9.4% |
| STAT-02 | 440, 88.0% (84.9 – 90.6) | 36, 7.2% |
| STAT-05 `own`, two-sided | 0 | 41, 8.2% |
| STAT-05 `own`, upper only | 0 | 39, 7.8% |
| STAT-05 `hold`, two-sided (not claimed) | 446, 89.2% (86.2 – 91.6) | 26, 5.2% |
| STAT-05 `hold`, upper only (not claimed) | 463, 92.6% (90.0 – 94.6) | 19, 3.8% |

## 5. What the result says

1. For rules on exogenous inputs, holding the returns fixed and randomising the feature gives
   one-sided tests close to nominal in every committed world, including hidden drift regimes,
   autocorrelated returns, slow features against slow drift (probe B) and the market world, with
   more power than I1 and the STAT-02 candidate at 700 and 1 200 rows. It is not clean against the
   letter of (b) and (c): three marginal misses.
2. For rules on return-responsive inputs the method offers nothing valid. Refusing them (`own`)
   loses the positive control entirely, because the planted cell of BENCH-01 is on a responsive
   column. Holding the fitted response (`hold`) finds the control and is badly oversized under a
   hidden drift. The conflict STAT-01 and STAT-02 reported is therefore not removed by changing
   what is random; on this evidence it looks like a limit of what the data can separate (a column
   that follows the return shock but not a hidden drift, against a column whose own part predicts
   returns), not of the batch-means device.
3. As a hedge: usable as a candidate for the `exogenous` class only, subject to the coordinator's
   run on namespace 130. Not a replacement for the whole inference core.

## 6. Limits

- H0 of the method is not the rule-level null (`PROTOCOL.md` section 1). The rule-level check was
  made on the committed worlds only; a world in which a column's own innovations predict returns
  while its response offsets them is not among them.
- The column model is a linear autoregression with symmetric innovations. Columns that move in
  steps, have gaps or respond to returns are refused, which is why eligibility in the market world
  is partial (26 – 48 of 102 family members on average).
- 99 surrogates: p-values have a floor of 0.01; a family of 102 members at 5% relies on the maximum
  statistic, not on small per-member p-values.
- Runtime: the engine recomputes each rule on every surrogate. On the tournament cell (tuning
  seeds, 100 worlds, two cores) `own` took 18 s and `hold` 59 s against 7 – 8 s for the comparators;
  the reporting suite took 22 185 s of unit time.
- Seeds, worlds and counts are those of this task; three results sit at the bound.
