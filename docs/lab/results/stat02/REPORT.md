# STAT-02: statistical validity and discovery power

Synthetic worlds and declared seeds only. Nothing here is evidence about the Bitcoin market, and
nothing activates a policy or authorises research on real outcomes. Policy v6 stays active.

Base `ae7d4a48b77e48ad3d60336eb93e073562b41d65`, branch `dev/stat-02`. `lab/engine.py`,
`lab/inference.py` and every other shared file are unchanged; the engine change is the unapplied
`core.patch`.

## 1. Result

1. **The zero in the positive control has one cause: the return-driven screen.** On 500 fresh
   worlds B1 finds a true rule in 90.2% [87.3, 92.5], the I1 candidate in 0.0% [0.0, 0.8], the
   STAT-02 pipeline in 89.8% [86.8, 92.2]. Putting the screen back into the STAT-02 pipeline
   gives 0 of 500. Causal centring costs nothing there (90.0%) and memory-sized batches
   0.4–1.0 points. Without the screen, the common family calendar of STAT-01 is the second
   cause (26.0% with the family batches adopted here, 74.0% of 200 tuning worlds with
   single-test batches).
2. **The screen conflates three things, and they need different statistics.** A rule computed
   from the price, a feature that responds to returns, and a feature that merely correlates
   with them are now three classes computed from the spec and the inputs. Price-path rules get
   an exact test under a symmetric null (recursive sign randomisation). In the three symmetric
   worlds each one-sided rate is 4.1–5.7% on the 24 complete measurements (3.6–6.1% on the 52
   with at least 1 500 usable simulations) and the mean t at most 0.08 in absolute value; on
   the same rules B1 has tails up to 12.7% and a mean t up to 0.63, the causal batch test tails
   up to 7.8% and a mean t up to 0.16. In the asymmetric world `endo` the recursive test fails
   (section 8). Responsive features are computed and enter family tests two-sided.
3. **Family validity improved and no longer rests on exclusion by class.** Of 40 null family
   cells the STAT-02 family test meets the bound in 36, I1 in 37, B1 in 16; its four failures
   have 6.3–6.5% at a nominal 5%. On the 12 tournament null and trap cells with 2 000 worlds it
   meets the bound in 12, I1 in 7, B1 in 5. Part of this is refusal and not calibration: the
   two probe-B level families that I1 failed (7.3% and 8.6%) are at 0.3% and 0.1% because the
   family test admits on average none of their 48 slow members (section 7).
4. **Not every criterion is met, and two of them cannot be met together with what was
   measured.** A single one-sided test of a responsive rule does not hold criterion (b): 298 of
   566 complete measurements fail (one tail up to 12.8%, mean t up to 0.58 in absolute value).
   No method tried repairs this at acceptable cost (section 5). So either responsive rules are
   refused, and the positive control stays at 0%, or they are promoted by a family test that is
   valid two-sided at the family level although their single one-sided tests are not validated.
   That choice is the owner's (section 8).
5. **The power criterion is not met.** Single tests reach 90% of B1 only at 2 500 rows and
   more: of 64 cells, 22 are below (I1: 26), all at 700 or 1 200 rows, and causal centring
   alone accounts for 16. Family search at 2 500 rows is below in 9 of 16 cells (I1: 12).
6. **The fail-closed matrix admits little.** By the rule declared before the run, 8 of 130
   cells are validated for one-sided use, all exogenous. The rest fail or are incomplete,
   largely because a hidden delayed response shares its observable coordinates with exogenous
   rules, and because of a bookkeeping artefact of the declared rule (section 6.3).

## 2. What was measured, and on which seeds

