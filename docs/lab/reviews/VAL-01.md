# VAL-01 — Blind adversarial review of the inference layer

**Status:** complete for the scope of PLAN-01 §7 VAL-01, with the limits listed in §9. Synthetic
data only. Nothing here is evidence about the Bitcoin market, and nothing in it activates policy
v7 or authorises research on real outcomes.

| | |
|---|---|
| Branch / base | `dev/val-01` from B1 `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` |
| Blindness | No branch, design, correction or result of STAT-01 or of any other worker was fetched or read. Inputs: B1 only. |
| Files edited under `lab/` | None |
| Result file | `validation/val01/result.json`, simulation code hash `106ae041abe11298611252ed1351207915a2fb1ac5773ba0f2e246e03c07d292`, lab compute fingerprint `113ad4f591ea46b1283f19cd9ce01da8d98d3568dcee47e30f9daf3d484464d0` |
| Reproduce | `python validation/val01/run.py --all --out validation/val01/result.json`, then `python validation/val01/tables.py validation/val01/result.json --build validation/val01/report_template.md docs/lab/reviews/VAL-01.md` |

Every table below is printed from `result.json` by `validation/val01/tables.py`; no number in a
table was typed by hand. Rates are followed by their 95% Wilson interval. **F** marks a
statistic whose interval lies entirely above 1.5 × nominal, `?` one whose interval straddles
that line. Figures in parentheses are the plan's (§2.3).

## 1. Result in brief

1. **The independent implementation agrees with the lab** on 13 of 13 fixed inputs to better
   than 1e-12, and on the first 20 worlds of every simulated cell (largest difference
   1.4e-13). The lab computes what its documents say, with one exception: for per-decision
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

| # | Failure | Null | Worst test statistic (single test, family test or reserve check) | Worst rate of E2 promotion by `Engine.decide` | In the plan |
|---|---|---|---|---|---|
| 1 | A "fixed" family declared after its members' outcomes are known | N1 | – | 99.6% [99.2, 99.8] at 10% (`C.posthoc`, posthoc_top1_promoted) | Probe C |
| 2 | `forward_min_return` when volatility has levels and a feature is slow | N1 | 93.4% [92.2, 94.3] at 5% (`M.volbreak4.trend1`, f0_raw_h28_min) | 79.0% [77.3, 80.7] at 10% (`M.volbreak4.trend1`, raw_min) | New |
| 3 | Trending, cycle or random-walk features when the expected return changes | N2 | 76.7% [74.8, 78.5] at 5% (`T.break0.002.trend3`, f3_raw_h90) | 56.0% [53.8, 58.2] at 10% (`T.break0.002.trend3`, level48) | Extends probe B |
| 4 | Slow drift regimes with persistent features | N2 | 39.1% [37.1, 41.1] at 5% (`B.len700.rho0.999`, level48) | 24.9% [23.2, 26.8] at 10% (`B.len700.rho0.995.rows5500`, level48) | Probe B |
| 5 | Price-derived rules: reserve check, signed families, return-responsive features | N1 | 19.4% [17.7, 21.2] at 5% (`A.gauss.rows700`, dip_rank365_h90) | 18.5% [17.5, 19.5] at 10% (`Z.pipeline.price`, price_signed:promoted_E2) | Extends probe A |
| 6 | A plugin that selects on the full sample passes the truncation test | N1 | 18.6% [17.0, 20.4] at 5% (`Y.plugin.gauss`, select_1_of_6:passes_and_favourable_5) | – | New |
| 7 | Per-decision families with a decision step above one: purge gap too short | N1 | 17.3% [16.2, 18.5] at 5% (`X.controls.family.step14.h90`, controls) | no failure; largest 15.3% [14.3, 16.5] at 10% | New |
| 8 | `linear_wf`: the fitted intercept makes the signal price-derived | N1 | 22.6% [21.0, 24.2] at 5% (`W.gauss.nodrift`, wf1_h28_score) | – | New |
| 9 | One missing price bar: the trial is recorded as inconclusive and a family cannot be evaluated | – | deterministic | – | Probe D; the crash is new |
| 10 | A volatility state "predicts" `forward_min_return` (true by construction, not timing) | N1 | 20.3% [18.6, 22.1] at 5% (`M.volrule`) | – | New (interpretation) |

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
- **Multiplicity.** The file holds 1267 statistics with a
  nominal level, each tested at 95%, so a few marginal calls are expected by chance.
  `failure_worlds.json` therefore carries a Bonferroni-adjusted lower bound for every failure
  statistic; 220 of them stay above 1.5 × nominal after
  that adjustment, and every failure class of §5 contains statistics that do.

## 3. Independent implementation and agreement

`validation/val01/indep.py` re-implements the label, the per-bar tranche series, the
per-decision series, the batch rule, the batch-means t-test and the sign-flip maximum from
`CONTRACT_AND_LEDGER.md` §1 and `SCIENTIFIC_RATIONALE.md` D1–D2. It imports nothing from `lab`
and uses different algorithms (scatter-add instead of cumulative sums, direct variances,
pandas rolling windows).

| Fixed input | Batches | Sign patterns | Largest difference (series / t / p) | Agree |
|---|---|---|---|---|
| S1 exogenous level rule, per-bar series | 40 | – | 4e-15 / 0e+00 / 0e+00 | yes |
| S2 price-derived dip rule, 90-bar horizon | 28 | – | 2e-13 / 8e-15 / 6e-15 | yes |
| S3 score position, weekly step, lag 2, regime condition | 40 | – | 3e-15 / 4e-16 / 1e-17 | yes |
| S4 product signal with 20% of feature values missing in blocks | 40 | – | 2e-16 / 8e-16 / 7e-16 | yes |
| S5 rare on-state, jumpy returns | 40 | – | 8e-15 / 3e-15 / 2e-15 | yes |
| S6 forward_min_return, per-decision series, step 1 | 29 | – | 0e+00 / 0e+00 / 0e+00 | yes |
| S7 forward_min_return, per-decision series, step 7 | 8 | – | 0e+00 / 0e+00 / 0e+00 | yes |
| S8 short sample, four batches | 6 | – | 5e-16 / 4e-15 / 4e-16 | yes |
| F1 lab grid of 102, random sign patterns | 40 | 4999 random + observed | 0e+00 / 9e-15 / 0e+00 | yes |
| F2 lab grid of 102, 520 rows, exhaustive patterns | 12 | exhaustive | 0e+00 / 5e-15 / 0e+00 | yes |
| F3 price rules with mixed one- and two-sided hypotheses | 40 | 4999 random + observed | 0e+00 / 2e-14 / 0e+00 | yes |
| F4 forward_min_return family, step 1 | 29 | 4999 random + observed | 0e+00 / 1e-16 / 0e+00 | yes |
| F5 forward_min_return family, step 7 | 40 | 4999 random + observed | 0e+00 / 6e-17 / 0e+00 | yes |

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

