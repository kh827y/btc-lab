# MEM-01 handoff — research memory, family guard, campaign accounting, ledger merge

- Branch: `dev/mem-01`
- Base (B1): `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` (verified: `HEAD`, `main` and `origin/main` all equal it before the branch was created)
- Scope: PLAN-01 §7 MEM-01. Synthetic data only. Single agent, no model calls.
- Environment: Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0 (`requirements-lab.txt`), 2 CPU cores.

## Status

| Milestone | State |
|---|---|
| Baseline checks at B1 | done |
| M1 family guard and probe C test | done (new files only; the engine still uses the old rule until the core patch) |
| M2 campaign level and merge | not started |
| M3 fingerprints and null records | fingerprint and similarity functions written (used by the promotion rule); clusters, measurements and null records not started |
| M4 context packs | not started |
| Core patch commit | not started |
| Acceptance simulations and `docs/lab/RESEARCH_MEMORY.md` | not started |

## Baseline at B1 (before any change)

| Command | Result |
|---|---|
| `python -m unittest discover -s tests -p 'test_lab_*.py'` | 50 tests, OK |
| `python -m lab demo --out data/mem01/demo_before` | null world: 29 naive hits, nothing promoted; planted world: `f2 z90>0 h7` and `f2 z90>0 in regime h7` promoted, both `replicated`, R1; 434 records; replay matches |
| `python docs/lab/plan01/probes.py C --scale 1.5` | 300 null worlds: post-hoc fixed family promoted in 99.0% (top 1), 91.7% (top 3), 80.7% (top 5); honest full family 7.3%. Copy: `docs/lab/results/mem01/probe_c_before_b1.json` |

## M1: what was built

- `lab/campaign.py`: `family_guard`, `open_family`, `decide`, `first_clean_time`, campaign functions (tested in M2).
- `lab/memory.py`: `fingerprint`, `similarity` (needed by `decide`).
- `tests/test_lab_memory.py`: six guard tests, including probe C with expected values.

Decision taken, stricter than the plan's wording: a fixed family is quantified only if **no
outcome of any trial on overlapping rows of the same dataset** was in the ledger when it was
declared. The plan asks only that no *member* has a prior outcome on the same snapshot. That
narrower rule is evaded by changing one parameter of an examined rule (test
`test_reparameterised_copies_of_examined_rules_are_exposed_too`), and it is not sufficient for
the family test to be valid, because relatives of an examined rule are informed by it. The
count of exact repeats is still recorded as `guard.prior_exact`. Measured comparison of the
three candidate rules is part of the acceptance report (not run yet).

## Commands and results so far

| Command | Result |
|---|---|
| `python -m unittest tests.test_lab_memory` | 6 tests, OK |
| `python -m unittest discover -s tests -p 'test_lab_*.py'` | 56 tests, OK (50 existing + 6) |

## Assumptions

- One dataset identifier keeps one time axis across snapshots. Outcomes on a dataset with another identifier are not seen by the guard (needs data lineage from DATA-01).
- Workers cannot see outcomes that are not yet in the ledger they declare in.

## Next step

M2: test the campaign functions already in `lab/campaign.py`, then write `lab/ledger_merge.py`
(state-based reconciliation per trial key, `shard_merged` records, conflict report) with tests
for determinism, order independence, idempotence and reserve budgets.
