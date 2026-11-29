# SEARCH-01 handoff — search over declared spaces with valid selection accounting

Status: **in progress** (checkpoint M3 of 4). Synthetic data only. Nothing here is market evidence.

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

Commit: `030cb149ecb9de18a32f7d03c90b34a5a8555c8a`.

### M3 — validation split and pooled statistics

- `discover` (statistics on a truncated dataset), `shortlist` (the most selective search: the
  largest |t|, one per source set, with their signs), `validate` (the frozen list as a
  one-sided fixed family on later rows, through `evaluate.sign_flip_max_t`); `calibrate`
  accepts a frozen list for a declared split.
- `pooled` (sum of squared t, or |sum of t| for members oriented alike) and `min_p` (single-step
  min-p across mechanism groups or feature concepts).
- New world kind `panel_dense_mixed` (six weak effects of alternating sign), so the cost of
  the oriented sum when directions disagree is measured, not asserted.
- The measurement adds, on the same worlds: the validation split, three lists submitted one
  after another at the same level and at a shared level, and four pooled statistics.
- Split fraction and list length were tuned on **tuning** seeds only
  (`docs/lab/results/search01/tuning.json`, 300 worlds per power cell, code at commit
  `b94e0fb9886e22ab3f46f4ec6f39e9ed25bc2994`). Rule fixed in advance: highest mean rate of
  promoting a true member at 10%. Selected: fraction 0.5, list of 3 (mean 22.6%). The surface
  is flat: fraction 0.4–0.5 with 3–10 members gives 21.9–22.6%; a long discovery part with a
  long list is worse (fraction 0.7, list 10: 16.3%).
- 6 more tests (22 in total).

Checks:

- Discovery statistics do not change when every later row is redrawn; validation p-values do
  not change when every row more than 200 bars before the cut is redrawn.
- `validate` equals `evaluate.sign_flip_max_t` on the same batch means with the frozen sides;
  a list frozen with the wrong direction gets p near 1.
- Pooled tests reject at about 10% on symmetric noise and beat the maximum when ten members of
  one group carry a small common shift.

## Remaining

- M4 guidance (code frozen at `646f92ce4c4c97edfdcb02ab777158ef30ddc213`, reporting run in
  progress): `docs/lab/results/search01/report.json` currently holds the `size` section only
  (4 000 null searches per cell, 40 min). Sections `mde_null`, `power`, `mde_power` and `cost`
  are still to come; `docs/lab/ADAPTIVE_SEARCH.md` is not written yet.
- Interim reading of the `size` section, reporting seeds, to be confirmed against the complete
  report: criterion (a) met in every size cell for all three modes (worst cells at a nominal
  5%: full space 5.45% [4.79, 6.20], procedure level 5.80% [5.12, 6.57], validation split
  5.55% [4.88, 6.30]); criterion (b) met in every cell (least extreme: greedy forward at 10%,
  19.65% [18.45, 20.91]).

### M4 so far

- Sections `mde_null` and `mde_power`: nested sub-universes (1 to 4 608 members) of the
  `panel16` universe on the sparse world: critical values, false rejection and power against
  effect size; `mde_table` derives the size–effect table; `cost` times whole universes.
- Paired comparison on the same searches (procedure against fixed grid and against the full
  space; split against the full space).
- `validation_split/informed_list`: a list chosen with knowledge of the validation rows (the
  best of the whole sample), "validated" on those rows. An invalid use of the split, measured
  to show what a split cannot remove when the proposer already knows the later period.
  Added after the reporting run had first been launched from `6154555` and before any section
  of it had finished: that run was stopped after about three minutes, wrote no file and showed
  no result. The run that produced the committed report started from the next commit.
- `acceptance` reads criteria (a) and (b) mechanically off the null cells; `--tables` prints
  the markdown tables; the report is saved after every section and `--resume` keeps sections
  the same code produced.
- Simulation counts fixed before any reporting run: 4 000 searches per null cell (the
  criterion asks for at least 2 000; more searches make the verdict less dependent on chance
  in either direction), 1 000 per power cell, 250 per effect size in `mde_power`.
- 5 more tests (27 in total).

## Commands and results so far

| Command | Result |
|---|---|
| `python -m unittest tests.test_lab_adaptive` | 27 tests pass (21 s) |
| `python -m unittest discover -s tests -p 'test_lab_*.py'` | 77 tests pass (50 at B1 + 27) |
| `python -m lab.adaptive --report --suite tune --scale 0.1 --workers 2 --out <tmp>` (at M1) | development preview on **tuning** seeds, 173 s; full-space false rejection at 5% / 10% over 200 null searches per cell: toy432 `null_iid` 11 / 22, `null_garch` 13 / 22, panel4 9 / 18, pairs12 11 / 26. Too few searches to judge the level; not a reported result. |
| `python -m lab.adaptive --report --suite tune --scale 0.15 --workers 2 --only size --out <tmp>` (at M2) | development preview on **tuning** seeds, 136 s, 300 null searches per cell. False rejection at 5% across the four cells: procedure-level 4.0–6.0%, visited-only 11.3–22.0%, post-hoc top-5 74–98%, full space 4.3–5.0%. Calibrating with 100 or more sign patterns reached nearly every member of every universe. Not a reported result. |
| `python -m lab.adaptive --tune --workers 2 --out docs/lab/results/search01/tuning.json` (code at `b94e0fb`) | 13 min; selected fraction 0.5, list 3; committed |
| `python -m lab.adaptive --report --suite tune --scale 0.15 --workers 2 --only size --out <tmp>` (at M3) | development preview on **tuning** seeds, 181 s, 300 null searches per cell. At 5% / 10%: validation split 4.0–5.0% / 9.0–11.0%; three lists at the same level 8.3–14.0% / 16.7–24.7%; three lists at a shared level 3.0–4.3% / 5.0–8.7%; pooled statistics on panel4 3.7–6.7% / 10.0–14.0%. Not a reported result. |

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

The reporting run is `python -m lab.adaptive --report --workers 2 --out
docs/lab/results/search01/report.json` (about two and a half hours on two cores; add
`--resume` to continue an interrupted run with the same code). When it finishes: print the
tables with `python -m lab.adaptive --tables docs/lab/results/search01/report.json`, write
`docs/lab/ADAPTIVE_SEARCH.md` from them without changing `lab/adaptive.py` or `lab/spaces.py`
(their hashes are in the report), state every acceptance verdict as measured, commit.
