# Decision evaluation (DEC-01)

**Status.** Development proposal under PLAN-01, wave 1. Synthetic data only. Nothing here is
market evidence, an authorised study, an investment recommendation or an owner preference.
Policy v6 stays the active policy; DECISION-PILOT-v1 and the journals are not changed or read.
Code: `lab/decision.py`. Tests: `tests/test_lab_decision*.py`. Handoff and exact commands:
`docs/lab/handoffs/DEC-01.md`.

Every numeric grid in the code and in this document (deferral lengths, terminal dates,
fractions, thresholds, drifts) is **illustrative**. The owner has supplied no horizon, fraction,
minimum useful effect or risk limit (PLAN-01 O-10), so nothing is ranked and no optimum is
computed.

All three milestones are complete (M1 definitions and identities, M2 evaluation on synthetic
worlds, M3 claim ceilings and contract proposal). Results that feed the tables are committed
as JSON in `docs/lab/results/dec01/` with the hash of the code that produced them.

## 1. Objects

### 1.1 Decision problem

A decision problem fixes everything two purchase schedules must share to be comparable:

| Field | Meaning |
|---|---|
| `schema` | `btc-lab/decision-problem/0` (proposal). |
| `parameters` | `illustrative`, or `owner` together with `owner_dated`. A problem without this label is rejected, so an invented number cannot pass as an owner preference. |
| `budget` | Capital available for this purchase, in the numéraire. Default 1 (results are per unit of budget; no personal amount is needed). |
| `execution_lag` | Bars from the decision to the first executable close. At least 1, as in contract v1. |
| `deadline` | Last offset at which any schedule may buy. Offsets count bars after the first executable close. |
| `terminal` | Common terminal offsets, each at or after the deadline. The first is primary. |
| `fee_bps`, `fee_bps_at` | Proportional fee paid inside the budget at each purchase, with optional per-offset values (the pilot's *f0*, *f7*). |
| `cash_yield` | Log yield per bar on cash that has not been deployed. |
| `schedules` | Named lists of `[offset, fraction]`. Fractions summing to less than one leave a **cash reserve until the terminal date**; an empty list is "all cash". |
| `default` | The schedule every value is measured against. It is stated, never inferred. |

`lab.decision.problem` validates and normalises this object and names every defect.

A **policy** maps the information available at the origin to a split of the budget between two
declared schedules: a share *p* ∈ [0, 1] follows `on`, the rest follows `off`. Because
quantities add, a convex combination of schedules is itself a schedule and wealth is linear in
*p*; "buy half now and half later" is the position *p* = 0.5 between "now" and "wait". This is
what a **graded position** means here: a budget share, not a raw score.

### 1.2 Accounting

For origin *i* let *P_j* be the price *j* bars after its first executable close, *B* the
budget, *c* the cash yield, *f_o* the fee at offset *o* and *w_o* the fraction bought there.

- BTC held at the end: *Q = B Σ_o w_o e^{c·o} (1 − f_o) / P_o* (cash earmarked for a later
  tranche earns the yield until it is spent).
- Wealth at terminal offset *T*: *W_T = Q·P_T + B (1 − Σ_o w_o) e^{c·T}*.
- Mark-to-market path: wealth before and after the purchases at each observed offset.
  `worst_loss` is the lowest mark against the budget; `max_drawdown` is the largest fall of the
  marks from their running peak. Both are extremes over the observed marks, not over a
  continuous path, as the pilot card specifies.

A path with a missing price at an offset that is needed is not usable; the origin is excluded
and counted (`excluded_missing_price`). Nothing is interpolated or substituted.

### 1.3 DECISION-PILOT-v1 as an instance

`PILOT_V1` is the pilot's problem: budget 100, entries at offsets 0 and 7, terminals 28 and 90,
zero cash yield, schedules 100/0, 0/100 and 50/50, default "now". `pilot_v1(P0, P7, PT)`
reproduces the card's arithmetic with marks at those three points only. The normalised example
of `DECISION_PILOT.md` §2 is reproduced exactly (test `PilotTest`), as are the card's formulas
*q0 = B(1 − f0)/P0*, *q7 = B(1 − f7)/P7*, *q50 = (q0 + q7)/2* on random synthetic prices with
unequal fees. This is a consistency check of arithmetic; the card and its records are untouched.

## 2. Identities

All four are algebraic and hold exactly in tests (tolerance 1e-12).

**I1 — Deferral identity.** If two schedules are both fully deployed by the deadline *D*, their
wealth ratio at any common terminal date is their BTC ratio and depends only on prices in
[0, *D*]:

*W_T(s) / W_T(now) = Q(s) / Q(now) = Σ_o w_o e^{c·o} · (1 − f_o)/(1 − f_0) · P_0 / P_o.*

For a single deferral to offset *k* with equal fees, *log(W(wait)/W(now)) = c·k − y*, where *y*
is the *k*-bar forward log return from the first executable close. "Wait or buy" is therefore a
statement about the next *k*-bar return and nothing else. This is the general form of policy
v6's statement that the terminal ranking of the pilot's timing policies is fixed by BTC
quantity at day 7. It fails as soon as a schedule keeps a reserve: then *P_T* matters.

**I2 — Value = skill + static (+ mix).** Let *R_on*, *R_off* be each schedule's terminal wealth
divided by the default's, per origin, and *p* the share following `on`.

- *Ratio form.* With *a = R_on − 1*, *b = R_off − 1*:
  mean(*p·a + (1 − p)·b*) = cov(*p*, *a − b*) + [*p̄·ā + (1 − p̄)·b̄*], for any graded *p*.
- *Log form.* With *a = log R_on*, *b = log R_off*:
  mean(log(*p·R_on + (1 − p)·R_off*)) = cov(*p*, *a − b*) + [*p̄·ā + (1 − p̄)·b̄*] + mix,
  where mix = mean(log(*p R_on + (1 − p) R_off*) − *p·a* − (1 − *p*)·*b*) ≥ 0, and mix = 0 for
  an all-or-nothing position.

The covariance is **skill**. The bracket is **static**: what the average split earns from the
two schedules whatever the timing. **mix** is the gain, in log units only, from holding both
schedules at once (their quantities are averaged, and the log of an average exceeds the
average of logs).

**I3 — The engine's statistic is the log-form skill.** For the canonical deferral (`on`: all
now; `off`: all at offset *k*; default: now; contract-v1 target `forward_log_return` with
horizon *k* and the same execution lag; exposure-matched baseline) with the engine's position
as *p*:

- skill (log form) = `timing_cov`, exactly;
- static = −(1 − exposure) · (mean *k*-bar log return − *c·k*) = **minus the drift cost**;
- value against buying now = `timing_cov` − (1 − exposure) · (mean *y* − *c·k*) + mix.

So the existing engine already measures the skill of a "buy now or wait" rule, and it does not
measure its value: the difference is the drift cost, which the exposure-matched baseline
removes by construction. Tested on the engine's own arrays for a threshold rule and for a
graded position (`EngineBridgeTest`).

**I4 — Break-even drift.** Shift every log return in the windows by δ per bar, holding the
policy's decisions fixed, and let δ\* be the shift at which the value against the default is
zero. The break-even drift is the sample's per-bar drift plus δ\*. For the canonical deferral
in log form with an all-or-nothing position,

*μ\* = c + skill / ((1 − exposure) · k)*,

which does not depend on the sample's own drift at all. In words: the rule beats buying at
once only if the market's future log drift per bar stays below the cash yield plus the rule's
skill per deferred bar. For graded positions and for the ratio form δ\* is found numerically;
re-pricing the data by δ\* gives a value of zero to 1e-10 in tests.

**I5 — A fixed fraction only scales.** With zero cash yield, deploying a fraction φ at once and
holding the rest in cash gives *W_j(φ)/B − 1 = φ · (W_j(1)/B − 1)* at every mark. Terminal
wealth and worst loss are linear in φ. Maximum drawdown from the running peak is not linear,
but is never worse than at φ = 1. The fraction adds no information of its own: the data
determine the φ = 1 distribution, and choosing φ is a statement of tolerance the owner has not
made.

## 3. The three reported quantities

