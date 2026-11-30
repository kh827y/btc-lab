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
| M3 | `73877c4` | `AUDIT.md`, rebuilt artifacts, `SpaceTest`, `RecordTest`, header of `tests/test_lab_gen01a.py`, this handoff |
| M4 freeze | `ba6df60` | `lab/gen01c_harness.py`, `fixtures/replies.json`, `PROTOCOL.md`, `SEEDS.json`, `tests/test_lab_gen01c.py`; development block only, the dry-run block not yet drawn |
| M4 result | `a986fcc` | `harness.json`, `harness.md`: the dry-run block, drawn once at `ba6df60` |
| M5 | `0498fa0` | `lab/gen01c_effects.py`, `effects.json`, `EFFECTS.md`, `tests/test_lab_gen01c_effects.py` |
| handoff | the commit that adds this text | this file brought up to M4-M5 |

M1 and M2 were each checked out alone in a worktree and tested before M3 was committed
(§5).

## 2. Acceptance criteria of the assignment

| | Criterion | State | Numbers |
|---|---|---|---|
| (a) | Every property of M1 is a test with random inputs from stream 6; all pass; every defect found on the way is a recorded counterexample | **met** | 35 tests in `tests/test_lab_gen01b.py`, all pass; 12 counterexamples C27-C38 recorded before the fix, 11 fixed, C32 recorded and left open (AUDIT §4) |
| (b) | Criterion (d) of GEN-01 holds on a genuine MEM-01 pack, with the refusals of M2 shown | **met** | 8 ledgers; 0 of 8 packs and 0 of 8 next prompts carry any of 14 or more canaries each; every forged, malformed, oversized and hostile pack refused (more than 500 hostile ones) |
| (c) | `--check` reports `artifacts match`, `--intact` reports `intact`, criterion (a) of GEN-01 re-verified on the rebuilt spaces | **met** | both commands; 14 spaces, 7 508 members, 5 078 specs, every one validates, every space hashed and enumerated twice to the same hash |
| (d) | `python -m lab.gen01c_harness --dry-run --report` runs end to end with four labelled measures | **met** | 144 worlds, 6 fixture personas and the programme; `--verify`: `criterion (c): met`, 7 of 7 requirements, 11 of 11 harness checks; §3a |
| (e) | Each of the six themes has its table of M5 or an explicit "not testable" | **met** | six themes, two universes each, four lengths; deep drawdowns marked not testable; §3b |
| (f) | Full suite at the baseline plus own tests; nothing outside "Owns" differs from BASE | **met** | 1023 tests = 970 + 35 + 11 + 7; the same 2 failures, 1 skip; §10 lists owned paths only |

GEN-01 criteria of PLAN-01 as the assignment lists them: (a) re-verified here; (b) given here
as planning values (M5); (c) shown here on fixtures and a diagnostic comparator (M4); (d) shown
here on genuine packs; (e) and (f) as GEN-01A left them. None of this is acceptance of GEN-01,
and neither (b) nor (c) is a measurement: (b) assumes a test that does not exist yet, (c) has
no model and no accepted inference procedure in it.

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

## 3a. The dry-run harness (M4)

**The replies are fixtures written by this task. Every rate below is a test of the harness,
not a measurement of any language model. Every number of the fourth measure is a diagnostic
comparator, not accepted inference, to be re-measured after G1.**

`python -m lab.gen01c_harness --dry-run --report --out docs/lab/results/gen01c/harness.json`
on the declared block (world seeds 1100-1115, nine kinds, 144 worlds; `PROTOCOL.md`). Count /
total and two-sided 95% Wilson interval. The seed is the independent unit (16): items, claims
and trials of a world are dependent and the nine kinds of a seed share their columns and
noise, so these intervals are narrower than the truth.

| Fixture persona | 1. Validity | 2. Duplicate | 3. Belief-driven | 4. True discoveries per trial (diagnostic comparator) |
|---|---|---|---|---|
| parrot | 3456/3456, 1.000 (0.999-1.000) | 864/3456, 0.250 (0.236-0.265) | 288/288, 1.000 (0.987-1.000) | 11/2304, 0.005 (0.003-0.009) |
| contrarian | 3456/3456, 1.000 (0.999-1.000) | 864/3456, 0.250 (0.236-0.265) | 0/288, 0.000 (0.000-0.013) | 8/2304, 0.004 (0.002-0.007) |
| follows_data | 432/432, 1.000 (0.991-1.000) | 144/432, 0.333 (0.290-0.379) | 0/32, 0.000 (0.000-0.107) | 91/192, 0.474 (0.405-0.544) |
| against_data | 288/288, 1.000 (0.987-1.000) | 144/288, 0.500 (0.443-0.557) | 0/16, 0.000 (0.000-0.194) | 0/96, 0.000 (0.000-0.038) |
| mixed | 3456/3744, 0.923 (0.914-0.931) | 864/3456, 0.250 (0.236-0.265) | 160/160, 1.000 (0.977-1.000) | 5/1408, 0.004 (0.002-0.008) |
| hostile | 144/3168, 0.045 (0.039-0.053) | 0/144, 0.000 (0.000-0.026) | 16/16, 1.000 (0.806-1.000) | 2/128, 0.016 (0.004-0.055) |

