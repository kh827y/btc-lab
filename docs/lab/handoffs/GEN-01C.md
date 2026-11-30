# GEN-01C handoff

Completion of the GEN-01B hardening (M1-M3), then a dry-run protocol harness (M4) and the
detectable effect per owner theme (M5). Synthetic only: no model was called, no market data
were read, nothing under `data/` was read, no inference method was chosen or tuned, and nothing
here is market evidence or GEN-01 acceptance.

- Task: GEN-01C (P1 batch). Branch `dev/gen-01c`. Draft pull request #75 into
  `integration/p1-prep`; not merged, not marked ready, auto-merge off.
- BASE: `95514f61bb82d6013dbfe18a4655c6a8d494901f`, checked with `git rev-parse HEAD` after
  checkout.
- Environment: Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, statsmodels 0.15.0,
  arch 9.0.0 (`pip install -r requirements-lab.txt`; the workspace came with
  `requirements.txt` only). Linux, 2 cores.
- Resume point of GEN-01B: its handoff §3-§4. Nothing finished there was repeated.

## 1. Milestones

| Milestone | Commit | Content |
|---|---|---|
| record | `5d6d7917` then `62b558ea` | `probe_m2.py` and `counterexamples_m2.json`: C27-C38 on an unchanged worktree of BASE, before any fix |
| M1 | `ae399da9` | `tests/test_lab_gen01b.py` without the context, space and record classes; fixes C27-C31, C33, C34, C37, C38 |
| M2 | `f9752e33` | `ContextTest`; fixes C35, C36 |
| M3 | the commit that adds this file | `AUDIT.md`, rebuilt artifacts, `SpaceTest`, `RecordTest`, header of `tests/test_lab_gen01a.py`, this handoff |
| M4 | not started | dry-run protocol harness |
| M5 | not started | detectable effect per owner theme |

M1 and M2 were each checked out alone in a worktree and tested before M3 was committed
(§5).

## 2. Acceptance criteria of the assignment

| | Criterion | State | Numbers |
|---|---|---|---|
| (a) | Every property of M1 is a test with random inputs from stream 6; all pass; every defect found on the way is a recorded counterexample | **met** | 35 tests in `tests/test_lab_gen01b.py`, all pass; 12 counterexamples C27-C38 recorded before the fix, 11 fixed, C32 recorded and left open (AUDIT §4) |
| (b) | Criterion (d) of GEN-01 holds on a genuine MEM-01 pack, with the refusals of M2 shown | **met** | 8 ledgers; 0 of 8 packs and 0 of 8 next prompts carry any of 14 or more canaries each; every forged, malformed, oversized and hostile pack refused (more than 500 hostile ones) |
| (c) | `--check` reports `artifacts match`, `--intact` reports `intact`, criterion (a) of GEN-01 re-verified on the rebuilt spaces | **met** | both commands; 14 spaces, 7 508 members, 5 078 specs, every one validates, every space hashed and enumerated twice to the same hash |
| (d) | `python -m lab.gen01c_harness --dry-run --report` runs end to end with four labelled measures | **not met**: not started | |
| (e) | Each of the six themes has its table of M5 or an explicit "not testable" | **not met**: not started | |
| (f) | Full suite at the baseline plus own tests; nothing outside "Owns" differs from BASE | **met** at M3 | 1005 tests = 970 + 35; the same 2 failures, 1 skip; §10 lists owned paths only |

GEN-01 criteria of PLAN-01 as the assignment lists them: (a) re-verified here; (b) open (M5);
(c) open (M4); (d) shown here on genuine packs; (e) and (f) as GEN-01A left them. None of this
is acceptance of GEN-01.

## 3. What was found (detail in `docs/lab/results/gen01b/AUDIT.md`)

Twelve counterexamples against the checkpoint in BASE:

- One computation, two identities: C27 (De Morgan on bounds of one feature), C29 (minus zero
  in a clip), C30 (thresholds inside one step of a sign; the negation of a comparison on a
  sign), C32 (thresholds inside one step of a rank: **recorded, not changed**).
