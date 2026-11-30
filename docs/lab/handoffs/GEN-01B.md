# GEN-01B handoff — CHECKPOINT, NOT COMPLETE

Independent hardening and extensibility of GEN-01A. Synthetic only. Stopped early at the owner's
request (usage quota); everything below is resumable without repeating finished work.

- Branch: `dev/gen-01b`, started from `c890ca3c879159d7df468ad11ed149b65fc8fd5c` (GEN-01A final).
- M1: `3088dc9bdd75e78ccb8096ba35fa076237b234e3`.
- M2 (code, records, rebuilt artifacts): `a8a4a5bf229a9be7e9d5035a20aa71d3cb151995`.
- The commit that adds this file follows M2; its SHA is in the worker's final report.
- No real-market data, no model calls, no subagents, no inference method chosen or tuned.
- GEN-01A artifacts (`docs/lab/results/gen01a/`) and `docs/lab/handoffs/GEN-01A.md` are unchanged.

## 1. Done

Code (`lab/gen01a*.py`, `lab/gen01b_extensions.py`, `lab/gen01b_registry.json`):

1. Canonicalisation. Three strengths: `exact` (same rows, missing rows included, for every
   input; the only basis for merging), `ties`, `mirror` (relations only). Reference semantics in
   `gen01a_grammar.evaluate`: strict comparisons, a non-finite feature is missing (the rule of
   `lab.engine`), `not`/`all`/`any` missing as soon as one part is.
2. Redundancy ladder (`gen01a_redundancy`): identical, duplicate, restatement,
   rival_explanation, competing, tie_equivalent, complement, same_form, same_bet, related.
   Only the first two drop anything. `prioritise` orders work inside one form; nothing is refused
   for being similar. `units` counts a list in every unit; no count is a number of independent
   tests.
3. Proposal review (`gen01a_proposal.review`): statuses invalid / deferred / duplicate /
   accepted. Invalid and deferred items are set aside first, so they cannot displace others, and
   statuses do not depend on item order.
4. Context boundary: `prompt` takes a `lab.ledger.Ledger` and builds the pack with
   `lab.memory.context_pack` (MEM-01); an object that says it is a pack is refused. `check_pack`
   is a second look, `same_as_ledger` the only provenance evidence. No parallel ledger.
5. Extensions (`gen01b_extensions`): inert declarations of operator / concept / state /
   mechanism; `review` (nothing approved, items pending), `version` (one approval per exact item
   hash, approver owner or coordinator), `load` (chain check; synthetic registries refused unless
   asked), `status` (invalid / unapproved / missing_data / unsupported / partial / executable).
   A derived concept is a registry chain or one of `sub`, `mul`, `ratio`; no field for code, a
   URL or a formula exists. An approved operator is nameable, never executable. Example pack
   (proposed, not approved): ABS-1 spot absorption, DIV-1 price/flow divergence, DLV-1
   deleveraging, LIQ-1 order-book liquidity, ETF-1 ETF demand, MAC-1 macro surprise, EXP-1/EXP-2
   expectations, MTS-1/MTS-2 multi-timescale transitions, TAIL-1. Cost if approved: core
   62 -> 77 and ladder 445 -> 544 members; a mechanism is capped at 64 members and a quantity
   that no mechanism of the pack uses is refused.

Counterexample records in `docs/lab/results/gen01b/`:

- `counterexamples_original.json`: what c890ca3 did (C1-C21 and C22-C24), by `probe_original.py`.
- `counterexamples_m1.json`: what 3088dc9 did (C22-C26), by `probe_m1.py`.
- `counterexamples_revised.json`: the same probes answered by the present code (generated).

M2 fixes (this checkpoint):

- C22: two taxonomy mechanisms shared one claim id and one was dropped. Now
  `rival_explanation`: both kept, one computation.
- C23: dropping `sign` before a comparison with zero is not exact when the argument is infinite.
  Now a `ties` rule; the exact form keeps the `sign`.
- C24: `any(c, not c)` was not seen as always true; `all(c, not c)` (M1 only) was not seen as
  never true; equality written as two negations was called impossible by c890ca3 although rows
  have it. Now closed and open intervals in `_Canon._decided`.
- C25: the review of an extension pack depended on its order. Now `_order`: dependency depth,
  then content.
- C26: a negated lagged comparison had two identities for one computation.

Owner resolutions as implemented: order-book liquidity stays a separate descriptive group (no
independence claimed); a declared direction is recorded (`declared_direction`) and lowering
emits `expected_sign: any`, its treatment left to STAT-02; an extension needs a validated
approval and gives a new version identity; boolean forms are kept with tested semantics.

## 2. Verified in this session, on the tree committed as M2

