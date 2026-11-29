# STAT-01 handoff — inference validity map and corrected inference core

Branch `dev/stat-01`, started from B1 `a818d4bf8a99e5ffc3c3da8649e2413171f32c94`. Single agent,
synthetic data only. Policy v6 stays active; nothing here authorises real-outcome research.

## Status

| Milestone | State | Commit |
|---|---|---|
| M1 diagnosis reproduced, present-core map committed | **done** | `4abada5` |
| M2 candidates measured on tuning seeds | **done** | code `2a90f62`, results `d9755ab` |
| M3 design chosen, reporting-seed results and matrix | **done as a deliverable; acceptance met only in part** (below) | code `4420dec`, results `e359fb7bf9d532160308d510a10ce0b86bea8e34` |
| M4 core patch and tests | **applied and verified by tests and demo; post-patch probes A/B/D: see "M4" below** | `5765ee846f758ff1a5aa3b5f26cd0ca61cbc58c2` |

**Acceptance on reporting seeds is partial.** The adopted statistic is admitted in 1 018 map
cells, **fails criterion (b) in 7 cells its predicate admits, is incomplete in 290, and its
family test fails in 4 of the 14 probe-B family cells**. Power is below 90% of B1 in 30 of 64
single-test cells. Nothing was retuned after the reporting run and no criterion was relaxed.
Details: "Results at M3" below and `docs/lab/INFERENCE_VALIDITY.md` §5.

## Completed

### M1

1. **Baseline verified.** `git rev-parse HEAD` on the fresh workspace gave
   `a818d4bf8a99e5ffc3c3da8649e2413171f32c94`; `dev/stat-01` was created from it.
   `python -m unittest discover -s tests -p 'test_lab_*.py'` at B1: 50 tests, all pass
   (Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0).
   `python -m lab demo` at B1: runs, replay matches.
2. **Probes A, B, D reproduced on the unmodified core** (acceptance a).
   `python docs/lab/plan01/probes.py A B D --scale 1.5 --out docs/lab/results/stat01/probes_before.json`
   (A 73 s, B 473 s, D 0 s). Every one of the 1 258 numeric leaves equals the committed
   `docs/lab/plan01/probes_result.json` exactly (same seeds, same library versions).
3. **New files** (all owned by STAT-01, no core file touched): `lab/stress_worlds.py`,
   `lab/inference.py`, `lab/sizemap.py`, `tests/test_lab_inference.py`.
4. **Present-core map.**
   `python -m lab.sizemap --suite present --out docs/lab/results/stat01/present_map.json`
   (1 227 s; code hash `709bf9e4…`, commit `4abada5`). 1 000 simulations per cell on tuning seeds
   10000–10999; 2 688 cells. Summary table: see "Results at M1" below.

### M2

`python -m lab.sizemap --suite tune --out docs/lab/results/stat01/tuning.json` at commit
`2a90f62` (3 118 s on two cores; code hash `ca15f24e…` in the file). Tuning seeds only: stress
worlds 10000–10599 (600 per cell), `lab.worlds` and probe-B worlds 200000+ (300–600 per cell).
Every candidate statistic and batch design is in the file as
`[usable, admitted, mean_t, se_mean_t, median_batches, upper_k, lower_k, two_sided_k]` per cell;
`design_sweep` summarises them. Raw per-simulation arrays stay in `data/stat01/work/tune/`
(ignored, not needed to continue).

## Results at M1 (B1 statistic, 1 000 simulations per cell, indicative)

"Passes" means both one-sided 5% rejection rates have a 95% upper bound ≤ 7.5% and |mean t| ≤ 0.1.
With 1 000 simulations a true 5% cell fails by chance in about one case in ten.

