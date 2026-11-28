# Scientific design rationale

This document records why the lab's scientific foundation is built the way it is, which
methods were considered, and what would change the decisions. It separates three kinds of
statement:

- **[L]** a finding of the literature. The reference list says which were checked against the
  primary source on 28 November 2026 and which are cited from memory.
- **[M]** something measured on this repository's benchmark (`BENCHMARK.md`, reproducible with
  `python -m lab benchmark`).
- **[J]** a methodological or engineering judgment.

## 1. The problem in one paragraph

One asset, about fifteen years of history, four market cycles, a holding horizon of weeks to
months, and an intention to run tens of thousands of experiments proposed by programs and
language models that already know the history. Three facts follow. Labels overlap heavily: a
28-day outcome observed daily has about 90 non-overlapping windows in seven years. The best of
many configurations looks good by construction [L: White 2000; Harvey, Liu and Zhu 2016].
And no part of history is unseen by the people and models generating hypotheses. The design
therefore has to (a) remove the dependence created by overlap, (b) account for every
configuration tried, (c) restrict what may be claimed wherever a guarantee is impossible, and
(d) treat time as the only source of clean evidence.

## 2. Decisions

### D1. Rewrite overlapping decisions as a per-bar series

A decision at bar *t* held for *h* bars contributes its centred position to each of the *h*
bars it is held. Summing over decisions gives one term per bar: the total centred position
held on that bar times that bar's return. The sum is identical to the usual sum over
overlapping decisions, but when returns are unpredictable every term has mean zero given the
past, so the terms are serially uncorrelated at any horizon and for any feature persistence.
This is the aggregation used for long-horizon regressions by Hodrick (1992) and Britten-Jones,
Neuberger and Nolte (2011) [L], applied to a timing covariance.

- [M] For one prespecified test (persistent feature, 28-bar labels, 2 500 rows) at a nominal
  5%: a t-test that ignores the overlap rejected a true null in 61–63% of simulations, a
  Newey–West test with normal critical values in 8.5–10.4%, and the t-test on batch means of
  the per-bar series in 4.2–5.5% (`BENCHMARK.md`, Table 2).
- [M] The same sign-flip family test run on per-decision series, purged by the overlap, stayed
  near its level (pooled 5.2%) but found planted effects far less often than on the per-bar
  series: 56% against 81% of searches for the stronger linear effect (Tables 1 and 3).
- [J] Limits. The construction applies to targets that are sums of per-bar returns. A
  path-dependent target (`forward_min_return`) keeps the per-decision form with a purge gap
  equal to the label overlap, and loses power accordingly. The uncorrelatedness is exact only
  when *nothing* predicts returns; see D2 for what happens otherwise.

### D2. Uncertainty from batch means; selection from joint sign changes

For one hypothesis: a t-test on the means of up to 40 contiguous batches (Ibragimov and Müller
2010 [L]: the t-test on group means stays conservative at 5% or lower when groups are
independent, Gaussian and of unequal variance). For a family: the same batch means, with one
random sign per batch applied jointly to every configuration, and the maximum t-statistic as
the reference (randomisation under approximate symmetry, Canay, Romano and Shaikh 2017 [L];
max-statistic adjustment, Westfall and Young 1993, Romano and Wolf 2005 [L]).

Why this and not the better-known alternatives:

- **Assumptions are weak and checkable.** Batch means need to be roughly independent and
  symmetric about zero under the null. They may have different variances, so volatility
  regimes are allowed. No long-run variance is estimated and no stationarity across the sample
  is assumed.
- [M] It was close to its nominal family-wise level on every null world of the benchmark and
  slightly above it: 5.5–5.9% of null searches promoted something at a nominal 5% (pooled
  5.8%, interval 5.3–6.3, 10 000 searches) and 10.8–11.5% at the policy's 10% (pooled 11.1%,
  interval 10.5–11.8). The worlds with volatility clustering, near-unit-root features and
  features that respond to returns do not differ from each other. In the Gaussian world
  12 000 further searches gave 5.2% (4.8–5.6) and 10.4% (Table 6); over all 22 000 searches
  the rate is 5.5% and 10.7%, an excess of about half a point whose source is not identified
  (§4, item 6). The policy quotes the measured rate, not the nominal one.
