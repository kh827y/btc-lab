# BENCH-01 handoff

Task: PLAN-01 wave 1, BENCH-01 — market-like synthetic worlds and whole-pipeline tournament.
Branch `dev/bench-01`, base B1 `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` (verified with
`git rev-parse HEAD` before the first edit). Single agent, synthetic data only, no external
model or paid call, no real outcome, no protected data. No dependency SHAs: wave 1 builds on
B1 alone. The main document is `docs/lab/BENCHMARK_V2.md`; this file records state.

## State

| Milestone | State | Commit |
|---|---|---|
| M1 interface document and trap worlds | done | `227ef6d` |
| M2 generators with stylized-fact tests | done | `4324218` |
| M3 effect library and tournament | done: code `ed9d746`, `af59ffe`; results in the commit that adds `dev_baseline.json` | |
| M4 governance document | done (`docs/lab/BENCHMARK_V2.md` §8; a proposal: no key exists, no protected run made) | |

Nothing outside BENCH-01's files was changed (`git diff --name-only a818d4b..HEAD`):
`lab/markets/`, `lab/tournament.py`, `tests/test_lab_markets*.py`,
`docs/lab/BENCHMARK_V2.md`, `docs/lab/results/bench01/`, this file. `lab/benchmark.py`,
`lab/worlds.py`, `lab/evaluate.py`, `lab/engine.py` and every coordinator file are untouched;
the compute fingerprint is still `113ad4f591ea46b1283f19cd9ce01da8d98d3568dcee47e30f9daf3d484464d0`.

## What exists

| File | Content |
|---|---|
| `lab/markets/__init__.py` | ICD-C `make(kind, seed, n, **params)`; frozen stream table in namespace 103; seed blocks `tune` 0–999, `dev` 1000–99 999, `oracle` 100 000–199 999, `protected` from the owner's key |
| `lab/markets/traps.py` | `trap_price` (probe A), `trap_slow` (probe B) |
| `lab/markets/process.py` | `market`: latent regimes, three-scale log-volatility, leverage effect, jumps; 11 feature columns in 9 classes |
| `lab/markets/params_v1.json` | Parameters and 23 stylized-fact targets, all labelled `assumption`; the file a later calibration would fill |
| `lab/markets/stylized.py` | Pooled statistics with jackknife intervals against the targets |
| `lab/markets/effects.py` | Six effect types specified by ideal Sharpe ratio; oracle rule through `engine.compute` |
| `lab/markets/decoys.py` | `surrogate_returns` (random signs, rotation), `surrogate_features` (joint rotation) for any `Dataset` |
| `lab/markets/families.py` | Declared rule families; `module:attribute` for families kept elsewhere |
| `lab/markets/governance.py` | Protected seeds, hash-chained evaluation register, budgets |
| `lab/markets/report.py` | Markdown tables of a saved report (presentation only; not in the code hash) |
| `lab/tournament.py` | ICD-F procedures and pipelines, `baseline`, 64 development cells, scoring, checks, CLI |
| `tests/test_lab_markets.py`, `…_stylized.py`, `…_effects.py` | 47 tests |
| `docs/lab/results/bench01/dev_baseline.json` | The development run |

## Commands and results

