# CONF-01A — literature and assumption register

Companion to `REPORT.md`. Two lists: the literature the analysis rests on, and every assumption
behind an important result with the place where it is used.

## 1. References

Status of each entry: **[checked]** bibliographic details and the relevant claim were checked
against the publisher's or the authors' page on 29 November 2026 during this task;
**[memory]** cited from memory and not re-checked in this task (standard results; verify before
relying on a page number). No reference is used as evidence about the Bitcoin market.

### 1.1 Information in time series, overlapping outcomes, long horizons

1. Bartlett, M. S. (1946). On the theoretical specification and sampling properties of
   autocorrelated time-series. *Supplement to the Journal of the Royal Statistical Society*
   8(1), 27–41. [memory] — variance of sample covariances of autocorrelated series; the source
   of the inflation factors in `tau_overlap` and `tau_ar1`.
2. Bayley, G. V. and Hammersley, J. M. (1946). The "effective" number of independent
   observations in an autocorrelated time series. *Supplement to the Journal of the Royal
   Statistical Society* 8(2), 184–197. [memory] — the term and the definition used here.
3. Merton, R. C. (1980). On estimating the expected return on the market: an exploratory
   investigation. *Journal of Financial Economics* 8(4), 323–361. [memory] — the precision of a
   mean return depends on the calendar span, that of a variance on the number of observations.
4. Hansen, L. P. and Hodrick, R. J. (1980). Forward exchange rates as optimal predictors of
   future spot rates: an econometric analysis. *Journal of Political Economy* 88(5), 829–853.
   [memory] — serial correlation induced by overlapping forecast horizons.
5. Hodrick, R. J. (1992). Dividend yields and expected stock returns: alternative procedures
   for inference and measurement. *Review of Financial Studies* 5(3), 357–386. [memory] — the
   per-period rewriting of an overlapping-horizon regression that the lab's per-bar series uses.
6. Richardson, M. and Stock, J. H. (1989). Drawing inferences from statistics based on multiyear
   asset returns. *Journal of Financial Economics* 25(2), 323–348. [memory]
7. Valkanov, R. (2003). Long-horizon regressions: theoretical results and applications.
   *Journal of Financial Economics* 68(2), 201–232. [memory] — t-statistics of long-horizon
   regressions do not converge to well-defined distributions; they grow with the horizon.
8. Boudoukh, J., Richardson, M. and Whitelaw, R. F. (2008). The myth of long-horizon
   predictability. *Review of Financial Studies* 21(4), 1577–1605. [checked] — for persistent
   regressors the estimators are almost perfectly correlated across horizons under the null;
   longer horizons add no independent evidence.
9. Britten-Jones, M., Neuberger, A. and Nolte, I. (2011). Improved inference in regression with
   overlapping observations. *Journal of Business Finance & Accounting* 38(5–6), 657–683.
   [checked] — transformation to an equivalent regression with non-overlapping dependent
   variables.
10. Stambaugh, R. F. (1999). Predictive regressions. *Journal of Financial Economics* 54(3),
    375–421. [memory] — bias when the predictor's innovations correlate with returns (the
    return-driven rules of probe A are an instance).
11. Campbell, J. Y. and Yogo, M. (2006). Efficient tests of stock return predictability.
    *Journal of Financial Economics* 81(1), 27–60. [memory]
12. Lo, A. W. (2002). The statistics of Sharpe ratios. *Financial Analysts Journal* 58(4),
    36–52. [memory] — standard error of a Sharpe ratio; t ≈ Sharpe × √years under independence.
13. Newey, W. K. and West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity
    and autocorrelation consistent covariance matrix. *Econometrica* 55(3), 703–708. [memory]
14. Ibragimov, R. and Müller, U. K. (2010). t-statistic based correlation and heterogeneity
    robust inference. *Journal of Business & Economic Statistics* 28(4), 453–468. [memory] —
    t-test on group means; the basis of the lab's batch statistic and of the few-batch
    degrees-of-freedom cost used here.
15. Lazarus, E., Lewis, D. J., Stock, J. H. and Watson, M. W. (2018). HAR inference:
    recommendations for practice. *Journal of Business & Economic Statistics* 36(4), 541–559.
    [memory] — size–power trade-off of using few long blocks.