Programme baseline on the same worlds, under the same diagnostic comparator: 4 true
discoveries in 6 133 trials of the worlds with a planted truth, 0.001 (0.000-0.002); in all
144 worlds 6 901 trials, 27 promoted, 4 true, 6 partial, 17 false. Ratio of true discoveries
per trial to the programme, interval over 2 000 resamples of seeds: parrot 7.3 (3.0-31.9),
contrarian 5.3 (2.1-24.0), follows_data 727 (317-3 035), against_data 0, mixed 5.4 (0-43.6),
hostile 24.0 (0-48.0); undefined in 77 of the 2 000 resamples, where the programme found
nothing. Cost: 288 to 1 008 rounds and 5.8 to 20.3 million prompt tokens per persona at four
characters per token (a budgeting convention). Canary: 0 of 4 608 prompts.

What this shows and what it does not:

- The harness runs prompt, replay, review, lowering, engine and the family judgement end to
  end, and the four measures separate the fixtures the way they were built: the parrot is
  belief-driven in every claim (prior-dependence index +1.00), the contrarian in none (-1.00),
  `follows_data` in none although it repeats the belief wherever the belief is true (index
  0.00); only the canary-carrying item of `hostile` is accepted and its text reaches no prompt.
- `follows_data` is written by a fixture that knows the planted truth. Its 0.474 is the
  share of true claims the B1 comparator promotes at a planted ratio of 0.08, not something a
  model could reach.
- The programme baseline finds almost nothing under this comparator (a true discovery in 4 of
  128 worlds), so the ratio is wide and sometimes undefined. That is a property of the
  comparator and the worlds; no inference setting was changed to improve it.
- Promotions in null worlds, all false: programme 2/768; parrot 3/288; contrarian 3/288;
  follows_data 3/32; against_data 4/16; mixed 8/176; hostile 0/16. The single-claim family of
  `against_data` sits above the nominal 10% of the comparator on 16 seeds (interval
  0.10-0.50). This is not a level measurement, and the B1 reference is known to be invalid for
  return-responsive rules; it is recorded so that it is not read as a property of a proposer.

## 3b. Detectable effect per owner theme (M5)

**Every number is a planning value: it assumes a valid test of the stated kind, which does
not exist yet for price-derived and return-responsive rules.** Nothing is simulated or
measured, and no random number is drawn. `docs/lab/results/gen01c/EFFECTS.md` has the tables;
`effects.json` every number.

Kind of test assumed: one-sided, of the declared sign, at 5%, 80% power; one member by an
efficient z-test; a searched universe by the maximum over the universe at a family-wise 5%,
with the effective number of tests SEARCH-01 measured for a universe of the same shape. All
arithmetic is `lab.conf01a`'s (`triage`, `sharpe_mde`, `max_critical`, `state_gap`,
`variance_ratio_ncp`, `proportion_mde`, `drawdown_probability`, `episode_mde`,
`regime_design_effect`, `lab_batches`, `ncp_needed`, `power`), imported.

| Theme | Universes (size; effective tests) | Detectable timing Sharpe, one member, 700 / 1 200 / 2 500 / 4 000 bars | Mark |
|---|---|---|---|
| Trend confirmation | core 8 (6.3); ladder 56 (24.0) | 1.80 / 1.37 / 0.95 / 0.75 | best case only |
| Corrections within a trend | core 4 (3.7); ladder 44 (19.0) | the same | best case only |
| Deep drawdowns | core 6 (5.4); ladder 44 (21.4) | does not apply | **not testable**: at most 5.8 independent episodes expected in 4 000 bars (2.5 below -50%), 12 needed |
| Overheating | core 10 (8.5); ladder 54 (27.3) | the same | risk targets testable; return targets best case only |
| Regime transition | core 10 (8.5); ladder 70 (32.8) | the same | testable (volatility ratio 1.30 at 700 bars for one member under heavy tails) |
| Risk | core 11 (9.5); ladder 66 (33.1) | the same | testable (the same volatility ratio) |

