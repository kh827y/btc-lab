# RISK-01A handoff — risk-forecast track: targets, scores, references, tests

Task: `docs/lab/assignments/P1/RISK-01A.md` (with `COMMON.md`). Branch `dev/risk-01a`, created
from BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f` (`integration/p1-prep`). Draft pull request
#76 into `integration/p1-prep`. Namespace 128. Preparatory work on synthetic worlds: no method
here is accepted, and nothing is a statement about a market.

**State: complete as assigned (M1–M4), with acceptance criterion (a) reported as NOT MET as
written.** The reporting run was made once, in one session, on the code and protocol frozen
before it. This run is not acceptance; the coordinator re-measures on namespace 130.

## 1. Milestones

| Milestone | Content | Commit |
|---|---|---|
| M1 | Definitions, scores, reference models, worlds, runner, decision script, tests, seed declaration. No tuning or reporting seed drawn | `32f1a73` |
| M2 | Suite `refs` and suite `tune` on tuning seeds; choice of references and tests; `PROTOCOL.md` frozen. No reporting seed drawn | `b0ff41a` |
| M3 | Reporting run (single session, 5 200 s); `report.json`, `tables.md`, `decisions.json`, `combinations.csv`, `power.csv` | `183a0a8` |
| M4 | `REPORT.md`, `CONTRACT_PROPOSAL.md`, this handoff | this commit (SHA in the pull request description) |

`lab/risk01a.py`, `lab/risk01a_worlds.py`, `lab/risk01a_sim.py` and `lab/risk01a_tables.py` are
byte-identical from M1 to the final commit (`git diff 32f1a73..HEAD -- lab/` is empty).

## 2. Acceptance criteria

1 460 combinations of target/score, horizon, bars and test; 78 null cells each. Decided by
`lab/risk01a_tables.py` from `report.json`; numbers in `decisions.json` and `combinations.csv`.

| Criterion | Numbers | Status |
|---|---|---|
| (a) valid combinations hold their level in every null world (Wilson upper ≤ 7.5% on ≥ 2 000 simulations, mean within ±0.1); all others reported failed or incomplete | Reading `strict` (as written: both tails and the mean in every cell): 0 valid, 1 404 failed, 56 incomplete. Reading `upper` (nested cells on the upper tail only): 33 valid, 1 363 failed, 64 incomplete. `upper` on stationary or standardised features only: 324 valid, 869 failed, 267 incomplete. `stress` (non-adaptive reference): 0 valid, 1 413 failed, 47 incomplete | **not met as written**; no combination is reported as valid without qualification; none is omitted |
| (b) VAL-01 mechanism among the null cells for every target, stated first | Largest one-sided rate at nominal 5%: 50.4% [48.2, 52.5] (1058/2100) against a non-adaptive reference; with the best test (`bm4`) against the best reference 7.2% [6.2, 8.4] to 13.8% [12.4, 15.3] per target/score. Present for every target, score and test | **met** (the mechanism is reported; it is not removed) |
| (c) power tables reproduced by one command; every entry with count and interval | `python -m lab.risk01a_tables --render docs/lab/results/risk01a`; 7 300 entries in `power.csv`; T4 | **met** |
| (d) references scored on the same worlds; best reference per world | T3; `choice.json`; frozen reference is also the best on reporting paths in 535 of 616 entries | **met** |
| (e) tuning and reporting seeds disjoint, declared before use; protocol committed before the reporting run | declaration `32f1a73`; protocol `b0ff41a`; `report.json` carries code `cbe1ae192ad8` and choice `b029ba962a2e`; tests in `CommittedResultTest` | **met** |
| (f) analytical, simulated, quoted and judgment separated; references marked checked or not | marks [A][S][T][Q][J] in `REPORT.md`; §8 (no source was opened; all quoted from memory, marked not checked) | **met** |
| (g) nothing outside "Owns" differs from BASE | §12 | **met** |

Other measured results (details and intervals in `REPORT.md`, `tables.md`):

- Tests, reading `upper`, valid / failed / incomplete over all features and over stationary
  features: `bm4` 16/218/46 and 128/20/132; `fb05` 15/261/4 and 105/96/79; `sub` 2/278/0 and
  53/190/37; `hln` 0/269/11 and 11/253/16; `nw3` 0/280/0 and 0/280/0; `pb_fb02` 0/20/0 and
  11/9/0; `pb_bm4` 0/17/3 and 16/1/3; `pb_iid` 0/20/0 and 0/20/0.
- Power against the best simple reference (1 000 paths per cell, valid tests only): nothing
  confirmable within 365, 700 or 1 065 bars (0 confirmable; 0, 3 and 6 marginal; 105, 147 and
  154 not confirmable; 175, 130 and 120 without a valid test, of 280 entries each). Best:
  7-bar variance, 64.1% [61.1, 67.0] (641/1000) at 1 065 bars and 83.5% [81.1, 85.7] (835/1000)
  at 2 500.
- CONF-01A result 9 re-measured (2 000 paths): log variance at 7 bars 89.9% [88.5, 91.1]
  (1775/1975) at 365 bars; at 28 bars 45.7% [43.4, 48.1] (803/1756), 74.0% [72.0, 75.9]
  (1473/1990) and 90.6% [89.2, 91.8] (1812/2000) at 365, 700 and 1 065; at 90 bars refused
  below 1 500 bars, then 31.0% (616/1985); binary decline at 28 bars 3.2% (37/1166), 8.0%
  (144/1793), 15.3% (298/1953). Confirmed in direction; "one to two years up to 28 bars" reads
  "one year at 7 bars, about three at 28" with a test that holds its level.

## 3. Files (all inside the assigned ownership)

| File | Content |
|---|---|
| `lab/risk01a.py` | Targets, scores, simple references, tests of a mean loss difference |
| `lab/risk01a_worlds.py` | Worlds `make(kind, seed, n, **params) -> (Dataset, truth)`; streams `[128, stream, seed]` |
| `lab/risk01a_sim.py` | Suites `smoke`, `refs`, `tune`, `report`; resumable runner; declaration writer |
| `lab/risk01a_tables.py` | Selection rules, decision rule of criterion (a), tables |
| `tests/test_lab_risk01a.py` | 51 tests |
| `docs/lab/results/risk01a/declaration.json` | Seed blocks, lanes, grids, constants, selection rules |
| `docs/lab/results/risk01a/refs.json`, `tuning.json` | Tuning-seed outputs (code `cbe1ae192ad8`); every candidate test with its counts, chosen or not |
| `docs/lab/results/risk01a/choice.json` | Best reference per world and the tests chosen, with the hashes of the two files above |
| `docs/lab/results/risk01a/PROTOCOL.md` | Frozen protocol |
| `docs/lab/results/risk01a/report.json` | The reporting run (code `cbe1ae192ad8`, choice `b029ba962a2e`) |
| `docs/lab/results/risk01a/tables.md`, `decisions.json`, `combinations.csv`, `power.csv` | Rendered from `report.json` by `lab/risk01a_tables.py` (sha256 `cddb5de45984…`) |
| `docs/lab/results/risk01a/REPORT.md` | Definitions, analysis, results, literature register, judgment, limits |
| `docs/lab/results/risk01a/CONTRACT_PROPOSAL.md` | Proposal for contract v2 as `extensions["RISK-01A"]` under v1 |
| `docs/lab/handoffs/RISK-01A.md` | This file |

Hashes: simulation code `cbe1ae192ad869a31fefd0cc0fc1423d69b97dd3f26d8350ce7e592d1df9bbdb`;
`report.json` `c37c2540febf039f6c06e77d0a2ec5431ae7f6e1889c5d935da77e498b964833`.

## 4. Design in brief

- **Path.** 1 000 history bars, then 2 500 prospective bars. Every reference is fitted causally;
  a sample of n bars is the first n prospective bars of the path (cells of different n share
  paths). A decision at bar t uses returns up to t; the label covers bars t+1 .. t+h.
- **Targets and scores (14 pairs).** Realised variance with squared log error and QLIKE; for
  realised variance, maximum drawdown and forward minimum each: a risk-tail quantile (pinball),
  an exceedance event fixed on history (Brier, logarithmic) and a 19-level distribution (CRPS).
- **References.** Unconditional, rolling 28/90/365, EWMA 0.94/0.97, GARCH(1,1) by `arch`, daily
  HAR; each raw and calibrated to the score. Distributions: empirical (expanding, rolling 365),
  Gaussian-implied and filtered-empirical on each variance reference.
- **Null design.** Six volatility worlds × five price-independent features × three modes:
  `sym_best` (reference tilted by +c·feature against −c·feature: equal accuracy exactly),
  `nest_best` (reference times exp(frozen coefficient × feature)), `sym_stress` (the symmetric
  pair on a non-adaptive reference, raw features only).
- **Tests reported.** `hln`, `sub`, `nw3`, `fb05`, `bm4`; for QLIKE also `pb_iid`, `pb_fb02`,
  `pb_bm4` after the exact regrouping over realisation bars.

## 5. Seeds (namespace 128)

Seed of simulation i of lane L: `base + spacing·L + i`; lanes and ranges in `declaration.json`.

| Block | Used | State |
|---|---|---|
| test / development, 0–999 999 | unit tests (seeds below 100; suite `smoke` in tests: `10 000·L + i`, L = 0..22, i < 10); development pilots with suite `smoke` (same lanes, i < 120); timing and profiling at 500 001–500 005; development check of event scores at 600 000–600 039; random-walk table (stream `table`, seed 0) and checks of it and of the fixed-b values (stream `table`, seeds 7 and 11) | never reported |
| tune, 1 000 000–49 999 999 | `refs`: 1 000 000 + 100 000·L + i, L = 0..10, i < 200. `tune`: 10 000 000 + 100 000·L + i, L = 0..5, i < 600 | **spent**: 1 000 000–2 000 199 and 10 000 000–10 500 599 (the lanes inside). Not drawn: everything else in the block; 20 000 000–49 999 999 is left clear for a later protocol |
| report, 50 000 000 and above | 50 000 000 + 100 000·L + i: null worlds L = 0..5, i < 2 100; alternatives L = 6..10, i < 1 000; CONF-01A comparison L = 20..22, i < 2 000 | **spent**: 50 000 000–52 201 999 (the lanes inside). Not drawn: 60 000 000 and above |

## 6. Commands, results, runtimes (two cores)

| Command | Result | Runtime |
|---|---|---|
| `python -m unittest discover -s tests` at BASE | 970 tests, 2 failures, 1 skip: the three named in COMMON §2 | 4 min 27 s |
| `python -m lab.risk01a_sim --declare docs/lab/results/risk01a/declaration.json` | written; code `cbe1ae192ad8` | under 1 s |
| `python -m lab.risk01a_sim --suite refs --out docs/lab/results/risk01a/refs.json` | 110/110 tasks, one session | 533 s |
| `python -m lab.risk01a_tables --select-refs docs/lab/results/risk01a/refs.json` | best reference per world, target/score and horizon in `choice.json` | under 1 s |
| `python -m lab.risk01a_sim --suite tune --out docs/lab/results/risk01a/tuning.json` | 180/180 tasks, one session | 1 162 s |
| `python -m lab.risk01a_tables --select-tests docs/lab/results/risk01a/tuning.json` | chosen: `hln`, `sub`, `nw3`, `fb05`, `bm4`; per bar `iid`, `fb02`, `bm4` | 2 s |
| `python -m lab.risk01a_sim --suite report --out docs/lab/results/risk01a/report.json` | 910/910 tasks, **one session, not interrupted, not restarted** | 5 200 s |
| `python -m lab.risk01a_tables --render docs/lab/results/risk01a --out docs/lab/results/risk01a/tables.md` | 1 460 combinations, 7 300 power entries | 3 s |
| `python -m unittest tests.test_lab_risk01a` | 51 tests, OK | 19 s |
| `python -m unittest discover -s tests` on the final tree | 1 021 tests = 970 of BASE + 51 of this task; 2 failures and 1 skip, exactly the three named in COMMON §2 (`test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided`, `test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`; skip `test_lab_adaptive.GuidanceTest.test_committed_results_were_produced_by_this_code`); no other failure, error or skip | 4 min 41 s |

Tuning shares of passing null entries (rule in `declaration.json`; table in `PROTOCOL.md` §5):
`fb05` 0.649, `fb02` 0.622, `bm4` 0.618, `fb10` 0.606, `sub` 0.512, `bm8` 0.511, `bm12` 0.461,
`bm12h1` 0.453, `hln` 0.344, `nw3` 0.213, `nw1` 0.190; per bar `fb05` 0.679, `fb02` 0.674,
`bm4` 0.667, `fb10` 0.618, `bm8` 0.590, `bm12` 0.555, `iid` 0.189. Rejected candidates stay in
`tuning.json`; they were not run on reporting seeds.

Environment: Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, statsmodels 0.15.0,
arch 9.0.0 (`pip install -r requirements-lab.txt` plus `pandas==3.1.1`; the sandbox image had
pandas 3.1.2 and no lab dependencies). Linux, two cores. The existing suite prints
`fatal: 'refs/hoplite/staged/alpha/dev/research' - not a valid ref` several times in this
sandbox, at BASE as well; it comes from tests outside this task and fails nothing.

## 7. Development pilots (test seeds only) and what they changed, before the declaration

Four pilots of suite `smoke` at 40–120 paths per cell:

1. The symmetric pair with a tilt of 0.25 over-rejected in the constant-volatility world. Cause,
   analytical: QLIKE is asymmetric, so the two tilted forecasts differ by about −(c·z)³/3 per
   bar, and a noisy reference has E[y/f] > 1, which adds 2·c·z·(E[y/f] − 1). The tilt was set to
   0.05 and score-calibrated references were added (`c:<name>`).
2. `bm4` was never computed (batch length rounded up left three batches). Fixed; the rule is
   k = min(K, P // L), L = max(m·h, P // K).
3. In the slow-decline world, raw trending and near-unit-root features rejected in 15–28% of
   paths for most tests. The trailing z-score features were added to measure the remedy, and
   the decision script reports every reading over all features and over stationary or
   standardised features only.
4. End-to-end check of selection and rendering.

No pilot used a tuning or reporting seed. The pilots are not evidence.

## 8. Not verified

- Anything outside these synthetic worlds; any market relationship.
- A second full run of the reporting suite (determinism is tested on the small suite: chunk
  merging, resume, byte-identical tables from the committed `report.json`).
- Windows. Only Linux, Python 3.12.3 was run.
- The literature: no source was opened; `REPORT.md` §8 marks every quotation "not checked".
  The fixed-b critical values were checked by simulation only.
- Execution lag above 0, decision steps above 1, intraday data, sequential looks.
- The explanation of uncomputed event-score paths rests on a 40-path development check.

## 9. Deviations

From the protocol: none. No code, constant, cell or rule changed after `b0ff41a`; no cell was
rerun. Three statements in `REPORT.md` were computed after the results were seen and are
labelled as binding nothing (§5.3 breakdown by cause, §5.4 development check, §5.6 chance
approximation). After the freeze, tests were added to `tests/test_lab_risk01a.py` (committed
results reproduce; the proposal's extension leaves `compute_id` unchanged); the test file is
not part of the frozen code hash.

From the assignment:

1. Realised volatility is treated as the monotone transform of realised variance; quantile and
   event forecasts carry over, and no separate simulation was run for a mean forecast of
   volatility.
2. Improvement sizes are the measured consequences of five alternative cells, not a grid
   dialled to chosen sizes; the QLIKE ratio, R² gain and pinball gain of each cell are reported
   with its power.
3. The worlds are this task's own (`lab/risk01a_worlds.py`). `validation.val01.worlds` and
   `lab.markets` were read, not simulated; `lab.conf01a_worlds` supplies two building blocks
   (`_unit_shocks`, `markov_sign`) and the definition of the two-state world.
4. Squared error is applied to the logarithm of realised variance against a log-calibrated
   forecast, and QLIKE to a mean-calibrated one (reason in `REPORT.md` §2 and §3.2).
5. CRPS is the quantile-grid form (twice the mean pinball loss over 19 levels), not the exact
   integral.
6. Event scores are mostly incomplete (2 100 paths per world left too little margin for paths
   in which the loss difference is constant). Reported as incomplete; not rerun.

## 10. Assumptions

- A forecast is issued at the close of bar t for the next h bars (execution lag 0).
- Daily volatility 3% and drift 0.0005 (`lab.worlds`), as planning constants only.
- The exceedance threshold is the 80% (20% for the minimum) quantile of the history labels,
  fixed before the first prospective bar.
- "Best simple reference" is chosen per world on tuning seeds and frozen; a real study does
  not know its world (the proposal fixes a set and a selection rule on history instead).
- "Confirmable" means a lower Wilson bound of at least 0.80 for the best valid detection rate;
  a reporting convention of the protocol, not an acceptance criterion.

## 11. Unresolved items, disagreements, requests

Open questions (both readings recorded; none is chosen here):

1. **Coordinator: reading of criterion (a) for nested candidates.** With a frozen estimated
   coefficient the candidate is worse than the reference in finite samples, so the lower tail
   is a true alternative and the mean statistic is negative by construction. Reading A
   (`strict`): both tails and the mean in every cell; then no combination can be valid and the
   criterion is unreachable for nested cells whatever the test. Reading B (`upper`): nested
   cells judged on the upper tail, exact-null cells on both tails and the mean; then 33
   combinations are valid over every feature. Both are in `combinations.csv`.
2. **Coordinator: is the smaller domain acceptable?** 324 combinations are valid only for
   stationary or causally standardised features. That needs a causal screen for the feature
   class, which this task did not build. Without it the class is a declaration.
3. **Owner (decision O-11, PLAN-01 §4.10): what the risk track is meant to confirm.** Reading
   A: "a forecast beats the best simple reference". On these worlds that is not confirmable
   within three years at any horizon for improvements of up to 14% in QLIKE. Reading B: "a
   state is associated with later variance" (CONF-01A result 9). That is detectable in one
   year at 7 bars and about three at 28, and it does not show an improvement over a reference
   model. The two differ by years of prospective data. Not decided here.

Disagreements:

- **PLAN-01 §4.10**, ceiling "risk state … prospectively confirmable within months, scored
  with proper scoring rules against the RISK-journal references": not supported for a score
  comparison against the best simple reference on these worlds (`REPORT.md` §6.4, §7.1).
- **CONF-01A result 9**, "within one to two years at horizons up to 28 bars": at 28 bars
  74.0% after two years and 90.6% after three with a test that holds its level.
  `lab/conf01a_sim.py::risk_chunk` compares a Welch statistic with the normal critical value
  `C.zq(NOMINAL)` on as few as 12 windows; its own report gives null rejection of 4–8%. Minimal
  reproduction of the difference: table T6 here (Welch–Satterthwaite p-values; null 4.2–5.7%)
  against table B12 there. Not fixed (not owned).
- **The assignment's criterion (a)** cannot be met by any test for a nested candidate under
  its literal reading (question 1).

Requests:

- STAT-04 / coordinator: ICD-G has no coordinate for the feature class or the reference
  policy; a measurement file for this track would need them (or `extensions`). No ICD-G file
  was written by this task; its result files use their own format.
- CORE-02: see `CONTRACT_PROPOSAL.md` §6 (where the comparison is computed; a causal screen
  for the feature class; truncation tests for score calibration).
- This task imports private helpers of other modules: `lab.conf01a_worlds._unit_shocks`,
  `lab.policy._file_hash`; and `lab.decision.pinball/brier/log_score`, `lab.features.apply`,
  `lab.worlds.DAILY_VOL/DRIFT`. A rename there breaks `lab/risk01a*.py`.

## 12. `git diff --name-only BASE..HEAD`

```
docs/lab/handoffs/RISK-01A.md
docs/lab/results/risk01a/CONTRACT_PROPOSAL.md
docs/lab/results/risk01a/PROTOCOL.md
docs/lab/results/risk01a/REPORT.md
docs/lab/results/risk01a/choice.json
docs/lab/results/risk01a/combinations.csv
docs/lab/results/risk01a/decisions.json
docs/lab/results/risk01a/declaration.json
docs/lab/results/risk01a/power.csv
docs/lab/results/risk01a/refs.json
docs/lab/results/risk01a/report.json
docs/lab/results/risk01a/tables.md
docs/lab/results/risk01a/tuning.json
lab/risk01a.py
lab/risk01a_sim.py
lab/risk01a_tables.py
lab/risk01a_worlds.py
tests/test_lab_risk01a.py
```

## 13. Next step

The coordinator decides the reading of criterion (a) and re-measures the 33 (or 324)
candidate-valid combinations on namespace 130. If the track continues: a new protocol on fresh
seeds (tuning 20 000 000 and above, reporting 60 000 000 and above) that completes the event
cells with more paths or drops them, measures a causal screen for the feature class, adds the
Clark–West form for nested candidates, and sets alternative cells to stated improvement sizes;
then CONF-01 can take the valid cells into its prospective design. Nothing in this branch
should be merged as an accepted method.