16. Cont, R. (2001). Empirical properties of asset returns: stylized facts and statistical
    issues. *Quantitative Finance* 1(2), 223–236. [memory] — heavy tails, volatility clustering,
    absence of linear autocorrelation as generic properties of asset returns.
17. Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. *Journal
    of Econometrics* 31(3), 307–327. [memory]
18. Andersen, T. G., Bollerslev, T., Diebold, F. X. and Labys, P. (2003). Modeling and
    forecasting realized volatility. *Econometrica* 71(2), 579–625. [memory] — higher sampling
    frequency improves the measurement of volatility, not of the mean.
19. DerSimonian, R. and Laird, N. (1986). Meta-analysis in clinical trials. *Controlled
    Clinical Trials* 7(3), 177–188. [memory] — random-effects variance used for the
    between-regime ceiling.
20. Pesaran, M. H. and Timmermann, A. (2007). Selection of estimation window in the presence of
    breaks. *Journal of Econometrics* 137(1), 134–161. [memory] — more history is not always
    more information when the relationship breaks.

### 1.2 Multiple testing, selection and data snooping

21. White, H. (2000). A reality check for data snooping. *Econometrica* 68(5), 1097–1126.
    [memory]
22. Sullivan, R., Timmermann, A. and White, H. (1999). Data-snooping, technical trading rule
    performance, and the bootstrap. *Journal of Finance* 54(5), 1647–1691. [memory]
23. Romano, J. P. and Wolf, M. (2005). Stepwise multiple testing as formalized data snooping.
    *Econometrica* 73(4), 1237–1282. [memory]
24. Westfall, P. H. and Young, S. S. (1993). *Resampling-Based Multiple Testing*. Wiley.
    [memory]
25. Harvey, C. R., Liu, Y. and Zhu, H. (2016). … and the cross-section of expected returns.
    *Review of Financial Studies* 29(1), 5–68. [memory] — higher t-thresholds after many trials.
26. Bailey, D. H. and López de Prado, M. (2014). The deflated Sharpe ratio: correcting for
    selection bias, backtest overfitting, and non-normality. *Journal of Portfolio Management*
    40(5), 94–107. [memory] — expected maximum Sharpe ratio of many null strategies.
27. Bailey, D. H., Borwein, J. M., López de Prado, M. and Zhu, Q. J. (2014).
    Pseudo-mathematics and financial charlatanism: the effects of backtest overfitting on
    out-of-sample performance. *Notices of the American Mathematical Society* 61(5), 458–471.
    [memory]
28. Benjamini, Y. and Hochberg, Y. (1995). Controlling the false discovery rate: a practical
    and powerful approach to multiple testing. *Journal of the Royal Statistical Society B*
    57(1), 289–300. [memory]
29. Benjamini, Y. and Yekutieli, D. (2001). The control of the false discovery rate in multiple
    testing under dependency. *Annals of Statistics* 29(4), 1165–1188. [memory]
30. Efron, B. (2007). Correlation and large-scale simultaneous significance testing. *Journal
    of the American Statistical Association* 102(477), 93–103. [memory] — correlation widens
    the distribution of the number of false discoveries without changing its mean.
31. Nyholt, D. R. (2004). A simple correction for multiple testing for single-nucleotide
    polymorphisms in linkage disequilibrium with each other. *American Journal of Human
    Genetics* 74(4), 765–769. [memory] — effective number of independent tests.
32. Simmons, J. P., Nelson, L. D. and Simonsohn, U. (2011). False-positive psychology:
    undisclosed flexibility in data collection and analysis allows presenting anything as
    significant. *Psychological Science* 22(11), 1359–1366. [memory]
33. Gelman, A. and Loken, E. (2014). The statistical crisis in science. *American Scientist*
    102(6), 460–465. [memory] — the garden of forking paths: uncounted configurations.
34. Dwork, C., Feldman, V., Hardt, M., Pitassi, T., Reingold, O. and Roth, A. (2015). The
    reusable holdout: preserving validity in adaptive data analysis. *Science* 349(6248),
    636–638. [memory] — adaptive reuse of a holdout overfits it; budgets and coarse answers.
35. Blum, A. and Hardt, M. (2015). The Ladder: a reliable leaderboard for machine learning
    competitions. *Proceedings of the 32nd International Conference on Machine Learning*,
    PMLR 37, 1006–1014. [memory]

