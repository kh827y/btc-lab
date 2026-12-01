# STAT-05 protocol (frozen at milestone M3)

Synthetic study only. Nothing here is evidence about a market, activates a policy or authorises
research on real outcomes. This file, the code and the decision rules are frozen by one commit
(the M3 commit; its SHA is passed to the reporting run as `--protocol-commit` and recorded in
`report.json`). No reporting seed (namespace 129, 50 000 000 and above) was drawn before it.
After it, nothing in `lab/stat05*.py` changes until the reporting run is assessed; a change after
that would be a deviation and would be listed in the handoff with its reason.

Code of the reporting run: `lab.stat05_run.code_sha256()` =
`4d4fb30411c21ef66208db05190a80453febb4dbe1dea6d796c4e7b3c1fcb7ea` (the files of
`lab.stat05_run.CODE_PATH`). Method id `stat05.xrand.own/72a698bf3ca3`.

## 1. Estimand

**Question.** Does a rule, declared in advance, time forward returns better than exposure-matched
chance?

**Object.** The rule's own timing statistic: the lab's timing covariance (the mean of
`lab.engine.decision_series`) written per bar, `sum(e) / sqrt(sum(e²))` with `e[s] = w[s] rc[s]`,
`w[s]` the centred positions of the tranches held over bar `s` and `rc[s]` the centred return of
the bar (`lab.stat05.timing`, statistic `bar`). The thresholded rule is tested, not its continuous
feature: the unmodified engine recomputes the rule on every surrogate column.

**What is random under the null.** The feature, not the returns. The realised return path is held
fixed. Each raw input column `x` the rule reads is modelled as

    x[t] = c + sum_j phi[j] x[t-j] + R[t]' gamma + xi[t]

with `R[t]` functions of the same and earlier returns, and `xi` the column's own innovations
(`lab.stat05.exogenous_part`). Random under the null are the signs of `xi`.

**H0 (tested).** Given the return path and the columns that are held fixed, the own innovations
`xi` are independent over time, symmetric about zero and carry no information about the return
path. Then the column rebuilt with the signs of `xi` changed at random has the same joint law with
the returns as the observed column, and the observed statistic is one exchangeable draw among its
values on the rebuilt columns.

**H1 (one-sided, each tail on its own).** Upper: the rule's timing statistic is larger than that of
columns with the same dynamics whose own innovations are unrelated to the return path. Lower: the
mirror image. A two-sided p-value (twice the smaller tail) is recorded and is never offered in
place of a one-sided one.

**Relation to the rule-level null.** The lab's null is "returns are unpredictable given the past".
H0 is a different statement (`ESTIMAND.md` section 3). The two part when returns have a predictable
component the column does not respond to (a hidden drift regime, autocorrelation), and when a
column responds to returns in a way the screen does not see. Requirement 1 of the assignment
therefore applies, and is met as follows: every record of this protocol is judged by the
**rule-level truth of the world** (`lab.stat05_run.true_null`: what the generator did), never by
H0. The drift worlds, the autocorrelated world, the market world with a hidden drift regime and the
worlds `weak` and `endo`, whose columns respond to returns below or near the limit of the screen,
are reporting cells (section 4), and criterion (g) requires records of both kinds among the cells
of the claimed class.

## 2. Method (frozen)

Single test (`lab.stat05.test`, adapter `lab.stat05_engine.single_test`): 99 surrogate columns
(`REPS`); `p_upper = (1 + usable surrogates with a statistic at least the observed one) / (1 +
usable surrogates)`, `p_lower` the mirror image; ties count against rejection. The reported `t` is
the observed statistic minus the mean of the surrogate statistics over their standard deviation;
it is the scale of criterion (b) and decides nothing.