| Rule | Rows | Horizon | Mean t (plan) | Favourable at 5% (plan) | Unfavourable at 5% (plan) | Two-sided 5% | Independent code: favourable / unfavourable | n |
|---|---|---|---|---|---|---|---|---|
| dip_rank365 | 2500 | 28 | +0.40 (+0.39) | 10.6% [9.6, 11.8] **F** (11.0) | 2.0% [1.6, 2.6] (2.3) | 7.0% [6.1, 7.9] ? | 10.6% / 2.0% | 2999 |
| dip_rank365 | 2500 | 90 | +0.43 | 10.4% [9.3, 11.5] **F** | 1.6% [1.2, 2.1] | 6.1% [5.3, 7.0] | 10.4% / 1.6% | 2998 |
| dip_ret30 | 2500 | 28 | +0.20 | 8.4% [7.4, 9.4] ? | 3.2% [2.6, 3.9] | 5.3% [4.5, 6.1] | 8.4% / 3.2% | 3000 |
| dip_ret30 | 2500 | 90 | +0.27 (+0.27) | 9.0% [8.0, 10.1] **F** (9.3) | 2.8% [2.2, 3.4] (2.9) | 6.0% [5.2, 6.9] | 9.0% / 2.8% | 3000 |
| trend_z200 | 2500 | 28 | -0.31 (-0.29) | 2.1% [1.7, 2.7] (2.3) | 9.9% [8.8, 11.0] **F** (8.8) | 6.6% [5.7, 7.5] ? | 2.1% / 9.9% | 3000 |
| trend_z200 | 2500 | 90 | -0.34 | 1.9% [1.5, 2.5] | 9.6% [8.6, 10.7] **F** | 6.3% [5.5, 7.2] | 1.9% / 9.6% | 3000 |
| mom_ret90 | 2500 | 28 | -0.24 (-0.23) | 2.5% [2.0, 3.1] (2.9) | 9.0% [8.0, 10.1] **F** (8.4) | 6.2% [5.4, 7.1] | 2.5% / 9.0% | 3000 |
| mom_ret90 | 2500 | 90 | -0.30 | 2.1% [1.6, 2.7] | 8.8% [7.9, 9.9] **F** | 5.4% [4.6, 6.2] | 2.1% / 8.8% | 3000 |
| dip_rank365 | 700 | 28 | +0.91 (+0.89) | 11.8% [10.5, 13.2] **F** (11.7) | 0.5% [0.3, 0.9] (0.6) | 5.6% [4.7, 6.6] | 11.8% / 0.5% | 2198 |
| dip_rank365 | 700 | 90 | +1.05 (+1.08) | 17.3% [15.7, 19.0] **F** (18.7) | 0.7% [0.4, 1.1] (0.4) | 7.3% [6.3, 8.6] ? | 17.3% / 0.7% | 2040 |
| dip_ret30 | 700 | 28 | +0.29 | 6.4% [5.5, 7.3] | 2.0% [1.6, 2.6] | 2.7% [2.2, 3.4] | 6.4% / 2.0% | 2998 |
| dip_ret30 | 700 | 90 | +0.44 | 10.1% [9.1, 11.3] **F** | 1.8% [1.4, 2.3] | 5.4% [4.7, 6.3] | 10.1% / 1.8% | 2998 |
| trend_z200 | 700 | 28 | -0.69 | 1.0% [0.7, 1.4] | 14.6% [13.4, 15.9] **F** | 7.8% [6.9, 8.8] ? | 1.0% / 14.6% | 2978 |
| trend_z200 | 700 | 90 | -0.80 (-0.80) | 0.8% [0.6, 1.2] (0.8) | 13.8% [12.6, 15.0] **F** (14.1) | 7.5% [6.6, 8.5] ? | 0.8% / 13.8% | 2964 |
| mom_ret90 | 700 | 28 | -0.46 | 1.8% [1.4, 2.4] | 10.5% [9.4, 11.6] **F** | 6.5% [5.6, 7.4] | 1.8% / 10.5% | 3000 |
| mom_ret90 | 700 | 90 | -0.61 (-0.60) | 1.2% [0.8, 1.6] (1.1) | 12.4% [11.3, 13.7] **F** (11.4) | 6.8% [5.9, 7.7] ? | 1.2% / 12.4% | 2999 |

Gaussian returns with constant volatility give the same picture, so the effect owes nothing to
heavy tails or volatility clustering:

| Rule | Rows | Horizon | Mean t | Favourable at 5% | Unfavourable at 5% | Two-sided 5% | n |
|---|---|---|---|---|---|---|---|
| dip_rank365 | 2500 | 28 | +0.39 | 11.1% [10.0, 12.2] **F** | 1.4% [1.1, 1.9] | 6.9% [6.0, 7.8] ? | 3000 |
| dip_rank365 | 700 | 90 | +1.11 | 19.4% [17.7, 21.2] **F** | 0.2% [0.1, 0.6] | 9.2% [8.0, 10.5] **F** | 2011 |
| trend_z200 | 2500 | 28 | -0.27 | 2.1% [1.6, 2.6] | 8.0% [7.1, 9.0] ? | 5.2% [4.5, 6.0] | 3000 |
| trend_z200 | 700 | 90 | -0.81 | 0.8% [0.5, 1.1] | 15.0% [13.8, 16.4] **F** | 7.7% [6.8, 8.8] ? | 2951 |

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

| Cell | Level family, any at 5% (plan) | any at 10% (plan) | Promoted to E2 (flags applied) | One level test, two-sided 5% (plan) | n |
|---|---|---|---|---|---|
| `B.len100.rho0.9` | 7.9% [6.9, 9.1] ? (7.0) | 15.5% [14.1, 17.1] ? (14.3) | 15.4% [14.0, 17.0] ? | 5.9% [5.0, 7.0] (4.7) | 2200 |
| `B.len400.rho0.995` | 27.4% [25.6, 29.3] **F** (29.9) | 40.9% [38.8, 42.9] **F** (41.8) | 13.0% [11.6, 14.4] | 13.9% [12.5, 15.4] **F** (13.7) | 2200 |
| `B.len700.rho0.999` | 39.1% [37.1, 41.1] **F** (40.3) | 52.0% [49.9, 54.1] **F** (52.4) | 13.4% [12.0, 14.9] | 17.3% [15.7, 19.0] **F** (16.4) | 2200 |
| `B.len700.rho0.999.nodrift` | 4.2% [3.5, 5.1] (5.3) | 9.4% [8.3, 10.7] (10.4) | 4.1% [3.3, 5.0] | 4.4% [3.6, 5.4] (4.0) | 2200 |
| `B.len700.rho0.995.rows4000` | 23.8% [22.1, 25.6] **F** (26.4) | 36.7% [34.7, 38.7] **F** (39.9) | 23.8% [22.0, 25.6] **F** | 13.5% [12.1, 15.0] **F** (16.8) | 2200 |
| `B.len700.rho0.995.rows5500` | 20.3% [18.6, 22.0] **F** (–) | 31.2% [29.3, 33.1] **F** (–) | 24.9% [23.2, 26.8] **F** | 12.6% [11.2, 14.0] **F** (–) | 2200 |
| `B.len700.rho0.999.grid` (lab grid of 102) | 7.2% [5.8, 9.0] ? (5.2) | 14.2% [12.2, 16.5] ? | 13.3% [11.3, 15.6] ? | – | 1000 |

