# GEN-01C — Complete the GEN-01B hardening; protocol harness on a dry-run transport; detectable effect per owner theme

Read `COMMON.md` in this directory first. Priority P1. PLAN-01 §5.1 allows work on the
hypothesis grammar to proceed while the inference core is unsettled; nothing here waits for
STAT-03.

## Starting point

GEN-01B stopped at an incomplete checkpoint (`aa418b9`, contained in BASE) at the owner's
request. Its handoff `docs/lab/handoffs/GEN-01B.md` is your resume point; §3 lists what was
never verified and §4 lists what remains, in order. Do not repeat finished work.

Open against the GEN-01 acceptance criteria of PLAN-01:

- (a) every generated spec validates and every universe is enumerable and hashed: reported by
  GEN-01A, not re-verified after the GEN-01B changes of identity (`claim_id`, `structure_id`);
- (b) each owner theme has at least one universe with its minimum detectable effect stated:
  not attempted;
- (c) the harness runs end to end on the dry-run transport and reports the four measures with
  intervals: no harness exists;
- (d) the canary test of MEM-01 passes through the protocol: never run on a genuine pack;
- (e) the semantic-world design is documented: done in `docs/lab/results/gen01a/DESIGN.md`;
- (f) a cost model per thousand specs: given by GEN-01A on SEARCH-01's constants.

## Objective and milestones

- **M1 Property tests** (`tests/test_lab_gen01b.py`, new), exactly as planned in GEN-01B §4.1,
  drawing only from `W.rng("audit", s)` (namespace 122, stream 6): exact canonicalisation
  equals the reference semantics on every row, including ties, constant windows, gaps, late
  starts, non-positive values in positive series and 1e200; exact respellings share
  `structure_id` and rows; tie-equivalent pairs differ on some row and are never merged; a
  state and its complement are never merged and lower to different decision specs; changing
  any one of mechanism, control, transform, threshold, side, horizon, target kind, regime,
  comparator, decision, useful effect, refuter or rival changes the claim id; proposal and
  extension reviews are invariant under permutation and a quota of 1 drops nothing; the
  extension lifecycle (approval bound to the item hash, base identifiers unchanged under an
  extended version, hostile and malformed items never raise and never become executable).
  Every defect a property test finds becomes a recorded counterexample (C27 onwards) with a
  probe, in the style of `docs/lab/results/gen01b/counterexamples_*.json`, before it is fixed.
- **M2 Genuine memory context (criterion (d)).** Build a real ledger with the MEM-01 API, obtain
  the pack with `lab.memory.context_pack`, and show: the genuine non-empty pack passes
  `check_pack`; a canary planted in reserve-zone records and a canary planted in model text
  never reach the next prompt; forged packs (extra field, altered hash, recomputed digest),
  malformed, oversized and hostile inputs are refused. If `check_pack` rejects a legitimate
  value, that is a defect of yours to record and fix, fail-closed behaviour preserved.
- **M3 Audit record.** `docs/lab/results/gen01b/AUDIT.md`: one table C1–C26 and anything you
  added (counterexample, fix, record, test). Rebuild the artifacts
  (`python -m lab.gen01a --build docs/lab/results/gen01b`, then `--check`); `--intact
  docs/lab/results/gen01a` must still say `intact`. Re-verify criterion (a) on the rebuilt
  spaces. Full suite. This completes GEN-01B; commit and push before going on.
- **M4 Protocol harness on a dry-run transport (criterion (c)).** New module
  `lab/gen01c_harness.py` with `python -m lab.gen01c_harness --dry-run --report`. The transport
  replays recorded replies from files; there is no network code path at all in this task. The
  recorded replies are fixtures written by you to exercise the harness (valid, duplicate,
  redundant, invalid, hostile, belief-driven, contradicting the data). They are labelled as
  fixtures in every file and table: **rates measured on them are tests of the harness, not
  measurements of any language model.** The harness reports, with intervals, on the semantic
  worlds of GEN-01A (where names are decoupled from truth): validity rate, duplicate rate, the
  rate of proposals driven by prior belief instead of data, and discovery per unit cost against
  the programmatic baseline. The fourth needs an inference procedure, and none is accepted:
  take the procedure as an argument with the ICD-F shape of PLAN-01
  (`procedure(specs, series, ds, seed) -> {"promoted", "p_adj"}`), run it with the frozen B1
  reference only, and label every such number "diagnostic comparator, not accepted inference,
  to be re-measured after G1". Record in the handoff what R-11 (live transport plumbing,
  owner-launched) will need from the harness; do not build it.
