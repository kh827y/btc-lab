# STAT-01 handoff — inference validity map and corrected inference core

Branch `dev/stat-01`, started from B1 `a818d4bf8a99e5ffc3c3da8649e2413171f32c94`. Single agent,
synthetic data only. Policy v6 stays active; nothing here authorises real-outcome research.

## Status

| Milestone | State |
|---|---|
| M1 diagnosis reproduced, present-core map committed | **done** (this commit) |
| M2 candidates measured on tuning seeds | not started |
| M3 design chosen, reporting-seed results and matrix | not started |
| M4 core patch and tests | not started |

## Completed (M1)

1. **Baseline verified.** `git rev-parse HEAD` on the fresh workspace gave
   `a818d4bf8a99e5ffc3c3da8649e2413171f32c94`; `dev/stat-01` was created from it.
   `python -m unittest discover -s tests -p 'test_lab_*.py'` at B1: 50 tests, all pass
   (Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0).
2. **Probes A, B, D reproduced on the unmodified core** (acceptance a).
   `python docs/lab/plan01/probes.py A B D --scale 1.5 --out docs/lab/results/stat01/probes_before.json`
   (A 73 s, B 473 s, D 0 s on two cores). Every one of the 1 258 numeric leaves equals the
   committed `docs/lab/plan01/probes_result.json` exactly (same seeds, same library versions), so
   the reproduction is exact, not merely within Monte Carlo error.
3. **New files** (all owned by STAT-01, no core file touched):
   - `lab/stress_worlds.py` — worlds for the map (ICD-C interface, random namespace 101):
     independent, GARCH, autocorrelated returns, drift regimes of mean length 100/400/700/1400;
     exogenous features at persistence 0.5–0.999, same-day feedback features, a latent
     volatility feature, a price-derived value ratio, an unrelated two-state column; `dense`
     (weak effect spread over five features of the committed `null_garch` world).
   - `lab/inference.py` — registry (name → callable, required inputs, admissibility predicate)
     and the kernels: the B1 statistic as pure functions (`fullsample_batch_t`, `per_decision`),
     candidates, and helpers. The candidates are **unmeasured at M1**; their constants are
     placeholders until M2/M3.
   - `lab/sizemap.py` — size-map runner with resumable cells (`data/stat01/work/`, ignored).
   - `tests/test_lab_inference.py` — 25 tests (identities, equality of the legacy kernels with
     the engine at B1, determinism, schema). Lab tests now: 75, all pass.
4. **Present-core map.**
   `python -m lab.sizemap --suite present --out docs/lab/results/stat01/present_map.json`
   (1 227 s on two cores; code hash `709bf9e4…` recorded in the file). 1 000 simulations per
   cell on tuning seeds 10000–10999 (stress worlds) and 500 per power cell on seeds
   200000–200499 (`lab.worlds` `linear`). 2 688 cells: 24 rules × horizons 7/28/56/90 ×
   rows 700/1 200/2 500/4 000 × 7 worlds (special paths at horizons 7 and 28 only).
   Each cell stores `[usable, admitted, mean_t, se_mean_t, median_batches, upper_k, lower_k,
   two_sided_k]`; rates are k/admitted with Wilson intervals (`lab.sizemap` helpers, added at M2).

## Results at M1 (B1 statistic, 1 000 simulations per cell, indicative)

"Passes" means both one-sided 5% rejection rates have a 95% upper bound ≤ 7.5% and |mean t| ≤ 0.1.
With 1 000 simulations a cell passes only if its observed rate is ≤ about 6.0%, so a true 5%
cell fails by chance in roughly one case in ten; the counts are a diagnosis, not an admission.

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

Entries are cells passing / cells with 1 000 usable simulations, and the worst one-sided rate.
Findings: (i) the bias of probe A is present for every price-derived rule and also for features
that respond to the same day's return in level form, which `SCIENTIFIC_RATIONALE.md` §4.1
reported as not visible; (ii) `linear_wf` scores are biased the same way; (iii) under drift
regimes level rules on persistent features and all rules at long horizons are oversized, the
more so the longer the regime; (iv) price-derived rules are not nulls when returns are
autocorrelated or follow drift regimes, so those cells measure power, not size.

## Assumptions and limits

- The drift size (±0.3% a day against 3% daily volatility), the regime lengths and the feedback
  correlation (0.8) are stress assumptions taken from PLAN-01's probes, not estimates of any market.
- A map cell at rows *R* uses the first *R* rows of a 4 000-row world, so cells of different
  rows share simulations (rates per cell are unbiased; cells are not independent).
- Valuation-like ratios are represented by one column (`val`, log close over its 365-bar mean).
- `linear_wf`, the controls baseline and `forward_min_return` are measured on a reduced grid
  (two rules, horizons 7 and 28) only.

## Remaining

M2: run `python -m lab.sizemap --suite tune --out docs/lab/results/stat01/tuning.json` (all
candidates, tuning seeds only), choose the design from its `design_sweep`. M3: fix the constants
in `lab/inference.py`, run `--suite report` on reporting seeds (50000+ and 300000+), write
`admissibility.json` and `docs/lab/INFERENCE_VALIDITY.md`. M4: core patch in a separate last
commit (`lab/engine.py` functions `tranche_weights`, `differential`, `trial_statistics`,
`family_matrix`, statistical lines of `reserve_check`; `lab/evaluate.py` if needed), probes
after the patch, tests.

## Next step

Commit the helper additions to `lab/sizemap.py` (tables, criterion, admissibility), then launch
the tuning suite; it is resumable, so an interrupted run continues from `data/stat01/work/tune/`.