| Command | Result |
|---|---|
| `python -m lab.gen01a --build docs/lab/results/gen01b`, then `--check` on it | `artifacts match` |
| `python -m lab.gen01a --intact docs/lab/results/gen01a` | `intact` |
| `python -m unittest tests.test_lab_gen01a` | 44 tests, OK (32 s) |
| test file of c890ca3 against the revised code | 44 run: 36 pass, 6 fail, 2 error |
| `probe_original.py` on an export of c890ca3 | earlier keys unchanged; C22-C24 added |
| `probe_m1.py` on an export of 3088dc9 and on the present code | C22-C26 present, then fixed |

The 8 original tests that no longer pass are exactly the 8 changed in
`tests/test_lab_gen01a.py`, each marked `GEN-01B`: equivalent_spellings_share_one_identity,
equivalent_spellings_lower_to_one_computation, lowering_gives_valid_contract_specs_or_names_what_is_missing,
senses_of_sameness, screen_and_reduce, a_proposal_is_screened_against_what_is_already_declared,
the_prompt_is_deterministic_and_takes_only_a_context_pack, committed_artifacts_equal_a_fresh_build.
Each held an expectation that is a recorded counterexample, or compares the original artifacts
with the revised code.

## 3. NOT verified

- The full suite (`python -m unittest discover -s tests`) was not rerun after M1 or M2. Baseline
  at ae7d4a4: 315 tests, 3 failures, 1 skip, the failures in other tasks' tests (adaptive,
  market effects, memory acceptance).
- The M2 code is exercised only by the probes, a few cases each: `_Canon._decided`,
  `gen01b_extensions._order`, the sorted `extend`, `rival_explanation`, the sign rule, the
  re-simplified relative form. No property test exists yet.
- `check_pack` has never been run on a genuine non-empty MEM-01 pack. If its token pattern
  rejects a legitimate value, `context()` raises `ContextError`: it fails closed, and would be
  unusable until fixed.
- The docstring at the top of `tests/test_lab_gen01a.py` was edited after the last test run
  (text only; it compiles).

## 4. Remaining, in order

1. `tests/test_lab_gen01b.py` (does not exist). Plan: random choices from `W.rng("audit", s)`
   for fixture seeds; columns with ties, constant windows, gaps, late starts, non-positive
   values in positive series, and 1e200.
   - Random valid hypotheses: `G.state(n, cols)` equals `G.state(n, cols, canon="exact")` on
     every row, and every reported issue is true on the data.
   - Random exact respellings share `structure_id` and rows. Tie-equivalent pairs differ on some
     row and are never merged.
   - A state and its complement are never merged for any target, regime, comparator or
     decision; lowered decision specs differ.
   - Changing one of mechanism, control, transform, threshold, side, horizon, target kind,
     regime, comparator, decision, useful effect, refuter or rival gives another claim id.
   - `P.review` and `X.review` are invariant under permutation; a quota of 1 drops nothing.
   - Extension lifecycle; base identifiers unchanged under an extended version; approval bound
     to the item hash; hostile and malformed items never raise and never become executable.
   - A real ledger: the genuine pack passes; a canary in model text does not reach the next
     prompt; forged packs (extra field, altered hash, recomputed digest), malformed, oversized
     and hostile inputs are refused.
2. `docs/lab/results/gen01b/AUDIT.md`: one table C1-C26 (counterexample, fix, record).
3. Full suite; then update this file and the header of `tests/test_lab_gen01a.py`.

## 5. Known limitations

- Impossible-state detection is sound, not complete: one-feature intervals and a part with its
  own negation only.
- Mechanism statements are never compared as text: claims that differ only in wording are one
  claim. Model proposals carry no mechanism id, so `rival_explanation` arises only between
  taxonomy mechanisms.
- The complement of a joint state is not recognised; it is `same_form` or `same_bet`.
- Order inside a form is simplicity, then identifier. Plausibility is not used.
- The target class is a label; target kind, horizon and concept are identity. Not tested.
- A reply with more than 40 hypotheses or 24 extension items is rejected whole.
- The text of an approved extension is shown to models in the prompt card: the approver must
  read it.

## 6. Compatibility

- `claim_id` now covers the mechanism id, so claim ids differ from M1 and from GEN-01A.
- `structure_id` differs from M1 only for a `sign` before a comparison with zero and for a
  negated lagged relative comparison. Format identifiers still end in `/0`.
- `SENSES` has one new member. `extend` adds items by type and id, not by pack order.
- The decisions left to STAT-02 (directional claims, the unit multiplicity is charged on,
  complement and tie classes) and to CORE-02 (boolean states and conditions, feature
  arithmetic, new transforms, `<=`, a realised-volatility target) are as in `GEN-01A.md`.

## 7. Seeds

Namespace 122, `[122, stream, seed]`. Streams 0-5 build worlds. Stream 6 (`audit`) is reserved
for the property tests and has not been drawn from. Artifacts use fixture seeds 0-3
(`W.fixture`) and 0-7 (`W.belief_table`); tests use fixture seeds 0-39 and latent seed 51.
