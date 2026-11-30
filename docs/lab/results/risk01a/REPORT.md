# RISK-01A — Risk forecasts: targets, proper scores, reference models and what can be confirmed

Preparatory deliverable of the P1 batch (`docs/lab/assignments/P1/RISK-01A.md`). It is the
theory and simulation half of the risk track. It is not CONF-01, it builds no engine, and none
of its methods is accepted by being delivered. All worlds are synthetic; nothing below is a
statement about a market.

Marks: **[A]** analytical (derived here, checked by a test where one is named), **[S]** simulated
on reporting seeds (numbers in `tables.md`, rendered from `report.json`), **[T]** simulated on
tuning or development seeds (not evidence), **[Q]** quoted from the literature (§8 says whether
the source was checked), **[J]** judgment.

Protocol: `PROTOCOL.md`, frozen in commit `b0ff41a` before the reporting run. Code
`cbe1ae192ad8`, namespace 128, seeds in `declaration.json`.

---

## 0. Result in brief

1. **The VAL-01 mechanism is present for every risk target** [S]. In worlds whose volatility
   has levels, a persistent or trending feature that is independent of the price is "found" to
   improve the forecast. At a nominal 5%, the largest one-sided rejection rate of the exact
   null is 50.4% [48.2, 52.5] (1058/2100) against a non-adaptive reference with the usual
   tests, and still 7.2% to 13.8% per target/score against the best simple reference with the
   best of the tests measured (four batch means). No target, score or test has a worst cell
   within the bound. The forward minimum return is not worse than realised variance or maximum
   drawdown: the failure belongs to the comparison, not to that label (§5.1).
2. **Acceptance criterion (a) is not met as written** [S]. Of 1 460 combinations of
   target/score, horizon, sample size and test, none passes when both tails and the mean are
   required in every null cell; 33 pass when a nested candidate is judged on the upper tail
   only; 324 pass on a smaller domain of stationary or causally standardised features. All
   others are failed or incomplete, with their numbers in `combinations.csv` (§5.2).
3. **Which tests** [S]. A Bartlett long-run variance with normal critical values is valid in
   no cell of either domain; the plain Diebold–Mariano test in 11 of 280 cells of the smaller
   domain. Four batch means (128 of 280 cells) and the fixed-b test (105) hold their level
   most widely, and only for stationary or standardised features (§5.2).
4. **The design matters more than the test** [A][S]. When the feature and the misfit of the
   reference both have a level in the sample, one side of an equal-accuracy pair is truly
   better in that sample, and no variance estimate repairs it (§4.4). An adaptive,
   score-calibrated reference and a standardised feature do (§5.3).
5. **Scores** [A]. QLIKE ranks variance forecasts correctly with a noisy label; squared error
   of the logarithm scores the mean of the logarithm, which lies below the logarithm of the
   mean by 0.150, 0.036, 0.018 and 0.011 at 7, 28, 56 and 90 bars. Every reference therefore
   needs a version calibrated to the score, or a candidate wins by a constant (§2, §3.2).
6. **Reference models** [S]. No single simple reference is best in every world: GARCH(1,1)
   where volatility mean-reverts, a slow exponentially weighted mean after breaks, the
   unconditional mean when nothing moves. The unconditional reference scores two to six times
   worse in QLIKE after breaks and during a decline (§5.5).
7. **Power against the best simple reference** [S]. With improvements of up to 14% in mean
   QLIKE, nothing is confirmable within one, two or three years at any horizon. The 7-bar
   variance reaches at most 64% after three years and 83.5% after 2 500 bars; the 28-bar
   variance at most 41% after three years; quantile and distribution forecasts of drawdown and
   of the minimum return at most 26% (§6.2, §6.4).
8. **CONF-01A result 9, measured again** [S]: confirmed in direction with two qualifications.
   With a test that holds its level a volatility state is detected in 89.9% of paths in one
   year at 7 bars, and at 28 bars in 74.0% after two years and 90.6% after three; not at 90
   bars within three years, and not with a binary drawdown target. And that comparison asks
   whether the label differs by state. A forecast that uses the same state against the best
   simple reference is detected in 26.7% of paths after one year and 55.7% after three (§6.3).
9. **Exceedance probabilities** with a threshold fixed on history are a poor comparison
   target: where volatility changes level the event goes out of play and the comparison cannot
   be computed in 4% to 15% of short samples; most of those cells are incomplete (§5.4).
10. **Proposal** [J]: `CONTRACT_PROPOSAL.md`. Primary pair: realised variance, mean forecast,
    QLIKE, against a declared set of score-calibrated references, with the feature class and
    the reference policy as part of the admissibility key.

---

## 1. Targets as definitions

Notation: daily close P(t), log return r(t) = log P(t) − log P(t−1), decision at the close of
bar t, horizon h ∈ {7, 28, 56, 90}, execution lag L (0 in every simulation here; the functions
take it as an argument).

| Target | Formula | Known at the decision | Label known at |
|---|---|---|---|
| Realised variance `rv` | RV(t,h) = Σ r(u)², u = t+L+1 .. t+L+h | r(s), s ≤ t | t+L+h |
| Realised volatility | √(RV/h) per bar | same | same |
| Forward minimum return `min` | MIN(t,h) = min over k = 1..h of log P(t+L+k) − log P(t+L) | same | same |
| Maximum drawdown `mdd` | MDD(t,h) = max over 0 ≤ j ≤ k ≤ h of log P(t+L+j) − log P(t+L+k) | same | same |
| Quantile | Q_α of the label given the information at t; α = 0.90 for `rv` and `mdd`, 0.10 for `min` | | |
| Exceedance | 1{label beyond c}, c a number fixed before the first scored bar | | |

`min` is the engine's `forward_min_return` (test `test_forward_min_is_the_engine_label`).
Code: `lab.risk01a.realised_variance`, `forward_min`, `max_drawdown`.

Properties that matter for inference:

1. **Overlap** [A]. Labels of consecutive decisions share h − 1 of h bars. For a statistic that
   is linear in the label and otherwise independent across bars, the autocovariance of the loss
   difference is γ(k) = γ(0)·(1 − k/h) for k < h, so the long-run variance is h·γ(0): n − h
   overlapping decisions carry the information of (n − h)/h windows. At 365 bars that is 51,
   12, 5.5 and 3.1 windows for h = 7, 28, 56, 90; at 1 065 bars 151, 37, 18 and 11 (T8). Fewer
   than about five windows cannot support a 5% test with any variance estimate (CONF-01A
   result 15 makes the same count for episodes).