### 1.3 Positive predictive value, winner's curse, replication

36. Wacholder, S., Chanock, S., Garcia-Closas, M., El ghormli, L. and Rothman, N. (2004).
    Assessing the probability that a positive report is false: an approach for molecular
    epidemiology studies. *Journal of the National Cancer Institute* 96(6), 434–442. [memory]
37. Ioannidis, J. P. A. (2005). Why most published research findings are false. *PLoS Medicine*
    2(8), e124. [memory] — PPV as a function of prior, power and level.
38. Button, K. S., Ioannidis, J. P. A., Mokrysz, C., Nosek, B. A., Flint, J., Robinson, E. S. J.
    and Munafò, M. R. (2013). Power failure: why small sample size undermines the reliability
    of neuroscience. *Nature Reviews Neuroscience* 14(5), 365–376. [memory]
39. Gelman, A. and Carlin, J. (2014). Beyond power calculations: assessing Type S (sign) and
    Type M (magnitude) errors. *Perspectives on Psychological Science* 9(6), 641–651. [checked]
    — exaggeration of significant estimates in low-power designs.
40. Zöllner, S. and Pritchard, J. K. (2007). Overcoming the winner's curse: estimating
    penetrance parameters from case-control data. *American Journal of Human Genetics* 80(4),
    605–615. [memory]
41. Efron, B. (2011). Tweedie's formula and selection bias. *Journal of the American
    Statistical Association* 106(496), 1602–1614. [memory] — shrinkage of selected estimates.
42. Goodman, S. N. (1992). A comment on replication, p-values and evidence. *Statistics in
    Medicine* 11(7), 875–879. [memory] — the probability of replicating a just-significant
    result is about one half.
43. Open Science Collaboration (2015). Estimating the reproducibility of psychological science.
    *Science* 349(6251), aac4716. [memory]
44. McLean, R. D. and Pontiff, J. (2016). Does academic research destroy stock return
    predictability? *Journal of Finance* 71(1), 5–32. [memory] — decay after discovery.
45. Fithian, W., Sun, D. and Taylor, J. (2014). Optimal inference after model selection.
    arXiv:1410.2597. [memory] — conditional inference after selection (for CONF-01 M3).

### 1.4 Sequential and anytime-valid inference

46. Wald, A. (1945). Sequential tests of statistical hypotheses. *Annals of Mathematical
    Statistics* 16(2), 117–186. [memory]
47. Armitage, P., McPherson, C. K. and Rowe, B. C. (1969). Repeated significance tests on
    accumulating data. *Journal of the Royal Statistical Society A* 132(2), 235–244. [memory] —
    inflation of the level by repeated looks; the recursive integration used in `_gs`.
48. Pocock, S. J. (1977). Group sequential methods in the design and analysis of clinical
    trials. *Biometrika* 64(2), 191–199. [memory]
49. O'Brien, P. C. and Fleming, T. R. (1979). A multiple testing procedure for clinical trials.
    *Biometrics* 35(3), 549–556. [memory]
50. Lan, K. K. G. and DeMets, D. L. (1983). Discrete sequential boundaries for clinical trials.
    *Biometrika* 70(3), 659–663. [checked] — alpha-spending functions; the two used here.
51. Jennison, C. and Turnbull, B. W. (2000). *Group Sequential Methods with Applications to
    Clinical Trials*. Chapman & Hall/CRC. [memory] — reference boundaries reproduced in the
    tests; the significance-level approach for t-statistics.
52. Robbins, H. (1970). Statistical methods related to the law of the iterated logarithm.
    *Annals of Mathematical Statistics* 41(5), 1397–1409. [memory] — normal mixtures and
    time-uniform boundaries.
53. Ville, J. (1939). *Étude critique de la notion de collectif*. Gauthier-Villars. [memory] —
    the maximal inequality for nonnegative supermartingales.
54. de la Peña, V. H. (1999). A general class of exponential inequalities for martingales and
    ratios. *Annals of Probability* 27(1), 537–564. [checked] — Gaussian-type exponential
    inequalities for self-normalised martingales with conditionally symmetric differences, with
    no moment condition; the basis of the `mix_selfnorm` design.
