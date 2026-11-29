# VAL-01 — Blind adversarial review of the inference layer

**Status:** complete for the scope of PLAN-01 §7 VAL-01, with the limits listed in §9. Synthetic
data only. Nothing here is evidence about the Bitcoin market, and nothing in it activates policy
v7 or authorises research on real outcomes.

| | |
|---|---|
| Branch / base | `dev/val-01` from B1 `{{meta:base_sha}}` |
| Blindness | No branch, design, correction or result of STAT-01 or of any other worker was fetched or read. Inputs: B1 only. |
| Files edited under `lab/` | None |
| Result file | `validation/val01/result.json`, simulation code hash `{{meta:code_sha256}}`, lab compute fingerprint `{{meta:lab_compute_fingerprint}}` |
| Reproduce | `python validation/val01/run.py --all --out validation/val01/result.json`, then `python validation/val01/tables.py validation/val01/result.json --build validation/val01/report_template.md docs/lab/reviews/VAL-01.md` |

Every table below is printed from `result.json` by `validation/val01/tables.py`; no number in a
table was typed by hand. Rates are followed by their 95% Wilson interval. **F** marks a
statistic whose interval lies entirely above 1.5 × nominal, `?` one whose interval straddles
that line. Figures in parentheses are the plan's (§2.3).

## 1. Result in brief

1. **The independent implementation agrees with the lab** on 13 of 13 fixed inputs to better
   than 1e-12, and on the first 20 worlds of every simulated cell (largest difference
   {{xcheck}}). The lab computes what its documents say, with one exception: for per-decision
   families with a decision step above one the purge gap does not do what the written rule
   requires (failure 7).
2. **Probes A, B, C, D and E of the plan are confirmed** with independent worlds, seeds and
   code (§4). Probe B needs a qualification the plan does not make: at 2 500 rows the
   promotion rule's `suspect_leak` flag holds most of the false candidates, so far fewer are
   promoted to E2 than the family test rejects; the protection fades as the sample grows.
3. **Ten failures are ranked below.** Three are new and severe: `forward_min_return` rejects
   in most null worlds when volatility has levels and a feature trends, although returns are
   unpredictable; trending or cycle-clock features are "discovered" whenever the expected
   return changes once over the sample; and a plugin that selects on the full sample passes
   the truncation test in 41.3% to 42.9% of null worlds and is then judged as a clean test.
4. **Ten attack classes found nothing** (§6): skewed and jumpy returns, very heavy tails, long
   memory and asymmetry in volatility, volatility regimes and breaks, calendar effects,
   decision steps above one, rare on-states, blocks of missing feature values, short samples
   and the controls baseline all stayed below 1.5 × nominal for features unrelated to the
   price, as did one-sided families of such features and the lab's own benchmark setting.
5. **The per-bar series with batch means is sound where its stated assumption holds and the
   feature is unrelated to the price.** Every failure comes from one of four sources:
   positions that depend on past returns (5, 8); expected returns or expected labels that are
   persistent (2, 3, 4, 10); a family, signal or sign chosen with knowledge of outcomes
   (1, 6); and two defects of code paths (7, 9).

{{summary}}

The second column of rates is the bare test, the third what `Engine.decide` promotes after its
flags. Failures are ranked by, in this order: whether a false grade (E2 or R1) results rather
than an E1 note; distance from nominal; plausibility of the world for Bitcoin; whether an
existing guard reduces it.

## 2. Method

### 2.1 What a null world is

"The lab rejects too often under the null" needs a statement of which null. Two are used, and
every world records its own in `truth["null"]`:

- **N1.** Returns are a martingale difference around a constant mean. Nothing in the past
  predicts them. This is the null the lab's inference assumes (`SCIENTIFIC_RATIONALE.md` D1).
  A failure under N1 is a failure of the method on its own terms.
- **N2.** The expected return has a latent or deterministic component that is independent of
  every feature column; signs and phases are randomised. The population timing covariance of
  a feature rule is exactly zero, but returns are predictable from their own past, so the
  lab's assumption is violated on purpose. A failure under N2 is a failure of robustness to a
  condition the rationale names as unmeasured (§4 items 5 and 7). Rules computed from the
  price are not null in an N2 world and are never judged there.

