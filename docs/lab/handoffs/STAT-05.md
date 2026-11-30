# STAT-05 handoff: independent complementary inference approach

Synthetic study only. Nothing here is evidence about a market, activates a policy or authorises
research on real outcomes. Branch `dev/stat-05`, BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f`
(`integration/p1-prep`), verified with `git rev-parse HEAD` after checkout. Draft PR #77 into
`integration/p1-prep`.

**State: M1 – M3 done, protocol frozen. M4 (reporting run) and M5 (report) are open.** No
acceptance criterion is decided yet: nothing below from tuning seeds decides one.

## Milestones

| Milestone | Content | Commit | State |
|---|---|---|---|
| M1 | Estimand, choice of direction, module behind ICD-H, seed declaration | `dfb86f7` | done |
| M2 | Method and variants measured on tuning seeds, rejected variants kept | checkpoints `7e1cf92`, `324fb8f`, `64894be`, `90e36a3`; `f025eb9` | done |
| M3 | Protocol frozen in one commit: code, constants, cells, decision rules | this commit (see `git log`, message `STAT-05 M3:`) | done |
| M4 | Reporting run with B1, I1 and the STAT-02 candidate; `measurements.json` (ICD-G) | | open |
| M5 | Report, side-by-side table, limits | | open |

## Method in one paragraph

Conditional randomisation of the feature. The realised returns are held fixed. Each raw input
column is modelled as an autoregression with a response to the same and earlier returns; the signs
of its own innovations are changed at random; the unmodified engine recomputes the rule on every
surrogate column; the rule's own per-bar timing statistic is referred to its surrogate law, one
tail at a time. Families use one sign pattern per surrogate dataset and the single-step maximum
statistic. Primary mode `own` judges only rules that `lab.stat02.classify` assigns to class
`exogenous` and whose column shows no response to returns; everything else is refused with
`eligible: false`. Estimand: `docs/lab/results/stat05/PROTOCOL.md` section 1 and `ESTIMAND.md`.

## Acceptance criteria

| Criterion | Numbers | Status |
|---|---|---|
| (b) one-sided 5% rates and mean null statistic | reporting run not yet made | not decided |
| (c) family any-false rate | reporting run not yet made | not decided |
| (d) power against B1; positive control | reporting run not yet made. Tuning seeds: 47 of 64 single cells at 0.9 of B1; positive control found in 0 of 100 worlds by `own`, because the planted cell is on a responsive column that the method refuses | not decided; **expected not met** (`PROTOCOL.md` section 7) |
| (e) one missing price bar | unit test `test_one_missing_price_changes_a_trial_only_locally`: the decisions that hold the bar are dropped, the column model holds at most seven bars fixed, the statistic moves by less than 0.02 | met at unit-test level |
| (f) disjoint, listed seeds | `SEEDS.md`; ranges spent below; reporting block untouched at the M3 commit | declaration done |
| (g) estimand in the protocol commit, rule-level check among the reporting cells | `PROTOCOL.md` sections 1, 4, 5 | protocol part done; cells not yet run |

## What tuning showed (decides nothing; `docs/lab/results/stat05/TUNING.md`)

- Exogenous rules: pooled one-sided rates of 4.0 – 5.6% in every tuned world, drift worlds, the
  market world and `weak`/`endo` included (200 simulations per cell).
- Responsive rules cannot be served. Holding the fitted response fixed (`hold`) is near nominal
  without a hidden drift and rejects 59% in the lower tail under `drift400` at 2 500 rows; adding
  slow two-sided sums of returns (`hold_slow`) leaves 9.1% and a mean statistic of +0.21. The
  conflict of STAT-01/STAT-02 reappears in another form: conditioning on the return path does not
  separate "responds to the shock, not to the drift" from "predicts returns".
- Power of `own`: 0.89 – 0.98 of B1 pooled by signal and length, above I1 and the STAT-02
  candidate at 700 and 1 200 rows, not at 0.9 in every cell.

## Files

| Path | Content |
|---|---|
| `lab/stat05.py` | Column model, surrogate columns, timing statistic, single and family test |
| `lab/stat05_engine.py` | ICD-H adapter: `METHOD_ID`, `classify`, `single_test`, `family_evaluation`; tournament pipelines |
| `lab/stat05_run.py` | Runner: suites `smoke`, `tune`, `report`; resumable; ICD-G writer; `--assess` |
| `lab/stat05_assess.py` | Decision rules of criteria (b) – (g) |
| `tests/test_lab_stat05.py` | 24 tests |
| `docs/lab/results/stat05/PROTOCOL.md` | Frozen protocol with the estimand |
| `docs/lab/results/stat05/ESTIMAND.md` | Estimand and choice of direction as written at M1 (sections 5 and 7 superseded by the protocol) |
| `docs/lab/results/stat05/SEEDS.md` | Seed declaration |
| `docs/lab/results/stat05/TUNING.md`, `tuning_v1.json`, `tuning_v2.json`, `assessment_tune.json` | Tuning record and results |
| `docs/lab/results/stat05/summarise.py`, `view_null.py`, `power_pooled.py` | Views of a result file; nothing is simulated |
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
| 50 000 000 – 50 289 999, 51 000 000 – 51 000 499 | reporting | suite `report` | **untouched at the M3 commit** |

## Commands run

| Command | Result | Runtime (two cores) |
|---|---|---|
| `git rev-parse HEAD` after checkout | BASE | |
| `pip install -r requirements-lab.txt` into the workspace `.venv` (no version changed; the workspace setup had installed `requirements.txt` only) | scipy, statsmodels, arch as pinned | about 1 min |
| `python -m unittest tests.test_lab_stat05` | 24 tests, OK | 15 s |
| `python -m lab.stat05_run --suite tune --out docs/lab/results/stat05/tuning_v1.json --budget ...` (code of `324fb8f`) | stopped by its budget, 10 of 18 units | 2 453 s |
| `python -m lab.stat05_run --suite tune --out docs/lab/results/stat05/tuning_v2.json` (code of `90e36a3`) | complete, 26 units and the tournament cell | 1 732 s |
| `python -m lab.stat05_run --assess docs/lab/results/stat05/tuning_v2.json` | `assessment_tune.json`; every record incomplete by construction | seconds |

The full suite (`python -m unittest discover -s tests`) is run before the final commit and compared
with the baseline of 970 tests, 967 pass, 2 fail, 1 skip.

## Not verified

- Every acceptance criterion: the reporting run has not been made.
- Windows.

## Deviations and interpretations

- World generators of earlier namespaces take one integer seed and draw from their own streams, so
  the seeds of this task cannot enter them as `[129, stream, seed]`. This task hands them
  `129 000 000 000 + seed` (`SEEDS.md`).
- The first tuning plan was replaced by a second one (sections 10 and above) after the first pass
  showed that responsive rules cannot be claimed; the first pass is kept and its seed block retired.
- The runner writes `report.partial.json` when an invocation ends before the plan is complete
  (added at M3, before any reporting draw).

## Requests to the coordinator

1. Confirm or replace the world-seed convention above.
2. ICD-H asks for `coords.tau`. The method uses no batches, so the weight memory is reported
   (from `lab.inference.Trial.tau`) only as a coordinate for STAT-04's lookup; it does not enter
   the test.

## Next step

Run the frozen reporting suite once (`PROTOCOL.md` section 6), assess it, write `REPORT.md` with
the side-by-side table, run the full test suite, update this handoff.