55. Howard, S. R., Ramdas, A., McAuliffe, J. and Sekhon, J. (2021). Time-uniform,
    nonparametric, nonasymptotic confidence sequences. *Annals of Statistics* 49(2), 1055–1080.
    [checked] — mixture boundaries, including the conditionally symmetric case.
56. Johari, R., Koomen, P., Pekelis, L. and Walsh, D. (2022). Always valid inference:
    continuous monitoring of A/B tests. *Operations Research* 70(3), 1806–1821. [checked] —
    the mixture sequential probability ratio test as an always-valid p-value.
57. Wang, H. and Ramdas, A. (2023). Catoni-style confidence sequences for heavy-tailed mean
    estimation. *Stochastic Processes and their Applications* 163, 168–202. [checked] —
    anytime-valid inference assuming only a bound on the variance. Not implemented here; the
    candidate for CONF-01 M2 where symmetry cannot be assumed.
58. Ramdas, A., Grünwald, P., Vovk, V. and Shafer, G. (2023). Game-theoretic statistics and
    safe anytime-valid inference. *Statistical Science* 38(4), 576–601. [memory]
59. Waudby-Smith, I. and Ramdas, A. (2024). Estimating means of bounded random variables by
    betting. *Journal of the Royal Statistical Society B* 86(1), 1–27. [memory]

### 1.5 Forecast and risk evaluation

60. Patton, A. J. (2011). Volatility forecast comparison using imperfect volatility proxies.
    *Journal of Econometrics* 160(1), 246–256. [memory] — loss functions robust to a noisy
    volatility proxy (for the risk track of CONF-01).
61. Gneiting, T. and Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and
    estimation. *Journal of the American Statistical Association* 102(477), 359–378. [memory]

### 1.6 Repository documents used as inputs

`docs/lab/MASTER_DEVELOPMENT_PLAN.md` (PLAN-01: CONF-01, §2.3 probes A–E, §4.5, §4.6, §4.10,
§4.11, §6, §9–§11), `docs/lab/SCIENTIFIC_RATIONALE.md`, `docs/lab/EVIDENCE_PROTECTION.md`,
`RESEARCH_POLICY.md`, `docs/lab/INFERENCE_VALIDITY.md` and `docs/lab/handoffs/STAT-01.md`,
`docs/lab/BENCHMARK_V2.md` and `docs/lab/handoffs/BENCH-01.md`,
`docs/lab/DECISION_EVALUATION.md` and `docs/lab/handoffs/DEC-01.md`, `DATA.md` (coverage dates
only), `lab/inference.py`, `lab/evaluate.py`, `lab/markets/b1_reference.py`,
`lab/stress_worlds.py`, `lab/sizemap.py`.

## 2. Assumption register

"Where" names the function of `lab/conf01a.py` or the experiment of `lab/conf01a_sim.py`.
"If it fails" says in which direction the result moves.

