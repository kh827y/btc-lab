# GEN-01B audit record (completed by GEN-01C)

Every counterexample found against GEN-01A and its revisions, what the code did, what it does
now, where the evidence is and which test holds it. Synthetic and declarative only: no model
was called, no market data were read, and nothing here measures an error rate, a power or a
discovery rate. A property test that passes on random inputs is not a proof, and none of this
is GEN-01 acceptance.

## 1. Records

| Record | Code it describes | Made by |
|---|---|---|
| `counterexamples_original.json` | GEN-01A as committed at `c890ca3` (C1-C21, C22-C24) | `probe_original.py` on an export of that commit |
| `counterexamples_m1.json` | first GEN-01B revision, `3088dc9` (C22-C26) | `probe_m1.py` on an export of that commit |
| `counterexamples_m2.json` | the GEN-01B checkpoint contained in BASE `95514f6` (C27-C38) | `probe_m2.py` with `PYTHONPATH` on a detached worktree of `95514f6`, committed in `5d6d791` and `62b558e`, before any fix of this round |
| `counterexamples_revised.json` | the present code, every probe of all three rounds | generated: `python -m lab.gen01a --build`, reproduced by `--check` |

The first three files are evidence and are not regenerated. The fourth is an artifact:
`lab.gen01a.audit()` answers the first two rounds with the code of GEN-01B and runs
`probe_m2.probes()` itself for the third, so the two records of round three answer the same
questions. `62b558e` replaced, in the record of round three only, an exact byte count and the
text of a check by comparisons with the bound (they depend on the last digit of floats in
trial outcomes and on the depth of the C stack); the code it was run on was still `95514f6`.

There is no C16: the number was never used in any committed file.

## 2. Counterexamples

"Test" names the test that holds the present behaviour: `a:` is `tests/test_lab_gen01a.py`,
`b:` is `tests/test_lab_gen01b.py`. `b:RecordTest` reads the revised record, which
`a:ArtifactTest` ties to the present code.

