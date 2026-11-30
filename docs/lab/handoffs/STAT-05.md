# STAT-05 handoff: independent complementary inference approach

Synthetic study only. Nothing here is evidence about a market, activates a policy or authorises
research on real outcomes. Branch `dev/stat-05`, BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f`
(`integration/p1-prep`), verified with `git rev-parse HEAD` after checkout.

**State: in progress. M1 is complete. M2–M5 are not.** No acceptance criterion is decided yet.

## Milestones

| Milestone | Content | Commit | State |
|---|---|---|---|
| M1 | Estimand, choice of direction, module behind ICD-H, seed declaration | this commit (see `git log`) | done |
| M2 | Method and variants measured on tuning seeds, rejected variants kept | | open |
| M3 | Protocol frozen in one commit | | open |
| M4 | Reporting run with B1, I1 and the STAT-02 candidate; `measurements.json` (ICD-G) | | open |
| M5 | Report, side-by-side table, limits | | open |

## Direction (M1)

Conditional randomisation of the feature: the realised returns are held fixed, the part of each
raw input column that the return path does not explain has the signs of its innovations changed
at random, the unmodified engine recomputes the rule on every surrogate column, and the rule's
own timing statistic is referred to its surrogate law, one tail at a time. Estimand, null
hypothesis, what is random, the relation to the rule-level null and the reasons against the
literature register of STAT-02 are in `docs/lab/results/stat05/ESTIMAND.md`.

## Acceptance criteria

| Criterion | Numbers | Status |
|---|---|---|
| (b) one-sided 5% rates and mean null statistic | none yet (no tuning or reporting seed drawn) | not decided |
| (c) family any-false rate | none yet | not decided |
| (d) power against B1; positive control | none yet | not decided |
| (e) one missing price bar | unit test `test_one_missing_price_changes_a_trial_only_locally`: the decisions that hold the bar are dropped, the column model holds at most seven bars fixed, the statistic moves by less than 0.02 | met at unit-test level; not yet a reporting cell |
| (f) disjoint, listed seeds | declared in `docs/lab/results/stat05/SEEDS.md` before any tuning or reporting draw | declaration done |
| (g) estimand in the protocol commit, rule-level check among the reporting cells | estimand written (`ESTIMAND.md`); protocol not yet frozen | open |

## Files

| Path | Content |
|---|---|
| `lab/stat05.py` | Column model, surrogate columns, timing statistic, single and family test |
| `lab/stat05_engine.py` | ICD-H adapter: `METHOD_ID`, `classify`, `single_test`, `family_evaluation`; tournament pipeline |
| `tests/test_lab_stat05.py` | 18 tests |
| `docs/lab/results/stat05/SEEDS.md` | Seed declaration |
| `docs/lab/results/stat05/ESTIMAND.md` | Estimand and choice of direction |
| `docs/lab/results/stat05/experiments/dev/` | Development outputs before M1 and the script that wrote them |

## Seeds

Declaration: `docs/lab/results/stat05/SEEDS.md`. Own draws `[129, stream, seed]`; worlds of other
namespaces get the integer `129 000 000 000 + seed`.

| Range (namespace 129) | Block | Used for | State |
|---|---|---|---|
| 0 – 799 | development | exploratory runs before M1 (`experiments/dev/`), stream `single` | **spent** |
| 900 000 – 900 005 | development | unit tests | in use by tests |
| tuning 1 000 000 + | tuning | nothing yet | untouched |
| reporting 50 000 000 + | reporting | nothing yet | untouched |

## Commands run

| Command | Result | Runtime |
|---|---|---|
| `git rev-parse HEAD` after checkout | `95514f61bb82d6013dbfe18a4655c6a8d494901f` = BASE | |
| `pip install -r requirements-lab.txt` (into the workspace `.venv`; the workspace setup had installed `requirements.txt` only) | scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0 installed; numpy and pandas as pinned | about 1 min |
| `python -m unittest tests.test_lab_stat05` | 18 tests, OK | 0.4 s |
| `python docs/lab/results/stat05/experiments/dev/scan.py ...` (development seeds) | see `experiments/dev/README.md` | 20–150 s each on two cores |

The full suite (`python -m unittest discover -s tests`) has not been run yet on this branch; it is
run before the final commit and compared with the baseline of 970 tests, 967 pass, 2 fail, 1 skip.

## Not verified

- No rate of the method on tuning or reporting seeds. Everything quoted from development seeds
  is exploratory.
- The tournament pipeline `lab.stat05_engine:pipeline` has not been run.
- Windows.

## Deviations

None from the assignment. Interpretation recorded here because it is not spelled out in
`COMMON.md`: world generators of earlier namespaces take one integer seed and draw from their own
streams, so the seeds of this task cannot enter them as `[129, stream, seed]`. This task hands
them `129 000 000 000 + seed` (`SEEDS.md`), which keeps its worlds apart from those of every other
task that numbers its seeds from zero. A different convention by the coordinator can be applied
by changing `lab.stat05.world_seed` before any tuning seed is drawn.

## Known limit found before M2

Under a hidden drift regime a column that responds to the return shock but not to the drift
fails the null hypothesis of the method although its rules are true nulls: on development seeds
the lower tail of feedback rules (shock correlation 0.8) under `drift400` was 64–80%. Repairs
tried and their outcome are in `ESTIMAND.md` section 6 and `experiments/dev/README.md`. M2
measures the variants on tuning seeds; the expectation is that responsive rules do not meet
criterion (b) in the drift worlds with any variant, and that exogenous rules do.

## Requests to the coordinator

1. Confirm or replace the world-seed convention above.
2. ICD-H asks for `coords.tau`. The method uses no batches, so the weight memory is reported
   (from `lab.inference.Trial.tau`) only as a coordinate for STAT-04's lookup; it does not enter
   the test.

## Next step

Write `lab/stat05_run.py` (suites `smoke`, `tune`, `report`; resumable sections; ICD-G writer;
`--assess`), run the tuning suite for the variants of `ESTIMAND.md` section 7 beside B1, I1 and
the STAT-02 candidate, choose the design on tuning seeds only, then freeze the protocol (M3).