| Feature class | Unpredictable returns | Autocorrelated | Drift regimes 100–400 | Drift regimes 700–1 400 |
|---|---|---|---|---|
| exogenous, z-score over 90 bars | 104/160, worst tail 6.8% | 49/80, 7.0% | 77/160, 8.6% | 98/160, 8.9% |
| exogenous, raw level | 70/115, 7.5% | 41/56, 6.7% | 21/112, 11.7% | 19/115, 14.2% |
| same-day feedback, raw level | 1/82, 13.7% | not a null | 0/80, 17.9% | 2/84, 18.9% |
| same-day feedback, z-score | 8/32, 9.5% | not a null | 7/32, 10.3% | 15/32, 9.8% |
| price trend / momentum / dip / value ratio | 0/100, 11.7–14.4% | not a null | not a null | not a null |
| volatility, latent | 11/16, 6.7% | 10/16, 6.6% | 0/32, 8.6% | 4/32, 10.0% |
| volatility, realised (price-derived) | 17/24, 6.6% | 7/12, 6.4% | 2/24, 9.5% | 10/24, 9.5% |
| conditional rule | 14/16, 6.5% | 6/8, 6.8% | 12/17, 7.0% | 13/16, 7.2% |
| `forward_min_return` (per-decision path) | 21/32, 7.0% | 7/16, 7.7% | 16/32, 8.2% | 20/32, 8.2% |
| controls baseline (per-decision path) | 12/16, 6.7% | 6/8, 6.2% | 12/16, 6.3% | 15/16, 6.0% |
| `linear_wf` score | 0/16, 15.0% | 0/8, 15.6% | 0/16, 15.7% | 0/16, 18.0% |

## Results at M2 (tuning seeds; pooled one-sided rejection, favourable / unfavourable, nominal 5%)

**Centring candidates, unpredictable worlds (`indep`, `garch`), B1 batch rule.**

| Class | B1 | expanding positions and backward return mean | plug-in bias correction | fixed exposure 0.5 + forward mean | expanding positions + forward mean (`causal_batch_t`) |
|---|---|---|---|---|---|
| all 688 cells, worst cell | 20.4 / 17.6 | 21.1 / 15.1 | 21.4 / 14.9 | 9.0 / 10.3 | 9.2 / 8.7 |
| all cells, largest abs mean t | 1.17 | 1.09 | 1.09 | 0.34 | 0.24 |

`causal_batch_t` by class: exogenous 4.8–5.0 / 4.9–5.0; feedback level 3.7 / 6.3; trend 4.2 / 6.4;
momentum 3.8 / 5.9; dip 6.1 / 3.5; value ratio 6.6 / 3.3. The numerator is unbiased by
construction; what remains for return-driven rules is the skew of their payoff with few
independent episodes (|mean t| up to 0.24, one tail 6–9% in single cells).

**Batch designs, exogenous classes only (level, z-score, latent volatility, conditional).**

| Design | Unpredictable | Autocorrelated | Drift 100–400 | Drift 700–1 400 | Admitted share |
|---|---|---|---|---|---|
| B1 statistic | 5.0 / 5.1 | 5.2 / 5.1 | 6.2 / 6.3 (worst 16.2) | 6.4 / 6.3 (worst 17.8) | 1.00 |
| causal, B1 batches | 4.9 / 5.0 | 5.0 / 4.9 | 5.9 / 6.1 (14.4) | 6.2 / 6.0 (15.0) | 1.00 |
| blocks, need = memory, ≥ 6 batches | 4.8 / 4.9 | 4.8 / 4.7 | 5.1 / 5.2 (9.0) | 5.2 / 5.0 (10.2) | 0.89 |
| blocks, stress rule c = 0.10, ≥ 6 batches | 4.8 / 5.0 | 4.9 / 4.8 | 5.1 / 5.2 (9.2) | 5.0 / 4.9 (8.1) | 0.83 |
| blocks, stress rule c = 0.05, ≥ 6 | 5.0 / 5.0 | 5.0 / 4.9 | 4.8 / 5.0 | 4.9 / 4.7 | 0.67 |
| purge of one memory length | 4.4 / 4.5 | 4.3 / 4.4 | 4.2 / 4.3 | 4.4 / 4.1 | 0.99 |
| ladder (1×, 2×, 4× batch length) | 2.5 / 2.6 | 2.5 / 2.4 | 2.8 / 2.9 | 2.9 / 2.8 | 1.00 |
| within-batch (zero-sum inside each batch) | 4.9 / 4.8 | 4.8 / 4.7 | 4.8 / 4.8 | 4.9 / 4.8 | 1.00 |
| trend-state residual + blocks | 4.7 / 4.9 | 4.8 / 4.7 | 4.8 / 5.0 | 5.0 / 4.9 | 0.99 |