| # | What the code did | Now | Test |
|---|---|---|---|
| C1 | `x > 0` (+) and `x < 0` (-) had one claim id; they disagree on 9 of 16 rows with ties | relation `complement`, never merged; decided by the estimand | b:ComplementTest, a:GrammarTest (equivalent spellings) |
| C2 | `not (x < 0)` and `x > 0` had one claim id; 9 rows differ | relation `tie_equivalent`; exact form keeps the `not` | b:TieTest (negation) |
| C3 | `x*x > 2` and `abs(x) > sqrt(2)` had one structure; they part at x = 1.4142135623730951 | a `ties` rule, not an exact one | b:TieTest (square) |
| C4 | `diff > 0` and `logret > 0` had one structure; a log return is missing where the series is not positive | a `ties` rule | b:TieTest (log return) |
| C5 | "above its trailing mean" and `zscore > 0` had one structure; they part on a constant window | a `ties` rule | b:TieTest (trailing mean) |
| C6 | a part of `all` that is always true was dropped, which changed the missing rows | an issue (`degenerate: a part of all is always true`); nothing is dropped | b:CanonicalTest (every issue true on the data) |
| C7 | a decision rule and its complement lowered to one computation | different `compute_id`, different position | b:ComplementTest (decision specs) |
| C8 | two lags of 3000 passed validation and failed in `lower` | validation error (`the chain looks back more than 5000 bars`) | b:EarlierTest, b:RecordTest |
| C9 | `10**400` as a threshold raised `OverflowError` | validation error | b:EarlierTest, a:GrammarTest (no value raises) |
| C10a | three over-budget items displaced a valid fourth | invalid and deferred items are set aside first | b:ReviewOrderTest, a:RedundancyTest |
| C10b | opposite predictions on one state were both rejected and suppressed a later item | both accepted as `competing`; an exact copy is the only duplicate | b:ReviewOrderTest |
| C10c | a hard cap per bet dropped a different state | no cap; tiers order work inside one form | b:ReviewOrderTest (quota of one) |
| C10d | `reduce(per_bet=1)` dropped eight members of the core space | `reduce` drops exact duplicates only | b:ReviewOrderTest (quota of one) |
| C11 | a directional proposal on a computation the space holds two-sided was `redundant` | accepted, linked as `restatement` | a:ProposalTest |
| C12 | an object that called itself a context pack was embedded in the prompt, sentence included | `prompt` takes a ledger; a pack is built by MEM-01, never accepted | b:ContextTest (forged packs), a:ProposalTest |
| C13 | a proposal could name the reserve zone and was lowered there | invalid | b:EarlierTest |
| C14 | data grade, useful effect and refuters were not part of a claim | all three are; grade is part of the computation | b:ClaimTest |
| C15 | `clip(-1,1) > 2` and `rank90 < 0.001` were not seen as never true | issues | b:CanonicalTest, b:RecordTest |
| C17 | a model could attach its proposal to a taxonomy mechanism | invalid | b:EarlierTest, b:HostileTest |
| C18 | format characters in a title were accepted | invalid | b:EarlierTest |
| C19 | when two mechanisms gave one structure, one attribution was discarded | every attribution kept (`generators.attributions`) | b:RecordTest |
| C20 | the declared direction selected a one-sided family test in the present engine | `expected_sign: any`; the direction is recorded as `declared_direction` | b:SpaceTest, b:RecordTest |
| C21 | momentum and reversal on one state were both `contradictory` | both accepted, linked as `competing` | b:ReviewOrderTest, a:RedundancyTest |
| C22 | two taxonomy mechanisms on one computation shared a claim id; one was dropped | `rival_explanation`: both kept, one computation | b:ClaimTest (mechanism) |
| C23 | dropping `sign` before a comparison with zero was called exact; it is not where the argument is infinite | a `ties` rule; the exact form keeps the sign | b:TieTest (sign) |
| C24 | `any(c, not c)` was not always true, `all(c, not c)` not never true, and `x == v` written as two negations was called impossible | intervals with open and closed ends in `_decided` | b:CanonicalTest, b:SignTest (ties only), b:RecordTest |
| C25 | the review of an extension pack depended on its order | reviewed by type, dependency depth, then content | b:ReviewOrderTest (extension) |
| C26 | a negated lagged comparison had two identities for one computation | one identity | b:RespellingTest |
| C27 | De Morgan on bounds of one feature: `not any(x>.5, x>.2)` and `all(not x>.5, not x>.2)` select the same rows and had two identities; a strict bound implied by a closed one was kept | a negated bound is the closed bound on the other side and is merged like any other (`_Canon.join`) | b:RespellingTest |
| C28 | two clips that do not overlap make a feature constant; a state on it was always true with no issue, and had two identities | issue `degenerate: a feature is constant, two clips that do not overlap` | b:ClipTest |
| C29 | `clip(-0.0, 1)` and `clip(0.0, 1)` had two identities | minus zero is zero in a canonical chain | b:ClipTest, b:RespellingTest |
| C30 | a sign takes three values, and only two of its four steps were canonical: `sign(x) > -0.5` and `> -0.2` had two identities; so had `sign(x) < 0.5` and `not (sign(x) > 0.5)`, and the second needed a boolean state | every threshold of a step is its end; the negation of a comparison on a sign is the comparison with its other step, which contract v1 states | b:SignTest |
| C31 | a state that holds only where a value equals its threshold has an empty loose form; all such states shared one tie key, so `x == 1` on funding and `y == 2` on skew were `tie_equivalent` | an empty loose form relates a hypothesis to its exact copies only (`redundancy.keys`) | b:SignTest (ties only), b:ComplementTest |
| C32 | a trailing rank takes w values: `rank5 > 0.45` and `rank5 > 0.5` select the same rows and have two identities | **recorded, not changed**: see §4 | b:SignTest (rank steps) pins it |
| C33 | a list where the name of an input belongs (`derive.from: ["close"]`) raised `TypeError` in the review of the pack, and so in the review of a whole model reply | the item is invalid; `_order` reads names only; an object too deep to encode is malformed, not an exception | b:HostileTest (every position) |
| C34 | `status` raised `LowerError` for a valid hypothesis whose target is a derived concept | `missing_data`: a target is a column | b:HostileTest (a valid hypothesis always has a status) |
| C35 | a hundred valid trials can be longer than the byte bound of a pack; `prompt` then raised `ContextError` for a legitimate ledger | the bound stays; `context` asks MEM-01 for fewer, more recent trials until the pack fits; anything else still fails closed | b:ContextTest (long ledger) |
| C36 | `check_pack` raised `RecursionError` on an object nested too deep to encode | problems are listed; nothing raises | b:ContextTest (forged, malformed, oversized) |
| C37 | `_constant` divided by the `w` of the last transform; a declared operator may have `w = 0`, so a valid hypothesis and the review of a state raised `ZeroDivisionError` | only a trailing rank is read for its window | b:HostileTest (every position) |
| C38 | the orphan check kept one set of names for concepts, states and operators: a concept called `rmean` was "in use" because a transform of that name was, while the definition it rests on was dropped; `pending` then raised `KeyError` | uses are typed; the proposed version holds no dangling definition | b:HostileTest (every position) |

