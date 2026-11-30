# STAT-03 reporting protocol

Declared and committed, together with the code it describes, before any reporting seed was
evaluated (milestone M4). The freeze is the commit that `report.json` records as
`protocol_commit`; `python -m lab.stat03_run --suite report` refuses to run while the code path,
`lab/stat03_assess.py`, this file or `SEEDS.md` differ from a commit. Synthetic data only;
nothing here is evidence about a market, and nothing activates a policy.

After the freeze: no retuning, no re-run of a unit, no change of a decision rule or of
`lab/stat03_assess.py`. Anything corrected with reporting results in view is "post hoc, not
binding" and needs a new protocol and fresh seeds to count.

## 1. Method under test

`lab.stat03` behind the ICD-H adapter `lab.stat03_engine` (`METHOD_ID` is written into the
result). All constants were chosen on tuning seeds only (`TUNING.md`, `experiments/`,
`tuning.json`, `tuning_path.json`).

**Null hypothesis.** Returns are unpredictable: the expected bar return given everything known
before the bar (prices and every input column up to the previous bar) is one constant. Nothing
is assumed about the volatility. The randomisation test of price-path rules adds that the
conditional law of a return is symmetric about that constant (1.3).

**Estimand.** The timing covariance of the rule in its declared direction: the mean over bars of
(weight known before the bar) × (return of the bar minus the constant), where the weight is the
sum of the centred positions of the decisions that hold the bar. A one-sided test rejects for a
positive (upper tail) or negative (lower tail) covariance. The statistic rescales the weights
(1.2), so it estimates the same sign and tests the same null, with bars of high volatility and
episodes of large weight counted less.

**Inputs.** The class, the weights, the variance path, the batch design and the eligibility of a
trial use the spec and values known before each bar. No statistic uses a return later than the
bar it multiplies, except through the mean of later returns that forward demeaning subtracts
(STAT-01), which is what removes the unknown constant without estimating it from the past.

### 1.1 Class of a rule (`classify`)

| Class | Predicate, evaluated from the spec and the inputs |
|---|---|
| `price_path` | every input of the rule is computed from the target price |
| `responsive` | `lab.stat02.classify` says so (signal, raw input or eligibility mask follow the return of the same or one of the five previous bars by at least max(0.1, 4/√rows); or only some inputs are the price); **or** the extended scan finds a response: changes of the signal, of the eligibility mask or of a raw input correlate with the return, with its absolute value or with its sign at one of the lags 0–59, or with their sum over the latest 5, 10, 20, 40, 80, 160 or 320 bars, by at least max(0.1, 5/√rows) |
| `exogenous` | neither |

A response weaker than the threshold, later than 59 bars and not visible in a window, or of
another form stays unseen. The single test does not depend on the class of a rule that is not a
function of the price path (1.2), so an unseen response changes the cell of a trial, not its
statistic.

### 1.2 Exogenous and responsive rules (`batch_test`)

1. Tranche weights `w` of the bars as in STAT-01 (positions centred by their expanding mean).
2. Rescaled weights: `w` over the root of the exponentially weighted mean of its own earlier
   squares (decay 0.90 per bar), over the causal standard deviation of the return (exponentially
   weighted variance of earlier returns, decay 0.94, each measured from the mean of the returns
   before it), minus the mean of the rescaled weights of the earlier bars.
3. Per-bar terms: rescaled weight × forward-demeaned return.
4. Batches as in STAT-02: batch length max(40, need) bars with `need` from the memory of the
   tranche weights under the drift stress `("stress", 0.01, 0.10)`, at most 40 batches. The
   statistic is the t-statistic of the batch sums; p-values from Student's t with (batches − 1)
   degrees of freedom.
5. Eligible if the trial is per-bar (forward log return, matched exposure, not `linear_wf` or
   plugin), has a varying position, at least 100 valid decisions, and at least `Q_MIN` = 6
   batches of the needed length.

### 1.3 Price-path rules (`recursive_test`)