- [M] It is less powerful than a per-bar sign change (`wild_per_bar`). That test was not
  adopted because it lost its level when returns were serially correlated (14.3% in
  `null_ar`) and promoted unrelated configurations more often once a real effect was present
  (up to 11.6% of searches at a nominal 5%, against at most 6.2% for the batch version). A
  per-bar resampling needs every bar's term to be unpredictable from the past; batches of 40
  or more bars absorb moderate violations. [J] Robustness to "something else is going on" was
  preferred to power.
- [M] Holm's correction on the batch-means t-tests is the conservative alternative (pooled
  3.1%) and costs power (74% against 81% for the stronger linear effect). It is the fallback
  if the unexplained excess of the sign-flip rule ever matters.
- [J] Batches of at least 40 bars, at most 40 batches: more batches lighten the tails of the
  t-statistics, which matters for a maximum over a hundred hypotheses; longer batches absorb
  more leftover dependence. Both numbers are judgment and belong to the benchmark to tune.

What it does not give: control across families, across time, or over the design of a family;
strong control under arbitrary alternatives; anything for a search whose configurations were
chosen after seeing earlier results (D4).

### D3. Methods are admitted by measurement, not by reputation

The stationary-bootstrap max-T, which is White's Reality Check in the studentised form of
Hansen's SPA test and the first step of Romano–Wolf, is the standard answer to data snooping
in finance. [M] On the lab's null worlds, with 2 500 daily rows, 28-bar labels and 102
configurations, it promoted something false in 11–16% of null searches at a nominal 5% (pooled
12.6%, about one search in eight). Holm's correction on Newey–West p-values gave 8.0% and a
circular-shift surrogate test 13.6% (`BENCHMARK.md`, Table 1). For the bootstrap the likely
cause [J] is the known downward bias of block-bootstrap variance estimates when the
number of effectively independent blocks is small, amplified by taking a maximum. The
implementation was cross-checked against the `arch` package's SPA test and agrees with it
(`tests/test_lab_statistics.py`), so this is the method at this sample size, not a coding
error.

The policy consequence is rule §5.6: no method decides anything until its error rate has been
measured on the benchmark at the relevant sample size. The benchmark is the lab's instrument
for trusting its own statistics.

### D4. Selection is accounted per declared family; adaptive search is not trusted

A max-statistic adjustment is valid for a fixed set of hypotheses. If the set was chosen by
looking at results (a greedy search, a model reacting to feedback), adjusting over the visited
set understates the selection effect.

- [M] In a two-stage search that looked at 12 base rules and refined the best two (82 of 432
  possible configurations), adjusting over the 82 visited configurations rejected a true null
  in 14.0% of 2 000 searches at a nominal 5%; re-running the whole adaptive procedure under
  each sign pattern gave 5.2%, and adjusting over all 432 gave 4.8% (`BENCHMARK.md`, Table 5).
- [J] Hence the family record declares the search mode before any outcome exists, a `fixed`
  family must list its whole universe, and an adaptive family is never promoted automatically.
- Open: how to calibrate a search in which a language model chooses the next experiment. The
  procedure-level approach requires re-running the model's loop under the null many times.
  Whether that is feasible and whether the model behaves the same on surrogate data is a
  research question (task S3).

### D5. No online false-discovery control, for now

The owner asked that this earlier suggestion be re-examined before adoption. Conclusion: do
not adopt it in exploration at all, and not yet in confirmation.

- [L] Online procedures (alpha-investing, LOND/LORD, SAFFRON and successors) take a stream of
  p-values and control the false-discovery rate. The procedures with useful power are proven
  under independence of the p-values or a conditional super-uniformity condition, later
  extended to positive and local dependence (Javanmard and Montanari 2018; Fisher 2024;
  review: Robertson, Wason and Ramdas 2023). Variants valid under arbitrary dependence exist —
  an adjusted LOND, and e-value-based e-LOND (Xu and Ramdas 2024) — and are more conservative.
- [J] Every one of them requires each individual p-value to be valid. In exploration the
  hypothesis is chosen after looking at the same history it is tested on, by a process that
  cannot be enumerated when a person or a model is in the loop. Those p-values are not valid
  inputs, so the output would be a false-discovery rate with no meaning. The policy instead
  restricts the claim: exploratory results are observations or candidates.
