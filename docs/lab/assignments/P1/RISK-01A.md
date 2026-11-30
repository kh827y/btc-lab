# RISK-01A — Risk-forecast track: targets, proper scores, reference models and what can be confirmed

Read `COMMON.md` in this directory first. Priority P2, preparatory. PLAN-01 §4.10 and owner
decision O-11 give the lab a second, confirmable track on risk; CONF-01 item 7 ("the
risk-forecast track: scoring against simple reference models") and CORE-02 item 1 (targets for
forward maximum drawdown, realised volatility and probability or quantile forecasts scored by
proper rules) both need its design. CONF-01A found on idealised worlds that a volatility state
is detectable within one to two years at horizons up to 28 bars with a continuous target, and
not with a binary drawdown target. VAL-01 found that the present `forward_min_return` target is
badly mis-sized: its label has a persistent level wherever volatility has levels, so a trending
or long-memory feature "predicts" it under a true null (up to 93% rejection at a nominal 5% in its worst reported cell).

This task is the theory and simulation half of the risk track, as CONF-01A was for
confirmation economics. It is **not** CONF-01, it builds no engine, and none of its methods is
accepted by being delivered.

## Objective

Establish, on synthetic worlds with known truth, how a risk forecast should be defined, scored
and compared so that the comparison holds its level, and how much data a useful improvement
needs.

1. **Targets as definitions.** Realised volatility and realised variance over the next h bars;
   forward maximum drawdown and forward minimum return over h bars; a quantile and a
   threshold-exceedance probability of each. Horizons 7, 28, 56 and 90. For each: the exact
   formula, what is known at the decision bar, the overlap structure, and the properties that
   matter for inference (persistence of the label, dependence of its level on volatility,
   tails).
2. **Scores.** Which loss is proper for which target and which is robust to a noisy proxy:
   squared error on log variance and QLIKE for variance, the pinball loss for quantiles, the
   Brier and logarithmic scores for exceedance probabilities, CRPS for a distribution. State
   for every target–score pair what a lower mean score does and does not establish.
3. **Reference models.** The simple forecasts a candidate has to beat: unconditional and
   rolling historical estimates, an exponentially weighted estimate, GARCH(1,1) with the
   pinned `arch` package, a heterogeneous autoregression on daily data, and for drawdown
   quantiles the value implied by each volatility forecast and the empirical conditional
   quantile. They are baselines, not proposals.
4. **Inference on a score difference.** The comparison is "candidate against the best simple
   reference, mean score difference, one-sided". Losses are persistent, heavy-tailed and
   overlap across h bars. Measure candidate tests (for example Diebold–Mariano with a
   long-run variance, fixed-b or batch-means variants, a per-bar decomposition of the overlap)
   for size in each tail and for power. Include the case where the candidate nests the
   reference.
5. **Null worlds that should fool it.** At least: constant volatility; GARCH with heavy
   tails; volatility regimes and one or more volatility breaks; a leverage effect; a slow
   decline of volatility over the whole sample; and a feature that is independent of the
   price process and is trending or highly persistent (the VAL-01 mechanism). In every null
   world the feature carries no information about future risk beyond the reference.
6. **Power and duration.** For improvements of stated size (as a ratio of mean QLIKE, as the
   increase of out-of-sample R² of log variance, as the gain in pinball loss), the probability
   of detection at 365, 700, 1 065, 1 500 and 2 500 daily bars, by horizon. Re-measure
   CONF-01A's result 9 independently instead of quoting it. Say which risk questions are
   confirmable prospectively within one, two and three years and which are not at any
   plausible effect size.
7. **Proposal for the contract.** A written proposal, not code in the core: which targets,
   scores and comparison records contract v2 would need (as `extensions["RISK-01A"]` under
   contract v1), what a preregistration of one risk-forecast comparison must fix in advance,
   and which of your methods would need an admissibility status before use.

## Read

PLAN-01 §4.5, §4.10, §4.11, the CONF-01 and CORE-02 assignments in §7 and decision O-11;
`docs/lab/handoffs/CONF-01A.md` and `docs/lab/results/conf01a/REPORT.md` (the parts on the risk
experiment and on higher-frequency information only); `lab/conf01a_worlds.py`;
`docs/lab/reviews/VAL-01.md` (the `forward_min_return` and `trends` classes) and
`validation/val01/worlds.py`; `lab/markets/` (process, stylized facts); `lab/decision.py` (D3
regime forecast) and `docs/lab/DECISION_EVALUATION.md` §7–§9; the target code of
`lab/engine.py` (read only).

## Owns

`lab/risk01a*.py`, `tests/test_lab_risk01a*.py`, `docs/lab/results/risk01a/` (declaration,
tuning and report files, tables, `REPORT.md`, `CONTRACT_PROPOSAL.md`),
`docs/lab/handoffs/RISK-01A.md`. Namespace 128. You may import worlds from `lab.markets`,
`lab.conf01a_worlds` and `validation.val01.worlds`; new worlds live in `lab/risk01a_worlds.py`
with the interface `make(kind, seed, n, **params) -> (Dataset, truth)`.

## Acceptance (the standard of STAT-01 (b) and (f), applied to score differences)

(a) For every (target, score, horizon, bars, test) combination you report as valid: in every
    null world of item 5 each one-sided 5% rejection rate has a two-sided 95% Wilson upper
    bound at or below 7.5% on at least 2 000 reporting simulations, and the mean null
    statistic is within ±0.1. Every other combination is reported as failed or incomplete with
    its numbers; none is omitted.
(b) The VAL-01 mechanism (a persistent, price-independent feature against a volatility-level
    label) is among the reported null cells for every target, and its result is stated first.
(c) Power tables are reproduced by one command and every entry has its simulation count and
    interval.
(d) Reference models are scored on the same worlds, so that "beats the best simple reference"
    is measured, and the best reference per world is reported.
(e) Tuning and reporting seeds are disjoint and declared before use; the protocol with the
    decision rule is committed before the reporting run.
(f) The report separates analytical results, simulated results, quotations from the
    literature (with a note whether each reference was checked) and judgment.
(g) Nothing outside "Owns" differs from BASE.

## Milestones

- **M1** Definitions, scores, reference models, worlds, runner, tests, seed declaration.
- **M2** Size of candidate tests on tuning seeds; rejected tests kept; protocol frozen.
- **M3** Reporting run: size, power and duration tables.
- **M4** `REPORT.md`, `CONTRACT_PROPOSAL.md`, handoff.

M1 with the definitions and the null worlds is usable alone.

## Verification

    python -m unittest tests.test_lab_risk01a
    python -m lab.risk01a_sim --suite report --out docs/lab/results/risk01a/report.json     # resumable
    python -m lab.risk01a_tables --render docs/lab/results/risk01a --out docs/lab/results/risk01a/tables.md
    python -m unittest discover -s tests

## Out of scope

Real prices, real volatility, DVOL, options data or any number from the market. The BUY and
RISK journals and every frozen protocol. Sequential or anytime-valid designs and the
prospective engine (CONF-01). Contract or engine edits (CORE-02). Position sizing, allocation,
or any statement about the owner's risk tolerance. Timing-return inference (STAT-03).
