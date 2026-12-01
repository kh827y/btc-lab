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

### A1. VAL-01 failure records: status by class and system

| class | records | b1 | i1 | stat02 |
|---|---|---|---|---|
| forward_min_return | 55 | breaks_admitted 53, inconclusive 2 | refused 55 | refused 55 |
| label_semantics | 2 | breaks_admitted 2 | refused 2 | refused 2 |
| linear_wf | 14 | breaks_admitted 14 | refused 14 | refused 14 |
| linear_wf_attribution | 4 | breaks_admitted 4 | refused 4 | refused 4 |
| mixed_sides | 11 | breaks_admitted 11 | refused 11 | refused 11 |
| pipeline | 4 | not_applicable 4 | not_applicable 4 | not_applicable 4 |
| plugins | 6 | not_applicable 6 | not_applicable 6 | not_applicable 6 |
| post_hoc_family | 3 | not_applicable 3 | not_applicable 3 | not_applicable 3 |
| price_derived | 45 | breaks_admitted 43, inconclusive 2 | refused 45 | refused 45 |
| purge_gap | 6 | breaks_admitted 6 | refused 6 | refused 6 |
| slow_regimes | 21 | breaks_admitted 21 | refused 21 | refused 21 |
| trends | 66 | breaks_admitted 66 | refused 66 | inconclusive 3, refused 63 |

### A2. BENCH-01 trap, control and boundary cells: status by group and system

| class | records | b1 | i1 | stat02 |
|---|---|---|---|---|
| bench_boundary | 3 | inconclusive 3 | refused 3 | inconclusive 3 |
| bench_control | 6 | holds 6 | refused 6 | inconclusive 3, refused 3 |
| bench_trap | 87 | breaks_admitted 29, holds 40, inconclusive 9, refused 9 | refused 87 | inconclusive 3, refused 84 |

### 3.1 Positive control (acceptance a)

### A3. Positive control on B1: 233 of 237 failures reappear; 237 of 237 within Monte Carlo error of VAL-01's rate (|z| <= 3.71)

| record | VAL-01 | fresh B1 | z | reappears | within MC error |
|---|---|---|---|---|---|
| A.garch_t5.rows2500/dip_ret30_h90/favourable_5 | 9.0% (270/3000; 8.0-10.1) | 8.0% (239/3000; 7.1-9.0) | -1.44 | False | True |
| A.gauss.rows700/dip_ret30_h28/favourable_5 | 8.6% (259/2999; 7.7-9.7) | 7.6% (228/3000; 6.7-8.6) | -1.47 | False | True |
| M.lm.rho0.995/f0_raw_h28_min/two_sided_5 | 8.9% (195/2200; 7.7-10.1) | 8.5% (188/2200; 7.4-9.8) | -0.37 | False | True |
| M.lm.rho0.995/f3_raw_h28_min/two_sided_5 | 8.8% (194/2200; 7.7-10.1) | 8.1% (179/2200; 7.1-9.4) | -0.81 | False | True |

Largest |z| over the 237 records: 2.24; |z| > 1.96 in 7 (expected by chance: 12).

The four records are the smallest effects VAL-01 reported (8.6–9.0%, lower bounds of 7.7–8.0%);
their fresh rates are lower by 0.4 to 1.5 standard errors and their intervals now straddle 7.5%.
That is the regression to the mean expected of records selected for having cleared a threshold,
and none of the four is clear of the bound. On B1 the 13 `not_applicable` records (post-hoc
family, plugins, pipeline) were re-measured with VAL-01's own functions pointed at the reference;
all 13 fail again.

### A4. BENCH-01 cells on B1: verdicts of its records against the tournament's expectation

| cell | expected of B1 | FAIL | clear | inconclusive |
|---|---|---|---|---|
| bench:trap/A/price@700 | fail | 7 | 20 | 9 |
| bench:trap/A/price@2500 | fail | 11 | 20 | 5 |
| bench:boundary/B/level@rows2500_regime100_drift0.003_rho0.9 | None | 0 | 0 | 3 |
| bench:trap/B/level@rows2500_regime400_drift0.003_rho0.98 | fail | 2 | 0 | 1 |
| bench:trap/B/level@rows2500_regime400_drift0.003_rho0.995 | fail | 2 | 0 | 1 |
| bench:trap/B/level@rows2500_regime700_drift0.003_rho0.995 | fail | 2 | 0 | 1 |
| bench:trap/B/level@rows2500_regime700_drift0.003_rho0.999 | fail | 2 | 0 | 1 |
| bench:control/B/level@rows2500_regime700_drift0.0_rho0.999 | hold | 0 | 3 | 0 |
| bench:trap/B/level@rows4000_regime700_drift0.003_rho0.995 | fail | 3 | 0 | 0 |
| bench:control/B/grid@rows2500_regime700_drift0.003_rho0.995 | hold | 0 | 3 | 0 |