Worst cells are point estimates on about 500 admitted simulations; a true 5% cell reaches 8% by
chance among several hundred cells.

**A batch length taken from the weights distorts return-driven rules.** With the block design
the trend rule moves from 4.2 / 6.4 to 2.3 / 8.7 and the value ratio from 6.6 / 3.3 to 8.8 / 1.4:
the memory of the weights depends on the path that decides the outcome (a trending sample has
long runs and a profitable trend rule). Hence the chosen design below.

**Power, planted linear effect (`lab.worlds` `linear`, f2), one-sided 5%, mean over horizons
7–90 and rows 700–4 000; a trial that is not admitted counts as a miss.**

| Method | z-score rule, SNR 0.06 | 0.12 | raw level rule, 0.06 | 0.12 |
|---|---|---|---|---|
| B1 | 30.0 | 57.6 | 33.9 | 60.0 |
| causal, B1 batches | 26.6 | 52.5 | 32.7 | 59.2 |
| causal, blocks (stress 0.10, ≥ 6) | 26.3 | 51.7 | 31.7 | 56.9 |
| purge | 21.4 | 41.4 | 25.4 | 47.1 |
| ladder | 19.1 | 42.6 | 23.9 | 48.7 |
| within-batch | 16.5 | 34.5 | 19.2 | 38.3 |

The loss of the causal statistic is concentrated in short samples (z-score rule, SNR 0.12,
horizon 7: 48 against 60 at 700 rows, 95 against 97 at 2 500 rows). Half comes from the expanding
position mean, half from the forward mean of returns (measured separately on 300 worlds).

**Family test (grid of 102, 2 500 rows), any true configuration promoted at 0.10:** linear 0.12:
84.0 (B1) against 77.0; linear 0.06: 20.7 / 18.7; threshold 0.12: 56.0 / 48.7; regime 0.12:
57.3 / 47.3 (300 simulations each). Null worlds: every design within noise of 5% (600 each).
Probe-B level family (300 each): B1 9–36%, block designs 3–8%.
**Pooled statistic**, dense effect at SNR 0.12: rejects the global null in 58.7% against 40.3% for
the max statistic at 0.10.

## Design chosen on tuning seeds (to be measured once on reporting seeds)

1. Per-bar term: position centred by the expanding mean of eligible positions × return minus the
   mean of the returns after it.
2. Batches: blocks from the memory of the weights, stress rule (drift² / variance = 0.01,
   neighbour correlation ≤ 0.10); a single test needs ≥ 6 batches, a family member ≥ 12.
3. Return-driven rules (a feature from the target price, or signal changes that follow returns):
   same terms, B1 batch rule, **not admitted**.
4. Per-decision path (`forward_min_return`, controls baseline), `linear_wf` and plugins: not
   admitted.
5. `within_block` is kept as the test of information beyond a regime longer than a batch.

## Assumptions and limits

- The drift size (±0.3% a day against 3% daily volatility), the regime lengths and the feedback
  correlation (0.8) are stress assumptions taken from PLAN-01's probes, not estimates of any market.
- A map cell at rows *R* uses the first *R* rows of a 4 000-row world, so cells of different
  rows share simulations.
- Valuation-like ratios are represented by one column (`val`, log close over its 365-bar mean).
- `linear_wf`, the controls baseline and `forward_min_return` are measured on a reduced grid.

## Results at M3 (reporting seeds)

**Run.** `python -m lab.sizemap --suite report --out docs/lab/results/stat01/report.json` on the
clean tree of `4420dec` (`code_sha256` `ed74f17f3cf3…` in the file, equal to the checkout before
any hashed file was edited). Stress worlds seeds 50000–52999 (3 000 per world); `lab.worlds` and
probe-B worlds seeds 300000+ (probes A and B 2 000, family on null worlds 3 000, single power
1 000, family power and dense 600). The run was interrupted once by a workspace restart and
resumed from `data/stat01/work/report/*.npz`; the worlds `indep` and `garch` of the map come
from the first process, everything else from the second (8 356 s). Sample chunks regenerated
with the same seeds are identical to the cache: map `indep` 50000–50019, `ar` 52980–52999,
`drift400` 51000–51019; probe B `level` 700/0.003/0.995 seeds 300500–300509 and `grid`
400/0.003/0.98 seeds 301990–301999; probe A `null_garch` 300040–300059.

