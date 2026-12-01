# STAT-03 report: inference method, measured on fresh seeds

Synthetic worlds only. Nothing here is evidence about a market, activates a policy or chooses
between the readings R1 and R2 of the open owner decision. Every number below is copied from
`assessment.md` / `assessment.json` (criteria; built by `python -m lab.stat03_run --assess`) or
from `report_tables.md` (descriptive groupings; built by `python -m lab.stat03_report`). Where
this text and those files differ, the files are right.

- Method `stat03/45b5838ef7e0`, code `0799859f7424a0d6…`.
- Protocol and code frozen at `cd6303cbcc08a51f96e36d17afa8c5abdcbe5d86` (`PROTOCOL.md`), before
  the first reporting seed.
- Reporting seeds, namespace 124: 50 000 000–50 479 999 (sections) and 52 000 000–52 219 999
  (tournament cells), the first 300–2 600 seeds of each block; exact ranges per unit in
  `report.json`. Now spent. Tuning seeds (`TUNING.md`) are disjoint from them.
- 148 units, 218 900 simulations, 10.8 hours of unit time on two cores, two invocations (one
  interruption, section 8).

**This is not acceptance.** The coordinator re-measures on seeds no worker has seen.

## 1. Result in one table

| Criterion | Result | Met |
|---|---|---|
| (b) single tests, every measurement of a true null complete and valid | 2 114 of 5 205 records valid, 87 failed, 3 004 incomplete | **not met** for the method as a whole; the 2 114 valid records are the claimed domain |
| (c) families, 56 null cells | 20 calibrated, 10 hold with part of the members refused, 25 refused, **1 failed** | **not met** |
| (c) probes A and B | probe A: 24 of 24 valid; probe B: 22 of 22 hold (8 calibrated, 2 partly refused, 12 refused) | every cell valid or refused |
| (d) power against B1, single tests | 57 of 64 cells reach 90% of B1; the 7 others are at 700 rows | **not met** |
| (d) power against B1, families | 12 of 16 cells | **not met** |
| (d) positive control, reading R2 | 94.6% [92.3, 96.3] of 500 worlds | met |
| (d) positive control, reading R1 with responsive members refused | 0.0% [0.0, 0.8] of 500 worlds | not met |
| (e) one missing price bar | unit tests: a batch trial changes locally, a price-path trial fails loudly | met (tests, not a measurement) |
| (f) seeds disjoint and listed | `SEEDS.md`, `PROTOCOL.md` section 2, `report.json` | met |

## 2. Criterion (b): single tests

Records are (world, rule, horizon, rows, assigned class); only records of true nulls count.

| Assigned class | Valid | Failed | Incomplete | Worst tail among complete records | Worst abs. mean t |
|---|---|---|---|---|---|
| exogenous | 1 150 | 8 | 868 | 6.9% | 0.09 |
| responsive | 803 | 72 | 2 136 | 10.5% | 0.27 |
| price_path | 161 | 7 | 0 | 7.6% | 0.13 |

| True class -> assigned class | Valid | Failed | Incomplete |
|---|---|---|---|
| exogenous -> exogenous | 1 039 | 7 | 382 |
| exogenous -> responsive | 0 | 0 | 1 318 |
| responsive -> exogenous (response not detected) | 111 | 1 | 486 |
| responsive -> responsive | 803 | 72 | 818 |
| price_path -> price_path | 161 | 7 | 0 |

**Exogenous rules.** 1 150 of 1 158 complete records are valid. The 8 failures are one tail
between 6.5% and 6.9% with a Wilson bound just above 7.5%; no mean t exceeds 0.09. Five of them
are one slow rule (`x98_raw`) in the drift-regime world `drift400`.

**Responsive rules (item 1).** 803 of 875 complete records are valid: for the first time a
one-sided test of return-responsive rules holds criterion (b) in a majority of the cells where
it can be measured. It does not hold in all of them. The 72 failures are concentrated:

| World | Failed / complete | Mostly |
|---|---|---|
| `drift400`, `drift100`, `drift700`, `drift1400` (drift regimes) | 21 / 49, 8 / 50, 8 / 50, 6 / 49 | slow feedback columns `fb98`, `fb90`, `fb995` (worst tail 8.4%, mean t 0.14) |
| `endo` (skewed shocks, asymmetric volatility) | 18 / 112 | `ma200_z90`, `lag3`, `cum`, `absr` (worst tail 10.5%, mean t 0.27) |
| `garch`, `indep` | 5 / 53, 1 / 50 | `value_low` |
| `weak`, `resp`, `respa` | 3 / 145, 1 / 148, 1 / 145 | single cells |
| BENCH-01 market, with and without drift regimes | 0 / 14, 0 / 4 | – |