- [J] In confirmation the p-values can be valid (frozen spec, untouched observations), but the
  tests share one asset and overlapping calendar time, so their dependence is unknown and not
  plausibly positive in the required sense (a momentum and a reversal candidate are negatively
  related). There will also be few confirmations: a false-discovery *proportion* over a dozen
  tests is not a useful quantity.
- **Adopted instead:** every confirmatory test declares its level; the running sum of declared
  levels bounds the expected number of false confirmations under any dependence, because
  expectations add. This needs no assumption beyond valid individual tests and is trivially
  auditable from the ledger.
- **Reconsider when** the lab has run on the order of fifty or more confirmatory tests; then
  e-LOND is the candidate, since it tolerates arbitrary dependence.

### D6. Evidence independence is graded, and time is the only clean source

See `EVIDENCE_PROTECTION.md`. In short: a restricted historical reserve is kept because locking
is reversible and unlocking is not, but its results are graded R0 or R1 and never called
confirmation. Independence that can be demonstrated comes from observations created after an
anchored freeze.

- [L] Holding out part of the sample is not automatically more reliable than a full-sample
  test that accounts for the search, and it costs power (Inoue and Kilian 2005; Diebold 2015).
  A holdout protects against what the accounting missed.
- [L] Reusing a holdout adaptively overfits it; the reusable-holdout method of Dwork et al.
  (2015) answers many adaptive queries safely by adding noise, under assumptions (independent
  samples, sample sizes in the thousands) that a reserve of a few dozen dependent windows does
  not meet. [J] Not applicable here. The lab uses the simpler description-length idea from the
  same line of work: few queries, coarse answers.

### D7. A minimal contract, a protected core, and untrusted generators

[J] Specs are data so that a cheap model, a strong model, a program or a person can all
propose experiments through one interface and none of them can change how evidence is graded.
The contract starts small (rules, interactions, conditions, a walk-forward linear model) and
grows by additive registry entries; methods it cannot express enter as reviewed plugins that
must pass a truncation test on every run. Validation, access, ledger, evaluator and benchmark
form a protected core whose files are fingerprinted into every record.

### D8. The primary quantity is a timing covariance against matched exposure

[J] Bitcoin has had a large positive drift. A rule that is simply invested more often beats
cash, and a rule invested less often trails buy-and-hold, with no forecasting ability in
either case. Comparing a rule with an always-on position of the same average size removes
that confound; the earlier TREND-002 audit reached the same conclusion from the investor's
side. The quantity is zero when nothing is predictable, which is what makes it testable.

## 3. Methods reviewed

"Now" means implemented and measured in this change; "comparator" means implemented only so the
benchmark can keep measuring it.

