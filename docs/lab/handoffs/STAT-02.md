# STAT-02 handoff — statistical validity and discovery power

Branch `dev/stat-02`, started from `ae7d4a48b77e48ad3d60336eb93e073562b41d65` (verified with
`git cat-file -t` after fetching it). Single agent, no subagents, synthetic data only. Policy v6
stays active; nothing here authorises research on real outcomes, and a green synthetic result is
not market evidence.

Full results and reasoning: `docs/lab/results/stat02/REPORT.md`. Integration:
`docs/lab/results/stat02/INTEGRATION.md`. This file is the status and the resume point.

## Status

| Milestone | State | Commit |
|---|---|---|
| M1 candidate module, null worlds, experiment runner | done | `73ab7a2` |
| M2 tuning run, exploratory experiments | done | `d7c3007` |
| M3 candidate frozen, protocol and reporting seeds declared | done | `b56df2a` |
| M4 reporting run, matrix, assessment | done | `15be1f0` |
| M5 report, tables, post-hoc matrix, unapplied engine patch | done | `0f29617` |
| M6 report checked against the result files and corrected, this handoff | done | the commit that adds this file |

**Acceptance on the reporting seeds is partial. The task is finished as a diagnosis and a
candidate, not as an accepted method.** No criterion was relaxed, nothing was retuned after the
reporting run and no cell was re-run.

## Every original criterion

| Criterion | Result on reporting seeds | Met |
|---|---|---|
| (b) Each one-sided 5% rate: upper end of the two-sided 95% Wilson interval ≤ 7.5%, with ≥ 2 000 admitted simulations | 8 of 130 matrix cells validated, all exogenous; 61 failed, 61 incomplete. Per measurement: exogenous 1 247 pass / 26 fail / 527 incomplete; price path 29 / 7 / 74; responsive 268 / 298 / 1 668 | **No**, except in the 8 validated cells |
| (b) Absolute mean null t ≤ 0.1 | Largest among complete measurements: exogenous 0.23, price path 0.23, responsive 0.58 | **No**, except in the 8 validated cells |
| (c) Family false positives: upper bound ≤ 7.5% at 5% and ≤ 15% at 10% | 36 of 40 null family cells (I1 37, B1 16); the four failures have 6.3–6.5% at 5%. 12 of 12 tournament null and trap cells with 2 000 worlds (I1 7, B1 5). Three decoy cells have 500 worlds and cannot establish the bound | **No**: 4 of 40 fail |
| (d) Power ≥ 90% of B1 | Single tests: 42 of 64 cells (I1 38); all 22 failures are at 700 or 1 200 rows. Families: 7 of 16 cells (I1 4) | **No** |
| Positive control > 80% | 89.8% [86.8, 92.2] of 500 worlds for `lab.stat02:pipeline`; B1 90.2%, I1 0.0% | **Yes**, and only if rules on return-responsive columns may be promoted by the family test |

Two readings must not be confused with success:

- Several family cells pass because members are refused, not because they are calibrated. In
  six of the seven probe-B level families the family test admits on average 0.0–2.0 of 48
  members.
- The matrix was built on the same reporting seeds that measured it. A validated cell is a claim
  for seeds this task never saw.

## What was found

1. **Positive control.** The zero of I1 is the return-driven screen: with the screen put back
   into the STAT-02 pipeline, 0 of 500 worlds; without it 89.8%. All ten rules on the planted
   column respond to returns; the screen removes six and the remaining four do not carry the
   effect. The common family calendar is the second cause (26.0% with it, no screen).
2. **Single tests.** Causal centring is the main loss at short samples (ratio to B1 0.888 at
   700 rows, 0.971 at 2 500), then batch construction and batch-count admission. The STAT-02
   statistic recovers part of it (0.794 against 0.706 for I1 at 700 rows) and not enough.
3. **The screen conflates three cases.** They are now three classes computed from the spec and
   the inputs: `price_path` (recursive sign randomisation), `responsive` (computed, two-sided
   in families, one-sided not validated) and `exogenous` (causal batch test).
