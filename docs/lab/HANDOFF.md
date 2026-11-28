# Handoff: status, owner decisions, follow-up tasks

Written 28 November 2026 for the owner and for the model that continues this work. It lists
what exists, how far each part has been verified, what the owner has to decide, and which
remaining tasks are routine and which need a strong reasoning model.

Nothing in `lab/` or `docs/lab/` is active. `RESEARCH_POLICY.md`, `RESEARCH_REGISTRY.json`, the
BUY/RISK journals and every locked protocol are unchanged. No market outcome, paid API or
private file was used; every number in these documents comes from synthetic data.

## 1. Owner decisions

| # | Decision | Proposal | If declined |
|---|---|---|---|
| D1 | Evidence zones for real data | Exploration ends 2024-01-01; 2024-01-01 → activation date is reserve generation 1; later observations are prospective (`EVIDENCE_PROTECTION.md` §3, §6) | "No reserve": set `explore_end` to the activation date, so that all existing history is exploration and only later observations can confirm anything |
| D2 | Policy v7 | Review `RESEARCH_POLICY_PROPOSED.md`; approve, amend or reject. On approval follow its §13 | The current policy stays; `lab/` remains a synthetic-only prototype |
| D3 | Scientific parameters | Promotion at adjusted p ≤ 0.10 (measured false-promotion rate 11.1% per null family); reserve budget 2 checks per concept and 30 per generation at one-sided 5% | Any change must be made before the affected results exist |
| D4 | Where protected files live | Reserve snapshots, the evaluator's vault and the benchmark key in a folder that is never mounted into the exploration container and never committed | Without physical separation the reserve is a convention, not protection (`EVIDENCE_PROTECTION.md` §4) |
| D5 | External anchor for frozen candidates | Publish the `candidate_frozen` record hash and the ledger head the same way BUY/RISK receipts are published | A local ledger can be rebuilt by anyone with write access; grades above E2 would rest on trust |
| D6 | Language-model generators | Allowed in exploration, logged with model and prompt identifiers; their families are `adaptive` and are never promoted automatically until task S3 is done | Programmatic generators only |

No decision is needed to import the branch and run the tests or the demo.

## 2. Status

### Implemented and tested (48 tests in `tests/test_lab_*.py`)

- **Contract** `btc-lab/experiment/1` (`lab/spec.py`): strict validation, normalisation with
  defaults, stable identifiers. Rejected by test: unknown fields, lead and negative-lag
  operators, same-bar execution, exploratory specs on reserve data, path-like dataset names.
- **Causal features** (`lab/features.py`) and the **truncation test** (`lab/engine.py`) that
  catches lookahead in fitted signals and plugins, including labels used before they matured.
- **Ledger** (`lab/ledger.py`): append-only hash chain, detection of edits and truncation,
  recovery from a torn last line, single-writer lock, reservation → completion, resume after
  interruption, duplicates recorded and not re-executed, deterministic replay.
- **Access** (`lab/access.py`): exploration snapshots that do not contain reserve rows, content
  hashes, role checks, reserve query budgets, outcome reduced to one of three words with the
  numbers written to a vault outside the exploration environment.
- **Engine** (`lab/engine.py`): families declared before outcomes, fixed-universe enforcement,
  per-bar inference series, family screen, promotion rule with recorded reasons, freezing.
- **Benchmark** (`lab/benchmark.py`, `lab/worlds.py`): 14 benchmark worlds plus two leak
  worlds used by the tests, 11 procedures compared, reserve behaviour of winners,
  adaptive-search experiment. Measured results: `BENCHMARK.md`.
- **Demo** (`python -m lab demo`): the whole path on two synthetic worlds; output quoted in
  `BENCHMARK.md` §6.

### Implemented, incompletely verified

- **Windows.** Lock file, CRLF-insensitive fingerprints and `run_lab_demo.bat` were written for
  Windows and tested only on Linux (Python 3.12.3). Task C5.
- **Path-dependent targets** (`forward_min_return`), **walk-forward linear signals**
  (`linear_wf`) and the **controls baseline**: unit-tested for causality and replay; their
  error rates are not in the benchmark. Under policy §5.6 they may not decide a promotion
  until measured. The engine does not enforce this yet (task C4).
- **Protected benchmark suite**: seeds derived from an owner key are implemented; no protected
  run exists because no key exists.