Persistence without drift is harmless, and more rows do not help the test. The qualification
is the fourth column. `Engine.decide` holds a candidate whose position–outcome correlation is
0.3 or more (`suspect_leak`), and in these worlds a spurious association strong enough to pass
the family test usually is that strong, so at 2 500 rows most false candidates are held. The
flag was not designed for this, and it binds less in a longer sample, where a smaller
correlation is already significant: see the 4 000- and 5 500-row rows. A scan of smaller
regime amplitudes on tuning seeds found no amplitude at which E2 promotions at 2 500 rows
exceed 1.5 × nominal. Held candidates remain in the ledger with their adjusted p-value.

### Probe C — post-hoc "fixed" family: **confirmed**

| Event | Rate [95% interval] | n | Nominal |
|---|---|---|---|
| `C.posthoc` honest_full_family_promoted | 9.9% [8.7, 11.3] | 2000 | 10.0% |
| `C.posthoc` posthoc_top1_promoted | 99.6% [99.2, 99.8] **F** | 2000 | 10.0% |
| `C.posthoc` posthoc_top3_promoted | 93.4% [92.2, 94.4] **F** | 2000 | 10.0% |
| `C.posthoc` posthoc_top5_promoted | 83.2% [81.5, 84.7] **F** | 2000 | 10.0% |

The cell applies `evaluate_family` and `decide` without a ledger. The same workflow through
the real `Engine` and ledger gave identical decisions in 25 of 25 worlds; the engine accepted
every post-hoc family and answered all its members as duplicates. This is a defect of family
identity, not of the statistic: the max-statistic is correct for the family it is shown.

### Probe D — missing price bar: **confirmed, and worse for families**

| Input | Decision rows | t | Two-sided p | Verdict |
|---|---|---|---|---|
| Complete price, forward_log_return | 3082 | 3.16 | 0.0031 | unadjusted_signal |
| One missing close of 3 200, forward_log_return | 3080 | 0.00 | 1.0000 | inconclusive; 3109 of 3109 inference terms are NaN (independent code: 3109); interval infinite |
| Same gap, forward_min_return (per-decision series) | 3053 | 2.68 | – | unadjusted_signal |
| Same gap, `Engine.evaluate_family` on 12 grid rules | – | – | – | trial verdicts inconclusive; family evaluation raises `IndexError: index 0 is out of bounds for axis 0 with size 0` |

Cause: `differential` centres returns with `r.mean()`, which is NaN as soon as one return is.
The trial is recorded as `inconclusive` with t = 0 and p = 1 rather than as `insufficient_data`
or an error, so the ledger holds a negative-looking record of a trial that was never judged.
A family on the same data cannot be evaluated at all. The per-decision path drops the affected
decisions and is otherwise unaffected. Only interior gaps matter; leading and trailing missing
prices are handled.

### Probe E — power: **confirmed**

| Rows | Daily signal-to-noise | One prespecified one-sided test, lab (plan) | same, independent code | Search of 102 promotes a true rule (plan) | promotes a false rule | n |
|---|---|---|---|---|---|---|
| 2500 | 0.02 | 11.3% [9.0, 14.1] (12.7) | 12.2% [9.8, 15.0] | 1.8% [1.0, 3.2] (2.8) | 7.0% [5.2, 9.3] | 600 |
| 2500 | 0.03 | 16.8% [14.1, 20.0] (17.8) | 17.2% [14.4, 20.4] | 4.7% [3.2, 6.7] (6.0) | 6.5% [4.8, 8.8] | 600 |
| 2500 | 0.06 | 37.7% [33.9, 41.6] (37.0) | 37.3% [33.6, 41.3] | 24.5% [21.2, 28.1] (23.3) | 7.0% [5.2, 9.3] | 600 |
| 4000 | 0.02 | 13.8% [11.3, 16.8] (15.2) | 13.8% [11.3, 16.8] | 3.0% [1.9, 4.7] (4.2) | 8.5% [6.5, 11.0] | 600 |
| 4000 | 0.03 | 21.2% [18.1, 24.6] (21.3) | 21.3% [18.2, 24.8] | 5.8% [4.2, 8.0] (9.2) | 8.5% [6.5, 11.0] | 600 |
| 4000 | 0.06 | 48.3% [44.4, 52.3] (49.0) | 48.8% [44.9, 52.8] | 37.3% [33.6, 41.3] (42.7) | 9.2% [7.1, 11.7] | 600 |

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

