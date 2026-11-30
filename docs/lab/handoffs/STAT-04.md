# STAT-04 handoff — admission layer

Branch `dev/stat-04`, from BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f` (`integration/p1-prep`;
`git rev-parse HEAD` matched before the branch was created). Draft pull request #70 into
`integration/p1-prep`. Single agent, no subagents. Fabricated inputs only; no error rate is
simulated, no real data, no method is admitted. Policy v6 stays active.

Design: `docs/lab/results/stat04/DESIGN.md` (rules `btc-lab/stat04-rules/1`).

## Status

| Milestone | State | Commit |
|---|---|---|
| M1 `DESIGN.md` and the ICD-G validator | done | `c401959` |
| M2 builder and single-test lookup, tests P1–P4, P6, P7 | done | the commit that adds this file |
| M3 family domain, tests P5 | code present since M2, tests pending | |
| M4 enforcement demonstration and unapplied patch, P8 | pending | |
| M5 STAT-02 conversion exercise, report, final handoff | pending | |

**The task is not complete.** This file is rewritten at every milestone.

## What exists at M2

| File | Role |
|---|---|
| `docs/lab/results/stat04/DESIGN.md` | Every rule from a measurement file to an admission, committed at M1 |
| `lab/stat04.py` | ICD-G validator, matrix builder, `admission`, `family_admission`, `admit_trial`, `admit_family`, command line |
| `lab/stat04_fixtures.py` | Fabricated measurement files for tests and fixtures |
| `tests/test_lab_stat04.py` | Property tests P1–P4, P6, P7 (41 tests) |

## Order of events (acceptance (b))

1. BASE checked out, branch created, assignment read.
2. Baseline test run at BASE with no change: 970 tests, 2 failures, 1 skipped, 235 s. The
   failures are the two named in `COMMON.md` §2.
3. `DESIGN.md` written and committed as M1 (`c401959`) together with the validator.
4. No existing result file had been opened up to this point, and none has been opened since.
   What had been read is listed in `DESIGN.md` §0.

No rule of `DESIGN.md` has changed since M1.

## Seeds

Namespace 125, `default_rng([125, stream, seed])`, fabricated test inputs only. Used so far:
stream 0 (validator) seeds 0–399 and 10 000–10 059; stream 1 (builder) seeds 0–11 and 77;
stream 2 (monotonicity) seeds 0–29 and 1 000–1 029. All inside the test block 0–999 999.
Nothing was drawn from the tuning or the reporting block. No rate was estimated.

## Commands and results so far

| Command | Result |
|---|---|
| `python -m unittest discover -s tests` at BASE | 970 tests, 2 failures, 1 skipped; 235 s |
| `python -m unittest tests.test_lab_stat04` at M2 | 41 tests, OK; 14 s |

Environment: Python 3.12.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0, and
**pandas 3.1.2** (`requirements.txt` allows `pandas>=2.0,<4`; `COMMON.md` names 3.1.1). Nothing in
this task uses pandas.

## Open questions for the coordinator

`DESIGN.md` §14, repeated in the pull request description.

## Next step

M3: property tests of the family domain (P5). Then M4: `lab/stat04_enforce.py`, the tests of
P8 against the engine at BASE, and `enforcement.patch` with tests on a patched copy. Then M5.