| Command | Result |
|---|---|
| `git rev-parse HEAD` at start | `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` |
| `pip install -r requirements-lab.txt` | scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0; Python 3.12.3, numpy 2.5.5, pandas 3.1.1 |
| `python -m unittest discover -s tests` at B1 | 443 tests, OK, 26.5 s |
| `python -m unittest discover -s tests` at the final code | 490 tests, OK, no skips, 80 s |
| `python -m lab demo` at the final code | 102 configurations, 29 / 41 naive p < 0.05, best adjusted p 0.778 / 0.0004, 434 ledger records: the documented demo output |
| `python -m lab.markets.stylized --suite tune` (before any development seed) | 23 of 23 targets `pass` on the first measurement; no parameter changed afterwards |
| `python -m lab.tournament --suite dev --pipeline baseline --workers 2 --cache data/lab/bench01-cache --out docs/lab/results/bench01/dev_baseline.json` at `af59ffe` | 64 cells, 77 500 worlds, 5 043 624 hypotheses, 4 839 CPU-s, 3 180 s elapsed; 251 checks, 0 failed; scores `8c72a34c7ac83ea5b26dcff1763c91cff77bdb5d8ac04f250e1875a9a42c57b6`; code `f9576fa70baf964f273ed9ae54c741a75aaf0bbdcd79bdc0ecd6755f4b214775` |
| `python -m lab.tournament --suite dev --pipeline baseline --workers 1 --cells trap/A probe/A control/B/grid market/null/level effect/linear@1 open/linear@1 decoy/returns_sign --check docs/lab/results/bench01/dev_baseline.json` | 9 cells, 20 000 worlds, 385 s: "scores match the saved report" |
| `python -m lab.tournament --suite dev --pipeline baseline --workers 2 --check docs/lab/results/bench01/dev_baseline.json` (complete second run, no cache) | 64 cells, 77 500 worlds, 3 104 s elapsed, 4 717 CPU-s; scores `8c72a34c…` again: "scores match the saved report" |
| `python -m lab.tournament --tables docs/lab/results/bench01/dev_baseline.json` | The tables quoted in BENCHMARK_V2.md §7 |

## Scientific acceptance

| | Criterion (fixed at M1, BENCHMARK_V2.md §6) | Result |
|---|---|---|
| (a) | B1 engine fails the trap cells at rates consistent with probes A and B | Probe A on its own seeds: 48 of 48 counts equal. 7 of 7 trap cells fail, 2 of 2 controls hold. 64 of 64 rates consistent with the committed probes, largest \|z\| 2.38 against 3.78 |
| (b) | Cells equivalent to the committed benchmark reproduce its rates | 88 of 88 counts equal `benchmark_dev.json` (22 cells, false and true promotions at 0.05 and 0.10) |
| (c) | Stylized-fact targets within tolerance | 23 of 23 `pass` on development seeds, every interval inside its band |
| (d) | Realised strength of every planted effect verified by an oracle rule | 18 of 18 (6 types × Sharpe 0.2, 0.5, 1.0): largest deviation 0.011, widest interval ±0.039 |
| (e) | Scores carry intervals and are deterministic in the seed | Every rate has a Wilson interval and a count; unit test with 1 and 2 workers; the whole suite run twice with identical scores. Same machine and library versions only |
| (f) | Compute cost of a full development run stated | 53 minutes on two cores; table in §7.6 |

## Tuning and reporting kept apart

- Trap worlds have no free parameter: they copy the probes' designs.
- Generator: target bands written first (commit `4324218` holds bands and parameters);
  parameters derived analytically; one measurement on the tuning block; nothing changed after.
- Effects: scaling is a closed formula; checked on the tuning block (400 paths) before the
  development run; nothing changed after.
- Tournament: every design choice (truth thresholds 0.10 / 0.05, 200 oracle worlds, failure
  standard, cell list, sims) was made on the tuning block and committed (`ed9d746`, `af59ffe`)
  before the development run. The development suite was run once on that committed code.
  `baseline` was not tuned at all.
- One run was started at `ed9d746` and stopped after its first cell (`equiv/null_iid`,
  about two minutes) to add `module:attribute` suites and families; its partial cache was
  deleted unread. The only thing seen from it was the log line with that cell's cost.

## Decisions, challenges to the plan, deviations

1. **Truth by expected capture, not by a variant table.** v1 labels a configuration true from
   a hand-written table. v2 labels a claim by the rule's capture of the planted mean averaged
   over 200 oracle worlds. On one path an unrelated persistent rule "captures" 0.09–0.18 of
   the effect by chance (tuning block), so realised capture would count chance alignments as
   discoveries. The thresholds are a judgement, stated in every report.
2. **The default market null has no drift regimes.** The assignment asks for generators with
   long regimes. With regime-dependent drift, trend and valuation rules are genuinely
   predictive, so a "null" world with drift regimes is null only for exogenous features.
   `regime_drift` is therefore 0 in the null and planted worlds and 0.003 in a separate
   `market_regime` group whose families use exogenous columns only; price-driven columns are
   listed as `entangled` and excluded from scoring there.