C27 and C30-C38 were found by the property tests on their declared seeds or by the checks
written beside them; C28 and C29 by the respelling property on development seeds of the same
stream (100 000-107 999, listed in the handoff) and are held by `ClipTest`; C32 while writing
the claim property. C33, C37 and C38 were reachable from model output: a reply could stop the
review of every item in it.

## 3. Properties tested

All random choices come from `W.rng("audit", s)` = `numpy.random.default_rng([122, 6, s])`.
Seed ranges, all in the test block of namespace 122, are in `SEEDS` at the top of the test file
and in the handoff. Columns have ties, a constant stretch longer than any window used, gaps, a
late start, zero and a negative value in every positive series, and 1e200 with both signs.

| Property | Test | Inputs drawn |
|---|---|---|
| The exact canonical form selects the rows of the reference semantics on every row, missing rows included; the reference is written again in the test from `lab.features`; every reported issue is true on the data | `CanonicalTest` | 400 hypotheses, 48 000 rows; 143 with an issue (171 issues, 9 kinds), 129 rewritten |
| Exact respellings (renamed features, reordered parts, split and moved lags, `neg` folded, a difference as a comparison with its own past, De Morgan, double negation, implied bounds, repeated parts, minus zero, ten chain rules) share rows, `structure_id` and `claim_id`; the rules are applied backwards and are not taken from the code | `RespellingTest` | 1 000 pairs, all compared for rows; 601 compared for identity, each of the 19 rules in 3 to 382 of them; 399 with an issue on one side, every issue checked on the data |
| Two clips that do not overlap are reported and two that do are one clip; minus zero in a clip is zero | `ClipTest` | 40 draws, 3 non-overlapping arrangements each; 80 pairs |
| Tie-equivalent spellings part on some row, share the `ties` key, and are never merged by `reduce`, `screen` or `review` | `TieTest` | 120 pairs over the five rules (17 to 29 each) |
| A state and its complement are never merged, for every target class, with and without a regime, against rest, outside and controls, and for both decision rules; lowered specs have different `compute_id` and position | `ComplementTest` | 1 510 pairs (290 draws outside the range of the transform skipped), 1 511 pairs of specs, 300 of them decision specs; 1 503 named `complement`, 7 hold only on ties |
| Changing one of mechanism, control, transform, threshold, side, horizon, target kind, regime, comparator, decision, useful effect, refuter, rival or direction gives another claim id, unlike every other variant; words, labels, the class label and provenance do not | `ClaimTest` | 60 base claims, up to 24 variants each |
| Thresholds inside one step of a sign are one computation that contract v1 states; a state that holds only on ties is related to nothing by its empty loose form; rank steps are the recorded limit | `SignTest` | 40 chains by 4 steps; 30 and 20 draws |
| `P.review` is invariant under permutation of the reply; a quota of 1 changes tiers only | `ReviewOrderTest` | 40 replies, 881 items (314 accepted, 335 invalid, 175 deferred, 57 duplicate), 3 permutations each |
| `X.review` is invariant under permutation of the pack, alone and inside a reply | `ReviewOrderTest` | 40 packs with missing dependencies, copies, twins and non-items, 3 permutations each |
| Review approves nothing; an approval is bound to the exact item; a registry defines a version only if every link holds; base identifiers and lowered computations do not move under an extended version; an approved operator can be named and never computed | `LifecycleTest` | 144 edited items, 192 edited registries, 24 hypotheses plus a third of the core space under two versions |
| No value at any position of an extension item, of a pack inside a reply or of a proposed hypothesis raises, is approved or becomes executable | `HostileTest` | 5 346 reviews (198 positions of ten items, 27 values), 300 packs, 480 replies |
| Numbers and lags beyond the registry are errors; a proposal cannot name a zone, a mechanism, a provenance or a format character | `EarlierTest` | 30 draws each |
| A genuine non-empty MEM-01 pack passes; canaries in reserve-zone records and in model text reach neither the pack nor the next prompt; forged, malformed, oversized and hostile packs are refused | `ContextTest` | 8 ledgers on semantic worlds, 14 or more canaries each; more than 500 hostile packs |
| Every generated spec validates and every universe is enumerable and hashed (GEN-01 criterion (a)) | `SpaceTest` | the 14 representative spaces: 7 508 members, 5 078 specs |

