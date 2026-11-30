# SEARCH-01 handoff — search over declared spaces with valid selection accounting

Status: **all four milestones delivered; scientific acceptance (a)–(e) met as measured, with the
limits listed below.** Synthetic data only. Nothing here is market evidence, and nothing here
changes the active policy, the registry, the journals, the monitor or any protected core file.

| | |
|---|---|
| Branch | `dev/search-01` |
| Base (B1) | `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` (verified with `git rev-parse HEAD` before branching) |
| Dependency SHAs | none (wave 1) |
| Final SHA | the head of `dev/search-01`: the commit that contains this version of the file, on top of `56de84d4de5870fa5bf6a8fd8ec18c5a2306f050` (document, tables, tests) and `ae445c4` (results). `lab/` has not changed since `646f92c`. |
| Environment | Python 3.12.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, pandas 3.1.1, arch 9.0.0; Linux, 2 cores, 8 GB |

## Files

| File | Content |
|---|---|
| `lab/spaces.py` | Declared universes: data-only declarations over the experiment grammar, validated through contract v1, hashed, enumerable, with partitions and pull order |
| `lab/adaptive.py` | Panel worlds (namespace 106); the ICD-B wrapper; the three modes; pooled statistics; `procedure_declared` / `procedure_calibrated` bodies; measurement, tuning, tables, CLI |
| `tests/test_lab_adaptive.py` | 29 tests |
| `docs/lab/ADAPTIVE_SEARCH.md` | Method, measurements, guidance, model-in-the-loop statement, FD-3 statistics, limits |
| `docs/lab/results/search01/report.json` | Reporting run (reporting seeds), with code hashes and `result_sha256` |
| `docs/lab/results/search01/tables.md` | Every table, generated from the report |
| `docs/lab/results/search01/tuning.json` | Tuning of the validation split (tuning seeds) |

Nothing else is touched. `lab/search.py` is unchanged; there is no core patch commit.

## Checkpoints

| Milestone | Commit | Content |
|---|---|---|
| M1 | `346fed82608606f65a44a9449527a830517350d9` | spaces and full-space mode |
| M2 | `030cb149ecb9de18a32f7d03c90b34a5a8555c8a` | procedure-level calibration |
| M3 (code before tuning) | `b94e0fb9886e22ab3f46f4ec6f39e9ed25bc2994` | validation split and pooled statistics; the tuning run used exactly this code |
| M3 | `483947e8c607b036ba2551c57757057c408bbf5e` | tests, tuning result, handoff |
| M4 (code frozen) | `6154555b8852a049eecfb8aa8e5acec51717aa48` | guidance sections |
| M4 (final code) | `646f92ce4c4c97edfdcb02ab777158ef30ddc213` | one more analysis (list chosen knowing the later rows); the reporting run used exactly this code |
| M4 (partial results) | `e55511b5bd3732af75409b4d3293d38c882fb1de` | `size` section only |
| M4 (complete results) | `ae445c442836065ff0d2e4dd48a296397d1f34b4` | all five sections of `report.json` |
| M4 (document) | head of the branch | `ADAPTIVE_SEARCH.md`, `tables.md`, two more tests, this file |

## Commands and results

| Command | Result |
|---|---|
| At B1: `python -m unittest discover -s tests -p 'test_lab_*.py'` | 50 tests pass |
| At B1: `python -m lab demo --out <tmp>` | matches PLAN-01 §2.1: null world 29 naive hits, nothing promoted; planted world two candidates promoted, both `replicated`, R1; 434 ledger records; replay matches |
| `python -m unittest tests.test_lab_adaptive` | 29 tests pass, none skipped (21 s) |
| `python -m unittest discover -s tests -p 'test_lab_*.py'` | 79 tests pass (50 at B1 + 29), none skipped |
| `python -m unittest discover -s tests` | 472 tests pass (443 at B1 + 29), none skipped |
| `python -m lab demo --out <tmp>` on the final code | every reported number equal to B1; only the time-dependent ledger head and anchor hashes differ |
| `python -m lab.adaptive --tune --workers 2 --out docs/lab/results/search01/tuning.json` (code at `b94e0fb`) | 13 min; tuning seeds; selected fraction 0.5, list of 3 |
| `python -m lab.adaptive --report --workers 2 --only size mde_null power mde_power cost --out docs/lab/results/search01/report.json` (code at `646f92c`) | 2 h 13 min; reporting seeds; `result_sha256` `e74c7556d1505501981e2bb3135ecce3cb8806badcb82f12204cba6af3911cce`. `--only` changes the order of sections, not their content; the plain command `python -m lab.adaptive --report --out docs/lab/results/search01/report.json` computes the same sections. |
| `python -m lab.adaptive --tables docs/lab/results/search01/report.json > docs/lab/results/search01/tables.md` | committed; a test checks that the file equals the generated text |

Development previews on tuning seeds at M1–M3 are in the Git history of this file; none is a
reported result.

## Scientific acceptance (PLAN-01 §7, SEARCH-01)

All rates are from the reporting run; intervals are 95% Wilson; details in
`docs/lab/ADAPTIVE_SEARCH.md` §4.

