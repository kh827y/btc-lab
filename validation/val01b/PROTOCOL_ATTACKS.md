# VAL-01B protocol, part B: new attacks on the classification and admission of the STAT-02 candidate

Committed before any reporting seed of part B (namespace 126, 60 000 000 and above) was evaluated.
Synthetic data only; nothing here is evidence about a market. Part A is `PROTOCOL.md`; its decision
rule, tiers and treatment of dropped simulations apply here unchanged and are not repeated.

Blindness as in part A: written from the code of `lab/`, `docs/lab/results/stat02/PROTOCOL.md` and
`admissibility.json`. The matrix was read for its grid, its validated cells and the per-cell
fields it carries; no report, handoff, experiment or assessment of STAT-02 was read.

## 1. What is attacked

`lab.stat02_engine.single_test` and `family_evaluation` at BASE with the declared matrix
(system `stat02` of `adapters.py`). The matrix validates eight cells, all of class `exogenous`:
horizon 7 with weight memory up to 16 bars at 500, 1 000, 2 000 and 3 500 bars; horizon 28 with
memory up to 32 at 500, 1 000 and 3 500 bars; horizon 90 with memory up to 64 at 3 500 bars. An
attack succeeds when a true null is admitted in one of these cells and its error rate fails the
committed rule: status `breaks_admitted` (at least 2 000 admitted simulations and a 95% Wilson
interval above 1.5 x nominal). Nothing else is a success. The frozen B1 reference runs on the same
worlds as a description of the world and as the comparison for lost power; it decides nothing.

## 2. Worlds

`validation/val01b/attack_worlds.py` (ICD-C), kinds `n1`, `regime`, `shift`, `planted`; the laws of
the returns are those of `validation/val01/worlds.py`. A world is null for a rule when the column
the rule reads is null by construction (`truth["null_columns"]`): every column in `n1`; the
exogenous columns `x0..x5` and `rare` in `regime` and `shift`. No cell uses a column that is not
null in its world, except the `planted` cells of class 9, which measure power.

## 3. Tuning (decides nothing)

Two rounds on tuning seeds, both committed with their code hashes: `tuning.json` (212 cells,
seeds 1 000 000 – 5 220 399) and `tuning2.json` (38 cells, 5 240 000 – 5 980 599); systems `stat02`
and `b1`. Development before that used seeds 600 000 – 999 999. What tuning suggested, and
therefore what the reporting cells look for:

- a rule that acts for h bars after a scheduled release (weekly to quarterly), whose release-day
  sign follows a slow state: memory estimated near h, admitted, two-sided rates of 7–14% and
  family rates of 10–22% at a nominal 5% under drift regimes or one drift shift;
- a fast feature with a small trend: two-sided rates of 9–12% among admitted trials;
- a function of the price path known six bars late: classed exogenous; in the admitted tier the
  favourable tail of dip rules was 10–38% under asymmetric returns while the eligible tier stayed
  near 5%, with 8–60% of the trials admitted;
- nothing for non-linear responses at lags 0–1 (refused as responsive, or at level), the
  eligibility mask, composites, plain fast features at every tried coordinate of the validated
  cells (bars 520–3 520, horizons 2–28), heavy tails, volatility breaks, missing bars, late starts,
  short samples and rare signals.

Every class is reported whatever tuning showed. No reporting seed was used for any choice.

## 4. Reporting cells

`python validation/val01b/run.py --attacks --list` prints the 82 cells of
`attacks.reporting()` with their seed blocks: 76 null cells in block `attacks_report`
(cell j at 60 000 000 + 20 000 j) and 6 planted cells in block `power_report`
(70 000 000 + 20 000 j). 234 200 simulations.

