# STAT-04 — Admission layer: fail-closed admissibility matrix, family domain and runtime enforcement

Read `COMMON.md` in this directory first. Priority P0: gate G1 requires that "every admitted
cell meets its criterion", and nothing in the repository yet turns measurements into admission
in a way that was fixed before the measurements were seen.

## Why this task exists

The coordinator's review of STAT-02 found defects in how measurements become admission. None
of them is a defect of a test statistic, so they are separated from STAT-03:

1. The matrix builder (`lab/stat02_matrix.py`) was corrected twice while reporting results
   were in view. The resulting matrix is not a preregistered product.
2. A trial is mapped to a cell by rounding its horizon and weight memory up and its bars down
   (`lab.stat02.cell_key`). That assumes validity is monotone in each coordinate. The
   assumption is not tested anywhere, and rounding is not a proof.
3. A cell is blocked as "incomplete" when in a few of 3 000 simulations the classifier assigns
   another class. The rule for such simulations was not thought through in advance.
4. Family results are admitted on runtime eligibility alone. No validated family-domain lookup
   exists, and the engine adapter passes the eligibility flag on as if it were admission.
5. Eligibility ("the statistic can be computed") and evidence ("this cell was measured and held
   its level") are easy to confuse downstream. A two-sided validation must never satisfy a
   directional use.
6. The matrix is not bound to the method that was measured. A matrix produced for one code
   version could admit trials of another.

## Objective

Design, implement and test a method-agnostic admission layer that turns ICD-G measurement files
into an admissibility matrix and a runtime lookup, such that every rule of the path from
measurement to admission is declared before any measurement exists, and every doubt resolves to
refusal.

Required properties. Each one is a permanent test:

- **P1 Fail closed.** Absent, unreadable, malformed, incomplete, failed, unmapped or stale
  input admits nothing. "Stale" includes a matrix whose `method`, `code_sha256` or
  `protocol_commit` differs from the method asking for admission.
- **P2 No admission outside the measured domain.** State the domain rule explicitly. Either
  admit only at measured coordinates within a declared tolerance, or admit between measured
  points only when every bracketing measurement is validated; in the second case specify
  exactly which measurements a method runner must supply for the claim to be supported, and
  what the residual assumption is. Extrapolation beyond the measured hull is never admitted.
- **P3 Monotone in evidence.** Adding a failed or incomplete measurement can never turn a
  refused trial into an admitted one. Adding a validated measurement can never weaken a
  refusal that another measurement caused. A cell is the worst case over worlds; the world that
  produced the data is never a coordinate.
- **P4 Uses are separate.** Admission is asked for one declared use: `one_sided` (criterion (b)
  in each tail, with the mean-t limit) or `two_sided`. A two-sided validation never grants a
  one-sided use. The lookup result records the use, the cell, the measurements relied upon and
  the reason of every refusal.
- **P5 Families.** A family result counts as evidence only if a family-domain cell (your
  design: at least class mix, tier or batch length, size band, horizon, bars) was validated
  for the family-wise criterion. Otherwise members are "eligible, not validated" and nothing
  may be promoted on that result.
- **P6 Declared treatment of every simulation.** Seen, eligible, dropped by reason, assigned to
  another class: each has one treatment, written down before any file is processed. Minimum
  eligible simulations 2 000 per measurement. A pooling rule across rules or worlds, if any,
  is part of the declared design and its effect on the number of independent simulations is
  stated; pooling chosen after results is not available.
- **P7 Deterministic and reproducible.** The matrix is a pure function of the measurement
  files and the declared rule; it carries the hashes of its inputs and of the builder code;
  rebuilding gives identical bytes.
- **P8 Enforcement.** Through the engine as it stands at BASE (I1 commit `352506a` is meant to
  hold candidates that lack explicit runtime admission; establish what it actually does), show
  with tests that a promotion or a reserve verdict
  cannot be obtained from a trial or family whose admission is refused. You may not edit the
  core: build the demonstration with a wrapper in your own module and state precisely, as an
  unapplied patch with a description, what `Engine.decide` and the adapter must call. Applying
  it is CORE-02's and the coordinator's decision.

## Criteria the matrix encodes (unchanged; do not alter the numbers)

- Single test, one-sided use: each tail's 5% rejection rate has a two-sided 95% Wilson upper
  bound at or below 7.5% on at least 2 000 eligible simulations, and the absolute mean null t
  is at most 0.1.
- Single test, two-sided use: the two-sided 5% rate has an upper bound at or below 7.5%. This
  use is a STAT-02 proposal. It is recorded separately and is never reported as meeting
  criterion (b).
- Family: any-false-promotion upper bound at or below 7.5% at 5% and 15% at 10%, on at least
  2 000 searches.

## Read

- PLAN-01 §4.5, §8.3, §8.5 (G1), the STAT-01 assignment (acceptance) and the CORE-02 assignment
  (items 2 and acceptance (c)).
- `lab/stat02.py` (`cell_key`, `load_matrix`, `admission`, grids), `lab/stat02_matrix.py`,
  `lab/stat02_engine.py`, `docs/lab/results/stat02/PROTOCOL.md`, `INTEGRATION.md`, `REPORT.md`
  §6.2–6.3 and §10, `docs/lab/handoffs/STAT-02.md` ("Deviations").
- `lab/inference.py` (registry and admissibility predicates), the admission-related parts of
  `lab/engine.py`, `tests/test_lab_inference*.py`.
- ICD-G and ICD-H in `COMMON.md`.

## Owns

`lab/stat04*.py`, `tests/test_lab_stat04*.py`, `docs/lab/results/stat04/` (including
`DESIGN.md`, `enforcement.patch`, fixtures), `docs/lab/handoffs/STAT-04.md`. Namespace 125
(for random fixtures of property tests only).

## Deliverables

1. `docs/lab/results/stat04/DESIGN.md`: the complete rule from measurement file to admission,
   the domain rule with its residual assumption, the family domain, the treatment of every
   kind of simulation, and what a method runner must measure. Commit it (M1) before you parse
   any existing result file.
2. `lab/stat04.py`: ICD-G validator; matrix builder; `admission(method_id, code_sha256, coords,
   cls, use, matrix)` and the family counterpart; a command line
   `python -m lab.stat04 --build <measurement files> --out <matrix> --assess <table>`.
3. Property tests for P1–P8 on fabricated measurement files, including adversarial ones:
   boundary coordinates, a single failing world among many passing, counts that do not add up,
   duplicated records, non-finite numbers, unknown classes, a mismatched method id, a matrix
   edited by hand.
4. A converter from STAT-02's `report.json` to ICD-G, used to exercise the builder on a
   realistic file. Its output is labelled "spent seeds, builder designed afterwards, not
   binding" in the file itself and in the report. State how the resulting matrix differs from
   STAT-02's and why. This is a test of the builder and decides nothing.
5. `enforcement.patch` (unapplied) with tests that run against a patched copy in a temporary
   directory, and the list of existing tests the patch would change.

## Acceptance

(a) P1–P8 each have at least one property test with random or adversarial inputs; all pass.
(b) `DESIGN.md` was committed before the first existing result file was parsed, and no rule
    changed afterwards; if one did, the change and its reason are listed.
(c) The domain rule (P2) names its residual assumption and the measurement that would test it.
(d) The builder rebuilds identical bytes from the same inputs on two runs.
(e) With an empty or missing matrix every admission is refused and the P8 tests show no
    promotion and no reserve verdict.
(f) Nothing outside "Owns" differs from BASE.

## Milestones

- **M1** `DESIGN.md` and the ICD-G validator.
- **M2** Builder and single-test lookup with property tests P1–P4, P6, P7.
- **M3** Family domain (P5).
- **M4** Enforcement demonstration (P8) and the unapplied patch.
- **M5** STAT-02 conversion exercise, report, handoff.

## Verification

    python -m unittest tests.test_lab_stat04
    python -m lab.stat04 --build docs/lab/results/stat04/fixtures/*.json --out /tmp/matrix.json --assess /tmp/assess.md
    python -m unittest discover -s tests

## Out of scope

Any test statistic, classifier or simulation of error rates (STAT-03, STAT-05). Applying a core
patch. Changing a criterion or a threshold. Declaring any existing method admitted: with the
evidence available at BASE the correct output of your lookup for real use is refusal.