**Decision rule** (coded at `4420dec`, before the run): both one-sided 5% rates with the upper
end of the two-sided 95% Wilson interval ≤ 7.5% on ≥ 2 000 admitted simulations, |mean t| ≤ 0.1,
family any-false rate ≤ 7.5% at 0.05 and ≤ 15% at 0.10 by the same bound. That bound is a
one-sided 97.5% bound, stricter than a one-sided 95% bound. Statuses were not recomputed under
the weaker reading; the difference is stated where it matters.

**Matrix** (`admissibility.json`, `causal_block`): cells 1 018 `admitted`, 7 `failed`, 290
`incomplete`, 965 `not_admitted` (893 of the map, 72 of probe A), 464 `not_a_null`, 16
`not_applicable`; family cells 16 `admitted`, 4 `failed`.

**Failed cells (predicate admits, criterion (b) not met):**

| Cell | Admitted simulations | Favourable % (bound) | Unfavourable % (bound) | Mean t |
|---|---|---|---|---|
| `ar\|vol_raw\|h28\|rows700` | 2 104 | 6.5 (7.65) | 4.8 (5.85) | +0.028 |
| `drift700\|vol_raw\|h7\|rows2500` | 2 995 | 6.6 (7.56) | 5.8 (6.67) | +0.024 |
| `drift400\|x98_raw\|h7\|rows4000` | 2 999 | 6.4 (7.34) | 6.7 (7.62) | −0.007 |
| `drift400\|x995_raw\|h7\|rows4000` | 2 519 | 6.7 (7.71) | 6.2 (7.20) | +0.012 |
| `drift400\|x995_raw\|h28\|rows4000` | 2 331 | 6.3 (7.37) | 6.4 (7.50, above 7.5 unrounded) | +0.022 |
| `drift1400\|x995_raw\|h7\|rows2500` | 2 098 | 6.3 (7.41) | 6.5 (7.62) | −0.009 |
| `drift400\|x999_z90\|h56\|rows4000` | 2 999 | 5.1 (5.91) | 6.7 (7.69) | −0.059 |

Under a one-sided 95% bound five of these would be within 7.5%; `drift400|x995_raw|h7|rows4000`
and `drift400|x999_z90|h56|rows4000` (7.53% each) fail under either reading.

**Failed family cells (probe B, level family of 48 slow rules), any false rejection:**

| World (rows; regime; drift; ρ) | at 0.05 (bound) | at 0.10 (bound) | B1 at 0.05 | Members taking part |
|---|---|---|---|---|
| 2 500; 400; 0.003; 0.995 | 7.0 (8.2) | 13.4 (15.0) | 25.4 | 12.6 |
| 2 500; 700; 0.003; 0.995 | 7.0 (8.1) | 12.5 (14.0) | 29.1 | 12.5 |
| 2 500; 700; 0.003; 0.999 | 8.2 (9.5) | 15.0 (16.7) | 38.6 | 8.0 |
| 4 000; 700; 0.003; 0.995 | 6.5 (7.6) | 12.1 (13.6) | 23.2 | 22.5 |

Under a one-sided 95% bound the last would be within 7.5% (7.41%); the first three fail under
either reading. The other 10 probe-B family cells, the 6 null worlds of `lab.worlds` (pooled
5.1% [4.8, 5.4] over 18 000 searches) and the 28 families of the map are within the bounds.

**Incomplete cells (290):** the predicate admits the trial in ≥ 5% and in fewer than 2 000
simulations (94 to 1 996 admitted, median 1 127). By class: exogenous level rules 228, exogenous
z-score 36, latent volatility 19, conditional 7. 36 of them miss the rule on the simulations
they have (worst: `garch|x98_raw|h90|rows700`, 298 admitted, 9.1% favourable, mean t +0.13). All
290 are listed one by one at the end of `docs/lab/results/stat01/report_tables.md`. Of the 14
named single tests of probe B, 6 are admitted and 8 incomplete (two with a bound above 7.5% on
the simulations they have).

