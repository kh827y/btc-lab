# CONF-01A — Statistical power, confirmation economics and evidence limits

Preparatory deliverable for CONF-01 (theory and simulation half, mainly M1). It is **not**
CONF-01 acceptance. Synthetic and analytical results only: no real-market outcome was read, no
protected data or seed was used, no reserve was queried, no policy was activated and no zone
allocation is decided here. Nothing below establishes any relationship in the Bitcoin market
and nothing recommends a trading strategy.

- Base `ae7d4a48b77e48ad3d60336eb93e073562b41d65`, branch `dev/conf-01a`.
- Numbers: `tables.md` (rendered from `analytic.json`, `tuning.json`, `report.json`). Table
  names such as A6 or B4 refer to that file.
- Literature and the full list of assumptions: `REFERENCES.md`.

Every statement carries one of four marks.

- **[A]** analytical: a formula or numerical integral of `lab/conf01a.py`, true under the
  assumptions stated with it and tested against identities or published constants.
- **[S]** simulation: measured on reporting seeds (random namespace 123), with its 95% interval
  in `tables.md`. A property of a synthetic world, not of a market.
- **[R]** measured elsewhere in this repository (PLAN-01 probes, STAT-01, BENCH-01, DEC-01) and
  quoted.
- **[J]** judgment.

The statistics used in the simulations are instruments for measuring information. They are not
the lab's inference. The frozen B1 reference and the I1 statistic `causal_block` appear only as
diagnostic comparators, and neither is treated as accepted.

---

## 1. Findings in brief

1. **One identity governs every table: expected z = timing Sharpe × √years** [A]. The timing
   Sharpe is the annualised Sharpe ratio of the centred position times the return, the lab's
   primary quantity. With one prespecified one-sided 5% test and 80% power, the smallest
   detectable timing Sharpe is 0.79 on ten years of exploration, 1.46 on the 2.9-year reserve
   and 2.49 on one year of prospective data (A6). PLAN-01's planning range for an *ideal*
   timing Sharpe is 0.2–1.0, and a tested rule captures 20–80% of the ideal (A3). Most effects
   of plausible size are therefore below the detection limit before any search is counted.
2. **What those limits mean for an investor** [A]. At 3% daily volatility and half exposure, a
   timing Sharpe of 0.79 is a rule whose "on" state earns 6.9% more than its "off" state over
   28 days, equivalent to a break-even drift of 45% a year: above that market drift, waiting
   when the rule says wait loses to buying at once even though the skill is real (A7). A
   Sharpe of 0.5 (4.4% per 28 days, break-even 29% a year) needs 25 years of data; a Sharpe of
   0.2 needs 155 years and, at a 20% drift, has negative value despite positive skill (A7, A8).
3. **Rows are not observations** [S]. A regression of overlapping h-bar outcomes that treats
   rows as independent rejects a true null in 12–42% of simulations at a nominal 5% (B1). The
   per-bar rewriting removes this when returns are unpredictable. Under hidden drift regimes
   it does not: the variance of a persistent rule's statistic is 1.3 to 3.0 times the naive
   value, a test that ignores it rejects in up to 17%, and the B1-style batch test in up to
   11.7%. The measured inflation matches the formula of table A4 within 5% in every cell (B1).
4. **Higher observation frequency helps in two cases only** [A, S]. For second moments
   (volatility, risk states), and for signals that renew faster than the holding period: the
   every-bar statistic carries 4 to 50 times the information of one window per horizon for a
   fast signal, and 1.0 to 1.4 times for a slow one (B5). It does not help for drift, for slow
   state rules, for regime-level claims or for rare events: there the number of independent
   states, regimes or episodes is the sample.
5. **The horizon does not change the detectable rule Sharpe; it changes what the signal must
   be** [A, S]. A signal with a one-week half-life held for 90 days keeps 24% of its ideal
   Sharpe, so the ideal Sharpe must exceed 3.7 on ten years; a slow signal (half-life 34 days)
   keeps 57% and needs 1.67 (A3, B4). Horizons of two to three months are confirmable only for
   slow signals, which are the ones most exposed to regime confounding.
6. **Heavy tails and volatility clustering cost a return-timing test almost nothing; regimes
   cost a lot** [S]. For the same planted effect the batch test has 84%, 84% and 85% power
   under Gaussian, heavy-tailed and volatility-clustered returns, 81% under drift regimes
   (with an oversized null), and 75% when the effect lives in half of the regimes (B2).
7. **A search raises the bar slowly per hypothesis and steeply in absolute terms** [A]. The
   critical z at family-wise 10% rises from 1.28 (one test) to 3.71 (1 000) and 5.19 (one
   million); the detectable Sharpe on ten years from 0.67 to 1.44 and 1.91, and to 2.08 and
   4.18 if the variance comes from twelve batches (A14). The best of 1 000 null rules shows an
   apparent Sharpe of 1.02 on ten years and 1.90 on the reserve.
8. **Positive predictive value is decided by one comparison** [A]. Under a valid family-wise
   test, a promoted candidate is more likely true than false exactly when the expected number
   of true discoveries in the family exceeds the family-wise level. With a fixed share of true
   hypotheses, searching more keeps the PPV high and finds a vanishing share of them (2.1% of
   true Sharpe-1.0 effects at one million hypotheses). If the true relationships are a fixed
   handful, the PPV at one million hypotheses falls to 17%, 50% and 80% for priors of 1%, 5%
   and 20% (A15). Without multiplicity control it is 16%, 50% and 82% at best and near zero
   once the true ones are diluted.
9. **Selected estimates are exaggerated and replication is planned on fiction** [A, S]. In the
   simulated search of 1 000 candidates, true candidates with Sharpe 0.48 that were promoted
   showed 3.1 times their true size, those with 0.96 showed 1.6 times; a promoted false
   candidate showed an apparent Sharpe of 1.4–1.5 (B7). A reserve check then replicated 33–40%
   of the true ones and 0–4% of the false ones.
10. **The proposed boundary is close to optimal for searched families and irrelevant for late
    domains** [A, S]. For a family of 1 000 on a 2014 start, the reserve share that maximises
    the chance that a true candidate is found and replicated is 0.25–0.28, against the proposed
    0.226; simulation agrees (27% of searches at 22.6% against 23%, 25% and 15% at 10%, 35% and
    50%; B8). A domain that starts in 2020 or later cannot detect a Sharpe below 1.2 in
    exploration or 1.46 in the reserve, with a single prespecified test, under any allocation
    (A21).
11. **Thirty reserve answers at 5% are not thirty confirmations** [A]. If every queried
    candidate is false, 1.5 false replications are expected, at least one occurs with
    probability 79%, and the best of thirty has z = 2.04, above the critical value. Holding
    the whole budget to 10% lowers single-check power for a true Sharpe of 1.0 from 53% to 16%
    (A22).
12. **A pooled test beats single tests only when θ·√(m / (1 + (m − 1)·r̄)) > 1** [A], where θ is
    the share of true candidates among m and r̄ their average correlation. With r̄ = 0.1 it
    saturates at θ/√r̄: below about 30% true candidates no pooled stream gains (A23).
13. **Sequential designs** [A, S]. Twenty unadjusted looks turn 5% into 21% in theory and
    20–33% in simulation. O'Brien–Fleming-type spending costs 1–4 points of power and saves
    0.7–1.1 years at Sharpe 1.0–1.5; it stayed within one point of its level in five of six
    null worlds (4.8–5.9%) and reached 7.2% under drift regimes with a slow signal, even with
    half-year batches. The self-normalised mixture held its level in all six worlds, including
    infinite kurtosis, at half the power (B10).
14. **Risk targets are easier, at short horizons and for continuous targets** [S]. A volatility
    state with a ratio of 1.5 is detected with 87–89% power in one year at horizons of 1–7
    bars, 80% in two years at 28 bars and 45% in five years at 90 bars. A 75%-accurate signal
    needs three to four times as long, and a binary drawdown target has 11–24% power where the
    variance target has 47–99% (B12).
15. **Rare events** [A]. Fewer than five independent episodes cannot reach 5% significance
    with a perfect record. Twelve episodes detect only a mean excess 90-day return of 22%
    (A11).

---

## 2. Setup

### 2.1 Units

Time is in daily bars and years of 365 bars. The effect size is the **timing Sharpe**: the
annualised Sharpe ratio of (position − mean position) × return. It is the natural unit because
(a) it is what the lab's timing covariance estimates, (b) under independent returns the
expected z-statistic of an efficient test is Sharpe × √years, whatever the horizon or the
sampling frequency (Lo 2002), and (c) it converts to investment quantities by identities
(table A7, `economics` in `lab/conf01a_tables.py`):

- on-minus-off gap in the expected h-bar log return of a state rule: Sharpe/√365 ×
  volatility/√(π(1 − π)) × h, with π the share of time the rule is on;
- skill per decision (the timing covariance, DEC-01's "skill"): π(1 − π) × gap;
- break-even drift: π × gap × 365/h. At π = ½ it equals **Sharpe × annual volatility**. This
  is DEC-01's unit; the formula reproduces DEC-01 §7.3 (13%, 20%, 39% a year at
  signal-to-noise 0.02, 0.03, 0.06 and k = 7) within 0.6 points [R, tested];