### 2.2 What "the lab rejects" means

The lab makes four decisions from the same statistic. Each simulated statistic is tied to one:

| Statistic in the tables | Lab decision | Nominal |
|---|---|---|
| Two-sided 5% | `trial_statistics` verdict `unadjusted_signal` (an E1 note) | 5% |
| Favourable / unfavourable 5% | One-sided t-test of `reserve_check` (`replicated` when the discovery direction is that tail), and a signed hypothesis in a family | 5% |
| Any at 5% / any at 10% | `sign_flip_max_t`: some member's adjusted p at or below the level | 5% / 10% |
| Promoted to E2 | `Engine.decide`: adjusted p ≤ 0.10 and no `few_episodes` or `suspect_leak` flag | 10% |

Single trials go through `engine.compute` and `engine.trial_statistics`, families through
`engine.family_matrix`, `evaluate.batch_matrix` and `evaluate.sign_flip_max_t` with the policy's
4 999 sign patterns, reserve checks through the statistical lines of `Engine.reserve_check`.
All calls into the lab are in `validation/val01/harness.py`, class `Lab`.

### 2.3 Failure rule, seeds, executions and multiplicity

- A statistic is a **failure** when the lower end of its 95% Wilson interval is above
  1.5 × nominal and it rests on at least 2 000 usable simulations. Statistics that meet the
  first condition on fewer are shown and called supporting.
- **Tuning and reporting are separate.** World parameters were chosen in three scans on
  tuning seeds (0 upward; `validation/val01/tuning.json`, 300 to 900 simulations a cell). The
  reporting cells run on reporting seeds (1 000 000 upward), fixed inputs on 9 000 000
  upward. Random streams are `[102, stream, seed, component]`.
- **The reporting cells were executed three times, and this is the third.** The first
  execution was interrupted in its last two cells. The second was complete; the 75 cells
  common to the first two were identical to the last digit. Before the third, and with
  knowledge of the second, three things were changed, once: (a) the simulation count was
  raised in fifteen cells so that statistics with unusable worlds reach 2 000 usable trials
  (the five cells of probe B, 2 000 → 2 200, its 4 000-row cell from 1 000;
  `T.regime.randomwalk` and the six volatility cells of failure 2, 2 000 → 2 200; the three
  `linear_wf` cells, 2 000 → 2 500); (b) one cell was
  added to probe B (5 500 rows) because the 4 000-row cell suggested that the flag protects
  less in longer samples; (c) two end-to-end cells were added (§8). No cell was removed and
  no parameter of an existing cell was changed. A count raised after a first look is a mild
  form of optional stopping; it was done once, for every affected cell. Of the 1 257
  statistics the second and third executions share, two changed verdict, both out of
  inconclusive (one to clear, one to failure); none moved between failure and clear.
- **Multiplicity.** The file holds {{meta:statistics_with_a_nominal_level}} statistics with a
  nominal level, each tested at 95%, so a few marginal calls are expected by chance.
  `failure_worlds.json` therefore carries a Bonferroni-adjusted lower bound for every failure
  statistic; {{meta:failures_surviving_bonferroni}} of them stay above 1.5 × nominal after
  that adjustment, and every failure class of §5 contains statistics that do.

## 3. Independent implementation and agreement

`validation/val01/indep.py` re-implements the label, the per-bar tranche series, the
per-decision series, the batch rule, the batch-means t-test and the sign-flip maximum from
`CONTRACT_AND_LEDGER.md` §1 and `SCIENTIFIC_RATIONALE.md` D1–D2. It imports nothing from `lab`
and uses different algorithms (scatter-add instead of cumulative sums, direct variances,
pandas rolling windows).

{{agreement}}

- **One convention is taken from the code, not from a definition:** how random sign patterns
  are drawn. With it the adjusted p-values are identical; with patterns from an unrelated
  generator they agree within the Monte Carlo error of the draw.
