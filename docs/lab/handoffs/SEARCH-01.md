# SEARCH-01 handoff — search over declared spaces with valid selection accounting

Status: **in progress** (checkpoint M2 of 4). Synthetic data only. Nothing here is market evidence.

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

Commit: `346fed82608606f65a44a9449527a830517350d9`.

### M2 — procedure-level calibration

- A procedure is a function of the pattern-by-member matrix of |t| that returns what the
  search computes under each sign pattern. `staged` (with the `two_stage` and `halving`
  schedules), `bandit`, `greedy_forward`; `top_k` writes the post-hoc family of probe C as a
  visited set. `procedure_level` calibrates any of them; `visited_only` is the invalid
  shortcut kept as a comparator; `run_procedure` and `calibrate` run a declared procedure.
- Parameters are fixed a priori in `adaptive.PROCEDURES` (two-stage keep 2 as in the
  demonstration; halving eta 3; bandit c = 1 with the two-stage budget; greedy beam 2). None
  was tuned.
- Every analysis of a cell runs on the same worlds, including a fixed grid with the same
  number of member computations as each search (round robin over arms in pull order).
- 5 more tests (16 in total).

Checks:

- The generic two-stage procedure on the `spaces` universe returns exactly what
  `benchmark.adaptive_world` returns on development worlds 1001, 1002, 1014.
- Every procedure returns the same visited sets when the statistics it did not visit are
  replaced by huge values (it reads only what it visits), and spends a fixed budget.
- On symmetric noise with correlated arms (600 matrices, nominal 10%): calibrated procedures
  reject at about 10%, the visited-only shortcut at about 22%, a post-hoc top-5 family at about
  80%. With independent members the shortcut does no harm: the damage comes from choosing
  arms whose members move together, which is the normal case for variants of one feature.

## Remaining

- M3 validation split and pooled statistics.
- M4 guidance: universe size against minimum detectable effect, compute cost model, the
  reporting run, `docs/lab/ADAPTIVE_SEARCH.md`, committed results.

## Commands and results so far

| Command | Result |
|---|---|
| `python -m unittest tests.test_lab_adaptive` | 16 tests pass (7 s) |
| `python -m unittest discover -s tests -p 'test_lab_*.py'` | 66 tests pass (50 at B1 + 16) |
| `python -m lab.adaptive --report --suite tune --scale 0.1 --workers 2 --out <tmp>` (at M1) | development preview on **tuning** seeds, 173 s; full-space false rejection at 5% / 10% over 200 null searches per cell: toy432 `null_iid` 11 / 22, `null_garch` 13 / 22, panel4 9 / 18, pairs12 11 / 26. Too few searches to judge the level; not a reported result. |
| `python -m lab.adaptive --report --suite tune --scale 0.15 --workers 2 --only size --out <tmp>` (at M2) | development preview on **tuning** seeds, 136 s, 300 null searches per cell. False rejection at 5% across the four cells: procedure-level 4.0–6.0%, visited-only 11.3–22.0%, post-hoc top-5 74–98%, full space 4.3–5.0%. Calibrating with 100 or more sign patterns reached nearly every member of every universe. Not a reported result. |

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
5. "Statistic-closed" is implemented as: a procedure sees only the |t| of members it has
   visited, on the full exploration rows. Successive halving and the bandit therefore allocate
   member computations across arms (feature concept × horizon), not rows of data: a trial is
   the unit of compute in this lab, and partial-row statistics would need a resampling
   interface that ICD-B does not offer.
6. Procedure-level calibration is exact for the global null. It needs every member the search
   reaches under any sign pattern, which in practice is the whole universe, so it saves no
   computation over full-space accounting at the pattern counts the lab uses. This is a
   finding to report, not an assumption; the final run measures it.

## Next step

Implement M3 in `lab/adaptive.py`: `shortlist` and `validate` for the validation split
(discovery on a truncated dataset, frozen list tested one-sided on later rows), the effect of
resubmitting lists, and pooled sum-type statistics with a min-p combination across mechanism
groups; tune the split fraction and list length on tuning seeds only and freeze them; commit.