- entry improvement: the expected log-price gain of a purchase deferred by h bars when the
  rule is off, π × gap − drift × h/365.

Statistical significance is not economic usefulness: the second and fourth quantities depend
on the future drift, which no sample determines (DEC-01 §7.1). All economic columns are
therefore conditional on a stated drift.

### 2.2 Worlds and statistics

Worlds (`lab/conf01a_worlds.py`, streams `[123, stream, seed]`): independent Gaussian returns
(`iid`); Student-t(5) (`heavy`) and Student-t(3) (`heavy3`); GARCH(1,1) with t(5) shocks
(`garch`); the same with hidden drift regimes of ±0.3% a day and mean length 400 bars
(`regime`). Signals are exogenous Gaussian AR(1) processes with persistence ρ of 0.5, 0.9,
0.98 and 0.995 (half-lives of 1, 7, 34 and 138 bars). A planted effect moves the return two
bars after the signal by β × 3% × signal, so β is the daily signal-to-noise ratio of PLAN-01's
probe E and the ideal timing Sharpe is β√365. The effect is stable, present in half of the
regimes at double strength, or ends at a boundary. Parameters are the planning assumptions of
`lab.worlds` and `lab.stress_worlds`, not estimates.

The tested rule is the sign of the signal held for h bars with execution lag 1. Four ways of
testing it are measured: overlapping outcomes with rows as independent (the classical error);
non-overlapping windows; one term per bar with terms as independent; and a t-test on batch
means of the per-bar terms, which is the B1 statistic for an exogenous rule (a test checks the
equality with `lab.markets.b1_reference` to nine digits).

### 2.3 Seeds and tuning

Declared in `declaration.json` and committed before any experiment (commit `11090b9`):
test seeds 0–999 (development and permanent tests), tuning seeds 10 000–19 999, reporting
seeds 50 000–99 999. The only tuned objects are the settings of the sequential designs, chosen
by a rule written in the declaration; world parameters and effect sizes were fixed in code
beforehand. The code hash of the simulation modules is the same in the declaration, the tuning
file and the reporting file (`988756cd…`).

### 2.4 Cross-checks against independent measurements in the repository

The analytical model reproduces numbers that other tasks measured with the lab engine [R]:
probe E of PLAN-01 (28-bar rule, 2 500 rows: 12.7%, 17.8%, 37.0%) against 11.9%, 17.2%, 40.2%
from `capture` and `power`; DEC-01 §7.3 (7-bar rule, 2 500 rows: 18.1%, 30.7%, 71.3%) against
18.5%, 30.1%, 72.6%. On reporting seeds the idealised formula is within 1–7 points of the
simulated batch test in the Gaussian world (B2).

---

## 3. Effective information in Bitcoin history

The question of this section is how many independent observations a sample contains for a
given question. The answer is never the number of rows; it is the smallest of several counts.

### 3.1 The counts (table A1)

| Sample | Rows | 28-bar windows | 90-bar windows | Expected z per unit Sharpe | Std. error of annual drift |
|---|---|---|---|---|---|
| One year of prospective data | 365 | 13 | 4 | 1.00 | 57% |
| Reserve, 2024-01-01 to an assumed activation on 2026-12-01 | 1 065 | 38 | 11 | 1.71 | 34% |
| Domain that starts in 2020, before the boundary | 1 461 | 52 | 16 | 2.00 | 29% |
| Exploration, 2014–2023 | 3 652 | 130 | 40 | 3.16 | 18% |
| Whole 2014 history | 4 717 | 168 | 52 | 3.59 | 16% |

The fourth column is the information budget: a rule with timing Sharpe S has expected z = S ×
that number [A].

### 3.2 Short and long horizons

The detectable *rule* Sharpe does not depend on the horizon (A6). The horizon enters through
what the rule captures of the signal. For a signal that moves the next bar's return and decays
with its own persistence, the share of the ideal Sharpe captured by holding h bars is (A3) [A]:

| Horizon | ρ = 0.5 | ρ = 0.9 | ρ = 0.98 | ρ = 0.995 |
|---|---|---|---|---|
| 7 | 0.43 | 0.75 | 0.83 | 0.82 |
| 28 | 0.20 | 0.47 | 0.76 | 0.82 |
| 90 | 0.11 | 0.24 | 0.57 | 0.78 |

A fast signal held for a long horizon is mostly diluted. Measured on ten years (B4) [S], the
minimum detectable ideal Sharpe is 1.19, 1.79 and above 3.7 at horizons 7, 28 and 90 for
ρ = 0.9, and 1.10, 1.21 and 1.67 for ρ = 0.98. The owner's horizons of one to three months are
therefore the domain of slow signals. Assumption A8 matters here: an effect that is itself
spread over the holding period is captured better than this table says.

### 3.3 Overlapping returns

An h-bar outcome observed every bar has autocorrelation 1 − k/h. Against a signal with
persistence ρ, the share of rows that count as independent is 1 / (1 + 2 Σ (1 − k/h) ρ^k)
(A2, Bartlett 1946) [A]: 1.00 for a signal that is new every bar, 0.077 at ρ = 0.9 and
h = 28, 0.019 at ρ = 0.98 and h = 90, and 1/h for a constant signal. A test that ignores
this has an actual size of 15–45% (A2); measured 12.2–42.4% (B1) [S].

The mean of overlapping returns carries no more information than the non-overlapping ones
(Merton 1980): the standard error of an annual drift is annual volatility/√years, 16% a year
from the whole 2014 history, however often it is sampled [A].

No information need be discarded to handle overlap. The per-bar rewriting (Hodrick 1992;
Britten-Jones, Neuberger and Nolte 2011) uses every decision and holds its level at every
horizon and persistence when returns are unpredictable (B1: 4.7–5.9%) [S].

### 3.4 Serial dependence and persistent indicators

With unpredictable returns, persistence of the indicator does not reduce the information of
the per-bar statistic; it only reduces the in-sample variation of a very slow signal. With
*predictable* returns it does. If expected returns move in hidden regimes unrelated to the
signal, the per-bar terms of a persistent rule are positively dependent for as long as rule
and regime persist, and the variance of the statistic is multiplied by a design effect
1 + stress × τ, τ being the summed product of the autocorrelations of the weight and of the
regime (A4) [A]. At STAT-01's stress (±0.3% a day), regime length 400:

| Horizon | ρ = 0.5 | ρ = 0.9 | ρ = 0.98 | ρ = 0.995 |
|---|---|---|---|---|
| 7 | 1.08 | 1.20 | 1.67 | 2.59 |
| 28 | 1.28 | 1.37 | 1.85 | 2.76 |
| 90 | 1.79 | 1.86 | 2.23 | 3.07 |

Effective years = years / design effect. With regimes of 1 400 bars the factor is 3.2–4.8 for
ρ = 0.995. The simulation reproduces the formula (measured variance 1.29, 1.81, 1.36, 1.87,
1.80, 2.22, 2.66, 2.97 against 1.28, 1.79, 1.37, 1.86, 1.85, 2.23, 2.76, 3.07; B1) [S]. Two
consequences. A test that treats the terms as independent rejects a true null in up to 17.0%
(8.1–17.0% at horizons of 28 and 90 bars); the B1-style batch test with 91-bar batches in up
to 11.7%; non-overlapping windows in up to 15.0%.
And a statistic that is repaired to hold its level must pay the design effect in power: at
design effect 3 the detectable Sharpe on ten years is 1.36 instead of 0.79 (A6).

The horizon itself creates persistence: a 90-bar holding period makes even a fast signal's
weight slow (first column of the table).

### 3.5 Volatility clustering and heavy tails

For a return-timing statistic these cost little in size or power [S]: null rejection of the
batch test 4.0–5.8% and power 84%, 84%, 85% (h = 7) across the Gaussian, t(5) and GARCH worlds
(B2). They matter in three other places.

- Second-moment targets. The Gaussian-equivalent sample size of a variance estimate is
  2n/(kurtosis − 1): a quarter for t(5) (A10). The power to detect a volatility ratio of 1.25
  in one year falls from 91% to 45%. In the GARCH world used here the fourth moment does not
  exist, so no finite factor applies.
- Far tails of a test statistic. A search needs per-test levels of 10⁻⁴ to 10⁻⁷; a variance
  estimated from q batches gives t tails, and the critical value at 10⁻⁴ is 3.71 for a normal
  statistic but 5.42 with twelve batches (A14).
- Efficiency. Under volatility clustering a volatility-weighted statistic can be more
  efficient than the unweighted one used throughout. That gain is **not measured here** and is
  the one direction in which these power tables may be pessimistic (assumption A3).

### 3.6 Structural changes and market regimes

Two distinct problems.

*Regimes as nuisance* is §3.4: they inflate variance and, for a persistent rule, size.

*Regimes as the unit of generalisation.* If a relationship has a different strength in each
regime, a claim about the next regime has a standard error of √(1/years + τ²/regimes), τ being
the between-regime standard deviation of the Sharpe (A13; random effects, DerSimonian and
Laird 1986) [A]. The second term does not shrink with more rows inside the same regimes. With
four regimes and τ = 0.5 the detectable mean Sharpe is 1.23 on 12.9 years and cannot fall
below 0.82 with infinitely many rows; with τ = 1.0 it is 1.89 and 1.65. Bitcoin's history
contains a handful of cycles, so claims of the form "this holds across market regimes" have an
effective sample of that handful.