This is the limit written down before the run (`PROTOCOL.md` section 7): slow responsive rules
near the eligibility limit, and `endo`. It is not repaired.

**Why 3 004 records are incomplete** (`report_tables.md` section 7). A record needs 2 000
eligible simulations of its own.

- 2 141 records hold less than 80% of the simulations of their rule because the classifier put
  the rule in two classes: an exogenous rule called responsive in 1–4% of datasets, or a weak
  response detected in part of them. These are unmeasured cells, not failures of the statistic.
- 863 records hold their rule and the method refused too many simulations (fewer than six
  batches of the needed length): slow rules on short samples.
- All 64 records of the null world `linear` (the power section at signal-to-noise 0) are among
  them: that section has exactly 2 000 simulations, so any refusal leaves a record below 2 000.
  This is a weakness of the frozen plan, not corrected.

Simulations of the candidate: batch test 8 374 400 seen, 7 113 914 eligible, dropped 1 074 059
(`effective sample`), 182 619 (`no usable rows`), 3 808 (`fewer than 100 valid decisions`);
price-path test 409 200 seen, 384 777 eligible, dropped 23 908 (`no usable rows`) and 515
(`reference`). No dropped simulation counts as a pass.

## 3. Items 2–4 of the assignment

**Item 2, responses the classifier does not see** (`report_tables.md` sections 1–3; response
panel `resp`, 6 600 simulations per row).

| Response of the column | Rows | Classed responsive, this classifier | STAT-02 classifier |
|---|---|---|---|
| linear, lag 10, strength 0.2 | 700 / 2 500 | 44.7% / 100.0% | 2.9% / 1.5% |
| linear, lag 40, strength 0.2 | 700 / 2 500 | 42.1% / 100.0% | 2.9% / 1.5% |
| linear, lag 10, strength 0.1 | 700 / 2 500 | 3.4% / 37.7% | 3.0% / 1.5% |
| linear, lag 40, strength 0.1 | 700 / 2 500 | 3.2% / 38.3% | 2.9% / 1.5% |
| to the volatility (`volm`) | 700 / 2 500 | 64.4% / 98.9% | 3.1% / 1.5% |
| to the size of the return (`size`) | 700 / 2 500 | 100% / 100% | 6.0% / 3.2% |
| sign, threshold, eligibility mask | both | 99.4–100% | 99.4–100% |
| none (exogenous `e90`, `e995`): false "responsive" | 700 / 2 500 | 2.9% / 1.5% | 2.9% / 1.5% |

Delayed responses of strength 0.2 and size- or volatility-mediated responses are now detected;
the false-responsive rate on exogenous columns is the one of STAT-02 (0–4.4% over all worlds).
**What remains undetectable**: a response of strength 0.1 at 700 rows, and anything beyond 59
bars that no window shows. Its effect is bounded by the row "responsive -> exogenous" above:
of 112 complete records in which a true response went undetected, 111 are valid and one fails
(lower tail 6.5%, mean t −0.03); the worst tail is 6.5% and the worst mean t 0.09. The reason
is the design: both classes get the same statistic, so an undetected response changes the cell
of a trial, not its test. STAT-02 on the same worlds fails 13 of 378 such records.

**Item 3, asymmetric returns.** No randomisation without conditional symmetry was found
(`TUNING.md`: five alternatives measured and rejected). What was frozen is sign flips with the
rescaled statistic. Price-path records of the candidate, 24 per world:

| World | Valid | Failed | Worst tail | Worst abs. mean t |
|---|---|---|---|---|
| `garch`, `null_garch` (symmetric) | 24, 24 | 0, 0 | 5.6%, 5.5% | 0.04, 0.04 |
| BENCH-01 market | 24 | 0 | 5.7% | 0.03 |
| `lev` (asymmetric volatility), `svjump` (leverage and jumps) | 24, 24 | 0, 0 | 5.9%, 6.3% | 0.03, 0.04 |
| `skew` (skewed shocks) | 22 | 2 | 6.9% | 0.07 |
| `endo` (skewed shocks and asymmetric volatility) | 19 | 5 | 7.6% | 0.13 |

**Item 3 is not closed**: the test fails where shocks are skewed, in 7 of 168 records, all of
them dip rules with an upper tail of 6.0–7.6% and a mean t of +0.04 to +0.13. On the same worlds
the frozen STAT-02 randomisation has 9 valid, 9 failed and 30 incomplete records of 48, and the
STAT-02 batch statistic 10 valid of 168.