1. Statistic: the sum of the per-bar terms of 1.2 (steps 1–3) over the root of the sum of their
   squares. No batches, so nothing is designed on the path.
2. Reference law: the statistic on 99 randomised price paths with the rule recomputed on each.
   Scheme `flip` of `lab.stat03.random_steps`: every bar return keeps its distance from the mean
   return of the sample and takes a random sign. **This is exact only if the conditional law of
   a return is symmetric about a constant.** No scheme without that assumption did better on
   tuning seeds: permutation of standardised returns, a GJR recursion regenerated from permuted
   shocks, Mammen weights, size-dependent signs, and the batch test without any randomisation
   were measured and rejected (`TUNING.md`). Item 3 of the assignment is therefore answered by
   the rescaled statistic of step 1, which reduces the distortion under skewed shocks, and by
   measurement: the asymmetric worlds are in the reporting plan and their failures are reported.
3. **A randomised path on which the rule has no test** (no varying position, or fewer than 100
   valid decisions) **is not part of the reference law and is replaced by a further draw.** Up
   to 4 × 99 paths are drawn. The test is therefore conditional on the event that decides
   whether a test is made at all.
4. Eligible if the observed path has a test and 99 reference paths were found. Otherwise the
   trial is not eligible, with the reason `no usable rows`, `fewer than 100 valid decisions`,
   `reference: …` or `price path: a bar without a price …`.
5. `t` is the observed statistic standardised by the mean and standard deviation of its
   reference law; p-values are ranks in the reference law, ties counted against the trial.

### 1.4 Families (`family_test`)

The tiered sign-flip test of `lab.stat02.family_test`, unchanged, with the per-bar terms of 1.2
for every member (price-path members included; `FAMILY_PATHS` = 0). Each member in the tier of
its own batch length (40, 80, 160 … bars, family batch rule `("stress", 0.01, 0.05)`), joint
sign-flip max-statistic inside a tier, level shared between tiers by their number of members. A
member takes part if its tier has 12 batches, it is live in 12 and its weights are spread over
the equivalent of 12. In an undirected family every member is two-sided. With declared
directions, the adapter argument `two_sided` decides whether responsive and price-path members
keep their direction or are tested two-sided; this task measures undirected families only and
does not choose.

### 1.5 Constants

| Constant | Value | Chosen in |
|---|---|---|
| `WEIGHTS` | mode `norm`, weight decay 0.90, volatility decay 0.94, re-centred | e02, e04, e06 |
| `Q_MIN`, `Q_FAMILY` | 6, 12 (STAT-01, unchanged) | e07 |
| batch rules | single `("stress", 0.01, 0.10)`, family `("stress", 0.01, 0.05)` (unchanged) | STAT-01, STAT-02 |
| `SCHEME` | `flip`: signs of the demeaned returns changed at random | e05, e10 (rule of `TUNING.md` section 2), e12 |
| `SINGLE_PATHS`, `FAMILY_PATHS` | 99, 0 | e05, e08 |
| response scan | lags 0–59, windows 5–320, threshold max(0.1, 5/√rows) | e09 |
| `MIN_ROWS` | 100 valid decisions | `lab.sizemap` |

## 2. Seeds

Namespace 124, `numpy.random.default_rng([124, stream, seed])`; blocks in `SEEDS.md`.

| In-namespace seeds | Use |
|---|---|
| 1–9 999 | unit tests |
| 100 000–100 005, 200 000–699 999 | development and `--suite smoke` (block `test`) |
| 1 010 000–1 129 999 | exploratory scripts `experiments/e01`–`e12` (block `tune_scratch`; ranges in `TUNING.md`) |
| 2 000 000–2 379 999 | tuning suite, sections (block `tune_suite`, 20 000 per section) |
| 4 000 000–4 219 999 | tuning suite, tournament cells (block `tune_tournament`, 10 000 per cell) |
| **50 000 000–50 479 999** | **reporting suite, sections**: section `i` (0–23, order of `lab.stat03_run.SECTIONS`) uses 50 000 000 + 20 000 `i` onwards |
| **52 000 000–52 219 999** | **reporting suite, tournament cells**: cell `j` (0–21, order of `CELLS`, then `TOURNAMENT`) uses 52 000 000 + 10 000 `j` onwards |