| Cell | Target | Mean t | Favourable 5% | Unfavourable 5% | Two-sided 5% | n |
|---|---|---|---|---|---|---|
| `M.volbreak1.8.trend3.gauss` | f0_raw_h28_min | +0.04 | 37.6% [35.5, 39.7] **F** | 37.3% [35.2, 39.4] **F** | 61.8% [59.6, 63.9] **F** | 2000 |
| `M.volbreak4.trend1` | f0_raw_h28_min | +0.00 | 48.4% [46.4, 50.5] **F** | 48.5% [46.4, 50.6] **F** | 93.4% [92.2, 94.3] **F** | 2200 |
| `M.volbreak4.trend1` | f0_raw_h90_min | +0.00 | 36.6% [34.6, 38.6] **F** | 37.0% [35.0, 39.0] **F** | 51.7% [49.6, 53.8] **F** | 2200 |
| `M.volbreak1.8.trend3` | f0_raw_h28_min | +0.00 | 38.0% [35.9, 40.0] **F** | 36.9% [34.9, 38.9] **F** | 61.1% [59.0, 63.1] **F** | 2200 |
| `M.volbreak1.8.trend3` | f0_raw_h90_min | +0.01 | 18.3% [16.8, 20.0] **F** | 18.9% [17.3, 20.6] **F** | 22.6% [20.8, 24.3] **F** | 2200 |
| `M.volbreak4.rho0.999` | f0_raw_h28_min | +0.04 | 21.8% [20.1, 23.7] **F** | 22.1% [20.3, 23.9] **F** | 33.4% [31.4, 35.4] **F** | 2084 |
| `M.volbreak4.rho0.999` | f0_raw_h90_min | +0.02 | 9.4% [8.2, 10.8] **F** | 9.9% [8.7, 11.3] **F** | 11.0% [9.7, 12.4] **F** | 2079 |
| `M.volregime700.rho0.999` | f0_raw_h28_min | +0.04 | 15.4% [13.9, 17.0] **F** | 13.7% [12.3, 15.3] **F** | 20.0% [18.3, 21.8] **F** | 2059 |
| `M.volregime700.rho0.999` | f0_raw_h90_min | +0.02 | 6.2% [5.3, 7.4] | 5.2% [4.3, 6.3] | 5.1% [4.2, 6.2] | 2054 |
| `M.lm.rho0.995` | f0_raw_h28_min | +0.00 | 8.1% [7.0, 9.3] ? | 8.1% [7.0, 9.3] ? | 8.9% [7.8, 10.1] **F** | 2200 |
| `M.lm.rho0.995` | f0_raw_h90_min | -0.01 | 4.8% [4.0, 5.8] | 5.5% [4.6, 6.5] | 4.8% [4.0, 5.8] | 2200 |
| `M.garch` | f0_raw_h28_min | -0.00 | 4.2% [3.4, 5.1] | 4.4% [3.6, 5.3] | 4.0% [3.3, 4.9] | 2200 |
| `M.garch` | f0_raw_h90_min | -0.01 | 4.5% [3.8, 5.5] | 4.5% [3.7, 5.4] | 4.0% [3.2, 4.9] | 2200 |

| Cell | Family | Any at 5% | Any at 10% | Promoted to E2 | n |
|---|---|---|---|---|---|
| `M.volbreak4.trend1` | raw_min (6 or 12 rules) | 73.6% [71.8, 75.4] **F** | 89.7% [88.3, 90.9] **F** | 79.0% [77.3, 80.7] **F** | 2200 |
| `M.volbreak1.8.trend3` | raw_min (6 or 12 rules) | 39.9% [37.8, 41.9] **F** | 56.0% [53.9, 58.0] **F** | 47.0% [44.9, 49.1] **F** | 2200 |
| `M.volbreak4.rho0.999` | raw_min (6 or 12 rules) | 23.4% [21.7, 25.2] **F** | 40.6% [38.6, 42.7] **F** | 8.0% [6.9, 9.2] | 2200 |
| `M.volregime700.rho0.999` | raw_min (6 or 12 rules) | 7.4% [6.4, 8.6] ? | 15.6% [14.1, 17.1] ? | 4.5% [3.8, 5.5] | 2200 |
| `M.lm.rho0.995` | raw_min (6 or 12 rules) | 5.1% [4.2, 6.0] | 10.1% [8.9, 11.5] | 8.2% [7.1, 9.4] | 2200 |
| `M.garch` | raw_min (6 or 12 rules) | 4.7% [3.9, 5.7] | 9.9% [8.7, 11.2] | 9.8% [8.6, 11.1] | 2200 |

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

| Cell | Target | Mean t | Favourable 5% | Unfavourable 5% | Two-sided 5% | n |
|---|---|---|---|---|---|---|
| `T.break0.002.trend3` | f0_raw_h28 | -0.03 | 41.4% [39.3, 43.6] **F** | 42.3% [40.2, 44.5] **F** | 75.6% [73.7, 77.4] **F** | 2000 |
| `T.break0.002.trend3` | f3_raw_h90 | -0.10 | 40.5% [38.3, 42.6] **F** | 43.7% [41.5, 45.9] **F** | 76.7% [74.8, 78.5] **F** | 2000 |
| `T.break0.001.trend3` | f0_raw_h28 | -0.01 | 21.3% [19.6, 23.2] **F** | 21.2% [19.5, 23.1] **F** | 29.4% [27.4, 31.4] **F** | 2000 |
| `T.break0.002.trend3.gauss` | f0_raw_h28 | -0.03 | 40.5% [38.3, 42.6] **F** | 41.7% [39.6, 43.9] **F** | 74.0% [72.0, 75.8] **F** | 2000 |
| `T.trendmean.trend3` | f0_raw_h28 | -0.02 | 28.1% [26.2, 30.1] **F** | 27.6% [25.6, 29.5] **F** | 43.2% [41.0, 45.4] **F** | 2000 |
| `T.regime.cycle` | f0_raw_h28 | -0.03 | 11.5% [10.1, 12.9] **F** | 12.7% [11.3, 14.2] **F** | 16.3% [14.8, 18.0] **F** | 2000 |
| `T.regime.randomwalk` | f0_raw_h28 | -0.02 | 11.4% [10.1, 12.8] **F** | 11.9% [10.6, 13.4] **F** | 14.8% [13.4, 16.4] **F** | 2148 |
| `T.break0.002.notrend` | f0_raw_h28 | +0.01 | 5.6% [4.7, 6.7] | 5.6% [4.7, 6.7] | 5.7% [4.7, 6.8] | 2000 |
| `T.mds.trend3` | f0_raw_h28 | -0.01 | 5.5% [4.5, 6.5] | 4.9% [4.0, 5.9] | 5.1% [4.2, 6.1] | 2000 |
| `T.mds.cycle2` | f0_raw_h28 | +0.01 | 6.5% [5.5, 7.6] ? | 6.1% [5.1, 7.2] | 5.5% [4.6, 6.6] | 2000 |

| Cell | Family | Any at 5% | Any at 10% | Promoted to E2 | n |
|---|---|---|---|---|---|
| `T.break0.002.trend3` | level48 (48 rules) | 68.3% [66.3, 70.3] **F** | 75.5% [73.6, 77.3] **F** | 56.0% [53.8, 58.2] **F** | 2000 |
| `T.mds.trend3` | level48 (48 rules) | 5.2% [4.3, 6.3] | 9.7% [8.4, 11.0] | 8.9% [7.7, 10.2] | 2000 |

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

