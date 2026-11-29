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

Sections 1–3 and 5 are complete (milestone M1). Sections marked *pending* are filled in by
milestones M2 and M3.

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

Two cautions, both measured in §6 (*pending*):

1. The sample covariance centres positions and outcomes at their sample means. For a rule that
   does not read the price this costs an O(1/n) bias with a known closed form. For a
   price-derived rule it is the probe-A defect of PLAN-01 §2.3: the sample skill is biased even
   when the population skill is zero. Admissibility of the series is STAT-01's decision.
2. In the ratio form, skill is not zero under "expected log returns are unpredictable" when
   volatility is predictable, because the outcome *e^{−y}* is convex in the return. The log
   form does not have this problem; it is the form the engine tests.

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
| Skill is zero when expected log returns are unpredictable | Yes | Not if volatility is predictable |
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

*Pending (M2).*

## 5. Estimands and the series each one yields

DEC-01 defines the estimand and its series. Whether a series is admissible for inference is
STAT-01's decision; nothing below is a new method.

| # | Estimand | Series | Form | Notes |
|---|---|---|---|---|
| E1 | Skill of a canonical deferral (log form) | `engine.differential(n, series)`: one term per bar, *w[s]·(r[s] − r̄)* | `per_bar_tranche_series`, purge gap 0 | The engine's existing path. `lab.decision.skill_series` returns it unchanged; its sum is *n* × skill. Subject to probe A for price-derived rules. |
| E2 | Value at a stated drift μ₀ (log form, all-or-nothing) | The E1 series; the null value is the hurdle (1 − exposure)·(μ₀ − *c*)·*k* instead of zero | Same as E1 | "Value is positive if drift is μ₀" is "skill exceeds the hurdle". Equivalent to reading the break-even drift interval. No new series. |
| E3 | Skill of any other policy (graded position in log form, split or reserve schedules) | Per-decision products of centred position and centred log outcome spread | `per_decision_purged`, purge gap = overlap of the windows | Not additive over bars. Not a measured inference path at B1. |
| E4 | Realised value in the sample | Per-decision log wealth ratio | Per-decision, overlapping | Descriptive. Its mean contains the sample's drift, so a test of it is mostly a test of whether the market rose. Not proposed for inference. |
| E5 | Path-risk differences between schedules (worst loss, drawdown, time to recovery) | Per-decision path statistics | Per-decision, overlap = terminal − 1 bars | Path-dependent, heavily overlapping, censored. No admitted method; descriptive only. Same class as `forward_min_return`, which PLAN-01 lists as unmeasured. |
| E6 | Forecast score differential for D2/D3 (§4) | Per-decision loss of the reference minus loss of the forecast | Per-decision, purge gap = label overlap | *Pending (M2).* |

## 6. Evaluation on synthetic worlds

*Pending (M2).*

## 7. Claim ceilings

*Pending (M3).*

## 8. Contract v2 proposal

*Pending (M3).*

## 9. Questions that cannot be tested, and why

*Pending (M3); the points already established in §3 are: the sign of a no-skill deferral's
value depends on the summary; value depends on future drift; a deployment fraction is a
tolerance, not an estimate.*

## 10. Assumptions, unsupported methods and open items

*Pending (M3).*
