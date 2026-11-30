# STAT-04 handoff — admission layer

Branch `dev/stat-04`, from BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f` (`integration/p1-prep`;
`git rev-parse HEAD` equalled BASE before the branch was created). Draft pull request #70 into
`integration/p1-prep`; not merged, not marked ready. Single agent, no subagents, no external
model call. Fabricated inputs and one committed synthetic result file (STAT-02's `report.json`)
only: no real data, nothing under `data/` read, no error rate simulated. Policy v6 stays active.

**No method is admitted by this task. With the evidence at BASE every lookup for real use is
refused.** Nothing here is evidence about a market.

Rules: `docs/lab/results/stat04/DESIGN.md`. Results and limits: `REPORT.md`. Enforcement and the
unapplied patch: `ENFORCEMENT.md`. This file is the status and the resume point.

## Status

| Milestone | State | Commit |
|---|---|---|
| M1 `DESIGN.md` and the ICD-G validator | done | `c401959` |
| M2 builder, single-test lookup, tests P1–P4, P6, P7 (the family code the builder needs is in this commit) | done | `333334f` |
| M3 family domain tests (P5), fabricated fixtures | done | `30231a0` |
| M4 enforcement demonstration (P8), wrapper, unapplied patch | done | `6986592` |
| M5 STAT-02 conversion exercise, report | done | `4b92f4b` |
| M5 this handoff | done | the commit that follows `4b92f4b` |

All five milestones are complete. The coordinator's review and the open questions below remain.

## Acceptance

| | Criterion | Numbers | |
|---|---|---|---|
| (a) | P1–P8 each have a property test with random or adversarial inputs; all pass | 77 tests in three modules (P1 15, P2 6, P3 5, P4 3, P5 13 of which one is the monotonicity of family evidence, P6 8, P7 5, P8 16, conversion 6), all pass | **met** |
| (b) | `DESIGN.md` committed before the first existing result file was parsed; no rule changed afterwards | `DESIGN.md` has one commit (`c401959`). `lab/stat04.py` last changed at `333334f`. The first result file, `report.json`, was opened after `30231a0`. No rule changed | **met** |
| (c) | The domain rule names its residual assumption and the measurement that would test it | A1 "no interior excess within an octave", five parts; test: interior probes on fresh seeds (`DESIGN.md` §5.4). A2 for families (§6.4) | **met** |
| (d) | Identical bytes on two runs | `ReproducibilityTest`: same bytes on rebuild, in any file order, under any file name; `--check` | **met** |
| (e) | Empty or missing matrix: every admission refused; P8 shows no promotion and no reserve verdict | `FailClosedTest`; `GuardTest` over twelve unusable bindings: promoted 0, every candidate held, `freeze` raises, reserve outcomes `inconclusive` / `denied` only; `PatchTest` on a patched copy | **met** |
| (f) | Nothing outside "Owns" differs from BASE | list below | **met** |

The criteria the matrix encodes are unchanged constants of `lab/stat04.py`: Wilson upper bound
≤ 7.5% per tail and |mean t| ≤ 0.1 on ≥ 2 000 eligible simulations (one-sided); the same bound for
the two-sided rate, kept as a separate use and never reported as criterion (b); families ≤ 7.5%
at 5% and ≤ 15% at 10% on ≥ 2 000 searches. A test pins them (126 of 2 000 passes, 127 fails).

## Files

| File | Role |
|---|---|
| `docs/lab/results/stat04/DESIGN.md` | Every rule from a measurement file to an admission; residual assumptions; runner requirements |
| `lab/stat04.py` | ICD-G validator, builder, `admission`, `family_admission`, `admit_trial`, `admit_family`, `family_coords`, command line with `--build --out --assess --check` |
| `lab/stat04_enforce.py` | `Binding`, `Guard` (wrapper around the unmodified engine), `decision_admission`, `refusal`, `reserve_gate` (what the patch calls), `--demo` |
| `docs/lab/results/stat04/enforcement.patch`, `ENFORCEMENT.md` | Unapplied patch of `lab/campaign.py` and `lab/engine.py` (9 lines added, 1 removed), its description, the 14 existing tests it would change |
| `lab/stat04_fixtures.py`, `docs/lab/results/stat04/fixtures/` | Fabricated ICD-G files; they say so in their method id |
| `lab/stat04_convert.py`, `docs/lab/results/stat04/stat02_exercise/` | Converter of STAT-02's `report.json`, seven converted files, notes, assessment and comparison tables. Not binding |
| `docs/lab/results/stat04/REPORT.md` | Properties, acceptance, the exercise, limits, disagreements |
| `tests/test_lab_stat04.py`, `tests/test_lab_stat04_enforce.py`, `tests/test_lab_stat04_convert.py` | 55 + 16 + 6 tests |

Result files that feed tables carry the producing code: `stat02_exercise/*.md` name the matrix
hash `72c912fd50ad1bd9fc3e1e3f1d54aea87cbd14fdd3abe168a0c962c37adf3eb5` and the builder hash
`b944a8dba11dac5241c24a58b14968533948c679bd1bca565fd639de699ad898` (`lab/stat04.py` at `333334f`).
The matrix itself (4.7 MB) is not committed; `tests/test_lab_stat04_convert.py` rebuilds it and
compares the committed tables byte for byte.

## Seeds

Namespace 125, `numpy.random.default_rng([125, stream, seed])`, for fabricated test inputs only.
All inside the test block 0–999 999; nothing drawn from the tuning block or the reporting block;
no rate estimated. Used, and now spent:

| Stream | Seeds |
|---|---|
| 0 validator | 0–399; 10 000–10 059 |
| 1 builder and lookup | 0–11; 77 |
| 2 monotonicity | 0–29; 1 000–1 029 |
| 3 family | 0–39 |
| 4 fixtures | 1 |
| 5 enforcement | 0–23 |

The enforcement tests and demonstrations build the dataset `lab.worlds.make_world("linear", 7,
2000, 0.2)` (namespace 1, the fixture of `tests/test_lab_engine.py`) and run the engine on it.
They report words and counts; no rate is estimated. STAT-02's reporting seeds (namespace 121) were
not drawn: only its committed `report.json` was read.

## Commands, results, runtimes (two cores)

| Command | Result |
|---|---|
| `python -m unittest discover -s tests` at BASE, before any change | 970 tests, 2 failures, 1 skipped; 235 s |
| `python -m unittest discover -s tests` at `4b92f4b` | **1 047 tests, 2 failures, 1 skipped; 271 s.** The failures are the two of `COMMON.md` §2 (`test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided`, `test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`); the skip is `test_lab_adaptive.GuidanceTest.test_committed_results_were_produced_by_this_code`. Baseline preserved; the 77 added tests pass |
| `python -m unittest tests.test_lab_stat04` | 77 tests, OK; 33 s (runs all three STAT-04 modules) |
| `python -m lab.stat04 --build docs/lab/results/stat04/fixtures/*.json --out /tmp/matrix.json --assess /tmp/assess.md` | `status: built`, exit 0, matrix `2e5a3698…0b4e`; under 1 s |
| `python -m lab.stat04_enforce --demo base` | promoted 1, reserve `replicated` (the engine at BASE, no matrix anywhere); 1 s |
| `python -m lab.stat04_enforce --demo guard` | promoted 0, held 4 (`inference not admitted or admission missing`), reserve `inconclusive`; 1 s |
| `python -m lab.stat04_enforce --demo guard_fabricated` | promoted 1, reserve `replicated` (positive control, invented matrix); 2 s |
| `python -m lab.stat04_convert docs/lab/results/stat02/report.json --out-dir docs/lab/results/stat04/stat02_exercise --stat02-matrix docs/lab/results/stat02/admissibility.json` | 7 files, 4 891 records, matrix `72c912fd…f3eb5` built; about 5 s |
| `python -m unittest discover -s tests` on a full copy with `enforcement.patch` applied | 1 037 tests, 18 failures, 5 errors, 1 skipped; 266 s (`ENFORCEMENT.md` §5) |

Environment: Python 3.12.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0 and
**pandas 3.1.2** (`requirements.txt` allows `pandas>=2.0,<4`; `COMMON.md` names 3.1.1). The
workspace had only `requirements.txt` installed; `pip install -r requirements-lab.txt` was run
once. No dependency was added or changed in the repository.

Interrupted runs: the first run of the M2 property tests hit the ten-minute tool limit and was
killed. The cause was a test that rebuilt a matrix for every lookup; it was fixed and the tests
were rerun. No reporting seed was involved (this task has none).

## The conversion exercise in numbers (not binding)

| | STAT-02 matrix | This builder on the converted files |
|---|---|---|
| One-sided | 8 cells, all exogenous, holding 107 measured coordinates | 194 measured coordinates admitted, all exogenous (horizon 7: 153; horizon 28: 41) |
| Of those 107 | | 77 admitted, 30 refused as `blocked` |
| In cells STAT-02 failed | | 0 admitted (3 034 coordinates refused) |
| In cells STAT-02 called incomplete | | 117 admitted |
| Two-sided | 8 cells | 352 coordinates (exogenous 271, responsive 81) |
| Price path | 0 | 0 |
| Families | not in the matrix | none can be written; 38 null cells with 2 000 searches: 35 pass C3, 3 fail |

Reasons and details: `REPORT.md` §5.

## Not verified

- No real ICD-G file exists at BASE; the layer ran on fabricated files and on the converted
  STAT-02 report. The first file of STAT-03, STAT-05 or VAL-01B is the first real interface test.
- A1 and A2 were not tested: that needs a method runner and fresh seeds.
- A matrix whose counts are edited consistently with a recomputed hash is a forged measurement;
  the defence is the rebuild from the inputs (`--check`).
- Windows was not run. `PatchTest` needs `git` or `patch`.
- The 14 existing tests the patch changes were read from their messages only.

## Deviations

From the assignment:

1. `admission(...)` takes a seventh argument, `protocol_commit`. P1 names it as part of
   staleness and the six arguments of the deliverable cannot carry it. A call without it is
   refused. `family_admission` likewise.
2. The family judging code was committed with M2, because the builder needs it for any file
   that holds family records; its property tests came with M3.
3. `report.json` was first opened after M3 and before the M4 commit (while a test run of the
   patched copy was in progress), not after M4. `lab/stat04.py` and `DESIGN.md` were already
   committed and have not changed since.
4. Files read beyond the "Read" list, each for a concrete question: `lab/campaign.py` `decide`
   (`Engine.decide` delegates to it) and commit `352506a`; signatures in `lab/evaluate.py`,
   `lab/canonical.py`, `lab/policy.py`, `lab/ledger.py`, `lab/search.py`, `lab/worlds.py`; the
   scaffolding of `tests/test_lab_engine.py` and `tests/test_lab_memory.py`; `lab/stat02_run.py`
   (field layout of `report.json`); `STAT-03.md` "Measurement design" and items 2–6, the P1
   `README.md`, and the lines of `STAT-05.md` and `VAL-01B.md` that mention ICD-G.
5. The matrix has no grid of cells. A single-test "cell" is the octave around a trial, and the
   matrix lists the lookup at every measured coordinate (`REPORT.md` §7).

From `DESIGN.md`: no rule changed. §11 was a plan and said the patch would call the lookup
"inside `Engine.decide`"; the patch puts the call in `lab.campaign.decide`, which `Engine.decide`
delegates to and which other callers use directly, so that no path bypasses it.

## Assumptions

- A record's `tau` is the mean memory of its eligible simulations, and all class records of one
  design carry the same `horizon` and `bars`.
- `true_null`, the counts and the freshness of the seeds in a file are as declared. The layer
  cannot check them.
- The class is the one the engine can observe (`class_assigned`); `class_true` is reported only.
- For the engine's present statistic the classes are those of `lab.stat02.classify`.

## Defects noticed in files this task does not own (not fixed)

- `lab/stat02_engine.py` has no `METHOD_ID` and its `single_test` returns no `coords`, although
  ICD-H says the adapters share its call shapes. Reproduction: `import lab.stat02_engine as E;
  hasattr(E, "METHOD_ID")` is `False`. A STAT-02 trial therefore cannot be looked up through
  `admit_trial` without a small adapter.
- `report.json` of STAT-02 holds no sum of squared t per class, no family size, class mix or
  tiers, so it cannot be converted to ICD-G without the gaps listed in
  `stat02_exercise/conversion_notes.json`.

## Requests and open questions

To the coordinator (also in the pull request):

1. **ICD-G has no tier or batch-length field for families**, which P5 requires. Reading A: the
   coordinate is mandatory and no ICD-G/1 file validates a family. Reading B: runners add
   `tier_mix`. The layer implements both: the key is optional and without it family admission is
   refused. ICD-G is frozen, so runners should not add it without the coordinator's word.
2. **Definition of `code_sha256`**, so that the engine can recompute it for the adapter it runs
   (proposal: a function in the adapter).
3. **`protocol_commit` as a full 40-character id.**
4. **`bars` shared by the class records of a design; `tau` a mean.** If a runner writes
   class-specific means of `bars`, its minority records become separate short designs and block.
5. **Family records carry one `horizon` and no sides.** Families of mixed horizon are refused;
   the sides of the member tests are part of residual assumption A2.
6. Where the accepted matrix lives, who may replace it, and that `lab/policy.py` must list
   `stat04.py`, `stat04_enforce.py` and the matrix (`ENFORCEMENT.md` §4).

To STAT-03, STAT-05, VAL-01B (through the coordinator): `DESIGN.md` §10 is what a runner must
write; §5.3 is the coverage a claim needs (designs on all four sides within an octave, in four
null worlds, at every horizon to be used, each with ≥ 2 000 eligible simulations).

To the owner: nothing new. The question inherited from STAT-02 (may a member that follows
returns be promoted on a two-sided family test) is untouched; the layer answers for the use it
is asked about and never upgrades one use to the other.

## Next step

The coordinator reviews this branch by PLAN-01 §8.3 and decides questions 1–5, because they fix
what the runners write. When a method's first ICD-G file exists, build it with
`python -m lab.stat04 --build <files> --out <matrix> --assess <table>` and read the refusals: an
unexpected `matrix_void` is an interface mismatch to settle before any acceptance run. For the
acceptance run on namespace 130 the protocol commit must exist before the seeds are drawn, the
matrix is built from that run's file together with VAL-01B's (which can only refuse), and the
engine is given a `Binding` to that matrix only after `enforcement.patch`, or CORE-02's version
of it, is applied.

## `git diff --name-only 95514f61bb82d6013dbfe18a4655c6a8d494901f..HEAD`

    docs/lab/handoffs/STAT-04.md
    docs/lab/results/stat04/DESIGN.md
    docs/lab/results/stat04/ENFORCEMENT.md
    docs/lab/results/stat04/REPORT.md
    docs/lab/results/stat04/enforcement.patch
    docs/lab/results/stat04/fixtures/README.md
    docs/lab/results/stat04/fixtures/fabricated_foreign.json
    docs/lab/results/stat04/fixtures/fabricated_main.json
    docs/lab/results/stat04/stat02_exercise/assessment_not_binding.md
    docs/lab/results/stat04/stat02_exercise/conversion_notes.json
    docs/lab/results/stat04/stat02_exercise/stat02_flip.json
    docs/lab/results/stat04/stat02_exercise/stat02_flip_endo.json
    docs/lab/results/stat04/stat02_exercise/stat02_flip_lab.json
    docs/lab/results/stat04/stat02_exercise/stat02_flip_market.json
    docs/lab/results/stat04/stat02_exercise/stat02_map.json
    docs/lab/results/stat04/stat02_exercise/stat02_map_market.json
    docs/lab/results/stat04/stat02_exercise/stat02_map_weak.json
    docs/lab/results/stat04/stat02_exercise/tables_not_binding.md
    lab/stat04.py
    lab/stat04_convert.py
    lab/stat04_enforce.py
    lab/stat04_fixtures.py
    tests/test_lab_stat04.py
    tests/test_lab_stat04_convert.py
    tests/test_lab_stat04_enforce.py

Only paths this task owns.
