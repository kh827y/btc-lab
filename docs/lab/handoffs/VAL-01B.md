# VAL-01B handoff

Task: blind adversarial review of the candidate inference and the G1 cross-check harness (P1).
Branch `dev/val-01b` from BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f`
(`integration/p1-prep`). Draft pull request #73 into `integration/p1-prep`; not merged, not marked
ready. Synthetic data only. Review: `docs/lab/reviews/VAL-01B.md`.

**State: M1 to M4 complete.** This file reports statuses and evidence; it does not say whether gate
G1 is met.

## 1. Milestones

| Milestone | Commit | Content |
|---|---|---|
| M1 freeze | `e54988e` | adapters, decision rule (`decide.py`, `PROTOCOL.md`), seed declaration (`seeds.json`), harness, tests; no reporting seed evaluated |
| M1 positive control | `492f1da` | `crosscheck_b1.json`: B1 reference on fresh seeds |
| part B tuning | `d3402c6`, `15c7b7d`, `1dc6214` | attack worlds, tuning round 1 (`tuning.json`) |
| part B freeze | `8307272` | `PROTOCOL_ATTACKS.md`, the 82 reporting cells, `tuning2.json`; no reporting seed of part B evaluated |
| (tests) | `6c258bd` | ICD-H example module; tests draw from namespace 126 only |
| M2 | `72ff732` | `crosscheck.json`: B1, I1 and STAT-02 on the same worlds |
| M3 | `61f7795` | `result.json`, `failure_worlds.json`, `measurements.json` |
| M4 | the final commit of the branch (named in the pull request description) | `docs/lab/reviews/VAL-01B.md`, `TABLES.md`, `review_template.md`, this file |

Code that produced the numbers: cross-check `code_sha256` `1d7e86501d0a…` (unchanged from
`e54988e` to the final commit), attacks `8a0f116db67a…` (unchanged from `8307272`). Both result
files record `uncommitted: []`.

## 2. Acceptance criteria

| Criterion | Numbers | Result |
|---|---|---|
| (a) the harness reproduces VAL-01's failures on B1 within Monte Carlo error on fresh seeds, or each discrepancy is explained | 233 of 237 failure records fail again by the committed rule; 237 of 237 fresh rates are within Monte Carlo error of VAL-01's (largest \|z\| 2.24, limit 3.71; 7 records beyond 1.96 where 12 are expected by chance). The four that do not fail again are inconclusive, not clear: 7.6–8.5% against 8.6–9.0%, intervals straddling 7.5% (review, section 3.1) | met |
| (b) every VAL-01 failure class has a status for each of the three systems, decided by the committed rule | 237 records x 3 systems, all 12 classes, no record left unrun; `decide.py`: 999 records, 0 disagreements | met |
| (c) every attack class of part B has a result; each success meets the standard of evidence | all 9 classes have a result (review, section 4). 110 `stat02` records are `breaks_admitted`: each has 2 000 or more admitted simulations (2 120 to 6 151), a 95% interval above 1.5 x nominal, a one-command reproduction, a mechanism and a plausibility judgment written before the run, tuning and reporting seeds apart, and a Bonferroni bound (75 survive over 594 decided null records). `decide.py`: 1 494 records, 0 disagreements | met |
| (d) one command reruns the whole cross-check against a new ICD-H module and a new matrix | `python validation/val01b/run.py --cross-check --system <dotted module> --matrix <file> --out <file>`; exercised on development seeds by `test_icd_h_module_with_raw_coordinates_and_no_admission_of_its_own` and `test_dotted_module_loader_gives_the_same_answers`. No second candidate exists at BASE, so it was not run on reporting seeds for one | met for the mechanism |
| (e) nothing outside "Owns" differs from BASE | section 9 | met |

## 3. Results

### Part A (`crosscheck.json`, 999 records)

| System | breaks_admitted | holds | inconclusive | refused | not_applicable |
|---|---|---|---|---|---|
| `b1` (positive control; every judged trial counts as admitted) | 249 | 46 | 16 | 9 | 13 |
| `i1` (runtime eligibility only; no validated admission exists) | 0 | 0 | 0 | 320 | 13 |
| `stat02` (declared matrix) | 0 | 0 | 12 | 308 | 13 |

- `stat02`: no VAL-01 failure world and no BENCH-01 trap cell breaks an admitted cell. Nothing
  `holds`: the twelve records with any admitted simulation have 1 to 1 163 of them, rates 0–0.8%.
- `i1`: refused throughout for want of a validated admission. Its eligible tier fails the bound in
  one record: `B.len700.rho0.999/level48/any_at_0_05`, 212 of 2 200 (9.6%; 8.5–10.9%).
- 13 `not_applicable` records (post-hoc family 3, plugins 6, pipeline 4) stay open for other tasks.

### Part B (`result.json`, 82 cells, 1 494 records)

- `stat02`: 110 `breaks_admitted` (75 survive Bonferroni), 377 `holds`, 176 `inconclusive`,
  81 `refused`, 3 `not_applicable`. Failures in 29 of 76 null cells, in three validated cells:
  `exogenous|h7|bars2000|tau16`, `exogenous|h7|bars3500|tau16`, `exogenous|h28|bars3500|tau32`.
- By mechanism: release schedule and weekend-quiet columns 75 records (51 survive); small trend in
  a fast feature 19 (9); function of the price path known six bars late 13 (12); mostly refused
  family 3 (3).
- Lost power (reported apart): at feature persistence 0.9 and above the candidate admits 0–5% of
  the trials; admitted power 0–2.9% against 17–74% for B1; its eligible path keeps 72–98% of B1's.
- Admission lookup: only `single_test` consults the matrix; `family_evaluation`, `family_test`,
  `procedure` and `single` use runtime eligibility (major). Minor: a matrix is trusted without
  identity, cached for the life of the process, and a non-object JSON file raises.

## 4. Files (all under `validation/val01b/` unless a path is given)

`README.md`; `PROTOCOL.md`, `PROTOCOL_ATTACKS.md`, `seeds.json`; `__init__.py`, `adapters.py`,
`decide.py`, `xcheck.py`, `attack_worlds.py`, `attacks.py`, `run.py`, `summarize.py`,
`icdh_example.py`, `test_val01b.py`; results `crosscheck_b1.json`, `crosscheck.json`,
`tuning.json`, `tuning2.json`, `result.json`, `failure_worlds.json`, `measurements.json`;
`TABLES.md`, `review_template.md`; `docs/lab/reviews/VAL-01B.md`; `docs/lab/handoffs/VAL-01B.md`.

## 5. Seeds of namespace 126 (all spent)

Declared in `seeds.json` at `e54988e`, before the first tuning or reporting draw.

| Range | Use |
|---|---|
| 0–99 999 | unit tests (seeds 0–100 used) |
| 100 000–599 999 | development of the cross-check (cell i at 100 000 + 10 000 i, at most 100 seeds per cell) |
| 600 000–999 999 | development of the attacks (probes at 600 000–600 299; `--attacks --dev`, at most 100 seeds per cell) |
| 1 000 000–5 220 399 | tuning round 1: 212 cells, 400 or 1 000 seeds per cell at 1 000 000 + 20 000 j |
| 5 240 000–5 980 599 | tuning round 2: 38 cells, 600 seeds per cell |
| 50 000 000–50 491 999 | **reporting, cross-check**: 50 cells, cell i at 50 000 000 + 10 000 i (2 000 to 6 000 seeds per cell) |
| 60 000 000–61 502 399 | **reporting, attacks**: 76 null cells at 60 000 000 + 20 000 j (2 200 to 10 000 seeds per cell) |
| 70 000 000–70 101 999 | **reporting, lost power**: 6 planted cells, 2 000 seeds per cell |
| 80 000 000–99 999 999 | not drawn; reserve for a second protocol |

Streams: VAL-01's and BENCH-01's generators were called with their module constant `NAMESPACE` set
to 126 for the call and restored after it, so their streams are `[126, stream, seed, …]`; the
attack worlds use `[126, 100 + kind, seed, component]`. The randomisation inside a candidate
(`lab.stat02` sign changes of namespace 121, `lab.evaluate` sign changes) is the candidate's own.
No seed of namespace 130 was drawn.

## 6. Commands, results and runtimes (two workers, Linux, Python 3.12.3)

| Command | Result | Runtime |
|---|---|---|
| `python -m unittest discover -s tests` at BASE | 970 tests: 967 pass, 2 fail, 1 skipped | 236 s |
| `python -m unittest discover -s tests`, final | 970 tests: 967 pass, 2 fail, 1 skipped. The failures are `test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided` and `test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`; the skip is `test_lab_adaptive.GuidanceTest.test_committed_results_were_produced_by_this_code`: the baseline of COMMON.md, nothing else | 241 s |
| `python -m unittest validation.val01b.test_val01b` | 29 tests, OK | 4–8 s |
| `python validation/val01b/run.py --cross-check --system b1 --out validation/val01b/crosscheck_b1.json` | 333 records | 2 713 s after a restart (section 7) |
| `python validation/val01b/run.py --attacks --tune --system stat02,b1 --out validation/val01b/tuning.json` | 212 cells | 3 591 s |
| `python validation/val01b/run.py --attacks --tune --cells t2. --system stat02,b1 --out validation/val01b/tuning2.json` | 38 cells | 1 574 s (shared the two cores with the cross-check) |
| `python validation/val01b/run.py --cross-check --system all --out validation/val01b/crosscheck.json` | 999 records | 6 056 s (B1 chunks reused; 26 minutes shared with tuning round 2) |
| `python validation/val01b/run.py --attacks --out validation/val01b/result.json` | 1 494 records; also writes `failure_worlds.json` and `measurements.json` | 5 787 s |
| `python validation/val01b/decide.py validation/val01b/crosscheck.json` and `… result.json` | 0 disagreements with the committed rule in both | 1 s |
| `python validation/val01b/summarize.py all > validation/val01b/TABLES.md`; `… summarize.py review` | tables and the review built from the result files | 1 s |

## 7. Interruptions, deviations, assumptions

Interruptions:

- The first run of the B1 positive control was started in the foreground of the tool and killed by
  its two-minute limit after 266 of 2 550 chunks. It was restarted detached and resumed from the
  finished chunks (cells `A.*` complete, 26 of 44 chunks of `B.len400.rho0.995`). No chunk was run
  twice and no cell was re-drawn; a chunk is a fixed range of seeds. No other run was interrupted.

Deviations:

- `PROTOCOL.md` section 5 prints the Bonferroni limit of the positive control as 3.70; the code
  uses the exact normal quantile 3.706. No record is near it (largest \|z\| 2.24).
- Unit tests before `6c258bd` built a few comparison worlds directly from VAL-01's and BENCH-01's
  generators without switching the namespace: namespace 102 seeds 3, 41, 42 and 50–61, namespace
  103 seed 3. They decided nothing and no number in any result file comes from them. The tests now
  draw from namespace 126 only.
- `tuning.json` was written in full (7.8 MB) and reduced to its counts by `summarize.py compact`
  before it was committed; `tuning2.json` was written compact. Tuning decides nothing.
- `run.py` and `summarize.py` changed after `e54988e` (a listing fix and the tables); neither is
  part of the code hash of a result, and the files that are did not change after their freeze.
- Part B ran `stat02` and `b1`, not `i1`; this is in `PROTOCOL_ATTACKS.md`, not a deviation from
  it, but it narrows what part B says about I1.
- One sentence of a mechanism note written before the reporting run is wrong and is corrected in
  the review (section 5.2 c), not in the frozen files: the note of the late-path group in
  `attacks.py`, printed in `failure_worlds.json`, says the eligible tier holds its level. On
  reporting seeds the favourable tail of the eligible tier is 6.6–8.8% in the failing records.
- The cell `r.c5.t1.5` (infinite-variance returns) tests nothing: the price series degenerates and
  every trial is refused or unusable. It is reported as such.
- The B1 reference raised `IndexError` in its family statistic in three cells of part B
  (`r.c7.gaps5`, `r.c7.gaps50`: every simulation; `r.c5.t1.5`: 1 290 of 2 400): it cannot judge a
  series with a missing price. By the protocol an exception is counted and enters no rate; B1
  decides nothing in part B. Its single-test records in those cells are complete.

Assumptions (all written into the protocols before the runs):

- The B1 reference has no admission, so every trial it judges counts as admitted. B1's
  `breaks_admitted` is the reappearance of a VAL-01 failure, not a statement about gate G1.
- A family member is validated when `family_evaluation` admits it at run time and its own
  single-trial cell is validated for its use; `family_evaluation` itself consults no matrix.
- For `stat02` the statistic of a price-path trial is not computed where no validated cell could
  admit it (999 recomputations per trial), except in the first 40 simulations of a cell.
- The error rate that decides `breaks_admitted` is the rate among admitted simulations (question 1
  below).

## 8. Not verified, defects in files not owned, questions, requests

Not verified: Windows and CI; a second ICD-H candidate on reporting seeds; the engine patch
`docs/lab/results/stat02/core.patch` (not read, so nothing is claimed about which verdicts the
engine would reach through `lab.stat02_engine`); the I1 engine under the part B attacks; attacks on
responsive and price-path cells (none is validated); the release schedule at 500 and 1 000 bars and
in `h90|bars3500|tau64`. The full list is section 8 of the review.

Defects in files not owned (recorded, not fixed), each with a minimal reproduction:

1. `lab/inference.py` `memory` (used by `lab.stat02` for the admission coordinate): the
   autocorrelation sum stops at the first non-positive lag, so intermittent weights with a slow
   envelope get a memory of about the holding horizon. Reproduction:
   `python -m unittest validation.val01b.test_val01b.AttackWorlds.test_finding_a_release_schedule_hides_a_slow_state_from_the_memory_estimate`;
   consequence on reporting seeds:
   `python validation/val01b/run.py --attacks --system stat02 --cells r.c4.sched.biweekly.rows5500.a2.5.reg1400`.
   `lab.stat02.guard_memory` exists and is not called on any default path (`guard=False`).
2. `lab/stat02.py` `classify`: a response later than five bars is classed `exogenous`.
   `python -m unittest validation.val01b.test_val01b.AttackWorlds.test_finding_a_response_six_bars_late_is_classified_exogenous`;
   consequence: `python validation/val01b/run.py --attacks --system stat02 --cells r.c1.mom.w5.asym`.
3. `lab/stat02_engine.py` `family_evaluation` and `lab/stat02.py` `family_test`, `procedure`,
   `single`: no matrix; `admitted` and `promoted` are runtime eligibility.
   `python -m unittest validation.val01b.test_val01b.Stat02Adapter.test_finding_family_and_tournament_paths_use_eligibility_without_the_matrix`.
4. `lab/stat02.py` `load_matrix`: `Path("x.json").write_text("[]"); lab.stat02.load_matrix("x.json")`
   raises `TypeError` (the handler catches `OSError`, `ValueError`, `KeyError`); the cells are cached
   by path for the life of the process, so a file that withdraws a cell keeps admitting it; no
   check of format, method, code hash or seed suite.
   `python -m unittest validation.val01b.test_val01b.Stat02Adapter` (the two `test_finding_matrix_*` tests) and the lookup checks of `result.json` (`TABLES.md`, B6).
5. `lab/stat02_engine.py` against ICD-H of COMMON.md section 5: no `METHOD_ID`, no `classify`
   export, `single_test` returns no `coords`. The harness derives a method id from file hashes and
   computes the coordinates itself; `icdh_example.py` shows the shape COMMON.md describes.
6. `lab/markets/b1_reference.py` `family_matrix`: `IndexError` on a dataset with a missing price
   (`python validation/val01b/run.py --attacks --dev --system b1 --cells r.c7.gaps5 --sims 50`).
   The reference is frozen and predates the handling of missing prices; recorded for completeness.

Questions for the coordinator and the owner (both readings given; no choice made here):

1. **Which rate decides "breaks an admitted cell"?** The committed rule, following the wording of
   the assignment, uses the error rate among admitted simulations. Under the other reading, the
   rate of an admitted false rejection over all usable simulations, 88 of the 110 records still
   fail, 17 are clear and 5 inconclusive (post hoc count, not binding): all 13 late-path records
   and 4 trend records become clear, because their excess is created by which trials admission
   lets through. The schedule, weekend and family findings (76 of 78 records) fail under both
   readings. Both rates of every failure are in `TABLES.md`, table B2.
2. **What is a validated family?** `family_evaluation` has no admission of its own. The harness
   took a member as validated when its single-trial cell is. If family cells are to be measured
   separately (STAT-04), the family records of both parts need that lookup instead.
3. **Drift regimes of ±0.3% a day** (PLAN-01 probe B) drive findings 1 and 2. Whether a failure
   under that stress blocks G1, or only under a smaller drift, is the owner's call; smaller drifts
   were not scanned.

Requests:

- STAT-04 (matrix and lookup): the facts of defect 4, and that cells measured on plain AR(1)
  features do not cover intermittent or trending inputs with the same estimated memory
  (`failure_worlds.json` gives 110 worlds in the two h7 cells and the h28 cell at 3 500 bars).
- STAT-03 and STAT-05 (ICD-H modules): `run.py --cross-check --system <module> --matrix <file>` and
  `run.py --attacks --system <module> --matrix <file>` run both parts on the same seeds as here;
  returning `coords` from `single_test` (and per-member coordinates from `family_evaluation`, if
  the interface is extended) spares the harness a second call per admitted family member.
- Coordinator: `measurements.json` (ICD-G) holds the null measurements of part B for the matrix
  builder; simulations without a statistic are in records of class `none`, an addition to the
  schema that keeps `seen` complete.

Next step: the coordinator reviews the pull request, decides question 1, and re-measures the
failures of `failure_worlds.json` on namespace 130; a later candidate and matrix are run with the
two commands above, and its statuses compared record by record with `crosscheck.json` and
`result.json`.

## 9. `git diff --name-only BASE..HEAD`

```
docs/lab/handoffs/VAL-01B.md
docs/lab/reviews/VAL-01B.md
validation/val01b/PROTOCOL.md
validation/val01b/PROTOCOL_ATTACKS.md
validation/val01b/README.md
validation/val01b/TABLES.md
validation/val01b/__init__.py
validation/val01b/adapters.py
validation/val01b/attack_worlds.py
validation/val01b/attacks.py
validation/val01b/crosscheck.json
validation/val01b/crosscheck_b1.json
validation/val01b/decide.py
validation/val01b/failure_worlds.json
validation/val01b/icdh_example.py
validation/val01b/measurements.json
validation/val01b/result.json
validation/val01b/review_template.md
validation/val01b/run.py
validation/val01b/seeds.json
validation/val01b/summarize.py
validation/val01b/test_val01b.py
validation/val01b/tuning.json
validation/val01b/tuning2.json
validation/val01b/xcheck.py
```
