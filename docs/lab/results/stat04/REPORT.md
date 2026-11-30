# STAT-04 report — admission layer

Synthetic and fabricated inputs only. **No method is admitted by this task, and with the evidence
that exists at BASE every lookup for real use is refused.** Nothing here is evidence about a
market. Rules: `DESIGN.md` (`btc-lab/stat04-rules/1`, committed at `c401959` before any
measurement file was processed and before any existing result file was parsed; no rule has
changed since). Enforcement: `ENFORCEMENT.md`.

## 1. What exists

| Piece | File |
|---|---|
| Declared rules, residual assumptions, runner requirements | `DESIGN.md` |
| ICD-G validator, matrix builder, `admission`, `family_admission`, `admit_trial`, `admit_family`, command line | `lab/stat04.py` |
| Wrapper around the unmodified engine, the functions a core patch calls, demonstration | `lab/stat04_enforce.py` |
| Unapplied core patch and its description | `enforcement.patch`, `ENFORCEMENT.md` |
| Fabricated measurement files | `lab/stat04_fixtures.py`, `fixtures/` |
| STAT-02 conversion exercise (not binding) | `lab/stat04_convert.py`, `stat02_exercise/` |
| Property tests | `tests/test_lab_stat04.py`, `tests/test_lab_stat04_enforce.py`, `tests/test_lab_stat04_convert.py` |

    python -m unittest tests.test_lab_stat04                    # 77 tests, all STAT-04 modules
    python -m lab.stat04 --build docs/lab/results/stat04/fixtures/*.json --out /tmp/matrix.json --assess /tmp/assess.md

## 2. The rule in one page

- **Input.** A file is used only if it is strict ICD-G; one invalid file voids the build. All
  files of a build share method and code hash; seed blocks of one namespace do not overlap.
- **Simulations.** Rates are over eligible simulations. A dropped simulation is not a rejection,
  is in no denominator and never helps to reach 2 000. The records of one design (the classes a
  rule was given) are pooled once, across classes only: a few simulations given another class
  neither block as "incomplete" nor hide, because they are in the pooled rate with their own
  rejections. Nothing is pooled across rules, worlds, sample sizes, files or protocols.
  Evidence for validity needs 2 000 eligible simulations; evidence against it counts at any
  number (lower Wilson bound above the limit).
- **Single tests.** A trial is admitted for a declared use only if, at its class and exact
  horizon, (1) no failed or incomplete design lies within one octave of its bars and memory,
  whatever file or protocol it came from; (2) validated designs of the declared protocol lie on
  every side of it within that octave; (3) they come from at least four worlds. The world is
  never a coordinate. Nothing is admitted outside the hull of validated designs.
- **Families.** A family is evidence only in a validated family cell: horizon, octave of bars,
  octave of size, quarters of the class mix, quarters of the tier mix, quarter of the admitted
  share; four worlds; no failed or incomplete record in the cell. Otherwise it is
  `eligible_not_validated`.
- **Binding.** A lookup names method, code hash and protocol commit. Any mismatch, a missing or
  void matrix, a matrix edited by hand (also with a recomputed hash) or built by other rules or
  another builder version refuses.
- **Residual assumption A1** (single tests): no interior excess within an octave. Its test:
  interior probes on fresh seeds; a failing probe blocks its octave without any change to the
  builder. **A2** (families): homogeneity within a family cell. Both are stated with their parts
  in `DESIGN.md` §5.4 and §6.4.

## 3. Properties and their tests

| Property | Tests (random or adversarial inputs in every row) | Result |
|---|---|---|
| P1 fail closed | `ValidatorTest` (53 single-rule violations, each named; non-finite, repeated keys, 400 randomly damaged files); `FailClosedTest` (absent, unreadable, malformed, void, stale method / code / protocol, stale rules or builder, seven hand edits with and without a recomputed hash, 60 randomly damaged matrix files, malformed questions) | pass |
| P2 measured domain only | `DomainTest` (hull bounds to one bar, every missing side, the octave at its exact bounds, exact horizon, four worlds, 1 800 random trials against an independent statement of the rule) | pass |
| P3 monotone in evidence | `MonotoneTest` (3 600 random trials: adding failed or incomplete designs, in the same protocol, a foreign one or from tuning seeds, never admits; 3 600 more: adding validated designs never lifts a refusal a blocker caused; one failing world among twelve; no `world` argument anywhere); `FamilyTest.test_family_evidence_is_monotone` | pass |
| P4 separate uses | `UsesTest` (two-sided evidence never answers one-sided and the reverse; use, cell, relied-on measurements and every ground are in the answer) | pass |
| P5 families | `FamilyTest` (every coordinate of the cell, the criterion at its bounds, one failing or short world, records without `tier_mix`, families whose members were refused, families with true members, malformed questions, coordinates from adapter rows) | pass |
| P6 simulation treatment | `SimulationTreatmentTest` (the Wilson bound against its closed form; 126 of 2 000 passes and 127 fails; 1 999 eligible is incomplete whatever was dropped; other-class simulations; nothing pooled across rules, worlds, sizes, horizons, files) | pass |
| P7 reproducible | `ReproducibilityTest` (identical bytes on rebuild, in any order and under any file name; input, builder and own hashes; `--check`; committed fixtures equal the generator) | pass |
| P8 enforcement | `BaseEngineTest`, `GuardTest`, `PatchTest` (`ENFORCEMENT.md`) | pass |

## 4. Acceptance

| | Criterion | State |
|---|---|---|
| (a) | P1–P8 each have a property test with random or adversarial inputs; all pass | **met**: 77 tests pass |
| (b) | `DESIGN.md` committed before the first existing result file was parsed; no rule changed afterwards | **met**: M1 `c401959`. The first result file (`report.json`) was opened after M3 (`30231a0`), while M4 was being finished. `DESIGN.md` has one commit; `lab/stat04.py` (validator, builder, lookups) has not changed since M2 (`333334f`); `DESIGN.md` §15 lists no change |
| (c) | The domain rule names its residual assumption and the measurement that would test it | **met**: A1 and interior probes, `DESIGN.md` §5.4 |
| (d) | The builder rebuilds identical bytes on two runs | **met**: `ReproducibilityTest`; `--check` on the command line |
| (e) | With an empty or missing matrix every admission is refused and P8 shows no promotion and no reserve verdict | **met**: `FailClosedTest`, `GuardTest`, `PatchTest` |
| (f) | Nothing outside "Owns" differs from BASE | **met**: `git diff --name-only` in the handoff |

No criterion of the matrix (7.5%, 15%, 0.1, 2 000) was changed; they are constants of
`lab/stat04.py` that a test pins.

## 5. The STAT-02 conversion exercise

**Spent seeds, builder designed afterwards, not binding.** STAT-02's reporting seeds are spent,
and these rules were written with STAT-02's report in view. The exercise shows that the builder
runs on a realistic file and how its answers differ; it decides nothing, and its matrix is bound
to a method id that says so (`lab.stat02 candidate, converted from report.json [spent seeds,
builder designed afterwards, not binding]`), which no real method can match.

    python -m lab.stat04_convert docs/lab/results/stat02/report.json \
        --out-dir docs/lab/results/stat04/stat02_exercise \
        --stat02-matrix docs/lab/results/stat02/admissibility.json          # about 5 s

Seven ICD-G files (one per section and seed block that `lab.stat02_matrix` used), 4 891 single
records, 8 080 000 simulations seen in the null records and 6 259 735 eligible. Matrix
`72c912fd…f3eb5`, built in 3 s; it is not committed (4.7 MB) and a test rebuilds it and compares
the committed tables byte for byte. Tables: `stat02_exercise/assessment_not_binding.md`,
`stat02_exercise/tables_not_binding.md`.

**Faithfulness of the conversion.** Every simulation of every design is in exactly one record.
For every measurement with eligible simulations, this builder's own verdict of the record equals
`lab.stat02_matrix.judge` (a multiset comparison over all 4 144 such measurements); the counts
that pass on their own are the ones STAT-02's handoff reports: 1 247 exogenous, 268 responsive,
29 price-path. What the report does not hold is counted in `conversion_notes.json`: no sum of
squared t per class (exact for 862 records, apportioned for 3 332; no rule uses it); 20 null
labels follow STAT-02's own correction; 1 664 735 simulations of price-path rules in the single
sections were tested there with the batch test, not with the candidate's recursive test, and are
written as seen and not eligible.

### How the matrix differs from STAT-02's, and why

| | STAT-02 `admissibility.json` | This builder on the converted files |
|---|---|---|
| Unit | 130 grid cells (class, horizon rounded up, bars rounded down, memory rounded up) | 4 403 null points; the lookup evaluated at 4 119 measured coordinates |
| One-sided | 8 cells validated, all exogenous; they hold 107 measured coordinates | 194 coordinates admitted, all exogenous: horizon 7 (153; bars 530–3 998, memory 8.5–22.2) and horizon 28 (41; bars 1 109–3 998, memory 27.3–32.7) |
| Two-sided | 8 cells validated, all exogenous | 352 coordinates: exogenous at horizons 7, 28 and 56 (271) and responsive at horizon 7 (81) |
| Price path | none | none |
| Families | not in the matrix; admitted on eligibility | no record can be written; every family `eligible_not_validated` |

Coordinate by coordinate (`tables_not_binding.md` §1–2), for one-sided use:

- **Nothing is admitted here where STAT-02's cell failed** (975 exogenous, 2 044 responsive and
  15 price-path coordinates, all refused).
- **30 of the 107 coordinates inside STAT-02's validated cells are refused here**, all as
  `blocked`: every coordinate of `exogenous|h28|bars500|tau32` (16) and of
  `exogenous|h90|bars3500|tau64` (7), and half of `exogenous|h28|bars1000|tau32` (7 of 14).
  A failed or incomplete design lies within an octave of them. STAT-02's cell ends at a grid
  line; this rule does not guess where between a failure and a success the boundary is.
- **117 coordinates are admitted here in cells STAT-02 called incomplete.** Those cells were
  blocked by a few simulations in which the classifier gave an exogenous rule the class
  `responsive`, or the reverse. Here such simulations are in the pooled rate of their design
  (183 exogenous and 1 199 responsive records are `minority` for one-sided use) and do not
  block. The designs around those coordinates are complete and pass in at least four worlds.

The causes, each a declared rule and none chosen on these numbers:

1. **Other-class simulations** (`DESIGN.md` S3–S4) — the difference in the third bullet.
2. **Bracketing instead of rounding** (D2–D5) — the second bullet; also, a trial must lie inside
   the hull of validated designs, so the lowest and highest measured memories are edges, not
   interiors.
3. **Evidence against counts at any number** (C4) and the **pooled design verdict** (S3):
   records `failed` for one-sided use are 40 exogenous and 403 responsive, against 26 and 298
   that fail on 2 000 simulations of their own.
4. **Exact horizon and four worlds for every class** (D1, D6); STAT-02 asked three worlds for
   price-path cells.
5. **Price-path rules**: 0 admitted in both. STAT-02: too few usable simulations and failures in
   `endo`. Here additionally the price-path designs of the single sections count as not measured
   by the candidate's statistic.
6. **Responsive rules, one-sided**: 0 in both. Two-sided, 81 coordinates at horizon 7 are
   admitted here that STAT-02's cells left incomplete (cause 1). This is the separate two-sided
   use and is **not** criterion (b).

**Families.** ICD-G needs the size of a family, one horizon and its class mix, and this layer
its tiers; `report.json` holds none of them, so the 56 family cells are in no measurement file.
The numbers criterion C3 reads are in `tables_not_binding.md` §4: of the 38 null cells with
2 000 searches 35 pass and 3 fail (`drift400|stressmap|rows700` 127 of 2 000, upper bound
7.505%; `garch|stressmap|rows700` 130; `endo|columns|rows2500` 131); the two `pricemix` cells
have 1 000 searches and are incomplete; the 16 power cells have 500. Five of the passing
slow-level cells admitted on average fewer than one member, which is why the admitted share is a
coordinate of the family cell (`DESIGN.md` §6.3).

## 6. What was not verified

- No real ICD-G file exists at BASE: the layer was run on fabricated files and on the converted
  STAT-02 report only. The first real file (STAT-03, STAT-05, VAL-01B) is the first real test of
  the interface, in particular of how a runner writes `bars`, `tau` and `protocol_commit`.
- No error rate was simulated and A1 and A2 were not tested; that needs a method runner.
- A matrix whose **counts** are edited consistently and whose hash is recomputed is a forged
  measurement and cannot be detected by the layer. The defence is the rebuild from the input
  files (`--check`) and their hashes in the matrix.
- Windows was not run. `git` or `patch` is needed for `PatchTest`; without both it is skipped.
- The wrapper swaps a registry entry and a ledger attribute for the duration of one call. It is
  a demonstration for one thread, not an integration.
- The fourteen existing tests the patch would change (`ENFORCEMENT.md` §5) were listed from
  their messages and not investigated further.

## 7. Disagreements and open questions

- **ICD-G/1 cannot carry what P5 requires.** It has no tier or batch-length field for families,
  one horizon per family and no sides. Reading A: those coordinates are mandatory, so no ICD-G/1
  file validates a family. Reading B: runners add `tier_mix`. The layer implements both at once
  (the key is optional; without it family admission is refused). The coordinator decides whether
  ICD-G changes.
- **`code_sha256` and `protocol_commit`** are not defined precisely by ICD-G / ICD-H. Here the
  commit must be a full 40-character id and the code hash must be recomputable by the engine for
  the adapter it runs.
- **The lookup takes a seventh argument**, `protocol_commit`, beyond the signature in the
  assignment, because P1 names the protocol commit as part of staleness. The six-argument call
  is refused.
- **PLAN-01 §4.5 and CORE-02 speak of a committed `admissibility.json` with cell → status.** This
  matrix has no grid of cells; a single-test "cell" is the octave around a trial. G1's "every
  admitted cell meets its criterion" reads here as: every measured coordinate the lookup admits
  has only complete, passing designs within an octave. The matrix lists those coordinates.
- **Owner question inherited from STAT-02** (may a member that follows returns be promoted on a
  two-sided family test): not decided here; the layer answers for the use it is asked about.
- Whether a refused reserve check should spend a look of the budget (`ENFORCEMENT.md` §4).