- **M5 Detectable effect per owner theme (criterion (b)).** For each theme of PLAN-01 (trend
  confirmation, corrections within a trend, deep drawdowns, overheating, regime transition,
  risk) name at least one universe of the grammar, its size, and its minimum detectable effect
  at 80% power for sample lengths of 700, 1 200, 2 500 and 4 000 bars, for a single
  prespecified member and for the searched universe. Compute it with the analytic functions of
  `lab/conf01a.py` (import, do not copy) and SEARCH-01's size–effect table, and state for every
  number that it is a planning value that assumes a valid test of the stated kind, which does
  not exist yet for price-derived and return-responsive rules. Mark themes that cannot be
  tested at any plausible effect size.

M1–M3 are the priority and are a complete deliverable without M4–M5.

## Read

`docs/lab/handoffs/GEN-01B.md`, `GEN-01A.md`; `docs/lab/results/gen01a/DESIGN.md`;
`lab/gen01a*.py`, `lab/gen01b_extensions.py`, `tests/test_lab_gen01a.py`; PLAN-01 §4.2, §4.4
and the GEN-01 assignment in §7; `lab/memory.py` and `docs/lab/RESEARCH_MEMORY.md` (context
packs, canary); `lab/spaces.py`, `docs/lab/ADAPTIVE_SEARCH.md` §6 and the size–effect table;
`lab/conf01a.py` (function signatures) and `docs/lab/handoffs/CONF-01A.md` §5;
`lab/markets/b1_reference.py` and `lab/tournament.py` (ICD-F only).

## Owns

`lab/gen01a*.py`, `lab/gen01b_extensions.py`, `lab/gen01b_registry.json`, `lab/gen01c*.py`,
`tests/test_lab_gen01a.py`, `tests/test_lab_gen01b.py`, `tests/test_lab_gen01c*.py`,
`docs/lab/results/gen01b/` (add `AUDIT.md`, new counterexample records and rebuilt artifacts;
existing counterexample records and probes stay byte-identical),
`docs/lab/results/gen01c/`, `docs/lab/handoffs/GEN-01C.md`.

Read-only for you: `docs/lab/results/gen01a/`, `docs/lab/handoffs/GEN-01A.md`, `GEN-01B.md`
(write your status in `GEN-01C.md`), `lab/memory.py`, `lab/conf01a*.py`, the core. Namespace
122; stream 6 for M1, new streams from 7 for M4–M5, recorded in the handoff.

## Decisions that are not yours

Recorded as open in the GEN handoffs and left open: how a declared direction is treated by
inference (STAT-03), the unit multiplicity is charged on, complement and tie classes
(STAT-03/STAT-04), boolean states and conditions, feature arithmetic, new transforms, `<=`, a
realised-volatility target (CORE-02). Keep lowering to contract v1 plus `extensions`; do not
add contract fields. No extension is approved by you: approval is the owner's or the
coordinator's.

## Acceptance

(a) Every property of M1 is a test with random inputs from stream 6; all pass; every defect
    found on the way is a recorded counterexample.
(b) Criterion (d) of GEN-01 holds on a genuine MEM-01 pack, with the refusals of M2 shown.
(c) `--check` reports `artifacts match`, `--intact` reports `intact`, and criterion (a) of
    GEN-01 is re-verified on the rebuilt spaces.
(d) `python -m lab.gen01c_harness --dry-run --report` runs end to end and reports four measures
    with intervals, each labelled as required in M4.
(e) Each of the six themes has its table of M5 or an explicit "not testable" with the reason.
(f) Full suite at the baseline plus your tests; nothing outside "Owns" differs from BASE.

## Verification

    python -m unittest tests.test_lab_gen01a tests.test_lab_gen01b
    python -m lab.gen01a --check docs/lab/results/gen01b && python -m lab.gen01a --intact docs/lab/results/gen01a
    python -m lab.gen01c_harness --dry-run --report --out docs/lab/results/gen01c/harness.json
    python -m unittest discover -s tests

## Out of scope

Any live, paid or networked model call. Running a hypothesis on real data. An orchestrator.
Choosing or tuning an inference method. Core or contract edits. A second memory or ledger.
