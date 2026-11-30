# RISK-01A handoff — risk-forecast track: targets, scores, references, tests

Task: `docs/lab/assignments/P1/RISK-01A.md` (with `COMMON.md`). Branch `dev/risk-01a`, created
from BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f` (`integration/p1-prep`). Namespace 128.
Preparatory work on synthetic worlds: no method here is accepted, and nothing is a statement
about a market.

**State: M3 complete — the reporting run was made once, in one session, on the frozen code and
protocol, and its tables are rendered. `REPORT.md` and `CONTRACT_PROPOSAL.md` (M4) are not
written at this commit.**

## 1. Milestones

| Milestone | Content | Commit |
|---|---|---|
| M1 | Definitions, scores, reference models, worlds, runner, decision script, tests, seed declaration. No tuning or reporting seed drawn | `32f1a73` |
| M2 | Suite `refs` and suite `tune` on tuning seeds; choice of references and tests; `PROTOCOL.md` frozen. No reporting seed drawn | `b0ff41a` |
| M3 | Reporting run (single session, 5 200 s); `report.json`, `tables.md`, `decisions.json`, `combinations.csv`, `power.csv` | this commit |
| M4 | `REPORT.md`, `CONTRACT_PROPOSAL.md`, final handoff | pending |

## 2. Files (all inside the assigned ownership)

| File | Content |
|---|---|
| `lab/risk01a.py` | Targets (realised variance, forward minimum, maximum drawdown), scores, simple references, tests of a mean loss difference |
| `lab/risk01a_worlds.py` | Worlds `make(kind, seed, n, **params) -> (Dataset, truth)`; streams `[128, stream, seed]` |
| `lab/risk01a_sim.py` | Suites `smoke`, `refs`, `tune`, `report`; resumable runner; declaration writer |
| `lab/risk01a_tables.py` | Selection rules, decision rule of criterion (a), tables |
| `tests/test_lab_risk01a.py` | 50 tests |
| `docs/lab/results/risk01a/declaration.json` | Seed blocks, lanes, grids, constants, selection rules |
| `docs/lab/results/risk01a/refs.json`, `tuning.json` | Tuning-seed outputs (code `cbe1ae192ad8`); every candidate test with its counts, chosen or not |
| `docs/lab/results/risk01a/choice.json` | Best reference per world and the tests chosen, with the hashes of the two files above |
| `docs/lab/results/risk01a/PROTOCOL.md` | Frozen protocol: cells, counts, decision rules, known limits |
| `docs/lab/results/risk01a/report.json` | The reporting run (code `cbe1ae192ad8`, choice `b029ba962a2e`) |
| `docs/lab/results/risk01a/tables.md`, `decisions.json`, `combinations.csv`, `power.csv` | Rendered from `report.json` by the frozen `lab/risk01a_tables.py` |
| `docs/lab/handoffs/RISK-01A.md` | This file |

## 3. Design in brief

- **Path.** 1 000 history bars, then 2 500 prospective bars. Every reference is fitted causally;
  a sample of n bars is the first n prospective bars of the path (cells of different n share
  paths). A decision at bar t uses returns up to t; the label covers bars t+1 .. t+h.
- **Targets and scores (14 pairs).** Realised variance with squared log error and QLIKE; for
  realised variance, maximum drawdown and forward minimum each: a risk-tail quantile (pinball),
  an exceedance event fixed on history (Brier, logarithmic) and a 19-level distribution (CRPS).
- **References.** Unconditional, rolling 28/90/365, EWMA 0.94/0.97, GARCH(1,1) by `arch`, daily
  HAR; each raw and calibrated to the score (16 point references). Distribution references:
  empirical (expanding, rolling 365), Gaussian-implied and filtered-empirical on each variance
  reference (18).
- **Null design.** Six volatility worlds x five price-independent features (stationary, near
  unit root, trending, and the last two after the lab's trailing z-score) x three modes:
  `sym_best` (reference tilted by +c·feature against −c·feature: equal accuracy exactly, by the
  sign symmetry of the feature), `nest_best` (reference times exp(coefficient x feature), the
  coefficient estimated on history and frozen), `sym_stress` (the symmetric pair on a
  non-adaptive reference, raw features only).
- **Tests.** Diebold–Mariano with the Harvey–Leybourne–Newbold correction, Bartlett long-run
  variance with normal and with fixed-b critical values, batch means, non-overlapping windows,
  and for QLIKE the same after the exact regrouping over realisation bars.
- **Alternatives.** A feature that leads log variance (three strengths) and the two-state world
  of CONF-01A's risk experiment (state seen exactly, or 75% of the time); CONF-01A's own
  comparison is also measured again on this task's seeds.

## 4. Seeds (namespace 128)

Seed of simulation i of lane L: `base + spacing·L + i`; lanes and ranges are in
`declaration.json`.

| Block | Range | Used so far | State |
|---|---|---|---|
| test / development | 0–999 999 | unit tests (seeds below 100); development pilots with suite `smoke` (lanes 0–22, seeds `10 000·L + i`, i < 120); timing at 500 001–500 005; random-walk table (stream `table`, seed 0) and its checks (seeds 7, 11) | never reported |
| tune | 1 000 000–49 999 999 | `refs`: 1 000 000 + 100 000·L + i, L = 0..10, i < 200 (1 000 000–2 000 199). `tune`: 10 000 000 + 100 000·L + i, L = 0..5, i < 600 (10 000 000–10 500 599) | **spent** |
| report | 50 000 000 and above | 50 000 000 + 100 000·L + i: null worlds L = 0..5, i < 2 100; alternatives L = 6..10, i < 1 000; CONF-01A comparison L = 20..22, i < 2 000 (50 000 000–52 201 999 in lanes) | **spent** |

## 5. Commands and results

| Command | Result | Runtime |
|---|---|---|
| `python -m unittest discover -s tests` at BASE | 970 tests, 2 failures, 1 skip: the three named in COMMON §2 | 4 min 27 s |
| `python -m unittest tests.test_lab_risk01a` | 45 tests, OK | 17 s |
| `python -m lab.risk01a_sim --declare docs/lab/results/risk01a/declaration.json` | written; code `cbe1ae192ad8` | under 1 s |
| `python -m lab.risk01a_sim --suite refs --out docs/lab/results/risk01a/refs.json` | 110/110 tasks, one session | 533 s |
| `python -m lab.risk01a_tables --select-refs docs/lab/results/risk01a/refs.json` | best reference per world, target/score and horizon in `choice.json` | under 1 s |
| `python -m lab.risk01a_sim --suite tune --out docs/lab/results/risk01a/tuning.json` | 180/180 tasks, one session | 1 162 s |
| `python -m lab.risk01a_tables --select-tests docs/lab/results/risk01a/tuning.json` | chosen: `hln`, `sub`, `nw3`, `fb05`, `bm4`; per bar `iid`, `fb02`, `bm4` | 2 s |
| `python -m lab.risk01a_sim --suite report --out docs/lab/results/risk01a/report.json` | 910/910 tasks, **one session, not interrupted, not restarted** | 5 200 s |
| `python -m lab.risk01a_tables --render docs/lab/results/risk01a --out docs/lab/results/risk01a/tables.md` | 1 460 combinations, 7 300 power entries | 3 s |

Tuning shares of passing null entries (rule in `declaration.json`; table in `PROTOCOL.md` §5):
`fb05` 0.649, `fb02` 0.622, `bm4` 0.618, `fb10` 0.606, `sub` 0.512, `bm8` 0.511, `bm12` 0.461,
`bm12h1` 0.453, `hln` 0.344, `nw3` 0.213, `nw1` 0.190; per bar `fb05` 0.679, `fb02` 0.674,
`bm4` 0.667, `fb10` 0.618, `bm8` 0.590, `bm12` 0.555, `iid` 0.189. These are tuning numbers
on 600 paths per world; they chose the tests and are not evidence of validity.

Environment: Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, statsmodels 0.15.0,
arch 9.0.0 (`pip install -r requirements-lab.txt` plus `pandas==3.1.1`; the sandbox image had
pandas 3.1.2 and no lab dependencies). Two cores.

## 5a. Criterion (a) on the reporting run, as decided by `lab/risk01a_tables.py`

1 460 combinations of target/score, horizon, bars and test; 78 null cells each
(`decisions.json`, `combinations.csv`).

| Reading | Valid | Failed | Incomplete | Status of criterion (a) |
|---|---|---|---|---|
| `strict`, every feature (the criterion as written, both tails and the mean in every cell) | 0 | 1 404 | 56 | **not met** by any combination |
| `upper`, every feature (nested cells on the upper tail only) | 33 | 1 363 | 64 | met by 33 combinations, **not met** by 1 427 |
| `upper`, stationary or standardised features only (`_d1`) | 324 | 869 | 267 | a smaller domain, outside which use is refused |
| `strict`, `_d1` | 0 | 1 398 | 62 | **not met** |
| `stress` (non-adaptive reference), every raw feature | 0 | 1 413 | 47 | **not met** |

The numbers behind each row and the worst cell of every combination are in `combinations.csv`.

## 6. Development pilots (test seeds only) and what they changed

Four pilots of suite `smoke` at 40–120 paths per cell, before the declaration:

1. The symmetric pair with a tilt of 0.25 over-rejected in the constant-volatility world. Cause,
   analytical: QLIKE is asymmetric, so given the feature the two tilted forecasts differ by
   about −(c·z)³/3 per bar, and a noisy reference has E[y/f] > 1, which adds 2·c·z·(E[y/f] − 1).
   The tilt was set to 0.05 and score-calibrated references were added (`c:<name>`).
2. `bm4` was never computed (batch length rounded up left three batches). Fixed; the rule is
   now k = min(K, P // L), L = max(m·h, P // K).
3. In the slow-decline world, raw trending and near-unit-root features rejected in 15–28% of
   paths for most tests. The trailing z-score features were added to measure the remedy, and
   the decision script reports every reading twice: over all features (the criterion as
   written) and over stationary or standardised features only.
4. End-to-end check of selection and rendering.

No pilot used a tuning or reporting seed. The pilots are not evidence.

## 7. Not verified

Everything statistical: no size, power or duration number exists yet. Windows was not run.

## 8. Assumptions

- A forecast is issued at the close of bar t for the next h bars (execution lag 0). The engine's
  label has a lag parameter; the functions accept it, the simulations do not vary it.
- Daily volatility 3% and drift 0.0005 (`lab.worlds`), as planning constants only.
- The exceedance threshold is the 80% (20% for the minimum) quantile of the history labels,
  fixed before the first prospective bar.

## 9. Open questions for the coordinator

1. **Reading of criterion (a) for nested candidates.** With a frozen estimated coefficient the
   candidate is worse than the reference in finite samples, so the lower tail ("candidate
   worse") is a true alternative and the mean statistic is negative by construction. Reading A
   (`strict`): both tails and the mean are required in every cell, nested ones included.
   Reading B (`upper`): nested cells are judged on the upper tail only, exact-null cells on both
   tails and the mean. Both are computed and reported; no choice is made here.
2. **Which reference defines "every null world".** Criterion (d) makes the comparison one
   against the best simple reference, so the binding cells use it. The same pair on a
   non-adaptive reference is reported as `stress` and is not part of readings A and B.

## 10. Next step

Write `REPORT.md` and `CONTRACT_PROPOSAL.md` from `tables.md`, run the full test suite, and
complete this handoff (M4). The code under `lab/risk01a*.py` stays as frozen.
