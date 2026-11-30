# STAT-02: integration instructions

Nothing in `lab/engine.py` or `lab/inference.py` was changed by this task. Everything below is
for the coordinator. Synthetic evidence only; none of it authorises research on real outcomes.

## 1. What exists

| File | Role | Imported by the engine today |
|---|---|---|
| `lab/stat02.py` | Class of a rule, batch test, recursive sign randomisation, tiered family test, admission lookup, tournament pipelines | no |
| `lab/stat02_engine.py` | The three calls the engine would make: `single_test`, `family_evaluation`, and the masked randomisation a reserve check needs | no |
| `lab/stat02_matrix.py` | Builds `admissibility.json` and `assessment.json` from a reporting run | no |
| `lab/stat02_run.py`, `lab/stat02_worlds.py` | Experiments and their null worlds | no |
| `docs/lab/results/stat02/admissibility.json` | The matrix `lab.stat02.admission` reads. Absent or unreadable: nothing is admitted | no |
| `docs/lab/results/stat02/core.patch` | Unapplied patch of `lab/engine.py` (43 lines added, 31 removed) | – |

## 2. Applying the patch

    git apply --check docs/lab/results/stat02/core.patch
    git apply docs/lab/results/stat02/core.patch
    python -m unittest discover -s tests -p 'test_lab_*.py'

The patch was generated against `lab/engine.py` at `ae7d4a48b77e48ad3d60336eb93e073562b41d65`
and touches three blocks only.

1. **`trial_statistics`, per-bar path.** `I.causal_block` and the batch test on
   `differential` are replaced by `stat02_engine.single_test`. New result fields:
   `rule_class`, `admission_cell`, `eligible`, `p_upper`, `p_lower`, `admitted_one_sided`,
   `admission_one_sided`. `admitted` and `admission` now describe the two-sided use, which is
   what the verdict `unadjusted_signal` is about. `block_bars` is gone (there are no blocks);
   `batch_bars` and `weight_memory` stay. For a price-path rule `batches` is `None`, `t` is the
   statistic standardised by its simulated null law and the interval uses normal quantiles.
2. **`evaluate_family`.** `family_matrix` and `E.sign_flip_max_t` are replaced by
   `stat02_engine.family_evaluation`. Every trial row keeps `t_batch` and `p_sign_flip`
   (`lab/campaign.py` `decide` reads only these) and gains `admitted`, `rule_class`,
   `tier_bars` and `reason`. `sign_flip` in the record becomes
   `{"method": "stat02_tiers", "tiers", "members", "p_global"}`; `batches`, `purge_gap`,
   `patterns` and `null_max_quantiles` are gone because there is no single calendar.
3. **`reserve_check`.** The one-sided p-value comes from `single_test` and the check needs the
   one-sided admission of the cell. A rule that follows returns has no one-sided admission
   (section 5), so its reserve check is `inconclusive`.

`differential`, `tranche_weights` and `family_matrix` are left in place: the tournament's
`i1_candidate` pipeline and `lab.benchmark` still call them.

## 3. What else has to change, outside the patch

These files belong to the coordinator or to other tasks; they are listed, not patched.

- `lab/policy.py`: add `stat02.py` and `stat02_engine.py` to `COMPUTE_PATH`, and
  `docs/lab/results/stat02/admissibility.json` to the protected paths. The matrix decides
  admission, so a change of the matrix must change the fingerprint.
- `lab/tournament.py`: register the candidate, for example
  `PIPELINES["stat02"] = pipeline("lab.stat02:pipeline")`. `python -m lab.tournament --pipeline
  lab.stat02:pipeline` works today without that line.
- `lab/campaign.py` `decide`: it already holds a candidate whose trial is not admitted. With
  the patch a family row carries its own `admitted` and `reason`; showing them in the decision
  record closes the gap STAT-01 reported (`Engine.decide` lacks a `not_admitted` flag).
- `lab/inference.py`: no change is required. `causal_block` stays as the statistic of STAT-01;
  its registry status should become `superseded` when the patch is applied.
- Compute fingerprint: it changes. `docs/lab/benchmark_dev.json`, the demo replay and every
  number quoted from them must be regenerated.

## 4. Tests that change when the patch is applied