| Rule and direction | Rate [95% interval] | n | Nominal |
|---|---|---|---|
| `P.reserve` dip_rank365_h28:replicated | 10.1% [9.1, 11.2] **F** | 3000 | 5.0% |
| `P.reserve` dip_rank365_h7:replicated | 10.3% [9.3, 11.5] **F** | 3000 | 5.0% |
| `P.reserve` f3_z90_h28:replicated | 5.8% [5.1, 6.7] | 3000 | 5.0% |
| `P.reserve` f3_z90_h7:replicated | 5.5% [4.7, 6.4] | 3000 | 5.0% |
| `P.reserve` mom_ret90_h28:replicated | 11.0% [9.9, 12.1] **F** | 3000 | 5.0% |
| `P.reserve` mom_ret90_h7:replicated | 10.3% [9.3, 11.4] **F** | 3000 | 5.0% |
| `P.reserve` trend_z200_h28:replicated | 13.1% [11.9, 14.3] **F** | 3000 | 5.0% |
| `P.reserve` trend_z200_h7:replicated | 11.6% [10.5, 12.8] **F** | 3000 | 5.0% |

Families of twelve price rules, two-sided and with the signs a mean-reversion hypothesis
states; the last two rows are families of unrelated features:


| Cell | Family | Any at 5% | Any at 10% | Promoted to E2 | n |
|---|---|---|---|---|---|
| `P.sides.rows2500` | two_sided (12 price rules) | 7.9% [6.8, 9.2] ? | 14.2% [12.8, 15.8] ? | 12.6% [11.2, 14.1] | 2000 |
| `P.sides.rows2500` | dips_plus (12 price rules) | 8.6% [7.5, 10.0] ? | 15.7% [14.2, 17.4] ? | 14.1% [12.6, 15.6] ? | 2000 |
| `P.sides.rows2500` | dips_plus_trends_minus (12 price rules) | 11.7% [10.3, 13.1] **F** | 19.7% [18.0, 21.4] **F** | 18.4% [16.8, 20.2] **F** | 2000 |
| `P.sides.rows1200` | two_sided (12 price rules) | 8.0% [6.8, 9.2] ? | 14.8% [13.3, 16.4] ? | 7.8% [6.7, 9.0] | 2000 |
| `P.sides.rows1200` | dips_plus (12 price rules) | 9.3% [8.2, 10.7] **F** | 17.2% [15.7, 19.0] **F** | 9.2% [8.1, 10.6] | 2000 |
| `P.sides.rows1200` | dips_plus_trends_minus (12 price rules) | 13.7% [12.2, 15.2] **F** | 24.2% [22.4, 26.1] **F** | 15.3% [13.8, 16.9] ? | 2000 |
| `P.sides.rows700` | two_sided (12 price rules) | 8.6% [7.4, 9.9] ? | 16.2% [14.6, 17.8] ? | 3.8% [3.0, 4.7] | 2000 |
| `P.sides.rows700` | dips_plus (12 price rules) | 9.7% [8.4, 11.0] **F** | 17.6% [16.0, 19.3] **F** | 4.3% [3.5, 5.3] | 2000 |
| `P.sides.rows700` | dips_plus_trends_minus (12 price rules) | 14.9% [13.4, 16.5] **F** | 26.5% [24.6, 28.4] **F** | 8.5% [7.3, 9.8] | 2000 |
| `K.sides.unrelated` | raw_any (12 rules) | 5.2% [4.3, 6.3] | 10.3% [9.1, 11.8] | 9.8% [8.6, 11.2] | 2000 |
| `K.sides.unrelated` | raw_plus (12 rules) | 5.1% [4.3, 6.2] | 10.9% [9.6, 12.3] | 10.5% [9.3, 12.0] | 2000 |

Features that are not computed from the price but whose shocks are 0.9-correlated with the
same day's return (`f0` positively, `f1` negatively), raw-level rules:

| Cell | Target | Mean t | Favourable 5% | Unfavourable 5% | Two-sided 5% | n |
|---|---|---|---|---|---|---|
| `P.feedback.rho0.995.rows2500` | f0_raw_h28 | -0.37 | 1.9% [1.4, 2.4] | 10.4% [9.3, 11.5] **F** | 7.2% [6.4, 8.2] ? | 3000 |
| `P.feedback.rho0.995.rows2500` | f1_raw_h28 | +0.38 | 11.5% [10.4, 12.7] **F** | 2.2% [1.7, 2.8] | 7.5% [6.6, 8.5] ? | 3000 |
| `P.feedback.rho0.995.rows2500` | f0_raw_h90 | -0.41 | 1.6% [1.2, 2.1] | 10.9% [9.8, 12.0] **F** | 7.1% [6.2, 8.0] ? | 3000 |
| `P.feedback.rho0.995.rows2500` | f1_raw_h90 | +0.42 | 11.6% [10.5, 12.8] **F** | 1.9% [1.5, 2.5] | 7.0% [6.1, 7.9] ? | 3000 |
| `P.feedback.rho0.995.rows700` | f0_raw_h28 | -0.66 | 1.2% [0.9, 1.7] | 13.6% [12.4, 14.8] **F** | 7.4% [6.6, 8.5] ? | 2929 |
| `P.feedback.rho0.995.rows700` | f1_raw_h28 | +0.66 | 13.1% [11.9, 14.4] **F** | 1.0% [0.7, 1.4] | 6.8% [5.9, 7.8] ? | 2922 |
| `P.feedback.rho0.995.rows700` | f0_raw_h90 | -0.76 | 0.9% [0.6, 1.4] | 15.0% [13.8, 16.4] **F** | 7.6% [6.7, 8.6] ? | 2905 |
| `P.feedback.rho0.995.rows700` | f1_raw_h90 | +0.74 | 14.3% [13.0, 15.6] **F** | 0.7% [0.5, 1.1] | 7.1% [6.2, 8.1] ? | 2902 |
| `P.feedback.rho0.999.rows2500` | f0_raw_h28 | -0.64 | 0.8% [0.5, 1.2] | 12.4% [11.3, 13.7] **F** | 7.1% [6.2, 8.1] ? | 2826 |
| `P.feedback.rho0.999.rows2500` | f1_raw_h28 | +0.66 | 13.7% [12.5, 15.0] **F** | 0.8% [0.5, 1.1] | 7.1% [6.2, 8.1] ? | 2798 |
| `P.feedback.rho0.999.rows2500` | f0_raw_h90 | -0.68 | 0.6% [0.4, 1.0] | 13.4% [12.2, 14.7] **F** | 7.2% [6.3, 8.2] ? | 2814 |
| `P.feedback.rho0.999.rows2500` | f1_raw_h90 | +0.71 | 13.7% [12.5, 15.0] **F** | 0.7% [0.4, 1.1] | 7.4% [6.5, 8.4] ? | 2784 |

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

