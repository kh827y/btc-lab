# STAT-03 — Inference method: directional tests for return-responsive rules, asymmetry-robust randomisation, families and power

Read `COMMON.md` in this directory first. Priority P0: this task is on the critical path of
gate G1 (foundational decision FD-1 of PLAN-01).

## Why this task exists

PLAN-01 requires an inference core whose error rates are measured before anything else may
produce evidence. STAT-01 delivered a corrected core that is valid in many cells and lost most
of its discovery power; STAT-02 diagnosed that loss and froze a candidate (`lab/stat02*.py`,
code of commit `b56df2a`) that restores the positive control and still fails the acceptance
criteria on its reporting seeds:

- criterion (b) holds in 8 of 130 matrix cells, all of class `exogenous`; 0 of 61 `responsive`
  and 0 of 9 `price_path` cells are validated for one-sided use;
- the largest absolute mean null t among complete measurements is 0.23 (exogenous and
  price path) and 0.58 (responsive), against a limit of 0.1;
- 4 of 40 null family cells exceed the bound (6.3–6.5% at a nominal 5%);
- power is at least 90% of B1 in 42 of 64 single-test cells and 7 of 16 family cells;
- the positive control (89.8%) holds only if rules on return-responsive columns may be promoted
  by a two-sided family test. That is an open owner decision, not a result.

STAT-03 is the method half of the continuation. The admission matrix, its builder and runtime
enforcement are STAT-04's; blind attack is VAL-01B's; an independent second approach is
STAT-05's. You do not do their work and they do not do yours.

## Objective

Deliver a frozen inference method, implementing ICD-H, for which the STAT-01 acceptance
criteria are measured honestly on fresh seeds in all three rule classes, and which closes as
many of the following defects as a valid method allows:

1. **Directional inference for return-responsive rules.** No validated one-sided test exists
   for a rule whose input responds to returns (flows, funding, open interest, valuation
   ratios). Starting point: the response-model recursive randomisation of
   `docs/lab/results/stat02/experiments/resp.py`, which roughly halved the distortion on tuning
   worlds and was too slow and not validated. You may replace it with a better method. State
   the null hypothesis and the estimand exactly. The test uses inputs available at the decision
   bar only, never a later return.
2. **Responses the classifier does not see.** `lab.stat02.classify` looks for a linear response
   at lags 0–5. A column that responds ten bars later is classed `exogenous` and has a lower
   tail of 6–8.4% and a mean t of −0.23. Either detect delayed and non-linear responses
   (threshold, sign-only, magnitude or volatility-mediated, through an eligibility mask), or
   make the exogenous-class test robust to an undetected response. Measure, on worlds with a
   known response, the detection rate by lag and strength and the false "responsive" rate on
   truly exogenous columns. State what remains undetectable and bound the size distortion it
   can cause.
3. **Asymmetric returns.** `recursive_flip` is exact only if the sign of a demeaned return is
   exchangeable given the past. It fails in the world `endo` (skewed shocks, asymmetric
   volatility) and in one measurement of the BENCH-01 market world. Develop a randomisation
   that does not need conditional symmetry and apply it to price-path rules and to item 1.
4. **Usable simulations.** A randomised path on which a rule has no variation was dropped, so
   74 of 110 price-path measurements ended below 2 000 simulations. Decide in the protocol,
   before reporting, how such a path is treated in the test itself and in the measurement, and
   size the reporting run so that every measurement has at least 2 000 eligible simulations. A
   dropped simulation is never a pass and is always counted (ICD-G `dropped`).
5. **Families.** Explain or repair the four failing null family cells. Report, for every family
   cell, how many members the test admitted: a family that holds its level because its members
   were refused is reported as refused, not as calibrated. Slow level families that cannot form
   twelve independent batches stay refused unless you have a valid test for them.
6. **Power.** Measure criterion (d) and the positive control, and report the positive control
   under both readings of the open owner decision, side by side: (R1) one-sided evidence only;
   (R2) responsive members may be promoted by a two-sided family test. Do not choose.

## Read

- PLAN-01 §2.3, §4.5, §4.6 and the STAT-01 assignment in §7 (objective and acceptance).
- `docs/lab/handoffs/STAT-02.md`; `docs/lab/results/stat02/REPORT.md`, `PROTOCOL.md`,
  `INTEGRATION.md`, `experiments/`; `lab/stat02.py`, `lab/stat02_engine.py`,
  `lab/stat02_worlds.py`, `lab/stat02_run.py`, `lab/stat02_matrix.py`.
- `lab/inference.py`, `docs/lab/INFERENCE_VALIDITY.md`, `docs/lab/handoffs/STAT-01.md`.
- `docs/lab/reviews/VAL-01.md` and `validation/val01/failure_worlds.json` (the failure worlds
  your method will be run against at integration).
