# STAT-05: estimand and choice of direction (milestone M1)

Synthetic study only. Nothing here is evidence about a market. Numbers quoted from development
seeds are exploratory; they chose a direction and decide nothing.

## 1. The question and the object

The lab asks of a rule declared in advance: does it time forward returns better than
exposure-matched chance? The object is the rule's own timing statistic, the correlation of its
position with the forward return over its valid decisions (the lab's timing covariance, the mean
of `lab.engine.decision_series`, over the two standard deviations). The method tests this object
and no other: it does not replace the thresholded rule by its continuous feature.

## 2. What is random under the null

STAT-01, STAT-02 and STAT-03 hold the rule fixed and take the returns as random: a statistic is
referred to a law derived from the returns (a t law of batch means, sign changes of batches, sign
changes of returns). This method does the opposite.

**The realised return path is held fixed. Random under the null is the feature: the part of each
raw input column that the return path does not explain.**

Model of a column `x` (per raw column a rule reads, `lab.stat05.exogenous_part`):

    x[t] = c + sum_j phi[j] x[t-j] + R[t]' gamma + xi[t]

`R[t]` are functions of the return path (the returns of the same and of earlier bars, plain, over
their local volatility, their size and squared size, at lags 0–5 and at further lags a scan
finds). `xi` are the column's own innovations.

**H0 (tested).** Given the return path and the columns that are held fixed, the own innovations
`xi` are independent over time, each symmetric about zero, and carry no information about the
return path. Under H0 the column rebuilt with the signs of `xi` changed at random has the same
joint law with the returns as the observed column, so the timing statistic of the rule on the
observed column is one exchangeable draw among its values on the rebuilt columns.

**H1 (one-sided, each tail on its own).** The rule's timing statistic is larger (upper tail) or
smaller (lower tail) than that of columns that respond to the return path as this one does and
whose own innovations are unrelated to it.

**Test.** p_upper = (1 + surrogate columns whose statistic is at least the observed one) /
(1 + surrogate columns), with the rule recomputed by the unmodified engine on every surrogate;
p_lower is the mirror image. A two-sided p-value is twice the smaller one and is never offered
in place of a one-sided one.

Nothing is assumed about the law of the returns. Asymmetric shocks, volatility clustering,
leverage, jumps and drift regimes are properties of the observed path and are conditioned on.
What is assumed is on the other side: a linear autoregression with a linear response, and
symmetric own innovations.

## 3. How H0 relates to the rule-level null

The rule-level null of the lab is "returns are unpredictable given the past": the expected return
of the next bar does not depend on anything the rule can read. H0 is not the same statement.

| Situation | Rule-level truth | H0 | Consequence |
|---|---|---|---|
| Returns unpredictable given the joint past; the column follows the model | null | holds | valid by construction; this is the main case |
| Returns predictable only from their own past (autocorrelation), column responds to returns | the rule does time returns | holds | no rejection: a loss of power against an effect that is momentum reached through the response, not a false promotion |
| Returns have a predictable component the column does **not** respond to (a hidden drift regime; the column follows the return shock, not the return) | null | **fails**: the linear response attributes the drift to the column, the residual `xi` then carries the drift with the opposite sign | **rule-level false promotions are possible.** Seen on development seeds: section 6 |
| The own innovations predict returns while the response part offsets them, so that the rule as a whole does not time returns | null at rule level | fails | a rejection is a false promotion at rule level; no committed world is of this kind; stated as a limit |
| The column is not a linear autoregression with symmetric innovations (steps, breaks, a hidden function of the price) | either | undefined | refused where it can be seen (`eligible: false`), measured where it cannot |

Because H0 and the rule-level null differ, requirement 1 of the assignment applies: the reporting
cells judge the method by rule-level truth labels in every null world, drift worlds included, and
criterion (b) and (c) are decided on those labels. The check is part of the protocol.

## 4. Why this direction

The register of `docs/lab/results/stat02/REPORT.md` section 5 lists what was measured and what
was set aside. The choice was made against it.

| Direction of the register | Verdict here | Reason |
|---|---|---|
| Batch-means t, sign changes of batches, recursive sign flip of returns | excluded by the assignment | the line of STAT-01/02/03 |
| Fixed-smoothing long-run variance tests (fixed-b, equal-weighted cosine) | not chosen | They replace the batch count by a smoothing parameter: the same exchange of degrees of freedom against the length over which dependence is absorbed. The skew of a responsive rule is a dependence between the numerator and its variance estimate that arises from feedback; a different variance estimate of the same returns-random statistic does not remove it |
| Subsampling | not chosen | Needs blocks much longer than the memory of the weights and many of them; with the seven to forty independent stretches the lab has, the one-sided accuracy is that of a batch test with fewer effective batches |
| Inference for persistent, endogenous predictors: instrumented (IVX), bias-bounded (Bonferroni Q), augmented regression | the idea is kept, the device is replaced | These work on a linear regression on an AR(1) predictor. Their common insight is that the damage comes through the innovation the predictor shares with the return, and that it disappears once that shared part is conditioned on (the augmented regression of Amihud and Hurvich 2004; the Q statistic of Campbell and Yogo 2006). A rule here is a threshold of a transform of a column, so the conditioning is done by simulation instead of algebra: the response of the column to the return path is estimated and held fixed, and only what is left is randomised |
| Skewness corrections, within-batch centring, response-model recursion on flipped returns | measured and rejected by STAT-02 | not repeated |