Generators of other tasks receive the integer 124 000 000 000 + seed. The exact first and last
seed of every unit is written into `report.json` (`units[*].seeds`) and into the assessment.
After the run the reporting ranges are spent.

## 3. Run

    python -m lab.stat03_run --suite report --out docs/lab/results/stat03/report.json
    python -m lab.stat03_run --assess docs/lab/results/stat03/report.json

The run writes a partial `report.json` after every unit, keeps finished units in
`data/stat-03/work/report/` and resumes from them, or from the partial `report.json` itself if
the work directory is gone and the file was written by the same code. Every invocation is
recorded in `report.json` (`invocations`), so an interruption is disclosed by the file itself.
A unit that was interrupted is computed again from its first seed with the same code; no
finished unit is computed twice. Units are run in the order of `lab.stat03_run.RUN_ORDER`
(tournament, power and the cheap sections first); the order changes no seed and no number.
`--assess` writes `measurements.json` (ICD-G), `assessment.json` and `assessment.md` and
simulates nothing. Two cores are assumed; the run is expected to take about twelve to thirteen
hours (from a smoke run of the whole plan on test seeds).

## 4. Units

148 units, 218 900 simulations. Single tests: methods on the same worlds are `s3` (candidate),
`b1` (frozen B1 reference), `i1` (STAT-01 statistic as integrated) and `s2` (frozen STAT-02
candidate; in `path_endo` and `path_market` also `s2flip`, its recursive sign randomisation with
99 paths).

| Section | Worlds | Rules | Rows | Simulations |
|---|---|---|---|---|
| `map` | 7 null worlds of `lab.stress_worlds` | 17 rules that read a column × 4 horizons | 700, 1 200, 2 500, 4 000 | 2 600 |
| `map_weak` | `weak`, `endo` (`lab.stat02_worlds`) | every column raw and z90 × 4 horizons | the same | 2 600 |
| `map_market` | BENCH-01 market without and with regime drift | column rules of `market_class` | 700, 2 500 | 2 600 |
| `map_resp` | `resp`, `respa` (`lab.stat03_worlds`, truth recorded) | 29 columns raw and z90, one rule with a responsive eligibility mask, horizons 7, 28, 90 | 700, 2 500 | 2 200 |
| `power` | `lab.worlds` `linear` at signal-to-noise 0, 0.06, 0.12 | f2 raw and z90 × 4 horizons | 4 sizes | 2 000 |
| `path_stress`, `path_lab`, `path_endo`, `path_market` | `garch`; `null_garch` (probe A); `endo`; BENCH-01 market | trend, momentum, two dip rules × horizons 7, 28, 90 | 700, 2 500 | 2 200 |
| `path_asym` | `skew`, `lev`, `svjump` (`lab.stat03_worlds`) | the same | 700, 2 500 | 2 200 |
| `path_power` | `ar`, `drift400` (price rules are true there) | the same | 700, 2 500 | 300 |
| `path_more_stress`, `_lab`, `_endo`, `_market`, `_asym` (supplements) | the seven null worlds of the `path_*` sections | `dip_rank365` × horizons 7, 28, 90, method `s3` only | 700 | 1 200 |

**Supplements.** On tuning seeds `dip_rank365` had a test on 65–73% of the observed 700-row
paths, so 2 200 simulations cannot give 2 000 eligible ones. Its 700-row measurements get 1 200
further simulations on the seeds of five sections of their own, with worlds generated exactly
as in the parent section. The assessment adds the counts of a supplement to the record of the
same world, rule, horizon, rows and class (3 400 simulations seen); a supplement never forms a
record of its own. This was fixed before any reporting seed was drawn.