**Over worlds:** of 384 combinations of rule × horizon × rows, 140 are admitted in every world
in which they are a null, 7 have a failed world, 44 an incomplete world, 193 are not admitted
anywhere.

**Probe A (72 cells):** B1 mean t −0.79 … +1.09, worst tail 17.1%; unbiased terms mean t
−0.16 … +0.17, worst tail 7.5%; 53 cells still miss (b); none is admitted by the predicate
(return-driven), so all are `not_admitted`.

**Power:** single test, ratio to B1: 0.86–1.01 at 2 500 and 4 000 rows, 0.77–0.96 at 1 200 rows,
0.21–0.89 at 700 rows; below 0.90 in 30 of 64 cells. Family search, a true member promoted at
0.10: ratio 0.74–0.93 in the 16 cells where B1 promotes in ≥ 5% of searches; below 0.90 in 14 of
18 cells.

**Acceptance (a)–(f):** (a) met; (b) met for the cells marked `admitted`, not met for the 7
failed map cells and 4 failed family cells, not established for the 290 incomplete cells; (c) met
for probe A and 10 of 14 probe-B family cells, not met for 4; (d) not met as "at least 90%", loss
quantified and argued; (e) met in `lab.inference`, in the engine only with the core patch;
(f) met.

**Tests at this commit:** `python -m unittest discover -s tests -p 'test_lab_*.py'`: 81 tests,
all pass (one added for the family cells of the matrix).

**Post-run edits of hashed files.** `lab/sizemap.py`: the matrix builder now adds the
per-decision cells (`not_admitted` for `causal_block`) and the family cells (`families`,
`family_status_counts`). No simulation code changed; the code hash of the checkout is now
`0befd53a…`, `report.json` and `admissibility.json` keep `ed74f17f…`, the hash of the code that
simulated.

**Files of this commit:** `docs/lab/results/stat01/report.json`, `admissibility.json`,
`report_tables.md` (every table, from `python docs/lab/results/stat01/summarise_report.py
docs/lab/results/stat01/report.json`), `summarise_report.py`; `docs/lab/INFERENCE_VALIDITY.md`
(§1, §5, §6, §7); `lab/sizemap.py`, `tests/test_lab_inference.py`; the core-patch draft is
removed because the next commit applies it.

## M4 (core patch, commit `5765ee846f758ff1a5aa3b5f26cd0ca61cbc58c2`)

**Scope.** `lab/engine.py`: the import of `lab.inference`, `tranche_weights`, `differential`,
`trial_statistics`, `family_matrix`, and the statistical lines of `reserve_check`; nothing else.
`tests/test_lab_inference_core.py` is new (7 tests: probes A, B, D on small fixed seed sets, the
engine/registry contract, promotion guards, reserve check). **Ownership exception to review:**
`tests/test_lab_engine.py` is not a STAT-01 file; one test in it
(`test_per_bar_series_equals_the_overlapping_sum_and_is_uncorrelated`) asserted the B1 identities
the patch replaces (full-sample sum identity, family purge gap 27) and was updated in the patch
commit, otherwise the suite cannot pass.

**Verified on the patched tree (before committing):**

- `python -m unittest discover -s tests -p 'test_lab_*.py'`: 88 tests, all pass.
- `python -m unittest discover -s tests`: 481 tests, all pass, no skips reported.
  At `e359fb7` (before the patch): 474 tests, all pass; compute fingerprint `113ad4f591ea46b1…`,
  equal to B1 (no file of `COMPUTE_PATH` differs from B1).
- Compute fingerprint after the patch: `ca42536f99019ae4…` (only `lab/engine.py` changed).
- `python -m lab demo`: runs, replay matches. **Its output changes** (reviewed, see below).
- Sample cells of `report.json` regenerated on the patched tree with the same seeds: identical
  (the size map does not go through the patched engine functions).

**Demo before and after** (same seeds):