| Event | Rate [95% interval] | n | Nominal |
|---|---|---|---|
| `Y.plugin.garch_t5` select_1_of_1:passes_and_favourable_5 | 9.2% [8.0, 10.5] **F** | 2000 | 5.0% |
| `Y.plugin.garch_t5` select_1_of_1:passes_and_unadjusted_signal | 4.2% [3.4, 5.1] | 2000 | 5.0% |
| `Y.plugin.garch_t5` select_1_of_1:passes_truncation_test | 73.2% [71.3, 75.1] | 2000 | – |
| `Y.plugin.garch_t5` select_1_of_6:passes_and_favourable_5 | 17.8% [16.2, 19.6] **F** | 2000 | 5.0% |
| `Y.plugin.garch_t5` select_1_of_6:passes_and_unadjusted_signal | 10.2% [9.0, 11.7] **F** | 2000 | 5.0% |
| `Y.plugin.garch_t5` select_1_of_6:passes_truncation_test | 42.9% [40.8, 45.1] | 2000 | – |
| `Y.plugin.gauss` select_1_of_1:passes_and_favourable_5 | 10.8% [9.5, 12.2] **F** | 2000 | 5.0% |
| `Y.plugin.gauss` select_1_of_1:passes_and_unadjusted_signal | 6.1% [5.1, 7.2] | 2000 | 5.0% |
| `Y.plugin.gauss` select_1_of_1:passes_truncation_test | 74.7% [72.7, 76.5] | 2000 | – |
| `Y.plugin.gauss` select_1_of_6:passes_and_favourable_5 | 18.6% [17.0, 20.4] **F** | 2000 | 5.0% |
| `Y.plugin.gauss` select_1_of_6:passes_and_unadjusted_signal | 12.0% [10.7, 13.5] **F** | 2000 | 5.0% |
| `Y.plugin.gauss` select_1_of_6:passes_truncation_test | 41.3% [39.2, 43.5] | 2000 | – |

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

| Family (forward_min_return) | Purge gap recorded by the engine | Batches | Bars per batch | Bars needed for disjoint label windows |
|---|---|---|---|---|
| step14, h90 | 6 | 40 | 62 | 89 |
| step1, h90 | 89 | 8 | 312 | 89 |
| step5, h90 | 17 | 40 | 62 | 89 |
| step7, h28 | 3 | 40 | 62 | 27 |

| Cell | Target | Mean t | Favourable 5% | Unfavourable 5% | Two-sided 5% | n |
|---|---|---|---|---|---|---|
| `M.step1.h28` | f3_raw_h28_min | -0.01 | 5.3% [4.7, 6.0] | 5.1% [4.5, 5.9] | 5.1% [4.5, 5.9] | 4000 |
| `M.step7.h28` | f3_raw_h28_min | -0.01 | 5.1% [4.4, 5.8] | 5.2% [4.5, 5.9] | 5.0% [4.4, 5.8] | 4000 |
| `M.step1.h90` | f3_raw_h90_min | -0.01 | 5.5% [4.8, 6.2] | 5.0% [4.3, 5.7] | 5.1% [4.5, 5.8] | 4000 |
| `M.step5.h90` | f3_raw_h90_min | -0.01 | 5.4% [4.8, 6.2] | 5.1% [4.5, 5.9] | 4.8% [4.2, 5.5] | 4000 |
| `M.step14.h90` | f3_raw_h90_min | -0.01 | 4.6% [4.0, 5.3] | 4.8% [4.2, 5.5] | 4.5% [3.9, 5.2] | 4000 |

| Cell | Family | Any at 5% | Any at 10% | Promoted to E2 | n |
|---|---|---|---|---|---|
| `M.step1.h28` | raw_min (6 or 12 rules) | 4.9% [4.3, 5.6] | 10.3% [9.4, 11.3] | 10.3% [9.4, 11.3] | 4000 |
| `M.step7.h28` | raw_min (6 or 12 rules) | 6.7% [5.9, 7.5] | 13.0% [12.0, 14.1] | 12.9% [11.9, 14.0] | 4000 |
| `M.step1.h90` | raw_min (6 or 12 rules) | 4.8% [4.1, 5.5] | 10.2% [9.3, 11.2] | 8.6% [7.8, 9.6] | 4000 |
| `M.step5.h90` | raw_min (6 or 12 rules) | 9.8% [8.9, 10.7] **F** | 16.9% [15.8, 18.1] **F** | 13.2% [12.1, 14.2] | 4000 |
| `M.step14.h90` | raw_min (6 or 12 rules) | 11.8% [10.8, 12.8] **F** | 20.8% [19.6, 22.1] **F** | 15.3% [14.3, 16.5] ? | 4000 |
| `X.controls.family.step1.h90` | controls (6 rules) | 5.0% [4.4, 5.8] | 10.1% [9.2, 11.1] | 7.4% [6.7, 8.3] | 4000 |
| `X.controls.family.step14.h90` | controls (6 rules) | 17.3% [16.2, 18.5] **F** | 29.0% [27.6, 30.4] **F** | 15.1% [14.1, 16.3] ? | 4000 |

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

| Cell | Target | Mean t | Favourable 5% | Unfavourable 5% | Two-sided 5% | n |
|---|---|---|---|---|---|---|
| `W.mds` | wf1_h28 | -0.78 | 0.2% [0.1, 0.4] | 11.4% [10.2, 12.7] **F** | 5.6% [4.8, 6.6] | 2377 |
| `W.mds` | wf1_h7 | -0.65 | 1.2% [0.8, 1.7] | 12.9% [11.6, 14.3] **F** | 6.7% [5.8, 7.8] ? | 2454 |
| `W.mds` | wf3_h28 | -0.62 | 0.9% [0.6, 1.3] | 11.2% [10.1, 12.6] **F** | 5.2% [4.4, 6.2] | 2498 |
| `W.mds` | wf1_h28_score | -0.99 | 0.3% [0.1, 0.6] | 22.1% [20.5, 23.8] **F** | 11.5% [10.3, 12.8] **F** | 2500 |
| `W.mds` | wf3_h28_score | -0.71 | 0.8% [0.5, 1.3] | 13.7% [12.4, 15.1] **F** | 7.5% [6.5, 8.6] ? | 2500 |
| `W.gauss.nodrift` | wf1_h28 | -0.88 | 0.5% [0.3, 0.9] | 15.8% [14.4, 17.3] **F** | 6.9% [5.9, 8.0] ? | 2428 |
| `W.gauss.nodrift` | wf1_h7 | -0.71 | 0.7% [0.5, 1.1] | 14.4% [13.1, 15.9] **F** | 7.8% [6.8, 8.9] ? | 2488 |
| `W.gauss.nodrift` | wf3_h28 | -0.68 | 1.4% [1.0, 1.9] | 14.4% [13.1, 15.9] **F** | 9.1% [8.1, 10.3] **F** | 2498 |
| `W.gauss.nodrift` | wf1_h28_score | -0.97 | 0.7% [0.5, 1.1] | 22.6% [21.0, 24.2] **F** | 13.3% [12.0, 14.7] **F** | 2500 |
| `W.gauss.nodrift` | wf3_h28_score | -0.69 | 1.6% [1.2, 2.2] | 16.9% [15.5, 18.4] **F** | 10.4% [9.3, 11.7] **F** | 2500 |
| `W.regime` | wf1_h28 | -0.15 | 6.2% [5.2, 7.3] | 5.0% [4.1, 6.0] | 5.5% [4.6, 6.6] | 2075 |
| `W.regime` | wf1_h7 | -0.06 | 6.8% [5.8, 7.9] ? | 3.8% [3.1, 4.7] | 5.1% [4.2, 6.0] | 2250 |
| `W.regime` | wf3_h28 | -0.11 | 6.9% [6.0, 8.0] ? | 5.9% [5.0, 6.9] | 6.3% [5.4, 7.4] | 2393 |
| `W.regime` | wf1_h28_score | +0.12 | 14.5% [13.2, 15.9] **F** | 6.5% [5.6, 7.6] ? | 13.7% [12.4, 15.1] **F** | 2500 |
| `W.regime` | wf3_h28_score | +0.13 | 13.6% [12.3, 15.0] **F** | 5.9% [5.0, 6.9] | 12.3% [11.1, 13.6] **F** | 2500 |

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