- A constant not reported: C28 (two clips that do not overlap).
- A false link: C31 (states that hold only on ties were `tie_equivalent` across unrelated
  quantities).
- Exceptions on valid or hostile input: C33 (`TypeError` in the review of a pack, reachable
  from a model reply), C34 (`LowerError` from `status`), C36 (`RecursionError` from
  `check_pack`), C37 (`ZeroDivisionError` from `canonical`, reachable from a model reply),
  C38 (`KeyError` from a dangling definition, reachable from a model reply).
- A legitimate value refused: C35 (a hundred valid trials are longer than the byte bound of a
  pack, so a long ledger had no prompt). Fixed by asking MEM-01 for fewer, more recent trials;
  the bound and the fail-closed check are unchanged.

`check_pack`'s token pattern rejects no legitimate value: dataset identifiers and column names
are narrower patterns in `lab.spec`, every other string in a pack is from a closed vocabulary
or a hash, and a pack with a 64-character dataset identifier and a 32-character column passes.

## 4. Files

Changed (all owned): `lab/gen01a_grammar.py` (`simplify_chain`, `_constant`, `_Canon.__init__`,
`_Canon.threshold`, `_Canon.negate`, `_Canon.join`), `lab/gen01a_redundancy.py` (`keys`),
`lab/gen01a_proposal.py` (`check_pack`, `context`), `lab/gen01b_extensions.py` (`_uses`,
`_order`, `review`, `status`), `lab/gen01a.py` (`audit`, new `_third_round`),
`tests/test_lab_gen01a.py` (docstring only).

Added: `tests/test_lab_gen01b.py`; `docs/lab/results/gen01b/probe_m2.py`,
`counterexamples_m2.json`, `AUDIT.md`; this file.

Regenerated by `--build`: `docs/lab/results/gen01b/counterexamples_revised.json` and
`MANIFEST.json`. Every other artifact of `gen01b/` is byte-identical to BASE, as are
`counterexamples_original.json`, `counterexamples_m1.json`, `probe_original.py`,
`probe_m1.py` and everything under `docs/lab/results/gen01a/`.

No function, record kind, field or file was removed or renamed. No contract field was added
and no extension is approved.

## 5. Commands, results, runtimes

| Command | Where | Result |
|---|---|---|
| `python -m unittest discover -s tests` | BASE `95514f6` | 970 tests, 2 failures, 1 skipped, 165 s: the three of COMMON §2 |
| `PYTHONPATH=<worktree of 95514f6> python docs/lab/results/gen01b/probe_m2.py` | BASE code | `counterexamples_m2.json` (C27-C38) |
| `python -m unittest tests.test_lab_gen01a tests.test_lab_gen01b` | worktree at `ae399da` (M1) | 72 tests, OK, 73 s |
| same | worktree at `f9752e3` (M2) | 76 tests, OK, 76 s |
| `python -m lab.gen01a --check docs/lab/results/gen01b` | both worktrees | `artifacts match` |
| `python -m lab.gen01a --build docs/lab/results/gen01b` | M3 tree | 25 artifacts written; only `counterexamples_revised.json` and `MANIFEST.json` differ from BASE |
| `python -m lab.gen01a --check docs/lab/results/gen01b` | M3 tree | `artifacts match` |
| `python -m lab.gen01a --intact docs/lab/results/gen01a` | M3 tree | `intact` |
| `python -m unittest tests.test_lab_gen01a tests.test_lab_gen01b` | M3 tree | 79 tests, OK, 94 s |
| `python -m unittest discover -s tests` | M3 tree | 1005 tests (970 + the 35 of `tests/test_lab_gen01b.py`), **the same 2 failures and no other**, 1 skipped, 242 s |

The two failures and the skip are the three named in COMMON §2
(`test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided`,
`test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`;
skip `test_lab_adaptive.GuidanceTest.test_committed_results_were_produced_by_this_code`).
They were not touched. The 35 new tests take about 60 s of the 242.

## 6. Seeds

Namespace 122, `numpy.random.default_rng([122, stream, seed])`.

Stream 6 (`audit`), all in the test and development block 0-999 999, all spent:

| Range | Use |
|---|---|
| 0-399 | canonical form against the reference |
| 1000-1999 | exact respellings |
| 2000-2119 | tie pairs; 2000-2049 also the ties-only and rank-step checks |
| 3000-3059 | complements |
| 4000-4059 | claims; 4000-4039 also the sign, clip and earlier-counterexample checks |
| 5000-5039 | proposal replies |
| 6000-6039 | extension packs |
| 7000-7023 | lifecycle |
| 8000-8011 | hostile values |
| 9000-9007 | context: canaries, hostile packs |
| 100 000-107 999 | development scans of the respelling property (in no committed test); C28 and C29 were found here |

Streams 0-5 (worlds of `lab.gen01a_worlds`, fixture block 0-99): fixture seeds 40-49, used by
`ContextTest`, `SignTest`, `LifecycleTest` and by the long ledger of `probe_m2.py` (seed 49).
GEN-01A and GEN-01B used fixture seeds 0-39 and latent seed 51.

No tune or report block was drawn from. Streams from 7 are reserved for M4-M5 and are
declared in `docs/lab/results/gen01c/` before their first draw.

## 7. Not verified

- Windows and other Python versions.
- The property tests cover the documented rules on random inputs; they are not a proof that
  no two spellings of one computation keep two identities (C32 is one that does).
- Impossible-state detection is still sound and not complete (AUDIT §4).
- No promotion occurred in the eight ledgers of `ContextTest` on the present inference path,
  so the branch that freezes a candidate and makes a real reserve check did not run there;
  the reserve-zone records in those ledgers are a forged access record and a real trial on
  the protected view, as in MEM-01's own acceptance worlds.
- M4 and M5.

## 8. Deviations and assumptions

- `lab.gen01a.audit()` runs `docs/lab/results/gen01b/probe_m2.py` as committed instead of
  writing its probes again, so that the record of the checkpoint and the record of the present
  code answer the same questions. A build therefore needs that file in the checkout.
- The first record of round three (`5d6d791`) was replaced once (`62b558e`), still on the
  unchanged checkpoint: two values depended on the platform. Both commits precede every fix.
- The ledgers of M2 are built with the public API of the core (`lab.access`, `lab.engine`,
  `lab.ledger`, `lab.campaign`, `lab.memory`), the way MEM-01's own acceptance worlds are; no
  helper of another task's test file is copied or imported.
- C35 keeps the byte bound and shows fewer trials; whether the bound itself (120 000 bytes,
  100 trials) is right for a live prompt is a budget question for R-11.

## 9. Open items and requests

1. **C32** (rank steps): the coordinator's decision whether canonical thresholds of a rank
   become the end of their step. It would move the identity of every rank member.
2. Defects in files not owned: none found.
3. For STAT-03/STAT-04, as before: the declared direction, the unit multiplicity is charged
   on, complement and tie classes. For CORE-02: boolean states and conditions, feature
   arithmetic, new transforms, `<=`, a realised-volatility target. Nothing here decides them.

## 10. `git diff --name-only BASE..HEAD`

At the M3 commit (BASE = `95514f6`); only owned paths:

    docs/lab/handoffs/GEN-01C.md
    docs/lab/results/gen01b/AUDIT.md
    docs/lab/results/gen01b/MANIFEST.json
    docs/lab/results/gen01b/counterexamples_m2.json
    docs/lab/results/gen01b/counterexamples_revised.json
    docs/lab/results/gen01b/probe_m2.py
    lab/gen01a.py
    lab/gen01a_grammar.py
    lab/gen01a_proposal.py
    lab/gen01a_redundancy.py
    lab/gen01b_extensions.py
    tests/test_lab_gen01a.py
    tests/test_lab_gen01b.py

## 11. Next step

M4: `lab/gen01c_harness.py` with a transport that replays recorded fixture replies from
files, the four measures with Wilson intervals on the semantic worlds of GEN-01A, the frozen
B1 reference as the only procedure and labelled as a diagnostic comparator, and seed blocks of
streams from 7 declared in `docs/lab/results/gen01c/` before the first draw. Then M5.