| Method | Solves | Assumes | Plausible for BTC-Lab? | Under adaptive search | Small, dependent samples | Decision |
|---|---|---|---|---|---|---|
| White's Reality Check; Hansen's SPA; Romano–Wolf StepM | Is the best of K models better than a benchmark, given that K were tried | A fixed, fully listed set of models; stationarity and weak dependence; bootstrap variance accurate [L] | Listing: yes for programmatic families. Variance accuracy: no at this sample size [M] | Invalid unless the whole reachable set is included | Over-rejected: about 12% at nominal 5% [M] | **Comparator.** Idea (max-statistic over the full family) adopted; resampling scheme replaced. |
| Batch-means t-test (Ibragimov–Müller) and randomisation by sign changes (Canay–Romano–Shaikh) | Inference with unknown dependence and heterogeneity from a few groups | Groups roughly independent and symmetric under the null [L] | Yes for the per-bar series, where terms are uncorrelated under the null | Same fixed-family limit | Near nominal on all null worlds [M]; loses power when batches are few | **Now.** Promotion rule and trial-level interval. |
| Per-bar series for overlapping horizons (Hodrick; Britten-Jones et al.) | Dependence created by overlapping labels | Target is a sum of per-bar returns | Yes for forward returns | Unaffected | Removes the overlap problem [M] | **Now.** |
| Newey–West / HAC with normal critical values | Variance under serial correlation | Bandwidth small relative to sample; asymptotics [L: Lazarus et al. 2018 recommend larger bandwidths with fixed-b critical values] | Poor at long horizons | — | Over-rejects [M] | **Comparator.** |
| Wild (per-bar sign-change) bootstrap | Heteroskedasticity of unknown form in martingale-difference models [L: Gonçalves and Kilian 2004] | Terms are martingale differences | Only if nothing at all predicts returns | Same fixed-family limit | Nominal under the global null, over-promotes beside a true effect [M] | **Comparator.** Candidate for a higher-power second look once strong control is understood. |
| Holm; Bonferroni | Family-wise error from valid p-values | Valid marginal p-values; any dependence [L] | With batch-means p-values, yes | Fixed family | Conservative [M] | Available (`holm_batch`); less powerful than the sign-flip maximum. |
| Benjamini–Hochberg / Benjamini–Yekutieli | False-discovery rate | BH: independence or positive regression dependence. BY: any dependence, at a cost of a factor Σ1/i [L] | Positive dependence does not hold between, say, momentum and reversal rules | Needs valid p-values | BY on HAC p-values was conservative in the benchmark but inherits HAC's invalid inputs [M] | **Later**, with batch-means p-values, if exploration batches need an FDR-style screen. |
| Online FDR (alpha-investing, LORD, SAFFRON, e-LOND) | Error control over an endless stream of tests | Valid p-values (or e-values); independence, positive or local dependence for the powerful versions [L] | Not in exploration; doubtful in confirmation | Does not address adaptivity of the hypotheses themselves | — | **Not now** (D5). |
| Deflated Sharpe ratio | Significance of the best Sharpe ratio after N trials | Returns independent and identically distributed; N independent trials or an effective N from eigenvalues [L, full text] | Overlapping-horizon returns are not i.i.d.; the effective N is an approximation | Needs N of the reachable set | Not measured | **Not adopted.** The family max-statistic answers the same question using the trials' actual dependence. Could be reported for communication. |
| Probability of backtest overfitting (CSCV) | How often the in-sample best ranks below median out of sample, over symmetric splits of time blocks | All trials supplied; blocks comparable; describes the selection process, not a strategy (primary text not re-read; see references) | Blocks are few and regimes differ, so regime dependence reads as overfitting | Valid only for the supplied set | Not measured | **Later**, as a diagnostic for comparing promotion policies in the benchmark. Not a test. |
| Purged and embargoed cross-validation; walk-forward | Leakage between training and test labels | Label windows known; [L] ordinary K-fold is valid for purely autoregressive models with uncorrelated errors (Bergmeir, Hyndman and Koo 2018), not in general | Yes | — | — | **Now**, in the simplest form: fitted models train only on labels matured at fit time, checked by truncation on every run. Combinatorial purged CV: later, for hyper-parameter selection inside plugins. |
| Reusable holdout (Thresholdout) | Many adaptive queries to one holdout | Independent samples; large holdout [L, abstract level] | No | Its purpose | Not usable with dozens of dependent windows | **Not adopted**; coarse answers and query budgets instead. |
| Inference on winners (Andrews, Kitagawa and McCloskey 2024) | Unbiased estimates and valid intervals for the selected best option [L] | Joint normality of estimates, known covariance | Plausible for batch means | Fixed set | Not measured | **Later** (task S2). Until then the winner's estimate is labelled as biased upward and never quoted as an expected effect. |
| Sequential and anytime-valid tests (alpha spending; confidence sequences; e-processes) | Looking at accumulating data more than once | Spending: planned looks. E-processes: bounded or sub-Gaussian increments, or a variance bound [L, from memory] | Heavy tails make the moment assumptions delicate | — | — | **Now:** planned looks split α. **Later:** e-processes after benchmark study (task S1). |
| Simulation-based calibration | Checking an inference procedure against simulated truth | The simulator covers the relevant structure | The benchmark is this idea in frequentist form | It can calibrate whole procedures | — | **Now**, as the benchmark. Its limits are in `BENCHMARK.md` §5. |

## 4. Known weaknesses of the adopted design