| | `e359fb7` (B1 engine) | core patch |
|---|---|---|
| null world: promoted | 0 (best adjusted p 0.778) | 0 (best adjusted p 0.9636) |
| planted world: promoted | 2: `f2 z90>0 h7`, `f2 z90>0 in regime h7` (best adjusted p 0.0004) | 1: `f2 z30>0 h7` (0.0188); 2 held as redundant |
| family batches | 40 of 61 bars | 20 of 123 bars (blocks of 3 bars, 822 block rows) |
| ledger records | 434 | 432 |
| trials admitted | field absent | 204 of 204; all 102 members take part in each family |

Cause, from the ledger: two members need blocks of 3 bars, and the family shares the longest
block an admitted member needs, so every member is tested on 20 batches instead of 40. The
promoted rule is on the planted feature in both runs. This is the documented cost of the family
design, not a defect; it is a real loss of power in the demo.

**Post-patch probes.**
`python docs/lab/plan01/probes.py A B D --scale 1.5 --out docs/lab/results/stat01/probes_after.json`
ran on the patched tree (A 114 s, B 593 s, D 0.1 s) and is committed (`7887e4c`). These are the
seeds of PLAN-01 (2 836 worlds per probe-A cell, 900 searches per probe-B cell), used neither
for tuning nor for reporting. Before (`probes_before.json`) → after:

| Probe | B1 engine | core patch |
|---|---|---|
| A, 72 cells: mean t | −0.80 … +1.11 | −0.16 … +0.20 |
| A: worst one-sided tail at 5% | 20.7% | 7.9% |
| A: cells with abs mean t above 0.1 | 72 | 36 (these rules are not admitted: return-driven) |
| B, grid family, any false at 0.05 (7 worlds) | 4.3–6.8% | 4.3–5.3% |
| B, level family, any false at 0.05 (7 worlds) | 5.3–40.3% | 4.8–8.0% |
| B, level family at 0.10 | 10.4–52.4% | 9.7–14.7% |
| D, one missing close | all 3 109 terms NaN, t = 0, p = 1 | 0 NaN terms, rows 3 082 → 3 053, t 1.49 → 1.46 |

The level family at 2 500 rows, regime 700, ρ 0.999 is still at 8.0% (900 searches), in line
with the failed probe-B cells on reporting seeds. Probe D meets criterion (e) in the engine.

## Unresolved, stated plainly

1. Criterion (b): 7 failed map cells and 290 incomplete ones; criterion (c): 4 failed probe-B
   family cells; criterion (d): power below 90% of B1 in 30 of 64 single-test and 14 of 18 family
   cells. Lists above and in `docs/lab/INFERENCE_VALIDITY.md` §5. Not retuned, not relaxed.
2. The engine has no lookup into the matrix: a trial in a failed or incomplete cell is still
   reported `admitted: true` when the predicate holds.
3. `lab/inference.py` now determines trial numbers and is **not** in `COMPUTE_PATH`
   (`lab/policy.py`) nor in `protected_paths`; both files are coordinator-owned. Until it is
   added, a change of `lab/inference.py` changes results without changing the fingerprint.
4. `Engine.decide` (not a STAT-01 function) does not hold the flag `not_admitted`. Members on a
   path without an admitted statistic are zero columns and cannot be promoted, but a member that
   covers less than about half of the family calendar can take part in the family while its own
   single test is not admitted.
5. `evaluate_family` now reports `rows` in blocks when the family needed blocks.
6. `benchmark_dev.json` and the numbers quoted from it are stale after the fingerprint change;
   `lab/benchmark.py` was not touched (not owned).
7. `docs/lab/INFERENCE_VALIDITY.md` §8 points to this handoff for the M4 measurements (demo
   comparison, post-patch probes); they are not repeated there.

## Resume

1. All commands of the assignment have been run and their outputs are committed. To reproduce:
   `python -m unittest discover -s tests` (481 tests), `python -m lab demo`,
   `python docs/lab/plan01/probes.py A B D --scale 1.5 --out <file>` (about 12 minutes on two
   cores; compare with `docs/lab/results/stat01/probes_after.json`).
2. Not run: Windows, the development benchmark on the patched core, any check on other seeds.
3. Nothing else of the assignment is open as work; items 1–6 of "Unresolved" are decisions for
   the coordinator and gate G1. A redesign for the failed cells needs tuning seeds and **fresh**
   reporting seeds: the ranges 50000–52999 and 300000–302999 are spent.
