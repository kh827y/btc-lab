# STAT-05 — Independent complementary inference approach (hedge on the critical path)

Read `COMMON.md` in this directory first. Priority P2, optional: launch only when a strong-model
slot is free after STAT-03, STAT-04, VAL-01B, ACC-01 and GEN-01C are staffed.

## Why this task exists

Two successive tasks (STAT-01, STAT-02) worked one line of methods: per-bar aggregation,
causal centring, batch means and sign randomisation of batches or of returns. Both ended with
the same conflict for rules on return-responsive inputs: a valid one-sided test and useful
power did not hold together. STAT-03 continues that line. The coordinator's post-I1 review
recommended, if resources allow, one independent attempt with a method of a different kind,
compared on fresh synthetic worlds, without a second broad audit.

PLAN-01 §5.2 warns that two replacement inference cores developed in parallel give
incompatible designs. Therefore: you deliver a candidate behind the same adapter (ICD-H) and
the same measurement file (ICD-G) as STAT-03, in your own files, with no core patch. At most
one design will be integrated, after the coordinator's run on seeds neither of you has seen.
Your result is useful whether it wins, loses or shows that the conflict is a limit of the data.

## Objective

Develop and measure an inference method for the lab's question, "does this rule, declared in
advance, time forward returns better than exposure-matched chance", that differs in kind from
the STAT-01/STAT-02 line, and report the STAT-01 acceptance criteria for it on fresh seeds.

Requirements:

1. **State the estimand first.** Write down the null hypothesis, the alternative, and what is
   random under the null (returns given the past; the feature; both). If you test a different
   object than the rule's timing statistic, for example predictability by the underlying
   continuous feature instead of by the thresholded rule, you must show by simulation that
   promoting rules on the strength of your test keeps the rule-level false-promotion rate
   within criterion (b) and (c). A valid test of the wrong hypothesis is not a result.
2. **Different in kind.** The primary device may not be a sign randomisation of batch means, a
   batch-means t-test with causal centring, or a recursive sign flip of returns. Choose at most
   two directions and justify the choice against the literature register of
   `docs/lab/results/stat02/REPORT.md` §5, which names what was already measured and what was
   set aside unmeasured: inference built for persistent, endogenous predictors (instrumented or
   bias-bounded predictive tests); fixed-smoothing long-run variance tests; subsampling. Other
   directions are admissible if they meet this requirement.
3. **All three classes, or an explicit domain.** Say for which of `exogenous`, `responsive`
   and `price_path` rules (as `lab.stat02.classify` defines them; you may use that classifier
   or the world's truth, and must record both) your method claims validity. Refuse the rest
   explicitly through `eligible: false` with a reason.
4. **Directional claims.** One-sided tests in each tail are measured and reported separately;
   a two-sided result is never offered in place of a one-sided one.
5. **Families.** Provide a family procedure with strong control, or state that your method is a
   single-test method and measure how it would be used with a Bonferroni or Holm step over a
   declared family, including the power cost.
6. **Comparability.** Run, on your own fresh seeds and the same worlds, the B1 reference, the
   I1 statistic and the frozen STAT-02 candidate beside your method. Use at least the null
   worlds of `docs/lab/results/stat02/PROTOCOL.md` (including `weak`, `endo`, the STAT-01
   stress worlds and the BENCH-01 market world) and the power cells and positive control of
   STAT-02.

## Read

PLAN-01 §2.3, §4.5, §4.6 and the STAT-01 assignment in §7; `docs/lab/INFERENCE_VALIDITY.md`;
`docs/lab/handoffs/STAT-01.md`, `STAT-02.md`; `docs/lab/results/stat02/REPORT.md`,
`PROTOCOL.md`; `lab/inference.py`, `lab/stat02.py`, `lab/stat02_engine.py`,
`lab/stat02_worlds.py`, `lab/stat02_run.py`; `lab/markets/`, `lab/tournament.py`,
`lab/stress_worlds.py`, `lab/worlds.py`; `docs/lab/reviews/VAL-01.md`. Do not read any
`dev/*` branch; in particular you do not see STAT-03.

## Owns

`lab/stat05*.py` (the adapter is `lab/stat05_engine.py`), `tests/test_lab_stat05*.py`,
`docs/lab/results/stat05/`, `docs/lab/handoffs/STAT-05.md`. Namespace 129.

## Acceptance criteria (unchanged from PLAN-01, STAT-01 (b)–(f), as in STAT-03)

(b) For every (world, rule, horizon, bars, class) measurement you claim as valid: each
    one-sided 5% rejection rate has a two-sided 95% Wilson upper bound at or below 7.5% on at
    least 2 000 eligible reporting simulations, and the absolute mean null statistic, on the
    scale on which it is referred to its null law, is at most 0.1.
(c) Family any-false-promotion rate: upper bound at or below 7.5% at 5% and 15% at 10%, on at
    least 2 000 searches per cell.
(d) Power at daily signal-to-noise 0.06 and 0.12 on the committed worlds is at least 90% of the
    B1 method's, or the loss is quantified and argued. Positive control: the strong planted
    cell of the BENCH-01 tournament is found in more than 80% of worlds, reported separately
    for one-sided evidence only and for the reading in which responsive members may be
    promoted on a two-sided family result.
(e) One missing price bar changes a trial only locally or fails it loudly.
(f) Tuning and reporting seeds are disjoint and listed.

In addition: (g) the estimand statement of requirement 1 is in the protocol commit, and the
rule-level check it calls for is among the reporting cells.

## Milestones

- **M1** Estimand statement, choice of direction with reasons, module skeleton behind ICD-H,
  seed declaration.
- **M2** Method measured on tuning seeds, with rejected variants kept.
- **M3** Protocol frozen (one commit: code, constants, cells, decision rules).
- **M4** Reporting run with the three comparators; `measurements.json` (ICD-G).
- **M5** Report with a side-by-side table against the comparators, limits, handoff.

M1–M2 with an honest negative result is a usable deliverable.

## Verification

    python -m unittest tests.test_lab_stat05
    python -m lab.stat05_run --suite report --out docs/lab/results/stat05/report.json      # resumable
    python -m lab.stat05_run --assess docs/lab/results/stat05/report.json
    python -m unittest discover -s tests

## Out of scope

Admission matrix and enforcement (STAT-04). Core patches. A general audit of earlier tasks.
Benchmark changes. Any real data. Any choice on the owner's open decision about two-sided
promotion.