They are reported side by side and never merged into a score.

### 3.1 Skill

*Does the policy's split covary with the outcome spread of its two schedules beyond what its
average split explains?* Skill is cov(*p*, *x_on − x_off*). It is zero for any policy that
ignores information, positive or negative drift alike, and it is the only one of the three
that history can estimate without an assumption about future drift.

Two cautions:

1. The sample covariance centres positions and outcomes at their sample means. For a rule that
   does not read the price this costs an O(1/n) bias with a known closed form (measured in
   §6.4). For a price-derived rule it is the probe-A defect of PLAN-01 §2.3: the sample skill
   is biased even when the population skill is zero (measured in §6.4 and §7.4). Admissibility
   of the series is STAT-01's decision.
2. In the ratio form, skill is not zero under "expected log returns are unpredictable" when
   volatility is predictable, because the outcome *e^{−y}* is convex in the return. This
   follows from the algebra and was not measured here. The log form does not have this
   problem; it is the form the engine tests.

### 3.2 Value against a stated default, and the break-even drift

*What did, or would, the policy earn against the default on equal capital and a common terminal
date, fees and cash yield included?* By I2 this is skill plus static plus mix, and static is
minus the drift cost of the capital the policy keeps out of the market.

**The log form is primary; the ratio form is always reported beside it.** The per-origin object
is unambiguous: the terminal wealth ratio *R* (for fully deployed schedules also the BTC
ratio). What is not unambiguous is its average over origins:

| Property | Log form, mean(log *R*) | Ratio form, mean(*R*) − 1 |
|---|---|---|
| Value of A against B equals minus value of B against A | Yes | No. If waiting halves or doubles the quantity with equal chance, waiting "beats" buying now by 25% **and** buying now "beats" waiting by 25% (test `test_log_value_is_antisymmetric...`) |
| Skill is zero when expected log returns are unpredictable | Yes | Not if volatility is predictable (by derivation; not measured here) |
| Population mean exists under heavy-tailed log returns | Whenever returns have a mean | Not for Student-t log returns: E[*e^{−y}*] is infinite |
| Decomposition | skill + static + mix; mix = 0 for all-or-nothing | skill + static, any graded position |
| Is the engine's `timing_cov` | Yes (I3) | No |

Neither form is a utility. The mean log ratio is the log of the geometric-mean advantage and
behaves like a risk-averse summary; the mean ratio is risk-neutral in units of the default's
wealth. A third summary, the mean terminal wealth difference per unit of budget, is
risk-neutral in the numéraire and depends on the terminal date. **They can disagree in sign
for the same data**, and the reading flags it (`sign_depends_on_summary`).

They also give three different answers to "what does waiting cost when the rule has no skill?".
For independent Gaussian log returns with log drift μ and volatility σ per bar, deferring the
whole purchase by *k* bars has expected value

| Summary | Expected value of waiting against buying now | Waiting pays when the log drift is below |
|---|---|---|
| Mean log ratio | (*c − μ*)·*k* | *c* |
| Mean ratio (expected BTC quantity relative to buying now) | exp((*c − μ + σ²/2*)·*k*) − 1 | *c + σ²/2* |
| Mean terminal wealth difference per unit budget, terminal *T* | (1 − *f*)·(e^{*c·k + m(T−k)*} − e^{*m·T*}), *m = μ + σ²/2* | *c − σ²/2* |

At an illustrative σ of 3% a day, σ²/2 is 16% a year, so the three break-even drifts span 33
percentage points a year. "The drift cost" is therefore not one number until the summary is
stated, and choosing the summary is a preference the owner has not expressed. The lab reports
the log form as its primary estimand for the statistical reasons in the table, shows the other
forms beside it, and does not present any of them as the owner's objective.

**Value is reported as a break-even drift, not as a forecast.** The static term contains the
market's drift over the evaluation sample. Its standard error is σ/√*n* per bar whatever the
rule; at σ = 3% a day and twelve years of daily bars that is ±16% a year (one standard error).
History does not determine the future drift, so a point estimate of value would mostly be a
restatement of the sample's drift. The reading therefore gives (a) the realised value in the
sample, labelled as such, (b) the skill with the engine's interval, and (c) the break-even
drift μ\* with the interval the skill implies. A statement that a rule *improves a purchase*
is a statement that future drift will be below μ\*; the lab can estimate μ\*, not whether that
holds.

### 3.3 Path risk

Distributions over origins, at fixed illustrative quantiles, of terminal wealth, worst loss
against the budget, maximum drawdown from the running peak, and the number of bars until wealth
is first back at the budget (Kaplan–Meier, censored at the terminal date, at the end of the
data or at the first missing bar). `deployment` tabulates these across the illustrative
fractions of I5. Nothing is ranked. No scoring rule or test is attached to path risk in this
task; see §5.

## 4. D2 and D3 as distribution and risk-forecast problems

Neither question has a "right action" the data could score. Both have a forecast that can be
scored: what the distribution of outcomes looks like from a given state.

**D2 — how much to deploy in a deep decline.** By I5 the fraction is not an unknown of the
data. What the data can inform is the conditional distribution, at the origins in question, of

- the worst log move from the entry price within the horizon (the engine's
  `forward_min_return`),
- the endpoint log return,
- the event "further decline of 15% or more" (illustrative threshold),
- the time until the price or the wealth is back at a stated level, with censoring.

A forecaster issues quantiles (10%, 50%, 90%, as the RISK journal does), a predictive sample,
or an event probability. `deployment` then turns the φ = 1 distribution into the table across
illustrative fractions by pure arithmetic. If the owner ever states a loss limit and a
confidence level, the largest fraction consistent with them follows from the same arithmetic;
until then the lab reports the trade-off and stops.

**D3 — is a recovery or a change of regime credible.** A dated, observable event (the regime
*h* bars ahead; a decline or recovery through a level within *h* bars) with a probability
forecast, and distribution forecasts at each horizon. There is no trigger: a probability is
evaluated over many issued forecasts, by calibration and resolution, never on one case.

**Scoring rules** (lower is better; all proper, i.e. minimised in expectation by the true
distribution; tested in `ScoringTest`):

| Forecast | Rule | Function |
|---|---|---|
| A quantile at level τ | Pinball loss | `pinball` |
| A predictive sample | Continuous ranked probability score | `crps_sample` |
| An event probability | Brier score; log score | `brier`, `log_score` |
| Calibration against resolution | Murphy decomposition, exact over distinct forecast values | `murphy` |

**Skill** of a forecast is the mean score of a reference minus its own. The reference here is
the expanding empirical distribution of labels that have already matured (`expanding`), the
same kind of baseline as the RISK journal's empirical references. The journals themselves are
not read or changed. `expanding` also provides the simplest conditional forecaster: the same
empirical distribution restricted to earlier rows in the current state.

**Not supported.** No proper scoring rule for censored recovery-time forecasts is implemented;
recovery time is descriptive (Kaplan–Meier). No rule turns a forecast into a deployment
fraction.

## 5. Estimands and the series each one yields

DEC-01 defines the estimand and its series. Whether a series is admissible for inference is
STAT-01's decision; nothing below is a new method.

| # | Estimand | Series | Form | Notes |
|---|---|---|---|---|
| E1 | Skill of a canonical deferral (log form) | `engine.differential(n, series)`: one term per bar, *w[s]·(r[s] − r̄)* | `per_bar_tranche_series`, purge gap 0 | The engine's existing path. `skill_series` returns it unchanged; its sum is *n* × skill. Subject to probe A for price-derived rules (§6.4, §7.4). |
| E2 | Value at a stated drift μ₀ (log form, all-or-nothing) | The E1 series; the null value is the hurdle (1 − exposure)·(μ₀ − *c*)·*k* instead of zero (`hurdle`, `skill_test`) | Same as E1 | "Value is positive if drift is μ₀" is "skill exceeds the hurdle". Equivalent to reading the break-even drift interval. No new series and no new test: the engine's t-statistic with a shifted null value. |
| E3 | Skill of any other policy (graded position in log form, split or reserve schedules) | Per-decision products of centred position and centred log outcome spread | `per_decision_purged`, purge gap = overlap of the windows | Not additive over bars. Not a measured inference path at B1. |
| E4 | Realised value in the sample | Per-decision log wealth ratio | Per-decision, overlapping | Descriptive. Its mean contains the sample's drift, so a test of it is mostly a test of whether the market rose. Not proposed for inference. |
| E5 | Path-risk differences between schedules (worst loss, drawdown, time to recovery) | Per-decision path statistics | Per-decision, overlap = terminal − 1 bars | Path-dependent, heavily overlapping, censored. No admitted method; descriptive only. Same class as `forward_min_return`, which PLAN-01 lists as unmeasured. |
| E6 | Forecast skill for D2/D3 (§4) | Per-decision score of the reference minus score of the forecast | Per-decision, purge gap = label overlap (horizon − 1 rows) | A loss differential. §7.5 uses the engine's batch-means t-test on it only to size the ceiling; that use is not an admitted method. |