*An effect that lives in half of the regimes* at double strength, same average: power falls
from 85% to 75% (h = 7), 84% to 72% (h = 28, ρ = 0.98) and, in the five-year prospective
stream, from 66% to 51% at Sharpe 1.0 (B2, B10) [S]. *An effect that ended* before the
reserve replicates at the level of the test: 4.4–4.9% (B9) [S].

### 3.7 Late-starting data domains

Table A21 gives, for the documented start of each data domain, the rows available under the
proposed boundary and the detectable Sharpe [A]. Summary (single prespecified test / member of
a family of 1 000):

| Coverage starts | Exploration rows before 2024 | MDE Sharpe | Class |
|---|---|---|---|
| 2014 (spot price, valuation) | 3 652 | 0.79 / 1.44 | confirmable / pooled |
| 2017-08 (minute-bar spot flow) | 2 328 | 0.98 / 1.80 | confirmable / descriptive |
| 2020 (funding, derivatives panel) | 1 217–1 461 | 1.24–1.36 / 2.27–2.49 | pooled / descriptive |
| 2021-04 (implied volatility) | 1 005 | 1.50 / 2.74 | pooled / descriptive |
| 2022 (CME positioning, on-chain cohorts) | 426–727 | 1.76–2.30 / 3.2–4.2 | pooled / descriptive |
| 2024-01 (spot ETF flows) | 0 | — | unexplorable |

Coverage is not research eligibility, and these rows say nothing about outcomes. The classes
are those of §8. For domains from 2020 on, a search of any size is descriptive under every
allocation. A late domain also spans fewer regimes, so §3.6 binds earlier.

### 3.8 Rare events

Episodes are the sample (A11) [A]. With fewer than five independent episodes a perfect record
of a binary outcome cannot reach 5% against an even base rate. The smallest mean excess
90-bar return detectable with 80% power is 47% from four episodes, 22% from twelve and 11%
from forty. Deep-drawdown questions, with two to three episodes in twelve synthetic years
(DEC-01 §7.2) [R], are descriptive only. For a risk flag raised on 20% of 28-bar windows, ten
years (130 windows) detect only an increase of the probability of a 20% decline from 21% to
46%; the reserve alone (38 windows) from 21% to 67% (A10).

### 3.9 Missing observations

A decision is lost when any bar it holds is missing (the lab drops it and interpolates
nothing). With independent gaps the surviving share is (1 − m)^h: 1% of bars missing removes
25% of 28-bar decisions and 60% of 90-bar decisions; in runs of five the losses are 6% and
17% (A12) [A]. Long horizons are fragile to scattered gaps, and missingness that coincides
with stress removes the most informative bars (A25).

### 3.10 Multiple related hypotheses

Correlated hypotheses are fewer tests than they look: 1 000 equicorrelated statistics behave
like 185 independent ones at r = 0.5 and 23 at r = 0.8 for the purpose of the maximum (A14)
[A]. A joint resampling of the maximum uses this; Bonferroni does not. In the simulated
search (50 families of 20, r = 0.8) the joint sign-flip test promoted something in 9% of null
searches at a nominal 10% and found 29% of true families where Bonferroni found 20% (B7) [S].
Correlation does not change the expected number of false discoveries but concentrates them
(Efron 2007): a contaminated family is contaminated many times over, and twenty variants of
one true idea are one discovery.

### 3.11 When higher-frequency data improves power

| Situation | Does a higher frequency help? | Evidence |
|---|---|---|
| Volatility, risk state, variance-type targets | Yes; information grows with the number of observations | A10; B12: 87% at h = 1 against 47% at h = 28 in one year |
| Signal renews faster than the holding period | Yes, up to a factor h in information | B5: 4.0, 15 and 50 times at ρ = 0.5 and h = 7, 28, 90 |
| Signal about as persistent as the horizon | Modestly | B5: 1.7–6.6 times at ρ = 0.9; 1.2–2.3 at ρ = 0.98 |
| Slow state rule (ρ = 0.995) | No | B5: 1.0–1.4 times |
| Drift, value against buying at once | No; only the calendar span counts | A1, Merton 1980 |
| Regime-level claims, rare episodes | No; the count of regimes or episodes is the sample | A11, A13 |
| Persistent rule under drift regimes | No; more rows inside one regime are dependent | A4, B1 |

In the last four rows, collecting finer data mainly adds correlated rows. The gain in the
second row also requires the effect to act at that frequency; a daily signal that only matters
over months is the fourth row.

---

## 4. Power and minimum detectable effects

### 4.1 Idealised power (independent Gaussian terms, efficient statistic) [A]

One prespecified one-sided 5% test (A5):

| Rows (years) | Sharpe 0.2 | 0.3 | 0.5 | 0.75 | 1.0 | 1.5 | 2.0 |
|---|---|---|---|---|---|---|---|
| 365 (1.0) | 7% | 9% | 13% | 19% | 26% | 44% | 64% |
| 1 065 (2.9) | 10% | 13% | 21% | 36% | 53% | 82% | 96% |
| 2 500 (6.8) | 13% | 19% | 37% | 62% | 83% | 99% | 100% |
| 3 652 (10.0) | 16% | 24% | 47% | 77% | 94% | 100% | 100% |
| 4 717 (12.9) | 18% | 29% | 56% | 85% | 97% | 100% | 100% |

Years of data for 80% power (A8): 155 at Sharpe 0.2, 69 at 0.3, 25 at 0.5, 11 at 0.75, 6.2 at
1.0, 2.7 at 1.5 and 1.5 at 2.0. At a design effect of 3 every figure triples.

### 4.2 Minimum detectable effect in statistical and economic units [A]

80% power, one-sided 5% (A6, A7; 3% daily volatility, half exposure):

| Rows (years) | MDE Sharpe, idealised | six batches | design effect 3 | Break-even drift a year | Gap per 28-bar decision | Entry improvement at 28 bars: no drift / 20% drift |
|---|---|---|---|---|---|---|
| 365 (1.0) | 2.49 | 2.90 | 4.31 | 143% | 21.9% | 10.9% / 9.4% |
| 1 065 (2.9) | 1.46 | 1.70 | 2.52 | 83% | 12.8% | 6.4% / 4.9% |
| 2 500 (6.8) | 0.95 | 1.11 | 1.65 | 54% | 8.4% | 4.2% / 2.6% |
| 3 652 (10.0) | 0.79 | 0.92 | 1.36 | 45% | 6.9% | 3.5% / 1.9% |
| 4 717 (12.9) | 0.69 | 0.81 | 1.20 | 40% | 6.1% | 3.0% / 1.5% |

The break-even column is the reading that matters for a purchase decision: a deferral rule is
detectable on ten years only if it is worth a market drift of 45% a year. The gap scales with
the horizon (1.7% at 7 bars, 22% at 90 bars for the ten-year row) and with volatility (A7
lists 2% and 4%).

For risk targets the corresponding unit is a volatility ratio or a probability difference:
§3.8 and §7.5.

### 4.3 Power by horizon (the 7, 14, 28, 56 and 90-bar cases, with 1 and 180 added)

Horizon 1 is the high-frequency limit and 180 the upper end of "months". World `garch`,
signal persistence 0.9, planted signal-to-noise 0.03 / 0.06 / 0.12, i.e. ideal timing Sharpe
0.57 / 1.15 / 2.29 (B3) [S]:

| Horizon | 365 rows | 1 065 rows | 2 500 rows | 3 652 rows | 4 717 rows |
|---|---|---|---|---|---|
| 1 | 13% / 26% / 55% | 21% / 50% / 90% | 36% / 78% / 99% | 45% / 88% / 100% | 51% / 93% / 100% |
| 7 | 13% / 23% / 49% | 20% / 45% / 88% | 33% / 74% / 99% | 42% / 85% / 100% | 48% / 92% / 100% |
| 14 | 11% / 18% / 37% | 17% / 35% / 77% | 27% / 61% / 97% | 32% / 73% / 99% | 38% / 81% / 100% |
| 28 | 9% / 12% / 23% | 13% / 24% / 54% | 18% / 43% / 83% | 22% / 52% / 93% | 26% / 60% / 97% |
| 56 | 7% / 8% / 12% | 10% / 16% / 29% | 14% / 26% / 54% | 15% / 31% / 67% | 16% / 37% / 78% |
| 90 | 6% / 7% / 8% | 8% / 12% / 20% | 11% / 19% / 37% | 12% / 22% / 46% | 13% / 25% / 57% |
| 180 | 5% / 5% / 6% | 7% / 8% / 11% | 8% / 11% / 20% | 9% / 13% / 27% | 9% / 15% / 33% |

Even the largest effect of PLAN-01's planning range (ideal Sharpe 1.15) has 52% power at 28
bars and 22% at 90 bars on ten years, and 24% and 12% on the reserve. Tables for ρ = 0.5 and
0.98 and the measured minimum detectable effects are in B4.

### 4.4 Idealised against realistic scenarios