Run on a separate worktree with the patch and the committed matrix:
`python -m unittest discover -s tests -p 'test_lab_*.py'` gave 353 tests, 11 failures and
4 errors (1 skipped), before the three tests of `lab.stat02_engine` were added. Three of the
failures are present without the patch as well
(`test_lab_adaptive.ValidationSplitTest`, `test_lab_markets_effects.TruthLabelTest`,
`test_lab_memory_acceptance.AcceptanceWorldsTest`, one test each). The other twelve assert the
STAT-01 behaviour the patch replaces, or a promotion that the fail-closed matrix of this run
refuses. They show what the patch changes; none was investigated beyond its assertion message.

| Test | Asserts | With the patch |
|---|---|---|
| `test_lab_engine.EngineTest.test_results_replay_and_do_not_depend_on_the_run` | `sign_flip["batches"]` | the key is gone; assert `sign_flip["tiers"]` |
| `test_lab_inference_core.CorePatchTest.test_engine_and_registry_agree` | `block_bars`, equality with `I.causal_block` | assert equality with `stat02.block_test` |
| `test_lab_inference_core.CorePatchTest.test_reserve_check_is_inconclusive_when_the_statistic_is_not_admitted` | `sign_flip["batches"]` | as above |
| `test_lab_adaptive.FullSpaceTest.test_a_declared_universe_runs_through_the_unmodified_engine_as_a_fixed_family` | `sign_flip["patterns"]` | the key is gone; the caller needs the number of sign changes from another field |
| `test_lab_inference_core.CorePatchTest.test_probe_a_price_rules_are_no_longer_biased` | price rules carry the reason `return-driven` | the reason names the class `price path` instead |
| `test_lab_inference_core.CorePatchTest.test_paths_without_an_admitted_statistic_cannot_be_promoted` | first rule admitted | its cell is not validated in the matrix of this run, so it is not admitted |
| `test_lab_engine.EngineTest.test_demo_runs_end_to_end` | reserve outcome `replicated` | `inconclusive`: the cell has no one-sided admission |
| `test_lab_engine.EngineTest.test_strong_planted_effect_is_promoted_frozen_and_checked_once_per_budget` | a held rule with the reason `redundant` | no such hold; depends on which members the matrix admits |
| `test_lab_memory.FingerprintTest.test_vacuous_condition_control_or_factor_buys_no_promotion_and_no_reserve_look` | one promotion | none |
| `test_lab_memory.NullRecordTest` (three tests) | verdicts `bounded_null` 3, `inconclusive` 3 | `bounded_null` 1, `inconclusive` 5 |

With a matrix that validates 8 of 130 cells the patched engine promotes and confirms almost
nothing. That is the fail-closed rule working as declared, and it is also the reason the patch
is not ready to apply before the matrix is rebuilt from an independent run.

`tests/test_lab_stat02*.py` do not depend on the patch.

## 5. Admission, as the engine sees it

    from lab import stat02 as S
    cls = S.classify(n, series, S.sources(n, ds))      # exogenous | responsive | price_path
    adm = S.admission(I.Trial(n, series), cls, use)    # use: "one_sided" | "two_sided"
    adm["eligible"], adm["validated"], adm["cell"], adm["status"], adm["reasons"]

- `eligible` is computed from the spec and the inputs alone: per-bar path, a `feature` or
  `product` signal, and either a price path without gaps (price-path rule) or at least six
  batches of the length the weights need (every other rule). It says the statistic can be
  computed. It is not evidence that the test holds its level.
- `validated` adds the matrix: the cell named by (class, horizon rounded up, bars rounded down,
  weight memory rounded up) was measured on reporting seeds in enough null worlds and met the
  criterion of the use in every one of them. Absent, incomplete and failed cells are refused
  alike, with the cell and its status in the reason.
- The class is an observable. A response that is too weak, later than six bars or not linear
  is classed `exogenous`; the statistic does not use the class for its centring, so such a rule
  is still computed without the bias of full-sample centring, and the null worlds `weak` and
  `endo` measure what it does to the level.
- Family members of the classes `responsive` and `price_path` are tested two-sided whatever
  the expected sign of the hypothesis.

## 6. Order of work for the coordinator

1. Re-run the reporting suite on seeds this task never saw (section 9 of `REPORT.md` gives the
   command and the expected run time) and rebuild the matrix from that run. The committed
   matrix was selected on the seeds that also measured it.
2. Decide the open question of section 8 of `REPORT.md` before applying the patch: whether a
   rule that follows returns may be promoted by the family test, which is valid two-sided at
   the family level, although its single one-sided test is not validated.
3. Apply the patch, update the tests of section 4 and the files of section 3, regenerate the
   benchmark outputs.
4. Windows was not run by this task.