- `lab/markets/` (worlds, effects, traps, `b1_reference.py`), `lab/tournament.py`,
  `lab/stress_worlds.py`, `lab/worlds.py`, `docs/lab/plan01/probes.py`.

## Owns

`lab/stat03*.py` (the adapter is `lab/stat03_engine.py`), `tests/test_lab_stat03*.py`,
`docs/lab/results/stat03/`, `docs/lab/handoffs/STAT-03.md`. Namespace 124.

Import from `lab.stat02`, `lab.inference`, `lab.markets`, `lab.tournament` freely. Do not edit
them: the STAT-02 candidate is evidence and must stay byte-identical. Do not write an
admissibility matrix, a matrix builder or an admission lookup (STAT-04). Do not write a patch of
`lab/engine.py`; list what an integration would have to change in your handoff instead.

## Acceptance criteria (unchanged from PLAN-01, STAT-01 (b)–(f), as applied in STAT-02)

(b) For every (world, rule, horizon, bars, class) measurement you claim as valid: each
    one-sided 5% rejection rate has a two-sided 95% Wilson upper bound at or below 7.5% on at
    least 2 000 eligible reporting simulations, and the absolute mean null t-statistic is at
    most 0.1.
(c) Family any-false-promotion rate: upper bound at or below 7.5% at 5% and 15% at 10%, on at
    least 2 000 searches per cell, on null worlds and on the tournament null and trap cells.
    Every cell of probes A and B is either valid under (b) and (c) or reported as refused with a
    predicate that can be evaluated from the spec and the inputs.
(d) Power at daily signal-to-noise 0.06 and 0.12 on the committed worlds is at least 90% of the
    B1 method's (`lab/markets/b1_reference.py`), cell by cell, or the loss is quantified and
    argued. Positive control: the strong planted cell of the BENCH-01 tournament is found in
    more than 80% of worlds; report R1 and R2 separately.
(e) One missing price bar changes a trial only locally or fails it loudly.
(f) Tuning and reporting seeds are disjoint and listed.

Report every criterion per class and per world. "Not met" with numbers is a valid result; a
narrower valid domain is a valid result; a redefined criterion is not.

## Measurement design

- Worlds: at least the null worlds of the STAT-02 protocol (`lab.worlds` nulls, the STAT-01
  stress worlds, `weak`, `endo`, the BENCH-01 market world) so that results are comparable,
  plus worlds of your own for items 2 and 3 with the truth recorded (which columns respond, at
  what lag, how). A world you add to make a method pass and a world you omit because it fails
  are both reported.
- For every single-test record give `class_true` from the world and `class_assigned` by your
  classifier, so that the method and the classifier can be judged apart.
- Write the reporting results as one ICD-G measurement file,
  `docs/lab/results/stat03/measurements.json`, and keep the full run file beside it.
- Comparators on the same fresh worlds: B1 reference, the I1 statistic (`lab.inference`), and
  the frozen STAT-02 candidate. The STAT-02 numbers you obtain on your seeds are an independent
  re-measurement of that candidate; report them in a table of their own.
- State the cost per test (recomputations, seconds) of every method; a method that cannot be
  run 2 000 times per cell in the reporting run is not a candidate.

## Milestones

- **M1** Baseline. STAT-02 tests pass at BASE; a declared small sample of STAT-02 *tuning*
  cells reproduces its committed numbers; seed declaration committed.
- **M2** Methods for items 1–3 measured on tuning seeds, alternatives and failures kept.
- **M3** Family test and power (items 5–6) on tuning seeds.
- **M4** Candidate frozen: code, `PROTOCOL.md` with the decision rule of every criterion, and
  the reporting plan, in one commit, before any reporting seed is evaluated.
- **M5** Reporting run; `measurements.json`; assessment script and its output.
- **M6** `REPORT.md` checked against the result files; integration notes; handoff.

M2 alone, with its tuning results and rejected approaches, is a usable deliverable. After M4 a
successor can run the reporting plan without repeating development.

## Verification

    python -m unittest tests.test_lab_stat02 tests.test_lab_stat03
    python -m lab.stat03_run --suite report --out docs/lab/results/stat03/report.json     # resumable
    python -m lab.stat03_run --assess docs/lab/results/stat03/report.json                 # rebuilds measurements.json and the criterion table exactly
    python -m unittest discover -s tests

## Out of scope

Admission matrix and enforcement (STAT-04). Core patches. Benchmark or tournament changes.
Decision metrics. Adaptive search. Generators. Any choice between R1 and R2. Any statement
about real markets. Tuning to rescue a method on reporting seeds.
