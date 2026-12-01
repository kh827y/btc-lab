# STAT-03 handoff — inference method

Branch `dev/stat-03`, created from BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f` (verified with
`git rev-parse HEAD` before the first change). Single agent, no subagents, synthetic data only.
Policy v6 stays active; nothing here authorises research on real outcomes, and a green synthetic
result is not market evidence. Draft pull request: #71 into `integration/p1-prep`, never merged
by the worker.

**State: all six milestones are done. The method is frozen and measured on fresh seeds.
Criteria (b), (c) and (d) are NOT met for the method as a whole; a narrower domain is valid and
everything outside it is refused or reported as failed. The reporting run is not acceptance.**

## Milestones

| Milestone | State | Commit |
|---|---|---|
| Seed declaration, before any draw | done | `d4684fa` |
| M1 baseline: environment, full suite, STAT-02 tests, declared STAT-02 tuning cells reproduced | done | `a953ed3` |
| M2 methods for items 1–3 on tuning seeds | done (`TUNING.md`) | `8f9fae0` (work in `56014d8`, `62bc217`, `9adc707`, `66e400e`) |
| M3 family test and power on tuning seeds | done (`TUNING.md` section 3) | `ccfc578` |
| M4 candidate frozen: code, `PROTOCOL.md`, reporting plan | done, before any reporting seed | `cd6303c` (`cd6303cbcc08a51f96e36d17afa8c5abdcbe5d86`) |
| M5 reporting run, `measurements.json`, assessment | done: 148 units, `complete: true`, two invocations | `d5d15c2` |
| M6 `REPORT.md` checked against the result files; integration notes; handoff | done | `69d51c0` and the commit that adds this text |

## Acceptance criteria (reporting seeds; numbers from `assessment.json`)

| Criterion | Result | Met |
|---|---|---|
| (b) single tests: Wilson upper bound of each one-sided 5% tail ≤ 7.5% on ≥ 2 000 eligible simulations, abs. mean t ≤ 0.1 | 5 205 records of true nulls: 2 114 valid, 87 failed, 3 004 incomplete. Exogenous 1 150 / 8 / 868; responsive 803 / 72 / 2 136; price path 161 / 7 / 0 | **not met** as a whole; the 2 114 valid records are the claimed domain |
| (c) family any-false rate, bound ≤ 7.5% at 5% and ≤ 15% at 10%, ≥ 2 000 searches | 56 null cells: 20 calibrated, 10 hold with part of the members refused, 25 refused, 1 failed (`endo` columns, 2 500 rows: 6.35% [5.36, 7.505]) | **not met** |
| (c) every cell of probes A and B valid or refused | probe A 24 of 24 valid; probe B 22 of 22 hold (8 calibrated, 2 partly refused, 12 refused) | met |
| (d) power ≥ 90% of B1 at signal-to-noise 0.06 and 0.12 | single tests 57 of 64 cells (the 7 others at 700 rows, ratios 0.77–0.90); families 12 of 16 | **not met**; loss quantified in `REPORT.md` section 5 |
| (d) positive control > 80%, reading R2 (`lab.stat03:pipeline`) | 94.6% [92.3, 96.3] of 500 worlds | met |
| (d) positive control, reading R1 with responsive members refused (`lab.stat03:pipeline_refuse`) | 0.0% [0.0, 0.8] of 500 worlds | not met |
| (e) one missing price bar is local or loud | unit tests | met (tests) |
| (f) tuning and reporting seeds disjoint and listed | below | met |

R1 and R2 are reported side by side; no choice was made. The two single-test cells of the
planted column measured in this run are valid, so under R1 the outcome depends on whether
STAT-04 admits them; a directed family test was not measured (`REPORT.md` section 5).

Items of the assignment: 1 partly closed (responsive rules valid in 803 of 875 complete records;
slow rules under drift regimes and `endo` fail); 2 closed for delayed, size- and
volatility-mediated responses of strength 0.2 and above, with the residual distortion bounded
(111 of 112 complete undetected-response records valid); **3 not closed** (no randomisation
without conditional symmetry; 7 of 168 price-path records fail, in `endo` and `skew`); 4 closed
(all 168 price-path records have at least 2 000 eligible simulations); 5 partly (one family cell
still fails; refused families reported as refused); 6 done.

## Files

| File | Content |
|---|---|
| `lab/stat03.py` | seed blocks and streams; classifier scan; rescaled weights; batch test; randomisation schemes; recursive test; family test; tournament pipelines |
| `lab/stat03_engine.py` | ICD-H adapter, `METHOD_ID` `stat03/45b5838ef7e0` |
| `lab/stat03_worlds.py` | worlds with recorded truth: `resp`, `respa`, `skew`, `lev`, `svjump` |
| `lab/stat03_run.py` | `--baseline`, suites `tune` / `smoke` / `report` (resumable), `--assess` |
| `lab/stat03_assess.py` | decision rule of every criterion; writes `measurements.json`, `assessment.json`, `assessment.md` |
| `lab/stat03_report.py` | descriptive tables (`report_tables.md`); decides nothing |
| `tests/test_lab_stat03.py` | 54 tests |
| `docs/lab/results/stat03/REPORT.md` | the report |
| `docs/lab/results/stat03/report.json` | full reporting run (code `0799859f7424a0d6…`, protocol commit `cd6303c`) |
| `docs/lab/results/stat03/measurements.json` | ICD-G measurement file of the candidate |
| `docs/lab/results/stat03/assessment.json`, `assessment.md`, `report_tables.md` | criteria and tables, built from `report.json` |
| `docs/lab/results/stat03/PROTOCOL.md`, `SEEDS.md`, `TUNING.md`, `INTEGRATION.md` | frozen protocol, seed declaration, tuning record, integration notes |
| `docs/lab/results/stat03/baseline.json`, `tuning*.json`, `tuning*_assessment.*` | M1 reproduction; tuning suite (code `3812a408…`, commit `9adc707`) |
| `docs/lab/results/stat03/experiments/` | `e01`–`e13` with outputs (`e11` has no output: stopped, not repeated) |

Every committed result file names the code that produced it (`code_sha256`).

## Seeds (namespace 124) — all listed ranges are spent

| Range (in-namespace) | Use |
|---|---|
| 1–9 999 | unit tests |
| 100 000–100 005; inside 200 000–699 999 | development and `--suite smoke` |
| 1 010 000–1 010 399, 1 020 000–1 020 399, 1 030 000–1 030 399, 1 040 000–1 041 999, 1 050 000–1 050 299, 1 060 000–1 060 999, 1 070 000–1 070 999, 1 080 000–1 080 599, 1 090 000–1 090 299, 1 110 000–1 110 999 (stopped, no output), 1 120 000–1 120 999 | `e01`–`e12` (block `tune_scratch`) |
| 2 000 000–2 360 249 (the first 75–300 seeds of each 20 000-block), 4 000 000–4 210 049 (the first 50–150 of each 10 000-block) | tuning suite; exact ranges in `tuning.json`, `tuning_path.json` |
| **50 000 000–50 479 999** (the first 300–2 600 seeds of each of 24 blocks of 20 000) and **52 000 000–52 219 999** (the first 500–2 000 of each of 22 blocks of 10 000) | **reporting suite**; exact ranges in `report.json` (`units[*].seeds`) |
| 121 020 000–121 020 599, 121 030 000–121 030 999, 121 060 000–121 060 399 (namespace 121) | M1 reproduction, decides nothing; were spent before this task |

Not drawn: 5 000 000–49 999 999, 53 000 000 and above, namespace 130, any other namespace.

## Commands, results, runtimes (two cores)

| Command | Result | Runtime |
|---|---|---|
| `python -m unittest discover -s tests` at BASE | 970 tests: 967 pass, 2 fail, 1 skipped (the baseline of COMMON.md section 2) | 344 s |
| `python -m lab.stat03_run --baseline --out docs/lab/results/stat03/baseline.json` | 19 194 of 19 215 shared numbers equal to `docs/lab/results/stat02/tuning_v1.json`; the 21 others are `methods.flip.sum_q`, redefined by STAT-02 itself between `d7c3007` and `b56df2a` | 312 s |
| tuning suite (`TUNING.md` section 3) | `tuning_path.json`, `tuning.json` complete | 73 min, about 75 min |
| `python -m lab.stat03_run --suite smoke --scale 0.01 --out data/stat-03/work/smoke.json` | whole reporting plan on test seeds, 148 units | 14 min |
| `python -m unittest tests.test_lab_stat02 tests.test_lab_stat03` | 95 tests (41 + 54), all pass, none skipped | 31 s |
| `python -m lab.stat03_run --suite report --out docs/lab/results/stat03/report.json` | 148 units, `complete: true`, 2 invocations | 12 470 s + 26 416 s (10.8 h) |
| `python -m lab.stat03_run --assess docs/lab/results/stat03/report.json` | `measurements.json`, `assessment.json`, `assessment.md`; run twice, byte-identical | 5 s |
| `python -m lab.stat03_report docs/lab/results/stat03/report.json` | `report_tables.md`; byte-identical on repetition | 3 s |
| `python -m unittest discover -s tests` at `69d51c0` | **1 024 tests: 1 021 pass, 2 fail, 1 skipped.** The 2 failures and the skip are exactly those of the baseline (`test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided`, `test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`; skip `test_lab_adaptive.GuidanceTest.test_committed_results_were_produced_by_this_code`). The 54 added tests are those of this task; no other failure, error or skip | 238 s |

`git diff --name-only 95514f61bb82d6013dbfe18a4655c6a8d494901f..HEAD` (owned paths only):

    docs/lab/handoffs/STAT-03.md
    docs/lab/results/stat03/INTEGRATION.md
    docs/lab/results/stat03/PROTOCOL.md
    docs/lab/results/stat03/REPORT.md
    docs/lab/results/stat03/SEEDS.md
    docs/lab/results/stat03/TUNING.md
    docs/lab/results/stat03/assessment.json
    docs/lab/results/stat03/assessment.md
    docs/lab/results/stat03/baseline.json
    docs/lab/results/stat03/experiments/common.py
    docs/lab/results/stat03/experiments/e01_clock.out.txt
    docs/lab/results/stat03/experiments/e01_clock.py
    docs/lab/results/stat03/experiments/e02_scaled.out.txt
    docs/lab/results/stat03/experiments/e02_scaled.py
    docs/lab/results/stat03/experiments/e03_power_selection.out.txt
    docs/lab/results/stat03/experiments/e03_power_selection.py
    docs/lab/results/stat03/experiments/e04_scaled_2000.out.txt
    docs/lab/results/stat03/experiments/e04_scaled_2000.py
    docs/lab/results/stat03/experiments/e05_schemes.out.txt
    docs/lab/results/stat03/experiments/e05_schemes.py
    docs/lab/results/stat03/experiments/e05_schemes_signs.out.txt
    docs/lab/results/stat03/experiments/e06_centred.out.txt
    docs/lab/results/stat03/experiments/e06_centred.py
    docs/lab/results/stat03/experiments/e07_batches.out.txt
    docs/lab/results/stat03/experiments/e07_batches.py
    docs/lab/results/stat03/experiments/e08_family.out.txt
    docs/lab/results/stat03/experiments/e08_family.py
    docs/lab/results/stat03/experiments/e09_scan.out.txt
    docs/lab/results/stat03/experiments/e09_scan.py
    docs/lab/results/stat03/experiments/e10_scheme_decision.out.txt
    docs/lab/results/stat03/experiments/e10_scheme_decision.py
    docs/lab/results/stat03/experiments/e11_symmetric.py
    docs/lab/results/stat03/experiments/e12_price_batch.out.txt
    docs/lab/results/stat03/experiments/e12_price_batch.py
    docs/lab/results/stat03/experiments/e13_tuning_summary.out.txt
    docs/lab/results/stat03/experiments/e13_tuning_summary.py
    docs/lab/results/stat03/experiments/fails.py
    docs/lab/results/stat03/measurements.json
    docs/lab/results/stat03/report.json
    docs/lab/results/stat03/report_tables.md
    docs/lab/results/stat03/tuning.json
    docs/lab/results/stat03/tuning_assessment.json
    docs/lab/results/stat03/tuning_assessment.md
    docs/lab/results/stat03/tuning_path.json
    docs/lab/results/stat03/tuning_path_assessment.json
    docs/lab/results/stat03/tuning_path_assessment.md
    lab/stat03.py
    lab/stat03_assess.py
    lab/stat03_engine.py
    lab/stat03_report.py
    lab/stat03_run.py
    lab/stat03_worlds.py
    tests/test_lab_stat03.py

## Deviations and disclosures

1. **Comparison rule of the M1 reproduction** was changed to field level after the first result
   had been seen, and the exception for `methods.flip.sum_q` after the field-level result
   (`baseline.json`: `reproduced: false`, `reproduced_except_redefined: true`). The reproduction
   decides nothing.
2. **Interrupted runs.** M1 reproduction: killed once by a tool time limit, resumed. Tuning
   suite: both parts interrupted once and resumed; `e11` stopped and not repeated. **Reporting
   run: the first invocation finished 78 units and was killed when the sandbox was suspended at
   the end of a session turn; resumed 4 h 45 min later from the saved units.** No finished unit
   was computed twice; the unit in progress was computed again from its first seed with the same
   code. `report.json` lists both invocations.
3. **Partial `report.json` committed seven times** as a checkpoint before completion, once at
   the owner's request. It was not assessed until `complete: true`.
4. **`lab/stat03_report.py` was added after the freeze**, during the run and before any
   reporting number was looked at. It is descriptive, uses the frozen status functions and is
   outside the frozen code path. `REPORT.md` section 8.
5. **Code changed between the tuning suite and the freeze** without changing the method
   (classifier results remembered per dataset; plan trimmed; supplements added). The frozen code
   was run on test seeds only before the reporting run. `TUNING.md`, end of section 3.
6. Exploratory script `e05` was run twice with other schemes on the same tuning seeds; both
   outputs are kept.
7. **Weakness of the frozen plan, not corrected:** the null world of the power section has
   exactly 2 000 simulations, so its 64 records are incomplete.
8. The sandbox throttled the CPU during part of the tuning suite; runtimes measured then are
   marked in `TUNING.md`.

No criterion was relaxed, reinterpreted or narrowed; no unit was re-run; nothing was retuned
after the freeze.

## Not verified

Windows; `python -m lab demo`; the VAL-01 failure worlds (`validation/val01/failure_worlds.json`)
were not run against this method; a directed (one-sided) family test, hence no R1 positive
control with responsive members admitted; behaviour on any seed of namespace 130.

## Assumptions

- A simulation counts for the record of the class it was assigned in that simulation (ICD-G);
  a rule split between classes is therefore often `incomplete` in both.
- "Refused" for a family cell means fewer than 10% of members admitted on average, "partly
  refused" fewer than 50% (`PROTOCOL.md` section 5); these thresholds are this task's.
- Truth of a column (responsive or exogenous) is read from the generator of each world.

## Unresolved

1. Criteria (b), (c), (d) not met as a whole (table above).
2. No randomisation for price-path rules without conditional symmetry.
3. Slow responsive rules: eligibility selects paths; not repaired.
4. 2 141 records are unmeasured because the classifier splits a rule between classes. A
   measurement per rule with the class as a covariate, or a classifier with hysteresis, would
   be needed to measure them.
5. One family cell (`endo` columns at 2 500 rows) fails; its cause is not isolated.

## Requests and questions for the coordinator and the owner

1. **Owner: R1 or R2.** Numbers for both are in `REPORT.md` section 5. Not chosen here.
2. Coordinator: `docs/lab/results/stat02/tuning_v1.json` and `tuning_v2.json` were not produced
   by the frozen STAT-02 code; a reproduction of committed tuning numbers can only be field by
   field. No change requested.
3. Interface proposals, not adopted: `INTEGRATION.md` section 5 (a `two_sided` keyword of
   `family_evaluation`; the share of a rule's simulations a record represents).
4. STAT-04: for a rule split between classes, should admission require both of its cells?
   `measurements.json` gives the counts to decide either way.

No disagreement with PLAN-01 or with the assignment.

## Next step

Nothing is left for this task. For the coordinator: re-measure the claimed domain on namespace
130 with `lab.stat03_engine` at `METHOD_ID` `stat03/45b5838ef7e0`; give `measurements.json` to
STAT-04; decide whether the failures in `endo`-like worlds and under drift regimes are to be
refused by a predicate or taken up by a successor (the open leads are in "Unresolved").
