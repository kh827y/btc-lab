# VAL-01B — Blind adversarial review of the candidate inference and the G1 cross-check harness

Read `COMMON.md` in this directory first. Priority P1. Gate G1 requires: "No VAL-01 failure
world breaks an admitted cell; remaining failures are recorded as non-admitted cells." No one
has yet run VAL-01's failure worlds against anything but the original B1 core.

## Role and blindness

You are a blind validator. You attack; you do not repair. You work from the code and the
declared claims of a candidate, never from its author's explanations.

- You may read: PLAN-01 §2.3, §4.5, §4.6, §8.3–§8.5 and the VAL-01 assignment in §7;
  `docs/lab/reviews/VAL-01.md`, `docs/lab/handoffs/VAL-01.md` and everything under
  `validation/val01/` (your predecessor's independent work); the code of `lab/` including
  `lab/stat02*.py`, `lab/inference.py`, `lab/markets/`, `lab/tournament.py`;
  `docs/lab/results/stat02/PROTOCOL.md` and `docs/lab/results/stat02/admissibility.json` (the
  declared protocol and the claim under attack).
- You must **not** read: `docs/lab/results/stat02/REPORT.md`, `INTEGRATION.md`,
  `report_tables.md`, `assessment.json`, `experiments/`; `docs/lab/handoffs/STAT-01.md`,
  `STAT-02.md`; `docs/lab/INFERENCE_VALIDITY.md`; `docs/lab/results/stat01/`; any other task
  file in this directory except `COMMON.md`; any `dev/*` branch. If you open one by mistake,
  say so in your handoff.

## Objective

**Part A, cross-check harness (G1, PLAN-01 §8.3 step 7).** Build a method-agnostic harness that
runs VAL-01's failure worlds and BENCH-01's trap and control cells against any system exposing
ICD-H, and run it on fresh seeds against:

1. the frozen B1 reference (`lab/markets/b1_reference.py`), as the positive control of the
   harness: the failures VAL-01 reported must reappear;
2. the I1 candidate: the engine and `lab.inference` as they are at BASE;
3. the frozen STAT-02 candidate through `lab.stat02_engine`, with its declared matrix
   `docs/lab/results/stat02/admissibility.json`.

Any later candidate is run by one command with a dotted module name. For each failure world and
system the harness decides, by a rule you commit before the run, exactly one status:

- `breaks_admitted`: the system admits the trial (validated admission, not mere eligibility)
  and its error rate has a 95% interval that excludes 1.5 × nominal on at least 2 000
  simulations. This is a G1 blocker.
- `refused`: the system does not admit the trial. Record the refusal reason. For a system
  without validated admission (I1) report eligibility and say that it has no admission.
- `holds`: admitted and the 95% upper bound is at or below 1.5 × nominal.
- `inconclusive`: fewer than 2 000 usable simulations or an interval that straddles the bound.
  Not a pass.
- `not_applicable`: the failure concerns something outside the inference layer (post-hoc
  family, plugin selection, pipeline). List these; they stay open for other tasks.

VAL-01's 237 failure records fall into classes `trends`, `forward_min_return`, `price_derived`,
`slow_regimes`, `linear_wf`, `mixed_sides`, `plugins`, `purge_gap`, `pipeline`,
`linear_wf_attribution`, `post_hoc_family` and `label_semantics`. Cover every class; where a
class has many records with one mechanism you may run a declared representative subset, chosen
before the run by a rule that does not look at results, and say which records were not run.

**Part B, new attacks on the candidate's classification and admission.** With worlds of your
own (namespace 126, interface ICD-C: `make(kind, seed, n, **params) -> (Dataset, truth)`),
try to make the STAT-02 candidate *admit and mis-size* a true null. Attack classes to cover at
least:

1. response of a feature to returns later than five bars, at several lags and strengths;
2. non-linear response: threshold, sign-only, magnitude, volatility-mediated;
3. response through the eligibility mask, a regime or condition, or one input of a composite
   (a ratio or product of an exogenous and a price-derived column);
4. coordinates between grid points: horizon, bars and weight memory just inside a validated
   cell's rounding range, looking for a trial that is admitted although its exact
   configuration fails (rounding is not monotone validity);
5. asymmetric innovations, leverage effect, heavy tails, volatility breaks and trends;
6. families that mix classes, families whose members are mostly refused, families declared
   after looking;
7. missing bars, late starts, very short samples, constant or near-constant signals;
8. the admission lookup itself: absent, altered, truncated or stale matrix file; a matrix for
   another method; the difference between `eligible` and `validated` at every call site you
   can reach through `lab.stat02_engine`.

Also try to find a true effect of plausible size that the candidate cannot find although B1
could (lost power is a finding, reported apart from false positives).

## Standard of evidence (VAL-01's, unchanged)

Each reported failure has at least 2 000 simulations, a 95% interval that excludes
1.5 × nominal, a minimal reproduction (one command), a stated mechanism and a judgment of its
plausibility for Bitcoin data. Tune attack parameters on tuning seeds only; report on reporting
seeds declared before use. Apply a Bonferroni correction over the cells you report and say how
many survive. The coverage table lists every attack class tried, including the ones that found
nothing.

## Owns

`validation/val01b/` (worlds, adapters, harness, cells, runner, tests, result and
failure-world files), `docs/lab/reviews/VAL-01B.md`, `docs/lab/handoffs/VAL-01B.md`.
Namespace 126. Import `validation.val01` and `lab`; edit neither. Nothing under `lab/` or
`tests/` is yours; your tests live in `validation/val01b/` and are run explicitly.

## Deliverables

1. `validation/val01b/adapters.py`: ICD-H adapters for the three systems and a loader for any
   module by dotted name.
2. `validation/val01b/run.py` with `--list`, `--cross-check`, `--attacks`, `--system <name or
   dotted module>`, `--matrix <file>`, `--out`, `--workers`, resumable.
3. `validation/val01b/crosscheck.json`: one record per (failure world, system) with status,
   counts, interval, admission detail and reproduction command.
4. `validation/val01b/failure_worlds.json`: new failure worlds in the format of
   `validation/val01/failure_worlds.json`.
5. `validation/val01b/measurements.json`: your null measurements as an ICD-G file.
6. `docs/lab/reviews/VAL-01B.md`: attack matrix with one result per attack, the cross-check
   table, severity of each finding (critical: an admitted cell is broken; major: an eligible
   but not validated path can reach a promotion or reserve verdict; minor: the rest), and
   what you did not try.

## Acceptance

(a) The harness reproduces VAL-01's failures on the B1 reference within Monte Carlo error on
    fresh seeds, or each discrepancy is explained.
(b) Every VAL-01 failure class has a cross-check status for each of the three systems, decided
    by the committed rule.
(c) Every attack class of Part B has a result; each success meets the standard of evidence.
(d) One command reruns the whole cross-check against a new ICD-H module and a new matrix.
(e) Nothing outside "Owns" differs from BASE.

## Milestones

- **M1** Adapters, decision rule and seed declaration committed; harness positive control on B1.
- **M2** Cross-check of the I1 candidate and the STAT-02 candidate.
- **M3** Part B attacks; each successful attack is committed when found.
- **M4** Review document and handoff.

## Verification

    python -m unittest validation.val01b.test_val01b
    python validation/val01b/run.py --cross-check --system all --out validation/val01b/crosscheck.json
    python validation/val01b/run.py --attacks --out validation/val01b/result.json
    python -m unittest discover -s tests

## Out of scope

Fixes, patches or method proposals. A general audit. Anything on real data. Reading the
excluded documents. Declaring G1 met or not met: you report statuses; the coordinator decides.