One estimator is worth naming because it is unbiased where the centred one is not. With the
true drift μ known, mean((1 − *p_t*)·(μ·*k* − *y_t*)) has expectation equal to the population
skill for **any** rule decided before the window, price-derived or not. It needs the true
drift, so it exists only on synthetic worlds; there it is the yardstick for the centring bias
(`drift_free_value`, `skill_true_drift`). It is the "true-drift centring" of the lab's existing
centring diagnostic, not a proposal for market data.

## 6. Evaluation on synthetic worlds

Tables rendered from the committed JSON are in Appendix A. Command, seeds and code hash are in
the handoff.

### 6.1 Design

- **Worlds.** `lab.worlds` at B1, unmodified: `null_iid` (Gaussian), `null_garch` (volatility
  clustering, Student-t shocks), `linear` (planted effect of feature `f2`, daily
  signal-to-noise β). `lab.decision.make`: `regime` (observable two-state regime setting drift
  and volatility; closed forms) and `regime_null` (same kind of regime, no effect on prices).
  All parameters are illustrative.
- **Rules.** Buy now when `f2` > 0, otherwise wait *k* bars; buy now in the calm regime,
  otherwise wait; and one price-derived rule (buy now when the 30-bar log return is below −15%).
- **Truth.** Closed forms for the population skill, for the exact expectation of the sample
  covariance (population value minus the centring term), for the value in each summary under
  Gaussian independence, and for the Brier and log skill of the true regime forecast.
- **Seeds.** Development seeds from 104 000 000 (tests, self-check, debugging); reporting seeds
  from 104 500 000 (committed tables). Nothing in the module is fitted, so there was no tuning
  run. Cells, rules, grids and the acceptance rule were written before the first reporting run.
  The reporting runs were executed twice, before and after a change that touched only table
  rendering and two helper functions; the numbers were identical, and no method, parameter,
  cell or criterion was changed after the first reporting run.
