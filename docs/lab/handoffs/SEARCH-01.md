# SEARCH-01 handoff — search over declared spaces with valid selection accounting

Status: **in progress** (checkpoint M1 of 4). Synthetic data only. Nothing here is market evidence.

| | |
|---|---|
| Branch | `dev/search-01` |
| Base (B1) | `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` (verified: `git rev-parse HEAD` before branching) |
| Dependency SHAs | none (wave 1) |
| Environment | Python 3.12.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, pandas 3.1.1, arch 9.0.0; 2 cores |

## Baseline checks at B1 (before any change)

| Command | Result |
|---|---|
| `python -m unittest discover -s tests -p 'test_lab_*.py'` | 50 tests, all pass |
| `python -m lab demo --out <tmp>` | matches PLAN-01 §2.1: null world 29 naive hits, nothing promoted; planted world two candidates promoted, both `replicated`, R1; 434 ledger records; replay matches |

## Completed

### M1 — spaces and full-space mode

- `lab/spaces.py`: a universe is a data-only declaration (union of blocks; each block a product of
  feature concept × transform chain × condition × position rule × horizon for one target).
  `declare` validates strictly through the experiment contract without touching data;
  `space_hash` / `describe` pin the declaration and the list of member computations; `members`
  emits contract-v1 specs with coordinates under `extensions["SEARCH-01"]` (ICD-E); `labels`,
  `arms`, `pull_order`, `hierarchy` give the partitions a search may use.
- `lab/adaptive.py`: panel worlds in namespace 106 (ICD-C); `null_statistics` (the only code
  that calls ICD-B); `full_space` and `fixed_family`; `declaration` / `calibrate` (bodies of
  `procedure_declared` / `procedure_calibrated`, ICD-D); measurement harness and
  `python -m lab.adaptive --report`.
- `tests/test_lab_adaptive.py`: 11 tests.

Checks that tie the new code to the existing lab:

- `spaces` reproduces the 432-member space of `BENCHMARK.md` §3.4 and the 102-member
  `search.grid` exactly (equal sets of `compute_id`).
- `full_space(|T|)` equals `evaluate.sign_flip_max_t(...)["p_adj"]` bit for bit.
- The two new record kinds append to an unmodified `Ledger` and the chain verifies.

## Remaining

- M2 procedure-level calibration (successive halving, greedy forward selection, bandit
  allocation), with the visited-only comparator on the same searches.
- M3 validation split and pooled statistics.
- M4 guidance: universe size against minimum detectable effect, compute cost model, the
  reporting run, `docs/lab/ADAPTIVE_SEARCH.md`, committed results.

## Commands and results so far

| Command | Result |
|---|---|
| `python -m unittest tests.test_lab_adaptive` | 11 tests pass (3 s) |
| `python -m unittest discover -s tests -p 'test_lab_*.py'` | 61 tests pass (50 at B1 + 11) |
| `python -m lab.adaptive --report --suite tune --scale 0.1 --workers 2 --out <tmp>` | development preview on **tuning** seeds, 173 s; full-space false rejection at 5% / 10% over 200 null searches per cell: toy432 `null_iid` 11 / 22, `null_garch` 13 / 22, panel4 9 / 18, pairs12 11 / 26. Too few searches to judge the level; not a reported result. |

No reporting-seed simulation has been run yet. Reporting seeds start at 106 500 000 and are
used only by the final report after every method and parameter is frozen.

## Assumptions and decisions so far

1. Measurement stays inside the cell where the present inference was measured as near
   nominal: exogenous features with the persistences of `lab.worlds`, z-score windows of at
   most 120 bars, unpredictable returns, 2 500 exploration rows, forward log returns against
   matched exposure (the per-bar path). Every mode inherits whatever excess the base test has
   (`BENCHMARK.md` §3.1: about half a point at 5%).
2. A member with too little data keeps a zero column: it is never selected and still counts
   in the universe size.
3. Axis values are declared most plausible first; that order fixes each slice's base member
   and the order in which a search pulls the others.
4. `lab/search.py` is not changed. No core patch commit is planned.

## Next step

Implement M2 in `lab/adaptive.py`: procedures as functions of the pattern-by-member matrix of
|t| that return what the search visits under each pattern; `procedure_level` and the invalid
`visited_only` comparator; reproduce `benchmark.adaptive_world` exactly with the generic
two-stage procedure; extend `search_world`; preview on tuning seeds; commit.