4. **Unresolved trade-off.** For a responsive column, criterion (b) for a single one-sided test
   and the positive control did not hold together with any method measured. This is a decision
   for the owner (`REPORT.md` section 8).
5. **Limits from the amount of data.** On 2 500 rows the search finds a true rule in about 10%
   of worlds at ideal Sharpe 1.0 and 4% at 0.5, for B1 and STAT-02 alike.

Approaches that failed or were not adopted are kept with their outputs in
`docs/lab/results/stat02/experiments/` and listed in `REPORT.md` section 5: skewness-corrected
t, within-batch centring, full-sample centring when no response is seen, centring by implied
exposure, a long-scale guard and a margin on the memory estimate, response-model recursive
randomisation (promising, not validated).

## Files

| File | Content |
|---|---|
| `lab/stat02.py` | Class of a rule, batch test, recursive sign randomisation, tiered family test, admission lookup, tournament pipelines |
| `lab/stat02_engine.py` | The calls an engine would make; added after the reporting run, called only by the unapplied patch; three tests of its own |
| `lab/stat02_worlds.py` | Null worlds `weak` and `endo`, random namespace 121 |
| `lab/stat02_run.py` | Tuning and reporting suites |
| `lab/stat02_matrix.py` | Admissibility matrix and assessment from a result file |
| `tests/test_lab_stat02.py` | 41 permanent tests |
| `docs/lab/results/stat02/PROTOCOL.md` | Protocol, committed at `b56df2a` before any reporting seed was evaluated |
| `docs/lab/results/stat02/report.json`, `report_tables.md` | Reporting run and its tables |
| `docs/lab/results/stat02/admissibility.json`, `assessment.json` | Declared fail-closed matrix and the numbers behind each criterion |
| `docs/lab/results/stat02/admissibility_pooled_posthoc.json` | Post hoc, not binding, not read by `lab.stat02.admission` |
| `docs/lab/results/stat02/tuning_v1.json`, `tuning_v2.json`, `experiments/` | Tuning runs and exploratory work |
| `docs/lab/results/stat02/core.patch`, `INTEGRATION.md` | Unapplied patch of `lab/engine.py` and what else has to change |

No file outside `lab/stat02*.py`, `tests/test_lab_stat02*.py`, `docs/lab/results/stat02/` and
this handoff differs from the base commit (`git diff --stat ae7d4a4 HEAD` lists only these).

## Seeds

Random namespace 121; streams are `[121, stream, seed]`. Allocations 101–107 of wave 1 and the
ranges of `lab.sizemap` were checked before the ranges were chosen; 122 and 123 are left for
GEN-01A and CONF-01A.

| Range | Use | State |
|---|---|---|
| 121 000 000–121 159 999, 121 200 000–121 254 999 | tuning suites | used for tuning |
| 121 490 000–121 496 999 | exploratory scripts | used for tuning |
| 121 500 000–121 599 999 | smoke run before the protocol commit; timings only, outputs deleted | **spent** |
| 121 600 000–121 759 999 | reporting, PLAN sections | **spent** |
| 121 800 000–121 854 999 | reporting, tournament cells | **spent** |

Acceptance needs fresh seeds outside all of these.

## Verification

Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1.

| Command | Result |
|---|---|
| `python -m unittest tests.test_lab_stat02` | 41 tests, all pass, none skipped |
| `python -m unittest discover -s tests` (branch as committed, patch not applied) | 836 tests: 833 pass or skip (1 skipped), **3 fail**. The same three fail at the base commit `ae7d4a4` and none is a STAT-02 test: `test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided`, `test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`, `test_lab_memory_acceptance.AcceptanceWorldsTest.test_campaign_split_on_one_world`. Not investigated or changed: the files are not owned by this task |
| `python -m lab.stat02_matrix docs/lab/results/stat02/report.json` | rebuilds `admissibility.json` and `assessment.json` exactly |
| `python docs/lab/results/stat02/summarise.py docs/lab/results/stat02/report.json` | reproduces `report_tables.md` exactly |
| `git apply --check docs/lab/results/stat02/core.patch` | applies to `lab/engine.py` at the base commit (43 lines added, 31 removed) |
| `python -m unittest discover -s tests -p 'test_lab_*.py'` in a separate worktree with the patch applied | 353 tests (run before the three adapter tests were added): 11 failures, 4 errors, 1 skipped. Three of the failures also occur without the patch; the other twelve are listed in `INTEGRATION.md` section 4 |

