# Inference validity: where the lab's statistics hold, and the corrected core (STAT-01)

**Status: draft.** The reporting-seed run is not finished: §5 is empty, and every number
below is from tuning seeds or from the present-core map. Nothing in this draft is an acceptance
result.

Synthetic worlds only. Every rate below is a property of those worlds and of the stated seeds.
None of it is evidence about a market, and nothing here authorises real-outcome research
(policy v6 is active, PLAN-01 is a proposal). Labels: [M] measured here, [J] judgment,
[L] from the literature, [U] unknown.

- Results: `docs/lab/results/stat01/` (`present_map.json`, `tuning.json`, `report.json`,
  `admissibility.json`, `probes_before.json`, `probes_after.json`).
- Code: `lab/inference.py` (registry and kernels), `lab/stress_worlds.py`, `lab/sizemap.py`.
- Baseline B1 `a818d4b`. Tuning seeds and reporting seeds are disjoint ranges (§9).

## 1. Summary

1. **The B1 statistic is valid on a narrow class.** For exogenous features, short horizons and
   unpredictable returns it holds its level. It is biased for every rule driven by past returns
   (price-derived rules, features that respond to the day's return, fitted `linear_wf` scores),
   and it is oversized under drift regimes for slow weights and long horizons, for exogenous
   features too (§3).
2. **Bias: removed by construction.** Positions are centred by their expanding mean and each
   bar's return by the mean of the returns after it. Each term then has mean zero whenever the
   expected return given the past is constant, for any rule that uses past data only (§4.1).
   On probe A (tuning seeds) the mean t of the dip and trend rules goes from +1.08 / −0.80 to
   about zero.
3. **What the bias repair does not fix.** A return-driven rule has few independent episodes
   and a skewed payoff. Its t-statistic stays lopsided (typically one tail near 6–7.5%, the
   other near 3.5% at a nominal 5%). Criterion (b) of the assignment is not met for such rules,
   so they are **computed without the bias and not admitted** (§4.2, §6).
4. **Dependence longer than a batch: batches as long as the weights require.** The per-bar terms
   are summed in blocks so that a batch spans the memory of the weights under a declared stress
   (regime drift of a tenth of daily volatility). A single test needs six such batches, a family
   member twelve; otherwise it is computed and not admitted (§4.3).
5. **Family test.** Joint sign changes of the batch means control the family-wise error
   strongly whenever the true-null members satisfy the symmetry the test assumes (argument in
   §4.5, measured with planted effects present). The half-point excess of the B1 family test is
   explained by the estimated mean return that couples the batches (§4.6).
6. **Not admitted, explicitly:** return-driven rules, `forward_min_return`, the controls
   baseline, `linear_wf`, plugins (§6). **Missing price bars** now remove only the decisions
   that hold them (§4.8).
7. **Cost** (tuning seeds; reporting-seed numbers pending). On the committed worlds at 2 500 rows the corrected single test keeps 95–99% of
   the power of B1 and the family search 83–92%; at 700 rows the single test keeps about 80%
   (§5.4). The loss is the price of not using the future to centre.

## 2. What was measured

**Worlds** (`lab/stress_worlds.py`, random namespace 101; `lab.worlds` untouched). Returns:
independent Gaussian (`indep`); heavy-tailed with volatility clustering (`garch`); the same with
first-order autocorrelation 0.1 (`ar`); the same with a hidden two-state drift of ±0.3% a day and
mean regime length 100, 400, 700 or 1 400 bars (`drift*`). Daily volatility 3%, drift 0.05%.
Columns: `x50`…`x999`, exogenous AR(1) at persistence 0.5, 0.9, 0.98, 0.995, 0.999; `fb90`,
`fb98`, `fb995`, whose shocks are 0.8-correlated with the same day's return shock; `vol`, tied to
the conditional variance; `val`, log close over its trailing 365-bar mean, a price-derived
column the spec does not reveal as such; `state`, an unrelated observable two-state chain.

**Rules** (24, all thresholded positions unless stated): raw level and 90-bar z-score of every
exogenous column; raw level of the feedback columns and the z-score of `fb98`; price trend
(close above its 200-bar mean), momentum (90-bar return positive), two dips (lowest quarter of
the 365-bar range; 30-bar return below −15%), value ratio (`val` < −0.25); latent volatility;
realised volatility (30-bar, top fifth of its 365-bar range); a conditional rule; and, on a
reduced grid (two rules, horizons 7 and 28), `forward_min_return`, the controls baseline and a
`linear_wf` score.

**Cells**: rule × horizon (7, 28, 56, 90) × rows (700, 1 200, 2 500, 4 000) × world: 2 688. A
cell at *R* rows uses the first *R* rows of a 4 000-row world. A price-derived rule is not a
null when returns are autocorrelated or follow a drift regime (trend following works there),
and a feedback rule is not exactly a null under autocorrelation; those cells are reported as
"not a null" and are not part of the size map.

**Criterion (b)** for a cell: both one-sided 5% rejection rates have a 95% Wilson upper bound
≤ 7.5% on at least 2 000 admitted simulations, and |mean t| ≤ 0.1; for the family test the upper
bound of the any-false rate is ≤ 7.5% at a nominal 5% and ≤ 15% at 10%.

**Probes.** `probes.py A B D --scale 1.5` on the unmodified core equals the committed
`probes_result.json` in every one of its 1 258 numbers (`probes_before.json`) [M].

## 3. The B1 statistic (present-core map)

`present_map.json`: 1 000 simulations per cell on tuning seeds. With 1 000 simulations a true 5%
cell misses criterion (b) by chance about one time in ten, so the counts are a diagnosis.
Entries: cells meeting (b) / cells with 1 000 usable simulations, and the worst one-sided rate.

| Feature class | Unpredictable returns | Autocorrelated | Drift regimes 100–400 | Drift regimes 700–1 400 |
|---|---|---|---|---|
| exogenous, z-score over 90 bars | 104/160, 6.8% | 49/80, 7.0% | 77/160, 8.6% | 98/160, 8.9% |
| exogenous, raw level | 70/115, 7.5% | 41/56, 6.7% | 21/112, 11.7% | 19/115, 14.2% |
| same-day feedback, raw level | 1/82, 13.7% | not a null | 0/80, 17.9% | 2/84, 18.9% |
| same-day feedback, z-score | 8/32, 9.5% | not a null | 7/32, 10.3% | 15/32, 9.8% |
| price trend, momentum, dips, value ratio | 0/100, 11.7–14.4% | not a null | not a null | not a null |
| volatility, latent | 11/16, 6.7% | 10/16, 6.6% | 0/32, 8.6% | 4/32, 10.0% |
| volatility, realised (price-derived) | 17/24, 6.6% | 7/12, 6.4% | 2/24, 9.5% | 10/24, 9.5% |
| conditional rule | 14/16, 6.5% | 6/8, 6.8% | 12/17, 7.0% | 13/16, 7.2% |
| `forward_min_return` (per-decision path) | 21/32, 7.0% | 7/16, 7.7% | 16/32, 8.2% | 20/32, 8.2% |
| controls baseline (per-decision path) | 12/16, 6.7% | 6/8, 6.2% | 12/16, 6.3% | 15/16, 6.0% |
| `linear_wf` score | 0/16, 15.0% | 0/8, 15.6% | 0/16, 15.7% | 0/16, 18.0% |

Power of the present statistic on the committed `linear` world is in the same file
(`single_power`) and in §5.4. Full tables: `python -m lab.sizemap --tables
docs/lab/results/stat01/present_map.json --method fullsample_batch_t`.

Two findings differ from the documents at B1. `SCIENTIFIC_RATIONALE.md` §4.1 reports the
feedback bias as "not visible"; it is not visible for 90-bar z-scores at 2 500 rows and is
large for level rules (13.7% in one tail with unpredictable returns). `BENCHMARK.md` §3.1
reports that regime drift "did not disturb the batch rule"; that holds for the grid at horizons
7 and 28 and fails at horizons 56 and 90 and for level rules.

**Why the bias exists** [derivation]. B1 computes Σ_s (w_s − w̄)(r_s − r̄) with w the tranche sum
of positions. Its expectation under unpredictable returns is −N·Cov(w̄, r̄), which is minus the
sum over lags k ≥ 1 of Cov(w_s, r_{s−k}). For an exogenous rule that is zero. For a rule driven
by past returns it is not: a trend rule is on more often in a sample that went up, so its mean
position is positively correlated with the mean return and the statistic is biased downward; a
dip rule is biased upward. The bias does not shrink with the horizon and grows as the sample
shrinks relative to the lookback, as probe A shows.

## 4. Corrections: design, derivation, alternatives

All comparisons of alternatives in this section are on **tuning seeds** (`tuning.json`: 600
simulations per stress cell, seeds 10000–10599; 300–600 per `lab.worlds` cell, seeds 200000+).
The adopted design was then measured once on reporting seeds (§5).

### 4.1 Terms that do not look back from the future

For a decision at bar t with position p_t held over bars t+L+1 … t+L+h:

- c_t = p_t − (mean of the eligible positions decided up to t), known at t;
- w_s = sum of c_t over the tranches held on bar s, known before bar s;
- e_s = w_s · (r_s − mean of the returns after s). The last bar has no later return and drops out.

**Claim.** If E[r_u | past of s] = μ for every u ≥ s (returns unpredictable, μ unknown), then
E[e_s | past of s] = w_s · (μ − μ) = 0. No property of the rule is used except that it is
causal, which the feature registry and the truncation test already enforce. Summing by return
instead of by decision, Σ_s e_s = Σ_u a_u r_u with a_u = w_u − Σ_{s<u} w_s / (bars after s): the
weights a_u are known before bar u and sum to zero exactly, which is why no mean return has to be
estimated (`lab.inference.zero_sum`, tested). Forward-demeaned returns of independent returns
are mutually uncorrelated (the Helmert transformation [L]), so the terms are uncorrelated under
the null as the B1 terms were, and the batches are not coupled through an estimated mean (§4.6).

**Alternatives measured** (B1 batch rule; worst cell and largest |mean t| over the 688 true-null
cells with unpredictable returns):

| Statistic | Worst one-sided rate, favourable / unfavourable | Largest abs mean t | Verdict |
|---|---|---|---|
| B1: full-sample centring of both factors | 20.4% / 17.6% | 1.17 | biased |
| expanding position mean, backward (expanding) return mean | 21.1% / 15.1% | 1.09 | rejected |
| B1 plus plug-in bias estimate (lagged covariances) | 21.4% / 14.9% | 1.09 | rejected |
| fixed design exposure 0.5, forward return mean | 9.0% / 10.3% | 0.34 | rejected |
| **expanding position mean, forward return mean** | 9.2% / 8.7% | 0.24 | adopted |

"Causal centring of positions and returns" in its literal form (backward means of both) does
not work: the backward mean of returns is known in advance but is correlated with a
return-driven weight, so the product keeps a bias as large as B1's. The plug-in correction
under-corrects by about lookback / rows. A fixed exposure is valid but wrong for rules whose
exposure is not one half.

### 4.2 What remains for return-driven rules

With the adopted terms, pooled over horizons and rows with unpredictable returns
(favourable / unfavourable, nominal 5% each): exogenous classes 4.8–5.0 / 4.9–5.0; trend
4.2 / 6.4; momentum 3.8 / 5.9; dips 6.1 / 3.5; value ratio 6.6 / 3.3; feedback level 3.7 / 6.3.
The numerator is exactly unbiased, so this is not a bias. It is skew: the pay-off of a trend
rule is right-skewed and that of a dip rule left-skewed, and to first order the mean of a
t-statistic is minus half the skewness of its numerator, however the batches are formed. With
ten to forty independent episodes in a few thousand bars the skew does not average out.

A second problem appeared when the batch length of §4.3 was applied to these rules: trend moved
to 2.3 / 8.7 and the value ratio to 8.8 / 1.4. The memory of a return-driven weight depends on
the path that decides the outcome (a trending sample has long runs and a profitable trend
rule), so a batch length or an admission decision taken from the weights selects on the result.

**Decision** [J, from the measurements]. A rule is *return-driven* if a feature it uses is
computed from the target price (known from the spec), or if the changes of its raw signal
correlate with the return of the same or one of the five previous bars by at least
max(0.1, 4/√rows) (`lab.inference.return_driven`; inputs only, never the returns that follow a
decision). Such a rule is computed with the unbiased terms and the B1 batch rule, and is **not
admitted**. Some probe-A cells may well meet criterion (b) with this statistic (§5.2 reports
them), but no predicate that the engine can evaluate separates such cells from the others, and
nothing was tuned to find one.

*Not done* [U]: a null distribution that regenerates the rule on surrogate price paths (sign
changes of centred returns) would carry the skew and could admit pure price rules. It needs a
few hundred recomputations per trial and could not be validated within this task.

### 4.3 Batches as long as the weights require

Under a drift regime the terms of a weight that moves slowly are dependent for as long as the
weight persists; batches shorter than that are correlated and the t-test over-rejects. This is
probe B, and it is also why every rule at horizon 90 fails under drift (a tranche weight
remembers at least its horizon).

*Memory.* τ = integrated autocorrelation time of the weights w (sum of sample autocorrelations
up to the first non-positive one; weights only, `lab.inference.memory`).

*Required batch length* [derivation]. Let the expected return move by d between regimes that
outlast a batch, and λ = (d/σ)². The regime part of a batch sum has a share λτ/(1+λτ) of its
variance, and for weights with exponential memory neighbouring batch sums of length m correlate
by τ/(4m). Keeping the product at or below c gives

    need(τ) = τ · [λτ / (1 + λτ)] / (4c),   λ = 0.01, c = 0.10.

λ = 0.01 is the stress of PLAN-01's probes (±0.3% a day against 3% volatility); it is a declared
assumption, not an estimate [U]. Fast weights need less than their own memory (τ = 30 gives 17
bars, so the B1 batches stand); slow ones need more (τ = 200 gives 333).

*Blocks.* The per-bar terms are summed in blocks of ⌈need/40⌉ bars (one bar if the B1 batch
already spans `need`), and the unchanged rule of `lab.evaluate.batches` is applied to the blocks:
at most 40 batches of at least 40 blocks. A single test is admitted with at least Q_MIN = 6
batches of the required length, otherwise it is computed and marked.

**Alternatives measured**, exogenous classes only (level, z-score, latent volatility,
conditional; pooled favourable / unfavourable; worst cell in brackets):

| Design | Unpredictable | Autocorrelated | Drift 100–400 | Drift 700–1 400 | Admitted |
|---|---|---|---|---|---|
| B1 statistic | 5.0 / 5.1 | 5.2 / 5.1 | 6.2 / 6.3 (16.2) | 6.4 / 6.3 (17.8) | 100% |
| adopted terms, B1 batches | 4.9 / 5.0 | 5.0 / 4.9 | 5.9 / 6.1 (14.4) | 6.2 / 6.0 (15.0) | 100% |
| blocks, need = τ, ≥ 6 batches | 4.8 / 4.9 | 4.8 / 4.7 | 5.1 / 5.2 (9.0) | 5.2 / 5.0 (10.2) | 89% |
| **blocks, stress rule c = 0.10, ≥ 6** | 4.8 / 5.0 | 4.9 / 4.8 | 5.1 / 5.2 (9.2) | 5.0 / 4.9 (8.1) | 83% |
| blocks, stress rule c = 0.05, ≥ 6 | 5.0 / 5.0 | 5.0 / 4.9 | 4.8 / 5.0 | 4.9 / 4.7 | 67% |
| blocks, stress rule c = 0.20, ≥ 6 | 4.8 / 5.0 | 4.8 / 4.7 | 5.3 / 5.4 (8.7) | 5.4 / 5.2 (10.7) | 95% |
| purge of one memory length between B1 batches | 4.4 / 4.5 | 4.3 / 4.4 | 4.2 / 4.3 | 4.4 / 4.1 | 99% |
| ladder: significant at 1×, 2× and 4× the batch length | 2.5 / 2.6 | 2.5 / 2.4 | 2.8 / 2.9 | 2.9 / 2.8 | 100% |

Worst cells are point estimates on about 500 simulations. The minimum number of batches (4, 6,
8, 10) made no measurable difference to the rates; six was kept as a floor below which a test
has almost no power. The purge holds its level without an admission rule but found the planted
effect about a fifth less often than blocks (§5.4 table, tuning column); the ladder rejects
half as often as it may and loses a quarter of the power.

### 4.4 A test for information beyond the price regime

`within_block`: the terms are forward-demeaned inside every batch, so the weights sum to zero
within each batch and an expected return that is constant within a batch cancels exactly, for
any persistence of the feature and with no estimate of memory. It held its level in every world
and class without an admission rule: 4.8–4.9 / 4.7–4.8 in all four groups of worlds, at most 3
of 368 cells above 1.5 × nominal by point estimate. It answers a narrower question: variation
of the weights *between* batches is discarded, so a feature that hardly moves within a batch
has almost no power, and on the planted linear effect it found 34.5% where the adopted statistic
found 51.7%. It is registered as a diagnostic: when a slow feature is significant under
`causal_block` and not under `within_block`, the evidence sits in a handful of regimes.

Residualising returns on a causal trend state (sign of the trailing 200-bar return, expanding
fit on earlier bars) was measured as the other candidate. With blocks it performed like blocks
alone (4.8–5.0 / 4.9–5.0, 10 of 384 slow-drift cells above 1.5 × nominal against 10): a causal
proxy sees too little of a hidden regime to matter. Rejected.

### 4.5 Family test: strong control, block design, pooled statistic

*Design.* All members share one calendar and one block length, the longest any admitted member
needs, so one set of batches serves the family and joint sign changes keep the dependence
between members. A member takes part only if Q_FAMILY = 12 batches of the length its own weights
require fit into the family's rows; the others, the return-driven members and the members on a
path without an admitted statistic get a column of zeros, which the test cannot reject.
Consequence [J]: one slow member lowers the number of batches for the whole family, so a
generator should not mix time scales in a family.

*Strong control* [argument, L for the ingredients]. Let I₀ be the true nulls. For every sign
pattern the maximum over all members is at least the maximum over I₀, so the critical value of
the single-step test is at least the critical value of the same test applied to I₀ alone, and
that test is exact whenever the joint law of the batch means of I₀ is invariant under sign
changes of whole batches (Westfall and Troendle 2008 [L, from memory]; Romano and Wolf 2005).
The condition is about the true nulls only; it does not need the false ones to be absent. It is
violated to the extent the symmetry is (skewed return-driven members, dependence between
batches), which is what §5.3 measures with planted effects present.

*Pooled statistic for weak dense effects* (`sign_flip_pooled`): mean squared t under the same
joint sign changes. It rejects "no member has an effect" and names no member, so it promotes
nothing. With an effect spread over five features at total signal-to-noise 0.12 it rejected in
58.7% of 300 worlds where the maximum statistic promoted a true member at 0.10 in 40.3%.

### 4.6 The half-point excess of the B1 family test

`BENCHMARK.md` reports 5.5% [5.2, 5.8] at a nominal 5% over 22 000 null searches and leaves the
source open. Derivation: B1 subtracts the sample mean return, so a batch sum is
B_b = X_b − A_b·x̄, with X_b the batch sum against the true mean, A_b the batch sum of the weights
and x̄ the error of the mean. The total ΣB_b = ΣX_b is unaffected (the weights sum to zero), but
every batch variance is lowered by σ²A_b²/N while the covariances between batches make up the
difference. Sign changes treat the batches as independent, so the reference distribution is
too narrow by a factor 1 − ψ/q in variance, where ψ is the share of the weights' variation that
is between batches and q the number of batches. With q = 40 and ψ between a quarter and a half
that is 0.3–0.6% in the scale of t, and at the critical value of a maximum over a hundred
hypotheses (about 3.7) it multiplies the tail probability by exp(3.7² × 0.003…0.006), that is
5.0% becomes 5.2–5.4%. Volatility clustering roughly doubles the term for the batches that carry
most of the variance. The forward mean of §4.1 does not have this coupling. Measurement on
reporting seeds: §5.3.

### 4.7 One-sided 5% use of the batch t-test with 4–40 batches of unequal variance

For q independent Gaussian batch means of which k have equal variance and q − k have none, the
one-sided size of the t-test is P(t_{k−1} > √(c²q(k−1) / (k(q−1+c²) − c²q))) with c the nominal
critical value (derivation in `lab.sizemap.t_test_worst_case`). Maximised over k this is exactly
5.000% for q ≤ 15 and rises to 5.001% at q = 16, 5.006% at 20, 5.017% at 30 and 5.024% at 40
(`t_test_one_sided_bound` in every result file). That these two-level configurations are the
worst ones is taken from Bakirov and Székely (2005) as used by Ibragimov and Müller (2010)
[L, from memory, not re-checked against the papers]; as a check, the largest size found over 40
random variance profiles per q with 100 000 draws each was 5.00% (q = 40), within Monte Carlo
error. So the doubt raised in `SCIENTIFIC_RATIONALE.md` §4.8 is bounded: under independent
Gaussian batch means of any variances the reserve test's excess is at most 0.024 points.
Non-Gaussian or dependent batch means are what the size map measures instead.

### 4.8 Missing price bars

At B1 one missing close made every term NaN and the trial was recorded as t = 0,
"inconclusive" (probe D). Now a bar without a return removes the decisions that hold it and
nothing else: with one missing close of 3 200 and a 28-bar horizon, 29 decisions drop out (27
here, 2 already lacked a label), the count is recorded (`price_gap_rows`, flag `price_gaps`), no
price is interpolated, and the statistic moves by less than 0.15 in t. If too many decisions are
lost the existing coverage rule returns `insufficient_data`.

## 5. Results on reporting seeds

Pending. `python -m lab.sizemap --suite report` was started on the code of commit `4420dec` and
had not finished when this draft was committed. No reporting-seed number exists yet.

## 6. What is admitted, and the predicate

`admissibility.json`: cell → method → status, rates with intervals, simulations, seeds, built
by `python -m lab.sizemap --admissibility report.json`. Statuses: `admitted`, `not_admitted`
(the predicate rejects at least 95% of simulations), `incomplete` (the predicate admits some
trials but fewer than 2 000 simulations), `failed`, `not_a_null`, `not_applicable`; for methods
other than the adopted one `meets_criterion_not_adopted`.

The predicate the engine evaluates (`lab.inference`, all from the spec and the trial's own
inputs, never from the outcome):

1. target `forward_log_return` against matched exposure (the per-bar path);
2. signal `feature` or `product` (not `linear_wf`, not a plugin);
3. not return-driven (§4.2);
4. at least 6 batches (single test) or 12 (family member) of length `batch_need(memory)` (§4.3).

A trial that fails any of these is computed and recorded with `admitted: false`, the reasons,
flag `not_admitted` and verdict `inconclusive`; in a family its column is zero, so it cannot be
promoted.

**Explicitly excluded paths.** `forward_min_return` and the controls baseline use the
per-decision statistic. For exogenous features it was close to nominal on the reduced grid
(§3), but it has the full-sample centring of B1, no unbiased form for return-driven rules, and
two rules at two horizons are not a map. `linear_wf` scores are return-driven through their
fitted coefficients (15–18% in one tail at B1); with the unbiased terms their rates are in
`report.json` for information. Plugins were not measured at all. Conditional rules on an
exogenous condition are measured and admitted like other exogenous rules; a condition on a
price-derived feature makes the rule return-driven.

## 7. Unvalidated assumptions, unsupported methods, incomplete cells

- **Stress level** [U]. The batch rule is built for drift up to a tenth of daily volatility in
  regimes that outlast a batch. A stronger drift needs longer batches; nothing here measures
  what a market does.
- **Symmetry and tails.** Innovations are Gaussian or Student-t(5), symmetric. Skewed
  innovations, jumps and leverage (returns that move future volatility) were not simulated.
- **Return-driven screen.** Measured at feedback correlation 0.8 only. A response weaker than
  the threshold passes as exogenous (the unbiased terms still apply, so only the skew and the
  path-dependent batch length are at stake). A responsive column hidden inside a product or a
  condition, or one that follows returns with a delay of more than five bars, is not detected;
  a slow price-derived column published as its own source (a long moving average, say) is the
  case to watch. A declared `derived_from` field in the column metadata would close this
  (proposal for ICD-A, not implemented).
- **Valuation-like ratios** are represented by one column and one threshold.
- **Shared simulations.** Cells of different rows and all rules of a world share the same
  simulated paths, so cells are not independent and a table-wide count of "cells above the
  bound" is not a binomial count.
- **Power** was measured for exogenous planted effects only. There is no committed world with a
  price-rule effect; the "not a null" cells show rejection rates there but no truth to compare.
- **Per-decision path, `linear_wf`, controls, plugins:** unsupported for promotion (§6).
- **Step-down family test, surrogate-path null for price rules, skew-corrected t:** not
  implemented.
- **Incomplete cells** are listed by status in `admissibility.json` and counted in §5.1.

## 8. Core patch (M4) and what the coordinator has to do

The last commit of the branch changes, in `lab/engine.py` only: `tranche_weights` (causal
centring), `differential` (returns the block sums of §4.3, purge gap 0, so every caller of
`differential` + `evaluate.batches` gets the corrected test without change), `trial_statistics`
(estimate, interval and verdict from the corrected statistic; new keys `timing_cov_sample`,
`inference_method`, `admitted`, `admission`, `weight_memory`, `block_bars`, `batch_bars`,
`price_gap_rows`; `timing_cov` is now the unbiased estimate), `family_matrix` (block sums of the
admitted members, zero columns for the others) and the statistical lines of `reserve_check`
(not admitted on reserve rows → `inconclusive`). `lab/evaluate.py` and `lab/comparators.py` are
unchanged. One existing test (`test_per_bar_series_equals_the_overlapping_sum_and_is_uncorrelated`)
asserted the B1 identities and was updated in the same commit.

For integration I1:

1. `lab/inference.py` now determines trial numbers. Add it to `COMPUTE_PATH` in `lab/policy.py`
   and to `protected_paths` in the policy JSON (both coordinator-owned).
2. The compute fingerprint changes; regenerate `benchmark_dev.json` and the numbers quoted from
   it in `BENCHMARK.md` and `SCIENTIFIC_RATIONALE.md`. `benchmark.centring_world` reads
   `tranche_weights` and still runs, but its "sample mean" arm no longer describes the engine.
3. `Engine.decide` is unchanged and still holds only three flags. Promotion of a trial that is
   not admitted is prevented by its zero column, not by `decide`; a reader of `decide` should
   know that, and CORE-02 may want to hold `not_admitted` explicitly.
4. `evaluate_family` reports `rows` in blocks, not bars, when the family needed blocks.
5. The demo still runs; its promoted set and record count change (handoff).

## 9. Seeds and reproduction

| Use | Stress worlds (namespace 101) | `lab.worlds` and probe-B worlds |
|---|---|---|
| tuning (`present`, `tune`, `check`) | 10000–10999 | 200000–200599 |
| reporting (`report`) | 50000–52999 | 300000–302999 |
| permanent tests | 3–12 | 1–12, 400000–400149, 1000 |

The probes of PLAN-01 use `lab.worlds` seeds 50000–83000 and the development benchmark 1000+;
neither range is used above.

    python -m unittest discover -s tests -p 'test_lab_*.py'
    python -m lab.sizemap --suite report --out docs/lab/results/stat01/report.json
    python -m lab.sizemap --admissibility docs/lab/results/stat01/report.json --out docs/lab/results/stat01/admissibility.json
    python -m lab.sizemap --tables docs/lab/results/stat01/report.json --method causal_block
    python docs/lab/plan01/probes.py A B D --scale 1.5 --out docs/lab/results/stat01/probes_after.json

Every result file carries the hash of the code that produced it (`code_sha256`: `inference.py`,
`stress_worlds.py`, `sizemap.py` and the core files they call) and its seed ranges. Rates are
stored as counts `[usable, admitted, mean_t, se_mean_t, median_batches, upper_k, lower_k,
two_sided_k]`; `lab.sizemap.expand` turns them into rates with 95% Wilson intervals.

## 10. References

As recalled; none was re-read for this task [L, from memory].

- Arellano, M. and Bover, O. (1995). Another look at the instrumental variable estimation of
  error-components models (forward orthogonal deviations).
- Bakirov, N. and Székely, G. (2005). Student's t-test for Gaussian scale mixtures.
- Canay, I., Romano, J. and Shaikh, A. (2017). Randomization tests under an approximate symmetry
  assumption.
- Ibragimov, R. and Müller, U. (2010). t-statistic based correlation and heterogeneity robust
  inference.
- Romano, J. and Wolf, M. (2005). Exact and approximate stepdown methods for multiple hypothesis
  testing.
- Stambaugh, R. (1999). Predictive regressions.
- Westfall, P. and Troendle, J. (2008). Multiple testing with minimal assumptions.