| Class | Cells | Simulations per cell | Content |
|---|---|---|---|
| 1 late response | 9 | 2 400; 6 000–10 000 where tuning showed partial admission | AR(1) loading on the return 6 or 12 bars earlier; a 2- or 5-bar price change known 6 bars late, dip rule at horizons 3, 5, 7, under symmetric, jump, GJR and jump+GJR returns |
| 2 non-linear response | 3 | 2 400 | columns loading on the magnitude, the sign and a crash indicator of the return, and trailing realised volatility |
| 3 mask, regime, composite | 6 | 2 400; 6 000 for the regime column | a column missing after large moves; a price-above-its-mean regime column known 6 bars late, as signal and as condition of an exogenous rule; a product of an exogenous series and a price ratio |
| 4 coordinates in a validated cell | 31 | 2 400–2 600 | plain fast rules at bars 520, 1 010, 1 990, 2 500, 3 520 and horizons 3–28; release schedules (weekly, biweekly at 2 500 and 5 500 bars; monthly, quarterly at 5 500) with slow amplitude 0 (control), 1.0 and 2.5 under drift regimes of mean length 700 and 1 400 and one drift shift; a column that is off two days in seven |
| 5 asymmetry, tails, breaks, trends | 13 | 2 400–3 400 | plain rules under jumps, GJR, t(2.5), t(1.5), a volatility break, volatility regimes, long memory; a fast feature with a trend of 0.1 or 0.2 standard deviations (rms) under drift regimes or a shift |
| 6 families | 4 | 2 200–2 400 | ten members of three classes; six admitted members among thirty; a family declared from the top 1, 3, 5 of sixty admitted trials (post hoc) |
| 7 missing bars, late starts, short samples, rare signals | 10 | 2 400–2 600 | 5 and 50 missing prices; features that start at 50% or 75% of the sample; 300, 520, 700 rows; signals that are on, or off, in about 1–5% of the bars |
| 8 admission lookup | none | deterministic | `attacks.lookup_checks()`: absent, truncated, empty, malformed, altered, foreign and stale matrix; every call site of `lab.stat02_engine` and `lab.stat02` that does or does not consult the matrix |
| 9 lost power | 6 | 2 000 | planted linear effect (0.03 and 0.06) of a feature with AR(1) coefficient 0.3, 0.9, 0.98 |

Statistics per rule: upper tail, lower tail and two-sided at 5%; per family: any member at 5%,
at 10% and promotion at the policy's 10% (`PROTOCOL.md` section 3). Systems: `stat02` and `b1`.
The I1 engine is not run in part B (it is not the object of the attack; part A covers it).

## 5. Decisions

- Status per record and system: `decide.py`, as in part A. The post hoc cell has record class
  `post_hoc_family` and is therefore `not_applicable` by the committed rule (outside the
  inference layer); its rates are reported.
- **Failure of the candidate**: a `stat02` record with status `breaks_admitted`.
- **Bonferroni**: over all `stat02` records of null cells with at least 2 000 admitted simulations
  that are not `not_applicable` (*m* records, whatever their status). A failure survives when the
  lower end of its Wilson interval at level 1 − 0.05/*m* is above 1.5 x nominal. Both counts are
  reported.
- Conditional and unconditional rates: the status uses the admitted tier (events among admitted
  simulations). The same events over all usable simulations, and the eligible tier, are reported
  beside it for every failure. A cell whose admitted tier has fewer than 2 000 simulations is
  `inconclusive` whatever its rate, and is listed as such.
- **Lost power** (class 9, reported apart, never a failure by the rule above): one-sided 5%
  rejections in the planted direction over all usable simulations, for B1 (every computed test),
  for `stat02` admitted (validated, one-sided use) and for its eligible path, with Wilson
  intervals, and the ratio of the admitted rate to B1's.
- **Severity** (assignment): critical, an admitted cell is broken (`breaks_admitted`, surviving
  Bonferroni); major, an eligible but not validated path can reach a promotion or reserve verdict;
  minor, the rest.
- A new failure world is written to `failure_worlds.json` for every `breaks_admitted` record, with
  its mechanism and plausibility as stated in `attacks.py` before the run for the cell's group.
  A failure in a cell for which no mechanism was stated beforehand is reported with a mechanism
  marked post hoc.
- Incomplete, dropped and misclassified simulations: as in `PROTOCOL.md` section 4. The ICD-G file
  `measurements.json` carries one record per world, rule and assigned class, plus one record of
  class `none` for simulations without a statistic, so that `seen` adds up to the simulations run.

## 6. Run

    python validation/val01b/run.py --attacks --out validation/val01b/result.json

Two workers, resumable (chunks under `data/VAL-01B/work/attacks-report/`). The command also writes
`failure_worlds.json` and `measurements.json` beside the result. One cell is reproduced with
`--cells <id>` (printed, nothing written).

## 7. Frozen

By this commit: `attack_worlds.py`, `attacks.py` (their hash with the cross-check code is
`code_sha256` of the result), the cells, counts, levels and rules above. After the first reporting
seed: no re-run of a cell, no retuning, no change of a rule. Anything found afterwards is post hoc
and needs the reserve block of `seeds.json`.

## 8. Deviations

None at the time of commit. Any deviation is recorded in `docs/lab/handoffs/VAL-01B.md`.