Not run: Windows, `python -m lab demo` and the development benchmark on a patched core, any
check on seeds other than those above. The reporting suite was run once (14 848 s on two
cores) and was not repeated to confirm bit-for-bit reproduction.

## Deviations from the protocol

1. The matrix builder as committed with the protocol put batch-test measurements of
   price-derived rules into price-path cells. Corrected while the run was in progress, after the
   finished `map` section had been seen.
2. `map_market` marked every rule a null. With regime drift four price-driven columns are
   entangled with returns in BENCH-01's own truth; `lab.stat02_matrix.true_null` excludes them.
   The run file is unchanged.
3. Recursive-test cells fell below 2 000 usable simulations (74 of 110) and are incomplete.
4. `family_flip` (1 000 simulations) and the decoy cells (500) were declared below 2 000.

The two corrections of the matrix builder were made with reporting results in view. They do not
change a constant of the method, but the matrix is for that reason not a clean preregistered
product and should be rebuilt from an independent run.

## Assumptions

- The drift stress of PLAN-01 (`RULE = ("stress", 0.01, 0.1)`) is the dependence a batch must
  survive.
- The recursive test assumes that the sign of a demeaned return is exchangeable given the past.
  It failed in `endo`, where shocks are skewed and volatility is asymmetric.
- A response of a feature to returns is looked for at lags 0–5 and as a linear correlation. A
  later, weaker or non-linear response is classed `exogenous`.
- Response strengths and asymmetry of the worlds `weak` and `endo` are choices of this task, not
  estimates from a market.

## Unresolved, stated plainly

1. Criteria (b), (c) and (d) are not met (table above).
2. One-sided inference for responsive features has no validated method. Whether such rules may
   be promoted by a two-sided family test is the owner's decision; without it the positive
   control is 0%.
3. Price-path rules are not validated in any matrix cell: too few usable simulations, and
   failure under asymmetric returns.
4. A response later than six bars is not seen by the classifier and inflates the lower tail of
   an "exogenous" cell (up to 8.4%, mean t −0.23).
5. Slow level families at 2 500 rows are refused, not tested. That is a limit of the number of
   independent observations.
6. `core.patch` changes record fields and breaks tests that assert STAT-01 behaviour
   (`INTEGRATION.md` section 4). It must not be applied before item 2 is decided.
7. `lab/policy.py` does not list the STAT-02 files or the matrix in the compute path; the file
   is coordinator-owned.

## Resume

1. Nothing of the assignment is open as work on this branch. Remaining items are decisions and
   an independent run.
2. Next action for the coordinator: decide item 2 above; then run
   `python -m lab.stat02_run --suite report --out <file>` on a fresh seed range (change
   `lab.stat02.SEEDS["report"]`; about 4.1 hours on two cores). Raise the reporting count of
   the `flip*` sections in `lab.stat02_run.PLAN` to at least 2 500 first, so that recursive-test
   cells do not fall below 2 000 usable simulations (a seed block holds 10 000). Rebuild the
   matrix with `python -m lab.stat02_matrix <file> --out <matrix> --assess <assessment>`.
   `report.json` carries `code_sha256`; `lab.stat02_run.code_sha256()` still returns the same
   value at this commit.
3. Only then follow `INTEGRATION.md` section 6.
4. If the method is developed further instead (response-model randomisation, a longer response
   window, a resampling that keeps the third moment), it needs new tuning seeds and a new
   protocol; the candidate measured here is the code at `b56df2a`.