2. **Level in volatility** [A]. RV is homogeneous of degree 2 in volatility, MIN and MDD of
   degree 1: label = scale × a standardised label whose law does not depend on the level when
   volatility is constant inside the window. Under constant Gaussian volatility
   RV/E[RV] ~ χ²(h)/h; MIN and MDD per unit of the h-bar standard deviation have the quantiles
   of T8 (MIN median −0.46, −0.57, −0.60, −0.62 and MDD median 0.75, 0.94, 1.00, 1.03 for the
   four horizons). **Every one of these labels therefore has a persistent mean wherever
   volatility has levels.** This is the VAL-01 mechanism (failure 2 of `docs/lab/reviews/VAL-01.md`):
   a slow feature correlates with a slow label level in a finite sample.
3. **Noise of the label as a proxy** [A]. For Gaussian returns the standard deviation of
   log RV around its mean is √ψ′(h/2): 0.57, 0.27, 0.19, 0.15. A 7-bar label is a noisy proxy
   of the variance it measures; a 90-bar label is precise but there are few of them.
4. **Sign of MIN** [A]. MIN is positive when no close inside the window is below entry. For a
   symmetric continuous walk that has probability C(2h, h)/4^h (Sparre Andersen): 0.21, 0.11,
   0.075, 0.059. MDD ≥ max(0, −MIN) always (tested).
5. **Path labels do not add over bars** [A]. RV is a sum over bars; MIN and MDD are not. The
   exact regrouping of §4.3 exists for RV only.
6. **Exceedance labels** [A]. P(label beyond c) is a steep function of the volatility level, so
   in a world with volatility levels the event is close to a regime indicator: its information
   is the number of regimes, not the number of bars. A binary label also discards the size of
   the exceedance; CONF-01A measured the cost (result 14) and §6 measures it again.

## 2. Scores: which loss for which target, and what a lower mean shows

| Target functional | Score | Proper for it | Robust to a noisy proxy | A lower mean score establishes | It does not establish |
|---|---|---|---|---|---|
| Conditional mean of RV | QLIKE: y/f − log(y/f) − 1 | yes | yes [A][Q1] | the forecast is closer to the conditional mean of RV, in ratio terms, on average over the sample | that the gain comes from the feature rather than from a constant rescaling; calibration in each state |
| Conditional mean of log RV | squared error of u against log y | yes | no [A] | the forecast is closer to the conditional mean of **log** RV | anything about the mean of RV: the two differ by a term that depends on the noise of the label |
| Quantile at level α | pinball | yes | not applicable: the label is the target | a better α-quantile on average | calibration (coverage) by state; ranking at another level |
| Event probability | Brier, logarithmic | yes (strictly) | not applicable | a better probability on average; Brier = reliability − resolution + uncertainty | which of calibration and resolution improved; anything where the event did not occur in the sample |
| Predictive distribution | CRPS (here: twice the mean pinball loss over 19 levels) | yes for the grid | not applicable | a better distribution on average, in the units of the label | relative accuracy across volatility levels: the score is in label units, so high-volatility periods dominate the mean |

1. **QLIKE is robust, squared log error is not** [A]. E[QLIKE(y, f)] = E[y]/f + log f −
   E[log y] − 1 depends on the label only through its conditional mean and a constant, so
   ranking two forecasts by a noisy label is ranking them by the true conditional variance
   (the argument of [Q1]; test `test_qlike_is_minimised_at_the_mean_even_with_a_noisy_proxy`).
   E[(log y − u)²] is minimised at u = E[log y], which lies below log E[y] by an amount set
   by the noise of the label: 0.150, 0.036, 0.018, 0.011 for Gaussian returns at the four
   horizons (T8), more with heavy tails. A forecast of the mean scored by squared log error is
   scored for something it does not forecast (test
   `test_squared_log_error_elicits_the_mean_logarithm_not_the_mean`). Consequence used below:
   every reference is offered in a version calibrated to the score.
2. **QLIKE differences are linear in the label** [A]. QLIKE(y, f_B) − QLIKE(y, f_A) =
   y·(1/f_B − 1/f_A) + log(f_B/f_A): the −log y term cancels. This is what makes the regrouping
   of §4.3 exact. It holds for no other score in the table.
3. **QLIKE is asymmetric** [A]. Under-forecasting costs more than over-forecasting by the same
   log amount: QLIKE(y, f·e^{−a}) − QLIKE(y, f·e^{a}) = 2·sinh(a)·y/f − 2a, which has mean
   ≈ a³/3 when E[y/f] = 1 and 2a·(E[y/f] − 1) more when it is not. A noisy forecast has
   E[y/f] > 1 even if it is unbiased for the mean (Jensen), so scaling it up improves its
   QLIKE: the "constant rescaling" of the table.
4. **Scale** [A]. QLIKE and squared log error depend on y/f only, so their losses are
   comparable across volatility levels. Pinball and CRPS are in label units, and Brier and
   logarithmic scores of a level-dependent event concentrate where the event is uncertain.
   For those scores the loss difference is heteroskedastic in the volatility level, and a
   few high-volatility stretches carry most of the mean.
5. **Logarithmic score** [A]. It is infinite for a certain forecast that fails
   (`lab.decision.log_score`). Here probabilities are confined to [0.025, 0.975] by the grid
   rule; that bound is part of the score.

## 3. Reference models

Baselines, not proposals. All are causal (test
`test_every_reference_is_blind_to_later_bars`: truncating the path leaves every earlier
forecast unchanged).

### 3.1 Definitions

| Name | h-bar variance forecast at bar t |
|---|---|
| `uncond` | h × mean of r² over all bars ≤ t |
| `roll28`, `roll90`, `roll365` | h × mean of r² over the last 28, 90, 365 bars |
| `ewma94`, `ewma97` | h × exponentially weighted mean of r², decay 0.94, 0.97 |
| `garch` | GARCH(1,1), Gaussian quasi-likelihood by `arch` 9.0.0, zero mean, refitted every 365 bars on all earlier bars; the h-bar forecast is the closed-form sum of the step forecasts (tested against the recursion) |
| `har` | least squares of the h-bar label on (1, last squared return, 7-bar mean, 28-bar mean), refitted every 365 bars on labels complete at the refit, floored at a tenth of `uncond` |

Distribution references for each target (19 quantiles):

| Name | Quantiles at bar t |
|---|---|
| `emp` | empirical quantiles of all labels complete at the last refresh (every 56 bars) |
| `emp365` | the same over the last 365 complete labels (the empirical conditional quantile of the recent regime) |
| `imp:<v>` | scale implied by variance reference v (the forecast for `rv`, its square root for `mdd` and `min`) × the quantiles of the standardised label under constant Gaussian volatility (χ²(h)/h; a fixed table of 100 000 random walks for `mdd` and `min`) |
| `fhs:<v>` | that scale × the empirical quantiles of past labels divided by their own forecast scale (the empirical conditional quantile given the volatility forecast) |

### 3.2 Score calibration [A]