**Chosen (one direction): conditional randomisation of the feature**, the model-X conditional
randomisation test of Candès, Fan, Janson and Lv (2018) with residual sign changes (the wild
bootstrap of Wu 1986 and Liu 1988) as the sampler of the column given the returns. It differs in
kind from the earlier line in what is random (the feature, not the returns), in what is assumed
(a model of the column, not of the returns) and in the device (no batches, no sign change of any
return). STAT-02's `experiments/resp.py` changed the signs of returns and let an estimated
response carry them into the feature; here no return changes.

What the direction promises, and what it cannot:

- Exogenous columns: exact up to the estimation of the autoregression, whatever the returns do.
  A slow column against a slow drift regime (probe B) is the case batch tests fail or refuse; here
  the dispersion of the statistic over surrogate columns is the dispersion a slow unrelated
  column has against this very return path.
- Responsive columns: the shared innovation is conditioned on, so the skew has no source. No
  symmetry of returns is needed, which is where the recursive test of STAT-02 failed (`endo`).
- Price-path rules: a column computed from the price has nothing of its own. Refused.
- Power: no causal centring and no batch count are needed for validity, so the two losses STAT-02
  measured (centring, 7–13% at 700 and 1 200 rows; batch design) do not arise for exogenous
  columns. For a responsive column the test sees only the information in the own innovations: with
  a shock correlation `d` between column and return the standardised effect is about
  sqrt(1 − d²) of B1's (0.87 at `d` = 0.5).

## 5. Domain

Eligibility is decided per rule at run time from the columns (`lab.stat05.plan`), never from the
world and never from an admissibility matrix.

| Column | Treatment |
|---|---|
| The target price | held fixed |
| Returns explain more than 80% of its innovations | held fixed (a hidden function of the price) |
| More than 20% of its bars unchanged (steps, events, states) | held fixed |
| A gap inside the column; fewer than 150 bars | held fixed |
| Anything else | randomised |

A rule is eligible when at least one input is randomised and the rule is usable (100 valid
decisions, a varying position) on the observed column and on at least 39 surrogate columns. A
rule all of whose inputs are held fixed, every price-path rule among them, is refused with
`eligible: false` and the reason. Targets other than the forward log return against matched
exposure, and `linear_wf` and plugin signals, are refused as in STAT-02.

For which of the classes of `lab.stat02.classify` validity is claimed is decided by the reporting
run, class by class, by the worst case over worlds. The claim before the run is: `price_path`
none; `exogenous` and `responsive` to be measured, with section 6 as the known risk.

## 6. What development seeds showed (exploratory, seeds 0–799 of the development block)

Outputs are in `experiments/dev/`. They were produced while the module was still changing and are
kept as a record, not as measurements.

- Feedback columns of the stress world (shock correlation 0.8), GARCH returns, 700 rows: each
  tail 3–6% and mean statistic within about ±0.15 of zero; exogenous columns at persistence 0.9
  to 0.999 near nominal once the reference set is restricted to surrogates on which the rule is
  usable.
- Exogenous columns under a drift regime of mean length 400, 2 500 rows, persistence up to 0.999:
  near nominal.
- **Feedback columns under the same drift regime: lower-tail rejection of 64–80% and a mean
  statistic of −2 to −3.** The mechanism is row three of section 3. Three repairs were tried:
  slow sums of earlier returns in the response (13–53%), the same weights on later returns
  (overshoots to 22–65% in the other tail, and damages exogenous columns), and a local mean taken
  out of the label (25–44%). Slow sums over earlier and later returns in one fit bring the tails
  to 1–13% and the mean statistic to about +0.3: much better, not within criterion (b), and paid
  for with power because returns after a bar enter the response.
- A slow average of past returns plus noise (`cum`) and a response to the size of returns
  (`absr`) show a mean statistic of −0.15 to −0.5 with the plain statistic; a column with a
  definition break (`brk`, raw level rule) rejects 8% in each tail.

So the conflict the earlier tasks met reappears in another place: under a hidden drift, "the
column responds to the shock but not to the drift" cannot be told from "the column's own part
predicts returns" without modelling the return path on both sides of a bar, and that costs power.
M2 measures this on tuning seeds with the variants below, including the ones expected to fail.

## 7. Variants for M2

| Label | Response | Statistic | Expectation |
|---|---|---|---|
| `xr` | lags 0–5 and scanned lags | correlation | candidate |
| `xr0` | none | correlation | fails for responsive columns (bias); reference for what the response buys |
| `xrc` | as `xr` | causal sum of STAT-01 | smaller centre error, less power |
| `xr0c` | none | causal sum | centred everywhere, skew of responsive rules left as STAT-02 found it |
| `xr2` | `xr` plus slow sums of earlier and later returns | correlation | repairs most of the drift failure, loses power |
| comparators | B1 reference, I1 statistic, frozen STAT-02 candidate | | same worlds and seeds |