1. **Features that respond to returns.** Valuation, drawdown, funding and flow measures react
   to price. With persistent regressors this biases predictive statistics (Stambaugh 1999 [L,
   from memory]). [M] In the `null_feedback` world, where feature shocks are 0.8-correlated
   with return shocks and persistence is up to 0.98, the family test behaved as in the other
   null worlds (5.9% at a nominal 5%) and the single prespecified test rejected in 4.3% of
   simulations. The bias is therefore not visible at this sample size and persistence. It
   grows with persistence, horizon and shorter samples and has not been mapped (task S4).
   [J] A variant with causally centred weights and forward-demeaned returns would remove it in
   theory; it has not been measured on the committed benchmark and is not adopted.
2. **Asymmetry.** Sign-change randomisation assumes symmetric batch means under the null.
   Batch means of 60 bars are close to symmetric by the central limit theorem; strongly skewed
   weekly outcomes with few batches would strain it.
3. **Power.** With realistic effect sizes the search will miss most true effects in seven
   years of daily data. This is a property of the data, not of the method (`BENCHMARK.md` §3).
4. **One family at a time.** Thousands of families each promoting at 10% produce many false
   candidates. Nothing in exploration controls that; the grades say so and level 3 handles it.
5. **Block boundaries and trends in volatility** are handled by allowing unequal batch
   variances, not by modelling them.
6. **A small unexplained excess in the family test.** [M] 5.8% at a nominal 5% and 11.1% at a
   nominal 10% over 10 000 null searches. Centring returns by the sample mean was tested as a
   cause and excluded (`BENCHMARK.md` §3.1). Until it is understood, E2 means "passed a screen
   that about one null family in nine passes", and Holm on batch-means t-tests is available
   as a conservative rule (task S4).
7. **Predictable returns.** The inference assumes that returns are unpredictable under the
   null. [M] With an expected return that switches between +0.35% and −0.25% a day in regimes
   of about 100 bars, unrelated to the features (`null_drift`), the family test stayed at 4.8%
   and 9.8%. [J] Not measured, and the more dangerous case for Bitcoin: features that are
   functions of price (drawdown, trailing return, valuation) in a market with a few long
   cycles, where a handful of episodes can carry a persistent association. The batch rule
   treats 60-bar batches as independent and cannot see that the effective sample is the
   number of cycles (`HANDOFF.md` §2, validation not run).
8. **Theoretical cover of the reserve test.** The conservativeness result behind the t-test on
   group means holds only for small nominal levels (about 8% two-sided, as recalled from
   Ibragimov and Müller; this detail was not re-checked against the paper). The reserve check
   is one-sided at 5%, which corresponds to 10% two-sided and may lie outside that range.
   [M] On the benchmark, false winners were called `replicated` in 4–7% of cases, so no excess
   is visible. The claim should be verified against the paper before it is relied on (task S4).

## 5. Alternatives rejected at the architecture level

| Alternative | Why not |
|---|---|
| Keep "no mass search" and approve studies one by one | Protects validity by forbidding the activity the lab exists for. Accounting plus grades protects it without the prohibition. |
| Calibrate a bootstrap test's nominal level on synthetic worlds until its real level is 5% | The correction would hold only for worlds like the simulator's. |
| One global ledger of p-values with a correction over everything ever tested | The count is unknowable for past research and for human or model reasoning; a correction over an unknown count is theatre. |
| A general expression language for features and models in the spec | A large attack and error surface before any need is shown. Plugins cover the gap. |
| SQLite or a service for the ledger | A flat file with a hash chain is enough for 10⁵–10⁶ records and is inspectable with a text editor. |

## 6. References

Checked against the primary source (abstract or full text) on 28 Nov 2026 unless marked †
(cited from memory, not re-checked) or ‡ (primary text could not be read; description relies on
secondary sources).