`c:<v>` is reference v made consistent with the score: for QLIKE, v times the expanding mean of
past label/forecast; for squared log error, log v plus the expanding mean of past log errors;
both over labels complete at t. Without it the comparison has a built-in winner: any candidate
that multiplies the reference by a constant above one (§2.3). `fhs` is the same idea for
quantiles. Tests: `test_mean_calibration_removes_the_ratio_error_that_qlike_penalises`,
`test_log_calibration_removes_the_level_error_causally`.

### 3.3 "The best simple reference"

Per world, target/score and horizon, the reference with the lowest mean score on tuning paths
(suite `refs`), frozen in `choice.json`. §5.4 gives the reporting-run means. In a real study
the world is unknown; the proposal (`CONTRACT_PROPOSAL.md` §3.3) therefore fixes the set and a
selection rule on history, or requires the candidate to beat every member.

## 4. Inference on a score difference

d(t) = loss of the reference − loss of the candidate. H0: E[d] ≤ 0, one-sided; "upper" is the
tail that would claim a better candidate.

### 4.1 Tests measured

| Name | Statistic | Critical value |
|---|---|---|
| `hln` | mean / √(V/P), V a truncated sum of h − 1 autocovariances, with the small-sample factor of [Q3] | Student t(P − 1) |
| `nw1`, `nw3` | Bartlett long-run variance, bandwidth ⌈m·h⌉ + 1, m = 1, 3 | normal |
| `fb02`, `fb05`, `fb10` | Bartlett long-run variance, bandwidth max(⌈b·P⌉, 2h) ≤ P, b = 0.2, 0.5, 1 | fixed-b [Q4], cubic in the realised bandwidth share |
| `bm12h1`, `bm12`, `bm8`, `bm4` | t statistic of k = min(K, P // L) batch means, L = max(m·h, P // K) | Student t(k − 1) [Q5] |
| `sub` | t statistic of every h-th decision (non-overlapping windows) | Student t |
| `pb_iid`, `pb_fb*`, `pb_bm*` | the regrouped series of §4.3 with sum/√(sum of squares), fixed-b, batch means | normal, fixed-b, Student |

A test refuses when it has fewer than four batches or windows, or when the loss difference is
constant. The fixed-b critical values were checked by simulation (test
`test_fixed_b_critical_values_agree_with_simulation`; on 20 000 Gaussian series of length
1 000 the 95% points were 1.84, 2.06, 2.29, 2.75, 3.76 against 1.87, 2.09, 2.32, 2.77, 3.80
from the cubic for b = 0.1, 0.2, 0.3, 0.5, 1 [T]).

### 4.2 Two null designs [A]

- **Exact null (`sym`).** The two forecasts are reference·exp(+c·z) and reference·exp(−c·z)
  with z a feature independent of prices and symmetric about zero. Replacing z by −z swaps the
  two and leaves the joint law unchanged, so their expected scores are equal for every score,
  reference and world; the statistic is symmetric about zero, and both tails are null tails
  (test `test_the_symmetric_pair_is_an_exact_null_by_the_sign_of_the_feature`). For QLIKE,
  d = 2·sinh(c·z)·(y/f) − 2·c·z ≈ 2·c·z·(y/f − 1): the feature times the score residual of the
  reference. c = 0.05 keeps the cubic term of §2.3 negligible.
- **Nested (`nest`).** Candidate = reference·exp(g·(z − m)), g and m estimated on history and
  frozen, as a preregistered candidate would be. Under the null, to second order
  E[d] = E[g·(z − m)·(y/f − 1)] − ½·E[g²·(z − m)²·y/f] ≤ 0 when the reference is calibrated and
  z is independent of prices: the candidate pays for its noise. The upper tail is a false
  positive; the lower tail is a correct finding, and the mean statistic is negative by
  construction. This is why criterion (a) has two readings here (`PROTOCOL.md` §4).

### 4.3 The per-bar regrouping of QLIKE [A]

With w(t) = 1/f_B(t) − 1/f_A(t) and g(t) = log(f_B(t)/f_A(t)), d(t) = RV(t,h)·w(t) + g(t), and
Σ_t d(t) = Σ_u D(u) with D(u) = r(u)²·Σ w(t) + Σ g(t)/h, the inner sums over the decisions
whose window contains bar u. Given the past, D(u) is random only through the single squared
return r(u)², so the overlap of the labels is gone from the noise (test
`test_qlike_differences_regroup_exactly_over_realisation_bars`). What remains correlated is the
predetermined part E[D(u) | past], an h-bar moving sum; `pb_iid` ignores it and is valid only
if the two forecasts are equally good given the past at every bar, which the symmetric pair
is not when the feature is persistent.

### 4.4 Why a slow feature fools any such test [A]

For the exact null, E[d(t) | feature path] ≈ 2·c·z(t)·μ(t), μ(t) = E[y(t)/f(t)] − 1 the
relative misfit of the reference at t. Over the ensemble this is zero. In one sample it is
not: if z has a level in the sample (a trend, a near unit root) and μ has a level in the
sample (a non-adaptive reference after a break, a mean-reverting one during a decline, an
uncalibrated noisy one always), one side of the pair is truly better **in that sample**, and a
test of the mean is right to say so. No variance estimate can repair this, because the null
"the feature is independent of prices" and the alternative "the feature is time" give the same
sample. The remedies are in the design: an adaptive, calibrated reference (μ without a level)
and a stationary or causally standardised feature (z without a level). §5 measures both.

## 5. Simulated results on null worlds [S]

Design: six volatility worlds (`const`, `garch_t`, `regime`, `breaks`, `leverage`, `decline`),
2 100 paths each; five price-independent features; three modes; 14 target/score pairs; four
horizons; five sample sizes; five tests and three per-bar tests: 1 460 combinations, 78 null
cells each. Everything in this section is rendered by the frozen `lab/risk01a_tables.py` from
`report.json` (one session, 5 200 s, no restart).

### 5.1 The VAL-01 mechanism, stated first (criterion b)

Cells: worlds whose volatility has levels (`regime`, `breaks`, `decline`) × features that are
persistent (`x_ar999`) or trending (`x_trend`) and independent of the price, with the
symmetric pair, which is an exact null. Largest one-sided rejection rate at a nominal 5% over
those cells, the four horizons and the five sample sizes (tables T1a, T1b):

| Test | Non-adaptive reference: worst target/score | least affected target/score | Best simple reference: worst target/score | least affected target/score |
|---|---|---|---|---|
| `hln` | 50.4% [48.2, 52.5] (1058/2100) | 39.3% [37.2, 41.4] | 30.2% [28.3, 32.2] (634/2100) | 14.4% [12.9, 16.0] |
| `sub` | 50.4% [48.2, 52.5] (1058/2100) | 38.0% [35.9, 40.1] | 30.8% [28.8, 32.8] (646/2100) | 9.1% [8.0, 10.5] |
| `nw3` | 50.4% [48.2, 52.5] (1058/2100) | 38.1% [36.1, 40.2] | 37.0% [34.9, 39.1] (772/2088) | 27.0% [25.1, 28.9] |
| `fb05` | 29.2% [27.3, 31.2] (614/2100) | 15.9% [14.4, 17.5] | 23.5% [21.7, 25.4] (490/2086) | 11.7% [10.4, 13.1] |
| `bm4` | 24.9% [23.1, 26.8] (523/2100) | 14.0% [12.6, 15.6] | 13.8% [12.4, 15.3] (288/2089) | 7.2% [6.2, 8.4] (152/2100) |
| `pb_iid` (QLIKE only) | 49.2% [47.1, 51.3] (1033/2100) | — | 39.4% [37.4, 41.5] (828/2100) | — |
| `pb_fb02` (QLIKE only) | 23.7% [21.9, 25.5] (497/2100) | — | 17.0% [15.4, 18.6] (356/2100) | — |
| `pb_bm4` (QLIKE only) | 18.5% [16.9, 20.2] (389/2100) | — | 12.7% [11.3, 14.2] (266/2100) | — |

By target, with the test that does best (`bm4`), the worst cell of each target/score (range
over the scores of the target; each with its count and interval in T1):

| Target | Non-adaptive reference | Best simple reference |
|---|---|---|
| Realised variance (6 scores) | 16.0% – 24.9% | 10.1% – 13.8% |
| Maximum drawdown (4 scores) | 14.8% – 18.8% | 8.7% – 12.0% |
| Forward minimum return (4 scores) | 14.0% – 16.4% | 7.2% – 9.8% |

**Result.** The mechanism is present for every target, every score and every test. Against a
reference that does not adapt to the volatility level, a slow feature is "found" to improve
the forecast in up to half of the null paths. Against the best simple reference and with the
best test the largest rate is still 7.2% to 13.8%, and no target/score has a worst cell whose
Wilson upper bound is at or below 7.5%. The worst cells are almost always the slow decline of
volatility with the near-unit-root feature. The forward minimum return is not worse than the
other targets here; the failure belongs to the comparison (a label level, a feature level),
not to that label.

This is not a reproduction of VAL-01's 93% cell, which was measured on the engine's timing
statistic with an exposure-matched baseline; that statistic was not rerun. What is measured is
the same mechanism in the comparison that the risk track would use.

### 5.2 Criterion (a): every combination

Counts of combinations by reading (`decisions.json`; every combination with its worst cell
and bound is in `combinations.csv`; maps in T2):

| Reading | Features | Valid | Failed | Incomplete |
|---|---|---|---|---|
| `strict` — both tails and the mean in every cell (the criterion as written) | all five | **0** | 1 404 | 56 |
| `upper` — nested cells judged on the upper tail only | all five | **33** | 1 363 | 64 |
| `strict` | stationary or standardised (`d1`) | 0 | 1 398 | 62 |
| `upper` | `d1` | **324** | 869 | 267 |
| `stress` — non-adaptive reference | raw features | 0 | 1 413 | 47 |
| `stress` | `x_ar98` only | 388 | 1 013 | 59 |

**Criterion (a) as written is not met by any combination.** Under `strict` every combination
fails, because in the nested cells the candidate is truly worse than the reference and the
lower tail and the mean say so (§4.2). No combination is reported as valid without
qualification.

Under the reading `upper` over every feature, 33 combinations pass, in 21 of the 280
target/score × horizon × sample-size cells:

| Target/score | Test | Horizon: sample sizes |
|---|---|---|
| `mdd/crps` | `bm4`, `fb05` | 7: all five |
| `mdd/crps` | `sub` | 90: 365, 700 |
| `min/crps` | `bm4` | 7: all five; 28: 700 |
| `min/crps` | `fb05` | 7: 700, 1 065, 1 500, 2 500 |
| `mdd/pinball` | `fb05` | 7: 1 500, 2 500; 28: 2 500 |
| `mdd/pinball` | `bm4` | 28: 2 500 |
| `rv/pinball` | `bm4` | 28: 1 065, 1 500; 56: 1 500 |
| `rv/pinball` | `fb05` | 28: 1 065, 1 500, 2 500 |
| `min/log` | `bm4` | 7: 1 065 |

No combination with squared log error, QLIKE or the Brier score passes over every feature,
one with the logarithmic score, and none with a variance target except four quantile cells. With 90 tail checks and 30 means per combination, isolated passes and isolated failures in
this list are within what chance produces (§5.6); the pattern (the CRPS of the two path
targets at 7 bars) is not.

Restricted to stationary or causally standardised features (`d1`: `x_ar98`, and the 90-bar
trailing z-score of the near-unit-root and of the trending feature), 324 combinations pass, in
150 of the 280 cells: every horizon and nearly every sample size for `mdd/crps`, `min/crps`,
`rv/crps`, `rv/mse_log`, `rv/qlike`, `rv/pinball`, `mdd/pinball`, `min/pinball` (map in T2a;
the gaps are mostly the shortest samples). That is a smaller domain, outside
which use is refused; it is not the criterion as written.

By test, reading `upper`:

| Test | All features: valid / failed / incomplete | `d1`: valid / failed / incomplete |
|---|---|---|
| `hln` | 0 / 269 / 11 | 11 / 253 / 16 |
| `sub` | 2 / 278 / 0 | 53 / 190 / 37 |
| `nw3` | 0 / 280 / 0 | 0 / 280 / 0 |
| `fb05` | 15 / 261 / 4 | 105 / 96 / 79 |
| `bm4` | 16 / 218 / 46 | 128 / 20 / 132 |
| `pb_iid` | 0 / 20 / 0 | 0 / 20 / 0 |
| `pb_fb02` | 0 / 20 / 0 | 11 / 9 / 0 |
| `pb_bm4` | 0 / 17 / 3 | 16 / 1 / 3 |

1. **A Bartlett long-run variance with normal critical values (`nw3`) is not valid in any
   cell**, in either domain, and neither is the martingale-difference statistic on the
   regrouped series (`pb_iid`). The textbook Diebold–Mariano test with the
   Harvey–Leybourne–Newbold correction passes in 11 of 280 cells of the smaller domain.
2. Four batch means and the fixed-b test are the two that hold up. In the smaller domain `bm4`
   fails in 20 cells and passes in 128; its 132 incomplete cells are 42 design refusals (fewer
   than four batches of length 2h: 365 bars at h = 56, and 365 and 700 bars at h = 90) and 90
   further event-score cells (§5.4).
3. The per-bar regrouping with fixed-b or batch means passes in 11 and 16 of the 20 QLIKE
   cells of the smaller domain and in none over every feature.

### 5.3 What separates passing from failing [S][A]

Failures by cause, reading `upper`, counted from the columns `worst_sym`, `worst_nest_upper`
and `max_abs_mean_sym` of `combinations.csv` (a combination can fail for several):

| Test | Domain | Exact-null rate | Nested upper rate | Mean only |
|---|---|---|---|---|
| `fb05` | all features | 213 | 257 | 0 |
| `bm4` | all features | 167 | 209 | 2 |
| `fb05` | `d1` | 78 | 51 | 10 |
| `bm4` | `d1` | 8 | 4 | 10 |

Over every feature the raw near-unit-root and trending features fail both the exact-null
cells and the nested cells, as §4.4 predicts; removing them removes most failures of `bm4`.
The trailing z-score is a sufficient repair for the feature in these worlds; the choice of an
adaptive, calibrated reference is necessary but not sufficient (T1b against T1a).

### 5.4 Exceedance probabilities: mostly incomplete [S]

For the Brier and logarithmic scores one combination passes over every feature, and in the
smaller domain fifteen do, in six cells (`min/brier` and `min/log` at 7 bars with 1 065 and
2 500 bars, and at 28 bars with 2 500); none for an event of the variance or of the drawdown.
Most other event cells are incomplete: in the `breaks` and `regime` worlds the event goes out
of play for whole samples (after a change of the volatility level both forecasts sit at a
bound of the grid rule, 0.025 or 0.975), the loss difference is constant, and the statistic
is refused: 4% to 15% of paths at the shortest sample. A check on 40 development paths of
`breaks` (90 bars, 365 bars) found four such paths, the event occurring in none or in all of
the 275 decisions [T]. With 2 100 paths per world the 2 000 computed simulations the criterion needs
are not reached (for example `rv/brier` with `fb05`: at least 1 781 computed in `breaks` and
1 877 in `regime`). A level-dependent event with a threshold fixed on history is a poor
comparison target; more simulations would complete the cells but not change that. Completing
them needs a new protocol and fresh seeds.

### 5.5 Reference models on the same worlds (criterion d)

Mean QLIKE of the 7-, 28-, 56- and 90-bar variance forecast at 2 500 bars: the frozen best
reference, and the non-adaptive unconditional one (T3 has every world, target/score and
horizon):

| World | Frozen best reference | Its mean QLIKE | Unconditional |
|---|---|---|---|
| `const` | `uncond` | 0.150, 0.0366, 0.0185, 0.0117 | the same |
| `garch_t` | `garch` | 0.370, 0.258, 0.254, 0.254 | 0.593, 0.414, 0.357, 0.319 |
| `leverage` | `garch` | 0.391, 0.286, 0.289, 0.292 | 0.646, 0.462, 0.403, 0.364 |
| `regime` | `c:ewma94` at 7 bars, then `garch` | 0.441, 0.318, 0.329, 0.352 | 0.796, 0.587, 0.524, 0.482 |
| `breaks` | `c:ewma97` | 0.344, 0.169, 0.152, 0.164 | 1.098, 0.925, 0.911, 0.926 |
| `decline` | `c:garch` | 0.388, 0.289, 0.298, 0.311 | 0.848, 0.663, 0.600, 0.557 |

1. In the constant world the simulated score equals the floor of a perfect forecast,
   −E log(χ²(h)/h) = 0.150, 0.036, 0.018, 0.011 [A]: the label noise alone.
2. No single simple reference is best everywhere: GARCH where volatility mean-reverts, a slow
   exponentially weighted mean after breaks, the unconditional mean when nothing moves. For
   distributions, the filtered-empirical quantile on an adaptive variance forecast is the
   frozen choice in 305 of 528 entries, the Gaussian-implied one in 210, the plain empirical
   quantile in 13; the rolling 365-bar empirical quantile in none.
3. The frozen reference (chosen on tuning seeds) is also the best on the reporting paths in
   535 of 616 world × target/score × horizon entries; the others are near ties (for example
   `regime`, 28 bars: 0.3184 frozen against 0.3151).
4. GARCH fits that fell back to the previous parameters: 289 of about 123 000 (181 in
   `breaks`, 86 in `const`).

### 5.6 How much failure chance alone produces [A]

For a test of exactly 5% in every cell, a rate over 2 100 simulations exceeds the bound (134
rejections or more) with probability 0.003, and the mean of a statistic with standard
deviation √3 (Student t with three degrees of freedom; the fixed-b statistic is similar)
leaves ±0.1 with probability 0.008. Treating the checks as independent, over the 60 binding
cells of a combination (90 tail checks, 30 means) that is a chance of about 0.40 of failing by
chance; over the 36 cells of the smaller domain, about 0.26. The criterion is applied as written; this note
only says that single failures at the margin are not evidence of a defect, and single passes
are not evidence of validity. The coordinator's re-measurement on other seeds will move the
marginal cells.

## 6. Power and duration [S]

The candidate is the frozen nested one of §4.2 on the informative feature, against the best
simple reference of its world; detection is rejection in the upper tail. Only tests valid at
that horizon and sample size are used (reading `upper`; † = valid for stationary features
only). 1 000 paths per cell. Every test, valid or not, is in `power.csv` with counts,
intervals and status; T4 has every target/score. Rates are detections out of 1 000 computed
paths; the tables below repeat the two-sided 95% Wilson interval for the headline entries and
abbreviate the others, each of which is in T4 with its count and interval.

### 6.1 Size of the improvements

At 2 500 bars, ratios of means over paths (T4):

| World | h | QLIKE ratio | R² gain of log variance | Pinball gain: variance / drawdown / minimum |
|---|---|---|---|---|
| State seen exactly (`volstate:acc1`) | 7 | 0.910 | +0.093 | +5.6% / +2.8% / +2.0% |
| | 28 | 0.861 | +0.135 | +4.3% / +2.7% / +1.9% |
| | 56 | 0.908 | +0.086 | +4.0% / +1.6% / +1.0% |
| | 90 | 0.954 | +0.045 | +1.4% / +0.5% / +0.4% |
| State 75% accurate (`volstate:acc0.75`) | 7 | 0.975 | +0.024 | +1.2% / +0.7% / +0.5% |
| | 28 | 0.971 | +0.029 | +1.1% / +0.7% / +0.4% |
| Leading feature, κ = 0.8 (`signal:k0.8`) | 7 | 0.894 | +0.079 | −3.4% / +2.4% / +1.9% |
| | 28 | 0.966 | +0.031 | +4.3% / +3.1% / +0.6% |
| Leading feature, κ = 0.4 (`signal:k0.4`) | 7 | 0.948 | +0.043 | +1.9% / +1.6% / +1.2% |
| | 28 | 0.979 | +0.018 | +0.6% / +0.9% / +0.6% |
| Leading feature, κ = 0.2 (`signal:k0.2`) | 7 | 0.989 | +0.010 | +0.6% / +0.3% / +0.3% |
| | 28 | 1.004 | −0.004 | −0.4% / −0.0% / +0.0% |

Two things to read from the table and from T4. A true signal of modest strength yields a
frozen candidate that is **worse** than the reference at long horizons (QLIKE ratio above one
for κ = 0.2 from 28 bars on, for κ = 0.4 at 90 bars and for κ = 0.8 at 56 bars): the estimated
coefficient costs more than the information is worth. And the best simple reference already
contains most of what a volatility state says: an exactly observed state with a volatility
ratio of 1.5 improves QLIKE by 5% to 14%.

### 6.2 Detection by horizon and sample size

Variance, state seen exactly (QLIKE ratio 0.91 / 0.86 / 0.91 / 0.95 at the four horizons):

| Target/score | h | 365 | 700 | 1 065 | 1 500 | 2 500 |
|---|---|---|---|---|---|---|
| `rv/mse_log` | 7 | no valid test | 51.2% [48.1, 54.3] † | 64.1% [61.1, 67.0] † | 72.7% [69.9, 75.4] † | 83.5% [81.1, 85.7] † |
| `rv/qlike` | 7 | 26.7% [24.1, 29.5] † | 45.5% [42.4, 48.6] † | 55.7% [52.6, 58.8] † | 62.2% [59.2, 65.2] † | 73.9% [71.1, 76.5] † |
| `rv/mse_log` | 28 | 20.2% [17.8, 22.8] † | 33.7% [30.8, 36.7] † | 40.8% [37.8, 43.9] † | no valid test | 64.3% [61.3, 67.2] † |
| `rv/qlike` | 28 | no valid test | 31.4% [28.6, 34.3] † | 39.2% [36.2, 42.3] † | 50.5% [47.4, 53.6] † | 62.4% [59.4, 65.3] † |
| `rv/mse_log` | 56 | 12.2% † | 18.4% † | 24.5% † | 26.2% † | 39.1% † |
| `rv/mse_log` | 90 | 8.0% [6.5, 9.8] † | 10.2% [8.5, 12.2] † | 13.0% [11.1, 15.2] † | 19.1% [16.8, 21.7] † | 23.0% [20.5, 25.7] † |

Drawdown and minimum return, same world:

| Target/score | h | 365 | 700 | 1 065 | 1 500 | 2 500 |
|---|---|---|---|---|---|---|
| `mdd/crps` | 7 | 18.6% [16.3, 21.1] | 21.0% [18.6, 23.6] | 26.0% [23.4, 28.8] | 32.2% [29.4, 35.2] | 41.2% [38.2, 44.3] |
| `min/pinball` | 7 | 14.5% [12.5, 16.8] † | 17.0% [14.8, 19.5] † | 20.5% [18.1, 23.1] † | 23.2% [20.7, 25.9] † | 37.9% [34.9, 40.9] † |
| `mdd/pinball` | 28 | 9.0% [7.4, 10.9] † | 13.2% [11.2, 15.4] † | 12.8% [10.9, 15.0] † | 17.0% [14.8, 19.5] † | 17.1% [14.9, 19.6] |
| `mdd/crps` | 90 | 6.1% | 6.4% | 8.7% † | 8.2% † | 10.2% † |

Other worlds, 7-bar variance (the only place where detection exceeds one half within three
years):

| World | Target/score | 700 | 1 065 | 2 500 |
|---|---|---|---|---|
| `signal:k0.8` (QLIKE ratio 0.894) | `rv/qlike` | 47.2% [44.1, 50.3] † | 59.6% [56.5, 62.6] † | 83.2% [80.8, 85.4] † |
| `signal:k0.8` | `rv/mse_log` | 49.7% [46.6, 52.8] † | 58.4% [55.3, 61.4] † | 81.6% [79.1, 83.9] † |
| `signal:k0.4` (0.948) | `rv/qlike` | 26.0% † | 34.3% † | 54.8% † |
| `volstate:acc0.75` (0.975) | `rv/qlike` | 36.5% † | 45.7% † | 68.2% † |
| `volstate:acc0.75` | `rv/mse_log` | 40.5% † | 52.2% † | 74.0% † |

Power is not a function of the QLIKE ratio alone: the 75%-accurate state (ratio 0.975) is
detected more often than the leading feature with ratio 0.948, because the loss difference is
less heavy-tailed in the two-state world.

### 6.3 CONF-01A result 9, measured again

CONF-01A result 9: "a volatility state is detectable within one to two years at horizons up to
28 bars with a continuous target; not at 90 bars, and not with a binary drawdown target."
Its comparison was implemented again here (own code, this task's streams and seeds, Welch test
with Satterthwaite degrees of freedom, 2 000 paths; T6). Volatility ratio 1.5, state exact:

| Statistic | h | 365 | 700 | 1 065 | 1 500 | 2 500 |
|---|---|---|---|---|---|---|
| Log realised variance | 7 | 89.9% (1775/1975) | 99.2% (1983/1999) | 100% (2000/2000) | 100% | 100% |
| | 28 | 45.7% (803/1756) | 74.0% (1473/1990) | 90.6% (1812/2000) | 97.4% (1948/2000) | 100.0% (1999/2000) |
| | 56 | refused | 35.2% (651/1851) | 49.9% (992/1987) | 65.4% (1308/2000) | 86.0% (1721/2000) |
| | 90 | refused | refused | refused | 31.0% (616/1985) | 51.5% (1031/2000) |
| Decline of one standard deviation (binary) | 7 | 22.9% (429/1871) | 40.6% (807/1988) | 55.6% (1112/2000) | 69.7% (1393/2000) | 87.7% (1754/2000) |
| | 28 | 3.2% (37/1166) | 8.0% (144/1793) | 15.3% (298/1953) | 21.5% (428/1989) | 31.4% (629/2000) |

Null (ratio 1): 4.2% to 5.7% for the log variance in every computed cell; 1.3% to 5.5% for the
binary event (conservative at short samples). Rates are over the paths in which the statistic
could be computed (at least three windows in each state; the denominators are in the table);
intervals are in T6.

Comparison with CONF-01A's table B12 (365 and 730 days there, 365 and 700 bars here): 7 bars,
89% and 100% there, 89.9% and 99.2% here; 28 bars, 47% and 80% there, 45.7% and 74.0% here;
75%-accurate state at 7 bars, 38% and 66% there, 38.5% and 64.6% here; binary target at 28
bars, 11% and 16% there, 3.2% and 8.0% here.

**Result 9 is confirmed in direction, with two qualifications.**

1. At 28 bars the comparison reaches 74.0% [72.0, 75.9] in two years and 90.6% in three with a
   test that holds its level. CONF-01A used a normal critical value on as few as 13 windows
   and reported null rejection of 4–8%; part of its 80% at 28 bars and of its 11–16% for the
   binary target is that excess. "Within one to two years up to 28 bars" should read "within
   one year at 7 bars and about three years at 28".
2. Result 9 answers "does the label differ by state". The risk track asks "does a forecast
   that uses the state beat the best simple reference". In the same world, with the same
   exactly observed state, that comparison reaches 26.7% in one year and 55.7% in three at 7
   bars (§6.2), against 89.9% and 100%: the reference already knows most of the state from
   past returns. The two questions differ by years of data.

### 6.4 What is confirmable prospectively within one, two and three years

By the convention of the protocol (lower Wilson bound of the best valid detection rate at
least 0.80: confirmable; upper bound below 0.50: not confirmable), over the five alternative
cells, 14 target/score pairs and four horizons (280 entries per sample size; T5):

| | One year (365) | Two years (700) | Three years (1 065) |
|---|---|---|---|
| Confirmable | 0 | 0 | 0 |
| Marginal | 0 | 3 | 6 |
| Not confirmable | 105 | 147 | 154 |
| No valid test | 175 | 130 | 120 |

- **Within one year: nothing.** The best valid detection rate at 365 bars is 26.7% [24.1, 29.5]
  (267/1000; 7-bar variance, QLIKE, state seen exactly).
- **Within two years: nothing; marginal** for the 7-bar variance with the two strongest
  effects (QLIKE ratio 0.89 to 0.91): 47% to 51%.
- **Within three years: nothing; marginal** for the 7-bar variance (52% to 64%) in three of
  the five worlds.
- **Confirmable only beyond the grid of one to three years:** at 2 500 bars the 7-bar variance
  reaches 83.5% [81.1, 85.7] (state seen exactly, squared log error) and 83.2% [80.8, 85.4]
  (strong leading feature, QLIKE).
- **Not confirmable within three years at any effect size measured here:** variance at 28
  bars (at most 40.8% [37.8, 43.9]), at 56 bars (at most 24.5% [21.9, 27.3]) and at 90 bars
  (at most 16.0% [13.9, 18.4]); quantile and distribution forecasts of drawdown and of the
  minimum return at every horizon (at most 26.0% [23.4, 28.8] at 7 bars and 16.5% [14.3, 18.9]
  at 28 and beyond; 41.2% [38.2, 44.3] even at 2 500 bars); exceedance probabilities (a valid
  test in 6 of 120 cells, all for the minimum return, with at most 29.5% [26.8, 32.4] at three
  years).

All of this is for a comparison against the best simple reference, for stationary or
standardised features, on these synthetic worlds, with the improvement sizes of §6.1.

## 7. Judgment [J]

1. **Claim ceiling of PLAN-01 §4.10.** "Risk state: prospectively confirmable within months"
   does not hold for the comparison the track is meant to make. On these worlds a forecast
   improvement of 9% to 14% in QLIKE over the best simple reference, from a perfectly observed
   state, is not confirmable within three years at any horizon, and reaches 80% power only at
   7 bars and only between 1 500 and 2 500 bars (four to seven years). DEC-01 §7.5 found the same for quantile forecasts with an
   unadmitted test; this is the measurement with tests whose level was checked. A ceiling in
   line with the numbers: association of a state with later variance, one year at 7 bars and
   three years at 28; improvement over a reference model, years at 7 bars and not within the
   planning horizon at 28 bars and more.
2. **Which target and score to make primary.** Realised variance with QLIKE on a mean
   forecast: the only pair with a robust score (§2.1), a scale-free loss (§2.4) and an exact
   per-bar regrouping (§4.3), and with squared log error the pair with the most power.
   Drawdown and minimum-return forecasts are worth reporting as quantiles or a distribution;
   as confirmatory targets they have roughly a third to a half of the power of the variance
   target (§6.2), because the label is the same volatility information passed through a noisier
   functional. Exceedance probabilities with a threshold fixed on history should not be a
   primary target (§5.4).
3. **Which test.** None is valid by the criterion as written. If the coordinator accepts the
   upper-tail reading and the restriction to stationary or standardised features, batch means
   with four batches and the fixed-b test are the candidates, with per-bar regrouping for
   QLIKE; the Bartlett test with normal critical values, the plain Diebold–Mariano test and
   the martingale-difference statistic should be refused for this use. Four batches is a
   small number: the test is valid because it gives up power, and at 90 bars it needs at
   least 810 bars (in this grid it is refused at 365 and 700).
4. **What must be part of the design, not of the test.** A reference that adapts to the level
   of volatility and is calibrated to the score; a feature that is stationary or causally
   standardised; a refusal otherwise. No variance estimate repairs a comparison in which the
   feature and the misfit of the reference both have a level in the sample (§4.4).
5. **The nested candidate.** A frozen coefficient estimated on 1 000 bars makes a weak true
   signal a worse forecast (§6.1). A preregistration should state the minimum useful effect on
   the scale of the score and check, on worlds of that effect size, that the frozen candidate
   is actually better before a prospective test is opened.
6. **Daily data.** At 7 bars the label noise (standard deviation of log RV 0.57) is larger
   than any improvement measured. Intraday realised variance would shrink it; this task used
   daily bars only and measured nothing about that.

## 8. Quotations from the literature

None of these sources was opened during this task (no network access for literature was
used). Every item is quoted from memory and marked **not checked** unless a numerical check
is named; where a formula was implemented, the implementation is tested against a direct
computation or a simulation, which checks the formula and not the attribution.

| Ref | Source as recalled | Used for | Status |
|---|---|---|---|
| Q1 | Patton (2011), "Volatility forecast comparison using imperfect volatility proxies", *Journal of Econometrics* 160 | QLIKE and squared error rank forecasts correctly with a noisy unbiased proxy; squared log error does not | not checked; the property is derived in §2.1 and tested |
| Q2 | Diebold and Mariano (1995), "Comparing predictive accuracy", *JBES* 13 | the mean loss-difference test | not checked |
| Q3 | Harvey, Leybourne and Newbold (1997), "Testing the equality of prediction mean squared errors", *International Journal of Forecasting* 13 | factor √((P + 1 − 2h + h(h − 1)/P)/P) and Student critical value | not checked; implemented as recalled |
| Q4 | Kiefer and Vogelsang (2005), "A new asymptotic theory for heteroskedasticity-autocorrelation robust tests", *Econometric Theory* 21 | fixed-b critical value 1.6449 + 2.1859b + 0.3142b² − 0.3427b³ (Bartlett, 95%) | coefficients not checked against the paper; the values agree with a simulation here to within 0.04 (§4.1) |
| Q5 | Ibragimov and Müller (2010), "t-statistic based correlation and heterogeneity robust inference", *JBES* 28 | Student t on a few batch means under unequal variances | not checked. As recalled the guarantee covers two-sided levels up to 8.3%; a one-sided 5% test is a two-sided 10% test and is outside it except for small numbers of batches. The sizes here are measured, not inherited |
| Q6 | Giacomini and White (2006), "Tests of conditional predictive ability", *Econometrica* 74 | with frozen (or rolling-window) estimates the test compares forecasting methods as they are, and the normal theory applies to nested models | not checked |
| Q7 | Clark and West (2007), "Approximately normal tests for equal predictive accuracy in nested models", *Journal of Econometrics* 138 | an adjusted statistic for the population null of nested models | not checked; not implemented (§9) |
| Q8 | Corsi (2009), "A simple approximate long-memory model of realized volatility", *Journal of Financial Econometrics* 7 | the heterogeneous autoregression; here on daily squared returns, not on intraday realised variance | not checked |
| Q9 | Bollerslev (1986), *Journal of Econometrics* 31; RiskMetrics technical document (1996) | GARCH(1,1); decay 0.94 for daily data | not checked |
| Q10 | Gneiting and Raftery (2007), "Strictly proper scoring rules, prediction, and estimation", *JASA* 102 | propriety of Brier, logarithmic, pinball; CRPS as the integral of the pinball loss | not checked; the quadrature is tested against `lab.decision.crps_sample` |
| Q11 | Hodrick (1992), "Dividend yields and expected stock returns", *Review of Financial Studies* 5 | moving the overlap from the outcome to the predetermined side | not checked; §4.3 derives the identity used |
| Q12 | Sparre Andersen (1953) | P(a symmetric continuous walk stays positive for h steps) = C(2h, h)/4^h | not checked |
| Q13 | Granger and Newbold (1974), "Spurious regressions in econometrics", *Journal of Econometrics* 2 | a slow series "explains" another slow series | not checked |
| Q14 | Barone-Adesi, Giannopoulos and Vosper (1999), filtered historical simulation | the `fhs` references | not checked |

From the repository (read, quoted with file): VAL-01 failures 2 and 10
(`docs/lab/reviews/VAL-01.md`); CONF-01A results 9, 14 and table B12
(`docs/lab/results/conf01a/REPORT.md` §7.5, `docs/lab/handoffs/CONF-01A.md` §5); DEC-01 §7.5
(`docs/lab/DECISION_EVALUATION.md`).

## 9. Limits, and what was not done

1. **Synthetic worlds with one parameter set each.** Volatility 3% a day, six null processes,
   two alternatives. Nothing here is a statement about a market, and no cell is evidence that
   a method is valid outside these worlds. The coordinator's re-measurement (namespace 130)
   decides; this run is not acceptance.
2. **Sample sizes share paths.** A sample of n bars is the first n prospective bars of the
   same path, so cells of different n are dependent; each is a valid marginal estimate.
3. **One tilt, one history length, one execution lag.** The exact-null pair uses a tilt of
   0.05; history is 1 000 bars; forecasts are issued at the close with lag 0; daily bars only.
4. **One nested candidate.** A frozen slope on the best reference. A candidate built another
   way has another effect size and another power. The nested population null with the
   Clark–West adjustment [Q7] was not implemented.
5. **Not measured:** conditional predictive ability [Q6] with instruments; calibration tests
   (coverage, reliability); families of comparisons and their error control; sequential looks
   (out of scope); intraday realised variance; decision steps above one.
6. **The feature class is declared, not detected.** The smaller domain is defined by how the
   features were built. A causal screen that tells a standardised from a raw persistent
   feature was not built or measured.
7. **Event cells are incomplete** (§5.4), and four batch means are refused at long horizons
   and short samples (§5.2). Completing them needs a new protocol and fresh seeds.
8. **Two readings of criterion (a).** The strict one is the criterion as written; the
   upper-tail one is this task's suggestion for nested cells and is an open question for the
   coordinator (handoff §9). Nothing is called valid on the strength of the second.
9. **Tuning chose among tests on 600 paths per world**; the chosen `fb05` and `bm4` led their
   families by 0.03 and 0.11 in the share of passing entries (T7). The rejected tests (`nw1`,
   `fb02`, `fb10`, `bm12h1`, `bm12`, `bm8`, and per bar `fb05`, `fb10`, `bm12`, `bm8`) are kept
   in `tuning.json` with their counts and were not run on reporting seeds.
10. **Post hoc.** No code, constant, cell or rule was changed after the protocol commit, and
    the reporting run was made once in one session. Three statements in this report were
    computed after the results were seen and bind nothing: the breakdown of failures by cause
    (§5.3), the development-seed check of constant event differences (§5.4), and the
    chance-failure approximation (§5.6).

## 10. Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| (a) Every combination reported as valid holds its level in every null world (Wilson upper ≤ 7.5% on ≥ 2 000 simulations, mean within ±0.1); every other reported as failed or incomplete | **Not met as written.** Strict reading: 0 of 1 460 valid, 1 404 failed, 56 incomplete. No combination is reported as valid without qualification. Upper-tail reading: 33 valid, 1 363 failed, 64 incomplete. Smaller domain, upper-tail reading: 324 valid, 869 failed, 267 incomplete. None is omitted | `decisions.json`, `combinations.csv`, T2 |
| (b) The VAL-01 mechanism is among the null cells for every target and is stated first | Met. Result: the mechanism is present for every target and test | T1 (first table), §0 item 1, §5.1 |
| (c) Power tables reproduced by one command; every entry has its count and interval | Met | `python -m lab.risk01a_tables --render docs/lab/results/risk01a`; `power.csv` (7 300 entries), T4 |
| (d) References scored on the same worlds; best reference per world reported | Met | T3, §5.5, `choice.json` |
| (e) Tuning and reporting seeds disjoint and declared before use; protocol committed before the reporting run | Met | declaration in `32f1a73`; protocol in `b0ff41a`; `report.json` records the code and choice hashes; tests `CommittedResultTest` |
| (f) Analytical, simulated, quoted and judgment separated; each reference marked checked or not | Met | marks in this report; §8 |
| (g) Nothing outside "Owns" differs from BASE | Met | `git diff --name-only BASE..HEAD` in the handoff |

## 11. Reproduction

    python -m unittest tests.test_lab_risk01a
    python -m lab.risk01a_sim --suite report --out docs/lab/results/risk01a/report.json     # 5 200 s on two cores, resumable
    python -m lab.risk01a_tables --render docs/lab/results/risk01a --out docs/lab/results/risk01a/tables.md

The second command is deterministic in the code, the choice file and the seeds, so it should
reproduce `report.json` except for its `runtime` block; the full rerun was not made (merging
of chunks and resuming are tested on the small suite). The third reproduces `tables.md` byte
for byte (tested) and rewrites `decisions.json`, `combinations.csv` and `power.csv`. A rerun
of the reporting suite is a reproduction and decides nothing.