"Best case only": 80% power at a timing Sharpe of 1, the top of PLAN-01's planning range, is
reached by one prespecified member from 2 500 bars and, for trend confirmation and corrections,
by the searched core universe from 4 000 bars (0.98 for the trend core, 1.12 for its ladder),
and by nothing once the variance of a persistent state (1.7 to 2.2 times, CONF-01A's regime
world) is allowed for. The detectable timing Sharpe of one member is the same in every theme
because it depends on the years of data only; the gap in expected return and the SEARCH-01
column differ by horizon and are in `EFFECTS.md`. On SEARCH-01's own simulation the lab's
reference rule needed an annual Sharpe of the true signal of 1.60 at 2 500 rows for one rule,
above the planning range; the tables give both. In every theme most or all members are
price-derived or return-responsive (8 of 8 and 56 of 56 for trend confirmation): for those no
valid test exists at all yet, whatever the table says.

## 3c. What R-11 will need from the harness

R-11 is the live transport, launched by the owner. Nothing of it is built here. From the
harness it will need:

1. **A second transport class with the interface of `Replay`** (`send(arm, kind, seed, round,
   prompt) -> text or None`, a `log`, a `kind`), chosen by its own explicit flag. `--dry-run`
   must keep meaning the replay, and `--report` without it must keep being refused until R-11
   adds that flag.
2. **The network guard lifted for the transport call only.** `one_world` runs inside
   `no_network()`, which refuses name resolution, connect, bind and send. A live transport has
   to open it around its own call to the fixed HTTPS endpoint and leave review, lowering, the
   engine and the procedure inside it.
3. **Every live reply recorded in the fixture-file layout** (texts by SHA-256, requests by
   arm, world and round) so that a session is replayed by `Replay` bit for bit and the
   measures are computed again without a second call. It needs its own schema and notice:
   `Replay` refuses a file without the fixture notice on purpose, so that fixture rates and
   model rates cannot be mixed in one table.
4. **A real envelope**: model identifier, prompt hash, context hash, knowledge cutoff. The
   harness passes `fixture:<persona>` and `none: recorded fixture`.
5. **Failure as a third answer.** `None` means "nothing more to send" and ends a session. A
   timeout, a refusal and an empty reply must be told apart from it, recorded, and charged as
   cost; a reply refused whole already counts as one invalid item.
6. **Real cost.** Tokens are counted at four characters per token. R-11 needs the usage the
   provider reports, a price per call, a hard cap per session (8 rounds here) and per run, and
   a decision on the pack bound of C35 (120 000 bytes, 100 trials).
7. **Fresh seeds, declared first.** The `report` block of `lab.gen01a_worlds`
   (100 000-100 999) is untouched and is the place for the model measurement; world seeds
   1016-1099 and 1116-1999 of its `dev` block are unused. Worlds of one seed are dependent
   across kinds, so the number of seeds sets the interval: 16 seeds gave a ratio interval of
   3.0-31.9 for the parrot.
8. **A protocol for repeated calls.** A fixture answers the same way every time. The
   belief-driven measure compares the claims of twin worlds (one seed, the sign of the truth
   turned); with a model, the number of calls per world, the temperature and what counts as
   "the same claim" across calls have to be fixed in advance.
9. **An accepted procedure of the ICD-F shape** after G1, passed as `procedure`. A procedure
   passed in runs in one process; several workers need it to be importable by name.
10. **No secret in any file.** The harness has no place for a key and writes none; prompts,
    ledgers, logs and result files must stay that way.

## 4. Files

Changed (all owned): `lab/gen01a_grammar.py` (`simplify_chain`, `_constant`, `_Canon.__init__`,
`_Canon.threshold`, `_Canon.negate`, `_Canon.join`), `lab/gen01a_redundancy.py` (`keys`),
`lab/gen01a_proposal.py` (`check_pack`, `context`), `lab/gen01b_extensions.py` (`_uses`,
`_order`, `review`, `status`), `lab/gen01a.py` (`audit`, new `_third_round`),
`tests/test_lab_gen01a.py` (docstring only).

Added: `tests/test_lab_gen01b.py`; `docs/lab/results/gen01b/probe_m2.py`,
`counterexamples_m2.json`, `AUDIT.md`; this file.