| # | Assumption | Where | If it fails |
|---|---|---|---|
| A1 | Daily volatility 3%, no estimate of a market. Shared with `lab.worlds` | every economic translation; the worlds | Gaps, skills and break-even drifts scale linearly with volatility (table A7 lists 2% and 4%); Sharpe-unit results do not change |
| A2 | 365 bars a year | all year/Sharpe conversions | none for a market that trades every day |
| A3 | An efficient test of a timing rule has expected z = Sharpe × √years; Gaussian statistic, unit variance | `power`, `sharpe_mde`, `years_needed`, every table in Sharpe units | Dependence divides the information by a design effect (A4). Heavy tails or volatility clustering can make a weighted or robust statistic more efficient than the unweighted mean used here; that gain is not measured in this task |
| A4 | Variance inflation enters as one factor: information = years / design effect | `regime_design_effect`, `triage`, tables A4–A8 | The factor is a property of a world and a rule, not a constant; table A4 and B1 give its range under the stress of STAT-01 (±0.3% a day) |
| A5 | Returns are martingale differences given the past (no predictability other than the planted one) | `tau_overlap`, `capture`, the `iid`, `heavy` and `garch` worlds | With hidden drift regimes the per-bar terms are dependent (A6) |
| A6 | Hidden drift regimes: symmetric two-state chain, mean length 400 bars, ±0.3% a day, independent of the signal | `regime_design_effect`, world `regime` | Longer regimes or larger drift raise the design effect; a regime that depends on the signal is confounding, which no sample size removes |
| A7 | Signals are exogenous Gaussian AR(1) processes | `capture`, `signal_gap`, all worlds | A signal computed from the price is biased under the null (probe A of PLAN-01); none of the power numbers here apply to such rules |
| A8 | A planted effect moves only the first bar a decision earns; persistence of the effect comes from the persistence of the signal | `capture`, `signal_gap`, `plant` | An effect spread over the holding period is captured better by long horizons than table A3 says |
| A9 | Volatility clustering: GARCH(1,1) with α = 0.08, β = 0.90 and Student-t(5) shocks (the stress setting of `lab.stress_worlds`). The fourth moment of these returns does not exist | worlds `garch`, `regime` | Lighter tails make variance-type targets easier than measured |
| A10 | Regimes are exchangeable and the true Sharpe varies between them with standard deviation τ | `regime_se`, table A13 | A trend in the effect (decay) is worse than exchangeable variation: the newest regime is the relevant one |
| A11 | A share π of hypotheses is true and all true ones have the same Sharpe; the rest are exactly null | `discovery`, `replication`, `ladder`, tables A15–A17 | A continuous distribution of small effects lowers power and raises exaggeration; see `shrinkage` (A19) |
| A12 | The share of true hypotheses is known only as a scenario: 1%, 5%, 20% (PLAN-01), fixed or declining with the number generated | `prevalence` | PPV moves with it; nothing here estimates it |
| A13 | Test statistics of different hypotheses are jointly Gaussian with one common correlation | `max_critical`, `m_eff` | Block-correlated families lie between the independent and the equicorrelated case; experiment `search` measures one such case |
| A14 | Every individual test holds its level | all PPV and ladder numbers | A test that is oversized by a factor c lowers the likelihood ratio of its grade by c; `replication(bias_z=…)` shows a shared defect |
| A15 | Exploration, reserve and prospective statistics are independent given the truth | `replication`, `ladder`, `split` | Shared defects (point-in-time errors, centring bias, knowledge of the period) replicate; the reserve is then weaker than computed |
| A16 | The effect has the same size in every period unless `persistence` says otherwise | `replication`, `split` | Decay lowers reserve and prospective power in proportion |
| A17 | All configurations that were tried are counted | `discovery` | `uncounted_fwer` (A18): ten times more tried than declared turns 10% into 63% |
| A18 | Candidates in a pooled test have Sharpe-equal true members and one average correlation | `pooled_ncp`, `count_test` | Unequal effects favour weighted composites; correlation among false candidates does not bias the pooled test but lowers its power |
| A19 | Group-sequential boundaries: Gaussian statistics with independent increments, information proportional to calendar time | `gs_bounds`, `gs_operating` | Measured in experiment `sequential`: dependence between batches inflates the level |
| A20 | Anytime-valid normal mixture: independent N(0, 1) increments (plug-in variance), or conditionally symmetric increments (self-normalised) | `mixture_log_e`, designs `mix_plugin`, `mix_selfnorm` | Skewed or dependent batch sums can exceed the level; measured in `sequential` |
| A21 | A state rule's state outlasts its holding period | `state_gap`, table A7 | A shorter-lived state has a smaller gap per decision at the same Sharpe; `signal_gap` gives the AR(1) case |
| A22 | Decline probabilities from a driftless Gaussian walk | `drawdown_probability` | Heavy tails and clustering raise the base rate of large declines |
| A23 | Reserve boundary 2024-01-01 (proposed), activation 2026-12-01 (planning value, not decided) | `DOMAINS`, `domain_rows`, tables A20–A21 | Every later activation lengthens the reserve by the same number of days |
| A24 | Domain start dates are the documented coverage in `DATA.md` at `ae7d4a4` | `DOMAINS` | Coverage is not eligibility; a domain with unverified point-in-time status has less usable history |
| A25 | Missing bars arrive independently, alone or in runs of a fixed mean length | `retained_decisions` | Missingness related to volatility removes the most informative bars |
| A26 | Triage thresholds: plausible ideal timing Sharpe up to 1.0 (PLAN-01 §11.2), confirmable at 80% power, descriptive below 20% or under 12 episodes | `triage` | Proposals for the owner; changing them moves questions between classes |
