# BENCH-01 handoff

Task: PLAN-01 wave 1, BENCH-01 — market-like synthetic worlds and whole-pipeline tournament.
Branch `dev/bench-01`, base B1 `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` (verified with
`git rev-parse HEAD` before the first edit). Single agent, synthetic data only. No dependency
SHAs: wave 1 builds on B1 alone.

## State

| Milestone | State |
|---|---|
| M1 interface document and trap worlds | done |
| M2 generators with stylized-fact tests | done |
| M3 effect library and tournament | harness exists; effects, decoys, full suite and results not started |
| M4 governance document | not started |

## Completed (M1)

- `lab/markets/__init__.py`: ICD-C `make(kind, seed, n, **params)`, frozen stream table in
  namespace 103, public seed blocks `tune` / `dev` / `oracle`.
- `lab/markets/traps.py`: `trap_price` (probe A design), `trap_slow` (probe B design).
- `lab/markets/families.py`: declared rule families `price` (12), `level` (48), `grid` (102,
  `lab.search.grid` itself) and the market families used from M2 on.
- `lab/tournament.py`: ICD-F procedures `sign_flip`, `batch_t`; `family_pipeline`; `baseline`;
  per-world evaluation, scoring with Wilson intervals, acceptance checks, CLI with a per-cell
  cache for interrupted runs. Cells so far: `equiv` (22), `probe` (2), `trap` (7), `control`
  (2), `boundary` (1).
- `docs/lab/BENCHMARK_V2.md`: interfaces (§2), trap worlds (§3.1), scores (§5) and the
  acceptance criteria fixed before any development-seed run (§6).
- `tests/test_lab_markets.py`: 14 tests.

## Completed (M2)

- `lab/markets/process.py`: `market` world — latent regimes, three-scale log-volatility with
  exact normalisation, leverage effect, jumps; feature classes `flow`, `lev`, `val`, `slow`,
  `macro` / `macro_r1` (publication lag and one revision as declared availability lags),
  `event`, `late`, `brk`, `rvol`, price-derived `regime`.
- `lab/markets/params_v1.json`: process and feature parameters and 23 stylized-fact targets,
  each labelled `assumption` with its reasoning; `status: assumed`, `calibrated_to: null`.
- `lab/markets/stylized.py`: pooled statistics with jackknife intervals;
  `python -m lab.markets.stylized --suite tune|dev`.
- `tests/test_lab_markets_stylized.py`: 11 tests (structure, point-in-time macro columns,
  causality of price-derived columns, exact volatility normalisation, all targets on the
  tuning block, longer volatility memory than v1).

Tuning record: target bands were written before the generator ran. Parameters were derived
analytically; the first measurement on the tuning block (`python -m lab.markets.stylized
--suite tune`, 4.3 s) had all 23 targets inside their bands, intervals included, so nothing was
adjusted after looking at output. Development seeds have still not been used.

## Commands and results

| Command | Result |
|---|---|
| `git rev-parse HEAD` at start | `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` |
| `pip install -r requirements-lab.txt` | scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0; Python 3.12.3, numpy 2.5.5, pandas 3.1.1 |
| `python -m unittest discover -s tests` at B1 | 443 tests, OK, 26.5 s |
| `python -m unittest tests.test_lab_markets` | 14 tests, OK, 20 s |
| `python -m unittest tests.test_lab_markets_stylized` | 11 tests, OK, 3.5 s |
| `python -m lab.markets.stylized --suite tune` | 23 of 23 targets `pass` (tuning block) |
| compute fingerprint | `113ad4f591ea46b1283f19cd9ce01da8d98d3568dcee47e30f9daf3d484464d0`, equal to `docs/lab/benchmark_dev.json` |

Cross-checks made while building (all in the unit tests now):

- `baseline` equals `lab.benchmark.one_world` world by world (false and true promotions of
  `sign_flip` at 0.05 and 0.10) on `null_garch`, `linear@0.12`, `ushape@0.12`, seeds 1000–1001.
- `baseline` in single mode equals `probes.probe_a_world` decision by decision on `null_garch`
  at 700 rows, seeds 50000–50002.
- On the probe's own `slow_world` (seeds 60000–60002) the level-family global p-value is
  0.598 / 0.503 / 0.066 against the probe's 0.601 / 0.504 / 0.066; the difference is 1 999
  against 999 sign patterns.

Smoke run on the **tuning** block, 300 worlds per cell
(`T.run("tune", "baseline", workers=2, scale=0.3)`, 120 s elapsed, 162 CPU-s). Not a reported
result; development seeds have not been run.

| Cell | Tuning-block rate |
|---|---|
| `trap_price` 700 rows, dip (365-bar range) h90 | favourable 21.6%, unfavourable 0.0% |
| `trap_price` 700 rows, trend h90 | favourable 0.7%, unfavourable 10.9% |
| `trap_slow` level family, regime 700, rho 0.995 | any false 26.3% at 0.05, 39.3% at 0.10 |
| `trap_slow` level family, regime 700, rho 0.999 | 39.7% / 50.0% |
| control: no drift, rho 0.999 | 5.7% / 10.3% |
| control: lab grid on the trap world | 6.0% / 12.7% |

All 10 detect/control checks and all 64 consistency comparisons with the committed probe rates
passed on the tuning block.

## Decisions and assumptions so far

- **Truth by expected capture, not by a variant table.** v1 labels a configuration true from a
  hand-written table. v2 labels a claim by the rule's capture of the planted mean, averaged
  over oracle worlds (BENCHMARK_V2.md §5). The thresholds 0.10 / 0.05 are a judgement, stated
  in every report.
- **Claim direction** is the sign of the test statistic (`direction`), not of
  `claimed_effect`. The two differ for a few insignificant hypotheses because the batch-means
  statistic drops the incomplete last batch; probe A's tails are defined by the statistic.
- **One probe-B row reclassified before the development run.** `rows2500_regime100_rho0.9`
  measured 7.0% in the probe, between nominal and the 1.5 × failure standard. I first listed
  it as a control and then, after the tuning-block smoke run (8.3% of 300) and before any
  development-seed run, moved it to `boundary` with no expectation: at 2 000 simulations a
  true rate near 7.5% would pass or fail the control criterion by chance.
- **Own spec builder.** `families.rule` builds contract-v1 specs. `lab.search` offers no public
  constructor (`_spec` is private and `search.py` is SEARCH-01's optimisable file); the grid
  family calls the public `search.grid`.
- **Spawned workers.** The tournament uses the `spawn` start method, so results do not depend
  on fork semantics. Windows was not exercised.

## Remaining

M3: `effects.py` (six effect types in ideal Sharpe units, oracle rule),
`decoys.py`, market / effect / decoy cells, expected-capture labelling for pipelines that bring
their own search, the full development run and the tables in BENCHMARK_V2.md §7. M4:
`governance.py` and §8.

## Next step

Write `lab/markets/effects.py` (driver scaling from the ideal Sharpe ratio, oracle rule through
`engine.compute`) and `decoys.py`, add the market, effect and decoy cells and the instrument
checks to the tournament, test on the tuning block, then run the development suite once.