- **Acceptance rule, fixed before any simulation.** A measured mean is "within Monte Carlo
  error" of its closed form when no comparison in the run rejects at a familywise 1% level
  (Bonferroni over the run's exact comparisons: 47 here, |z| ≤ 3.70). The comparisons are not
  independent (cells share worlds), which makes the bound conservative.
- **Size of the run.** 2 000 worlds of 3 200 bars per D1 cell; 400 per D2/D3 cell.

### 6.2 Result: all 47 exact comparisons are within Monte Carlo error

The largest |z| is 1.41. Values below are basis points of budget per decision, mean [95%
interval], closed form in brackets.

**Null worlds (acceptance c).** Skill is zero and value equals minus the drift cost:

| Cell | Skill | Value against buying now | Minus the drift cost |
|---|---|---|---|
| `null_iid`, *k* = 7 | −0.28 [−0.92, +0.37] | −17.89 [−18.93, −16.85] | −17.50 |
| `null_iid`, *k* = 7, cash yield 0.1% a bar | −0.28 [−0.92, +0.37] | +17.07 [+16.04, +18.11] | +17.50 |
| `null_garch`, *k* = 7 | +0.01 [−0.63, +0.66] | −16.92 [−17.93, −15.90] | −17.50 |
| `null_garch`, *k* = 28 | +0.41 [−1.42, +2.24] | −67.38 [−71.04, −63.71] | −70.00 |
| `regime_null`, *k* = 7 | −0.08 [−0.84, +0.67] | −10.29 [−11.21, −9.36] | −10.00 |

When the cash yield exceeds the drift, waiting pays without any skill (second row): the sign
of a no-skill deferral is the sign of yield minus drift.

**Planted worlds (acceptance d).** The planted value is recovered:

| Cell | Skill (expected sample value) | Value (closed form) |
|---|---|---|
| `linear`, β = 0.02, *k* = 7 | +12.37 [+11.72, +13.03] (+12.39) | **−4.95** [−6.01, −3.89] (−5.01) |
| `linear`, β = 0.06, *k* = 7 | +37.14 [+36.48, +37.80] (+37.17) | +20.03 [+18.95, +21.12] (+19.96) |
| `linear`, β = 0.06, *k* = 28 | +67.26 [+65.21, +69.31] (+66.85) | −0.93 [−5.08, +3.21] (−1.95) |
| `regime`, *k* = 7 | +40.91 [+39.88, +41.94] (+41.08) | +31.70 [+30.28, +33.13] (+31.95) |
| `regime`, *k* = 28 | +115.38 [+111.91, +118.85] (+116.46) | +78.62 [+73.68, +83.57] (+79.96) |

The first row is PLAN-01's failure mode 11 made concrete: a real, correctly measured
relationship (skill +12.4 bp per decision) whose rule loses to buying at once (−5.0 bp) because
the world drifts at 18% a year and the rule's break-even drift is 13% a year. The third row
shows the same rule family at a longer deferral: more skill per decision, and all of it spent
on the drift cost.

### 6.3 The three summaries of a no-skill deferral, measured

`null_iid`, *k* = 7, always-or-never rule with a deferred share of one half:

| Summary | Cash yield 0 | Cash yield 0.1% a bar |
|---|---|---|
| Mean log ratio | −17.89 (−17.50) | +17.07 (+17.50) |
| Mean ratio − 1 | −2.15 (−1.75) | +32.92 (+33.36) |
| Mean terminal wealth difference per unit budget, terminal 28 | −34.44 (−34.03) | +1.37 (+1.80) |
| Static half-and-half split, mean log ratio | −9.73 (−9.62) | +25.27 (+25.38) |

The closed forms of §3.2 hold. On the same data the cost of waiting is 18, 2 or 34 bp
depending on the summary. The last row shows the mix term: always waiting loses 35 bp in log
terms, so half of it would be 17.5 bp, but half-and-half loses only 9.6 bp, because in log
units holding both entry prices is worth something by itself.

### 6.4 Centring bias, and a price-derived rule under the null

- The sample skill of a rule that does not read the price falls short of the population skill
  by the closed-form centring term: 37.17 against 37.46 (`linear`, β = 0.06, *k* = 7), 66.85
  against 68.05 (*k* = 28), 116.46 against 119.96 (`regime`, *k* = 28). The measured means match
  the expected sample values, and the true-drift estimator matches the population values
  (Appendix A, `drift_free_value`). The shortfall is 1–3% here and grows with the horizon and
  with the persistence of the rule.
- For the price-derived "dip" rule on `null_garch` the true-drift estimator is unbiased
  (+0.79 [−0.63, +2.21] against 0), the centred sample skill is +0.49 [−0.07, +1.05], and the
  engine's one-sided 5% test of skill rejects in **8.2% [7.0, 9.4]** of null worlds, against
  4.5–5.5% for the rules that do not read the price. This is probe A again, seen through a
  decision rule. Acceptance (c) is therefore claimed for the rules that do not read the price
  and explicitly **not** for price-derived rules; §7.4 shows the same defect at full size.

### 6.5 D2/D3 forecast scores

Score differences are reference minus forecast, times 1e4; positive means the forecast is
better.

- **Closed forms recovered (D3).** The true regime probability against the true base rate:
  Brier skill 1 246.7 [1 225.3, 1 268.2] against 1 239.3 at 7 bars and 281.0 [267.1, 294.9]
  against 277.6 at 28 bars; log skill likewise (Appendix A). Identical in law on `regime_null`,
  whose regime path follows the same chain.
- **Planted risk predictability is found (D2).** On `regime`, the regime-conditional empirical
  forecast beats the reference on every score: worst-move pinball +11.63 [+11.25, +12.00]
  (7 bars) and +18.57 [+17.54, +19.61] (28 bars); Brier for "further decline of 15% or more"
  +35.73 and +165.47; the true model does better still (+14.71 and +29.44).
- **No skill where none exists.** On `regime_null` the conditional forecast scores slightly
  *worse* than the reference (−0.32 and −1.72): conditioning on an uninformative state costs
  estimation noise, and a proper score shows it.
- **A caution the null world exposes.** On `regime_null` the true model still beats the
  empirical reference (+0.49 and +3.50), although the state carries no information. The gain
  is the reference's estimation error, not knowledge of the state. A forecast must be compared
  with a reference built from the same information and the same amount of data, or "skill"
  measures sample size.
- **Overconfidence is penalised.** Halving the spread of the true quantiles worsens the score
  in every cell (+14.9 to +30.9).

### 6.6 What these results do not show

They show that the definitions are computed correctly and that planted truths are recovered.
They do not show that any such effect exists in the Bitcoin market, that the illustrative
parameters resemble it, or that any rule is worth using.

## 7. Claim ceilings

What follows quantifies PLAN-01 §4.10 on synthetic worlds. Tables are in Appendix B. Every row
is a **best case**: one prespecified rule, built on the truly informative feature, no search and
no selection adjustment, the regime observed without error. Real ceilings are lower.

### 7.1 Drift: value cannot be established without an assumption

The standard error of an annualised log drift estimated from *n* daily bars is σ·365/√*n*: at
σ = 3% a day, 28.7% a year from four years of data, 20.3% from eight, 16.5% from twelve. The
static term of any policy's value is proportional to that drift. No amount of care about the
rule changes this: the realised value of waiting in a sample is known only to within a
multiple of that error, and the future drift is not determined by the sample at all. Hence
value is reported as a break-even drift.

### 7.2 Episodes available (synthetic)

Median [5%, 95%] over 1 000 worlds, illustrative states: "trend" is a close above its 200-bar
mean; "dip in trend" adds a 30-bar log return below −10%; a "deep drawdown" is a close at least
50% below the running maximum, counted as distinct peaks.

| Sample | Non-overlapping 7 / 28 / 90-bar windows | Trend entries | Dip-in-trend entries | Deep-drawdown episodes |
|---|---|---|---|---|
| 4 years | 208 / 52 / 16 | 20–22 [9, 37] | 14–15 [6, 25] | 1 [0, 2]; none at all in 11–24% of worlds |
| 8 years | 417 / 104 / 32 | 44–48 [27, 70] | 30–33 [18, 48] | 2 [1, 4] |
| 12 years | 625 / 156 / 48 | 69–74 [47, 100] | 46–51 [31, 70] | 2–3 [1, 5] |

Entries are not independent observations (dips cluster inside one trend), so these are upper
bounds on the evidence. **The counts are properties of the synthetic worlds, whose volatility
and regime lengths are illustrative. The number of episodes in Bitcoin's history is not
computed here** (no real prices in this task); it belongs to the registered descriptive studies.

### 7.3 Timing at one to four weeks: skill is hard, value is harder

Rejection rate of the engine's one-sided 5% test on the `linear` world, 1 000 worlds per row.
"d" is an illustrative drift above the cash yield; d = 0 is the test of skill, and d > 0 the
test that the rule has positive value against buying at once if the drift is d.

| Daily signal-to-noise (true break-even drift at *k* = 7) | Rows | Skill, d = 0 | Value at d = 10% a year | Value at d = 20% a year |
|---|---|---|---|---|
| 0 (no effect) | 2 500 / 4 000 | 5.7% / 4.0% | 1.8% / 0.9% | 0.4% / 0.4% |
| 0.02 (13% a year) | 2 500 / 4 000 | 18.1% / 22.5% | 7.2% / 6.7% | 2.9% / 1.4% |
| 0.03 (20% a year) | 2 500 / 4 000 | 30.7% / 38.8% | 13.6% / 14.6% | 5.4% / 3.7% |
| 0.06 (39% a year) | 2 500 / 4 000 | 71.3% / 85.9% | 52.8% / 66.4% | 29.7% / 36.2% |

At *k* = 28 the skill test has less power (11–53%; Appendix B). The median minimum detectable
effect at 80% power, expressed as a break-even drift, is 48% a year (2 500 rows, *k* = 7), 38%
(4 000 rows, *k* = 7), 34% and 27% at *k* = 28. In words: with seven to eleven years of daily
data, a prespecified deferral rule is reliably detected only if it is worth roughly 30–50% a
year of drift, and a rule with a real but ordinary effect will usually be reported as
"inconclusive". Showing that it beats buying at once at a drift of 20% a year above cash is out
of reach except for the strongest planted effect. The *k* = 28 figures (11.0–13.6%, 17.1–20.5%
and 39.0–53.0% for the three effect sizes) agree with probe E of PLAN-01 (12.7–15.2%,
17.8–21.3%, 37.0–49.0%).

### 7.4 State rules with few episodes: no power, and a bias in the wrong direction

Twelve years of daily bars, *k* = 28, 1 000 worlds per row. "True skill" is the unbiased
true-drift estimate; "sample skill" is what the engine reports. Basis points per decision.

| World | Rule: buy now unless… | Episodes | True skill | Mean sample skill | Rejected as favourable | Rejected as unfavourable |
|---|---|---|---|---|---|---|
| `regime_null` | turbulent regime | 32 [24, 39] | −1.43 [−5.54, +2.68] | −0.59 [−3.89, +2.72] | 6.5% [5.1, 8.2] | 5.5% [4.2, 7.1] |
| `regime_null` | close below its 200-bar mean | 80 [56, 106] | +1.50 [−3.38, +6.37] | −6.34 [−9.91, −2.77] | 3.1% [2.2, 4.4] | 7.2% [5.8, 9.0] |
| `regime_null` | in a deep drawdown | 3 [1, 5] | −0.85 [−5.61, +3.92] | **−22.25** [−25.53, −18.97] | 2.3% [1.5, 3.4] | **13.9%** [11.9, 16.2] |
| `regime` | turbulent regime | 31 [24, 39] | +117.89 [+111.79, +123.99] | +115.37 [+111.18, +119.55] | 53.4% [50.3, 56.5] | 0.0% [0.0, 0.4] |
| `regime` | close below its 200-bar mean | 69 [47, 93] | +16.75 [+11.07, +22.42] | +5.74 [+2.01, +9.46] | 4.3% [3.2, 5.7] | 5.4% [4.2, 7.0] |
| `regime` | in a deep drawdown | 3 [1, 5] | **+10.76** [+5.29, +16.23] | **−18.04** [−21.42, −14.66] | 2.5% [1.7, 3.7] | 11.5% [9.7, 13.6] |

- An observable regime with a large planted effect and about thirty episodes is detected half
  the time.
- A trend rule with a true skill of +17 bp is detected no more often than chance (4.3%), and
  two thirds of its effect is removed by the centring bias.
- For the deep-drawdown rule the sample skill has the **wrong sign on average**. In the world
  where waiting during a deep drawdown truly helps (+10.8 bp), the engine reports −18.0 bp and
  rejects in the wrong direction 11.5% of the time and in the right direction 2.5%. In the
  world where it makes no difference, "waiting hurts", that is "buying the deep drawdown
  helps", is declared in 13.9% of worlds at a nominal 5%.

So the ceiling for deep drawdowns is stricter than "no test has power". With the present
estimator a sample-centred skill for a price-derived state rule should not be reported even as
a point estimate. That is STAT-01's defect to correct; DEC-01 only measures its size on
decision rules.

### 7.5 Risk forecasts: confirmable within months only at short horizons

Rejection rate of the one-sided 5% batch-means test that the regime-conditional quantile
forecast of the worst move scores better than the reference, after *N* daily prospective
forecasts following 1 500 training bars; 500 worlds per row. The planted effect is large
(volatility 2% against 5% a day, regime observed).

| Horizon of the forecast | Relative skill | *N* = 180 | *N* = 365 | *N* = 730 |
|---|---|---|---|---|
| 1 bar | 5.7% | 48.0% [43.7, 52.4] | 86.2% [82.9, 88.9] | 98.0% [96.4, 98.9] |
| 7 bars | 9.2% | 23.8% [20.3, 27.7] | 39.4% [35.2, 43.7] | 66.2% [61.9, 70.2] |
| 28 bars | 7.4% | 20.4% [17.1, 24.2] | 17.2% [14.1, 20.8] | 22.4% [19.0, 26.3] |

On `regime_null` the same test rejects in 1.2–5.0% of worlds (Appendix B): it is conservative,
because a conditional forecast with no information scores slightly worse than the reference.

PLAN-01 §4.10 gives risk-state questions the ceiling "prospectively confirmable within
months". On these worlds that holds for forecasts a day ahead; a week ahead, power reaches 66%
only after two years; and at 28 bars it stays near 20% from six months to two years. The
decision horizons of D2 and D3 are 28 and 90 days. Two qualifications: the test is the
engine's batch-means test, used here on a loss differential for which it has not been
admitted, and a method with more power may exist (STAT-01, CONF-01); and 90-bar horizons were
not run.

### 7.6 Ceilings by question, as measured

| Question | PLAN-01 §4.10 ceiling | Measured here (synthetic, best case) | Reading |
|---|---|---|---|
| Risk state | Prospectively confirmable within months | 1-bar forecasts: 86% power in a year. 28-bar forecasts: about 20% after two years | Confirmable within months only for horizons of days. For the 28/90-day horizons of D2/D3: years, with the present test |
| Timing at 1–4 weeks | Exploratory candidates; confirmation only for large effects | Skill: 18–39% power at signal-to-noise 0.02–0.03 (*k* = 7); minimum detectable effect 30–50% a year of drift. Value at 20% drift: about 5% power or less for those effects | Agreed for skill. A claim of *value* additionally needs a stated drift and is out of reach for ordinary effects |
| Trend confirmation and dips within trends | Descriptive base rates and candidates | 69–74 trend entries in twelve years, yet a true +17 bp effect is detected 4% of the time and mostly removed by centring bias | Agreed; and sample skill is biased for these rules |
| Deep drawdowns | Descriptive only; no test has power | 2–3 episodes in twelve years; the engine's skill has the wrong sign on average and rejects in the wrong direction 12–14% of the time | Stricter: descriptive only, and no sample-centred skill estimate should be shown |
| Value of any rule against buying at once | (not listed) | Drift standard error 16.5% a year from twelve years at 3% daily volatility; three summaries differ by 33 points a year | Reported only as a break-even drift under a stated summary |

### 7.7 Cells not completed

- **BENCH-01's market-like worlds** (long-memory volatility, jumps, leverage effect, realistic
  features) do not exist at B1. The ceilings were measured on `lab.worlds` and on the DEC-01
  regime world. `ceilings` takes its worlds through the ICD-C interface and must be re-run on
  BENCH-01's generators after I1; expect lower power.