Families. Designs: `s3` (candidate) and `tier` (frozen STAT-02) in every cell; `b1` and `i1` in
`family_null` and `family_power`; `s3_refuse` (responsive members take no part) in
`family_power`.

| Section | Worlds | Family | Rows | Searches |
|---|---|---|---|---|
| `family_null` | 6 null worlds of `lab.worlds` | grid of 102 | 2 500 | 2 000 |
| `family_power` | 8 effect worlds × signal-to-noise 0.06, 0.12 | grid | 2 500 | 500 |
| `family_slow_level`, `family_slow_grid` | 7 probe-B settings | level family of 48; grid | as probe B | 2 000 |
| `family_map` | 7 stress nulls | 88 feature rules of the stress map | 700, 2 500 | 2 000 |
| `family_flip` | `indep`, `garch` | price rules beside exogenous and responsive ones | 2 500 | 2 000 |
| `family_resp` | `weak`, `endo` | every rule of the world | 700, 2 500 | 2 000 |
| `family_panel` | `resp`, `respa` | every rule of the response panel at horizons 7, 28 | 700, 2 500 | 2 000 |
| `cells` | 12 null, trap, control and boundary family cells of the BENCH-01 tournament | as the cell declares | as the cell | 2 000 |

Tournament harness (`lab.tournament.run_cell`), truth from the planted effect. Pipelines:
`baseline` (B1), `i1_candidate`, `lab.stat02:pipeline`, `lab.stat03:pipeline`,
`lab.stat03:pipeline_refuse`.

| Cells | Worlds |
|---|---|
| `effect/linear@3` (positive control), `effect/linear@1`, `@0.5`, `@0.2`, `effect/threshold@1`, `effect/single_regime@1`, `effect/conditional@1` | 500 |
| three decoy cells (`baseline`, `lab.stat02:pipeline`, `lab.stat03:pipeline` only) | 2 000 |

## 5. Decision rules

Applied by `lab/stat03_assess.py` to `report.json`; prose never overrides its output.

**(b) Single tests.** One record per (world, rule, horizon, rows, assigned class). A simulation
in which the classifier assigned another class goes to the record of that class; it is never
dropped. `seen` = `eligible` + dropped; a dropped simulation is counted under its reason and
never counts as a pass. For a record whose rule is a true null:

- `incomplete` if it has fewer than 2 000 eligible simulations;
- `valid` if it is complete, the upper end of the two-sided 95% Wilson interval of each
  one-sided 5% rejection rate is at most 7.5%, and the absolute mean t is at most 0.1;
- `failed` otherwise.

Only `valid` records are claimed. Criterion (b) is reported per class, per world and per pair
(true class, assigned class). It is "met" for the method as a whole only if every record of a
true null is complete and valid; otherwise it is "not met", and the valid records are the
domain that is claimed. An incomplete record is not claimed and not counted as a failure of
the statistic: it says that the trial is refused or split between classes too often to be
measured with this plan.

**(c) Families.** For a family record in which every member is a true null: `too_few` below
2 000 searches; `holds` if the upper Wilson bound of the any-false rate is at most 7.5% at 5%
and at most 15% at 10%; else `failed`. Rates are over all searches seen. Coverage is the mean
share of members that took part: `refused` below 10%, `partial` below 50%, else `tested`. A cell
is `calibrated` only if it holds and is tested; a cell that holds because its members were
refused is reported as `refused`, one in between as `holds, partly refused`. Criterion (c) is
"met" only if no cell is `failed` or `too_few`. Probe A cells are the 24 records of `path_lab`;
probe B cells are the 14 records of `family_slow_*` and the 8 tournament cells with `/B/` in
their id. Each is reported as valid or calibrated, as refused or incomplete with the reasons
the test gave, or as failed.