Same planted effect (ideal Sharpe 1.15), ten years, batch test; null rejection rate in
brackets (B2) [S]:

| ρ | Horizon | Formula | Gaussian | Heavy tails | Volatility clustering | Drift regimes | Effect in half of the regimes |
|---|---|---|---|---|---|---|---|
| 0.9 | 7 | 85% | 84% (4.0%) | 84% (4.5%) | 85% (5.0%) | 81% (5.3%) | 75% (5.0%) |
| 0.9 | 28 | 51% | 47% (4.2%) | 47% (4.7%) | 52% (4.9%) | 44% (5.9%) | 48% (4.9%) |
| 0.9 | 90 | 21% | 18% (4.5%) | 20% (5.4%) | 22% (5.5%) | 18% (7.0%) | 21% (5.5%) |
| 0.98 | 7 | 90% | 87% (4.5%) | 88% (5.2%) | 89% (5.8%) | 77% (7.0%) | 78% (5.8%) |
| 0.98 | 28 | 85% | 82% (5.2%) | 83% (5.1%) | 84% (5.3%) | 69% (7.3%) | 72% (5.3%) |
| 0.98 | 90 | 63% | 56% (4.8%) | 58% (5.5%) | 60% (5.6%) | 46% (8.9%) | 53% (5.6%) |

The independent-observation formula is a fair description of the first three worlds and an
optimistic one of the last two: under drift regimes the same test is both oversized and less
powerful. The formula must not be read as a validated estimate for dependent financial data;
its use is as an upper bound on what any valid unweighted test can deliver (§9).

### 4.5 Diagnostic comparison with the frozen B1 reference and the I1 statistic

Through the lab engine, 500 simulations per cell (B6) [S]. Null rejection / power at ideal
Sharpe 0.57 / at 1.15:

| World | ρ | Rows | Horizon | B1 reference | I1 `causal_block`, admitted trials only | Admitted |
|---|---|---|---|---|---|---|
| garch | 0.9 | 3 652 | 28 | 6% / 22% / 54% | 6% / 22% / 53% | 100% |
| garch | 0.98 | 3 652 | 28 | 5% / 42% / 85% | 5% / 36% / 78% | 100% |
| regime | 0.98 | 3 652 | 28 | 8% / 31% / 71% | 6% / 25% / 59% | 100% |
| regime | 0.98 | 3 652 | 90 | 10% / 23% / 46% | 5% / 15% / 32% | 96% |
| garch | 0.98 | 1 065 | 28 | 6% / 20% / 43% | 5% / 12% / 25% | 82% |
| garch | 0.98 | 1 065 | 90 | 6% / 13% / 27% | 3% / 4% / 6% | 47% |

Consistent with STAT-01 [R]: the I1 statistic keeps its level where B1 does not (5–7% against
8–10% under drift regimes) and pays for it with power, most of all on reserve-sized samples
and long horizons, where it forms 6–11 batches and admits 47–82% of trials. **Reserve power is
therefore the quantity in this report that depends most on the final inference design.** With
500 simulations the intervals are ±2 to ±4 points; the comparison is diagnostic.

---

## 5. Discovery versus confirmation economics

### 5.1 What a search costs [A]

Table A14. Max-statistic at family-wise 10%, independent Gaussian statistics, ten years:

| Hypotheses | Critical z | Effective tests at r = 0.5 / 0.8 | Best null: apparent Sharpe, 10 y / 2.9 y | MDE Sharpe | MDE with 40 / 12 batches |
|---|---|---|---|---|---|
| 1 | 1.28 | 1 / 1 | 0 / 0 | 0.67 | 0.68 / 0.70 |
| 100 | 3.07 | 37 / 10 | 0.79 / 1.47 | 1.24 | 1.32 / 1.58 |
| 1 000 | 3.71 | 185 / 23 | 1.02 / 1.90 | 1.44 | 1.58 / 2.08 |
| 10 000 | 4.25 | 875 / 53 | 1.22 / 2.25 | 1.61 | 1.82 / 2.65 |
| 1 000 000 | 5.19 | 17 197 / 237 | 1.54 / 2.85 | 1.91 | 2.30 / 4.18 |

The bar grows like √(2 ln K): each hundredfold increase of the search costs 0.3–0.6 Sharpe.
That is cheap per hypothesis and expensive in absolute terms, because the starting point
(0.67–0.79) is already at the top of the plausible range. Two further costs: the dependence
repair of §3.4 shortens the number of batches, and with twelve batches a search of one million
needs a Sharpe of 4.2; and a resampling test with q batches cannot produce a p-value below
2^−q at all.

Uncounted configurations undo the control (A18): ten times more tried than declared turns a
family-wise 10% into 63%, a hundred times into 100%.

### 5.2 True-signal prevalence and positive predictive value [A]

The share of true hypotheses is unknown. It is treated as a scenario (1%, 5%, 20%, the priors
of PLAN-01) under three explicit assumptions about how it changes as more hypotheses are
generated (`prevalence`): `fixed`, `count` (all true ones are among the first hundred) and
`decay`.

Under a valid family-wise test, PPV = E[true discoveries] / (E[true discoveries] + E[false
discoveries]) and E[false] ≤ the family-wise level. So **a promoted candidate is more likely
true than false if and only if the family is expected to contain more true discoveries than
its family-wise level** — prior × K × power against 0.10. Table A15, ten years, true Sharpe
1.0:

| Prior | K | Power per true hypothesis | True / false found, `fixed` | PPV `fixed` | PPV `count` | PPV unadjusted 5%, `fixed` / `count` |
|---|---|---|---|---|---|---|
| 1% | 100 | 54% | 0.54 / 0.10 | 84% | 84% | 16% / 16% |
| 1% | 10 000 | 14% | 13.8 / 0.10 | 99% | 57% | 16% / 0.2% |
| 1% | 1 000 000 | 2.1% | 214 / 0.10 | 100% | 17% | 16% / 0.0% |
| 5% | 100 | 54% | 2.7 / 0.10 | 96% | 96% | 50% / 50% |
| 5% | 1 000 000 | 2.1% | 1 068 / 0.10 | 100% | 50% | 50% / 0.0% |
| 20% | 100 | 54% | 10.7 / 0.08 | 99% | 99% | 82% / 82% |
| 20% | 1 000 000 | 2.1% | 4 272 / 0.08 | 100% | 80% | 82% / 0.0% |

At a true Sharpe of 0.5 the power per hypothesis is 6.8% at K = 100 and 0.02% at one million,
and under `count` the PPV at one million is 1% (A15). Reading:

- With multiplicity control the price of searching more is paid in **power**, not in false
  discoveries: at one million hypotheses 98% of true Sharpe-1.0 relationships are missed.
- Whether the PPV survives depends on an assumption nobody can check: whether the millionth
  hypothesis is as likely to be true as the hundredth. If programs and models generate
  variations of a bounded set of ideas, `count` is the relevant column.
- Without multiplicity control the PPV equals what a single test gives (16%, 50%, 82%) only
  while the prior holds, and collapses under dilution.
- All of this assumes valid tests (A14). PLAN-01's probes A and B show the B1 statistic was
  not valid for price-derived and slow rules [R]; an oversized test lowers the likelihood
  ratio of its grade in proportion.