**Item 4, usable simulations.** A randomised path on which the rule has no test is replaced by
a further draw, so the test is conditional on having a test; the trial is not eligible if 99
reference paths are not found (515 of 409 200). With the supplementary simulations fixed in
the protocol, **all 168 price-path records reached 2 000 eligible simulations** (2 163–2 554 in
probe A); STAT-02 had 74 of 110 below.

## 4. Criterion (c): families

56 cells in which every member is a true null, 2 000 searches each, candidate `s3`:

| Section | Calibrated | Holds, partly refused | Refused | Failed |
|---|---|---|---|---|
| `family_null` (6 null worlds, grid of 102) | 6 | | | |
| `family_slow_grid` (probe B, grid) | 7 | | | |
| `family_slow_level` (probe B, level family of 48) | | 1 | 6 | |
| `family_map` (88 rules of the stress map, 700 / 2 500 rows) | | 7 | 7 | |
| `family_flip` (price rules beside others) | 2 | | | |
| `family_resp` (`weak`, `endo`) | | 1 | 2 | **1** |
| `family_panel` (response panel) | 2 | | 2 | |
| tournament null, trap, control and boundary cells | 3 | 1 | 8 | |

- Any-false rate at 5% over all 56 cells: 0.6–6.4%; in the 20 calibrated cells 3.6–5.6%.
- **The failed cell**: every rule of `endo` at 2 500 rows, 6.35% [5.36, 7.505] at 5% (10.1% at
  10%), 16.6 of 48 members admitted. The Wilson bound exceeds 7.5% in the third decimal; it is
  reported as failed. The frozen STAT-02 test fails the same cell at 7.0% [5.96, 8.20].
- **Item 5.** Of the cell kinds STAT-02 failed, the stress map (`garch`, `drift400`) and the price mix hold
  (3.8–5.0% where `tier` has 4.7–6.0% on these seeds); `endo` at 2 500 rows is improved and
  still fails. The cause was not isolated beyond that: the cell is the one whose members are
  the responsive rules of section 2 that fail singly.
- **Refused is not calibrated.** 25 cells hold their level with fewer than 10% of members
  admitted: all families at 700 rows and the slow level families, which cannot form twelve
  independent batches. They are reported as refused. No test for them is offered.
- `family_null`: `b1` and `i1` are calibrated in the same 6 cells (`b1` 4.6–5.4% at 5%).
- Decoy cells of the tournament (2 000 worlds, own level 10%): false claim 9.0–10.6% for
  `lab.stat03:pipeline`, 8.9–9.9% for `lab.stat02:pipeline`, 9.5–11.8% for B1.

## 5. Criterion (d): power

One-sided 5% rejection in the planted direction over all simulations, `linear`, 64 cells:

| Rows | `s3` cells at 90% of B1 or more | Lowest ratio | `s2` | `i1` |
|---|---|---|---|---|
| 700 | 9 of 16 | 0.77 | 0 of 16 (0.59) | 0 of 16 (0.27) |
| 1 200 | 16 of 16 | 0.93 | 6 of 16 (0.74) | 5 of 16 (0.75) |
| 2 500 | 16 of 16 | 1.01 | 14 of 16 (0.89) | 15 of 16 (0.89) |
| 4 000 | 16 of 16 | 1.00 | 16 of 16 (0.93) | 16 of 16 (0.93) |

The loss, quantified: seven cells at 700 rows, ratios 0.77–0.90 (for example 29.5% against
33.1%, 52.3% against 63.4%). The argument: at 700 rows the candidate refuses part of the
trials (fewer than six batches) and B1 refuses none, while B1 is not valid for responsive rules
(section 6). From 1 200 rows on there is no loss.

Families, a true member promoted at 10%, 16 cells of 500 searches: `s3` 12 of 16 (`tier` 11,
`i1` 7, `s3_refuse` 14). The four below 90% of B1: `delayed` 0.69 and 0.899 (16.4% against
23.8%; 76.4% against 85.0%), `missing@0.06` 0.80, `regime@0.06` 0.80.

**Positive control** (`effect/linear@3`, 500 worlds, share with a true claim; planted column
`flow`, which responds to returns):

