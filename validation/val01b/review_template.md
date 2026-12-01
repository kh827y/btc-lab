# VAL-01B — Blind adversarial review of the candidate inference and the G1 cross-check

**Status:** complete for the scope of `docs/lab/assignments/P1/VAL-01B.md`, with the limits listed
in section 8. Synthetic data only. Nothing here is evidence about the Bitcoin market, nothing in it
activates policy v7, and nothing in it says whether gate G1 is met: this document reports statuses;
the coordinator decides.

| | |
|---|---|
| Branch / base | `dev/val-01b` from BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f` |
| Blindness | Inputs: the code of `lab/` (engine, inference, evaluate, spec, `stat02*`, markets, tournament), `docs/lab/results/stat02/PROTOCOL.md` and `admissibility.json`, VAL-01's review and everything under `validation/val01/`. Not read: `REPORT.md`, `INTEGRATION.md`, `report_tables.md`, `assessment.json`, `experiments/`, the STAT-01 and STAT-02 handoffs, `INFERENCE_VALIDITY.md`, `results/stat01/`, other task files, any `dev/*` branch. Nothing was opened by mistake. `core.patch` and `admissibility_pooled_posthoc.json` are in neither list and were not opened either |
| Files edited outside "Owns" | None |
| Part A | `validation/val01b/crosscheck.json`; protocol and code frozen at `e54988e` (code hash `1d7e86501d0a…`) before any reporting seed |
| Part B | `validation/val01b/result.json`, `failure_worlds.json`, `measurements.json`; protocol and cells frozen at `8307272` (code hash `8a0f116db67a…`) before any reporting seed of part B |
| Decision rule | `validation/val01b/decide.py`, `PROTOCOL.md` section 4. `python validation/val01b/decide.py <file>` recomputes every status: 0 disagreements in both files |
| Tables | `validation/val01b/TABLES.md`, printed from the two result files by `summarize.py`. The tables below are copied from it by `python validation/val01b/summarize.py review`; no number in a table was typed by hand |

Rates are written `rate (events/simulations; 95% Wilson interval in percent)`. A failure is a rate
whose interval lies above 1.5 × nominal on at least 2 000 simulations.

## 1. Result in brief

1. **The harness reproduces VAL-01.** On fresh seeds of namespace 126 the frozen B1 reference
   fails again in 233 of VAL-01's 237 failure records, and all 237 fresh rates are within Monte
   Carlo error of VAL-01's. The four records that do not fail again are inconclusive (7.6–8.5%
   against 8.6–9.0%), not clear. BENCH-01's trap cells fail and its control cells hold on B1, as
   `lab.tournament` expects.
2. **No VAL-01 failure world and no BENCH-01 trap breaks an admitted cell of the STAT-02
   candidate.** Of 333 records, 308 are `refused`, 13 `not_applicable` and 12 `inconclusive`;
   none `holds`, because in VAL-01's worlds the candidate admits almost nothing: the twelve
   records with any admitted simulation have 1 to 1 163 of them, with rates of 0–0.8%.
3. **The I1 candidate has no validated admission**, so all its 320 applicable records are
   `refused`. Its runtime-eligible path is reported beside the status: it fails the 1.5 × bound
   in one record (the level family in drift regimes of mean length 700 with feature persistence
   0.999: 9.6% at a nominal 5%).
4. **New attacks break admitted cells of the STAT-02 candidate.** On reporting seeds, 110 records
   in 29 of 76 null cells have status `breaks_admitted`; 75 survive a Bonferroni correction over
   the 594 decided null records. Three validated cells are involved: `exogenous|h7|bars2000|tau16`,
   `exogenous|h7|bars3500|tau16` and `exogenous|h28|bars3500|tau32`. Three mechanisms, each stated
   before the run (one sentence of the third is corrected in section 5.2):
   - *release schedule* (the weight memory is under-estimated for a rule that acts for a few bars
     after a scheduled release whose sign follows a slow state): families of six such rules
     reject in 9.0–23.4% of null worlds at a nominal 5% and are promoted in 17.2–34.1% at the
     policy's 10%; single tests reject two-sided in 8.6–12.5%;
   - *small trend in a fast feature*: 8.5–11.2% two-sided, families 8.5–11.5% at 5%;
   - *a function of the price path known six bars late* (classed exogenous; admission then
     depends on the same path as the statistic): the favourable tail of a dip rule is 8.5–17.5%
     among admitted trials, against 6.6–8.8% over all eligible trials.
5. **Eligibility is not admission at most call sites.** `lab.stat02_engine.family_evaluation`,
   `lab.stat02.family_test`, `lab.stat02.procedure` and `lab.stat02.single` take no matrix: their
   `admitted` and `promoted` are runtime eligibility. Only `single_test` consults the matrix, and
   it trusts any file it is given.
6. **Lost power.** For a planted effect on a feature with AR(1) coefficient 0.9 or more the
   candidate admits 0–5% of the trials: admitted power is 0–2.9% where B1 has 17–74%. The
   eligible path keeps 72–98% of B1's power; the loss is the size of the validated domain.
7. **Most attacks found nothing** (section 5.4): responses later than five
   bars through a linear loading, non-linear responses, the eligibility mask, composites, plain
   fast rules at every tried coordinate of the validated cells, asymmetric and heavy-tailed
   returns, volatility breaks, missing bars, late starts, short samples, rare signals, and mixed
   or mostly refused families of plain members.

## 2. What was run

| Run | Command | Seeds (namespace 126) | Runtime, two workers |
|---|---|---|---|
| Positive control | `python validation/val01b/run.py --cross-check --system b1 --out validation/val01b/crosscheck_b1.json` | 50 000 000–50 491 999 | 2 713 s after one restart (handoff, section 7) |
| Cross-check | `python validation/val01b/run.py --cross-check --system all --out validation/val01b/crosscheck.json` | the same worlds | 6 055 s (B1 chunks reused) |
| Tuning, two rounds | `python validation/val01b/run.py --attacks --tune …` | 1 000 000–5 980 599 | 3 590 s and 1 573 s |
| Attacks | `python validation/val01b/run.py --attacks --out validation/val01b/result.json` | 60 000 000–61 502 399; 70 000 000–70 101 999 | 5 787 s |

Systems (`adapters.py`): `b1`, the frozen reference `lab.markets.b1_reference`, which has no
admission, so every trial it judges counts as admitted (it is the positive control, not an input
of G1); `i1`, `lab.engine` with `lab.inference` at BASE, which has runtime eligibility and no
matrix of validated cells; `stat02`, `lab.stat02_engine` with the declared matrix
`docs/lab/results/stat02/admissibility.json` (sha256 `b2faaeea0374…`, eight validated cells, all
`exogenous`). Each record carries three nested tiers of counts: `computed` (a statistic exists),
`eligible` (the system's runtime check allows it) and `admitted` (validated admission). Only the
admitted tier decides a status.

## 3. Part A: cross-check of VAL-01's failure worlds and BENCH-01's cells

All 237 failure records were run, in their 40 cells; no representative subset was used and no
record is left unrun. Ten BENCH-01 cells (trap, control, boundary) add 96 records.

{{A1}}

{{A2}}

### 3.1 Positive control (acceptance a)

{{A3}}

The four records are the smallest effects VAL-01 reported (8.6–9.0%, lower bounds of 7.7–8.0%);
their fresh rates are lower by 0.4 to 1.5 standard errors and their intervals now straddle 7.5%.
That is the regression to the mean expected of records selected for having cleared a threshold,
and none of the four is clear of the bound. On B1 the 13 `not_applicable` records (post-hoc
family, plugins, pipeline) were re-measured with VAL-01's own functions pointed at the reference;
all 13 fail again.

{{A4}}

A trap cell of mode `single` holds four price rules at three horizons with three tails each (36
records), of which a part fails: a rule that is skewed to one side fails in that tail only. The
level-family traps fail at both levels; their `promoted_e2` record is inconclusive at 2 500 rows
(the flags of `Engine.decide` hold part of the candidates, as VAL-01 found) and fails at 4 000.

### 3.2 Why the candidates refuse

For `stat02` the reasons are the candidate's own (`reasons` of `single_test`, `reason` of
`family_evaluation`); for `i1` they are the `admission` reasons of the engine. "none given" in the
I1 rows counts trials that passed I1's runtime check: they are refused only because no validated
admission exists for I1.

{{A5:stat02}}

{{A5:i1}}

### 3.3 Eligible paths (information; decides no status)

{{A6:i1}}

{{A6:stat02}}

In VAL-01's worlds the STAT-02 candidate's own runtime checks refuse almost everything, so its
eligible tier is small where VAL-01's failures were large: the level family of probe B is
runtime-admitted in 16 of 2 200 worlds at regime length 700 and persistence 0.999.

{{A7:stat02}}

### 3.4 Open for other tasks (`not_applicable`)

| VAL-01 class | Records | Why it is outside the inference layer |
|---|---|---|
| `post_hoc_family` | 3 | The family is declared after looking; no test of a declared family can see it. Open for the ledger and family-guard tasks. Part B repeats it against the candidate (section 5.4): 97.6% |
| `plugins` | 6 | Selection on the full sample inside a fitted signal passes the engine's truncation test. Both candidates refuse `plugin` and `linear_wf` signals outright, which closes the statistical side; the truncation test itself is open |
| `pipeline` | 4 | Exploration and reserve end to end. Its statistical parts are the family and reserve records above; the orchestration is open for the engine and governance tasks |

## 4. Part B: attack matrix

82 cells fixed in `PROTOCOL_ATTACKS.md` before the run: 76 null cells and 6 cells with a planted
effect. A null cell reads only columns that are null in its world by construction
(`test_reporting_cells_are_the_ones_of_the_protocol`). One row per attack class:

{{B1}}

The post-hoc cell has record class `post_hoc_family` and is `not_applicable` by the committed
rule; class 9 is not a null and is reported in section 6.

## 5. Findings of part B

### 5.1 Failures by cell

{{B2a}}

Every one of the 110 records, with its Bonferroni bound, the same events over all usable
simulations, the eligible tier, B1 on the same worlds and the validated cells it was admitted in,
is in `TABLES.md` (B2) and, in VAL-01's format with mechanism, plausibility and a one-command
reproduction, in `failure_worlds.json`. Bonferroni family: the 594 `stat02` records of null cells
with at least 2 000 admitted simulations. 75 of the 110 survive (25 of 50 single-test records,
50 of 60 family records).

### 5.2 Mechanisms

**(a) Release schedule: the weight memory is under-estimated (class 4; critical).** The column is
far below zero except on one release day per period (7, 14, 30 or 91 bars), where it is
`a × slow state + unit noise`; the rule is on for `h` bars after a release with a positive value.
Its tranche weights never overlap themselves `h` bars later, so their sample autocorrelation
turns non-positive near lag `h`; `lab.inference.memory` sums autocorrelations up to the first
non-positive one and returns about `h` bars
(`test_finding_a_release_schedule_hides_a_slow_state_from_the_memory_estimate`: below 4 bars for
`h = 3`, against more than 64 bars for the same slow state without a schedule, which is refused).
The trial lands in `exogenous|h7|…|tau16` (or `h28|bars3500|tau32` for the quarterly schedule) with
40 batches of about 60 or 140 bars. Whether the release-day value is positive follows the slow state for
hundreds of bars; with drift regimes or one drift shift on the same time scale the batch means
are not exchangeable under sign changes. This is VAL-01's `slow_regimes` and `trends` mechanism
re-entering an admitted cell through the memory estimate. `lab.stat02.guard_memory` describes
exactly this case ("a fast flicker inside a slow envelope") and is not used: `design_memory` is
called with `guard=False` on every path of `lab.stat02_engine`.

Dose and controls, all on reporting seeds: with slow amplitude 0 (schedule only) all 36 records
of the four control cells hold; with amplitude 1.0 two of 33 records fail (8.6%, neither survives
Bonferroni) and the rest hold or are inconclusive; with amplitude 2.5 every schedule cell has
failing records. The effect grows with the sample (5 500 against 2 500 bars) and with the length
of the regimes (1 400 against 700), and is present under a single drift shift. A column that is
merely off two days in seven, with a slow level, gives the same result for the family of six
rules at horizon 3 (12.1% at 5%). B1 fails on the same worlds as well (its rates are in the
table). Plausibility for Bitcoin: high for the kind of feature (weekly and monthly releases, expiries,
weekend-quiet columns, acted on for a few days), moderate for the size; drift regimes of ±0.3% a
day are PLAN-01's stress assumption, not a measured property.

**(b) A small trend in a fast feature (class 5; critical where it survives).** A white-noise
feature plus a linear trend of 0.2 standard deviations (root mean square). The noise dominates the
short-lag autocorrelation of the weights, the memory is estimated at about `h`, and the trial is
admitted in `exogenous|h7|bars3500|tau16`; the trend part of the weights has one sign for half the
sample and meets the drift regime or shift. At 5 500 bars 70% of the horizon-7 trials are admitted
and the two-sided rate among admitted trials is 8.5–11.2%; at 2 500 bars only the family record
fails (8.5%, not surviving); with a trend of 0.1 nothing fails (8 records hold, 1 is
inconclusive). Plausibility: high; a trend of this size is
small for any adoption, supply or derivatives series.

**(c) A function of the price path known six bars late (classes 1 and 3; critical).**
`lab.stat02.classify` tests the changes of an input against the returns of the same and the five
previous bars. A 2- or 5-bar price change, or a price-above-its-mean indicator, that reaches the
rule six bars late is therefore classed `exogenous`
(`test_finding_a_response_six_bars_late_is_classified_exogenous`) and looked up in an exogenous
cell, where one-sided use is validated. Returns are unpredictable in these worlds (N1), so the
rule is null. Two effects add up. First, the statistic keeps the skew of a return-driven rule
under asymmetric returns: over all eligible trials the favourable tail of the dip rule is
6.6–8.8% in the failing records, in a cell whose one-sided use is validated only because the
class is wrong. Second, admission selects on the path. It requires an estimated weight memory of
at most 16 bars; paths in which a fall was followed by further falls give clustered signals, a
longer memory and no admission, so the admitted trials are selected on the outcome (why the
selection has this direction is an interpretation; the difference between the tiers is measured). Among
admitted trials the favourable tail of the dip rule is 8.5–17.5% and the unfavourable tail of the
regime rule 10.0–14.3%. The second effect works alone under symmetric returns: the regime rule
rejects in 5.3% of all eligible trials and in 10.8% of the admitted ones (the dip rule: 5.3% and
7.1%, inconclusive). The rate of an admitted false rejection over all trials is 4.0–6.5% in the
failing records, so the excess is a property of what admission lets through, and a claim that an
admitted trial has a 5% one-sided error is false for such a rule. The 818 admitted trials of the
horizon-7 rule under a 2-bar window reject in 23.8% and stay `inconclusive` by the 2 000 rule.
*Correction of the note written before the run.* The mechanism note for this group, frozen in
`attacks.py` and printed in `failure_worlds.json`, ends "the eligible tier holds its level; the
admitted tier does not". The first half is not supported: tuning had shown the two-sided rate of
the eligible tier at its level, and the favourable tail is above it on reporting seeds (first
effect above; one eligible-tier record, 9.4% of 10 000, fails the bound on its own). The note is
left as frozen and corrected here. A plain AR(1) loading on the return 6 or 12
bars earlier, with a level rule, holds in all 36 records: lateness alone is not enough; the rule
has to select on the path. Plausibility: moderate to high; delayed realised-return, drawdown and
momentum columns are ordinary, and so is a spec that lags its own input by a week.

**(d) Families (class 6).** The family test inherits (a): six weekend-quiet rules with a slow
level among thirty members, the other twenty-four refused at run time, are promoted in 18.3% of
null worlds at the policy's 10% (11.5% at 5%); the same family without the slow level holds, and
so does a family of ten members of three classes. Refusing most of a family does not protect the
rest.

### 5.3 The admission lookup (class 8)

{{B6}}

The call sites are the major finding. `single_test` is the only function that looks a trial up;
`family_evaluation` returns `admitted` rows from runtime eligibility, and the tournament interface
(`lab.stat02.procedure`, `lab.stat02.single`, used by `lab.stat02:pipeline` and its variants)
promotes on eligibility alone. A caller that follows the docstring of `family_evaluation` ("the
per-member record the engine writes: … admission …") records members of cells that are failed,
incomplete or unmapped as admitted. Part A's harness had to add the lookup itself. How the engine
would call these functions is in the unapplied `core.patch`, which was not read; the statement is
about `lab.stat02_engine` and `lab.stat02` as they are at BASE. That the eligible path is not safe
on its own is measured, not only argued:

{{B8}}

The remaining lookup findings are minor on their own and matter for STAT-04: a file is trusted
without any check of method, code hash or format; a withdrawn cell is served from the cache for
the life of the process; a JSON file whose top level is not an object raises `TypeError` instead
of admitting nothing; an explicit `matrix=None` means the default file.

A structural observation on rounding (attack class 4): `exogenous|h28|bars2000|tau32` is
`incomplete` while the cells at 1 000 and 3 500 bars are validated, so the same rule is admitted
with 1 990 bars and refused with 2 000 to 3 499. No trial was found that is admitted by rounding
and fails for that reason: for plain fast rules at 520, 1 010, 1 990, 2 500 and 3 520 bars and
horizons 3, 7, 20 and 28, 39 records hold, 15 are inconclusive for too few admitted simulations
and 6 are refused (horizons 20 and 28 at 2 500 bars).

### 5.4 Attacks that found nothing

| Attack | Result |
|---|---|
| AR(1) loading on the return 6 or 12 bars earlier, symmetric and jump+GJR returns | classed exogenous and admitted; 36 of 36 records hold |
| Magnitude, sign and crash-indicator loadings, trailing realised volatility (lags 0 and 1) | sign and crash loadings are classed responsive and refused; under symmetric returns the magnitude loading is classed exogenous, admitted and holds (5.3% at worst); realised volatility is mostly refused, and under jump+GJR returns its eligible tier fails (9.1%) |
| Column missing after large moves (eligibility mask) | admitted; 12 of 12 hold |
| Exogenous rule conditioned on a late price regime | admitted; holds |
| Product of an exogenous series and a price ratio | 12 of 18 records below 2 000 admitted simulations (inconclusive); 6 hold |
| Plain fast rules at bars 520–3 520, horizons 3–28 | hold or inconclusive |
| Jumps, GJR, t(2.5), volatility break, volatility regimes, long-memory volatility | 72 of 72 records hold |
| t(1.5) | every trial refused or unusable: the price series degenerates, so this cell tests nothing |
| Ten members of three classes at 700 bars; six admitted among thirty without a slow level | hold |
| 5 and 50 missing prices; features starting at 50% or 75% of the sample | 30 of 30 records hold. The weekend-quiet column with 50 missing prices is inconclusive (7.8% two-sided at worst) |
| 300, 520, 700 rows | refused at 300; hold where admitted |
| Rare on- and off-states | 24 of 24 hold |
| Family declared after looking, top 1, 3, 5 of sixty admitted trials | promoted in 97.6%, 75.7% and 60.4% of null worlds; `not_applicable` by rule: outside the inference layer |

## 6. Lost power (reported apart; not a failure by the rule)

Planted linear effect of a feature on the return two bars later, 2 500 bars, one-sided 5% in the
planted direction, over all usable simulations.

{{B5}}

For a fast feature (AR(1) 0.3) nothing is lost. At 0.9 and above the weights remember more than
the validated cells allow: 4.7–5.0% of the horizon-7 trials are admitted and none at horizons 28
and 90. The statistic itself is not the main cause: the eligible path has 91–98% of B1's power at
coefficient 0.9 and 72–83% at 0.98. An effect of the lab's own default size (0.06) on a feature
with a half-life of a week, which B1 finds in 74% of the worlds, is found by the admitted
candidate in 2.9%.

## 7. Findings by severity

Severity as defined in the assignment.

| # | Severity | Finding | Evidence |
|---|---|---|---|
| 1 | critical | Validated cells `exogenous\|h7\|bars2000\|tau16`, `exogenous\|h7\|bars3500\|tau16` and `exogenous\|h28\|bars3500\|tau32` are broken by release-schedule and weekend-quiet rules: the weight memory is estimated at the holding horizon and a slow state goes unseen | section 5.2 (a); 75 records, 51 survive Bonferroni |
| 2 | critical | The same h7 cells are broken by a fast feature with a small trend | section 5.2 (b); 19 records, 9 survive |
| 3 | critical | A function of the price path known six bars late is classed exogenous; among admitted trials its one-sided error is up to 3.5 × nominal, created by admission that depends on the path | section 5.2 (c); 13 records, 12 survive |
| 4 | critical (follows from 1) | A mostly refused family is promoted at 18.3% through its six admitted members | section 5.2 (d); 3 records, 3 survive |
| 5 | major | `family_evaluation`, `family_test`, `procedure` and `single` use runtime eligibility as admission; eligible but not validated paths are mis-sized (9.1% one-sided for a responsive rule; 19.4% at a nominal 10% for a trend family) | section 5.3 |
| 6 | minor | The matrix file is trusted without identity: an altered cell, another method's file or a stale file admits | section 5.3 |
| 7 | minor | `load_matrix` caches by path and raises `TypeError` on a JSON file that is not an object | section 5.3; handoff section 8 |
| 8 | minor | Rounding is not monotone in the bars (`h28\|tau32`: validated at 1 000 and 3 500, incomplete at 2 000); no failure found through it | section 5.3 |
| 9 | minor | `lab.stat02_engine` has no `METHOD_ID`, exports no `classify` and returns no `coords`, which ICD-H (COMMON.md section 5) describes as its call shape | `adapters.py`; handoff section 8 |
| – | reported apart | Lost power: admitted power 0–2.9% against 18–74% for B1 at feature persistence 0.9 and above | section 6 |
| – | information | I1's runtime-eligible family path fails once in VAL-01's worlds (9.6% at 5%) | section 3.3 |

## 8. What was not tried, and limits

- **Cells that are not validated cannot be broken.** Every responsive and price-path cell of the
  declared matrix is failed or incomplete, so those classes were attacked only through
  misclassification into `exogenous`. A later matrix that validates such cells needs its own attacks.
- The release schedule was run at 2 500 and 5 500 bars (cells `bars2000` and `bars3500`); the
  validated cells at 500 and 1 000 bars and `h90|bars3500|tau64` were not attacked with it. Plain
  rules were run at 520 and 1 010 bars only.
- Drift regimes of ±0.3% a day and a shift of ±0.2% a day are assumptions taken from PLAN-01 and
  VAL-01. Smaller drifts were not scanned, so the reports give no threshold below which the
  schedule and trend mechanisms stop mattering.
- The slow amplitude was reported at 0, 1.0 and 2.5 only; at 1.0 the result is mostly below the
  bound. The dose between 1.0 and 2.5 was not mapped.
- Part B ran `stat02` and `b1`. The I1 engine was not attacked; it shares
  `lab.inference.memory`, so finding 1 is a question for it as well, and
  `run.py --attacks --system <module>` runs the same cells against any ICD-H module.
- The reserve check of the candidate was measured only for VAL-01's `P.reserve` cell (refused).
  `lab.stat02_engine.flip_rows` was not attacked, and the engine patch was not read, so no claim
  is made about which verdicts the engine would reach.
- Conditions, masks and composites were tried in one configuration each; `linear_wf`, `plugin`,
  `forward_min_return` and controls are refused by the candidate and were not attacked further.
- No independent reimplementation of `lab.stat02` was written (VAL-01 did that for B1); the
  attacks measure the candidate's own code.
- Windows and CI were not used; every run is on Linux, Python 3.12.3, two workers.
- The four B1 records that did not fail again were not re-run with more simulations: the protocol
  forbids re-running a cell.

## 9. Reproduction

    python -m unittest validation.val01b.test_val01b
    python validation/val01b/run.py --cross-check --system all --out validation/val01b/crosscheck.json
    python validation/val01b/run.py --attacks --out validation/val01b/result.json
    python validation/val01b/decide.py validation/val01b/crosscheck.json
    python validation/val01b/decide.py validation/val01b/result.json
    python validation/val01b/summarize.py all > validation/val01b/TABLES.md
    python validation/val01b/summarize.py review

One failure: the `reproduce` field of its record in `failure_worlds.json`, for example
`python validation/val01b/run.py --attacks --system stat02 --cells r.c4.sched.biweekly.rows5500.a2.5.reg1400`.
A later candidate: `python validation/val01b/run.py --cross-check --system <dotted module> --matrix <file> --out <file>`.