This qualifies PLAN-01 §9.1 item 7 ("a promoted candidate is then more likely false than
true"): it holds when prior × K × power < family-wise level. For the 102-configuration family
with one true member and 3–9% power [R] that is a prior below about 1–3%.

### 5.3 Selection bias and the winner's curse

A true effect that passes a threshold c is observed, on average, at its truncated-normal mean
(A15, column "Exaggeration") [A]: 1.23–1.76 times the truth at Sharpe 1.0 for K = 100 to one
million, 2.2–3.4 times at Sharpe 0.5. Its apparent Sharpe (1.2–1.8) is then indistinguishable
from that of a promoted false candidate (1.1–1.7).

Measured in the search of 1 000 correlated candidates (B7, world `garch`, prior 5%) [S]:

| True member Sharpe | Rule | True / false promoted per search | PPV | True families found | Exaggeration | Apparent Sharpe of a false one |
|---|---|---|---|---|---|---|
| 0.48 | Bonferroni | 0.19 / 0.05 | 80% | 2.4% | 3.17 | 1.48 |
| 0.48 | joint sign-flip | 0.41 / 0.13 | 75% | 5.7% | 2.93 | 1.37 |
| 0.96 | Bonferroni | 2.11 / 0.09 | 96% | 20% | 1.59 | 1.47 |
| 0.96 | joint sign-flip | 3.68 / 0.19 | 95% | 29% | 1.50 | 1.39 |
| 1.44 | joint sign-flip | 9.01 / 0.26 | 97% | 51% | 1.04 | 1.37 |
| 0.48 | best of 1 000, always promoted | 0.39 / 0.61 | 39% | 16% | 2.51 | 1.11 |
| 0.48 | unadjusted 5% | 15.6 / 47.0 | 25% | 70% | 1.77 | 0.77 |

A member Sharpe of 0.48 is what a 28-bar rule captures of an ideal Sharpe of 1.15, the top of
the planning range: 2–6% of such families are found on ten years, and those that are found are
reported at three times their size. Under the global null the joint test promoted something in
9% of searches and Bonferroni in 3% (nominal 10%); under drift regimes the joint test rose to
14% (B7).

A shrunk estimate is the remedy to carry into CONF-01 M3. In a normal–normal model the
posterior-mean factor is τ²/(τ² + 1/years): 0.29 on ten years if true Sharpes spread with
τ = 0.2, so that the best of 1 000 at an apparent 1.02 is worth 0.29 (A19) [A].

### 5.4 Replication probability

One reserve check at one-sided 5% on 2.9 years after discovery on ten (A16) [A]:

| True Sharpe | Reserve power, true candidate | Power computed from the in-sample estimate (K = 1 000) | Likelihood ratio of "replicated" |
|---|---|---|---|
| 0.5 | 21% | 71% | 4.3 |
| 1.0 | 53% | 76% | 10.5 |
| 1.5 | 82% | 86% | 16.4 |

A replication planned on the in-sample estimate expects 71% where the truth is 21%. The
likelihood ratio of a replication is 4 to 16, matching what BENCH-01 measured (25% to 63%
against 4–7%; `EVIDENCE_PROTECTION.md` §6) [R]: one answer moves belief modestly. "Not
replicated" is weak evidence against a true candidate of plausible size, since most true ones
fail too.

Simulated (B7, B9) [S]: promoted true candidates replicated in 33%, 40% and 53% at member
Sharpe 0.48, 0.96 and 1.44, promoted false ones in 0–4% (5–6% for the unadjusted rule); an
effect that had ended replicated in 4.4–4.9%, and in 7.3–9.4% under drift regimes, where the
B1-style reserve statistic is oversized.

What a reserve cannot see (A15, table A16): a defect shared by both periods shifts both
statistics. A common shift of 0.5 or 1.0 z raises the false replication rate from 5% to 13%
and 26% and lowers the likelihood ratio from 10.5 to 5.7 and 3.3. The centring bias of
price-derived rules (probe A: 12–19% at 700 rows) [R] and point-in-time errors are of this
kind.

### 5.5 The evidence ladder for priors of 1%, 5% and 20%

Table A17 [A], family of 1 000, stages independent given the truth:

| Stage | P(pass \| true), Sharpe 0.5 / 1.0 | P(pass \| false) | Likelihood ratio | PPV after, prior 1% | prior 5% | prior 20% | True candidate reaches it |
|---|---|---|---|---|---|---|---|
| E2: family-adjusted 10%, 10 y | 1.7% / 29% | 0.010% | 160 / 2 790 | 62% / 97% | 89% / 99% | 98% / 100% | 1.7% / 29% |
| R1: reserve check 5%, 2.9 y | 21% / 53% | 5% | 4.3 / 10.5 | 87% / 100% | 97% / 100% | 99% / 100% | 0.36% / 15% |
| P1: prospective 5%, 2 y | 17% / 41% | 5% | 3.5 / 8.2 | 96% / 100% | 99% / 100% | 100% / 100% | 0.06% / 6.3% |
| P2: prospective 5%, 5 y instead | 30% / 72% | 5% | 6.0 / 14.5 | 98% / 100% | 100% / 100% | 100% / 100% | 0.11% / 11% |

With rates measured on the B1 statistic elsewhere in the repository [R] the ladder reads: E2
likelihood ratio 190 (weaker planted effects) to 770, R1 4.5 to 10; PPV after E2 66% / 91% /
98% and after R1 90% / 98% / 99.5% for the weaker effects (A17). Those inputs come from a
statistic that is not accepted and must be re-measured on the final core.

The ladder shows where the lab's problem is. With valid tests the grades are strong evidence;
almost no true candidate of plausible size climbs them (0.1% of true Sharpe-0.5 candidates
reach a five-year prospective confirmation, 11% of true Sharpe-1.0 ones). The binding
constraint is power, and the evidence that false candidates climb the ladder comes entirely
from invalid steps: uncounted trials, biased statistics, shared defects.

### 5.6 Correlated candidate families

Covered in §3.10 and B7: correlation lowers the bar a joint test needs (23 effective tests
for 1 000 at r = 0.8), concentrates false discoveries, and makes the unit of discovery the
family. The lab should count *concepts found* (the "true families found" column), never
members promoted.

One further effect showed in the 20%-prior rows of B7 and is worth stating [S]: ten
independent true signals of that strength make returns strongly predictable, every one of
them acts as a "regime" for the tests of the others, and the share of true families found
falls from 40% (prior 1%) to 20% (5%) and 6.5% (20%) at the same effect size. Those rows are
a stress case (their combined ideal Sharpe is far outside the planning range), but the
mechanism is general: unmodelled predictability of any origin inflates the variance of every
persistent rule's statistic.

### 5.7 When more research is useful, and when it mainly adds false discoveries

More hypotheses are worth testing when [J, from the tables above]:

- they are new *concepts* with their own prior, not variations (the bar rises by 0.3–0.6 Sharpe
  per hundredfold search, a fixed handful of true concepts is diluted in proportion);
- every one is counted in a declared family and the test is valid for its feature class;
- the family's expected number of true discoveries exceeds its family-wise level;
- a confirmation slot exists for what is found. Confirmation capacity (reserve answers,
  prospective years) is fixed and small; a search that produces more candidates than can be
  confirmed only raises its own bar.

More searching mainly produces false or unusable discoveries when the multiplicity is not
counted, when candidates are variations inside known families, when the domain's history is
short (§3.7), when the effect size the search could detect is implausible (§8), and whenever
the selection uses the best-of rule: the best of 1 000 is false in 61% of searches at prior
5% and member Sharpe 0.48 (B7).

---

## 6. Reserve-data allocation

Quantitative alternatives for decision FD-7. The decision is the owner's; nothing here makes
it. Assumed throughout: boundary 2024-01-01 as proposed, activation 2026-12-01 as a planning
value (A23).

### 6.1 Discovery power against confirmation capacity

Probability that a true candidate is found (family-wise 10% over K) and then replicated once
at 5%, by the share of the history held back (A20) [A]:

| History | K | Sharpe | Found, no reserve | Reserve 10% | 22.6% (proposed on a 2014 start) | 35% | 50% | Best share |
|---|---|---|---|---|---|---|---|---|
| 2014 start, 12.9 y | 1 | 1.0 | 99% | 30% | 51% | 65% | 73% | 0.56 |
| 2014 start | 1 000 | 1.0 | 46% | 12% | 15% | 14% | 10% | 0.25 |
| 2014 start | 1 000 | 1.5 | 95% | 48% | 70% | 69% | 53% | 0.28 |
| 2020 start, 6.9 y | 1 000 | 1.0 | 14% | 2.4% | 2.8% | 2.6% | 1.9% | 0.24 |
| 2020 start | 1 000 | 1.5 | 60% | 18% | 24% | 23% | 16% | 0.26 |
| 2024 start, 2.9 y | 1 | 1.0 | 66% | 8% | 12% | 14% | 15% | 0.57 |
| 2024 start | 1 000 | 1.5 | 12% | 2.0% | 2.4% | 2.2% | 1.6% | 0.24 |

Simulated with 1 000 correlated candidates (B8, prior 5%) [S]: a true candidate was found and
replicated in 23%, 27%, 25% and 15% of searches at reserve shares of 10%, 22.6%, 35% and 50%
(member Sharpe 0.96), and in 48%, 60%, 54% and 39% (member Sharpe 1.44).

Reading:

- For searched families the optimum is a reserve of about a quarter and is flat between 15%
  and 35%. The proposed boundary sits on it for domains that start in 2014.
- For a single prespecified hypothesis the optimum is above one half: confirmation, not
  discovery, is the scarce stage.
- A reserve costs discovery power: without it a Sharpe-1.0 member of a family of 1 000 is found
  in 46% of cases, with the proposed reserve in 29% (A16). What it buys is an independent
  check now instead of years later: a 2.9-year reserve is worth 2.9 years of prospective
  waiting, minus what §6.3 takes away.
- For domains that start in 2020 or later no split gives a searched family a useful chance
  (below 3% at Sharpe 1.0).

### 6.2 Data-domain start dates

Table A21 lists four allocations per domain. For the owner's option (d), a separate manifest
for late domains, the arithmetic is: a 2024-start domain split 70/30 has 738 exploration rows
(MDE 1.75 single, 3.20 in a family of 1 000) and 317 reserve rows; unsplit it has 1 055 rows
(MDE 1.46 / 2.67). Either way only a single prespecified hypothesis with a Sharpe near 1.5
is detectable, and a reserve of 317 rows could confirm only a Sharpe of 2.7. For such domains
the realistic choices are description and prospective evidence, and a separate manifest
changes little statistically; its value would be to permit description at all [J].

### 6.3 Repeated access budgets

The proposed budgets are two checks per concept and thirty per generation at one-sided 5%.
Table A22 [A]:

| Queries | Expected false replications if all are false | P(any) | Best null z among them | Bits revealed (ternary verdicts) | Per-query level for 10% over the budget | Reserve power at Sharpe 1.0 / 1.5 at that level |
|---|---|---|---|---|---|---|
| 1 | 0.05 | 5% | 0 | 1.6 | 10% | 67% / 90% |
| 5 | 0.25 | 23% | 1.16 | 7.9 | 2% | 36% / 69% |
| 10 | 0.50 | 40% | 1.54 | 15.8 | 1% | 27% / 59% |
| 30 | 1.50 | 79% | 2.04 | 47.5 | 0.33% | 16% / 44% |
| 100 | 5.00 | 99% | 2.51 | 158 | 0.10% | 8% / 30% |

Two checks per concept give a 9.75% false replication rate for a false concept. Thirty answers
at 5% are a screen, not thirty confirmations: used to pick the best of thirty, the reserve
returns z = 2.04 for a null set. The budget is therefore better stated as a **level budget**
(the sum of declared levels per generation, which bounds the expected number of false
replications under any dependence, as `SCIENTIFIC_RATIONALE.md` D5 already adopts for
confirmations) than as a count of answers. A total of 0.10–0.20 per generation allows two to
four single checks at 5%, or one pooled check plus a few single ones.

### 6.4 Single-candidate against pooled or aggregate evaluation

Three aggregate uses of one reserve were compared (A23) [A], for m frozen candidates of which
a share θ is true with Sharpe 1.0 on 2.9 years:

| θ | m | Pooled composite, one test (r̄ = 0 / 0.1 / 0.3) | m single tests at 5%/m: any true confirmed | Replication-count test | One true candidate alone at 5% |
|---|---|---|---|---|---|
| 0.1 | 20 | 19% / 12% / 9% | 25% | 9% | 53% |
| 0.3 | 20 | 74% / 38% / 22% | 58% | 59% | 53% |
| 0.5 | 20 | 99% / 73% / 43% | 77% | 91% | 53% |
| 0.8 | 5 | 92% / 83% / 66% | 71% | 74% | 53% |
| 0.5 | 50 | 100% / 80% / 45% | 89% | 100% | 53% |

- The pooled composite gains over a single true candidate when θ·√(m / (1 + (m − 1)·r̄)) > 1.
  With independent candidates it needs m > 1/θ²; with r̄ = 0.1 it saturates at θ/√0.1, so it
  needs θ above about 0.3; with r̄ = 0.3, above 0.55.
- It answers a different question: whether the process produces anything, not which candidate
  is real. It costs one query and reveals at most 1.6 bits.
- The replication-count test (are more of m candidates replicated than chance?) is as strong
  as the composite when candidates are independent, uses m queries, and is fragile to
  correlation between candidates (over-dispersed counts).
- Simulated (B7) [S]: the pooled reserve test of the promoted set rejected in 47% and 65% of
  searches at member Sharpe 0.96 and 1.44 (prior 5%, Bonferroni), against single replication
  rates of 40% and 53%; under the global null in 0% (`garch`) and 20% (`regime`, where few
  searches promote anything and the statistic is oversized).

Justified recommendation [J]: the first reserve query of a generation should be one pooled
test of all frozen candidates with a predeclared composite; single-candidate checks should be
reserved for candidates whose *shrunk* estimate gives a predeclared reserve power of at least
one half (a Sharpe of about 1.0 on 2.9 years).

### 6.5 Generation length and prospective accumulation

A generation-2 reserve of twelve to eighteen months (`EVIDENCE_PROTECTION.md` §6) has 13–19
windows of 28 bars and detects a Sharpe of 2.0–2.5 for a single candidate (A24): too short for
single-candidate verdicts, as that document already suspects. A pooled stream of ten candidates,
half of them true with r̄ = 0.1, reaches 31–41% power at Sharpe 1.0 in that time and 63% in
three years (A24) [A]. A generation shorter than about three years should be used for pooled
checks only.

### 6.6 Summary of the alternatives of decision O-3

| Option | What it buys | What it costs | Numbers |
|---|---|---|---|
| (a) Proposed reserve, 2024-01-01 to activation | An independent check of selection now; near-optimal split for searched families on 2014 domains | Discovery power; everything from 2024 unexplorable | Found and replicated 15% (Sharpe 1.0, K = 1 000) against found 46% without; ETF era: 0 rows |
| (b) No reserve, prospective only | All history for discovery | No fast check of the first campaigns; irreversible; the wait is the reserve length | MDE in a family of 1 000: 1.26 instead of 1.44; confirmation after 2.9 y of waiting equals the reserve |
| (c) Reserve for pooled checks only | The process-level question at one query a time; no wear | No single-candidate verdict before prospective data | Pooled power 38–74% at θ = 0.3, m = 20; needs θ ≳ 0.3 |
| (d) Separate manifests for late domains | Exploration of post-2024 domains | Splits a history that is already too short | 738 + 317 rows: MDE 1.75 single, 3.2 searched |

No option makes single-candidate confirmation of an effect of plausible size (Sharpe ≤ 0.5)
possible: its reserve power is 21% under (a) and its discovery power in a family of 1 000 is
2–3% under any option.

---

## 7. Confirmation and prospective evidence

No engine is built here. `lab/conf01a.py` computes boundaries and operating characteristics;
`lab/conf01a_sim.py` stress-tests five design families on a synthetic prospective stream (a
frozen sign rule, horizon 28, five years, a look every 91 bars; position centred on its design
exposure and returns on the pre-period mean, so nothing looks ahead).

### 7.1 Theory [A]

- **Fixed horizon.** One test at a predeclared date. Most powerful for a given level and
  duration; no information before the date; exposed to an effect that decays during the wait.
- **Unadjusted repeated looks.** Overall size 8.0%, 13.0%, 17.2%, 21.4% and 28.1% for 2, 5,
  10, 20 and 60 looks at 5% (A25; Armitage, McPherson and Rowe 1969).
- **Alpha spending** (Lan and DeMets 1983). The level is spent along a predeclared function of
  information time. O'Brien–Fleming type: almost nothing early, final bound 1.74–1.84 instead
  of 1.645; power loss 1–2 points; expected duration 4.1, 3.3 and 2.7 years of five at Sharpe
  1.0, 1.5 and 2.0 with five looks. Pocock type: bounds of 2.1–2.6 throughout; power loss 5–10
  points; earlier stops (3.5, 2.4, 1.6 years with twenty looks). Exact for Gaussian statistics
  with independent increments; the implementation reproduces the published Lan–DeMets
  boundaries to 0.002.
- **Anytime-valid mixtures** (Robbins 1970; Howard et al. 2021). A nonnegative martingale that
  may be monitored continuously and stopped at will, with the level guaranteed by Ville's
  inequality. The price is a z boundary of 2.8–4.9 instead of 1.645 once 13 or more
  increments have been seen (A25). Two versions:
  plug-in variance (Gaussian theory) and self-normalised (valid for conditionally symmetric
  increments with no moment condition; de la Peña 1999).
- **Prospective evaluation** is the only source of observations independent of discovery, and
  it is slow: thirteen 28-bar windows a year, MDE Sharpe 2.49 after one year, 1.44 after three,
  1.11 after five (A24).

### 7.2 Stress test [S]

Settings chosen on tuning seeds by the declared rule (B11); 4 000 null and 2 000 alternative
simulations per cell on reporting seeds (B10). Rejection at any look under a true null,
nominal 5%:

| Design | Gaussian | t(5) | t(3) | GARCH | Drift regimes, ρ = 0.9 | Drift regimes, ρ = 0.98 |
|---|---|---|---|---|---|---|
| Fixed horizon, 182-bar batches | 5.1% | 5.3% | 4.9% | 4.9% | 5.2% | **6.6%** |
| Unadjusted looks, 28-bar batches | 20.1% | 20.7% | 20.7% | 20.1% | 24.1% | 32.8% |
| O'Brien–Fleming spending, 182-bar batches | 5.9% | 5.8% | 5.3% | 4.8% | 5.5% | **7.2%** |
| Pocock spending, 182-bar batches | 5.4% | 5.5% | 5.5% | 4.8% | 5.7% | **6.7%** |
| Mixture, plug-in variance, 56-bar batches | 0.9% | 1.1% | 1.6% | 1.9% | 2.8% | 4.5% |
| Mixture, self-normalised, 14-bar batches | 0.6% | 0.4% | 0.4% | 0.5% | 1.7% | 4.8% |

Power and mean time to a decision (five years when there is no rejection), world `garch`:

| Design | Sharpe 0.5 | Sharpe 1.0 | Sharpe 1.5 | Sharpe 1.0, effect in half of the regimes |
|---|---|---|---|---|
| Fixed horizon | 29%, 5.0 y | 66%, 5.0 y | 87%, 5.0 y | 51% |
| Unadjusted looks (invalid) | 54%, 3.4 y | 85%, 2.3 y | 96%, 1.7 y | 76% |
| O'Brien–Fleming spending | 28%, 4.7 y | 62%, 4.3 y | 86%, 3.9 y | 49% |
| Pocock spending | 21%, 4.6 y | 50%, 4.1 y | 76%, 3.6 y | 39% |
| Mixture, plug-in | 10%, 4.8 y | 31%, 4.4 y | 51%, 4.0 y | 31% |
| Mixture, self-normalised | 7%, 4.9 y | 32%, 4.5 y | 67%, 3.8 y | 35% |

Findings:

1. **Heavy tails did not break any design**, including t(3) with infinite kurtosis, once the
   statistic is formed from batch sums.
2. **Dependence did.** With batches of 14 to 91 bars no fixed-horizon or alpha-spending
   setting held its level in the regime world with a slow signal (6.0–15.3% on tuning seeds,
   `tuning.json`); only 182-bar batches came close, and on reporting seeds they still gave
   6.6–7.2%. With so few batches the alpha-spending designs also run slightly above their
   level without any dependence (5.3–5.9% in the Gaussian and heavy-tailed worlds). The
   O'Brien–Fleming family did not satisfy the declared tuning criterion at all (worst null
   rate 174 of 3 000, in the t(3) world, against a limit of 173.9) and is reported with its
   fallback setting.
   Sequential designs inherit the dependence problem of §3.4 and need the block design of the
   final inference core; they cannot be validated before it.