- **One discrepancy, explained.** Input F5 agrees only when the lab's purge gap is imposed.
  The written rule (`evaluate.batch_matrix`: "label windows in different batches share no
  prices") needs 27 calendar rows for a 28-bar label; `engine.family_matrix` passes
  `ceil(horizon / step) − 1 = 3`. See failure 7.
- **A cosmetic one.** `sign_flip_t` says all patterns are enumerated "with q ≤ 12"; with the
  policy's 4 999 flips the code also enumerates q = 13 (8 192 patterns). Harmless.
- **Not re-implemented:** walk-forward fitting (`linear_wf`, `controls`) and plugins. Those
  paths were attacked through the lab's own code only.

## 4. Verdict on the probes of the plan

### Probe A — price-derived rules under unpredictable returns: **confirmed**

GARCH(1,1) volatility, Student-t(5) shocks, N1.

{{probe_a}}

Gaussian returns with constant volatility give the same picture, so the effect owes nothing to
heavy tails or volatility clustering:

{{probe_a_gauss}}

The two-sided verdict moves far less than the tails, as the plan says: of the 32 rule, sample
and world combinations one fails two-sided (`A.gauss.rows700`, dip rule, 90 bars), eleven are
inconclusive and twenty are clear. One qualification about reach: with the default `missing.max_fraction` of
0.5 the engine returns `insufficient_data` for a 365-bar window on 700 rows (coverage 0.46), so
the 700-row dip cells are reachable through `Engine.run` only with a raised `max_fraction` or
a `data.start`, and through `reserve_check`, which has no coverage rule. The reserve route is
measured in failure 5.

### Probe B — slow regimes and level rules: **confirmed, with a qualification**

Expected return ±0.3% a day in a latent regime (N2), six unrelated AR(1) features, the plan's
48-rule level family. "One level test" is the engine's trial verdict for `f3 raw>0 h28`.

{{probe_b}}

Persistence without drift is harmless, and more rows do not help the test. The qualification
is the fourth column. `Engine.decide` holds a candidate whose position–outcome correlation is
0.3 or more (`suspect_leak`), and in these worlds a spurious association strong enough to pass
the family test usually is that strong, so at 2 500 rows most false candidates are held. The
flag was not designed for this, and it binds less in a longer sample, where a smaller
correlation is already significant: see the 4 000- and 5 500-row rows. A scan of smaller
regime amplitudes on tuning seeds found no amplitude at which E2 promotions at 2 500 rows
exceed 1.5 × nominal. Held candidates remain in the ledger with their adjusted p-value.

### Probe C — post-hoc "fixed" family: **confirmed**

{{f_posthoc}}

The cell applies `evaluate_family` and `decide` without a ledger. The same workflow through
the real `Engine` and ledger gave identical decisions in 25 of 25 worlds; the engine accepted
every post-hoc family and answered all its members as duplicates. This is a defect of family
identity, not of the statistic: the max-statistic is correct for the family it is shown.

### Probe D — missing price bar: **confirmed, and worse for families**

{{probe_d}}

Cause: `differential` centres returns with `r.mean()`, which is NaN as soon as one return is.
The trial is recorded as `inconclusive` with t = 0 and p = 1 rather than as `insufficient_data`
or an error, so the ledger holds a negative-looking record of a trial that was never judged.
A family on the same data cannot be evaluated at all. The per-decision path drops the affected
decisions and is otherwise unaffected. Only interior gaps matter; leading and trailing missing
prices are handled.

### Probe E — power: **confirmed**

{{probe_e}}

These are power figures on an independent planted world, not error rates. The last rate
column is the share of searches that promote a rule not built on the planted feature while an
effect is present.

## 5. Ranked failures

Each failure statistic has a record in `validation/val01/failure_worlds.json` (generator,
parameters, seeds, measured rate, mechanism, plausibility for Bitcoin) and is reproduced by
`python validation/val01/run.py --cells <cell id>`.

### Failure 1 — a "fixed" family declared after its members' outcomes are known

Table and engine check under probe C. *Mechanism.* The engine cannot tell a family listed
before any outcome from one assembled out of the best members of an earlier adaptive family;
the members are answered from the ledger, the adjustment covers only the listed few, and
`decide` treats the family as fixed and complete. *Plausibility.* Any person or agent that
iterates does this without intent. *Minimal reproduction.* `--cells C.posthoc`.

### Failure 2 — `forward_min_return` when volatility has levels and a feature is slow

{{f_minret}}

*World.* Returns are N1 in every row: no drift regime, no predictability. Daily volatility
changes once by a factor of 1.8 or 4 at a random date, or switches between 1% and 6% a day in
700-bar regimes, or has long memory; features trend or have persistence 0.999 and are
independent of the price. *Mechanism.* The expected worst move over the horizon scales with
volatility, so the label has a persistent mean wherever volatility has levels, and a slow
feature correlates with it by the spurious-regression mechanism of failures 3 and 4. The
exposure-matched baseline removes the average label, not its volatility-driven level.
*Boundary.* Ordinary GARCH volatility with stationary features is clear (last rows), and
long-memory volatility with persistence 0.995 is marginal. With persistence 0.999 instead of
a trend the family test fails but `suspect_leak` holds the candidates. The log-return target
is unaffected in the same worlds (§6, `D.volbreak4.trend3`). *Plausibility for Bitcoin.* High:
its volatility has fallen by a large factor over its history and moves in long regimes, and a
factor of 1.8 is modest. *Minimal reproduction.* `--cells M.volbreak1.8.trend3.gauss`
(Gaussian shocks, one rule).

### Failure 3 — trending, cycle or random-walk features when the expected return changes

{{f_trends}}

*World.* Features AR(1) with persistence 0.9 plus a linear trend whose standard deviation over
the sample is three times that of the noise, each with an independent random sign. The
expected return steps once at a random date in the middle 40% of the sample, from 0.2% (or
0.1%) a day above its average to as much below or the reverse, or moves linearly between the
same two levels, or follows 700-bar regimes. *Mechanism.* The limit of probe B: a trending
feature is a step in time, any change of the mean return over the sample is attributed to it,
and batch means on either side of the change agree in sign. `suspect_leak` does not hold
these candidates. *Controls.* The same features with unpredictable returns, and the same
shift without trends, are at their level (last three single rows, last family row).
*Plausibility for Bitcoin.* High: hash rate, supply, addresses and stablecoin capitalisation
trend, halving-cycle clocks are popular, and average returns have declined across cycles. A
step of 0.4% a day is large and of the size seen between the first cycles and the later ones;
the 0.2% step still fails. *Minimal reproduction.* `--cells T.break0.002.trend3.gauss`
(Gaussian returns, constant volatility, one rule).

### Failure 4 — slow drift regimes with persistent features

Table and qualification under probe B. *Mechanism.* Neighbouring batch means carry the same
product of a persistent position and a persistent expected return and are positively
correlated; the effective sample is the number of regime episodes, not 40 batches.
*Plausibility.* High: a handful of multi-year phases, and valuation, on-chain and macro
features on the same time scale. *Minimal reproduction.* `--cells B.len700.rho0.999`.

### Failure 5 — price-derived rules beyond probe A

Reserve check on the last 700 rows of a 3 200-row world, direction as the bias favours it
(`+` for the dip rule, `−` for trend and momentum); `f3_z90` is the unrelated control:

{{f_reserve}}

Families of twelve price rules, two-sided and with the signs a mean-reversion hypothesis
states; the last two rows are families of unrelated features:

{{f_sides}}

Features that are not computed from the price but whose shocks are 0.9-correlated with the
same day's return (`f0` positively, `f1` negatively), raw-level rules:

{{f_feedback}}

*Mechanism.* As probe A: positions are centred by a full-sample mean that contains positions
taken after the returns being weighted, which biases the statistic upward for rules that buy
after falls and downward for rules that buy after rises. *Why it ranks here.* The distortion
is two to four times nominal, not ten, but it has the same sign in exploration and in the
reserve, a stated sign selects the biased tail, and it applies to the rules a Bitcoin study
tries first. At 700 rows most signed-family candidates are held by `suspect_leak`; at 2 500
rows they are promoted. The two-sided family of price rules is above nominal and not clearly
above 1.5 ×. `SCIENTIFIC_RATIONALE.md` §4 item 1 reports no visible bias at persistence 0.98
and shock correlation 0.8 on two-sided statistics; one-sided statistics show it at once.
*Minimal reproduction.* `--cells A.gauss.rows2500`, `--cells P.reserve`.

### Failure 6 — a plugin that selects on the full sample passes the truncation test

{{f_plugin}}

*World.* N1; six unrelated features. The plugin picks the feature (`select_1_of_6`) or only the
sign (`select_1_of_1`) with the largest full-sample correlation with the label, then trades it
causally. It is registered and hash-pinned like any reviewed plugin, and the cell runs what
`Engine.run` runs: `causality_violation`, then the trial. Rates are over all null worlds, so a
caught leak counts as no rejection. *Mechanism.* The truncation test compares signal values
before a cut with and without later rows. Selection leaves the values unchanged whenever the
choice is the same on 60%, 85% and 100% of the rows, which is most likely exactly when the
chosen feature looks significant. *Plausibility.* High: full-sample selection followed by a
causal rule is the commonest backtest mistake, and plugins exist for methods with their own
fitting loop. Related and not simulated: rows after the last cut (15% of the sample) are never
compared. *Minimal reproduction.* `--cells Y.plugin.gauss`.

### Failure 7 — per-decision families with a decision step above one

{{purge_gap}}

{{f_purge}}

*World.* Gaussian returns, constant volatility, six unrelated features with persistence 0.98;
nothing but the decision step differs between rows. *Mechanism.* `family_matrix` lays
per-decision series on calendar rows but returns `overlap_rows`, a count of decisions, as the
purge gap. With step s the gap is s times too short, label windows of neighbouring batches
share prices and batch means are positively correlated. The single-trial path compresses to
decision rows first and is at its level in the same worlds (first table), and with step 1 the
family is at its level. The path serves `forward_min_return` and the `controls` baseline.
`suspect_leak` holds part of the candidates, because with so few effective observations a
significant association has a large correlation; that is why E2 promotions are inconclusive
while the family test fails. *Plausibility.* Independent of the market: weekly or fortnightly
decisions on a drawdown target or with a controls baseline are enough.
*Minimal reproduction.* `--cells M.step14.h90`.

### Failure 8 — `linear_wf`: the fitted intercept makes the signal price-derived

{{f_wf}}

*World.* N1 (`W.mds`, `W.gauss.nodrift`); features are noise. *Mechanism.* The intercept of the
walk-forward fit is the expanding mean of matured labels, so every prediction depends on all
past returns: a trend-following signal with unbounded memory, biased as in probe A but by 0.6
to 1 t-units. Favourable rejections almost vanish, unfavourable ones are two to four times
nominal, and with a `score` position the two-sided verdict fails as well in three of four
rows. *Consequences.* A
walk-forward model is handicapped by most of a standard error before any effect is counted
(a loss of power that was not measured here), null models are recorded as harmful, and a
reserve check would report `contradicted` too often. In a world with drift regimes
(`W.regime`, N2) the same intercept times the regime: a real timing effect recorded under the
concept of features that contribute nothing. Those rows are an attribution problem, not a
false rejection. *Minimal reproduction.* `--cells W.gauss.nodrift`.

### Failure 9 — one missing price bar

Table under probe D. Deterministic; no rate applies.

### Failure 10 — a volatility state "predicts" `forward_min_return`

{{f_semantics}}

Not a false rejection of the stated estimand: the covariance between a volatility state and
the worst forward move is really non-zero, because volatility clusters. It is listed because
the matched-exposure baseline does not match volatility, so a rule that only recognises a
turbulent market earns an `unadjusted_signal` on this target while having no timing ability
on returns (second row). A drawdown-target result needs a volatility-matched comparison
before it means anything.

## 6. Attack classes that found nothing

Every statistic of these classes has its whole interval below 1.5 × nominal unless counted as
inconclusive. "Found nothing" is a statement about the parameter values tried, with the
largest rate and interval end shown; it is not a proof of validity.

{{nothing}}

- **The lab's own setting** (`D.base`, GARCH and Student-t(5), 3 000 searches of the 102-rule
  grid on independent worlds and seeds). The family rate is consistent with the half-point
  excess `BENCHMARK.md` §3.1 reports and with no excess at all:

{{base}}

- **Short samples** keep their level for unrelated features, but the family test cannot
  promote at all with four batches (fewer than 200 bars: the smallest attainable two-sided
  adjusted p is 0.125) and cannot reach 0.05 with five. That is a power hole, not a size
  failure.
- **Controls baseline, single trials.** A mechanical covariance between the tested position
  and the fitted control prediction was expected when the two share a factor. It was not
  found:

{{f_controls}}

- **Deterministic trends and cycles** are harmless under N1 (controls of failure 3), and
  volatility breaks are harmless for the log-return target even with trending features
  (`D.volbreak4.trend3`).
- **Eligibility computed from the price** (an unrelated signal judged only when the close is
  below its 200-bar mean, `P.condition`) is clear, and so are **one-sided families of unrelated
  features** (`K.sides.unrelated`).

## 7. Coverage: every attack class tried

{{coverage}}

Classes of the assignment and where they are: skewed and jumpy returns `skew_jumps`; very heavy
tails `heavy_tails`; long memory in volatility `long_memory_vol`; calendar effects `calendar`;
decision steps above one `steps` (log-return target) and `purge_gap` (per-decision families);
rare on-states `rare_on_states`; block missingness `missing` (features) and probe D (price);
deterministic trends in features `trends`; volatility breaks `vol_breaks` and
`forward_min_return`; mixed one- and two-sided families `mixed_sides`; short samples `short`
and the 700-row cells of probe A. Unmeasured paths: `forward_min_return`, `purge_gap`,
`linear_wf`, `controls`, `plugins`. `label_semantics` and `linear_wf_attribution` count
rejections that are true of the stated estimand (failure 10 and the last rows of failure 8).