- Andrews, Kitagawa, McCloskey (2024). Inference on winners. *QJE* 139(1). doi:10.1093/qje/qjad043
- Bailey, Borwein, López de Prado, Zhu (2017). The probability of backtest overfitting. *J. Computational Finance* 20(4). ‡ doi:10.21314/JCF.2016.322
- Bailey, López de Prado (2014). The deflated Sharpe ratio. *J. Portfolio Management* 40(5). Full text read. doi:10.3905/jpm.2014.40.5.094
- Benjamini, Yekutieli (2001). The control of the false discovery rate in multiple testing under dependency. *Annals of Statistics* 29(4). doi:10.1214/aos/1013699998
- Bergmeir, Hyndman, Koo (2018). A note on the validity of cross-validation for evaluating autoregressive time series prediction. *CSDA* 120. doi:10.1016/j.csda.2017.11.003
- Boudoukh, Richardson, Whitelaw (2008). The myth of long-horizon predictability. *RFS* 21(4). doi:10.1093/rfs/hhl042
- Britten-Jones, Neuberger, Nolte (2011). Improved inference in regression with overlapping observations. *J. Business Finance & Accounting* 38(5–6). doi:10.1111/j.1468-5957.2011.02244.x
- Canay, Romano, Shaikh (2017). Randomization tests under an approximate symmetry assumption. *Econometrica* 85(3). doi:10.3982/ECTA13081
- Diebold (2015). Comparing predictive accuracy, twenty years later. *JBES* 33(1). † doi:10.1080/07350015.2014.983236
- Dwork, Feldman, Hardt, Pitassi, Reingold, Roth (2015). The reusable holdout. *Science* 349(6248). Abstract only. doi:10.1126/science.aaa9375; long version arXiv:1506.02629
- Fisher (2024). Online false discovery rate control for LORD++ and SAFFRON under positive, local dependence. *Biometrical Journal*. arXiv:2110.08161
- Foster, Stine (2008). α-investing. *JRSS-B* 70(2). † doi:10.1111/j.1467-9868.2007.00643.x
- Gonçalves, Kilian (2004). Bootstrapping autoregressions with conditional heteroskedasticity of unknown form. *J. Econometrics* 123. doi:10.1016/j.jeconom.2003.10.030
- Hansen (2005). A test for superior predictive ability. *JBES* 23(4). doi:10.1198/073500105000000063
- Harvey, Liu, Zhu (2016). … and the cross-section of expected returns. *RFS* 29(1). doi:10.1093/rfs/hhv059
- Hodrick (1992). Dividend yields and expected stock returns: alternative procedures for inference and measurement. *RFS* 5(3). doi:10.1093/rfs/5.3.357
- Ibragimov, Müller (2010). t-statistic based correlation and heterogeneity robust inference. *JBES* 28(4). doi:10.1198/jbes.2009.08046
- Inoue, Kilian (2005). In-sample or out-of-sample tests of predictability: which one should we use? *Econometric Reviews* 23(4). doi:10.1081/ETC-200040785
- Javanmard, Montanari (2018). Online rules for control of false discovery rate and false discovery exceedance. *Annals of Statistics* 46(2). Abstract of the arXiv version 1502.06197. doi:10.1214/17-AOS1559
- Lazarus, Lewis, Stock, Watson (2018). HAR inference: recommendations for practice. *JBES* 36(4). doi:10.1080/07350015.2018.1506926
- Politis, Romano (1994). The stationary bootstrap. *JASA* 89(428). † doi:10.1080/01621459.1994.10476870
- Politis, White (2004), with the 2009 correction by Patton, Politis, White. Automatic block-length selection for the dependent bootstrap. *Econometric Reviews*. † Used through `arch.bootstrap.optimal_block_length`.
- Robertson, Wason, Ramdas (2023). Online multiple hypothesis testing. *Statistical Science* 38(4). Abstract only. doi:10.1214/23-STS901
- Romano, Wolf (2005). Stepwise multiple testing as formalized data snooping. *Econometrica* 73(4). doi:10.1111/j.1468-0262.2005.00615.x
- Si, Yang, Hashimoto (2024). Can LLMs generate novel research ideas? arXiv:2409.04109
- Stambaugh (1999). Predictive regressions. *J. Financial Economics* 54(3). † doi:10.1016/S0304-405X(99)00041-0
- Westfall, Young (1993). *Resampling-Based Multiple Testing*. Wiley. †
- White (2000). A reality check for data snooping. *Econometrica* 68(5). doi:10.1111/1468-0262.00152
- Xu, Ramdas (2024). Online multiple testing with e-values. AISTATS. arXiv:2311.06412