3. **The self-normalised mixture held its level in every world** (at most 4.8%, interval
   4.2–5.5), with no variance estimate and no moment assumption. Its price is half the power at
   Sharpe 1.0 (32% against 66%) and a quarter less at 1.5 (67% against 87%).
4. **Early stopping saves little at plausible effect sizes**: 0.3 years at Sharpe 0.5, 0.7 at
   1.0, 1.1 at 1.5 for the O'Brien–Fleming type. Sequential designs pay off only for effects
   too large to be plausible, or as protection against harm.
5. An effect confined to half of the regimes costs the fixed-horizon and alpha-spending
   designs 11–28 points of power at Sharpe 1.0–1.5. The mixtures, which can stop while the
   effect is on, lose 0–14.

### 7.3 Theoretically justified against empirically stress-tested

| Method | Theoretically justified under | Stress-tested here | Result |
|---|---|---|---|
| Fixed-horizon batch t-test | Independent, symmetric batch means (Ibragimov and Müller 2010) | Six null worlds, 4 000 simulations | Holds in five; 6.6% under drift regimes with a slow signal |
| Lan–DeMets spending on a batch statistic | Gaussian statistic, independent increments, information ∝ time | The same | 4.8–5.9% in five; 6.7–7.2% in the sixth; boundaries exact in theory (tested against published constants) |
| Normal mixture, plug-in variance | Independent Gaussian increments with known variance | The same | Conservative everywhere (0.9–4.5%); not guaranteed |
| Self-normalised mixture | Conditionally symmetric martingale differences, no moments | The same | Holds everywhere (0.4–4.8%) |
| Catoni-style confidence sequences (Wang and Ramdas 2023) | Bounded variance only | **Not implemented, not tested** | Candidate for CONF-01 M2 where symmetry fails |
| Betting e-processes for bounded outcomes | Bounded observations | Not tested | Relevant to probability forecasts of the risk track |
| Pooled composite test | Valid marginal test of the composite | Reserve only, in experiment `search` | 0% under the global null in `garch`; oversized in `regime` |
| Alpha-investing and online FDR | Valid p-values and restricted dependence | Not tested | Not recommended (as `SCIENTIFIC_RATIONALE.md` D5) |