## 8. End to end: promotion to E2, then one reserve check

The family is judged on the first 2 500 rows exactly as `evaluate_family` and `decide` judge
it; the promoted winner gets one reserve check on the last 700 rows in the direction of its
exploration estimate. The joint nominal is the product of the two stage levels, 0.10 × 0.05.

{{f_pipeline}}

Reading. The joint rate is roughly the promotion rate, times the share of winners the reserve
can check, times the reserve's own false-replication rate.

1. **Unrelated features:** both stages behave, 9.9% promoted and 0.2% promoted and replicated.
2. **Signed price rules** are promoted in 18.5% of null worlds, and 0.9% [0.7, 1.2] pass both
   stages. That interval straddles 1.5 × the product of the levels, so it is not a reported
   failure. Half of this family has a 90-bar horizon, which 700 reserve rows cannot check
   (fewer than eight windows); with a longer reserve the 10.1% to 13.1% false replication of
   failure 5 would apply to those winners as well.
3. **Failure 3:** more than half of the null worlds promote, and the reserve removes nearly
   all of it (0.3%), because the shift of the mean lies in the exploration rows.
4. **Failure 2:** 66.2% promote and 1.9% [1.5, 2.5] pass both stages, about four times the
   product of the levels. The reserve works at about its own level here; the excess is
   inherited from the first stage.
