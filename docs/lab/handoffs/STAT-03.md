# STAT-03 handoff — inference method

Branch `dev/stat-03`, created from BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f` (verified with
`git rev-parse HEAD` before the first change). Single agent, no subagents, synthetic data only.
Policy v6 stays active; nothing here authorises research on real outcomes, and a green synthetic
result is not market evidence.

**State: in progress. Only milestone M1 is done. No acceptance criterion has been measured yet,
and nothing below may be read as a validated method.**

## Milestones

| Milestone | State | Commit |
|---|---|---|
| Seed declaration, before any draw | done | `d4684fa` |
| M1 baseline: environment, full suite, STAT-02 tests, declared STAT-02 tuning cells reproduced | done | the commit that adds this file |
| M2 methods for items 1–3 on tuning seeds | not started | |
| M3 family test and power on tuning seeds | not started | |
| M4 candidate frozen with `PROTOCOL.md` | not started | |
| M5 reporting run, `measurements.json`, assessment | not started | |
| M6 `REPORT.md`, integration notes | not started | |

## Acceptance criteria

| Criterion | Result | Met |
|---|---|---|
| (b) single tests | not measured | not met (no measurement) |
| (c) families | not measured | not met (no measurement) |
| (d) power, positive control under R1 and R2 | not measured | not met (no measurement) |
| (e) missing price bar | not measured | not met (no measurement) |
| (f) tuning and reporting seeds disjoint and listed | blocks declared in `docs/lab/results/stat03/SEEDS.md` and checked by `tests/test_lab_stat03.py`; no tuning or reporting seed drawn yet | declared, nothing to list yet |

## M1 results

Environment: Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, statsmodels 0.15.0,
arch 9.0.0 (`pip install -r requirements-lab.txt`). The workspace had been prepared with
`requirements.txt` only, which leaves scipy, statsmodels and arch out and resolved pandas to
3.1.2; pandas was set to the 3.1.1 that COMMON.md names. No requirements file was changed.

| Command | Result | Runtime |
|---|---|---|
| `python -m unittest discover -s tests` at BASE | 970 tests: 967 pass, **2 fail**, 1 skipped. The failures are `test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided` and `test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`; the skip is `test_lab_adaptive.GuidanceTest.test_committed_results_were_produced_by_this_code`. This is the baseline of COMMON.md section 2 | 344 s |
| `python -m unittest tests.test_lab_stat02 tests.test_lab_stat03` | 46 tests (41 STAT-02, 5 STAT-03), all pass, none skipped | 31 s |
| `python -m lab.stat03_run --baseline --out docs/lab/results/stat03/baseline.json` | 19 194 of 19 215 shared numbers equal to `docs/lab/results/stat02/tuning_v1.json`; see below | 312 s on two cores |

Reproduction of the declared STAT-02 tuning cells (`baseline.json`), with the frozen STAT-02 code
(`code_sha256` `4d23cf48…`, the hash in `docs/lab/results/stat02/report.json`):

| Section | Seeds | Cells | Shared numbers equal | Different |
|---|---|---|---|---|
| `map_market` | 121 020 000–121 020 599 | 80 of 80 | 8 400 of 8 400 | none |
| `power` | 121 030 000–121 030 999 | 96 of 96 | 10 080 of 10 080 | none |
| `flip_lab` | 121 060 000–121 060 399 | 21 of 21 | 714 of 735 | `methods.flip.sum_q` in all 21 cells |

The 21 differing numbers are one field. `tuning_v1.json` was written by the code of commit
`d7c3007`, where `lab.stat02_run.flip_chunk` stores `0.0` in that slot; the frozen code of
`b56df2a` stores the bars of the series there. Every rejection count, every sum of t and every
eligibility count agrees. Fields that only the frozen code writes (`by_class`, method `s2g`)
have no committed counterpart and are not compared.

## Files

| File | Content |
|---|---|
| `lab/stat03.py` | Seed blocks and streams of namespace 124; causal variance path and variance-clock batch test (first candidate, not yet measured) |
| `lab/stat03_run.py` | `--baseline` reproduction; measurement runner that writes ICD-G single records |
| `tests/test_lab_stat03.py` | 5 tests of the seed blocks |
| `docs/lab/results/stat03/SEEDS.md` | Seed declaration, committed at `d4684fa` before any draw |
| `docs/lab/results/stat03/baseline.json` | M1 reproduction |
| `docs/lab/results/stat03/experiments/` | Exploratory scripts (tuning seeds only); none has been run on a tuning seed yet |

## Seeds

Namespace 124. Blocks are in `SEEDS.md`.

| Range (in-namespace) | Use | State |
|---|---|---|
| 100 000–100 005 | development smoke run of the measurement runner (block `test`) | used |
| 121 020 000–121 020 599, 121 030 000–121 030 999, 121 060 000–121 060 399 (namespace 121, STAT-02 tuning) | bit-for-bit reproduction asked for by M1; decides nothing | were spent before this task |

No seed of a tuning or reporting block of namespace 124 has been drawn.

## Deviations

1. **Comparison rule of the M1 reproduction.** The first version of `--baseline` compared whole
   cell records and reported every cell as different, because the committed tuning file predates
   two additions of the frozen STAT-02 code. The comparison was changed to field level after
   that result had been seen, and the exception for `methods.flip.sum_q` was added after the
   field-level result had been seen. Both are recorded in `baseline.json`
   (`reproduced: false`, `reproduced_except_redefined: true`). The reproduction decides nothing.
2. **Interrupted runs.** The first field-level reproduction run was killed by the tool time
   limit after two of three sections; it was restarted and resumed from the saved sections.

## Not verified

Windows; anything on a tuning or reporting seed; `python -m lab demo`.

## Requests and questions for the coordinator

1. `docs/lab/results/stat02/tuning_v1.json` and `tuning_v2.json` were not produced by the frozen
   STAT-02 code (`code_sha256_prefix` `445b241f…` and `code_sha256` `6143d5a4…` against
   `4d23cf48…`). A reproduction "of committed tuning numbers" can therefore only be field by
   field. No change is requested; this is a note for anyone who repeats M1.

## Next step

M2: measure the variance-clock batch test and the randomisations for price-path and responsive
rules on block `tune_scratch`, keep every alternative with its output in `experiments/`, and
extend the classifier to delayed and non-linear responses.