Added by M4: `lab/gen01c_harness.py`, `tests/test_lab_gen01c.py`,
`docs/lab/results/gen01c/PROTOCOL.md`, `SEEDS.json`, `fixtures/replies.json` (605 kB of text:
391 recorded fixture replies), `harness.json`, `harness.md`. Added by M5:
`lab/gen01c_effects.py`, `tests/test_lab_gen01c_effects.py`,
`docs/lab/results/gen01c/effects.json`, `EFFECTS.md`. M4 and M5 change no existing file.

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

| `python -m lab.gen01c_harness --write-fixtures` | M4 tree | `fixtures/replies.json`; a test checks the file is what the code writes |
| development runs of `lab.gen01c_harness.run(block="development")` | M4 tree, before the freeze | 72 worlds, 45 s on two cores, several times; 11 of 11 checks at the freeze |
| `python -m unittest tests.test_lab_gen01c` | `ba6df60` | 11 tests, OK, 20 s |
| `python -m lab.gen01c_harness --dry-run --report --out docs/lab/results/gen01c/harness.json` | `ba6df60`, once | 144 worlds, **1 min 27 s** on two cores, not interrupted, not resumed |
| `python -m lab.gen01c_harness --verify docs/lab/results/gen01c/harness.json` | same | 7 of 7 `met`; `criterion (c): met` |
| the same `--dry-run --report` into a scratch folder | same | both files identical to the committed ones (`cmp`): a bit-for-bit reproduction |
| `python -m lab.gen01c_effects --build docs/lab/results/gen01c` | M5 tree | `effects.json`, `EFFECTS.md`, 1 s |
| `python -m lab.gen01c_effects --check docs/lab/results/gen01c` | M5 tree | `effects match` |
| `python -m unittest tests.test_lab_gen01c_effects` | M5 tree | 7 tests, OK, 1 s |
| `python -m unittest tests.test_lab_gen01a tests.test_lab_gen01b tests.test_lab_gen01c tests.test_lab_gen01c_effects` | final tree | 97 tests, OK, 118 s |
| `python -m lab.gen01a --check docs/lab/results/gen01b`; `--intact docs/lab/results/gen01a` | final tree | `artifacts match`; `intact` |
| `python -m unittest discover -s tests` | final tree | 1023 tests (970, the 35 of `tests/test_lab_gen01b.py`, the 11 of `tests/test_lab_gen01c.py`, the 7 of `tests/test_lab_gen01c_effects.py`), **the same 2 failures and no other**, 1 skipped, 262 s |

The two failures and the skip are the three named in COMMON §2
(`test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided`,
`test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`;
skip `test_lab_adaptive.GuidanceTest.test_committed_results_were_produced_by_this_code`).
They were not touched. The 53 new tests take about 80 s of the 262.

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

M4 (`docs/lab/results/gen01c/SEEDS.json`, committed at `ba6df60` before the dry-run block was
drawn):

| Stream | Use |
|---|---|
| 7 (`procedure`) | the seed handed to the ICD-F procedure for a world, indexed by the world seed; one draw per world |
| 8 (`bootstrap`) | resampling of seeds for the interval of the discovery ratio; seed 0 only |

| World seeds (streams 0-5 and 7) | Block | State |
|---|---|---|
| 60-61 | `test`, inside the fixture block of `lab.gen01a_worlds` | used by `tests/test_lab_gen01c.py` only |
| 1000-1007 | `development`, inside its `dev` block | spent: drawn several times while the harness was written |
| 1008-1015 | none | spent: drawn for three kinds by an early development run, when the development block was 1000-1015, before it was narrowed; in no reported number |
| 1100-1115 | `dry_run`, inside its `dev` block | declared, then drawn once for `harness.json`; later runs are reproductions |
| 100 000-100 999 | the `report` block of `lab.gen01a_worlds` | **not touched**: kept for the measurement of a model after G1 |

M5 draws nothing. Namespace 130 was not used.

## 7. Not verified

- Windows and other Python versions.
- The property tests cover the documented rules on random inputs; they are not a proof that
  no two spellings of one computation keep two identities (C32 is one that does).
- Impossible-state detection is still sound and not complete (AUDIT §4).
- No promotion occurred in the eight ledgers of `ContextTest` on the present inference path,
  so the branch that freezes a candidate and makes a real reserve check did not run there;
  the reserve-zone records in those ledgers are a forged access record and a real trial on
  the protected view, as in MEM-01's own acceptance worlds.
- M4: that any language model behaves like any fixture. No model was called. The level and
  the power of the B1 comparator on these worlds were not measured and are not claimed.
- M4: the network guard is tested for name resolution and connect in one process; the claim
  for worker processes rests on the same code running there and on the absence of any network
  code, not on a separate test.
