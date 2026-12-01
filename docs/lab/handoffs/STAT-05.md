# STAT-05 handoff: independent complementary inference approach

Synthetic study only. Nothing here is evidence about a market, activates a policy or authorises
research on real outcomes. Branch `dev/stat-05`, BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f`
(`integration/p1-prep`), verified with `git rev-parse HEAD` after checkout. Draft PR #77 into
`integration/p1-prep`; not merged, not marked ready.

**State: M1 – M5 done. The acceptance criteria are not met:** (b), (c) and (d) are "not met" by
the committed decision rules; (e), (f), (g) are met. The result is an honest negative for the
whole problem and a near-miss candidate for the `exogenous` class only.

## Milestones

| Milestone | Content | Commit | State |
|---|---|---|---|
| M1 | Estimand, choice of direction, module behind ICD-H, seed declaration | `dfb86f7` | done |
| M2 | Method and variants measured on tuning seeds, rejected variants kept | checkpoints `7e1cf92`, `324fb8f`, `64894be`, `90e36a3`; `f025eb9` | done |
| M3 | Protocol frozen in one commit: code, constants, cells, decision rules | `c3bc05f` | done |
| M4 | Reporting run with B1, I1 and the STAT-02 candidate; `measurements.json` (ICD-G) | checkpoint `464f6f3`; `207a94b` | done |
| M5 | Report, side-by-side table, limits, handoff | this commit (see `git log`, message `STAT-05 M5:`) | done |

## Method in one paragraph

Conditional randomisation of the feature. The realised returns are held fixed. Each raw input
column is modelled as an autoregression with a response to the same and earlier returns; the signs
of its own innovations are changed at random; the unmodified engine recomputes the rule on every
surrogate column; the rule's own per-bar timing statistic is referred to its surrogate law, one
tail at a time. Families use one sign pattern per surrogate dataset and the single-step maximum
statistic. Primary mode `own` judges only rules that `lab.stat02.classify` assigns to class
`exogenous` and whose column shows no response to returns; everything else is refused with
`eligible: false`. Estimand: `docs/lab/results/stat05/PROTOCOL.md` section 1 and `ESTIMAND.md`.

## Acceptance criteria (reporting seeds; `docs/lab/results/stat05/REPORT.md`, `assessment.json`)

| Criterion | Numbers | Status |
|---|---|---|
| (b) one-sided 5% rates and mean null statistic, class `exogenous` | 412 of 414 complete records pass; 2 fail (lower tail 136/2122 = 6.41%, upper bound 7.53%; 137/2024 = 6.77%, upper bound 7.95%); largest absolute mean t 0.074; 126 records incomplete and 116 refused, not validated | **not met** |
| (c) family any-false rate | 32 of 33 complete cells pass; 1 fails (probe B, regime 700, ρ 0.999, two-sided at 5%: 128/2000 = 6.40%, upper bound 7.56%); 6 cells of `family_power` have 500 searches by plan | **not met** |
| (d) power against B1 | single: 52 of 64 cells at or above 0.9 of B1, pooled 0.918 – 0.981; family: 4 of 4 | **not met** |
| (d) positive control | one-sided evidence only (`own`, upper): 0 of 500 worlds. Two-sided with responsive members promoted (`hold`, not claimed and not valid under hidden drift): 446 of 500, 89.2% (86.2 – 91.6) | **not met** |
| (e) one missing price bar | unit test `test_one_missing_price_changes_a_trial_only_locally` | met |
| (f) disjoint, listed seeds | 16 ranges inside the reporting block; `SEEDS.md` | met |
| (g) estimand in the protocol commit, rule-level check among the reporting cells | `PROTOCOL.md` section 1 in `c3bc05f`; 338 records with predictable returns, 180 with a response the screen does not see | met |

Unreachable as assigned (reported, not redefined): the positive control of BENCH-01 is planted on a
return-responsive column. A method that is valid only for exogenous inputs cannot find it, and the
mode that finds it rejects 56% in the lower tail for responsive true nulls under `drift400` at
2 500 rows (reporting seeds, 1 000 simulations per cell).

## Files

| Path | Content |
|---|---|
| `lab/stat05.py` | Column model, surrogate columns, timing statistic, single and family test |
| `lab/stat05_engine.py` | ICD-H adapter: `METHOD_ID`, `classify`, `single_test`, `family_evaluation`; tournament pipelines |
| `lab/stat05_run.py` | Runner: suites `smoke`, `tune`, `report`; resumable; ICD-G writer; `--assess` |
| `lab/stat05_assess.py` | Decision rules of criteria (b) – (g) |
| `tests/test_lab_stat05.py` | 24 tests |
| `docs/lab/results/stat05/PROTOCOL.md` | Frozen protocol with the estimand |
| `docs/lab/results/stat05/REPORT.md`, `REPORT_TABLES.md` | Report; full tables written by `report_tables.py` |
| `docs/lab/results/stat05/report.json`, `assessment.json`, `measurements.json`, `measurements_hold.json` | Reporting result, decisions, ICD-G files |
| `docs/lab/results/stat05/report.partial.json` | The last partial result written before completion (kept as written) |
| `docs/lab/results/stat05/ESTIMAND.md` | Estimand and choice of direction as written at M1 (sections 5 and 7 superseded by the protocol) |
| `docs/lab/results/stat05/SEEDS.md` | Seed declaration |
| `docs/lab/results/stat05/TUNING.md`, `tuning_v1.json`, `tuning_v2.json`, `assessment_tune.json` | Tuning record and results |
| `docs/lab/results/stat05/summarise.py`, `view_null.py`, `power_pooled.py`, `report_tables.py` | Views of a result file; nothing is simulated |
| `docs/lab/results/stat05/experiments/` | Development and paired experiments with their scripts |

## Seeds

Declaration: `docs/lab/results/stat05/SEEDS.md`. Own draws `[129, stream, seed]`; worlds of other
namespaces get the integer `129 000 000 000 + seed`.

| Range (namespace 129) | Block | Used for | State |
|---|---|---|---|
| 0 – 9 999 | development | exploratory runs (`experiments/dev/`, `experiments/dev2/`, the latter on 1 000 – 3 999) | **spent** |
| 100 000 – 199 999 | development | `--suite smoke` (a few simulations per section) | in use by smoke runs |
| 900 000 – 900 999 | development | unit tests | in use by tests |
| 1 000 000 – 1 030 399 | tuning | first tuning pass, `tuning_v1.json` | **spent**, retired |
| 1 100 000 – 1 289 999 (first 150 – 400 of each section block) | tuning | second tuning pass, `tuning_v2.json`. Seeds 1 100 000 – 1 100 299 were drawn twice: a first invocation with 199 surrogates was stopped for its runtime and its results were not read (`90e36a3`) | **spent** |
| 2 000 000 – 2 000 099 | tuning | tournament positive control on tuning seeds | **spent** |
| 3 000 000 – 3 999 999 | tuning | reserved for scripts under `experiments/` | untouched |
| 50 100 000 – 50 289 999 (first 500 – 2 200 of each section block) | reporting | suite `report`, sections 10 – 15 and 20 – 28 | **spent**, drawn once, after `c3bc05f` |
| 51 000 000 – 51 000 499 | reporting | tournament positive control | **spent**, drawn once |

## Commands run

| Command | Result | Runtime (two cores) |
|---|---|---|
| `git rev-parse HEAD` after checkout | BASE | |
| `pip install -r requirements-lab.txt` into the workspace `.venv` (no version changed; the workspace setup had installed `requirements.txt` only) | scipy, statsmodels, arch as pinned | about 1 min |
| `python -m unittest tests.test_lab_stat05` | 24 tests, OK | 15 s |
| `python -m lab.stat05_run --suite tune --out docs/lab/results/stat05/tuning_v1.json --budget ...` (code of `324fb8f`) | stopped by its budget, 10 of 18 units | 2 453 s |
| `python -m lab.stat05_run --suite tune --out docs/lab/results/stat05/tuning_v2.json` (code of `90e36a3`) | complete, 26 units and the tournament cell | 1 732 s |
| `python -m lab.stat05_run --assess docs/lab/results/stat05/tuning_v2.json` | `assessment_tune.json` | seconds |
| `python -m lab.stat05_run --suite report --out docs/lab/results/stat05/report.json --protocol-commit c3bc05f316374c3816c27aa039afc3fbe1adb954 [--budget 500..550]` | complete: 32 units and the tournament cell; code hash `4d4fb30411c2` | 22 185 s of unit time; wall clock 21:30 UTC 30 Nov – 08:10 UTC 1 Dec including a suspension of about 4 h 20 min |
| `python -m lab.stat05_run --assess docs/lab/results/stat05/report.json` | `assessment.json`; (b), (c), (d) not met; (f), (g) met | seconds |
| `python docs/lab/results/stat05/report_tables.py docs/lab/results/stat05/report.json` | `REPORT_TABLES.md` | seconds |
| `python -m unittest discover -s tests` | 994 tests: 991 pass, 2 fail, 1 skipped. Baseline 970: 967 pass, 2 fail, 1 skipped; the 24 added tests pass. The two failures are `test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided` and `test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`, in files this task does not touch | 256 s |

Interruptions of the reporting run (all resumed from saved work with the same code and the same
`--protocol-commit`; no seed was redrawn for a finished group, no setting changed): the first two
invocations were ended by the workspace's 2- and 10-minute command limits; a detached invocation
ran from 21:43 to about 22:27 UTC and ended when the workspace was suspended; from 02:44 UTC the
run continued in 35 invocations with a budget of 500 – 550 s each. A group of chunks that was in
progress when an invocation ended was computed again from its seeds, which gives the same numbers.

## `git diff --name-only BASE..HEAD`

Only owned paths (`lab/stat05*.py`, `tests/test_lab_stat05*.py`, `docs/lab/results/stat05/`,
`docs/lab/handoffs/STAT-05.md`):

```
docs/lab/handoffs/STAT-05.md
docs/lab/results/stat05/ESTIMAND.md
docs/lab/results/stat05/PROTOCOL.md
docs/lab/results/stat05/REPORT.md
docs/lab/results/stat05/REPORT_TABLES.md
docs/lab/results/stat05/SEEDS.md
docs/lab/results/stat05/TUNING.md
docs/lab/results/stat05/assessment.json
docs/lab/results/stat05/assessment_tune.json
docs/lab/results/stat05/experiments/dev/  (README.md, scan.py, 20 output files d1 – d7, e1 – e9, f1 – f4)
docs/lab/results/stat05/experiments/dev2/ (5 output files)
docs/lab/results/stat05/experiments/pair.py
docs/lab/results/stat05/measurements.json
docs/lab/results/stat05/measurements_hold.json
docs/lab/results/stat05/power_pooled.py
docs/lab/results/stat05/report.json
docs/lab/results/stat05/report.partial.json
docs/lab/results/stat05/report_tables.py
docs/lab/results/stat05/summarise.py
docs/lab/results/stat05/tuning_v1.json
docs/lab/results/stat05/tuning_v2.json
docs/lab/results/stat05/view_null.py
lab/stat05.py
lab/stat05_assess.py
lab/stat05_engine.py
lab/stat05_run.py
tests/test_lab_stat05.py
```

(52 paths; the two experiment directories are abbreviated here, every path is under an owned
prefix, checked with `git diff --name-only BASE..HEAD | grep -v` on the owned prefixes: 0 lines.)

## Not verified

- Whether the three marginal misses of (b) and (c) are chance or a small true excess; this needs
  more simulations on seeds this task has not seen (namespace 130).
- That the two failing tests of the full suite fail identically at BASE: taken from the stated
  baseline (2 failures), not re-run at BASE in this workspace.
- The eight null cells of `power` and 118 further records are incomplete (fewer than 2 000
  eligible simulations).
- Windows.

## Deviations and interpretations

- World generators of earlier namespaces take one integer seed and draw from their own streams, so
  the seeds of this task cannot enter them as `[129, stream, seed]`. This task hands them
  `129 000 000 000 + seed` (`SEEDS.md`).
- The first tuning plan was replaced by a second one (sections 10 and above) after the first pass
  showed that responsive rules cannot be claimed; the first pass is kept and its seed block retired.
- The runner writes `report.partial.json` when an invocation ends before the plan is complete
  (added at M3, before any reporting draw).
- The plan gave the null cells of `power` 2 000 simulations and the `hold` sections 1 000; with a
  few refusals none of them reaches 2 000 eligible simulations. Not repaired after the report draws.
- `ICD-G` files are written for `own` and `hold`; the comparators' counts are in `report.json`.
- No disagreement with the assignment. No change after the reporting draws to `lab/stat05*.py`.

## Requests to the coordinator

1. Confirm or replace the world-seed convention above.
2. ICD-H asks for `coords.tau`. The method uses no batches, so the weight memory is reported
   (from `lab.inference.Trial.tau`) only as a coordinate for STAT-04's lookup; it does not enter
   the test.
3. Owner or coordinator decision: whether a candidate valid for exogenous inputs only, which by
   construction cannot find the BENCH-01 positive control, is of use beside STAT-03.

## Next step

Coordinator run on namespace 130 for the `exogenous` class if the candidate is of interest:
`python -m lab.stat05_run` with the frozen code, at least 4 000 simulations for the three cells at
the bound. No further work is planned on this branch.