| File | Content |
|---|---|
| `PROTOCOL.md` | Protocol and reporting seeds, committed at `b56df2a` before any reporting seed was evaluated |
| `report.json`, `report_tables.md` | Reporting run, seeds 121 600 000–121 759 999 and 121 800 000–121 854 999, 14 848 s on two cores |
| `admissibility.json`, `assessment.json` | Matrix and criteria, built by `lab.stat02_matrix` |
| `tuning_v1.json`, `tuning_v2.json` | Tuning runs, seeds 121 000 000–121 254 999 |
| `experiments/` | Exploratory scripts with their outputs, tuning seeds 121 490 000–121 496 999, including the approaches that failed |
| `decompose.py`, `summarise.py` | Tables from a result file; nothing is simulated |

Three rates are kept apart everywhere: admission (eligible / usable), conditional rejection
(given eligible) and unconditional rejection (eligible and rejected, over usable).

Deviations from the protocol are in section 10.

## 3. Diagnosis: where the power of STAT-01 / I1 went

### 3.1 Family search (positive control, 500 reporting worlds, own level 0.10)

| Pipeline | Centring | Batches | Calendar | Screen | Found a true rule |
|---|---|---|---|---|---|
| `baseline` (B1) | full sample | B1 | one | – | 90.2% [87.3, 92.5] |
| `pipeline_b1batch` | causal | B1 | tiers | – | 90.0% [87.1, 92.3] |
| `pipeline_c10` | causal | memory, single-test length | tiers | – | 89.2% [86.2, 91.6] |
| `pipeline` (recommended) | causal | memory, family length | tiers | – | 89.8% [86.8, 92.2] |
| `pipeline_dual` | full if no response seen | memory | tiers | – | 89.8% |
| `pipeline_common` | causal | memory | slowest member | – | 26.0% [22.4, 30.0] |
| `pipeline_screen` | causal | memory | tiers | yes | 0.0% [0.0, 0.8] |
| `pipeline_common_screen` | causal | memory | slowest member | yes | 0.0% |
| `i1_candidate` | causal | memory, blocks | slowest member | yes | 0.0% [0.0, 0.8] |