- **The family test's level.** Measured at 5.8% for a nominal 5% and 11.1% for a nominal 10%
  on the five worlds with unpredictable returns, and at 5.5% and 10.7% over 22 000 searches
  once the Gaussian follow-up is included (`BENCHMARK.md` §3.1, Table 6). The excess of about
  half a point is real and its source is not identified (task S4).
- **Parallel exploration.** One ledger has one writer. Several workers need one ledger each
  and a merge step (task C3).

### Validation not run

The assignment ended under a quota limit. The benchmark was run at one configuration: 2 500
exploration rows, 102 configurations, horizons of 7 and 28 bars, about 62 bars per batch.
Policy §5.6 requires a measurement at the sample size and horizon actually used, so each item
below needs a run before the engine is used on real data (null worlds first, 2 000 searches
per world). Items 1–3 need `N_EXPLORE`, the horizons and the family size to become parameters
of `lab.benchmark.run` (task C9).

1. Horizons of 56 and 90 bars, the "months" end of the owner's range.
2. Shorter samples: 700 and 1 200 exploration rows, where the screen has 17 to 30 batches.
3. Larger families: about 1 000 configurations.
4. Harder drift worlds: regimes of 300 bars or more, near-unit-root features combined with
   drift, and features computed from the price itself (drawdown from the high, trailing
   return, a valuation ratio). `null_drift` covers 100-bar regimes and exogenous features only.
5. Error rates of `forward_min_return`, `linear_wf` and the controls baseline.
6. One protected-suite run with an owner key.
7. Benchmark worlds resampled from exploration-zone market data (task S8).

Also not done: the documents other than `BENCHMARK.md` and the passages quoting measurements
were not re-read line by line against the code after the late change to per-bar inference. A
term scan found no stale statistical statement; a full read is a one-hour routine task.

### Proposals, not implemented

- Process-level isolation of explorer and evaluator (task C1). Until it exists, role checks
  are safeguards against accidents only.
- Execution of confirmatory (level 3) and prospective (level 4) specs. The engine refuses
  them by design; protected rows are reachable only through `Engine.reserve_check`.
- Language-model generators, research memory beyond the ledger, real-data adapters.

### Assumptions the statistics rest on

- The null is "returns are unpredictable from the information used". Then per-bar terms are
  uncorrelated and batch means are roughly independent and symmetric.
- The synthetic worlds (GARCH(1,1) volatility, Student-t shocks, autoregressive features)
  resemble the dependence that matters. They are not a model of Bitcoin.
- A daily signal-to-noise ratio of 0.06–0.12 was used for planted effects. Whether effects of
  that size exist in the market is unknown; smaller ones are not detectable by this search at
  this sample size.

## 3. Routine tasks (inexpensive models)

Each task leaves the protected core (`policy_v7_proposed.json` → `protected_paths`) untouched
unless stated, adds tests, and reruns `python -m unittest discover -s tests`.

- **C1. Isolation.** Add an exploration job to the existing Docker runner that mounts only an
  exploration snapshot folder read-only plus a ledger folder, with no network. Add an
  evaluator job that additionally mounts the protected folder and a vault. Test that the
  exploration container cannot list or read the protected path.
- **C2. Real-data snapshots, measurement only.** For daily OHLC first, write an adapter from
  the existing local history to `lab.access.Dataset` with per-column `availability_lag` and
  `pit` status taken from `DATA.md`. Run `Engine.measure` only. Columns stay `assumed` until
  their publication timing is documented. No outcome statistics.
- **C3. Ledger tooling.** `python -m lab ledger summary` (trials, statuses and resources per
  family and generator); merge of per-worker ledgers into one chain; a helper that prints the
  head hash for external anchoring.
- **C4. Additive contract growth**, one item per change, each with truncation tests, a world
  that exercises it and a benchmark row: exponentially weighted and drawdown-from-high
  transforms; an event-sequence signal; graded positions for partial purchases; forward
  maximum-drawdown and realised-volatility targets. Also make `Engine.decide` hold candidates
  whose inference path has no benchmark measurement.
- **C5. Windows check.** Run the tests and `run_lab_demo.bat` on the owner's machine; confirm
  that `python -m lab verify <output_dir>/ledger.jsonl` (use the reported directory) passes and that the compute
  fingerprint equals the Linux one recorded in `benchmark_dev.json`.