5. **Slow regimes:** 0.5% to 1.0%, inconclusive.

In absolute terms every joint rate is below 2.5%, so in all these worlds an R1 grade is worth
far more than an E2 grade. It is not worth the product of the two levels when the first stage
is inflated. A change that falls inside the reserve rows instead of before them was not
simulated, and neither was a second look at the reserve.

## 9. Limits of this review

**Unvalidated assumptions**

- Plausibility for Bitcoin is a judgment about stylised worlds. No market data were used, so
  no failure is shown to occur on real series, only under conditions that real series
  plausibly share.
- N2 worlds randomise signs and phases, which makes the unconditional null true. Conditional
  on one realised path the in-sample association is real; the point is that the test cannot
  tell such an association from predictive content.
- The joint nominal of §8 assumes the two stages are meant to be independent at their stated
  levels. The lab's documents do not state a joint level.
- The reserve statistic was reproduced from the statistical lines of `Engine.reserve_check`
  (the adapter matches `lab.benchmark.reserve_outcome` on 15 fixed cases). It was not run
  through a frozen candidate and the vault.

**Unsupported methods**

- `linear_wf`, the `controls` baseline and plugins have no independent implementation here.
  Their failures are measurements of the lab's code, cross-checked only by controls.
- The power consequence of failure 8, and the power cost of `suspect_leak` holding strong
  candidates at long horizons, are inferred and were not simulated.