| Cell | Target | Mean t | Favourable 5% | Unfavourable 5% | Two-sided 5% | n |
|---|---|---|---|---|---|---|
| `M.volrule` | vol_h28_min | -1.27 | 0.4% [0.2, 0.9] | 32.5% [30.4, 34.5] **F** | 20.3% [18.6, 22.1] **F** | 2000 |
| `M.volrule` | vol_h28_ret | +0.02 | 5.2% [4.4, 6.3] | 4.5% [3.7, 5.5] | 5.0% [4.1, 6.0] | 2000 |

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

| Attack class | Cells | Statistics | Inconclusive | Largest rate / nominal | at | Largest upper interval end / nominal |
|---|---|---|---|---|---|---|
| The lab's own setting (`baseline`) | 1 | 27 | 0 | 1.1 | `D.base/f3_z90_h7/unfavourable_5` | 1.27 |
| Calendar effects (`calendar`) | 2 | 48 | 0 | 1.25 | `K.calendar.step7/f0_raw_h28/favourable_5` | 1.48 |
| Controls baseline (walk-forward residual label) (`controls`) | 2 | 24 | 1 | 1.27 | `X.controls.hard.rows700/x_over_c_h7/favourable_5` | 1.50 |
| Very heavy tails (`heavy_tails`) | 3 | 90 | 0 | 1.23 | `D.t3/f3_score_h7/unfavourable_5` | 1.46 |
| Long memory and asymmetry in volatility (`long_memory_vol`) | 3 | 93 | 0 | 1.22 | `D.lm0.45/f5_raw_h7/unfavourable_5` | 1.45 |
| Blocks of missing feature values (`missing`) | 2 | 24 | 0 | 1.14 | `K.missing0.3.block20/raw/any_at_0_10` | 1.34 |
| Rare on-states (`rare_on_states`) | 12 | 144 | 0 | 1.25 | `D.gjr/f0_rare_h7/favourable_5` | 1.48 |
| Short samples, unrelated features (`short`) | 3 | 63 | 0 | 1.26 | `K.short.rows300/f1_raw_h28/unfavourable_5` | 1.49 |
| Skewed and jumpy returns (`skew_jumps`) | 3 | 93 | 0 | 1.16 | `D.jump6/f3_z90_h7/two_sided_5` | 1.38 |
| Decision steps above one, log-return target (`steps`) | 2 | 42 | 0 | 1.2 | `K.step14/f3_raw_h90/unfavourable_5` | 1.43 |
| Volatility regimes and breaks, log-return target (`vol_breaks`) | 3 | 75 | 2 | 1.37 | `D.volbreak4.trend3/f3_raw_h90/two_sided_5` | 1.61 |

- **The lab's own setting** (`D.base`, GARCH and Student-t(5), 3 000 searches of the 102-rule
  grid on independent worlds and seeds). The family rate is consistent with the half-point
  excess `BENCHMARK.md` §3.1 reports and with no excess at all:

| Cell | Target | Mean t | Favourable 5% | Unfavourable 5% | Two-sided 5% | n |
|---|---|---|---|---|---|---|
| `D.base` | f3_z90_h28 | -0.03 | 5.1% [4.4, 5.9] | 5.2% [4.5, 6.1] | 5.2% [4.5, 6.0] | 3000 |
| `D.base` | f3_raw_h28 | -0.00 | 5.4% [4.7, 6.3] | 5.4% [4.6, 6.2] | 5.3% [4.6, 6.2] | 3000 |
| `D.base` | f3_score_h28 | -0.04 | 5.1% [4.3, 5.9] | 5.2% [4.5, 6.1] | 4.4% [3.7, 5.2] | 3000 |
| `D.base` | f3_rare_h28 | -0.00 | 4.1% [3.4, 4.8] | 4.5% [3.8, 5.3] | 2.6% [2.1, 3.2] | 3000 |

| Cell | Family | Any at 5% | Any at 10% | Promoted to E2 | n |
|---|---|---|---|---|---|
| `D.base` | grid102 (102 rules) | 5.5% [4.7, 6.3] | 10.1% [9.1, 11.2] | 10.0% [9.0, 11.1] | 3000 |

- **Short samples** keep their level for unrelated features, but the family test cannot
  promote at all with four batches (fewer than 200 bars: the smallest attainable two-sided
  adjusted p is 0.125) and cannot reach 0.05 with five. That is a power hole, not a size
  failure.
- **Controls baseline, single trials.** A mechanical covariance between the tested position
  and the fitted control prediction was expected when the two share a factor. It was not
  found:

| Cell | Target | Mean t | Favourable 5% | Unfavourable 5% | Two-sided 5% | n |
|---|---|---|---|---|---|---|
| `X.controls.common0.9` | x_over_c_h28 | +0.03 | 5.2% [4.4, 6.3] | 4.7% [3.9, 5.7] | 5.9% [5.0, 7.1] | 2000 |
| `X.controls.common0.9` | x_over_c_h7 | -0.00 | 4.8% [4.0, 5.8] | 5.3% [4.4, 6.4] | 5.0% [4.1, 6.0] | 2000 |
| `X.controls.common0.9` | x_over_c_h28_score | +0.03 | 6.1% [5.1, 7.2] | 5.1% [4.2, 6.2] | 5.9% [4.9, 7.0] | 2000 |
| `X.controls.common0.9` | x_over_c_h28_train50 | +0.01 | 5.0% [4.1, 6.0] | 4.5% [3.6, 5.4] | 5.5% [4.5, 6.5] | 2000 |
| `X.controls.hard.rows700` | x_over_c_h28 | +0.03 | 5.1% [4.3, 6.2] | 5.0% [4.1, 6.0] | 4.6% [3.8, 5.6] | 2000 |
| `X.controls.hard.rows700` | x_over_c_h7 | +0.01 | 6.3% [5.4, 7.5] ? | 5.5% [4.6, 6.6] | 5.7% [4.7, 6.8] | 2000 |
| `X.controls.hard.rows700` | x_over_c_h28_score | +0.08 | 6.3% [5.3, 7.4] | 5.0% [4.1, 6.0] | 5.7% [4.8, 6.8] | 2000 |
| `X.controls.hard.rows700` | x_over_c_h28_train50 | +0.00 | 5.3% [4.5, 6.4] | 5.5% [4.6, 6.6] | 4.7% [3.9, 5.7] | 2000 |

- **Deterministic trends and cycles** are harmless under N1 (controls of failure 3), and
  volatility breaks are harmless for the log-return target even with trending features
  (`D.volbreak4.trend3`).
- **Eligibility computed from the price** (an unrelated signal judged only when the close is
  below its 200-bar mean, `P.condition`) is clear, and so are **one-sided families of unrelated
  features** (`K.sides.unrelated`).

## 7. Coverage: every attack class tried

| Attack class | Cells | Statistics | FAIL | Inconclusive | Clear | Largest rate / nominal |
|---|---|---|---|---|---|---|
| The lab's own setting (`baseline`) | 1 | 27 | 0 | 0 | 27 | 1.1 |
| Calendar effects (`calendar`) | 2 | 48 | 0 | 0 | 48 | 1.25 |
| Controls baseline (walk-forward residual label) (`controls`) | 2 | 24 | 0 | 1 | 23 | 1.27 |
| The forward_min_return target when volatility has levels (`forward_min_return`) | 7 | 93 | 55 | 6 | 32 | 18.67 |
| Very heavy tails (`heavy_tails`) | 3 | 90 | 0 | 0 | 90 | 1.23 |
| A label that volatility predicts by construction (`label_semantics`) | 1 | 6 | 2 | 0 | 4 | 6.49 |
| Walk-forward linear signals (`linear_wf`) | 2 | 30 | 14 | 4 | 12 | 4.51 |
| Walk-forward linear signals when returns have regimes (`linear_wf_attribution`) | 1 | 15 | 4 | 3 | 8 | 2.9 |
| Long memory and asymmetry in volatility (`long_memory_vol`) | 3 | 93 | 0 | 0 | 93 | 1.22 |
| Blocks of missing feature values (`missing`) | 2 | 24 | 0 | 0 | 24 | 1.14 |
| One-sided hypotheses inside a family (`mixed_sides`) | 4 | 33 | 11 | 10 | 12 | 2.98 |
| Exploration and reserve end to end (E2 promotion, then R1 replication) (`pipeline`) | 5 | 14 | 4 | 4 | 6 | 6.62 |
| Plugins: selection on the full sample passes the truncation test (`plugins`) | 2 | 8 | 6 | 0 | 2 | 3.73 |
| A fixed family declared after its members' outcomes are known (`post_hoc_family`) | 1 | 4 | 3 | 0 | 1 | 9.96 |
| Rules and features that respond to the price (`price_derived`) | 9 | 146 | 45 | 28 | 73 | 3.88 |
| Per-decision families with a decision step above one (purge gap) (`purge_gap`) | 7 | 51 | 6 | 2 | 43 | 3.46 |
| Rare on-states (`rare_on_states`) | 12 | 144 | 0 | 0 | 144 | 1.25 |
| Short samples, unrelated features (`short`) | 3 | 63 | 0 | 0 | 63 | 1.26 |
| Skewed and jumpy returns (`skew_jumps`) | 3 | 93 | 0 | 0 | 93 | 1.16 |
| Slow drift regimes with persistent, unrelated features (`slow_regimes`) | 7 | 39 | 21 | 7 | 11 | 7.82 |
| Decision steps above one, log-return target (`steps`) | 2 | 42 | 0 | 0 | 42 | 1.2 |
| Deterministic trends and cycles in features (`trends`) | 9 | 105 | 66 | 7 | 32 | 15.34 |
| Volatility regimes and breaks, log-return target (`vol_breaks`) | 3 | 75 | 0 | 2 | 73 | 1.37 |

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

| Event | Rate [95% interval] | n | Nominal |
|---|---|---|---|
| `Z.pipeline.price` price_signed:promoted_E2 | 18.5% [17.5, 19.5] **F** | 6000 | 10.0% |
| `Z.pipeline.price` price_signed:promoted_E2_and_replicated_R1 | 0.9% [0.7, 1.2] ? | 6000 | 0.5% |
| `Z.pipeline.price` price_two_sided:promoted_E2 | 12.6% [11.8, 13.4] | 6000 | 10.0% |
| `Z.pipeline.price` price_two_sided:promoted_E2_and_replicated_R1 | 0.6% [0.5, 0.9] ? | 6000 | 0.5% |
| `Z.pipeline.price` unrelated:promoted_E2 | 9.9% [9.2, 10.7] | 6000 | 10.0% |
| `Z.pipeline.price` unrelated:promoted_E2_and_replicated_R1 | 0.2% [0.1, 0.4] | 6000 | 0.5% |
| `Z.pipeline.regime.len700.rho0.999` level48:promoted_E2 | 12.8% [11.8, 13.9] | 4000 | 10.0% |
| `Z.pipeline.regime.len700.rho0.999` level48:promoted_E2_and_replicated_R1 | 1.0% [0.7, 1.4] ? | 4000 | 0.5% |
| `Z.pipeline.regime.len400.rho0.995` level48:promoted_E2 | 12.6% [11.6, 13.6] | 4000 | 10.0% |
| `Z.pipeline.regime.len400.rho0.995` level48:promoted_E2_and_replicated_R1 | 0.5% [0.4, 0.8] ? | 4000 | 0.5% |
| `Z.pipeline.trend` level48:promoted_E2 | 52.7% [50.9, 54.4] **F** | 3000 | 10.0% |
| `Z.pipeline.trend` level48:promoted_E2_and_replicated_R1 | 0.3% [0.1, 0.5] | 3000 | 0.5% |
| `Z.pipeline.minret` raw_min:promoted_E2 | 66.2% [64.5, 67.8] **F** | 3000 | 10.0% |
| `Z.pipeline.minret` raw_min:promoted_E2_and_replicated_R1 | 1.9% [1.5, 2.5] **F** | 3000 | 0.5% |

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