**(d) Power.** Single tests: for each of the 64 cells of `power` at signal-to-noise 0.06 and
0.12, unconditional one-sided 5% rejection in the planted direction (eligible and rejected, over
all simulations) against `b1`; the cell is met if it reaches 0.90 of the rate of `b1` (a cell in
which `b1` never rejects is met by any rate). Families: the same with "a true member promoted
at 10%" for the 16 cells of `family_power`. Criterion (d) is "met" only if every cell is met;
otherwise the loss is quantified per cell in the assessment. Positive control:
`effect/linear@3`, share of worlds with a true claim at the pipeline's own level, met above
0.80, reported with its Wilson interval for `lab.stat03:pipeline` and for
`lab.stat03:pipeline_refuse`.

**Readings R1 and R2.** `lab.stat03:pipeline` admits responsive members to the two-sided test
of an undirected family: the number for R2. Under R1 (one-sided evidence only) a responsive
member may be promoted only where its one-sided test is validated: `lab.stat03:pipeline_refuse`
is the number for R1 while the cells of the planted column are not validated, and the number of
`lab.stat03:pipeline` applies to R1 only if they are and STAT-04 admits them. The assessment
prints both numbers side by side and the criterion (b) status of the rules of the planted
column (`flow`, world `market`, 2 500 rows) in `map_market`. No choice is made.

**(e)** `tests/test_lab_stat03.py`: one missing price bar changes a batch trial locally and
fails a price-path trial loudly.

**(f)** Section 2 and `report.json`.

## 6. Incomplete, dropped and misclassified simulations

- An interrupted run is resumed; the final `report.json` must have `complete: true`. Units
  missing from an incomplete file are reported as not measured.
- No simulation count is adapted to results. A record that ends below 2 000 eligible
  simulations is `incomplete`.
- Dropped simulations: `no usable rows`, `fewer than 100 valid decisions`, `effective sample`,
  `path`, `reference`, `price path`. They are in `dropped` of every record.
- Misclassified simulations: section 5 (b). The assessment reports, per world and rule, the
  share of simulations classed `responsive` by this classifier and by that of STAT-02.

## 7. Expectations written down before the run (from tuning seeds)

- Exogenous rules: `s3` holds criterion (b) where it is eligible in at least 95% of
  simulations (tuning, pooled: 5.0% / 5.0%, mean t +0.005); a few slow level and volatility
  rules under drift regimes are expected at 6–7% in one tail, as for STAT-02.
- Responsive rules: `s3` is expected valid in most cells where nearly every simulation is
  eligible (tuning, pooled: 4.7% / 5.2%, mean t −0.007, against 4.3% / 5.9%, −0.040 for `s2`).
  **Slow responsive rules, whose memory is near the eligibility limit, are expected to fail or
  to be incomplete**: a rule is eligible on the paths where its weights switched often, and on
  those paths a rule that follows the price has lost (tuning: absolute mean t up to 0.6 where
  fewer than 80% of simulations are eligible). This is not repaired. Responsive rules of the BENCH-01
  market are expected skewed to the lower tail (tuning: 3.2–3.4% / 5.4–6.7%), so some of the
  cells of the planted column may fail.
- Many records are expected `incomplete` only because a rule is split between two assigned
  classes: a weak response is detected in part of the datasets.
- Price-path rules: near nominal in the symmetric worlds and in the market, `skew`, `lev` and
  `svjump`. In `endo` records at 2 500 rows are expected to fail (tuning: mean t between −0.18
  and +0.17 on one set of 300 worlds, between −0.03 and +0.03 on another).
- Families: every null cell is expected inside the bound for `s3`; families at 700 rows and
  slow level families are expected `refused` or `holds, partly refused`.
- Power: `s3` is expected above B1 from 1 200 rows on and near 0.88–0.92 of B1 at 700 rows,
  so criterion (d) is expected "not met" in part of the 700-row cells.
- Positive control: expected above 80% for `lab.stat03:pipeline` (tuning 95%) and 0% for
  `lab.stat03:pipeline_refuse`.

## 8. Deviations

None at the freeze. Deviations after it are recorded in `REPORT.md` and in the handoff.