**Incomplete cells**

- Supporting only, with fewer than 2 000 usable simulations: the grid cell of probe B
  (1 000), probe E (600, power), and any single rule marked with n below 2 000 in the tables.
- Failure 7 was measured for one horizon and three steps on `forward_min_return` and for one
  `controls` family. Other steps, horizons and mixed families were not mapped.
- Failure 6 was measured for one plugin design. The share of leaks that pass depends on the
  plugin.
- Failure 4 at sample lengths beyond 5 500 rows, and at regime amplitudes other than ±0.3% a
  day on reporting seeds, was not measured.
- "Found nothing" classes were run at the parameter values listed in `cells.py` and no others.
  Combinations of classes were scanned on tuning seeds only where a first scan suggested them.
- No protected-seed run exists (no key). Results were produced on one machine (Linux, Python
  3.12.3); a rerun there is bit-identical, other platforms were not tried.

## 10. Disagreements with the plan and with the lab's documents

1. **The plan's failure rule ignores multiplicity** across the statistics a reviewer reports.
   The Bonferroni bound in `failure_worlds.json` is the remedy used here.
2. **"Null world" is not one thing.** Probe B and failure 3 violate the assumption the lab
   states; probe A and failures 2, 6, 7 and 8 do not. An admissibility matrix should say which
   null each cell was measured under.
3. **Two-sided rates understate probe A; one-sided rates overstate its reach.** One-sided
   decisions are made only by the reserve check and by signed hypotheses. Those are the cells
   to gate, and §4 item 1 of the rationale should not be read as reassurance.
4. **Probe B's table is the bare family test.** What the engine promotes is lower because of
   `suspect_leak`, a flag meant for availability errors. Relying on it would be a mistake: it
   fades with sample length, does nothing for trending features (failure 3), and by the same
   arithmetic it holds genuine strong effects at long horizons.
5. **Probe C is not an inference failure.** The statistic is right for the family it is given.
   It belongs to family identity (MEM-01), and no change to the statistic can repair it.
6. **`BENCHMARK.md` §4 lists path-dependent targets, walk-forward models and controls as not
   covered.** After this review the first two are known to be unsafe as they stand (failures
   2, 7, 8), controls families with a step above one share failure 7, and nothing in
   `policy.py` stops any of them from promoting.
7. **The 1.5 × threshold is a reporting convention, not a safety line.** Several statistics
   sit between nominal and 1.5 × with intervals that exclude nominal (two-sided price
   families, two-sided verdicts of return-responsive features). They are marked `?`, not
   cleared.

## 11. For integration I1 and gate G1

- Rerun `python validation/val01/run.py --all` with the four calls of `harness.Lab` pointed at
  the corrected core. Worlds, seeds and cells stay as they are.
- A corrected core should clear failures 5, 7 and 8 under N1 before any cell that uses
  price-derived features, signed hypotheses, `linear_wf` or a step above one on a per-decision
  path is admitted. Failure 2 needs either a volatility-aware label or no admission of
  `forward_min_return`.
- Failures 3 and 4 (N2) cannot be cleared by a centring correction. They need either a method
  whose effective sample is the number of episodes, or an admission rule that excludes slow
  and trending features; the reserve reduces them but is not a substitute (§8).
- Failures 1 and 6 are not statistical and need guards outside the inference core: family
  identity, and a plugin check that does not rely on truncation alone.
- Failure 9 needs a decision: an interior price gap should be an explicit data error or be
  handled, not an `inconclusive` record.