## 4. Observed and not changed

- **C32, rank steps.** A fix would replace every rank threshold by the end of its step
  (`0.9` at a window of 365 becomes `328/365`), which moves the identity of every rank member
  of the taxonomy and the numbers in its lowered specs. That is a change of identities the
  coordinator should decide, not a repair. Nothing is merged on it; `SignTest` shows that the
  behavioural check of MEM-01 (`redundancy.behavioural`) puts the two spellings in one
  cluster.
- **Impossible states stay sound, not complete.** The range of a comparison is read from the
  last transform only: `sign(abs(x)) < 0` is never true and is not reported in the exact
  form. Seven complement pairs of this kind are in `ComplementTest`; they are not merged and
  the relation between them is `same_bet` instead of `complement`.
- **An issue is a property of a spelling.** A bound that another bound implies can be never
  or always true by itself (`sign(x) > 1.5` beside `sign(x) > 0.5`); the spelling with it is
  reported and the one without it is not. `RespellingTest` checks that every such issue is
  true on the data.
- **A pack with a perfect form is not thereby genuine.** A forged pack whose strings are all
  identifiers and whose digest is recomputed passes `check_pack`; it is refused because
  `prompt` and `context` take a ledger and `same_as_ledger` builds the pack again.
- **Protected numbers in parameters.** As MEM-01 states, a proposer who has seen a protected
  number can write it into a threshold, and a threshold is structure. No canary was planted
  there.
- The open decisions of GEN-01A and GEN-01B are untouched: how a declared direction is
  treated, the unit multiplicity is charged on, complement and tie classes, boolean states
  and conditions, feature arithmetic, new transforms, `<=`, a realised-volatility target.
  No contract field was added and no extension is approved.

## 5. Compatibility of this round

- `structure_id` and `claim_id` change only for hypotheses that negate a bound beside another
  bound on the same feature (C27), write minus zero in a clip (C29), or compare a sign with a
  threshold in the two steps that were not canonical (C30). No member of any representative
  space is among them: every generated artifact other than `counterexamples_revised.json` and
  the manifest is byte-identical to the checkpoint.
- A hypothesis with two clips that do not overlap is now invalid in review (C28).
- `redundancy.keys` gives another `ties` and `mirror` key to a state that holds only on ties
  (C31). `gen01b_extensions._uses` returns typed pairs (C38).
- `proposal.context` may return fewer trials than `limit` (C35); `same_as_ledger` follows it.