| Criterion | Result |
|---|---|
| (a) each mode holds its level, 95% upper bound ≤ 1.5 × nominal, ≥ 2 000 searches | **Met**, 4 000 searches per cell, both levels. Full space: 32 cell-levels (universes of 1 to 4 608 members), extreme 5.5% [4.8, 6.2] at 5%. Procedure level: 20 cell-levels, extreme 5.8% [5.1, 6.6]. Validation split: 8 cell-levels, extreme 5.5% [4.9, 6.3]. One procedure-level cell-level is statistically above nominal; it is inside the criterion and equals the known half-point excess of the base test. |
| (b) the visited-only shortcut fails on the same searches | **Met**: above nominal in all 28 cell-levels. 10.4–21.5% at a nominal 5%; a family declared from the best five members 73.5–97.3%. |
| (c) power compared at equal compute against the fixed grid | **Done**. Calibrated adaptive search against a fixed grid of the same size, paired on the same searches, 34 comparisons at 10%: −4.6 to +2.1 points, significantly worse in 10, better in 1. |
| (d) the size–effect table is reproduced by a command | **Met**: `--report --only mde_null mde_power`, printed by `--tables`. Detectable daily signal-to-noise ratio at 80% power and 10%: 0.084 for one rule, 0.155 for 4 608 members. |
| (e) the model-in-the-loop recommendation follows from measurements and states residual assumptions | **Done**: `ADAPTIVE_SEARCH.md` §6. |

## Assumptions

1. Measurement stays inside the cell where the present inference was measured as near
   nominal: exogenous features with the persistences of `lab.worlds`, z-score windows of at
   most 120 bars, unpredictable returns, 2 500 exploration rows, forward log returns against
   matched exposure (the per-bar path). Every mode inherits whatever excess the base test has.
2. A member with too little data keeps a zero column: never selected, still counted.
3. Axis values are declared most plausible first; that order fixes base members and the order
   in which a search pulls the others.
4. "Statistic-closed" means: a procedure sees only the |t| of members it has visited, on the
   full exploration rows. Halving and the bandit allocate member computations over arms, not
   rows of data.
5. The acceptance bound is the upper end of the two-sided 95% Wilson interval.
6. Truth labels count a member as false only if it reads no column the planted signal uses.

## Unresolved, unvalidated, incomplete

- Not run: price-derived features, slow level rules under drift, a missing price bar,
  autocorrelated returns, `null_ar`, `null_persistent`, `null_feedback`, `null_drift`, other
  sample sizes and horizons, the per-decision inference path, one-sided universes.
- Strong control for procedure-level calibration is measured (conservative in 34 cells), not
  proven.
- Min-p with randomly drawn patterns is an approximation; one of eight pooled cell-levels is
  statistically above nominal (11.0% [10.0, 12.0] at 10%).
- One validation-split cell with an effect present is statistically above nominal at 5%
  (6.5% [5.1, 8.2], one interval in 28); reported, not explained.
- Pooled statistics only on `panel4`; greedy forward selection only on `pairs12`; universes
  above 4 608 members not run (larger sizes in the size–effect table are a formula).
- Procedure-level calibration of a language model's loop was not attempted (no model call is
  authorised).
- No protected-suite run. No Windows run.
- The first reporting launch (code at `6154555`) was stopped after about three minutes, before
  any section had finished, to add one analysis. It wrote no file and showed no result.
- `lab/adaptive.py` is about 1 000 lines because wave 1 gives this task two files in `lab/`.

## Deviations from the plan and disagreements with it

`ADAPTIVE_SEARCH.md` §8. In short: procedure-level calibration is valid but bought neither
compute nor power here and should not rank second; universe size is not free even when the
whole universe is computed; the validation split does assume the list is independent of the
validation rows; acceptance at 1.5 × nominal is loose; a sum-type rejection cannot promote a
member.

## Requests for integration I1

`ADAPTIVE_SEARCH.md` §11: a family matrix on a stated calendar; if STAT-01 changes batch
formation or the resampled statistic, adapt `adaptive.null_statistics` and the call in
`adaptive.validate`, then re-run the report (a test is skipped with a message when the compute
path differs from the one in the report, and fails when `adaptive.py` or `spaces.py` differ);
declared search modes and record bodies for CORE-02; enforcement of declaration order and of
submissions per validation part for MEM-01.

## Next step

Nothing remains inside SEARCH-01's scope. For the coordinator at I1: review the branch
history from B1, run `python -m unittest discover -s tests`, and decide whether the
recommendation in `ADAPTIVE_SEARCH.md` §5–§7 is adopted. After STAT-01's core patch, re-run
`python -m lab.adaptive --report --workers 2 --out docs/lab/results/search01/report.json`
(about two and a quarter hours on two cores, `--resume` continues an interrupted run),
regenerate `tables.md` with `--tables`, and compare the acceptance summary with the one
recorded here. GEN-01 can build on `lab.spaces` declarations and on full-space accounting,
which a test shows already runs through the unmodified engine as a `fixed` family.