3. **The latent regime is not a column.** v1 exposes the true regime; no real panel has one.
   The market world's `regime` column is a price-derived trend state.
4. **ICD-F extended additively.** Records may carry `direction`, `p_adj`, `claimed_ci95`,
   `spec`; a record with grade `None` is "tested, nothing claimed" so that denominators are
   known; `budget` carries `family` and `mode` so that a defect can be pinned to the rules
   that trigger it. `claimed_effect` is fixed to the engine's timing covariance.
5. **Claim direction is the sign of the test statistic**, not of `claimed_effect`: the two
   differ for a few insignificant hypotheses and probe A's tails are defined by the statistic.
6. **One probe-B row was reclassified before the development run.** `regime100_rho0.9`
   (probe: 7.0%) was first a control. After the tuning-block smoke run (8.3% of 300) I moved
   it to `boundary` with no expectation (commit `227ef6d`). On development seeds it measured
   8.8% [7.6, 10.1]: its lower bound is just above the 7.5% failure standard. Had it stayed a
   control, that check would have failed. It is reported in §7.2 in full.
7. **`baseline` calls the engine's statistical functions, not `Engine`.** Same as
   `lab.benchmark` and the probes, and needed for exact reproduction. The ledger path,
   flag-based holds and one-candidate-per-concept are not exercised (§9.1).
8. **Own spec builder** `families.rule`: `lab.search` has no public constructor and
   `search.py` is SEARCH-01's optimisable file. The grid family calls `search.grid`.
9. **Governance code was committed with M3**, its document with M4, so that the code hash of
   the committed results is the hash of the final code. `governance.py` is not in the code
   hash because it never touches a public score.
10. **Random streams**: literal `[103, stream, seed]`, one stream number per component.
11. **Spawned workers**, not forked. Windows was not exercised.

## Unresolved

- The assumptions of BENCHMARK_V2.md §9.1, all unvalidated; chiefly every generator
  parameter and target.
- §9.2 unsupported and §9.3 incomplete cells; chiefly: effects searched with one family at
  one sample size; no cell with an effect and drift regimes; decoys of one world only; no
  pipeline with a reserve step or its own search beyond the grid.
- The rotation decoy of returns measured 13.7% [11.7, 16.0] at a nominal 10%. A cause is
  proposed in §7.5 and was not tested.
- The market-like findings of §7.3 (price-driven feature classes displaced between tails; the
  level family in drift regimes at 22.8%) are measurements of the B1 engine on assumed worlds.
  They need STAT-01 and VAL-01, not this branch, to confirm.
- `cost.instrument_wall_s` in the result file is the parent's CPU time, a mislabelled cost
  field outside the scores. Left as is: correcting it would change the code hash of the
  committed results.
- No owner key exists; the protected suite has never been run. Budgets (3 per method version,
  20 per key) and the admission rule are proposals for the owner (FD-8).

## For the coordinator at I1

- Run `python -m lab.tournament --suite dev --pipeline baseline --cells trap control boundary
  market --check docs/lab/results/bench01/dev_baseline.json` on the merged core. After
  STAT-01's core patch the trap cells are expected to stop matching; `checks` then reports
  `detect` failures, which is the intended signal that a trap no longer bites.
- Register STAT-01's stress nulls as cells that name its module in `world["module"]`
  (`T.cell(...)`, `--suite package.module:cells`). BENCH-01 does not import
  `lab/stress_worlds.py`.
- A corrected procedure goes through the same cells as
  `family_pipeline("name", "version", family_rule, single_rule)` and `--pipeline module:attr`.
- If `lab.tournament` should become a protected path, that is a coordinator edit of
  `lab/policy_v7_proposed.json`; nothing here changes it.

## Next step

None is required to close BENCH-01 as assigned. The most valuable continuation, if the
coordinator wants one, is to widen the planted-effect cells (a level-rule family for slow
effects, 700 rows, an effect inside drift regimes) and to run decoys of a null world with
rebuilt price-derived columns, both on the tuning block first; after that, the owner's decision
on a benchmark key (FD-8) so that the protected suite can be run on the method STAT-01
delivers.