| Pipeline | Found | Reading |
|---|---|---|
| `lab.stat03:pipeline` (responsive members in a two-sided family test) | 94.6% [92.3, 96.3] | **R2** |
| `lab.stat03:pipeline_refuse` (responsive members take no part) | 0.0% [0.0, 0.8] | **R1** while no one-sided test of the planted column is admitted |
| B1 `baseline` | 92.2% [89.5, 94.2] | |
| `lab.stat02:pipeline` | 91.8% [89.1, 93.9] | |
| `i1_candidate` | 0.0% [0.0, 0.8] | |

For the decision, without making it: the two rules of the planted column measured as single
tests (`flow raw>0`, `flow z90>0`, horizon 28, 2 500 rows, world `market`) are **valid** under
criterion (b) in this run. Under R1 a responsive member can therefore have validated one-sided
evidence in this cell, if STAT-04 admits it. A positive control with a directed, one-sided
family test was not measured, so this run gives no R1 number between 0.0% and 94.6%.

## 6. Comparators on the same fresh worlds

Criterion (b), valid / failed / incomplete (STAT-02 under its own classifier):

| Method | exogenous | responsive | price_path |
|---|---|---|---|
| `s3` (candidate) | 1 150 / 8 / 868 | 803 / 72 / 2 136 | 161 / 7 / 0 |
| `s2` (frozen STAT-02), **independent re-measurement** | 1 402 / 23 / 903 | 356 / 319 / 2 324 | 10 / 60 / 98 |
| `s2flip` (STAT-02 recursive randomisation, `endo` and market) | – | – | 9 / 9 / 30 |
| `i1` (STAT-01 statistic) | 1 061 / 5 / 960 | 185 / 10 / 2 816 | 0 / 0 / 168 |
| `b1` (B1 reference) | 1 251 / 292 / 483 | 414 / 787 / 1 810 | 0 / 147 / 21 |

Worst absolute mean t among complete records: `s3` 0.09 / 0.27 / 0.13; `s2` 0.15 / 0.42 / 0.45;
`b1` 0.09 / 0.91 / 0.84. The STAT-02 re-measurement agrees with its own report: it is valid for
exogenous rules and fails about half of its complete responsive records.

## 7. Cost

| Test | Seconds | Recomputations of the rule |
|---|---|---|
| batch test `s3` (`s2`, `b1`, `i1`) | 0.0006 (0.00006–0.0002) | 0 |
| price-path test `s3` | 0.043 | 123.9 (99 reference paths plus replacements) |
| price-path test `s2flip` | 0.028 | 99 |
| family of 102, 2 500 rows: `s3` / `tier` / `b1` | 0.22 / 0.09 / 0.07 per search | 0 |

Every method was run at least 2 000 times per cell in this run.

## 8. Against the expectations written before the run, and deviations

Expectations of `PROTOCOL.md` section 7: exogenous rules held as expected. Responsive rules
held in most measurable cells and failed for slow rules under drift regimes and in `endo`, as
expected; the market cells expected at risk did not fail. Price rules failed in `endo` as
expected and, not expected, in two records of `skew`. Families: one cell failed where none was
expected. Power at 700 rows and both positive-control numbers were as expected.

Deviations after the freeze:

1. **Interrupted run.** The first invocation finished 78 units and was killed when the sandbox
   was suspended at the end of a session turn (02:56 UTC, 1 December 2026); the second resumed
   from the saved units at 07:41 UTC and finished the other 70. No finished unit was computed
   twice. The second invocation records the head `b7ed70a`, a later commit that changed only
   the handoff and the partial `report.json`; the code hash is the frozen one.
2. **Partial `report.json` was committed seven times** as a checkpoint before the run was
   complete. It was not assessed until `complete: true`.
3. **`lab/stat03_report.py` was added after the freeze**, while the run was in progress and
   before any reporting number had been looked at. It decides nothing, uses the frozen status
   functions unchanged and is outside the frozen code path.
4. No unit was re-run, no constant, rule or assessment script was changed.

## 9. What this method is and is not good for

- Usable, on this evidence: one-sided and two-sided single tests of exogenous rules; one-sided
  tests of responsive rules that are eligible in nearly every dataset, outside drift regimes
  and outside skewed returns with asymmetric volatility; price-path rules where returns are
  not skewed; undirected families of 102 at 2 500 rows.
- Refused, with a predicate that can be evaluated from the spec and the inputs: trials with
  fewer than six batches of the needed length; families at 700 rows and slow level families
  (fewer than twelve batches); a price-path rule without 99 reference paths or with a missing
  price bar.
- Not validated: slow responsive rules; anything in a world like `endo`; one family cell.
- Open, for the owner: R1 or R2 (section 5).