Not tested at all: skewed batch sums (path targets, option-like payoffs), the engine's causal
centring inside a sequential design, effects that decay during monitoring, unequal information
per calendar interval, more than one candidate monitored at once.

### 7.4 Suitability under dependence, heavy tails and changing regimes [J]

- Under **dependence**, use few looks on long blocks (annual looks on the accepted block
  statistic) rather than many looks on short batches. Fewer looks cost almost nothing (A25:
  five looks behave like twenty).
- Under **heavy tails**, batch-level statistics are adequate; the self-normalised mixture is
  the safest monitor.
- Under **changing regimes**, no design protects against an effect that exists in the regime
  in which the test happens to run. The remedy is duration that spans regimes, which conflicts
  with early stopping; a prospective confirmation shorter than a regime confirms the regime.
- A reasonable shape for CONF-01 M2: O'Brien–Fleming-type spending with annual looks as the
  primary design, the self-normalised mixture as a continuously monitored secondary process
  (declared as such), both on the accepted block statistic, both measured again on that
  statistic.

### 7.5 The risk track

Table B12 [S]: two-state volatility world, state length 60 bars, t(5) shocks, one-sided 5%
test that the log realised variance of the next h bars is higher after a high-volatility
signal. Power at a volatility ratio of 1.5:

| Horizon | 180 days | 365 days | 730 days | 1 825 days | 3 652 days |
|---|---|---|---|---|---|
| 1, accurate state | 55% | 87% | 99% | 100% | 100% |
| 7, accurate state | 55% | 89% | 100% | 100% | 100% |
| 28, accurate state | — | 47% | 80% | 99% | 100% |
| 90, accurate state | — | — | — | 45% | 69% |
| 7, state 75% accurate | 21% | 38% | 66% | 96% | 100% |
| 28, state 75% accurate | — | 22% | 32% | 62% | 86% |
| 28, binary target (decline of one standard deviation) | — | 11% | 16% | 24% | 40% |

The same number of days gives a return effect of Sharpe 1.0 a power of 17%, 26%, 41%, 72% and
94%. PLAN-01's assumption that risk targets are much easier to validate than return direction
(§11.2) holds [S] with three qualifications: the horizon must not exceed the life of the state
(at 90 bars against a 60-bar state the advantage is gone); the target must be continuous (a
binary drawdown event wastes most of the information, in line with DEC-01's 20% for a path
quantile at 28 bars [R]); and the signal must be accurate. Null rejection was 4–8% across
cells.

---

## 8. A power-first framework for choosing what to study

`lab.conf01a.triage` classifies a question from stated inputs only: years of usable data,
number of hypotheses and their correlation, design effect, number of regimes and assumed
between-regime spread, number of independent episodes. It needs no outcome. Thresholds are
proposals for the owner (A26), not policy.

- **Confirmable**: one prespecified test has at least 80% power at the top of the plausible
  range (timing Sharpe 1.0).
- **Pooled**: power between 20% and 80%. Worth carrying as a candidate with a shrunk estimate;
  confirmable only inside a pooled stream or over more time.
- **Descriptive**: power below 20%, or fewer than twelve independent episodes. Report base
  rates and intervals; run no confirmatory test.

Examples (A26) [A]:

| Question | Class | Power at Sharpe 1.0 | MDE Sharpe |
|---|---|---|---|
| One prespecified timing rule, exogenous signal, ten years | confirmable | 94% | 0.79 |
| The same on the 2.9-year reserve | pooled | 53% | 1.46 |
| The same on one year of prospective data | pooled | 26% | 2.49 |
| Member of a family of 1 000 independent hypotheses | pooled | 29% | 1.44 |
| Member of a search of 1 000 000 | descriptive | 2% | 1.91 |
| Slow state rule under drift regimes (design effect 3) | pooled | 57% | 1.36 |
| Claim about the next regime, four regimes, Sharpe spread 1.0 | pooled | 54% | 1.42 |
| Domain that starts in 2020 | pooled | 64% | 1.24 |
| Deep-drawdown rule, four episodes | descriptive | — | — |

The class says nothing about admissibility: a rule computed from the price itself is not
admitted by the I1 statistic whatever its power.

Answers to the questions of the assignment:

1. **Which effect sizes could be detected?** On ten years, a rule Sharpe of 0.8 for one
   prespecified exogenous rule (break-even drift 45% a year); 1.4 inside a family of 1 000;
   1.9 in a search of a million; 1.4 for slow rules under regime stress. On the reserve 1.5;
   on one year of prospective data 2.5. In ideal-signal terms divide by the capture of A3
   (0.2–0.8).
2. **Which hypotheses need more independent observations?** Those whose sample is counted in
   regimes or episodes (regime-conditional rules, drawdown and capitulation rules, slow
   valuation states), those on domains that start after 2020, and any return-timing effect
   with a rule Sharpe below about 0.7. More rows of the same history do not supply them; more
   calendar time, or genuinely independent venues or assets if a mechanism implies the same
   signature there, does.
3. **Which should be studied descriptively?** Everything in the descriptive class: deep
   drawdowns, post-2022 domains under search, searches of 10⁵ or more, claims about a single
   regime. For these the honest product is a base rate with its interval and the episode
   count, with no test.
4. **When are pooled tests preferable?** When θ·√(m / (1 + (m − 1)·r̄)) > 1: several weakly
   correlated candidates of which a third or more are expected to be true. Otherwise a single
   test of the best-supported candidate is stronger (§6.4).
5. **When are additional data domains worth more than longer histories?** A new domain is
   worth more when it supplies a new *concept* with a prior of its own and a fast-renewing
   signal (§3.11, row 2), or when it measures risk. A longer history is worth more when the
   question is a return effect on a slow signal or a regime-level claim, because only calendar
   time adds regimes. A domain with under about eight years of history cannot support a search
   of 1 000 for return effects (A21); its use is descriptive and prospective.
6. **How to prioritise without re-exploiting the same outcomes?** By ranking questions before
   any outcome is read, on inputs that need none: (i) class by `triage`; (ii) the family's
   expected true discoveries (prior × K × power) against its family-wise level; (iii) cost in
   confirmation capacity (level budget, prospective years); (iv) exposure of the period in
   `lab/legacy_exposure.json`. A question is opened only if it is confirmable or contributes
   to a declared pooled stream; descriptive questions are answered once, with all outcomes
   reported, and are not re-opened for confirmation on the same history. Every promoted
   candidate carries its shrunk estimate and its predeclared reserve power, and reserve
   queries are spent in order of that power.