Family (`lab.stat05.family`, adapter `family_evaluation`): one sign pattern per surrogate dataset
for all randomised columns, 99 datasets (`FAMILY_REPS`), single-step maximum statistic; adjusted p
of a member = (1 + datasets whose largest statistic reaches the member's own) / (1 + datasets).
Strong control of the family-wise error over the members that take part, under H0 of every true
null among them. One-sided families are tested per tail. Members that are not eligible take no
part and cannot be promoted. This is the method's own family procedure; no Bonferroni or Holm step
is used.

Column model: autoregressive order by AIC among 1, 2, 4, 8, 16; return terms at lags 0 – 5 always,
up to 6 further lags within 260 bars when |correlation| √rows reaches 3.5; first-order correction
of the persistence; a break of level or scale gets its own constant on each side when the
likelihood ratio reaches 20; at least 150 bars. All of `lab.stat05.OPTIONS` as committed.

Constants: `REPS` 99, `FAMILY_REPS` 99, `BLOCK` 25, `LIVE_SHARE` 0.9, `MIN_ROWS` 100, `MIN_LIVE`
39, comparators' sign patterns `FLIPS` 999.

## 3. Domain

Primary mode `own` (`lab.stat05_engine.MODE`). **Validity is claimed for class `exogenous` only.**

A rule is eligible when all of the following hold; otherwise it is refused with `eligible: false`
and the reason, has p = 1 in both tails and cannot be promoted:

1. `lab.stat02.classify` assigns it class `exogenous`. Rules of class `responsive` and
   `price_path` are refused ("domain: a responsive rule; only rules of class exogenous are judged").
2. At least one raw input column is randomised. A column is randomised only when it is not the
   target price, has no gap, has at least 150 bars, has at most 20% unchanged bars, and returns
   explain less than 5% of its innovation variance (`own_min` 0.95).
3. The rule is usable (100 valid decisions, a varying position) on the observed column and on at
   least 39 surrogate columns; in a family, on 90% of the first 25 surrogate datasets.
4. The target is the forward log return against matched exposure; `linear_wf` and plugin signals
   are refused as in STAT-02.

The class the classifier assigned keys the records; the true class of the rule in its world
(`lab.stat05_run.TRUE_CLASS`) is recorded beside it in every cell (`class_true`).

Alternative mode `hold` (a responsive column keeps its fitted response; only the remainder is
randomised; rules of every class with a randomised input are judged). It is **not claimed**. It
runs in its own sections so that its failure under a hidden drift and its reach of the positive
control are measured on reporting seeds.

## 4. Cells and seeds

Suite `report` of `lab.stat05_run.PLAN`, as committed. Section `i` uses seeds 50 000 000 +
10 000 `i` onwards of namespace 129; world generators of earlier namespaces receive
129 000 000 000 + seed (`SEEDS.md`). Every simulation runs the method and the comparators on the
same world. Bars are the rows of the explored part of the world.

Single tests (5% each tail and two-sided; horizons 7, 28, 56, 90 unless stated):

| Index | Section | Worlds | Rules | Rows | Simulations per cell | Methods |
|---|---|---|---|---|---|---|
| 10 | `map` | STAT-01 stress nulls `indep`, `garch`, `ar`, `drift100`, `drift400`, `drift700`, `drift1400` | 14 rules × 4 horizons of the stress map | 700, 2500 | 2 200 | `own`, B1, I1, STAT-02 |
| 11 | `map_weak` | STAT-02 `weak`, `endo` | level and z-score rules of 6 weakly responsive columns | 700, 2500 | 2 200 | same |
| 12 | `map_market` | BENCH-01 market world, and the same with a hidden drift regime (0.003) | 21 rules, horizon 28 | 700, 2500 | 2 200 | same |
| 13 | `power` | `lab.worlds` `linear`, signal 0, 0.06, 0.12 | `f2_raw`, `f2_z90` × 4 horizons | 700, 1200, 2500, 4000 | 2 000 | same |
| 14 | `map_hold` | `garch`, `drift400` | as `map` | 700, 2500 | 1 000 | `hold`, B1, I1, STAT-02 |
| 15 | `map_hold_market` | market world | as `map_market` | 700, 2500 | 1 000 | same |

2 200 simulations are run so that a rule eligible in at least 91% of worlds reaches 2 000 eligible
simulations. A record with fewer is "incomplete" and is not claimed.

Families (any false promotion at 5% and 10%; upper, lower and two-sided family; 2 500 rows):

| Index | Section | Worlds | Family | Searches per cell | Methods |
|---|---|---|---|---|---|
| 20 | `family_null` | `null_garch`, `null_feedback`, `null_drift` | BENCH-01 grid, 102 members | 2 000 | `own`, B1, I1, STAT-02 tiered |
| 21 | `family_power` | `linear`, `delayed`, signal 0.12 | same grid | 500 | same |
| 22 | `family_map` | `garch`, `drift400` | stress map, 88 members | 2 000 | same |
| 23 | `family_resp` | `weak`, `endo` | weak columns, 96 members | 2 000 | same |
| 24 | `family_slow` | probe B: slow features against a drift regime (400, 0.003, ρ 0.995) and (700, 0.003, ρ 0.999) | level rules, 48 members | 2 000 | same |
| 25 | `family_market` | market world | market grid, 102 members | 2 000 | same |
| 26 | `family_market_drift` | market world with a hidden drift regime | market grid; rules driven by the price are true effects there and are not counted as false | 2 000 | same |
| 27 | `family_hold` | `null_feedback` | grid | 1 000 | `hold` and comparators |
| 28 | `family_hold_drift` | `drift400` | stress map | 1 000 | same |

Positive control: tournament cell `effect/linear@3` of BENCH-01 (`lab.tournament`), 500 worlds on
seeds 51 000 000 – 51 000 499, pipelines `baseline` (B1), `i1_candidate` (I1),
`lab.stat02:pipeline`, and `lab.stat05_engine:pipeline_{own,hold}` with and without `_upper`. Truth
is the tournament's oracle on worlds that are never scored.

Comparators are imported, not copied: B1 `lab.evaluate`, I1 `lab.inference`, the frozen STAT-02
candidate `lab.stat02` (single test by class, tiered family).

## 5. Decision rules

Applied by `python -m lab.stat05_run --assess docs/lab/results/stat05/report.json`
(`lab.stat05_assess`) to counts of the result file only; the output is `assessment.json`. Every
rate is reported with its count, its total and the two-sided 95% Wilson interval. No criterion is
relaxed; a criterion that is not met is reported as "not met".

- **(b)** A record is one (world, rule, horizon, bars, assigned class) of a true-null rule for
  the method `own`. Among records of the claimed class: "refused" with no eligible simulation;
  "incomplete" below 2 000 eligible simulations (never a pass); otherwise "pass" when the Wilson
  upper bound of each one-sided 5% rate is at most 7.5% and the absolute mean `t` is at most 0.1,
  else "fail". Rates are over eligible simulations. **Met** when at least one record is complete
  and no complete record fails. Records of other classes are listed and are not claimed.
- **(c)** A cell is one (world, family, bars) with at least 2 000 searches; for each of the upper,
  lower and two-sided family the Wilson upper bound of the any-false-promotion rate must be at
  most 7.5% at 5% and at most 15% at 10%. The denominator is every search, including searches in
  which no member was eligible. **Met** when at least one cell is complete and none fails.
- **(d)** Single: in each non-null cell of `power`, the one-sided 5% rejection of the planted
  direction, unconditional (refused simulations count as not rejected), is at least 0.9 of B1's.
  Family: searches with a true member promoted at 10% are at least 0.9 of B1's, for the two-sided
  and the upper family. Positive control: a true claim in more than 80% of the tournament worlds,
  reported for one-sided evidence only (`pipeline_own_upper`) and for the reading in which
  responsive members may be promoted on a two-sided family result (`pipeline_hold`, the
  alternative mode, since `own` refuses them). **Met** when every single and family cell reaches
  0.9 and the one-sided reading exceeds 80%. Where it is not met the loss is reported per cell.
- **(e)** `tests.test_lab_stat05`, test `test_one_missing_price_changes_a_trial_only_locally`.
- **(f)** All seed ranges of the result lie in the reporting block of namespace 129.
- **(g)** This file states the estimand (section 1), and the claimed class has true-null records
  in worlds with predictable returns (`drift*`, `ar`, market with `regime_drift`) and records
  whose true class differs from the assigned one.

## 6. Running, interruption, stopping

    python -m lab.stat05_run --suite report --out docs/lab/results/stat05/report.json --protocol-commit <M3 sha>
    python -m lab.stat05_run --assess docs/lab/results/stat05/report.json

Two workers. Finished units and every group of chunks of a running unit are saved under
`data/stat05/work/report` (ignored); a later invocation with the same code resumes. An invocation
that ends before the plan is complete writes `report.partial.json` with `complete: false` and
exits with code 3. The reporting run is made once. No seed is redrawn, no section is rerun with
other settings, and nothing is tuned afterwards. If the run cannot be completed in the time
available, the partial result is committed as such and every unfinished cell is reported as not
decided.

Estimated runtime from the timings of the second tuning pass: about 4.5 hours for the sections and
about 15 minutes for the tournament, on two cores.

## 7. Expectations recorded before the run

From tuning seeds only (`TUNING.md`); stated so that the reporting result cannot be read
generously afterwards.

- (b): exogenous rules near nominal in every world, the drift worlds included. Records of rules
  that are eligible in fewer than 91% of worlds will be incomplete.
- (c): undecided; the market grid and the drift stress map were the highest cells on tuning seeds.
- (d): single-test power not at 0.9 of B1 in every cell (about 47 of 64 cells on tuning seeds;
  pooled 0.89 – 0.98). Positive control **not met** for `own`: the planted cell is on a responsive
  column, which the method refuses. `hold` is expected to find it and to fail criterion (b) for
  responsive rules under `drift400`.
- The method is a hedge for exogenous inputs. It does not resolve the conflict of STAT-01 and
  STAT-02 for return-responsive inputs.

## 8. Not in this protocol

Admission (STAT-04), the choice on two-sided promotion (owner), any real data, any change of
`lab.inference`, `lab.evaluate`, `lab.stat02` or the benchmark. The adapter reports runtime
eligibility only.