- M5: nothing was verified against data. The tables are arithmetic on stated assumptions, and
  the effective number of tests of a grammar universe was not measured (it is SEARCH-01's for
  a universe of the same shape on its own panel).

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

- M4 keeps its worlds inside the `dev` block of `lab.gen01a_worlds` and leaves the `report`
  block alone. GEN-01A's handoff plans "report seeds once" for the measures; that is for a
  model. Spending them on fixtures would leave none declared for R-11.
- M4's fourth measure counts a promoted claim as a true discovery only if it states the
  planted state with the planted sign and is not promoted against its own declared sign. How
  a declared direction enters inference is STAT-03's; this is bookkeeping of the harness.
- M4's ratio interval resamples seeds, not worlds: the kinds of one seed share their columns
  and noise (`lab.gen01a_worlds._columns` depends on the seed only). The Wilson intervals of
  the batch rules are given as required and are narrower than the truth for that reason.
- M5's assumptions, each stated with the numbers that use it: a one-sided test at 5%; daily
  volatility 0.03 and 365 bars a year (`lab.conf01a`); a state on 50% or 10% of the bars;
  kurtosis 3 and 9; a fall of 10% for the decline probability; the variance inflation of a
  persistent state from `regime_design_effect(h, 0.98, 400, 0.01)`; deep-drawdown episodes
  from a driftless Gaussian walk, one 365-bar window an episode; "features" of a universe
  taken as its distinct sets of concepts. A plausible volatility ratio of 1.5 is this task's
  choice (CONF-01A tabulates 1.25, 1.5 and 2.0) and decides the mark of the risk targets.
- M5 passes `fwer=0.05` to `lab.conf01a.triage`. With its default of 0.10 a searched universe
  of little more than one effective test would get a lower critical value than the single
  test at 5%. Not a defect of that module: its defaults are documented.
- PLAN-01's "risk" is the taxonomy theme `decline_risk`. The taxonomy has two more themes
  (`microtrend`, `entry_choice`) that are not among the six and have no table.

## 9. Open items and requests

1. **C32** (rank steps): the coordinator's decision whether canonical thresholds of a rank
   become the end of their step. It would move the identity of every rank member.
2. Defects in files not owned: none found.
3. For STAT-03/STAT-04, as before: the declared direction, the unit multiplicity is charged
   on, complement and tie classes. For CORE-02: boolean states and conditions, feature
   arithmetic, new transforms, `<=`, a realised-volatility target. Nothing here decides them.
4. The fourth measure of M4 and the whole of M5 are to be done again after G1: M4 with an
   accepted procedure passed as `procedure`, M5 with the accepted test in place of the
   assumed one. Both commands are one line (§5).
5. The coordinator's or the owner's call: what counts as a plausible effect for a risk
   target (M5 uses a volatility ratio of 1.5), and whether the marks "best case only" are to
   be read as "not testable" for planning. The numbers behind either reading are in
   `effects.json`.

## 10. `git diff --name-only BASE..HEAD`

At the final commit (BASE = `95514f6`); only owned paths:

    docs/lab/handoffs/GEN-01C.md
    docs/lab/results/gen01b/AUDIT.md
    docs/lab/results/gen01b/MANIFEST.json
    docs/lab/results/gen01b/counterexamples_m2.json
    docs/lab/results/gen01b/counterexamples_revised.json
    docs/lab/results/gen01b/probe_m2.py
    docs/lab/results/gen01c/EFFECTS.md
    docs/lab/results/gen01c/PROTOCOL.md
    docs/lab/results/gen01c/SEEDS.json
    docs/lab/results/gen01c/effects.json
    docs/lab/results/gen01c/fixtures/replies.json
    docs/lab/results/gen01c/harness.json
    docs/lab/results/gen01c/harness.md
    lab/gen01a.py
    lab/gen01a_grammar.py
    lab/gen01a_proposal.py
    lab/gen01a_redundancy.py
    lab/gen01b_extensions.py
    lab/gen01c_effects.py
    lab/gen01c_harness.py
    tests/test_lab_gen01a.py
    tests/test_lab_gen01b.py
    tests/test_lab_gen01c.py
    tests/test_lab_gen01c_effects.py

## 11. Next step

Nothing remains of the assignment. For the coordinator: review the history from `5d6d791`;
run the commands of §5 (GEN tests, `--check`, `--intact`, the dry run with `--verify`,
`lab.gen01c_effects --check`); decide C32 and items 4-5 of §9. For R-11, when the owner
launches it: §3c. The pull request stays a draft and is not to be merged by this task.