- **C6. Generator context.** Build model prompts only from exploration-zone ledger records.
  Exclude reserve verdicts and any summary of dates after `explore_end`. Record the model
  identifier and a prompt hash in `provenance`.
- **C7. Regression guard.** Add the lab tests to the local Docker test job. Add a small
  benchmark run (`--sims 100 --null-sims 400`) to be executed whenever a protected file
  changes, and regenerate `BENCHMARK.md` tables with `python -m lab tables`.
- **C8. Model-generated specs on synthetic worlds.** An adapter that asks an inexpensive
  model for contract JSON, validates it and runs it on benchmark worlds only. Report how many
  specs are invalid, duplicate or leaking, and compare discoveries with `search.grid`. Paid
  calls are started by the owner.
- **C9. Benchmark parameters and the runs listed under "Validation not run".** Expose
  `N_EXPLORE`, horizons and family size in `lab.benchmark.run` and the command line without
  changing the default results (`benchmark_dev.json` must still reproduce). Run items 1–6,
  commit one JSON per run and add its tables to `BENCHMARK.md`. New world kinds are appended
  to the end of `lab.worlds._STREAM`; that tuple is never reordered, so existing worlds keep
  their random streams. Report any null rate whose interval excludes the nominal level; do
  not tune the method in response (that is task S4).

## 4. Tasks for a strong reasoning model

- **S1. Prospective and sequential design.** Monitoring rules for frozen candidates and for
  decision policies as observations arrive: anytime-valid tests or alpha spending, the yearly
  error budget across candidates, and honest power statements with few episodes.
- **S2. Estimates for promoted candidates.** Selection-corrected effect sizes and intervals
  (conditional inference on winners) on batch means, so that E2 records stop reporting the
  inflated in-sample estimate (`BENCHMARK.md` Table 4 shows the size of the inflation).
- **S3. Calibrating adaptive and model-driven search.** Re-running a search procedure under
  the null is valid in the simulation (Table 5). Establish whether it is feasible for a
  language-model loop, whether the model behaves the same on surrogate data, and what may be
  claimed if it does not.
- **S4. Size distortions.** Explain or remove the roughly one-point excess of the family test.
  Map the bias from features that respond to returns over persistence, feedback strength,
  horizon and sample length, down to the 700-row reserve.
- **S5. Batch design and other targets.** Choice of batch number and length; power when an
  effect is concentrated in one regime; a more powerful treatment of path-dependent targets;
  families that span several datasets or frequencies.
- **S6. Reserve economics.** Granularity of the concept key, information leaked by a sequence
  of three-word verdicts, generation length, and when to release a generation.
- **S7. Decision policies.** Express the owner's real alternatives (buy now, wait, buy part)
  as contract objects and define the level 4 comparison on equal capital and horizon, including
  missed upside, costs and risk.
- **S8. Benchmark realism and self-improvement.** Worlds resampled from exploration-zone
  market data; governance of the protected suite so that an optimiser tuning the lab's methods
  cannot overfit the development worlds.

## 5. Notes for the integrator

- Run: `pip install -r requirements-lab.txt`, then `python -m unittest discover -s tests` and
  `python -m lab demo --out data/lab/demo-unique`. The demo refuses an existing output directory; the Windows launcher uses a fresh timestamped directory. Without the three extra packages the statistical lab tests are skipped
  and the dashboard is unaffected.
- A trial key is the hash of the computation, the dataset content and the code fingerprint of
  six files (`lab.policy.COMPUTE_PATH`). Changing any of them makes old and new results
  distinct on purpose. After such a change rerun the benchmark and update `BENCHMARK.md`.
- Ledger record kinds and contract fields are append-only. New optional fields with defaults
  keep old identifiers valid; anything else needs a new contract version.
- `lab/search.py`, `lab/worlds.py`, `lab/demo.py` and `lab/report.py` may be changed freely.
  Everything in `protected_paths` changes only with review, because it decides how evidence is
  graded.
- Reports and ledgers produced locally belong under `data/lab/` (ignored by Git). Only
  `benchmark_dev.json`, `adaptive_dev.json` and `centring_dev.json` are committed, as the
  source of the tables.
- Do not point the engine at real outcomes before D1 and D4 are settled and C1 and C2 are done.
