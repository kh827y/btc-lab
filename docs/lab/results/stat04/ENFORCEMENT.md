# STAT-04: enforcement of validated admission (P8)

Nothing in `lab/engine.py`, `lab/campaign.py` or `lab/inference.py` was changed by this task.
`enforcement.patch` in this directory is **not applied**; applying it is CORE-02's and the
coordinator's decision. Synthetic and fabricated inputs only.

## 1. What the engine does at BASE

Established by `tests/test_lab_stat04_enforce.py` `BaseEngineTest`, on the unmodified engine:

1. No matrix is read anywhere. `lab/engine.py`, `lab/campaign.py` and `lab/inference.py` do not
   mention an admissibility file, `lab.stat02` or a lookup.
2. `trial_statistics` records `admitted = not reasons`, where the reasons are those of the
   registry predicate `lab.inference.REGISTRY["causal_block"].admissible`. That is run-time
   eligibility: per-bar path, an admitted kind of signal, not return-driven, enough batches.
3. `lab.campaign.decide` (I1 commit `352506a`) holds a candidate whose recorded result does not
   carry `admitted: true`, with the reason `inference not admitted or admission missing`. It
   does what its commit message says and no more: it holds what is not *eligible*. It promotes
   every eligible candidate that passes the family test, whether or not any cell was measured.
4. `Engine.reserve_check` asks the same predicate and otherwise returns `replicated` or
   `contradicted`.

So at BASE a promotion and a reserve verdict are obtained on eligibility alone, for trials and
a family that `lab.stat04` refuses (there is no matrix): in the demonstration below the
unmodified engine promotes 1 candidate and its reserve check says `replicated`.

## 2. The wrapper (`lab/stat04_enforce.py`)

`Guard(engine, binding)` leaves the engine untouched.

- `Guard.decide(family)` asks `lab.stat04` for the family (`admit_family`) and for every
  evaluated trial (`admit_trial`, use from the declared sign of the hypothesis), builds a view
  of the trial results in which a refused trial has `admitted: false`, and calls
  `Engine.decide` on that view. The engine's own hold (point 3) then applies and the engine
  appends the decision. Stored records are not edited.
- `Guard.reserve_check(candidate, vault)` and `Guard.run_all(specs)` add the lookup to the
  registry predicate for the duration of one engine call. The engine itself then records
  `inconclusive`, or a trial that is not admitted.
- A candidate needs **both** a validated family cell and its own single-test admission.
- `Binding()` binds nothing and admits nothing. That is the state at BASE for real use.

    python -m lab.stat04_enforce --demo base               # promoted 1, reserve replicated
    python -m lab.stat04_enforce --demo guard              # promoted 0, held 4, reserve inconclusive
    python -m lab.stat04_enforce --demo guard_fabricated   # promoted 1, reserve replicated

The third line is a positive control. Its matrix is invented in memory, is bound to a method id
that says so, and shows that the refusals come from the matrix and not from the wrapper.

Tests (`GuardTest`): with no binding, no matrix, an empty, missing, void, hand-edited or stale
matrix, or an adapter that fails, nothing is promoted, every candidate is held, `freeze` raises
and no reserve check returns `replicated` or `contradicted`; a family without a validated cell
blocks validated trials and the reverse; two-sided evidence promotes no hypothesis that states
a direction and confirms nothing in a reserve check; over random fabricated matrices every
promoted trial has a validated family and a validated single test for its declared use.

## 3. The patch

`enforcement.patch`: nine lines added and one removed (the signature of `Engine.__init__`), in
two files.

| Place | Change |
|---|---|
| `lab/engine.py` `Engine.__init__` | new argument `admission=None`, stored as `self.admission`: a `lab.stat04_enforce.Binding` (matrix, method id, code hash, protocol commit, adapter). `None` admits nothing |
| `lab/campaign.py` `decide` | before the loop: `admission = stat04_enforce.decision_admission(engine, family)`; inside it, after the run-time hold: `reason = stat04_enforce.refusal(admission, row["trial_key"])`. `Engine.decide` is unchanged and reaches this through `campaign_rules.decide`, as does every direct caller |
| `lab/engine.py` `Engine.reserve_check` | after `I.run(...)`: `check = stat04_enforce.reserve_gate(self, n, ds, series, check)`. A refusal makes the existing branch return `inconclusive` |

What those three functions call, and what an integrated ICD-H adapter must provide:

    decision_admission(engine, family)
        family:  horizons, bars, rows = binding.describe_family(specs, series, ds)
                 stat04.admit_family(horizons, bars, rows, matrix, METHOD_ID, code_sha256, protocol_commit)
        trial:   result = binding.describe(n, ds, series)          # adapter.single_test: class, eligible, raw coords
                 stat04.admit_trial(result, use, matrix, METHOD_ID, code_sha256, protocol_commit)
    reserve_gate(...)
        trial:   stat04.admit_trial(result on the reserve rows, "one_sided", matrix, ...)

- The adapter reports **eligibility only** (`eligible`, `class`, raw `coords`; per member
  `admitted`, `rule_class`, `tier_bars`). It never reads a matrix and its `eligible` or
  `admitted` flag is never used as admission: `admit_trial` requires `eligible is True` **and**
  the lookup.