---

## 9. What holds independently of STAT-02, and what needs the final inference design

**Independent of the final inference design** (information limits, arithmetic or Gaussian
theory; any valid unweighted test is bounded by them):

- expected z = Sharpe × √(years / design effect) as an upper bound, and with it the duration
  table (A8), the minimum detectable Sharpe (A6) and their economic translations (A7);
- the counts of windows, regimes and episodes, the drift standard error, the rare-event limits
  (A1, A11) and the loss from missing bars (A12);
- the variance inflation of naive statistics under overlap and drift regimes (A2, A4, B1),
  and the between-regime ceiling (A13);
- the capture of a signal by a holding period (A3) under assumption A8;
- the critical values of a search, the effective number of tests and the expected best null
  (A14), given valid marginal tests;
- the PPV identity and its criterion, the ladder algebra, the exaggeration of selected
  estimates and the replication arithmetic (A15–A17) as functions of power and level;
- the split optimum being flat around a quarter for searched families (A20), the budget
  arithmetic (A22) and the pooled-test condition (A23);
- alpha-spending boundaries and the cost of anytime validity for Gaussian statistics (A25);
- the ranking of risk against return targets (A10, B12), which rests on moments.

**Dependent on the final inference design** (must be re-measured on the accepted core):

- the actual size of every test under dependence, and therefore every false-positive rate
  that enters a PPV or a likelihood ratio (assumption A14);
- the efficiency of the accepted statistic relative to the bound: the number of batches it
  forms, the share of trials it admits (47–100% in B6), and its power on reserve-sized samples
  and long horizons, where B1 and I1 differ most;
- whether a volatility-weighted or otherwise more efficient statistic recovers part of the
  bound under volatility clustering (not measured here);
- the power of the family test, its tail resolution with few batches, and the effective number
  of tests it achieves;
- the level of any sequential design, which needs the block structure of the accepted
  statistic (§7.2);
- the treatment of price-derived rules (bias, admissibility), which decides whether trend, dip
  and drawdown questions can be tested at all;
- the reserve statistic and its size under regimes (7–9% in B9 for the B1 form);
- selection-corrected estimates, which need the joint distribution of the accepted statistic.

A practical rule: tables A1–A26 can be quoted now with their assumptions; of the B tables, B1,
B5 and B12 describe worlds and naive statistics and stand; B2–B4 and B6–B10 use B1-style or
candidate statistics and are to be re-run on the accepted core.

---

## 10. Recommendations for completing CONF-01

After the statistical core is accepted:

1. **M1, power tables.** Re-run `size_power` and `comparators` with the accepted statistic in
   place of the B1-style batch test (one function to replace in `lab/conf01a_sim.py`), on fresh
   reporting seeds, and publish per admitted cell: batches formed, admitted share, power, MDE
   in Sharpe and break-even drift. Report every measured power next to the bound of A5 as an
   efficiency.
2. **M1, information accounting.** Have every trial record carry its information inputs: years,
   non-overlapping windows, episodes, regimes spanned, design-effect proxy (weight memory),
   batches, and the MDE that follows. PLAN-01 §4.6 already asks for the counts; the MDE in
   economic units is the addition.
3. **Evidence ladder (criterion d).** Measure the likelihood ratio of each grade on BENCH-01
   tournament worlds with the accepted core for priors of 1%, 5% and 20%, and report
   prior × K × power against the family-wise level for each family, since that comparison
   decides the PPV (§5.2).
4. **Reserve economics (criterion f, decision FD-7).** Present the owner with §6.6 re-measured
   on the accepted reserve statistic. State budgets as a level budget per generation. Make the
   first query of a generation a pooled test.
5. **Pooled stream (criterion e).** Define the composite before outcomes (equal weights in the
   direction found, or weights from shrunk estimates), and measure its gain on tournament
   worlds as a function of θ and r̄; the analytic condition is the acceptance target.
6. **Sequential designs (criterion a).** Primary: O'Brien–Fleming-type spending with annual
   looks on the accepted block statistic. Secondary monitor: the self-normalised mixture. Add
   a Catoni-style confidence sequence for skewed targets. Stress worlds must include drift
   regimes with slow signals, t(3) shocks and skewed batch sums; the regime world with
   ρ = 0.98 is the cell that failed here.
7. **Selection-corrected estimates (criterion c).** Start from the shrinkage of §5.3 and a
   conditional (truncated) estimator; the acceptance target is the measured exaggeration of
   1.5–3.2 in B7 going to about 1.
8. **Risk track.** Use continuous, variance-type targets with proper scores, horizons within
   the life of the state, and state the expected time to confirmation from B12-type tables
   before a forecast series is opened.
9. **Seeds.** This task used tuning seeds 15 000–17 999 (and 10 000–10 199, 14 000–14 019,
   19 000–19 199 in the dry run) and reporting seeds 50 000–51 999, 60 000–60 299,
   70 000–73 999 and 80 000–81 999 of namespace 123. CONF-01 should report on seeds outside
   these ranges.

---

## 11. Limits of this work

- **No real data.** The number of regimes, episodes and the persistence of real indicators are
  inputs here, not measurements. The planning volatility, drift stress and regime length come
  from `lab.worlds` and `lab.stress_worlds` and are not validated against the market.
- **One effect mechanism.** A linear effect of an exogenous AR(1) signal on the next bar.
  Threshold, interaction, delayed and event-type effects are not simulated; BENCH-01's effect
  library covers them and should be used in CONF-01.
- **No price-derived rules.** Trend, dip and drawdown rules are biased under the null [R];
  none of the power numbers applies to them.
- **Statistics are instruments.** The batch test is the B1 form. Its measured size under
  regimes (5.5–11.7%) is a property of that form.
- **Search experiment.** One family structure (50 × 20, r = 0.8), one horizon, one
  persistence, 300 worlds. The 20%-prior rows are a stress case (§5.6).
- **Sequential experiment.** One rule, one horizon, quarterly looks, five years. The tuning
  rule selected settings at the edge of the level; reporting seeds show 6.6–7.2% in one world.
- **Comparators.** 500 simulations per cell; intervals of ±2 to ±4 points.
- **Equicorrelation** stands in for all family structures in the analytic multiplicity tables.
- **Analytic PPV tables assume point effects**; a continuum of small effects makes selection
  worse.
- **Literature.** Eight references were checked against primary pages during this task; the
  others are cited from memory and marked so in `REFERENCES.md`.

Disagreements with, or qualifications of, PLAN-01 and related documents:

1. §9.1 item 7 (a promoted candidate is more likely false than true) holds only when
   prior × K × power is below the family-wise level; with valid family-wise control the usual
   failure is that nothing true is found, not that false things are promoted (§5.2).
2. §4.11 (the pooled stream "has more power than any single candidate") holds only when
   θ·√(m / (1 + (m − 1)·r̄)) > 1 (§6.4).
3. §4.10 (risk state "prospectively confirmable within months") holds for horizons of days to
   a week with an accurate state and a continuous target; at 28 bars it takes about two years
   and at 90 bars more than five (§7.5). This refines DEC-01's reading rather than
   contradicting it.
4. The reserve is described as about 700 bars in PLAN-01 and `EVIDENCE_PROTECTION.md`; from
   2024-01-01 to an activation at the end of 2026 it is about 1 065 bars. All reserve numbers
   here use 1 065 and scale with √rows.
5. CONF-01's order "alpha spending, then anytime-valid processes" stands, with the finding
   that alpha spending on short batches does not hold its level under regime dependence and
   must wait for the accepted block statistic (§7.2).
6. Reserve budgets as counts of answers (two per concept, thirty per generation) understate
   the error they allow; a level budget is proposed instead (§6.3).

---

## 12. Reproduction

    pip install -r requirements-lab.txt
    python -m unittest tests.test_lab_conf01a tests.test_lab_conf01a_sim tests.test_lab_conf01a_tables
    python -m lab.conf01a_sim --declare --out docs/lab/results/conf01a/declaration.json
    python -m lab.conf01a_sim --suite tune --out docs/lab/results/conf01a/tuning.json
    python -m lab.conf01a_sim --suite report --out docs/lab/results/conf01a/report.json
    python -m lab.conf01a_tables --compact docs/lab/results/conf01a/report.json
    python -m lab.conf01a_tables --analytic docs/lab/results/conf01a/analytic.json
    python -m lab.conf01a_tables --render docs/lab/results/conf01a --out docs/lab/results/conf01a/tables.md

The tuning suite takes about 20 seconds and the reporting suite about 19 minutes on two cores
(Python 3.12.3, numpy 2.5.5, scipy 1.18.1). `--suite check` repeats the report at a tenth of
the scale on tuning seeds; `--suite smoke` runs every experiment at toy scale on test seeds.
Result files carry the hash of `lab/conf01a.py`, `lab/conf01a_worlds.py` and
`lab/conf01a_sim.py`; `analytic.json` carries the hash of `lab/conf01a.py` and
`lab/conf01a_tables.py`. Tests compare both with the code and re-render `tables.md`.