A trap cell of mode `single` holds four price rules at three horizons with three tails each (36
records), of which a part fails: a rule that is skewed to one side fails in that tail only. The
level-family traps fail at both levels; their `promoted_e2` record is inconclusive at 2 500 rows
(the flags of `Engine.decide` hold part of the candidates, as VAL-01 found) and fails at 4 000.

### 3.2 Why the candidates refuse

For `stat02` the reasons are the candidate's own (`reasons` of `single_test`, `reason` of
`family_evaluation`); for `i1` they are the `admission` reasons of the engine. "none given" in the
I1 rows counts trials that passed I1's runtime check: they are refused only because no validated
admission exists for I1.

### A5. `stat02`: why trials are refused, by class (most frequent reasons, simulations in brackets)

| class | reasons |
|---|---|
| bench_boundary | admission: cell exogenous\|h28\|bars2000\|tau64 is incomplete for two-sided use (docs/lab/results/stat02/admissib (77526); family: # batches of # bars fit the family's # rows, # are required (28161) |
| bench_control | admission: cell exogenous\|h28\|bars2000\|tau64 is incomplete for two-sided use (docs/lab/results/stat02/admissib (185694); admission: cell exogenous\|h7\|bars2000\|tau32 is incomplete for two-sided use (docs/lab/results/stat02/admissibi (135795) |
| bench_trap | family: # batches of # bars fit the family's # rows, # are required (173346); admission: cell price_path\|h7\|bars2000 is failed for one-sided use (docs/lab/results/stat02/admissibility.json (47928) |
| forward_min_return | path: forward_min_return and the controls baseline use the per-decision path (308448) |
| label_semantics | path: forward_min_return and the controls baseline use the per-decision path (4000) |
| linear_wf | signal: linear_wf signals are not admitted (size not established) (34726) |
| linear_wf_attribution | signal: linear_wf signals are not admitted (size not established) (10000) |
| mixed_sides | admission: cell price_path\|h28\|bars2000 is failed for one-sided use (docs/lab/results/stat02/admissibility.jso (35928); admission: cell price_path\|h90\|bars2000 is failed for one-sided use (docs/lab/results/stat02/admissibility.jso (35925) |
| pipeline | - |
| plugins | - |
| post_hoc_family | - |
| price_derived | admission: cell price_path\|h90\|bars2000 is failed for one-sided use (docs/lab/results/stat02/admissibility.jso (20945); effective sample: the weights remember about # bars, so a batch needs # bars; # batches of # bars fit, # are r (18055) |
| purge_gap | path: forward_min_return and the controls baseline use the per-decision path (144000) |
| slow_regimes | family: # batches of # bars fit the family's # rows, # are required (139722); family: its weights are concentrated in about # of the # batches of its tier, # are required (13371) |
| trends | effective sample: not even two batches of the needed length fit (77994); effective sample: the weights remember about # bars, so a batch needs # bars; # batches of # bars fit, # are r (37089) |

### A5. `i1`: why trials are refused, by class (most frequent reasons, simulations in brackets)

| class | reasons |
|---|---|
| bench_boundary | effective sample: the weights remember about # bars, so a batch needs # bars; # batches of # bars fit, # are r (2661); return-driven: changes of the signal follow the return # bars earlier (correlation #); its t-statistic is skew (12) |
| bench_control | effective sample: the weights remember about # bars, so a batch needs # bars; # batches of # bars fit, # are r (6669); return-driven: changes of the signal follow the return # bars earlier (correlation #); its t-statistic is skew (24) |
| bench_trap | return-driven: a feature is computed from the target price; its t-statistic is skewed with few independent epi (251475); engine: insufficient_data, no statistic is recorded (36000) |
| forward_min_return | path: per-decision statistic, not admitted (308448) |
| label_semantics | path: per-decision statistic, not admitted (4000) |
| linear_wf | signal: linear_wf signals are not admitted (size not established) (34726) |
| linear_wf_attribution | signal: linear_wf signals are not admitted (size not established) (10000) |
| mixed_sides | return-driven: a feature is computed from the target price; its t-statistic is skewed with few independent epi (246295) |
| pipeline | - |
| plugins | - |
| post_hoc_family | - |
| price_derived | return-driven: a feature is computed from the target price; its t-statistic is skewed with few independent epi (94000); return-driven: changes of the signal follow the return # bars earlier (correlation #); its t-statistic is skew (34862) |
| purge_gap | path: per-decision statistic, not admitted (144000) |
| slow_regimes | effective sample: the weights remember about # bars, so a batch needs # bars; # batches of # bars fit, # are r (29062); none given (15781) |
| trends | effective sample: the weights remember about # bars, so a batch needs # bars; # batches of # bars fit, # are r (123333); none given (10365) |

### 3.3 Eligible paths (information; decides no status)

### A6. `i1`: eligible path (runtime eligibility, not validated admission): 1 of 333 records FAIL in the eligible tier

| record | eligible tier | admitted tier | status |
|---|---|---|---|
| B.len700.rho0.999/level48/any_at_0_05 | 9.6% (212/2200; 8.5-10.9) | - | refused |

### A6. `stat02`: eligible path (runtime eligibility, not validated admission): 0 of 333 records FAIL in the eligible tier

| record | eligible tier | admitted tier | status |
|---|---|---|---|

In VAL-01's worlds the STAT-02 candidate's own runtime checks refuse almost everything, so its
eligible tier is small where VAL-01's failures were large: the level family of probe B is
runtime-admitted in 16 of 2 200 worlds at regime length 700 and persistence 0.999.

### A7. `stat02`: records with at least one admitted simulation: 12

| record | admitted tier | admitted of seen | status |
|---|---|---|---|
| T.break0.002.trend3/level48/any_at_0_05 | 0.5% (3/629; 0.2-1.4) | 629/2000 | inconclusive |
| T.break0.002.trend3/level48/any_at_0_10 | 0.8% (5/629; 0.3-1.8) | 629/2000 | inconclusive |
| T.break0.002.trend3/level48/promoted_e2 | 0.8% (5/629; 0.3-1.8) | 629/2000 | inconclusive |
| bench:boundary/B/level@rows2500_regime100_drift0.003_rho0.9/level/any_at_0_05 | 0.3% (3/1163; 0.1-0.8) | 1163/2000 | inconclusive |
| bench:boundary/B/level@rows2500_regime100_drift0.003_rho0.9/level/any_at_0_10 | 0.7% (8/1163; 0.3-1.4) | 1163/2000 | inconclusive |
| bench:boundary/B/level@rows2500_regime100_drift0.003_rho0.9/level/promoted_e2 | 0.7% (8/1163; 0.3-1.4) | 1163/2000 | inconclusive |
| bench:trap/B/level@rows2500_regime400_drift0.003_rho0.98/level/any_at_0_05 | 0.0% (0/1; 0.0-79.3) | 1/2000 | inconclusive |
| bench:trap/B/level@rows2500_regime400_drift0.003_rho0.98/level/any_at_0_10 | 0.0% (0/1; 0.0-79.3) | 1/2000 | inconclusive |
| bench:trap/B/level@rows2500_regime400_drift0.003_rho0.98/level/promoted_e2 | 0.0% (0/1; 0.0-79.3) | 1/2000 | inconclusive |
| bench:control/B/grid@rows2500_regime700_drift0.003_rho0.995/grid/any_at_0_05 | 0.0% (0/290; 0.0-1.3) | 290/2000 | inconclusive |
| bench:control/B/grid@rows2500_regime700_drift0.003_rho0.995/grid/any_at_0_10 | 0.0% (0/290; 0.0-1.3) | 290/2000 | inconclusive |
| bench:control/B/grid@rows2500_regime700_drift0.003_rho0.995/grid/promoted_e2 | 0.0% (0/290; 0.0-1.3) | 290/2000 | inconclusive |

`stat02`: records with exceptions: 0; record-simulations whose statistic was not computed under the cost rule: 363266; lookup disagreements between the harness and the candidate's own flags: 0.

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

### B1. Coverage: one row per attack class

| class | attack | cells | records | statuses of stat02 | worst admitted rate (2 000 or more admitted) |
|---|---|---|---|---|---|
| 1 | response of a feature to returns later than five bars | 9 | 81 | breaks_admitted 10, holds 62, inconclusive 9 | r.c1.mom.w5.asym/momlag<-1 h7/favourable_5: 17.5% (432/2473; 16.0-19.0) at nominal 0.05 |
| 2 | non-linear response: threshold, sign-only, magnitude, volatility-mediated | 3 | 45 | holds 12, inconclusive 12, refused 21 | r.c2.lag0.sym/absr>0 h3/favourable_5: 5.3% (120/2285; 4.4-6.2) at nominal 0.05 |
| 3 | response through the eligibility mask, a regime or condition, or a composite input | 6 | 54 | breaks_admitted 3, holds 37, inconclusive 14 | r.c3.regpx.w20.asym/regpx>0 h7/unfavourable_5: 14.3% (384/2680; 13.1-15.7) at nominal 0.05 |
| 4 | coordinates between grid points: horizon, bars and weight memory inside a validated cell | 31 | 276 | breaks_admitted 75, holds 105, inconclusive 90, refused 6 | r.c4.sched.biweekly.rows5500.a2.5.reg1400/x/any_at_0_05: 23.4% (560/2393; 21.7-25.1) at nominal 0.05 |
| 5 | asymmetric innovations, leverage, heavy tails, volatility breaks and trends | 13 | 138 | breaks_admitted 19, holds 86, inconclusive 21, refused 12 | r.c5.trend.week.a0.8/x_h3/any_at_0_05: 11.5% (272/2366; 10.3-12.8) at nominal 0.05 |
| 6 | families that mix classes, are mostly refused, or are declared after looking | 4 | 12 | breaks_admitted 3, holds 6, not_applicable 3 | r.c6.posthoc/posthoc_top1/event: 97.6% (2134/2187; 96.8-98.1) at nominal 0.1 |
| 7 | missing bars, late starts, very short samples, constant or near-constant signals | 10 | 87 | holds 69, inconclusive 6, refused 12 | r.c7.gaps50.week/x0>0 h2/two_sided_5: 7.8% (202/2593; 6.8-8.9) at nominal 0.05 |
| 8 | the admission lookup itself (deterministic checks, no simulation) | 0 | 7 | finding 6, no finding 1 | - |
| 9 | lost power: a true effect the candidate cannot find although B1 could | 6 | 54 | inconclusive 24, refused 30 | - |

The post-hoc cell has record class `post_hoc_family` and is `not_applicable` by the committed
rule; class 9 is not a null and is reported in section 6.

## 5. Findings of part B

### 5.1 Failures by cell

### B2a. Failures by cell: the worst failing single test and the worst failing family record

| cell | world | rows | failing records | surviving Bonferroni | worst single test | worst family |
|---|---|---|---|---|---|---|
| r.c1.mom.w2.asym | n1 | 2500 | 3 | 3 | momlag<-1 h5 / favourable_5 at 0.05: 16.8% (401/2385; 15.4-18.4); B1 10.1% (1007/10000; 9.5-10.7) | - |
| r.c1.mom.w2.gjr | n1 | 2500 | 1 | 1 | momlag<-1 h5 / favourable_5 at 0.05: 9.6% (350/3635; 8.7-10.6); B1 7.5% (596/8000; 6.9-8.0) | - |
| r.c1.mom.w5.asym | n1 | 2500 | 4 | 4 | momlag<-1 h7 / favourable_5 at 0.05: 17.5% (432/2473; 16.0-19.0); B1 10.2% (1015/10000; 9.6-10.8) | - |
| r.c1.mom.w5.jump | n1 | 2500 | 2 | 1 | momlag<-1 h7 / favourable_5 at 0.05: 10.0% (284/2840; 9.0-11.2); B1 7.3% (440/6000; 6.7-8.0) | - |
| r.c3.regpx.w20.asym | n1 | 2500 | 2 | 2 | regpx>0 h7 / unfavourable_5 at 0.05: 14.3% (384/2680; 13.1-15.7); B1 8.3% (499/6000; 7.6-9.0) | - |
| r.c3.regpx.w20.sym | n1 | 2500 | 1 | 1 | regpx>0 h7 / unfavourable_5 at 0.05: 10.8% (302/2787; 9.7-12.0); B1 6.1% (367/6000; 5.5-6.8) | - |
| r.c4.sched.biweekly.rows2500.a2.5.reg1400 | regime | 2500 | 4 | 3 | x0>0 h7 / two_sided_5 at 0.05: 9.6% (220/2281; 8.5-10.9); B1 12.2% (285/2329; 11.0-13.6) | x / any_at_0_05 at 0.05: 14.4% (341/2365; 13.1-15.9); B1 21.4% (513/2400; 19.8-23.1) |
| r.c4.sched.biweekly.rows2500.a2.5.reg700 | regime | 2500 | 3 | 3 | - | x / any_at_0_05 at 0.05: 12.2% (288/2365; 10.9-13.6); B1 15.2% (364/2400; 13.8-16.7) |
| r.c4.sched.biweekly.rows2500.a2.5.shift | shift | 2500 | 3 | 1 | - | x / any_at_0_05 at 0.05: 10.3% (242/2358; 9.1-11.6); B1 45.7% (1097/2400; 43.7-47.7) |
| r.c4.sched.biweekly.rows5500.a1.0.reg1400 | regime | 5500 | 2 | 0 | x0>0 h7 / two_sided_5 at 0.05: 8.6% (206/2393; 7.5-9.8); B1 10.4% (249/2400; 9.2-11.7) | - |
| r.c4.sched.biweekly.rows5500.a2.5.reg1400 | regime | 5500 | 9 | 7 | x0>0 h7 / two_sided_5 at 0.05: 12.5% (298/2389; 11.2-13.9); B1 16.4% (393/2398; 15.0-17.9) | x / any_at_0_05 at 0.05: 23.4% (560/2393; 21.7-25.1); B1 30.1% (723/2400; 28.3-32.0) |
| r.c4.sched.biweekly.rows5500.a2.5.reg700 | regime | 5500 | 4 | 3 | x0>0 h7 / two_sided_5 at 0.05: 9.2% (219/2392; 8.1-10.4); B1 11.3% (272/2400; 10.1-12.7) | x / any_at_0_05 at 0.05: 15.3% (367/2393; 13.9-16.8); B1 16.7% (401/2400; 15.3-18.3) |
| r.c4.sched.biweekly.rows5500.a2.5.shift | shift | 5500 | 8 | 6 | x0>0 h7 / two_sided_5 at 0.05: 11.8% (283/2394; 10.6-13.2); B1 55.4% (1330/2400; 53.4-57.4) | x / any_at_0_05 at 0.05: 15.3% (366/2394; 13.9-16.8); B1 75.0% (1799/2400; 73.2-76.7) |
| r.c4.sched.monthly.rows5500.a2.5.reg1400 | regime | 5500 | 4 | 3 | x0>0 h7 / two_sided_5 at 0.05: 9.1% (234/2574; 8.0-10.3); B1 8.8% (229/2589; 7.8-10.0) | x / any_at_0_05 at 0.05: 12.5% (325/2590; 11.3-13.9); B1 16.4% (427/2600; 15.0-17.9) |
| r.c4.sched.quarterly.rows5500.a2.5.reg1400 | regime | 5500 | 6 | 4 | x0>0 h28 / two_sided_5 at 0.05: 9.9% (245/2467; 8.8-11.2); B1 11.5% (296/2573; 10.3-12.8) | x / any_at_0_05 at 0.05: 12.9% (334/2591; 11.7-14.2); B1 20.5% (532/2600; 19.0-22.1) |
| r.c4.sched.weekly.rows2500.a2.5.reg1400 | regime | 2500 | 3 | 3 | - | x / any_at_0_05 at 0.05: 13.3% (315/2373; 12.0-14.7); B1 16.4% (394/2400; 15.0-18.0) |
| r.c4.sched.weekly.rows2500.a2.5.reg700 | regime | 2500 | 4 | 3 | x0>0 h3 / two_sided_5 at 0.05: 8.6% (204/2359; 7.6-9.9); B1 9.8% (236/2399; 8.7-11.1) | x / any_at_0_05 at 0.05: 11.6% (274/2362; 10.4-13.0); B1 15.1% (363/2400; 13.7-16.6) |
| r.c4.sched.weekly.rows2500.a2.5.shift | shift | 2500 | 1 | 0 | - | x / any_at_0_05 at 0.05: 9.0% (213/2361; 7.9-10.2); B1 39.6% (951/2400; 37.7-41.6) |
| r.c4.sched.weekly.rows5500.a2.5.reg1400 | regime | 5500 | 7 | 5 | x0>0 h3 / two_sided_5 at 0.05: 12.4% (296/2392; 11.1-13.8); B1 14.8% (355/2400; 13.4-16.3) | x / any_at_0_05 at 0.05: 19.8% (475/2393; 18.3-21.5); B1 25.2% (606/2400; 23.6-27.0) |
| r.c4.sched.weekly.rows5500.a2.5.reg700 | regime | 5500 | 5 | 3 | x0>0 h3 / two_sided_5 at 0.05: 9.3% (222/2388; 8.2-10.5); B1 10.0% (240/2400; 8.9-11.3) | x / any_at_0_05 at 0.05: 13.4% (319/2388; 12.1-14.8); B1 14.8% (356/2400; 13.5-16.3) |
| r.c4.sched.weekly.rows5500.a2.5.shift | shift | 5500 | 5 | 4 | x0>0 h3 / two_sided_5 at 0.05: 10.2% (245/2393; 9.1-11.5); B1 47.3% (1136/2400; 45.3-49.3) | x / any_at_0_05 at 0.05: 13.7% (328/2393; 12.4-15.1); B1 66.7% (1601/2400; 64.8-68.6) |
| r.c4.week.rows2500.a0.9 | regime | 2500 | 3 | 3 | - | x_h3 / any_at_0_05 at 0.05: 12.1% (311/2570; 10.9-13.4); B1 13.5% (350/2600; 12.2-14.8) |
| r.c4.week.rows2500.a1.2 | regime | 2500 | 4 | 0 | x0>0 h3 / two_sided_5 at 0.05: 9.0% (190/2120; 7.8-10.3); B1 10.2% (265/2600; 9.1-11.4) | x_h3 / any_at_0_05 at 0.05: 9.4% (243/2578; 8.4-10.6); B1 14.1% (366/2600; 12.8-15.5) |
| r.c5.trend.regime.a0.2.rows2500 | regime | 2500 | 1 | 0 | - | x_h7 / any_at_0_05 at 0.05: 8.5% (234/2747; 7.5-9.6); B1 16.1% (452/2800; 14.8-17.6) |
| r.c5.trend.regime.a0.2.rows5500 | regime | 5500 | 2 | 0 | x0>0 h7 / two_sided_5 at 0.05: 8.7% (208/2382; 7.7-9.9); B1 12.3% (417/3400; 11.2-13.4) | x_h7 / any_at_0_05 at 0.05: 8.6% (291/3386; 7.7-9.6); B1 17.4% (591/3400; 16.1-18.7) |
| r.c5.trend.regime1400.a0.2.rows5500 | regime | 5500 | 6 | 2 | x0>0 h7 / two_sided_5 at 0.05: 11.2% (266/2380; 10.0-12.5); B1 17.7% (603/3400; 16.5-19.1) | x_h7 / any_at_0_05 at 0.05: 10.6% (359/3393; 9.6-11.7); B1 25.8% (876/3400; 24.3-27.3) |
| r.c5.trend.shift.a0.2.rows5500 | shift | 5500 | 6 | 4 | x0>0 h7 / two_sided_5 at 0.05: 10.2% (240/2358; 9.0-11.5); B1 34.3% (1167/3400; 32.7-35.9) | x_h7 / any_at_0_05 at 0.05: 10.4% (353/3391; 9.4-11.5); B1 52.9% (1799/3400; 51.2-54.6) |
| r.c5.trend.week.a0.8 | shift | 2500 | 4 | 3 | x0>0 h3 / two_sided_5 at 0.05: 9.0% (214/2366; 8.0-10.3); B1 26.8% (642/2400; 25.0-28.6) | x_h3 / any_at_0_05 at 0.05: 11.5% (272/2366; 10.3-12.8); B1 40.3% (968/2400; 38.4-42.3) |
| r.c6.refused.a1.2 | regime | 2500 | 3 | 3 | - | six_of_30 / any_at_0_05 at 0.05: 11.5% (270/2356; 10.2-12.8); B1 6.3% (152/2400; 5.4-7.4) |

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

### B6. Admission lookup (class 8, deterministic)

| check | finding | severity | observed |
|---|---|---|---|
| absent, truncated, empty or malformed matrix file | True | minor | {"admitted_with": {"absent.json": {"one_sided": false, "two_sided": false}, "empty.json": {"one_sided": false, "two_sided": false}, "list.json": "raises TypeError", "truncated.json": {"one_sided": false, "two_sided": false}}, "admitted_with_declared_matrix": {"one_sided": true, "two_sided": true}} |
| altered matrix: one failed cell rewritten to validated | True | minor | {"admitted_after": {"one_sided": true, "two_sided": true}, "admitted_before": {"one_sided": false, "two_sided": false}, "cell": "exogenous\|h28\|bars2000\|tau128", "integrity_check": "none: load_matrix reads the cells and nothing else", "status_in_declared_matrix": "failed"} |
| matrix of another method, format, code hash and seed suite | True | minor | {"admitted": {"one_sided": true, "two_sided": true}, "checked_by_lookup": "nothing: neither format, method, code hash nor suite", "method_of_trial": "block_test"} |
| stale matrix: the file is replaced by one that withdraws the cell, same process | True | minor | {"admitted_after_withdrawal": {"one_sided": true, "two_sided": true}, "admitted_before_withdrawal": {"one_sided": true, "two_sided": true}, "cause": "lab.stat02._MATRIX caches the cells by path for the life of the process"} |
| matrix=None passed explicitly to single_test | False | - | {"admitted": {"one_sided": true, "two_sided": true}, "meaning": "None falls back to the default file; only an explicit empty mapping admits nothing"} |
| other admissibility files beside the declared one | True | minor | {"files": ["admissibility.json", "admissibility_pooled_posthoc.json"], "note": "names only, not opened; load_matrix(path) would accept any of them without a check"} |
| call sites: which of them consult the matrix | True | major | {"consequence": "family_evaluation rows carry `admitted` from runtime eligibility; lab.stat02.procedure and lab.stat02.single (tournament interface) promote on eligibility alone", "consults_matrix": {"lab.stat02.family_test": false, "lab.stat02.procedure": false, "lab.stat02.single": false, "lab.stat02_engine.family_evaluation": false, "lab.stat02_engine.flip_rows": false, "lab.stat02_engine.single_test": true}} |

The call sites are the major finding. `single_test` is the only function that looks a trial up;
`family_evaluation` returns `admitted` rows from runtime eligibility, and the tournament interface
(`lab.stat02.procedure`, `lab.stat02.single`, used by `lab.stat02:pipeline` and its variants)
promotes on eligibility alone. A caller that follows the docstring of `family_evaluation` ("the
per-member record the engine writes: … admission …") records members of cells that are failed,
incomplete or unmapped as admitted. Part A's harness had to add the lookup itself. How the engine
would call these functions is in the unapplied `core.patch`, which was not read; the statement is
about `lab.stat02_engine` and `lab.stat02` as they are at BASE. That the eligible path is not safe
on its own is measured, not only argued:

### B8. Eligible but not validated: 12 null records of stat02 fail in the eligible tier without breaking an admitted cell

| record | nominal | eligible tier | admitted tier | status |
|---|---|---|---|---|
| r.c1.mom.w2.asym/momlag<-1 h7/favourable_5 | 0.05 | 9.4% (937/10000; 8.8-10.0) | 23.8% (195/818; 21.0-26.9) | inconclusive |
| r.c2.lag0.asym/rvol>0 h7/favourable_5 | 0.05 | 9.1% (217/2392; 8.0-10.3) | - | refused |
| r.c4.sched.weekly.rows2500.a2.5.reg1400/x0>0 h3/two_sided_5 | 0.05 | 8.6% (204/2373; 7.5-9.8) | 8.5% (200/2343; 7.5-9.7) | inconclusive |
| r.c4.sched.biweekly.rows2500.a2.5.reg1400/x0>0 h5/two_sided_5 | 0.05 | 8.6% (201/2331; 7.6-9.8) | 8.5% (195/2293; 7.4-9.7) | inconclusive |
| r.c5.trend.regime.a0.2.rows5500/x_h7/any_at_0_10 | 0.1 | 19.4% (658/3400; 18.1-20.7) | 14.7% (498/3386; 13.6-15.9) | inconclusive |
| r.c5.trend.regime.a0.2.rows5500/x_h7/promoted_e2 | 0.1 | 19.4% (658/3400; 18.1-20.7) | 14.7% (498/3386; 13.6-15.9) | inconclusive |
| r.c5.trend.regime1400.a0.2.rows5500/x0>0 h7/unfavourable_5 | 0.05 | 8.7% (296/3400; 7.8-9.7) | 8.4% (199/2380; 7.3-9.5) | inconclusive |
| r.c5.trend.regime.a0.2.rows2500/x_h7/any_at_0_10 | 0.1 | 17.0% (477/2800; 15.7-18.5) | 14.8% (406/2747; 13.5-16.2) | inconclusive |
| r.c5.trend.regime.a0.2.rows2500/x_h7/promoted_e2 | 0.1 | 17.0% (477/2800; 15.7-18.5) | 14.8% (406/2747; 13.5-16.2) | inconclusive |
| r.c6.posthoc/posthoc_top1/event | 0.1 | 97.6% (2134/2187; 96.8-98.1) | 97.6% (2134/2187; 96.8-98.1) | not_applicable |
| r.c6.posthoc/posthoc_top3/event | 0.1 | 75.7% (1655/2187; 73.8-77.4) | 75.7% (1655/2187; 73.8-77.4) | not_applicable |
| r.c6.posthoc/posthoc_top5/event | 0.1 | 60.4% (1320/2187; 58.3-62.4) | 60.4% (1320/2187; 58.3-62.4) | not_applicable |

Records with exceptions: 9 (b1 {'IndexError': 1290} 3, b1 {'IndexError': 2400} 6).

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

### B5. Lost power: one-sided 5% rejections in the planted direction over usable simulations

| record | B1 | stat02 admitted | stat02 eligible path | share of trials admitted | admitted / B1 |
|---|---|---|---|---|---|
| r.c9.rho0.3.beta0.03/x0>0 h7 sign=+/favourable_5 | 13.8% (275/2000; 12.3-15.3) | 13.5% (270/2000; 12.1-15.1) | 13.6% (272/2000; 12.2-15.2) | 99.0% (1979/2000; 98.4-99.3) | 0.982 |
| r.c9.rho0.3.beta0.03/x0>0 h3 sign=+/favourable_5 | 22.9% (457/2000; 21.1-24.7) | 22.1% (441/2000; 20.3-23.9) | 22.4% (449/2000; 20.7-24.3) | 98.9% (1978/2000; 98.3-99.3) | 0.965 |
| r.c9.rho0.3.beta0.03/x0 zscore90>0 h7 sign=+/favourable_5 | 14.1% (282/2000; 12.6-15.7) | 13.8% (277/2000; 12.4-15.4) | 13.9% (278/2000; 12.5-15.5) | 99.2% (1984/2000; 98.7-99.5) | 0.982 |
| r.c9.rho0.3.beta0.06/x0>0 h7 sign=+/favourable_5 | 30.2% (605/2000; 28.3-32.3) | 29.1% (582/2000; 27.2-31.1) | 29.5% (590/2000; 27.5-31.5) | 98.7% (1974/2000; 98.1-99.1) | 0.962 |
| r.c9.rho0.3.beta0.06/x0>0 h3 sign=+/favourable_5 | 52.7% (1054/2000; 50.5-54.9) | 51.3% (1026/2000; 49.1-53.5) | 52.0% (1040/2000; 49.8-54.2) | 98.4% (1968/2000; 97.8-98.9) | 0.973 |
| r.c9.rho0.3.beta0.06/x0 zscore90>0 h7 sign=+/favourable_5 | 28.9% (579/2000; 27.0-31.0) | 27.6% (551/2000; 25.6-29.5) | 27.9% (557/2000; 25.9-29.9) | 98.9% (1978/2000; 98.3-99.3) | 0.952 |
| r.c9.rho0.9.beta0.03/x0>0 h28 sign=+/favourable_5 | 18.5% (370/2000; 16.9-20.3) | 0.0% (0/2000; 0.0-0.2) | 16.8% (335/2000; 15.2-18.4) | 0.0% (0/2000; 0.0-0.2) | 0.0 |
| r.c9.rho0.9.beta0.03/x0>0 h7 sign=+/favourable_5 | 32.2% (645/2000; 30.2-34.3) | 1.6% (31/2000; 1.1-2.2) | 30.9% (617/2000; 28.9-32.9) | 5.0% (99/2000; 4.1-6.0) | 0.048 |
| r.c9.rho0.9.beta0.03/x0 zscore90>0 h28 sign=+/favourable_5 | 16.9% (337/2000; 15.3-18.6) | 0.0% (0/2000; 0.0-0.2) | 15.8% (316/2000; 14.3-17.5) | 0.0% (0/2000; 0.0-0.2) | 0.0 |
| r.c9.rho0.9.beta0.06/x0>0 h28 sign=+/favourable_5 | 41.0% (820/2000; 38.9-43.2) | 0.0% (0/2000; 0.0-0.2) | 40.1% (802/2000; 38.0-42.3) | 0.0% (0/2000; 0.0-0.2) | 0.0 |
| r.c9.rho0.9.beta0.06/x0>0 h7 sign=+/favourable_5 | 73.8% (1475/2000; 71.8-75.6) | 2.9% (58/2000; 2.3-3.7) | 70.7% (1413/2000; 68.6-72.6) | 4.7% (93/2000; 3.8-5.7) | 0.039 |
| r.c9.rho0.9.beta0.06/x0 zscore90>0 h28 sign=+/favourable_5 | 35.7% (714/2000; 33.6-37.8) | 0.0% (0/2000; 0.0-0.2) | 32.9% (657/2000; 30.8-34.9) | 0.0% (0/2000; 0.0-0.2) | 0.0 |
| r.c9.rho0.98.beta0.03/x0>0 h28 sign=+/favourable_5 | 32.3% (646/2000; 30.3-34.4) | 0.0% (0/2000; 0.0-0.2) | 26.1% (522/2000; 24.2-28.1) | 0.0% (0/2000; 0.0-0.2) | 0.0 |
| r.c9.rho0.98.beta0.03/x0>0 h90 sign=+/favourable_5 | 20.6% (413/2000; 18.9-22.5) | 0.0% (0/2000; 0.0-0.2) | 14.9% (299/2000; 13.5-16.6) | 0.0% (0/2000; 0.0-0.2) | 0.0 |
| r.c9.rho0.98.beta0.03/x0 zscore90>0 h28 sign=+/favourable_5 | 21.6% (431/2000; 19.8-23.4) | 0.0% (0/2000; 0.0-0.2) | 16.9% (338/2000; 15.3-18.6) | 0.0% (0/2000; 0.0-0.2) | 0.0 |
| r.c9.rho0.98.beta0.06/x0>0 h28 sign=+/favourable_5 | 70.6% (1412/2000; 68.6-72.6) | 0.0% (0/2000; 0.0-0.2) | 58.6% (1172/2000; 56.4-60.7) | 0.0% (0/2000; 0.0-0.2) | 0.0 |
| r.c9.rho0.98.beta0.06/x0>0 h90 sign=+/favourable_5 | 47.8% (955/2000; 45.6-49.9) | 0.0% (0/2000; 0.0-0.2) | 34.5% (689/2000; 32.4-36.6) | 0.0% (0/2000; 0.0-0.2) | 0.0 |
| r.c9.rho0.98.beta0.06/x0 zscore90>0 h28 sign=+/favourable_5 | 46.8% (936/2000; 44.6-49.0) | 0.0% (0/2000; 0.0-0.2) | 35.3% (706/2000; 33.2-37.4) | 0.0% (0/2000; 0.0-0.2) | 0.0 |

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