- `use` is `one_sided` for a hypothesis with a stated sign and for every reserve check, and
  `two_sided` for `expected_sign: "any"`.
- With the engine's present statistic the defaults `describe_trial` / `describe_family` play
  the adapter's part (`lab.inference.causal_block`, `family_blocks`, class by
  `lab.stat02.classify`), under the method id `lab.inference:causal_block` and the compute
  fingerprint as code hash. No matrix exists for that binding.

Apply and check (on a copy; `PatchTest` does this in a temporary directory on every run):

    git apply --check docs/lab/results/stat04/enforcement.patch
    git apply docs/lab/results/stat04/enforcement.patch
    python -m lab.stat04_enforce --demo patched                  # promoted 0, nothing can be frozen
    python -m lab.stat04_enforce --demo patched_fabricated       # promoted 1, reserve replicated
    python -m lab.stat04_enforce --demo patched_reserve_refused  # promoted 1, reserve inconclusive

## 4. Outside the patch (not this task's files)

- `lab/policy.py`: `stat04.py`, `stat04_enforce.py` and the matrix file belong in
  `COMPUTE_PATH` / the protected paths. The matrix decides promotion, so a changed matrix must
  change the fingerprint. Until then a decision does not record which matrix answered; the held
  reason names only the status and the ground.
- The decision record gains no field in this patch. Recording the matrix hash and the relied-on
  measurements per promoted candidate is a contract change for CORE-02.
- The engine has to be given a binding by whoever constructs it. Where the accepted matrix
  lives and who may replace it is a coordinator decision.
- A refused reserve check is `inconclusive` and spends one look of the budget, as a statistic
  that is not eligible does at BASE. Refusing before the reserve is read (`denied`, no look
  spent) is possible, because admission needs positions and not outcomes; it changes the budget
  semantics and is left to CORE-02 and the owner.
- The open owner question of STAT-02 (may a member that follows returns be promoted on a
  two-sided family test) is a question of which use the engine asks for. Nothing here decides
  it; the layer never upgrades one use to the other.

## 5. Existing tests the patch would change

`python -m unittest discover -s tests` on a full copy of the tree at M3 with the patch applied
and no binding given to any engine: 1 037 tests, 18 failures, 5 errors, 1 skipped (266 s; BASE
without the patch: 970 tests, 2 failures, 1 skipped). The two baseline failures are unchanged.
Fourteen existing tests change. All of them expect a promotion, a frozen candidate or a reserve
look that the fail-closed default refuses; none was investigated beyond its assertion message.

| Test | Message with the patch |
|---|---|
| `test_lab_engine.EngineTest.test_strong_planted_effect_is_promoted_frozen_and_checked_once_per_budget` | `0 not greater than or equal to 1` (nothing promoted) |
| `test_lab_engine.EngineTest.test_demo_runs_end_to_end` | `[] is not true` |
| `test_lab_engine.EngineTest.test_availability_lag_is_applied_and_planted_leak_is_quarantined` | held reason is `admission refused: family is eligible_not_validated (matrix_absent)` instead of `suspect_leak` |
| `test_lab_inference_core.CorePatchTest.test_reserve_check_is_inconclusive_when_the_statistic_is_not_admitted` | `[] is not true` |
| `test_lab_adaptive.FullSpaceTest.test_a_declared_universe_runs_through_the_unmodified_engine_as_a_fixed_family` | `[] is not true` |
| `test_lab_memory.DeclarationGuardTest.test_family_declared_first_is_clean_and_promotes_a_planted_effect` | `0 not greater than or equal to 1` |
| `test_lab_memory.CampaignTest.test_family_level_and_campaign_budget_govern_promotion` | `[] is not true` |
| `test_lab_memory.FingerprintTest.test_vacuous_condition_control_or_factor_buys_no_promotion_and_no_reserve_look` | `0 != 1` |
| `test_lab_memory.ContextPackTest.test_canary_planted_in_reserve_zone_records_never_reaches_a_pack` | `IndexError` (no promoted candidate to freeze) |
| `test_lab_memory_acceptance.AcceptanceWorldsTest.test_canaries_on_one_world` | planted 14 instead of 18 |
| `test_lab_memory_acceptance.AcceptanceWorldsTest.test_merge_on_two_worlds` | `reserve_granted` is `None` instead of 2 |
| `test_lab_memory_acceptance.AcceptanceWorldsTest.test_wrappers_on_one_world` | `(0, 0, 0, 0) != (1, 1, 1, 1)` |
| `test_lab_memory_merge.MergeTest.test_state_is_independent_of_shard_order_and_equals_one_ledger` | `[] is not true` |
| `test_lab_memory_merge.MergeTest.test_reserve_budget_is_not_multiplied_by_shards` | `IndexError` (no promoted candidate) |

Seven tests of this task assert the unpatched state and fail in a patched tree by design:
`BaseEngineTest` (2), four tests of `GuardTest` that compare with the unguarded engine, and
`PatchTest` (the patch cannot be applied twice). After integration they are replaced by the
patched-copy assertions of `PatchTest`, run against the tree itself.

The order of the hold reasons changes one message: a candidate that is refused is held for
admission before its flags are looked at (third row). If the flag should be reported first, the
two `if` blocks of `decide` swap places.
