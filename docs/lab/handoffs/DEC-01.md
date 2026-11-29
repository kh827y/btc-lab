# DEC-01 handoff — evaluation of investment decisions

Branch `dev/dec-01`, base B1 `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` (verified: the workspace
HEAD was exactly this commit before the branch was created). Single agent, synthetic data only.
No dependency on another wave-1 branch.

## Status by milestone

| Milestone | State |
|---|---|
| M1 definitions and identities with tests | **Done** (`ea7abc9`) |
| M2 evaluation on synthetic worlds | **Done** (this checkpoint); document sections 4 and 6 follow with M3 |
| M3 claim ceilings and contract proposal | Code present (`ceilings`, `tables`); tables, document and proposal not yet committed |

## Completed (M2)

- `lab/decision.py`: proper scoring rules, causal reference forecasts, the regime worlds
  (random namespace 104), closed-form truths, the Monte Carlo evaluation (`report`),
  `selfcheck` and the command line.
- `tests/test_lab_decision_worlds.py`: 17 tests. `tests/test_lab_decision.py`: 20 tests.
- `docs/lab/results/dec01/evaluation_report.json`: reporting seeds from 104500000, 2000 worlds
  per D1 cell, 400 per D2/D3 cell; 47 exact comparisons, all within Monte Carlo error
  (largest |z| 1.41, limit 3.70); code hash `193c2f77bda91290…`.
- Commands: `python -m lab.decision --selfcheck` (exit 0, 9 checks pass);
  `python -m lab.decision --report --suite report --sims 2000 --risk-sims 400 --workers 2
  --out docs/lab/results/dec01/evaluation_report.json`.

## Completed (M1)

- `lab/decision.py`: decision-problem schema and validation (`problem`), schedule accounting
  (`settle`, `terminal`, `pilot_v1`), identities (`decompose`, `break_even`), the bridge from an
  engine trial to a decision reading (`deferral_spec`, `frame`, `reading`, `skill_series`), path
  risk (`first_passage`, `kaplan_meier`, `path_risk`, `deployment`).
- `tests/test_lab_decision.py`: 19 tests.
- `docs/lab/DECISION_EVALUATION.md`: §1–3 and §5.

## Commands and results

Environment: Python 3.12.3, numpy 2.5.5, scipy 1.18.1, pandas 3.1.1, statsmodels 0.15.0,
arch 9.0.0 (`requirements.txt` and `requirements-lab.txt`).

| Command | Result |
|---|---|
| `python -m unittest discover -s tests` at B1, before any change | 443 tests, OK, none skipped |
| `python -m unittest discover -s tests -p 'test_lab_*.py'` at B1 | 50 tests, OK |
| `python -m unittest tests.test_lab_decision` | 19 tests, OK |
| `python -m unittest discover -s tests -p 'test_lab_*.py'` | 69 tests, OK (50 + 19) |
| `python -m lab demo --out data/dec01_scratch/demo` | Null world: 29 naive hits, nothing promoted. Planted world: candidates promoted with reserve outcome `replicated`, grade R1. 434 ledger records, `replay_matches` true. Matches PLAN-01 §2.1. |

## Acceptance so far

- (a) Identities hold exactly: I1–I5 tested at 1e-12; log-form skill equals the engine's
  `timing_cov` to 1e-15 on the engine's own arrays.
- (b) Pilot arithmetic reproduced exactly on synthetic prices, including unequal fees.
- (e) Grids labelled illustrative: `ILLUSTRATIVE`, and `problem` rejects unlabelled parameters.
- (c), (d), (f): not yet done.

## Assumptions

- The mean log wealth ratio is the primary summary of value; the ratio form is reported beside
  it. Reasons in `DECISION_EVALUATION.md` §3.2. This is a statistical choice, not a utility.
- The break-even drift holds the policy's decisions fixed while the drift is shifted. Exact for
  rules that do not read the price, first-order for price-derived rules.
- Time to recovery here is the first bar at which wealth is back at the budget. DD-001 uses the
  first close at or above the pre-decision high; `first_passage` takes any level, so both are
  available.

## Deviations from the plan

- None in M1.

## Next step

M2: add proper scoring rules and causal reference forecasters for D2/D3, a regime world with
closed-form truth under random namespace 104, Monte Carlo cells for acceptance (c) and (d) on
development seeds with a separate reporting run, and `python -m lab.decision --selfcheck`.