All ten rules on the planted column `flow` respond to returns (its shock has correlation 0.5
with the same day's return shock). The STAT-01 screen calls six of them return-driven; the
other four escape it through a lag, an absolute value or a rank and are admitted, but they
carry too little of the effect and sit on the common calendar (`experiments/pc1.out.txt`).

At plausible sizes the picture is the same: at ideal Sharpe 1.0 B1 finds a true rule in 10.4%,
I1 in 0.0%, the STAT-02 pipeline in 10.6%; at 0.5 in 3.8%, 0.0%, 3.6%.

### 3.2 Family search on `lab.worlds` (grid of 102, 2 500 rows, any true member at 10%)

| Effect at signal-to-noise 0.12 | B1 | I1 | STAT-02 |
|---|---|---|---|
| linear | 82.8% | 76.6% | 80.0% |
| delayed | 80.8% | 70.8% | 72.6% |
| regime | 58.6% | 49.6% | 51.6% |
| threshold | 57.0% | 52.0% | 53.0% |
| missing | 63.2% | 53.6% | 59.0% |

On tuning seeds causal centring with B1 batches gave 81.0% on `linear` against 85.0% for B1
and 77.0% for I1 (`tuning_v2.json`): about half of I1's loss in this family is centring, the
other half the common calendar. Features are exogenous here, so the screen plays no part.

### 3.3 Single tests (64 cells of `lab.worlds` `linear`, 2 000 reporting simulations)

Unconditional one-sided 5% power as a ratio to B1 (`decompose.py`):

| Rows | Causal centring, B1 batches | + memory blocks of STAT-01, any batch count | + admission (I1) | STAT-02 statistic, any batch count | STAT-02 |
|---|---|---|---|---|---|
| 700 | 0.888 | 0.828 | 0.706 | 0.841 | 0.794 |
| 1 200 | 0.927 | 0.890 | 0.859 | 0.895 | 0.878 |
| 2 500 | 0.971 | 0.963 | 0.961 | 0.962 | 0.960 |
| 4 000 | 0.978 | 0.979 | 0.979 | 0.977 | 0.977 |

By horizon the I1 ratio falls from 0.934 at 7 bars to 0.775 at 90; STAT-02 from 0.936 to 0.830.
Admission at 700 rows is 84.7% for I1 and 93.6% for STAT-02. At signal-to-noise 0 every method
rejects 4.9–5.1% in each tail on these rules.

### 3.4 The causes, one by one

| Cause | Finding | Size |
|---|---|---|
| Admission rules | The return-driven screen removes every rule on a responsive column | All of the positive control; nothing on exogenous worlds |
| | Batch-count admission (six batches of the needed length) | 12 points of B1's power at 700 rows, 0 at 2 500 |
| Causal centring | Expanding-mean positions and forward-demeaned returns cost about (weight memory × ln rows / rows) of the variance | 11 points at 700 rows, 7 at 1 200, 3 at 2 500; 16 of 64 cells below 90% from this alone |
| Estimand | The causal sum and the sample covariance estimate the same effect; they differ only by the centring above | no separate loss found |
| Batch construction | Whole blocks of `ceil(need / 40)` bars and 40 blocks a batch make a batch up to twice as long as needed | 6 points at 700 rows; the direct design recovers about a third |
| Family calendar | Every member inherits the batch length of the slowest admitted member | 16 points on the positive control at single-test batch length; about half of I1's loss on `lab.worlds` |
| Dependence | Under the drift stress the variance of the sum exceeds its per-bar variance by about 1 + 0.01 × weight memory; batches must span the memory | This is the reason for memory-sized batches, not an error |
| Effective sample | At 90 bars and 700 rows there are about seven non-overlapping holding periods | I1 admits 37% of trials there, STAT-02 70% (tuning) |
| Multiplicity | The joint sign-flip test is unchanged; with fewer batches its far tail needs a larger statistic | part of the calendar loss above |
| Benchmark implementation | The tournament harness reproduces B1 exactly and scores every pipeline on the same worlds; no defect was found that explains the zero | none |
| Truth labels | A claim is false when the population capture of its rule is below 0.05. At Sharpe 3 price-driven columns become weakly predictive, so "false" there is not "null" | B1 has 11.6% false claims at 10% in the positive control, STAT-02 9.0%; this inflates neither pipeline's found rate |

One labelling error was this task's own: `map_market` marked the entangled columns of the
regime-drift market as nulls (section 10).

## 4. The return-driven screen

`lab.inference.return_driven` asks one question (do the changes of the signal follow recent
returns, or is a feature the price?) and answers three different situations with one
exclusion.

| Situation | Class here | What goes wrong with a batch t-test | What is done |
|---|---|---|---|
| The rule is a function of the price path | `price_path` | Its payoff is a quadratic form in returns: right-skewed for trend rules, left-skewed for dip rules. The statistic is unbiased, its t is not symmetric | Recursive sign randomisation |
| A feature responds to the return of the same or a recent bar | `responsive` | The same skew, weaker; and an eligibility rule that uses the memory of the weights selects on the path | Computed; two-sided in families; not validated one-sided |
| The response is too weak, later than six bars, or to the size of a return | `exogenous` (unseen) | As above when it is strong enough | Measured in the worlds `weak` and `endo` |

Three further findings.

- **The screen can be evaded by a transform.** It tests the signal. A lag of ten bars moves the
  response beyond the six lags inspected, and an absolute value removes its sign. `classify`
  tests the raw column as well.
- **Full-sample centring is not safe for a rule the screen passes.** Using it whenever no
  response is seen (`s2dual`) recovers power (13 of 64 tuning cells below 90% instead of 26)
  but gives a mean t of −0.19 for a response at lag ten and −0.36 for a 200-bar average of the
  price offered as a column (`tuning_v1.json`, `map_weak`). Rejected.
- **Selection through eligibility.** For a responsive rule the memory of the weights depends on
  the path. Among eligible trials the trend rule had a mean t of −0.24 and the valuation rule
  +0.43 on tuning seeds, against −0.06 and +0.19 for all trials. This is why STAT-01 kept B1
  batches for these rules, and why the recursive test uses no batches.

## 5. Literature and the alternatives measured

| Approach | Source | Outcome |
|---|---|---|
| Per-bar aggregation of overlapping returns | Hodrick (1992); Britten-Jones, Neuberger and Nolte (2011) | Kept from B1 and STAT-01 |
| Batch-means t-test, sign changes of batches | Ibragimov and Müller (2010); Canay, Romano and Shaikh (2017) | Kept. Fixed-b and equal-weighted-cosine tests (Kiefer and Vogelsang 2005; Lazarus, Lewis, Stock and Watson 2018) are the same trade-off between degrees of freedom and batch length and were not run |
| Bias and non-standard t of predictive regressions with persistent, endogenous regressors | Stambaugh (1999); Amihud and Hurvich (2004); Campbell and Yogo (2006); Kostakis, Magdalinos and Stamatogiannis (2015) | The mechanism behind the skew of responsive rules. Their remedies assume a linear regressor with autoregressive dynamics; a rule here is an arbitrary threshold of an arbitrary transform |
| Exact sign tests under feedback | Campbell and Dufour (1995, 1997) | Basis of the recursive test: under a conditionally symmetric null the signs of demeaned returns are exchangeable whatever the rule did with earlier prices |
| Recursive-design wild bootstrap | Gonçalves and Kilian (2004); Davidson and Flachaire (2008) | **Adopted for price-path rules** as `recursive_flip`: flip signs, rebuild the price, recompute the rule |
| Skewness-corrected t | Johnson (1978); Hall (1992) | **Failed** (`experiments/hall.out.txt`): both tails grow, the mean t barely moves. The skew is between a batch and the variance of later batches, not inside a batch |
| Within-batch centring | STAT-01 `within_block`; in the spirit of the less persistent instrument of Kostakis et al. | Valid almost everywhere (2 533 of 2 620 cells), power 0.51–0.71 of B1. With longer blocks the power returns and the skew with it (`experiments/wbq.out.txt`). **Not adopted** |
| Recursive randomisation with an estimated response of the feature | this task (`experiments/resp.py`) | Roughly halves the distortion of responsive rules (flow: lower tail 7.3% → 5.7%, mean t −0.14 → −0.07 on 600 tuning worlds). **Promising, not validated**: about 100 recomputations per test, and still off under asymmetric returns |
| Centring by the exposure a spec implies | this task (`experiments/prior.py`) | 53.3% → 57.7% power at 700 rows where B1 has 65.2%. Small; **not adopted** |
| Long-scale guard on the memory estimate; margin on the memory | this task | **No effect** (`experiments/guard_family_slow_level.json`, `tuning_v2.json`) |
| Direct batch design | this task | **Adopted**: 19 batches of 126 bars where whole blocks give 15 of 160 |
| Tiers, family batch length, effective batches | this task; level split by Bonferroni, joint test inside a tier as in Westfall and Young (1993), Romano and Wolf (2005) | **Adopted** (`experiments/famdesign.out.txt`, `tourcheck.out.txt`) |

## 6. Recommended design

### 6.1 Statistic by class

- **Class** (`classify`): `price_path` if every input is computed from the target price;
  `responsive` if the signal, a raw input column or the eligibility mask follows the return of
  the same or one of the five previous bars by at least max(0.1, 4 / √rows), or if only some
  inputs are the price; `exogenous` otherwise. Inputs only, never a later return.
- **Exogenous and responsive rules** (`block_test`): causal centring as in STAT-01; batches of
  max(40, need) bars with `need` from the memory of the weights under the declared drift
  stress; at most 40 batches; eligible with six.
- **Price-path rules** (`recursive_flip`): the causal sum over the square root of its realised
  quadratic variation, referred to its own law over paths with the signs of the demeaned
  returns changed and the rule recomputed. No batches, so nothing is selected on the path.
- **Families** (`family_test`): each member in the tier of its own batch length (40, 80, 160 …
  bars), the joint sign-flip max-statistic inside a tier, the level shared between tiers by
  size. Family batches are twice as long as single-test batches. A member needs twelve batches
  in its tier, must be live in twelve, and must spread its weights over the equivalent of
  twelve. Responsive and price-path members are tested two-sided. Price-path members can form
  a recursive tier.

### 6.2 Admission

Runtime eligibility and validated admission are two answers (`lab.stat02.admission`).

- *Eligible*: the statistic can be computed with enough batches. Checked from the spec and the
  inputs. It says nothing about the level of the test.
- *Validated*: eligible, and the cell (class, horizon rounded up, bars rounded down, weight
  memory rounded up) was measured on reporting seeds in enough null worlds and met its
  criterion in all of them. Absent, incomplete and failed cells are refused alike.
- Two uses are judged apart: `one_sided` is criterion (b); `two_sided` asks only that the
  two-sided 5% rate has an upper bound of 7.5%. The second is this task's proposal and is never
  counted as meeting (b).
- The world that produced the data is not a coordinate. A cell is the worst case over worlds.

### 6.3 The matrix of this run

| Class | Cells | One-sided: validated / failed / incomplete | Two-sided |
|---|---|---|---|
| exogenous | 60 | 8 / 20 / 32 | 8 / 5 / 47 |
| responsive | 61 | 0 / 38 / 23 | 0 / 18 / 43 |
| price_path | 9 | 0 / 3 / 6 | 0 / 0 / 9 |

Validated: horizon 7 with memory up to 16 bars at 500, 1 000, 2 000 and 3 500 bars; horizon 28
with memory up to 32 at 500, 1 000 and 3 500 bars; horizon 90 with memory up to 64 at 3 500
bars.

Why so few:

- **A hidden response shares coordinates with exogenous rules.** Of the 20 failed exogenous
  cells, 14 fail only in the worlds of this task. The column `lag10` responds to the return
  ten bars earlier, is classed exogenous, and has a lower tail of 6–8.4% and a mean t down to
  −0.23. A fail-closed rule that cannot see the response has to refuse the cell.
- **An artefact of the declared rule.** Every (world, rule, horizon, rows, class) is judged on
  its own. In a few of 3 000 simulations the screen gives an exogenous rule the class
  `responsive`, or the reverse; those few simulations are an incomplete measurement and block
  the cell. 1 300 of the 1 668 incomplete responsive measurements come from the stress worlds.
- **Price-path cells lack simulations.** The run had exactly 2 000 simulations and a trial is
  dropped when the rule has no variation on one randomised path. 74 of 110 measurements ended
  below 2 000 usable simulations: 11 at 1 900–1 999, 31 at 1 500–1 899 and 32 below 1 500.

Supplementary, **post hoc and not binding** (`admissibility_pooled_posthoc.json`,
`lab.stat02_matrix.pooled`): pooling the measurements of a world within a cell gives 31
validated exogenous cells, 6 price-path cells and no responsive cell. On the seven stress
worlds alone the declared rule validates 30 of 50 exogenous cells. Judged at 1 500 usable
simulations instead of 2 000, all 52 price-path measurements of the three symmetric worlds
(`indep`, `garch`, `null_garch`) that reach that count pass; in the market world, which has a
leverage effect, 12 of 13 pass and one fails (a tail of 6.5%); in `endo` 11 of 13 fail. Pooling
overstates the number of independent simulations, a count of 1 500 is below what criterion (b)
asks for, and all three views were chosen after the results were seen.

## 7. Every original criterion

| Criterion | Result | Met |
|---|---|---|
| One-sided 5% rates: upper Wilson bound ≤ 7.5% with ≥ 2 000 admitted simulations | Exogenous: 1 247 measurements pass, 26 fail, 527 are incomplete; worst complete tail 8.4%. Price path: 29 pass, 7 fail (6 of them in `endo`), 74 incomplete. Responsive: 268 pass, 298 fail, 1 668 incomplete; worst tail 12.8% | **Only for the 8 validated cells.** Not for responsive rules; not established for price-path rules |
| Absolute mean null t ≤ 0.1 | Largest among complete measurements: exogenous 0.23 (hidden delayed response), price path 0.23 (`endo`), responsive 0.58 | **Only for the validated cells** |
| Family false positives: ≤ 7.5% at 5%, ≤ 15% at 10% | 36 of 40 family cells; the four failures have 6.3–6.5% at 5% (one of them with 1 000 simulations). 12 of 12 tournament null and trap cells with 2 000 worlds. Decoys (500 worlds, below the count the criterion asks for): 4.2–5.6% | **Not fully**: 4 of 40 cells fail at the margin |
| Power ≥ 90% of B1 | Single: 42 of 64 cells (I1: 38). Family on `lab.worlds`: 7 of 16 (I1: 4). Tournament effect cells, 500 worlds each: positive control 99.6% of B1, Sharpe 1.0 102%, Sharpe 0.5 95%, `conditional@1` 97%, `single_regime@1` 100%; below 90% at `linear@0.2` (6 worlds against 8) and `threshold@1` (8 against 18), both with rates under 4% | **No**: 22 of 64 single cells (all at 700 and 1 200 rows) and 9 of 16 family cells at 2 500 rows are below |
| Positive control > 80% | 89.8% [86.8, 92.2] of 500 worlds; 90% of the 40 tuning worlds of the existing test | **Yes** for `lab.stat02:pipeline`; only if responsive members may be promoted |

For comparison on the stress map of STAT-01, fresh seeds, per simulated cell: I1 has 1 023
validated, 4 failed, 301 incomplete and 656 not eligible; B1 1 141 validated and 807 failed.
The STAT-02 batch statistic applied to every class without admission by class has 1 290
validated, 284 failed and 410 incomplete. Of the 284, 278 are feedback or price-derived rules:
computing a rule is not the same as admitting it. The other six are slow exogenous level and
volatility rules under the drift stress with one tail at 6.6–6.8% (upper bound 7.6–7.8%);
B1 fails all six of them and I1 three.

Reduced admission is not counted as performance anywhere above: the power ratios are
unconditional, and six of the seven probe-B level families pass because their slow members
are refused (on average 0.0–2.0 admitted members of 48; 18 in the seventh), which the tables
show.

### The trade-off that cannot be resolved here

Criterion (b) for a single one-sided test and the positive control cannot both hold for a
responsive column with the methods measured.

| Policy | Positive control | One-sided size of responsive rules | Family false positives |
|---|---|---|---|
| Refuse responsive rules (literal reading of (b); equals `pipeline_screen`) | 0.0% | not applicable | as below, with fewer members |
| Admit them to two-sided family tests only (`pipeline`) | 89.8% | not validated: 298 of 566 complete measurements fail | 36 of 40 cells; with responsive members: `null_feedback` 5.6% / 11.7%, `market/null/grid` 5.8% / 9.8%, `weak` 4.6–6.0%, `endo` 5.8–6.5% |

## 8. Usefulness for BTC-Lab, and what limits it

**Open decision for the owner.** Whether a rule on a responsive column may be promoted by a
family test. Flows, funding, open interest and valuation ratios all respond to the price; with
the literal reading of (b) the lab cannot study them, with the two-sided reading it can, at a
family-wise error that held in 36 of 40 cells and at a single-test asymmetry that is documented
and not repaired.

**Solved or solvable by method.**

- Exclusion of whole research classes by the screen: solved for families, and for single tests
  of price-path rules in symmetric worlds.
- The common family calendar and the rounding of batches: solved.
- A response hidden behind a transform: solved by testing raw columns. A response later than
  six bars: not solved; a longer window is the obvious next step and needs its own tuning.
- One-sided inference for responsive features: not solved. The response-model randomisation
  is the candidate; it needs a faster implementation and a full reporting run.
- Asymmetric returns: the recursive test is exact only under symmetry. In `endo` (negatively
  skewed shocks and asymmetric volatility) all six complete measurements fail criterion (b),
  with tails between 1.1% and 7.6% and a mean t up to 0.23 in absolute value. A resampling
  that keeps the third moment was not tried.
- The bookkeeping of the matrix (pooling per world, more than 2 000 simulations for the
  recursive test): solvable in the coordinator's run.

**Imposed by the number of independent observations.**

- Any rule whose exogeneity cannot be certified needs weights known in advance, and that costs
  about (weight memory × ln rows / rows) of the variance. At 700 rows this is 11% of B1's power
  and no predictable centring avoids it.
- Under the drift stress of PLAN-01 a batch must span the memory of the weights, which is at
  least the horizon. A 90-bar horizon on 700 rows holds about seven independent periods; a
  slow level rule on 2 500 rows holds fewer than twelve batches and is refused by the family
  test. A slow feature cannot be told from a slow regime with a handful of swings.
- At plausible sizes the search finds little whatever the statistic: 10% at ideal Sharpe 1.0
  and 4% at 0.5 on 2 500 rows, for B1 and STAT-02 alike. The best rule of the grid captures
  0.61 of the ideal Sharpe ratio, so its t grows as 0.61 × √years. A family of 102 needs a t of
  about 4.3 for 80% power, which is roughly fifty years of daily data at Sharpe 1.0; one
  prespecified one-sided test needs about seventeen. Bitcoin has fewer. On the available
  history a search can find only effects of ideal Sharpe well above 1, and plausible effects
  only as prespecified hypotheses confirmed prospectively.

Synthetic success does not establish validity on market data: the drift stress, the response
strengths and the asymmetry of the worlds are assumptions.

## 9. Reproduction

    pip install -r requirements-lab.txt
    python -m unittest tests.test_lab_stat02
    python -m lab.stat02_run --suite tune --out tuning.json            # about 100 minutes on two cores
    python -m lab.stat02_run --suite report --out report.json          # about 4.1 hours on two cores
    python -m lab.stat02_matrix docs/lab/results/stat02/report.json --out admissibility.json --assess assessment.json
    python docs/lab/results/stat02/summarise.py docs/lab/results/stat02/report.json
    python docs/lab/results/stat02/decompose.py docs/lab/results/stat02/report.json

`report.json` was produced by `lab/stat02.py`, `lab/stat02_run.py` and `lab/stat02_worlds.py`
as committed at `b56df2a`; these three files have not changed since. Its `code_sha256` covers
them and the core files they call. The reporting seeds are spent: an independent run must take
seeds from another range (`lab.stat02.SEEDS`).

## 10. Deviations from the protocol

1. **Matrix builder, price-path cells.** As committed with the protocol, the builder put the
   batch-test measurements of price-derived rules into price-path cells, which the protocol
   assigns to the recursive test. Corrected while the run was in progress, after a look at the
   finished `map` section.
2. **Null labels of the regime-drift market.** `map_market` marked every rule a null. With
   regime drift the columns `lev`, `val`, `rvol` and the price are entangled with returns in
   BENCH-01's own truth and are not nulls. `lab.stat02_matrix.true_null` excludes them; the run
   file is unchanged.
3. **Simulation counts of the recursive test.** 2 000 simulations were declared and run; cells
   in which a rule was degenerate on a randomised path fell below 2 000 usable simulations and
   are reported as incomplete. Nothing was re-run.
4. **Family cells below 2 000 simulations.** `family_flip` (1 000) and the decoy cells (500)
   were declared at those sizes; they cannot meet a criterion that asks for 2 000 and are
   reported with their rates only.

No constant of the method changed after the protocol commit, and no cell was re-run.