- **Protected seeds** were not used (they need the owner's key). Reporting seeds are public.
- **90-bar horizons**: not run in the power tables (deferral 7 and 28 bars; risk horizons 1, 7
  and 28 bars).
- **Real episode counts**: not computed, by design.
- **Search and selection**: not included. Every power figure is for one prespecified rule.
- **Size of the E6 test** was measured on `regime_null` only.

## 8. Contract v2 proposal

A written proposal for CORE-02. Nothing below changes `lab/spec.py` or the engine.

### 8.1 What works today, inside contract v1

The decision problem and the policy travel in `extensions["DEC-01"]`, which the engine
ignores and which leaves `compute_id` unchanged (tested):

```json
"extensions": {"DEC-01": {
  "decision": {"schema": "btc-lab/decision-problem/0", "parameters": "illustrative",
               "budget": 1.0, "execution_lag": 1, "deadline": 7, "terminal": [28, 90],
               "fee_bps": 0.0, "fee_bps_at": {}, "cash_yield": 0.0, "default": "now",
               "schedules": {"now": [[0, 1.0]], "wait": [[7, 1.0]],
                             "split": [[0, 0.5], [7, 0.5]]}},
  "policy": {"on": "now", "off": "wait"}}}
```

For the canonical deferral the engine needs no change at all: `reading(n, ds)` is a pure
function of the engine's own output and adds value, break-even drift and the labelled summaries
to a trial whose `timing_cov` is already the skill.

### 8.2 Proposed objects

| Object | Proposal | Why |
|---|---|---|
| `decision` | The problem of §1.1 as a first-class object, validated by `lab.decision.problem`. Part of the compute identity (it changes the numbers) and identified by the digest of its normalised form, so many specs can share one problem. | A value is only defined against a stated default, budget, fee and yield. |
| `policy` | `{"on": schedule, "off": schedule}`; the position is the budget share following `on`. | Makes "buy now, wait or split" one family: a convex combination of two schedules. |
| `position.kind = "share"` | `{"lo": a, "hi": b}`: share = clip((signal − a)/(b − a), 0, 1); reference implementation `lab.decision.share`. A decision spec must be rejected if its position can leave [0, 1]. | Contract v1 has only `threshold` (0/1) and `score` (unbounded). A graded position is a share of a budget, not a score. |
| Reported metrics | Keep `timing_cov` as the primary metric (it is the skill). Add, as reported and never primary: value in log and ratio form with `sign_depends_on_summary`, static and mix terms, break-even drift with the interval the skill implies. | Skill is what history can test; value is what the owner asked; they must stay separate numbers. |
| `evaluation.minimum_useful_effect` | Allow `{"kind": "drift_hurdle", "drift_per_bar": μ₀}`, labelled `illustrative` or `owner` with a date. The engine converts it to the skill hurdle (1 − exposure)·(μ₀ − *c*)·*k*. | Expresses "useful" in the owner's terms (a drift) instead of an arbitrary covariance. |
| `costs` | Purchases only, proportional, inside the budget, with optional per-offset values; `cash_yield` moves into the decision object. | v1's `fee_bps_per_side` assumes a round trip; a purchase decision has no sale. |
| Transform `drawdown` | Depth below the running (or trailing-window) maximum, causal. | D2 states are not expressible with v1 transforms; §7.4 had to add a synthetic derived column. |
| Target for reserve policies | `terminal_log_wealth_ratio` against the default at a stated terminal. | Needed as soon as a schedule keeps cash (I1 no longer applies). Per-decision, overlapping; inadmissible until STAT-01 says otherwise. |
| Forecast specs (D2/D3) | A separate spec kind: label (`forward_min_return`, endpoint return, event with a threshold, regime), forecast form (quantiles, sample, probability), reference forecaster, scoring rule, horizon. The evidence record is the per-decision score differential (E6). | A forecast is not a position. Forcing it into `timing_cov` would lose the calibration information. |
| Episode accounting | Every result for a state-conditioned rule carries rows, entries and distinct episodes (`episodes`). | Rows are not evidence; §7.2 and §7.4. |

No new ledger record kind is requested (ICD-D). A decision reading fits in the body of an
existing trial record.

### 8.3 Open points for CORE-02 and STAT-01

1. Whether `reading` runs inside the engine (recorded with the trial) or stays a pure function
   applied afterwards. The second needs no core change.
2. Which series are admitted: E1 is the engine's; E3, E5 and E6 are unmeasured.
3. A bias-corrected skill for price-derived rules, without which decision rules on trend, dip
   and drawdown states cannot be reported (§7.4).
4. A policy here splits the budget between **two** declared schedules. A map from information
   to an arbitrary schedule is supported by the accounting (`settle` takes one weight row per
   origin) but has no decomposition; it would need its own estimands.

## 9. Questions that cannot be tested, and why

1. **"Is it better to buy now or to wait?"**, asked without a rule. The answer is the sign of
   future drift minus cash yield over the window. History estimates past drift to ±16.5% a
   year (one standard error, twelve years, 3% daily volatility) and does not determine future
   drift. Not testable.
2. **"Does waiting cost anything if I have no information?"** The sign depends on the summary:
   at 3% daily volatility the break-even drift is the cash yield, or 16% a year above it, or
   16% a year below it, for the mean log ratio, the mean BTC ratio and the mean terminal wealth
   respectively. Choosing among them is a preference. Not a statistical question.
3. **"Does rule X improve my purchases?"** Skill can be tested (with the power of §7.3).
   Value can only be stated conditionally: "yes if future drift stays below μ\*". Whether it
   will is question 1.
4. **"How much should I deploy in a deep decline?"** Not a property of the data (I5). The data
   give a distribution; a fraction needs a tolerance, and none has been stated. The lab reports
   the trade-off and computes no optimum.
5. **"Is buying a deep drawdown better than waiting?"** Two or three episodes in twelve
   synthetic years; the available estimator is biased toward the wrong sign and the test
   rejects in the wrong direction more often than in the right one (§7.4). Descriptive only.
6. **"Is this recovery, or this change of regime, credible?"**, for the case at hand. A
   probability cannot be verified on one event. What can be checked is the calibration of many
   forecasts, and for 28-bar risk forecasts that took more than two years in the best case
   (§7.5).
7. **"Which schedule is best?"** Ranking needs a criterion over terminal wealth and path risk
   together. None has been given, and the two neutral-looking averages disagree (§3.2).
8. **Differences in path risk between schedules** (drawdown, time to recovery). Describable as
   distributions; no admitted inference method for overlapping, path-dependent, censored
   outcomes (E5).
9. **Whether effects of the planted sizes exist in the Bitcoin market.** Unknown. A synthetic
   world answers what a method would find if they did.
10. **Real execution**: fees, spread, slippage and tax enter as stated inputs. Nothing here
    tests them.

## 10. Assumptions, unsupported methods and disagreements with the plan

**Unvalidated assumptions.**

- The break-even drift holds the policy's decisions and its skill fixed while the drift is
  shifted. Exact for rules that do not read the price; first-order otherwise.
- The closed forms for the ratio and wealth summaries assume independent Gaussian log returns.
  Under heavy tails the population mean of the ratio form need not exist; only the log form is
  claimed in general.
- All world parameters are illustrative: 3% daily volatility, 0.05% daily drift, regimes of
  100 and 40 bars, volatility 2% against 5%, and an **observed** regime. Real regimes are
  inferred, with error.
- Daily bars, 365 a year, execution at the close, proportional fees, no slippage.
- The batch-means t-test on forecast score differentials (§7.5) is not an admitted method; its
  size was checked on one null world only.
- The "true model" forecasts come from 20 000 simulated paths per regime, thinned to 2 000 for
  the CRPS.
- Monte Carlo comparisons use a normal approximation for means over 400–2 000 worlds.

**Unsupported methods.** Scoring of censored recovery-time forecasts; inference on path risk
(E5), on graded or reserve policies (E3) and on forecast skill (E6); policies over more than
two schedules; sale decisions; any optimisation over schedules or fractions.

**Disagreements with PLAN-01, and deviations.**

1. *"Value against buying at once equals minus the drift cost."* True, and tested, but "the
   drift cost" is three different numbers until the summary is fixed (§3.2, §6.3). The plan
   treats it as one.
2. *Acceptance (c), "skill is zero on null worlds".* True in population. The engine's sample
   skill is not centred at zero for price-derived rules, and its test over-rejects (8.2% at
   *k* = 7; 13.9% in the wrong direction for a drawdown rule at *k* = 28). Acceptance is
   claimed for rules that do not read the price; the uncentred value estimator is unbiased in
   every null cell, price-derived included.
3. *Ceiling for risk-state questions.* "Within months" holds at a one-day horizon, not at the
   28-day horizon of D2/D3 (§7.5).
4. *Ceiling for deep drawdowns.* Stricter than the plan: the estimate itself is misleading,
   not merely underpowered (§7.4).
5. *"Episodes available".* Quantified on synthetic worlds only. Real counts need real prices,
   which this assignment excludes.
6. *"Market-like synthetic worlds".* BENCH-01's do not exist at B1 (§7.7).
7. *File ownership.* §6.2 of the plan gives DEC-01 no results directory, while §6.4 requires
   results as committed JSON. They are in `docs/lab/results/dec01/`, following the pattern of
   the other tasks. No file owned by another task is touched.
8. *Module size.* Single-file ownership makes `lab/decision.py` about 1 300 lines. A split into
   accounting, worlds and benchmark parts at integration would be cleaner; it is the
   coordinator's call.

## Appendix A. Evaluation tables (rendered from `docs/lab/results/dec01/evaluation_report.json`)

Source: `evaluation`, suite `report`, seeds from 104500000, code `193c2f77bda91290`.

D1: 2000 worlds of 3200 bars per cell; basis points of budget per decision.

| Cell | Estimand | Mean [95% interval] | Closed form | z |
|---|---|---|---|---|
| `null_iid_k7` | drift_free_value | -0.41 [-1.45, +0.63] | +0.00 | -0.77 |
| `null_iid_k7` | ratio_skill | -0.25 [-0.90, +0.40] | +0.00 | -0.76 |
| `null_iid_k7` | ratio_value | -2.15 [-3.19, -1.11] | -1.75 | -0.76 |
| `null_iid_k7` | skill | -0.28 [-0.92, +0.37] | +0.00 | -0.84 |
| `null_iid_k7` | split_value | -9.73 [-10.53, -8.93] | -9.62 | -0.28 |
| `null_iid_k7` | value | -17.89 [-18.93, -16.85] | -17.50 | -0.74 |
| `null_iid_k7` | wealth_value | -34.44 [-35.54, -33.34] | -34.03 | -0.72 |
| `null_iid_k7_yield` | drift_free_value | -0.41 [-1.45, +0.63] | +0.00 | -0.77 |
| `null_iid_k7_yield` | ratio_skill | -0.25 [-0.91, +0.40] | +0.00 | -0.76 |
| `null_iid_k7_yield` | ratio_value | +32.92 [+31.87, +33.97] | +33.36 | -0.82 |
| `null_iid_k7_yield` | skill | -0.28 [-0.92, +0.37] | +0.00 | -0.84 |
| `null_iid_k7_yield` | split_value | +25.27 [+24.47, +26.07] | +25.38 | -0.28 |
| `null_iid_k7_yield` | value | +17.07 [+16.04, +18.11] | +17.50 | -0.81 |
| `null_iid_k7_yield` | wealth_value | +1.37 [+0.29, +2.44] | +1.80 | -0.79 |
| `null_garch_k7` | drift_free_value | +0.58 [-0.44, +1.60] | +0.00 | +1.12 |
| `null_garch_k7` | skill | +0.01 [-0.63, +0.66] | +0.00 | +0.04 |
| `null_garch_k7` | value | -16.92 [-17.93, -15.90] | -17.50 | +1.12 |
| `null_garch_k28` | drift_free_value | +2.62 [-1.03, +6.28] | +0.00 | +1.41 |
| `null_garch_k28` | skill | +0.41 [-1.42, +2.24] | +0.00 | +0.44 |
| `null_garch_k28` | value | -67.38 [-71.04, -63.71] | -70.00 | +1.40 |
| `regime_null_k7` | drift_free_value | -0.23 [-1.14, +0.69] | +0.00 | -0.49 |
| `regime_null_k7` | skill | -0.08 [-0.84, +0.67] | +0.00 | -0.22 |
| `regime_null_k7` | value | -10.29 [-11.21, -9.36] | -10.00 | -0.61 |
| `null_garch_k7_dip` | drift_free_value | +0.79 [-0.63, +2.21] | +0.00 | +1.09 |
| `null_garch_k7_dip` | skill | +0.49 [-0.07, +1.05] | — | — |
| `linear_b02_k7` | drift_free_value | +12.57 [+11.50, +13.63] | +12.49 | +0.14 |
| `linear_b02_k7` | skill | +12.37 [+11.72, +13.03] | +12.39 | -0.04 |
| `linear_b02_k7` | value | -4.95 [-6.01, -3.89] | -5.01 | +0.12 |
| `linear_b06_k7` | drift_free_value | +37.55 [+36.45, +38.64] | +37.46 | +0.15 |
| `linear_b06_k7` | skill | +37.14 [+36.48, +37.80] | +37.17 | -0.08 |
| `linear_b06_k7` | value | +20.03 [+18.95, +21.12] | +19.96 | +0.13 |
| `linear_b06_k28` | drift_free_value | +69.13 [+64.95, +73.31] | +68.05 | +0.51 |
| `linear_b06_k28` | skill | +67.26 [+65.21, +69.31] | +66.85 | +0.39 |
| `linear_b06_k28` | value | -0.93 [-5.08, +3.21] | -1.95 | +0.48 |
| `regime_k7` | drift_free_value | +41.71 [+40.26, +43.17] | +41.95 | -0.32 |
| `regime_k7` | skill | +40.91 [+39.88, +41.94] | +41.08 | -0.32 |
| `regime_k7` | value | +31.70 [+30.28, +33.13] | +31.95 | -0.34 |
| `regime_k28` | drift_free_value | +118.65 [+113.61, +123.70] | +119.96 | -0.51 |
| `regime_k28` | skill | +115.38 [+111.91, +118.85] | +116.46 | -0.61 |
| `regime_k28` | value | +78.62 [+73.68, +83.57] | +79.96 | -0.53 |

D1, informational (not acceptance comparisons): break-even drift is a ratio estimate; the last column is the engine's test of skill.

| Cell | Deferred share | Break-even drift, % a year | Closed form | Skill test rejects, one-sided 5% |
|---|---|---|---|---|
| `null_iid_k7` | 0.499 | -0.3 [-1.0, +0.4] | +0.0 | 5.5% [4.5, 6.5] |
| `null_iid_k7_yield` | 0.499 | +36.2 [+35.5, +36.9] | +36.5 | 5.5% [4.5, 6.5] |
| `null_garch_k7` | 0.500 | +0.0 [-0.7, +0.7] | +0.0 | 5.2% [4.3, 6.3] |
| `null_garch_k28` | 0.500 | +0.1 [-0.4, +0.6] | +0.0 | 4.5% [3.7, 5.6] |
| `regime_null_k7` | 0.287 | +0.2 [-1.2, +1.6] | +0.0 | 5.2% [4.3, 6.3] |
| `null_garch_k7_dip` | 0.881 | +0.2 [-0.1, +0.6] | — | 8.2% [7.0, 9.4] |
| `linear_b02_k7` | 0.500 | +13.0 [+12.3, +13.6] | +13.0 | 22.5% [20.7, 24.4] |
| `linear_b06_k7` | 0.500 | +38.9 [+38.2, +39.6] | +39.1 | 81.1% [79.3, 82.8] |
| `linear_b06_k28` | 0.500 | +17.6 [+17.0, +18.1] | +17.7 | 47.9% [45.7, 50.0] |
| `regime_k7` | 0.286 | +75.5 [+73.6, +77.4] | +76.6 | 57.0% [54.8, 59.1] |
| `regime_k28` | 0.286 | +53.1 [+51.5, +54.8] | +54.7 | 44.3% [42.1, 46.5] |

D2/D3: 400 worlds of 3200 bars per cell; score differences, reference minus forecast, times 1e4.

| Cell | Estimand | Mean [95% interval] | Closed form | z |
|---|---|---|---|---|
| `regime_null_h7` | decline_brier_skill | -0.63 [-0.75, -0.51] | — | — |
| `regime_null_h7` | endpoint_crps_skill_true_model | -0.02 [-0.04, +0.01] | — | — |
| `regime_null_h7` | endpoint_pinball_skill | -0.59 [-0.66, -0.52] | — | — |
| `regime_null_h7` | overconfidence_penalty | +16.83 [+16.61, +17.05] | — | — |
| `regime_null_h7` | regime_brier_skill | +1254.60 [+1231.34, +1277.86] | +1239.33 | +1.29 |
| `regime_null_h7` | regime_log_skill | +3082.37 [+3035.01, +3129.73] | +3056.81 | +1.06 |
| `regime_null_h7` | worst_pinball_skill | -0.32 [-0.36, -0.28] | — | — |
| `regime_null_h7` | worst_pinball_skill_true_model | +0.49 [+0.45, +0.53] | — | — |
| `regime_null_h28` | decline_brier_skill | -13.97 [-16.00, -11.94] | — | — |
| `regime_null_h28` | endpoint_crps_skill_true_model | +0.02 [-0.01, +0.05] | — | — |
| `regime_null_h28` | endpoint_pinball_skill | -3.55 [-3.91, -3.20] | — | — |
| `regime_null_h28` | overconfidence_penalty | +30.92 [+30.28, +31.56] | — | — |
| `regime_null_h28` | regime_brier_skill | +280.78 [+266.58, +294.98] | +277.55 | +0.45 |
| `regime_null_h28` | regime_log_skill | +648.43 [+618.08, +678.77] | +645.21 | +0.21 |
| `regime_null_h28` | worst_pinball_skill | -1.72 [-1.90, -1.53] | — | — |
| `regime_null_h28` | worst_pinball_skill_true_model | +3.50 [+3.27, +3.72] | — | — |
| `regime_h7` | decline_brier_skill | +35.73 [+33.75, +37.70] | — | — |
| `regime_h7` | endpoint_crps_skill_true_model | +15.79 [+15.32, +16.26] | — | — |
| `regime_h7` | endpoint_pinball_skill | +8.60 [+8.30, +8.89] | — | — |
| `regime_h7` | overconfidence_penalty | +14.88 [+14.61, +15.15] | — | — |
| `regime_h7` | regime_brier_skill | +1246.73 [+1225.28, +1268.18] | +1239.33 | +0.68 |
| `regime_h7` | regime_log_skill | +3073.01 [+3029.60, +3116.41] | +3056.81 | +0.73 |
| `regime_h7` | worst_pinball_skill | +11.63 [+11.25, +12.00] | — | — |
| `regime_h7` | worst_pinball_skill_true_model | +14.71 [+14.32, +15.09] | — | — |
| `regime_h28` | decline_brier_skill | +165.47 [+155.98, +174.95] | — | — |
| `regime_h28` | endpoint_crps_skill_true_model | +24.64 [+23.05, +26.24] | — | — |
| `regime_h28` | endpoint_pinball_skill | +9.24 [+8.38, +10.09] | — | — |
| `regime_h28` | overconfidence_penalty | +28.46 [+27.68, +29.24] | — | — |
| `regime_h28` | regime_brier_skill | +280.97 [+267.09, +294.86] | +277.55 | +0.48 |
| `regime_h28` | regime_log_skill | +652.01 [+621.91, +682.11] | +645.21 | +0.44 |
| `regime_h28` | worst_pinball_skill | +18.57 [+17.54, +19.61] | — | — |
| `regime_h28` | worst_pinball_skill_true_model | +29.44 [+28.25, +30.64] | — | — |

Exact comparisons: 47; |z| limit 3.70; all within Monte Carlo error: True.

## Appendix B. Claim-ceiling tables (rendered from `docs/lab/results/dec01/claim_ceilings.json`)

Source: `claim_ceilings`, suite `report`, seeds from 104500000, code `193c2f77bda91290`.

Drift uncertainty (analytic).

| Daily volatility | Bars | SE of drift, % a year | Non-overlapping 7 / 28 / 90-bar windows |
|---|---|---|---|
| 2% | 1460 | 19.1 | 208 / 52 / 16 |
| 2% | 2920 | 13.5 | 417 / 104 / 32 |
| 2% | 4380 | 11.0 | 625 / 156 / 48 |
| 3% | 1460 | 28.7 | 208 / 52 / 16 |
| 3% | 2920 | 20.3 | 417 / 104 / 32 |
| 3% | 4380 | 16.5 | 625 / 156 / 48 |
| 4% | 1460 | 38.2 | 208 / 52 / 16 |
| 4% | 2920 | 27.0 | 417 / 104 / 32 |
| 4% | 4380 | 22.1 | 625 / 156 / 48 |

Episodes: 1000 worlds per row; median [5%, 95%].

| World | Bars | Trend entries | Dip-in-trend entries | Deep-drawdown episodes | Worlds with no deep drawdown |
|---|---|---|---|---|---|
| `null_garch` | 1460 | 22 [11, 37] | 14 [6, 25] | 1 [0, 2] | 23.7% |
| `null_garch` | 2920 | 48 [31, 70] | 30 [18, 45] | 2 [1, 3] | 2.9% |
| `null_garch` | 4380 | 74 [53, 100] | 46 [31, 63] | 2 [1, 4] | 0.4% |
| `regime` | 1460 | 20 [9, 35] | 15 [7, 25] | 1 [0, 2] | 11.3% |
| `regime` | 2920 | 44 [27, 65] | 33 [20, 48] | 2 [1, 4] | 1.3% |
| `regime` | 4380 | 69 [47, 93] | 51 [34, 70] | 3 [1, 5] | 0.0% |

Timing power: 1000 worlds per row; rejection rate of the engine's one-sided 5% test that skill exceeds the hurdle of a drift d a year above the cash yield (d = 0% is the test of skill).

| Rows | Signal-to-noise | k | True break-even drift, % a year | Median MDE, % a year | d = 0% | d = 10% | d = 20% | d = 40% |
|---|---|---|---|---|---|---|---|---|
| 2500 | 0 | 7 | 0.0 | 48 | 5.7% [4.4, 7.3] | 1.8% [1.1, 2.8] | 0.4% [0.2, 1.0] | 0.0% [0.0, 0.4] |
| 2500 | 0 | 28 | 0.0 | 34 | 6.0% [4.7, 7.6] | 0.8% [0.4, 1.6] | 0.0% [0.0, 0.4] | 0.0% [0.0, 0.4] |
| 2500 | 0.02 | 7 | 13.0 | 47 | 18.1% [15.8, 20.6] | 7.2% [5.8, 9.0] | 2.9% [2.0, 4.1] | 0.2% [0.1, 0.7] |
| 2500 | 0.02 | 28 | 5.9 | 34 | 11.0% [9.2, 13.1] | 3.3% [2.4, 4.6] | 0.4% [0.2, 1.0] | 0.0% [0.0, 0.4] |
| 2500 | 0.03 | 7 | 19.5 | 48 | 30.7% [27.9, 33.6] | 13.6% [11.6, 15.9] | 5.4% [4.2, 7.0] | 0.4% [0.2, 1.0] |
| 2500 | 0.03 | 28 | 8.9 | 34 | 17.1% [14.9, 19.6] | 4.5% [3.4, 6.0] | 0.7% [0.3, 1.4] | 0.0% [0.0, 0.4] |
| 2500 | 0.06 | 7 | 39.1 | 48 | 71.3% [68.4, 74.0] | 52.8% [49.7, 55.9] | 29.7% [26.9, 32.6] | 5.3% [4.1, 6.9] |
| 2500 | 0.06 | 28 | 17.7 | 34 | 39.0% [36.0, 42.1] | 14.0% [12.0, 16.3] | 3.9% [2.9, 5.3] | 0.0% [0.0, 0.4] |
| 4000 | 0 | 7 | 0.0 | 38 | 4.0% [3.0, 5.4] | 0.9% [0.5, 1.7] | 0.4% [0.2, 1.0] | 0.0% [0.0, 0.4] |
| 4000 | 0 | 28 | 0.0 | 27 | 5.1% [3.9, 6.6] | 0.8% [0.4, 1.6] | 0.0% [0.0, 0.4] | 0.0% [0.0, 0.4] |
| 4000 | 0.02 | 7 | 13.0 | 38 | 22.5% [20.0, 25.2] | 6.7% [5.3, 8.4] | 1.4% [0.8, 2.3] | 0.0% [0.0, 0.4] |
| 4000 | 0.02 | 28 | 5.9 | 27 | 13.6% [11.6, 15.9] | 2.5% [1.7, 3.7] | 0.1% [0.0, 0.6] | 0.0% [0.0, 0.4] |
| 4000 | 0.03 | 7 | 19.5 | 37 | 38.8% [35.8, 41.9] | 14.6% [12.5, 16.9] | 3.7% [2.7, 5.1] | 0.2% [0.1, 0.7] |
| 4000 | 0.03 | 28 | 8.9 | 27 | 20.5% [18.1, 23.1] | 4.0% [3.0, 5.4] | 0.2% [0.1, 0.7] | 0.0% [0.0, 0.4] |
| 4000 | 0.06 | 7 | 39.1 | 38 | 85.9% [83.6, 87.9] | 66.4% [63.4, 69.3] | 36.2% [33.3, 39.2] | 3.6% [2.6, 4.9] |
| 4000 | 0.06 | 28 | 17.7 | 28 | 53.0% [49.9, 56.1] | 16.9% [14.7, 19.3] | 3.2% [2.3, 4.5] | 0.0% [0.0, 0.4] |

State rules: 1000 worlds of 4380 bars per row, k = 28; skill in basis points per decision.

| World | Rule | Episodes: median [5%, 95%] | Testable | True skill | Mean sample skill | Rejected as favourable | Rejected as unfavourable |
|---|---|---|---|---|---|---|---|
| `regime_null` | regime | 32 [24, 39] | 100.0% [99.6, 100.0] | -1.43 [-5.54, +2.68] | -0.59 [-3.89, +2.72] | 6.5% [5.1, 8.2] | 5.5% [4.2, 7.1] |
| `regime_null` | trend | 80 [56, 106] | 100.0% [99.6, 100.0] | +1.50 [-3.38, +6.37] | -6.34 [-9.91, -2.77] | 3.1% [2.2, 4.4] | 7.2% [5.8, 9.0] |
| `regime_null` | deep_drawdown | 3 [1, 5] | 99.8% [99.3, 99.9] | -0.85 [-5.61, +3.92] | -22.25 [-25.53, -18.97] | 2.3% [1.5, 3.4] | 13.9% [11.9, 16.2] |
| `regime` | regime | 31 [24, 39] | 100.0% [99.6, 100.0] | +117.89 [+111.79, +123.99] | +115.37 [+111.18, +119.55] | 53.4% [50.3, 56.5] | 0.0% [0.0, 0.4] |
| `regime` | trend | 69 [47, 93] | 100.0% [99.6, 100.0] | +16.75 [+11.07, +22.42] | +5.74 [+2.01, +9.46] | 4.3% [3.2, 5.7] | 5.4% [4.2, 7.0] |
| `regime` | deep_drawdown | 3 [1, 5] | 100.0% [99.6, 100.0] | +10.76 [+5.29, +16.23] | -18.04 [-21.42, -14.66] | 2.5% [1.7, 3.7] | 11.5% [9.7, 13.6] |

Risk track: 500 worlds per row; rejection rate of the one-sided 5% test that the regime-conditional quantile forecast scores better than the reference, after N daily forecasts.

| World | Horizon | Relative skill, % | N = 180 | N = 365 | N = 730 |
|---|---|---|---|---|---|
| `regime_null` | 1 | -0.1 [-0.1, -0.1] | 2.6% [1.5, 4.4] | 1.6% [0.8, 3.1] | 1.2% [0.6, 2.6] |
| `regime_null` | 7 | -0.3 [-0.3, -0.2] | 3.2% [2.0, 5.1] | 1.6% [0.8, 3.1] | 1.6% [0.8, 3.1] |
| `regime_null` | 28 | -0.6 [-0.8, -0.5] | 5.0% [3.4, 7.3] | 3.0% [1.8, 4.9] | 2.4% [1.4, 4.1] |
| `regime` | 1 | +5.7 [+5.6, +5.9] | 48.0% [43.7, 52.4] | 86.2% [82.9, 88.9] | 98.0% [96.4, 98.9] |
| `regime` | 7 | +9.2 [+8.8, +9.5] | 23.8% [20.3, 27.7] | 39.4% [35.2, 43.7] | 66.2% [61.9, 70.2] |
| `regime` | 28 | +7.4 [+6.8, +8.0] | 20.4% [17.1, 24.2] | 17.2% [14.1, 20.8] | 22.4% [19.0, 26.3] |
