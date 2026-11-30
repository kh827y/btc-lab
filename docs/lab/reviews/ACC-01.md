# ACC-01 — independent reproduction and coordinator-seed measurements

Task ACC-01 of the P1 batch. Branch `dev/acc-01`, BASE
`95514f61bb82d6013dbfe18a4655c6a8d494901f` (`integration/p1-prep`). Synthetic data only.

This document reports numbers. It decides nothing about any task, method or gate: that is the
coordinator's part. The only statuses used are **agrees**, **disagrees**, **not reproduced**
and **not verifiable here**. "Agrees" means one thing: the worker's number and the number
measured here on seeds the worker did not use are within Monte Carlo error of each other under
the rule of section 2. It says nothing about whether the criterion itself is met.

Every table below is rendered by `validation/acc01/acc01_tables.py` from the files in
`validation/acc01/results/` (each carries the SHA-256 of the driver that wrote it); the prose
only points at the tables. `python validation/acc01/acc01_tables.py --check
validation/acc01/review_template.md docs/lab/reviews/ACC-01.md` fails when this file is not
what the result files render.

## 1. Summary of what was found

Part A, status per criterion (details in sections 5 to 7):

| Task | (a) | (b) | (c) | (d) | (e) | (f) |
|---|---|---|---|---|---|---|
| DATA-01 | agrees | agrees | agrees | not verifiable here (cross-OS); the recorded hashes are reproduced on Linux | agrees | agrees |
| DEC-01 | agrees | agrees | rules that do not read the price: agrees; rules that read the price: **disagrees** | agrees | agrees | not verifiable here (documentary) |
| MEM-01 | agrees | agrees | agrees | agrees | agrees | agrees |

Mismatches and other findings, each with its reproduction in section 10:

1. **DEC-01 (c), rules that read the price.** One of twelve comparisons is beyond the limit: the
   rate at which the engine's one-sided test rejects in the unfavourable direction for the
   deep-drawdown rule on the null regime world. The worker's number was measured on the B1 core.
   On the integrated candidate the same seeds give a different number, and that number is
   within Monte Carlo error of the coordinator-seed number (section 6.3).
2. **DEC-01 and MEM-01 result files are not reproduced exactly at BASE.** They are reproduced
   exactly at the task commits. At BASE every quantity that passes through the engine's test
   changes, and the MEM-01 measurement code itself was changed during integration
   (sections 6.2, 7.2).
3. **MEM-01 unresolved items** (section 7.4). A campaign's trial budget is not enforced by
   `Engine.run`; a later decision is blocked, but a candidate frozen before the overrun still
   gets its second reserve look. A closed family accepts further trials and reaches both a
   promotion and a second reserve look. No reserve look beyond the policy limit was seen.
4. **SEARCH-01 and VAL-01 sampled cells are not reproduced at BASE**; they are reproduced
   exactly at the task commits. VAL-01's own tests fail 2 of 18 at BASE (section 8).
5. **Ownership** (section 4): DEC-01 and MEM-01 commit result files under `docs/lab/results/`,
   which their rows of PLAN-01 §6.2 do not list; STAT-01 changes `tests/test_lab_engine.py`;
   the STAT-01 and MEM-01 core patches each add one module-level import line to
   `lab/engine.py`; MEM-01's core patch is not its last code commit.
6. Everything else that was run reproduces: DATA-01 byte for byte at the task commit and at
   BASE; the BENCH-01 and STAT-01 samples at both; STAT-02, CONF-01A and GEN-01A/B as their
   handoffs state.

## 2. Rules fixed before the runs

| What | File | Commit | Fixed before |
|---|---|---|---|
| Seed blocks, coordinator-seed allocation, sampling rule, agreement rule, ownership rule | `validation/acc01/declaration.json` | `817383d` | any draw from the report block of namespace 127 |
| The samples themselves | `validation/acc01/results/samples.json` | `9ea3731` | any sampled cell was run |
| DATA-01 and DEC-01 drivers, the script that applies the agreement rule | `acc01_data01.py`, `acc01_dec01.py`, `acc01_parta.py`, `acc01_decide.py` | `bd1e7c6` | stream 11 and the DEC-01 coordinator seeds |
| MEM-01 driver with the two reproductions | `acc01_mem01.py` | `7955852` | the MEM-01 coordinator seeds |
| Part B and Part C drivers | `acc01_partb.py`, `acc01_partc.py` | `cca0f3d` | the sampled cells |

No driver that writes a result file was changed after the commit named for it. Drivers were
tested before their runs on a separate block (127 900 000–127 999 999, DATA-01 stream 12) at
tiny counts; those outputs feed nothing.

**Agreement rule** (`declaration.json`, `agreement`). Worker = the number in the committed
result file. Coordinator = the same quantity at BASE on the coordinator seeds, with at least
the worker's number of simulations. Rates: counts on both sides, two-sided 95% Wilson
intervals, pooled two-proportion z (z = 0 when both rates are 0 or both are 1). Means: mean and
standard error on both sides, z from the two standard errors. A deterministic statement (an
identity residual against its tolerance, a hash, a flag) has no z: it agrees when it holds on
both sides. With m z-comparisons in a task, a comparison agrees when |z| ≤ Φ⁻¹(1 − α₃/(2m)),
α₃ = 0.0027 being the two-sided level of |z| ≤ 3; a criterion agrees when all its comparisons
do. This is one reading of "|z| ≤ 3 after a Bonferroni correction". The uncorrected flag
|z| ≤ 3 is shown beside every z ("beyond 3"), so the other reading can be taken from the same
tables. Where BASE differs from the worker's tree, a second z compares BASE on the worker's
seeds with BASE on the coordinator seeds (same code, different seeds); it is informational.

**Sampling rule** (`declaration.json`, `sampling`). Units of a task sorted by id, permuted by
`default_rng([127, stream, 50000000])`, taken greedily while the total of the worker's own
committed timings stays within the budget.

| Task | Committed file | Generator | Units | Sampled | Worker's own timing of the sample | Budget (s) | Units above the budget |
|---|---|---|---|---|---|---|---|
| BENCH-01 | docs/lab/results/bench01/dev_baseline.json | [127, 1, 50000000] | 64 | 10 | 359.1 of 3152.4 s | 360 | 0 |
| CONF-01A | docs/lab/results/conf01a/report.json | [127, 6, 50000000] | 29 | 25 | 532.5 of 1137.8 s | 600 | 0 |
| SEARCH-01 | docs/lab/results/search01/report.json | [127, 2, 50000000] | 27 | 2 | 355.2 of 7954.2 s | 360 | 5 |
| STAT-01 | docs/lab/results/stat01/report.json | [127, 3, 50000000] | 47 | 5 | 354.7 of 8348.3 s | 360 | 5 |
| STAT-02 | docs/lab/results/stat02/report.json | [127, 5, 50000000] | 80 | 7 | 1495.9 of 19043.8 s | 1500 | 0 |
| VAL-01 | validation/val01/result.json | [127, 4, 50000000] | 85 | 11 | 359.9 of 4273.2 s | 360 | 0 |

A unit whose own timing is above the budget cannot be drawn; such units are listed per task in
`results/samples.json` (`excluded_by_cost`). The Part B budget of 360 s of the worker's timing
was meant to keep the four runs of a task (BASE, task commit, two determinism runs) inside the
30 minutes the assignment allows; section 11 gives the times actually spent.

## 3. Coordinator seeds

The coordinator integers 127 000 000–127 099 999 are passed as `seed` to each task's own
generators, without editing a task file: DEC-01 through one extra in-memory entry of
`lab.decision.SEEDS`, MEM-01 by setting the module attribute `REPORT` of its measurement module
in memory. DATA-01's selfcheck takes a stream, not a seed offset; its fresh draws are stream 11
as the assignment prescribes (`[105, 11, seed]` with the selfcheck's own seed integers), so no
integer of the coordinator block is drawn for DATA-01. Ranges spent are listed in
`docs/lab/handoffs/ACC-01.md`.

Confirmation that no imported task used these integers (`results/seed_confirmation.json`): no
handoff, `WORKSTREAMS.md` or file changed by a task contains an integer of the block in any
digit grouping, and the seed ranges each task declares do not meet it. For DATA-01 the streams
in the committed results are 2 and 3, and stream 11 is mentioned nowhere.

| Task | Namespace | Files scanned | Integers of 127000000–127099999 found | Declared seed ranges | Result |
|---|---|---|---|---|---|
| BENCH-01 | 103 | 18 | 0 | tune 0-999, dev 1000-99999, oracle 100000-199999; protected seeds derive from an owner key; the handoff states that no key exists and that the protected suite was never run, so no such integer was drawn | confirmed |
| CONF-01A | 123 | 17 | 0 | test 0-999, tune 10000-19999, report 50000-99999 | confirmed |
| DATA-01 | 105 | 19 | 0 | streams 1 (tests), 2 (report), 3 (confirmation) of namespace 105; seed integers 0..trials-1 and 1000000+seed | confirmed |
| DEC-01 | 104 | 8 | 0 | development from 104000000, reporting from 104500000; selfcheck identity inputs, stream 99 seed 0 | confirmed |
| GEN-01A | 122 | 31 | 0 | fixture seeds 0-39 and latent seed 51 (namespace 122, streams 0-5) | confirmed |
| GEN-01B | 122 | 41 | 0 | fixture seeds 0-3 and 0-7 in artifacts, 0-39 and 51 in tests; stream 6 not drawn | confirmed |
| MEM-01 | 107 | 16 | 0 | tuning 107000000, report 107500000, tests 107900000; streams add 10000 | confirmed |
| SEARCH-01 | 106 | 9 | 0 | tuning from 106000000, reporting from 106500000 | confirmed |
| STAT-01 | 101 | 18 | 0 | stress worlds tune 10000 / report 50000; lab.worlds tune 200000 / report 300000 | confirmed |
| STAT-02 | 121 | 40 | 0 | every range of the handoff table, 121000000-121854999 | confirmed |
| VAL-01 | 102 | 19 | 0 | tuning from 0, reporting from 1000000, fixed inputs from 9000000 | confirmed |

## 4. Ownership

`git diff --name-only <base>..<task commit>` against the task's row of PLAN-01 §6.2 (wave 1,
plus the task's own handoff file) or against the files the handoff says it owns (post-I1
deliverables). Core-file hunks are attributed to the enclosing function. Source:
`results/ownership.json`; command: `python validation/acc01/acc01_ownership.py`.

| Task | Range | Commits | Paths changed | Paths outside the task's row | Core hunks outside the named functions |
|---|---|---|---|---|---|
| BENCH-01 | `a818d4b..6f632be` | 7 | 17 | none | no core file changed |
| CONF-01A | `ae7d4a4..47df02f` | 4 | 16 | none | no core file changed |
| DATA-01 | `a818d4b..08f8903` | 6 | 18 | none | no core file changed |
| DEC-01 | `a818d4b..06e5569` | 4 | 7 | `docs/lab/results/dec01/claim_ceilings.json`, `docs/lab/results/dec01/evaluation_report.json` | no core file changed |
| GEN-01A | `ae7d4a4..c890ca3` | 7 | 30 | none | no core file changed |
| GEN-01B | `c890ca3..aa418b9` | 3 | 40 | none | no core file changed |
| MEM-01 | `a818d4b..84a1fd0` | 6 | 15 | `docs/lab/results/mem01/acceptance.json`, `docs/lab/results/mem01/probe_c_after_core_patch.json`, `docs/lab/results/mem01/probe_c_before_b1.json`, `docs/lab/results/mem01/tuning.json` | 1 of 13 |
| SEARCH-01 | `a818d4b..2df9d47` | 10 | 8 | none | no core file changed |
| STAT-01 | `a818d4b..8573a7f` | 12 | 17 | `tests/test_lab_engine.py` | 1 of 16 |
| STAT-02 | `ae7d4a4..1b0b514` | 6 | 39 | none | no core file changed |
| VAL-01 | `a818d4b..32f394d` | 3 | 18 | none | no core file changed |

Core files, and whether the core patch is a separate final commit:

| Task | Core file or commit | Hunks | Definitions touched | Outside the named functions | Definitions added / later commits |
|---|---|---|---|---|---|
| MEM-01 | `lab/engine.py` | 5 | `<module>`, `Engine.decide`, `Engine.open_family` | lines 15+1 in <module> | none |
| MEM-01 | `lab/ledger_tools.py` | 5 | `<module>`, `summary` | none | none |
| MEM-01 | `lab/spec.py` | 3 | `concept_key` | none | none |
| MEM-01 | commit `d7e9862` | – | `lab/engine.py`, `lab/ledger_tools.py`, `lab/spec.py` | also touches: nothing else | 2 later commits: `6f25214` (docs/lab/results/mem01/acceptance.json, docs/lab/results/mem01/probe_c_after_core_patch.json, docs/lab/results/mem01/tuning.json, …); `84a1fd0` (docs/lab/RESEARCH_MEMORY.md, docs/lab/handoffs/MEM-01.md) |
| STAT-01 | `lab/engine.py` | 16 | `<module>`, `Engine.reserve_check`, `differential`, `family_matrix`, `tranche_weights`, `trial_statistics` | lines 17+1 in <module> | none |
| STAT-01 | commit `5765ee8` | – | `lab/engine.py` | also touches: `tests/test_lab_engine.py`, `tests/test_lab_inference_core.py` | 3 later commits: `9ecf6b4` (docs/lab/handoffs/STAT-01.md); `7887e4c` (docs/lab/results/stat01/probes_after.json); `8573a7f` (docs/lab/INFERENCE_VALIDITY.md, docs/lab/handoffs/STAT-01.md) |

What the tables show, task by task:

- **DATA-01, BENCH-01, SEARCH-01, VAL-01, STAT-02, CONF-01A, GEN-01A, GEN-01B:** no path outside
  the row or the declared files; no core file changed. GEN-01B changes the `lab/gen01a*.py`
  files that GEN-01A created, as its handoff states; the GEN-01A artifact directory is intact
  (section 9).
- **DEC-01:** two paths outside its row, both result files under `docs/lab/results/dec01/`.
  The handoff lists this as its deviation 1.
- **MEM-01:** four paths outside its row, all result files under `docs/lab/results/mem01/`
  (handoff deviation 4). The core patch is one commit that touches only the three core files.
  Twelve of its thirteen hunks are inside the functions the row names; the thirteenth is one
  module-level line of `lab/engine.py` (an import). `lab/ledger.py` is not changed. Two commits
  follow the core patch; the first changes owned code (`lab/campaign.py`, `lab/memory.py`, tests)
  and results, so the core patch is separate but not the last code commit (handoff deviation 7).
- **STAT-01:** one path outside its row, `tests/test_lab_engine.py`, changed in the core patch
  commit, which also adds `tests/test_lab_inference_core.py` (inside the row). Fifteen of the
  sixteen hunks of `lab/engine.py` are inside the named functions; the sixteenth is one
  module-level import line. One hunk is inside `Engine.reserve_check`; the script does not
  judge whether its lines are "the statistical lines" the row allows. The three commits after
  the core patch change documents and one result file.

Task files that the integrated candidate changed after the task commit (this is what "BASE
differs from the worker's tree" means in the sections below):

| Task | Task paths that differ between the task commit and BASE |
|---|---|
| BENCH-01 | `lab/tournament.py` +19 −10; `tests/test_lab_markets.py` +29 −5; `tests/test_lab_markets_effects.py` +43 −1 |
| CONF-01A | none |
| DATA-01 | none |
| DEC-01 | `lab/decision.py` +25 −20; `tests/test_lab_decision.py` +13 −9 |
| GEN-01A | `lab/gen01a.py` +354 −82; `lab/gen01a_generators.py` +187 −128; `lab/gen01a_grammar.py` +410 −146; `lab/gen01a_proposal.py` +267 −134; `lab/gen01a_redundancy.py` +170 −78; `lab/gen01a_taxonomy.py` +66 −33; `lab/gen01a_worlds.py` +9 −22; `tests/test_lab_gen01a.py` +64 −41 |
| GEN-01B | none |
| MEM-01 | `lab/campaign.py` +7 −2; `lab/engine.py` +61 −37; `tests/test_lab_memory.py` +29 −0; `tests/test_lab_memory_acceptance.py` +70 −10 |
| SEARCH-01 | `lab/adaptive.py` +16 −4; `tests/test_lab_adaptive.py` +18 −4 |
| STAT-01 | `lab/engine.py` +16 −42 |
| STAT-02 | none |
| VAL-01 | none |

## 5. DATA-01 (Part A)

### 5.1 Handoff verification

| Check | Command | Result |
|---|---|---|
| tests at base | python -m unittest discover -s tests -p test_lab_pit*.py | 86 ran, 0 failed, 0 errors, 0 skipped |
| tests at task commit | python -m unittest discover -s tests -p test_lab_pit*.py | 86 ran, 0 failed, 0 errors, 0 skipped |

### 5.2 Committed result files, regenerated with the worker's seeds

| Committed file | Command (worker's seeds) | At the task commit | At BASE |
|---|---|---|---|
| `lab/pit/selfcheck_result.json` | `python -m lab.pit.selfcheck ` | byte-identical (67 leaves) | byte-identical (67 leaves) |
| `lab/pit/selfcheck_stream3.json` | `python -m lab.pit.selfcheck --stream 3 --trials 2000 --markets 24` | byte-identical (67 leaves) | byte-identical (67 leaves) |

Both regenerations are byte-identical to the committed files at the task commit and at BASE
(`results/data01.json`, `reproduction.*.byte_identical`), and a third run at BASE under another
hash seed and time zone is byte-identical as well.

### 5.3 Criteria

Fresh draws: `python -m lab.pit.selfcheck --stream 11 --trials 2000 --markets 24` at BASE, the
size of the worker's own confirmation run on stream 3 and four times its reporting run on
stream 2. Each rate is compared with both worker files.

Comparisons with a z: 28 (declared 28); Bonferroni-corrected limit |z| ≤ 3.899.

| Criterion | z-comparisons | Exact statements holding on both sides | Largest \|z\| | Beyond 3 | Beyond the limit | Numbers identical at the task commit | Numbers identical at BASE (worker's seeds) | Largest change at BASE | Status |
|---|---|---|---|---|---|---|---|---|---|
| (a) | 4 | 2 of 2 | 0 (`a/a_truncation.violations@stream2`) | 0 | 0 | 4 of 4 | 4 of 4 | 0 | agrees |
| (b) | 12 | 2 of 2 | 0.817 (`b/b_latest_value_control.random_stores.differs_from_as_of@stream2`) | 0 | 0 | 12 of 12 | 12 of 12 | 0 | agrees |
| (c) | 2 | 2 of 2 | 0 (`c/c_permissions.refused@stream2`) | 0 | 0 | 2 of 2 | 2 of 2 | 0 | agrees |
| (d) the recorded hashes, on this operating system only | 0 | 2 of 2 | – | 0 | 0 | 0 of 0 | 0 of 0 | – | agrees |
| (e) | 6 | 2 of 2 | 0 (`e/e_gaps.mismatches@stream2`) | 0 | 0 | 6 of 6 | 6 of 6 | 0 | agrees |
| (f) | 4 | 2 of 2 | 0 (`f/f_measurement.later_knowledge_changed_report@stream2`) | 0 | 0 | 4 of 4 | 4 of 4 | 0 | agrees |
| (d) snapshot hashes are identical across operating systems. Reason: one operating system (Linux x86-64) in this workspace; the three recorded snapshot hashes are reproduced on it at the task commit and at BASE, see criterion d | – | – | – | – | – | – | – | – | not verifiable here |

Criterion (d) asks for identical snapshot hashes across operating systems. This workspace has
one (Linux x86-64), so (d) is **not verifiable here**; what can be said is that the three
recorded hashes are reproduced on it at the task commit, at BASE and in the stream-11 run. The
handoff reports a Windows run through CI; it was not repeated.

### 5.4 Integrated behaviour

No DATA-01 file differs between the task commit and BASE, and every number is identical at
BASE.

### 5.5 Numbers

| Criterion | Worker's number (file, key) | Worker's seeds, task commit | Worker's seeds, BASE | Coordinator seeds, BASE | z (worker vs coordinator) | z (BASE worker's seeds vs coordinator) | Agree |
|---|---|---|---|---|---|---|---|
| a | 0/500 = 0.00% [0.00%, 0.76%]<br>`lab/pit/selfcheck_result.json: checks.a_truncation.violations / trials` | identical | identical | 0/2000 = 0.00% [0.00%, 0.19%] | +0.00 | +0.00 | agrees |
| a | 0/1000 = 0.00% [0.00%, 0.38%]<br>`lab/pit/selfcheck_result.json: checks.a_truncation.hash_mismatches / hash_comparisons` | identical | identical | 0/4000 = 0.00% [0.00%, 0.10%] | +0.00 | +0.00 | agrees |
| b | 498/500 = 99.60% [98.55%, 99.89%]<br>`lab/pit/selfcheck_result.json: checks.b_latest_value_control.random_stores.differs_from_as_of / trials` | identical | identical | 1996/2000 = 99.80% [99.49%, 99.92%] | -0.82 | -0.82 | agrees |
| b | 367/500 = 73.40% [69.36%, 77.08%]<br>`lab/pit/selfcheck_result.json: checks.b_latest_value_control.random_stores.fails_truncation / trials` | identical | identical | 1441/2000 = 72.05% [70.04%, 73.97%] | +0.60 | +0.60 | agrees |
| b | 124/500 = 24.80% [21.22%, 28.77%]<br>`lab/pit/selfcheck_result.json: checks.b_latest_value_control.random_stores.constant_lag_fails_truncation / trials` | identical | identical | 462/2000 = 23.10% [21.31%, 25.00%] | +0.80 | +0.80 | agrees |
| b | 0/2160 = 0.00% [0.00%, 0.18%]<br>`lab/pit/selfcheck_result.json: checks.b_latest_value_control.revised_fixture.as_of_violations / cuts` | identical | identical | 0/4320 = 0.00% [0.00%, 0.09%] | +0.00 | +0.00 | agrees |
| b | 12/12 = 100.00% [75.75%, 100.00%]<br>`lab/pit/selfcheck_result.json: checks.b_latest_value_control.revised_fixture.fixtures_where_control_differs / fixtures` | identical | identical | 24/24 = 100.00% [86.20%, 100.00%] | +0.00 | +0.00 | agrees |
| b | 12/12 = 100.00% [75.75%, 100.00%]<br>`lab/pit/selfcheck_result.json: checks.b_latest_value_control.revised_fixture.fixtures_where_control_fails / fixtures` | identical | identical | 24/24 = 100.00% [86.20%, 100.00%] | +0.00 | +0.00 | agrees |
| c | 6/6 = 100.00% [60.97%, 100.00%]<br>`lab/pit/selfcheck_result.json: checks.c_permissions.refused / attempts` | identical | identical | 6/6 = 100.00% [60.97%, 100.00%] | +0.00 | +0.00 | agrees |
| e | 0/8640 = 0.00% [0.00%, 0.04%]<br>`lab/pit/selfcheck_result.json: checks.e_gaps.mismatches / cells_checked` | identical | identical | 0/17280 = 0.00% [0.00%, 0.02%] | +0.00 | +0.00 | agrees |
| e | 0/8640 = 0.00% [0.00%, 0.04%]<br>`lab/pit/selfcheck_result.json: checks.e_gaps.cells_not_copied / cells_checked` | identical | identical | 0/17280 = 0.00% [0.00%, 0.02%] | +0.00 | +0.00 | agrees |
| e | 0/2254 = 0.00% [0.00%, 0.17%]<br>`lab/pit/selfcheck_result.json: checks.e_gaps.late_start_bars_filled / late_start_bars` | identical | identical | 0/4766 = 0.00% [0.00%, 0.08%] | +0.00 | +0.00 | agrees |
| f | 0/12 = 0.00% [0.00%, 24.25%]<br>`lab/pit/selfcheck_result.json: checks.f_measurement.later_knowledge_changed_report / fixtures` | identical | identical | 0/24 = 0.00% [0.00%, 13.80%] | +0.00 | +0.00 | agrees |
| f | 0/12 = 0.00% [0.00%, 24.25%]<br>`lab/pit/selfcheck_result.json: checks.f_measurement.value_relabelling_changed_report / fixtures` | identical | identical | 0/24 = 0.00% [0.00%, 13.80%] | +0.00 | +0.00 | agrees |
| a | 0/2000 = 0.00% [0.00%, 0.19%]<br>`lab/pit/selfcheck_stream3.json: checks.a_truncation.violations / trials` | identical | identical | 0/2000 = 0.00% [0.00%, 0.19%] | +0.00 | +0.00 | agrees |
| a | 0/4000 = 0.00% [0.00%, 0.10%]<br>`lab/pit/selfcheck_stream3.json: checks.a_truncation.hash_mismatches / hash_comparisons` | identical | identical | 0/4000 = 0.00% [0.00%, 0.10%] | +0.00 | +0.00 | agrees |
| b | 1996/2000 = 99.80% [99.49%, 99.92%]<br>`lab/pit/selfcheck_stream3.json: checks.b_latest_value_control.random_stores.differs_from_as_of / trials` | identical | identical | 1996/2000 = 99.80% [99.49%, 99.92%] | +0.00 | +0.00 | agrees |
| b | 1431/2000 = 71.55% [69.53%, 73.48%]<br>`lab/pit/selfcheck_stream3.json: checks.b_latest_value_control.random_stores.fails_truncation / trials` | identical | identical | 1441/2000 = 72.05% [70.04%, 73.97%] | -0.35 | -0.35 | agrees |
| b | 454/2000 = 22.70% [20.92%, 24.59%]<br>`lab/pit/selfcheck_stream3.json: checks.b_latest_value_control.random_stores.constant_lag_fails_truncation / trials` | identical | identical | 462/2000 = 23.10% [21.31%, 25.00%] | -0.30 | -0.30 | agrees |
| b | 0/4320 = 0.00% [0.00%, 0.09%]<br>`lab/pit/selfcheck_stream3.json: checks.b_latest_value_control.revised_fixture.as_of_violations / cuts` | identical | identical | 0/4320 = 0.00% [0.00%, 0.09%] | +0.00 | +0.00 | agrees |
| b | 24/24 = 100.00% [86.20%, 100.00%]<br>`lab/pit/selfcheck_stream3.json: checks.b_latest_value_control.revised_fixture.fixtures_where_control_differs / fixtures` | identical | identical | 24/24 = 100.00% [86.20%, 100.00%] | +0.00 | +0.00 | agrees |
| b | 24/24 = 100.00% [86.20%, 100.00%]<br>`lab/pit/selfcheck_stream3.json: checks.b_latest_value_control.revised_fixture.fixtures_where_control_fails / fixtures` | identical | identical | 24/24 = 100.00% [86.20%, 100.00%] | +0.00 | +0.00 | agrees |
| c | 6/6 = 100.00% [60.97%, 100.00%]<br>`lab/pit/selfcheck_stream3.json: checks.c_permissions.refused / attempts` | identical | identical | 6/6 = 100.00% [60.97%, 100.00%] | +0.00 | +0.00 | agrees |
| e | 0/17280 = 0.00% [0.00%, 0.02%]<br>`lab/pit/selfcheck_stream3.json: checks.e_gaps.mismatches / cells_checked` | identical | identical | 0/17280 = 0.00% [0.00%, 0.02%] | +0.00 | +0.00 | agrees |
| e | 0/17280 = 0.00% [0.00%, 0.02%]<br>`lab/pit/selfcheck_stream3.json: checks.e_gaps.cells_not_copied / cells_checked` | identical | identical | 0/17280 = 0.00% [0.00%, 0.02%] | +0.00 | +0.00 | agrees |
| e | 0/4542 = 0.00% [0.00%, 0.08%]<br>`lab/pit/selfcheck_stream3.json: checks.e_gaps.late_start_bars_filled / late_start_bars` | identical | identical | 0/4766 = 0.00% [0.00%, 0.08%] | +0.00 | +0.00 | agrees |
| f | 0/24 = 0.00% [0.00%, 13.80%]<br>`lab/pit/selfcheck_stream3.json: checks.f_measurement.later_knowledge_changed_report / fixtures` | identical | identical | 0/24 = 0.00% [0.00%, 13.80%] | +0.00 | +0.00 | agrees |
| f | 0/24 = 0.00% [0.00%, 13.80%]<br>`lab/pit/selfcheck_stream3.json: checks.f_measurement.value_relabelling_changed_report / fixtures` | identical | identical | 0/24 = 0.00% [0.00%, 13.80%] | +0.00 | +0.00 | agrees |
| a | holds<br>`lab/pit/selfcheck_result.json: checks` | holds | holds | holds | – | – | agrees |
| a | holds<br>`lab/pit/selfcheck_stream3.json: checks` | holds | holds | holds | – | – | agrees |
| b | holds<br>`lab/pit/selfcheck_result.json: checks` | holds | holds | holds | – | – | agrees |
| b | holds<br>`lab/pit/selfcheck_stream3.json: checks` | holds | holds | holds | – | – | agrees |
| c | holds<br>`lab/pit/selfcheck_result.json: checks` | holds | holds | holds | – | – | agrees |
| c | holds<br>`lab/pit/selfcheck_stream3.json: checks` | holds | holds | holds | – | – | agrees |
| d | holds (literal evaluate: fd9a7aa828c51a7b1bb955fbc99f83d26337fed28a61c4ebe54128b56aa244ee; literal explore: 18ce912757bcb0a1e868690825fdd2c6b1ecc5b89a3af5ff9538ec3291955740; market evaluate: db56d906b299126dfdade82f3433e35efa7a5d4dc1a8bc8e6f494c5e3670539f)<br>`lab/pit/selfcheck_result.json: checks` | holds (literal evaluate: fd9a7aa828c51a7b1bb955fbc99f83d26337fed28a61c4ebe54128b56aa244ee; literal explore: 18ce912757bcb0a1e868690825fdd2c6b1ecc5b89a3af5ff9538ec3291955740; market evaluate: db56d906b299126dfdade82f3433e35efa7a5d4dc1a8bc8e6f494c5e3670539f) | holds (literal evaluate: fd9a7aa828c51a7b1bb955fbc99f83d26337fed28a61c4ebe54128b56aa244ee; literal explore: 18ce912757bcb0a1e868690825fdd2c6b1ecc5b89a3af5ff9538ec3291955740; market evaluate: db56d906b299126dfdade82f3433e35efa7a5d4dc1a8bc8e6f494c5e3670539f) | holds (literal evaluate: fd9a7aa828c51a7b1bb955fbc99f83d26337fed28a61c4ebe54128b56aa244ee; literal explore: 18ce912757bcb0a1e868690825fdd2c6b1ecc5b89a3af5ff9538ec3291955740; market evaluate: db56d906b299126dfdade82f3433e35efa7a5d4dc1a8bc8e6f494c5e3670539f) | – | – | agrees |
| d | holds (literal evaluate: fd9a7aa828c51a7b1bb955fbc99f83d26337fed28a61c4ebe54128b56aa244ee; literal explore: 18ce912757bcb0a1e868690825fdd2c6b1ecc5b89a3af5ff9538ec3291955740; market evaluate: db56d906b299126dfdade82f3433e35efa7a5d4dc1a8bc8e6f494c5e3670539f)<br>`lab/pit/selfcheck_stream3.json: checks` | holds (literal evaluate: fd9a7aa828c51a7b1bb955fbc99f83d26337fed28a61c4ebe54128b56aa244ee; literal explore: 18ce912757bcb0a1e868690825fdd2c6b1ecc5b89a3af5ff9538ec3291955740; market evaluate: db56d906b299126dfdade82f3433e35efa7a5d4dc1a8bc8e6f494c5e3670539f) | holds (literal evaluate: fd9a7aa828c51a7b1bb955fbc99f83d26337fed28a61c4ebe54128b56aa244ee; literal explore: 18ce912757bcb0a1e868690825fdd2c6b1ecc5b89a3af5ff9538ec3291955740; market evaluate: db56d906b299126dfdade82f3433e35efa7a5d4dc1a8bc8e6f494c5e3670539f) | holds (literal evaluate: fd9a7aa828c51a7b1bb955fbc99f83d26337fed28a61c4ebe54128b56aa244ee; literal explore: 18ce912757bcb0a1e868690825fdd2c6b1ecc5b89a3af5ff9538ec3291955740; market evaluate: db56d906b299126dfdade82f3433e35efa7a5d4dc1a8bc8e6f494c5e3670539f) | – | – | agrees |
| e | holds<br>`lab/pit/selfcheck_result.json: checks` | holds | holds | holds | – | – | agrees |
| e | holds<br>`lab/pit/selfcheck_stream3.json: checks` | holds | holds | holds | – | – | agrees |
| f | holds (outcome like keys: []; times after as of: 0)<br>`lab/pit/selfcheck_result.json: checks` | holds (outcome like keys: []; times after as of: 0) | holds (outcome like keys: []; times after as of: 0) | holds (outcome like keys: []; times after as of: 0) | – | – | agrees |
| f | holds (outcome like keys: []; times after as of: 0)<br>`lab/pit/selfcheck_stream3.json: checks` | holds (outcome like keys: []; times after as of: 0) | holds (outcome like keys: []; times after as of: 0) | holds (outcome like keys: []; times after as of: 0) | – | – | agrees |

## 6. DEC-01 (Part A)

### 6.1 Handoff verification

| Check | Command | Result |
|---|---|---|
| selfcheck at base | python -m lab.decision --selfcheck --workers 2 | {"exit": 0, "largest_abs_z": 2.8655736812234434, "passed": true, "z_limit": 3.7033560215586094} |
| selfcheck at task commit | python -m lab.decision --selfcheck --workers 2 | {"exit": 0, "largest_abs_z": 2.8655736812234434, "passed": true, "z_limit": 3.7033560215586094} |
| tables at base | python -m lab.decision --tables <the two committed files> | {"distinct_table_rows": 138, "exit": 0, "table_rows": 142, "table_rows_found_verbatim_in_document": 138} |
| tests at base | python -m unittest tests.test_lab_decision tests.test_lab_decision_worlds | 36 ran, 0 failed, 0 errors, 0 skipped |
| tests at task commit | python -m unittest tests.test_lab_decision tests.test_lab_decision_worlds | 36 ran, 0 failed, 0 errors, 0 skipped |

The selfcheck check that compares the log-form skill with the engine has another name at BASE
(`a_skill_equals_engine_sample_covariance`) than at the task commit
(`a_skill_equals_engine_timing_cov`): the integrated `lab/decision.py` compares with the
engine's sample covariance, not with its corrected timing statistic. Every table row that
`python -m lab.decision --tables` renders from the two committed files is found verbatim in
`docs/lab/DECISION_EVALUATION.md`.

### 6.2 Committed result files, regenerated with the worker's seeds

| Committed file | Command (worker's seeds) | At the task commit | At BASE |
|---|---|---|---|
| `docs/lab/results/dec01/claim_ceilings.json` | `python -m lab.decision --ceilings --suite report --sims 1000 --risk-sims 500 --workers 2 --out <file>` | identical (873 leaves) | 199 of 873 leaves differ (1 keys on one side only); largest numeric difference 0.0822 |
| `docs/lab/results/dec01/evaluation_report.json` | `python -m lab.decision --report --suite report --sims 2000 --risk-sims 400 --workers 2 --out <file>` | identical (1007 leaves) | 36 of 1007 leaves differ (1 keys on one side only); largest numeric difference 0.0511 |

At the task commit both files are reproduced exactly. At BASE they are not. The differing
leaves of `evaluation_report.json` are the code hash, the compute fingerprint, one added key
(`decision_inference_status`) and, in each of the eleven D1 cells, the rejection rate of the
engine's one-sided test with its two interval ends. No measured mean changes: every mean of the
file is identical at BASE (column "Numbers identical at BASE" below; the rows that differ are
the rejection rates). In `claim_ceilings.json` the differing leaves are again the two hashes,
the added key and quantities that pass through the engine's test: the rejection rates of the
state rules and of the timing-power table, and the minimum detectable effects derived from the
latter. `results/dec01.json` (`reproduction`) holds the counts, the largest numeric difference
and the first differing paths of each file; the full list is one comparison of the committed
file with the regenerated one.

### 6.3 Criteria

Coordinator seeds: the task's own `report()` and `ceilings()` with seed integers from
127 000 000, 2000 worlds per D1 cell and 400 per risk cell, 1000 and 500 for the ceilings, as
the worker ran them. Identities and pilot arithmetic on 200 worlds from 127 002 000.

Comparisons with a z: 72 (declared 72); Bonferroni-corrected limit |z| ≤ 4.122.

| Criterion | z-comparisons | Exact statements holding on both sides | Largest \|z\| | Beyond 3 | Beyond the limit | Numbers identical at the task commit | Numbers identical at BASE (worker's seeds) | Largest change at BASE | Status |
|---|---|---|---|---|---|---|---|---|---|
| (a) | 0 | 1 of 1 | – | 0 | 0 | 0 of 0 | 0 of 0 | – | agrees |
| (b) | 0 | 1 of 1 | – | 0 | 0 | 0 of 0 | 0 of 0 | – | agrees |
| (c) rules that do not read the price | 36 | 0 of 0 | 1.18 (`state/regime/skill_true_drift`) | 0 | 0 | 36 of 36 | 29 of 36 | 0.007 | agrees |
| (c) rules that read the price | 12 | 0 of 0 | 4.47 (`state/deep_drawdown/reject_unfavourable`) | 1 | 1 | 12 of 12 | 7 of 12 | 0.0762 | disagrees |
| (d) | 24 | 0 of 0 | 2.64 (`d1/regime_k7/reject_skill`) | 0 | 0 | 24 of 24 | 19 of 24 | 0.051 | agrees |
| (e) | 0 | 1 of 1 | – | 0 | 0 | 0 of 0 | 0 of 0 | – | agrees |
| (f) the document states plainly which questions cannot be tested and why. Reason: documentary criterion with no number; the script confirms only that the section exists | – | – | – | – | – | – | – | – | not verifiable here |

- **(a), (b)** have no rate. The worker's evidence is the test file and the selfcheck, which
  pass at the task commit and at BASE. On the coordinator-seed worlds the driver recomputes the
  identities and the pilot card's formulas independently; the largest residuals are in the
  last table of this section and are all inside the tolerances the task's own tests use.
- **(c) is reported for the two kinds of rule apart**, as the assignment asks. For rules that do
  not read the price all 36 comparisons are within the limit. For rules that read the price
  (the `dip` cell and the state rules `trend` and `deep_drawdown`) eleven of twelve are; the
  twelfth is `state/deep_drawdown/reject_unfavourable`: the worker's file has 139 of 998, the
  coordinator seeds at BASE give 77 of 999, z = +4.47 against a limit of 4.12. The same seeds
  as the worker's, run at BASE, give 63 of 998, and that number against the coordinator's has
  z = −1.22. So the two numbers that disagree were produced by different inference cores, and
  the two numbers produced by the same core do not disagree. This is a measurement, not a
  reading of which core is right.
- The handoff reports (c) as met only for rules that do not read the price. The numbers behind
  that statement (the rejection rate of the `dip` rule and of the deep-drawdown rule) are the
  ones that change at BASE; see the rows `d1/null_garch_k7_dip/reject_skill` and
  `state/deep_drawdown/*` in section 6.5.
- **The task's own rule** (every exact comparison within its Bonferroni limit at a familywise
  1%) evaluated by the task's code on the coordinator seeds: all 47 comparisons within the
  limit of 3.70, largest |z| 2.08 (`results/dec01.json`, `coordinator.evaluation`). On the
  worker's seeds the largest is 1.41, at the task commit and at BASE.
- **(e)**: `illustrative` is true in the two committed files, in their regenerations and in the
  coordinator-seed documents; the problem and pilot parameter labels read `illustrative`.
- **(f)** is a documentary criterion without a number: **not verifiable here**. The script
  records only that `docs/lab/DECISION_EVALUATION.md` has a section "9. Questions that cannot
  be tested, and why" (`results/dec01.json`, `document.f`).

### 6.4 Integrated behaviour

`lab/decision.py` and `tests/test_lab_decision.py` differ between the task commit and BASE,
and BASE contains the STAT-01 core patch. Per criterion: the means behind (c) and (d) do not
change at all; the rejection rates behind (c) and (d) change in every cell (largest change per
criterion in the table above, each row in section 6.5); (a), (b), (e) hold on both trees.

### 6.5 Numbers

| Criterion | Worker's number (file, key) | Worker's seeds, task commit | Worker's seeds, BASE | Coordinator seeds, BASE | z (worker vs coordinator) | z (BASE worker's seeds vs coordinator) | Agree |
|---|---|---|---|---|---|---|---|
| c (no price) | -4.091e-05 ± 5.29e-05 (n 2000) [-0.0001446, 6.284e-05]<br>`evaluation_report.json: cells[null_iid_k7].measured.drift_free_value` | identical | identical | -1.621e-05 ± 5.4e-05 (n 2000) [-0.000122, 8.957e-05] | -0.33 | -0.33 | agrees |
| c (no price) | -2.512e-05 ± 3.31e-05 (n 2000) [-8.994e-05, 3.97e-05]<br>`evaluation_report.json: cells[null_iid_k7].measured.ratio_skill` | identical | identical | 2.149e-05 ± 3.29e-05 (n 2000) [-4.304e-05, 8.603e-05] | -1.00 | -1.00 | agrees |
| c (no price) | -0.0002152 ± 5.3e-05 (n 2000) [-0.000319, -0.0001113]<br>`evaluation_report.json: cells[null_iid_k7].measured.ratio_value` | identical | identical | -0.0001902 ± 5.41e-05 (n 2000) [-0.0002961, -8.421e-05] | -0.33 | -0.33 | agrees |
| c (no price) | -2.768e-05 ± 3.31e-05 (n 2000) [-9.248e-05, 3.713e-05]<br>`evaluation_report.json: cells[null_iid_k7].measured.skill` | identical | identical | 1.869e-05 ± 3.29e-05 (n 2000) [-4.572e-05, 8.311e-05] | -0.99 | -0.99 | agrees |
| c (no price) | -0.0009729 ± 4.08e-05 (n 2000) [-0.001053, -0.000893]<br>`evaluation_report.json: cells[null_iid_k7].measured.split_value` | identical | identical | -0.001001 ± 4.18e-05 (n 2000) [-0.001082, -0.0009187] | +0.47 | +0.47 | agrees |
| c (no price) | -0.001789 ± 5.3e-05 (n 2000) [-0.001893, -0.001685]<br>`evaluation_report.json: cells[null_iid_k7].measured.value` | identical | identical | -0.001764 ± 5.39e-05 (n 2000) [-0.00187, -0.001658] | -0.33 | -0.33 | agrees |
| c (no price) | -0.003444 ± 5.61e-05 (n 2000) [-0.003554, -0.003334]<br>`evaluation_report.json: cells[null_iid_k7].measured.wealth_value` | identical | identical | -0.003418 ± 5.72e-05 (n 2000) [-0.00353, -0.003306] | -0.32 | -0.32 | agrees |
| c (no price) | 109/2000 = 5.45% [4.54%, 6.53%]<br>`evaluation_report.json: cells[null_iid_k7].informational.reject_skill_one_sided_5pct` | identical | 104/2000 = 5.20% [4.31%, 6.26%] | 97/2000 = 4.85% [3.99%, 5.88%] | +0.86 | +0.51 | agrees |
| c (no price) | -4.091e-05 ± 5.29e-05 (n 2000) [-0.0001446, 6.284e-05]<br>`evaluation_report.json: cells[null_iid_k7_yield].measured.drift_free_value` | identical | identical | -1.621e-05 ± 5.4e-05 (n 2000) [-0.000122, 8.957e-05] | -0.33 | -0.33 | agrees |
| c (no price) | -2.529e-05 ± 3.33e-05 (n 2000) [-9.057e-05, 3.998e-05]<br>`evaluation_report.json: cells[null_iid_k7_yield].measured.ratio_skill` | identical | identical | 2.164e-05 ± 3.32e-05 (n 2000) [-4.335e-05, 8.663e-05] | -1.00 | -1.00 | agrees |
| c (no price) | 0.003292 ± 5.35e-05 (n 2000) [0.003187, 0.003397]<br>`evaluation_report.json: cells[null_iid_k7_yield].measured.ratio_value` | identical | identical | 0.003316 ± 5.48e-05 (n 2000) [0.003209, 0.003424] | -0.32 | -0.32 | agrees |
| c (no price) | -2.768e-05 ± 3.31e-05 (n 2000) [-9.248e-05, 3.713e-05]<br>`evaluation_report.json: cells[null_iid_k7_yield].measured.skill` | identical | identical | 1.869e-05 ± 3.29e-05 (n 2000) [-4.572e-05, 8.311e-05] | -0.99 | -0.99 | agrees |
| c (no price) | 0.002527 ± 4.09e-05 (n 2000) [0.002447, 0.002607]<br>`evaluation_report.json: cells[null_iid_k7_yield].measured.split_value` | identical | identical | 0.002499 ± 4.19e-05 (n 2000) [0.002417, 0.002581] | +0.47 | +0.47 | agrees |
| c (no price) | 0.001707 ± 5.29e-05 (n 2000) [0.001604, 0.001811]<br>`evaluation_report.json: cells[null_iid_k7_yield].measured.value` | identical | identical | 0.001732 ± 5.41e-05 (n 2000) [0.001626, 0.001838] | -0.32 | -0.32 | agrees |
| c (no price) | 0.0001366 ± 5.5e-05 (n 2000) [2.879e-05, 0.0002443]<br>`evaluation_report.json: cells[null_iid_k7_yield].measured.wealth_value` | identical | identical | 0.0001605 ± 5.63e-05 (n 2000) [5.01e-05, 0.0002708] | -0.30 | -0.30 | agrees |
| c (no price) | 109/2000 = 5.45% [4.54%, 6.53%]<br>`evaluation_report.json: cells[null_iid_k7_yield].informational.reject_skill_one_sided_5pct` | identical | 104/2000 = 5.20% [4.31%, 6.26%] | 97/2000 = 4.85% [3.99%, 5.88%] | +0.86 | +0.51 | agrees |
| c (no price) | 5.813e-05 ± 5.19e-05 (n 2000) [-4.359e-05, 0.0001599]<br>`evaluation_report.json: cells[null_garch_k7].measured.drift_free_value` | identical | identical | 0.00011 ± 5.29e-05 (n 2000) [6.356e-06, 0.0002137] | -0.70 | -0.70 | agrees |
| c (no price) | 1.364e-06 ± 3.29e-05 (n 2000) [-6.303e-05, 6.576e-05]<br>`evaluation_report.json: cells[null_garch_k7].measured.skill` | identical | identical | 3.989e-05 ± 3.31e-05 (n 2000) [-2.508e-05, 0.0001049] | -0.83 | -0.83 | agrees |
| c (no price) | -0.001692 ± 5.19e-05 (n 2000) [-0.001793, -0.00159]<br>`evaluation_report.json: cells[null_garch_k7].measured.value` | identical | identical | -0.00164 ± 5.29e-05 (n 2000) [-0.001744, -0.001536] | -0.70 | -0.70 | agrees |
| c (no price) | 104/2000 = 5.20% [4.31%, 6.26%]<br>`evaluation_report.json: cells[null_garch_k7].informational.reject_skill_one_sided_5pct` | identical | 94/2000 = 4.70% [3.86%, 5.72%] | 95/2000 = 4.75% [3.90%, 5.77%] | +0.65 | -0.07 | agrees |
| c (no price) | 0.0002624 ± 0.000187 (n 2000) [-0.0001034, 0.0006281]<br>`evaluation_report.json: cells[null_garch_k28].measured.drift_free_value` | identical | identical | 0.0002435 ± 0.000191 (n 2000) [-0.0001307, 0.0006178] | +0.07 | +0.07 | agrees |
| c (no price) | 4.121e-05 ± 9.32e-05 (n 2000) [-0.0001416, 0.000224]<br>`evaluation_report.json: cells[null_garch_k28].measured.skill` | identical | identical | -4.337e-05 ± 9.7e-05 (n 2000) [-0.0002335, 0.0001468] | +0.63 | +0.63 | agrees |
| c (no price) | -0.006738 ± 0.000187 (n 2000) [-0.007104, -0.006371]<br>`evaluation_report.json: cells[null_garch_k28].measured.value` | identical | identical | -0.006757 ± 0.000191 (n 2000) [-0.007132, -0.006382] | +0.07 | +0.07 | agrees |
| c (no price) | 91/2000 = 4.55% [3.72%, 5.55%]<br>`evaluation_report.json: cells[null_garch_k28].informational.reject_skill_one_sided_5pct` | identical | 96/2000 = 4.80% [3.95%, 5.83%] | 98/2000 = 4.90% [4.04%, 5.94%] | -0.52 | -0.15 | agrees |
| c (no price) | -2.263e-05 ± 4.66e-05 (n 2000) [-0.000114, 6.878e-05]<br>`evaluation_report.json: cells[regime_null_k7].measured.drift_free_value` | identical | identical | 4.133e-05 ± 4.49e-05 (n 2000) [-4.676e-05, 0.0001294] | -0.99 | -0.99 | agrees |
| c (no price) | -8.417e-06 ± 3.85e-05 (n 2000) [-8.381e-05, 6.698e-05]<br>`evaluation_report.json: cells[regime_null_k7].measured.skill` | identical | identical | 2.705e-05 ± 3.68e-05 (n 2000) [-4.5e-05, 9.91e-05] | -0.67 | -0.67 | agrees |
| c (no price) | -0.001029 ± 4.72e-05 (n 2000) [-0.001121, -0.0009364]<br>`evaluation_report.json: cells[regime_null_k7].measured.value` | identical | identical | -0.0009653 ± 4.51e-05 (n 2000) [-0.001054, -0.0008769] | -0.97 | -0.97 | agrees |
| c (no price) | 104/2000 = 5.20% [4.31%, 6.26%]<br>`evaluation_report.json: cells[regime_null_k7].informational.reject_skill_one_sided_5pct` | identical | 94/2000 = 4.70% [3.86%, 5.72%] | 105/2000 = 5.25% [4.36%, 6.32%] | -0.07 | -0.80 | agrees |
| c (price) | 7.878e-05 ± 7.25e-05 (n 2000) [-6.33e-05, 0.0002209]<br>`evaluation_report.json: cells[null_garch_k7_dip].measured.drift_free_value` | identical | identical | 9.709e-05 ± 7.25e-05 (n 2000) [-4.504e-05, 0.0002392] | -0.18 | -0.18 | agrees |
| c (price) | 4.863e-05 ± 2.86e-05 (n 2000) [-7.33e-06, 0.0001046]<br>`evaluation_report.json: cells[null_garch_k7_dip].measured.skill` | identical | identical | 4.26e-05 ± 2.93e-05 (n 2000) [-1.474e-05, 9.995e-05] | +0.15 | +0.15 | agrees |
| c (price) | -0.003004 ± 7.38e-05 (n 2000) [-0.003149, -0.00286]<br>`evaluation_report.json: cells[null_garch_k7_dip].measured.value` | identical | identical | -0.002986 ± 7.38e-05 (n 2000) [-0.003131, -0.002842] | -0.17 | -0.17 | agrees |
| c (price) | 163/2000 = 8.15% [7.03%, 9.43%]<br>`evaluation_report.json: cells[null_garch_k7_dip].informational.reject_skill_one_sided_5pct` | identical | 143/2000 = 7.15% [6.10%, 8.36%] | 146/2000 = 7.30% [6.24%, 8.52%] | +1.01 | -0.18 | agrees |
| d | 0.001257 ± 5.44e-05 (n 2000) [0.00115, 0.001363]<br>`evaluation_report.json: cells[linear_b02_k7].measured.drift_free_value` | identical | identical | 0.001254 ± 5.24e-05 (n 2000) [0.001151, 0.001357] | +0.03 | +0.03 | agrees |
| d | 0.001237 ± 3.32e-05 (n 2000) [0.001172, 0.001303]<br>`evaluation_report.json: cells[linear_b02_k7].measured.skill` | identical | identical | 0.001244 ± 3.22e-05 (n 2000) [0.001181, 0.001307] | -0.14 | -0.14 | agrees |
| d | -0.000495 ± 5.43e-05 (n 2000) [-0.0006014, -0.0003886]<br>`evaluation_report.json: cells[linear_b02_k7].measured.value` | identical | identical | -0.0004961 ± 5.23e-05 (n 2000) [-0.0005985, -0.0003936] | +0.01 | +0.01 | agrees |
| d | 450/2000 = 22.50% [20.72%, 24.38%]<br>`evaluation_report.json: cells[linear_b02_k7].informational.reject_skill_one_sided_5pct` | identical | 444/2000 = 22.20% [20.43%, 24.07%] | 407/2000 = 20.35% [18.64%, 22.17%] | +1.66 | +1.43 | agrees |
| d | 0.003755 ± 5.58e-05 (n 2000) [0.003645, 0.003864]<br>`evaluation_report.json: cells[linear_b06_k7].measured.drift_free_value` | identical | identical | 0.003756 ± 5.37e-05 (n 2000) [0.00365, 0.003861] | -0.01 | -0.01 | agrees |
| d | 0.003714 ± 3.36e-05 (n 2000) [0.003648, 0.00378]<br>`evaluation_report.json: cells[linear_b06_k7].measured.skill` | identical | identical | 0.003725 ± 3.25e-05 (n 2000) [0.003662, 0.003789] | -0.24 | -0.24 | agrees |
| d | 0.002003 ± 5.53e-05 (n 2000) [0.001895, 0.002112]<br>`evaluation_report.json: cells[linear_b06_k7].measured.value` | identical | identical | 0.002006 ± 5.32e-05 (n 2000) [0.001901, 0.00211] | -0.03 | -0.03 | agrees |
| d | 1622/2000 = 81.10% [79.33%, 82.76%]<br>`evaluation_report.json: cells[linear_b06_k7].informational.reject_skill_one_sided_5pct` | identical | 1573/2000 = 78.65% [76.80%, 80.39%] | 1591/2000 = 79.55% [77.73%, 81.26%] | +1.23 | -0.70 | agrees |
| d | 0.006913 ± 0.000213 (n 2000) [0.006495, 0.007331]<br>`evaluation_report.json: cells[linear_b06_k28].measured.drift_free_value` | identical | identical | 0.006795 ± 0.000198 (n 2000) [0.006408, 0.007183] | +0.40 | +0.40 | agrees |
| d | 0.006726 ± 0.000105 (n 2000) [0.006522, 0.006931]<br>`evaluation_report.json: cells[linear_b06_k28].measured.skill` | identical | identical | 0.00668 ± 9.83e-05 (n 2000) [0.006488, 0.006873] | +0.32 | +0.32 | agrees |
| d | -9.319e-05 ± 0.000211 (n 2000) [-0.0005075, 0.0003211]<br>`evaluation_report.json: cells[linear_b06_k28].measured.value` | identical | identical | -0.0002055 ± 0.000196 (n 2000) [-0.0005892, 0.0001782] | +0.39 | +0.39 | agrees |
| d | 957/2000 = 47.85% [45.67%, 50.04%]<br>`evaluation_report.json: cells[linear_b06_k28].informational.reject_skill_one_sided_5pct` | identical | 938/2000 = 46.90% [44.72%, 49.09%] | 947/2000 = 47.35% [45.17%, 49.54%] | +0.32 | -0.29 | agrees |
| d | 0.004171 ± 7.42e-05 (n 2000) [0.004026, 0.004317]<br>`evaluation_report.json: cells[regime_k7].measured.drift_free_value` | identical | identical | 0.004256 ± 7.56e-05 (n 2000) [0.004108, 0.004404] | -0.80 | -0.80 | agrees |
| d | 0.004091 ± 5.25e-05 (n 2000) [0.003988, 0.004194]<br>`evaluation_report.json: cells[regime_k7].measured.skill` | identical | identical | 0.004138 ± 5.37e-05 (n 2000) [0.004033, 0.004243] | -0.62 | -0.62 | agrees |
| d | 0.00317 ± 7.28e-05 (n 2000) [0.003028, 0.003313]<br>`evaluation_report.json: cells[regime_k7].measured.value` | identical | identical | 0.003255 ± 7.42e-05 (n 2000) [0.003109, 0.0034] | -0.81 | -0.81 | agrees |
| d | 1139/2000 = 56.95% [54.77%, 59.10%]<br>`evaluation_report.json: cells[regime_k7].informational.reject_skill_one_sided_5pct` | identical | 1037/2000 = 51.85% [49.66%, 54.03%] | 1056/2000 = 52.80% [50.61%, 54.98%] | +2.64 | -0.60 | agrees |
| d | 0.01187 ± 0.000258 (n 2000) [0.01136, 0.01237]<br>`evaluation_report.json: cells[regime_k28].measured.drift_free_value` | identical | identical | 0.01208 ± 0.000267 (n 2000) [0.01156, 0.01261] | -0.59 | -0.59 | agrees |
| d | 0.01154 ± 0.000177 (n 2000) [0.01119, 0.01188]<br>`evaluation_report.json: cells[regime_k28].measured.skill` | identical | identical | 0.01161 ± 0.000183 (n 2000) [0.01125, 0.01197] | -0.27 | -0.27 | agrees |
| d | 0.007862 ± 0.000252 (n 2000) [0.007368, 0.008357]<br>`evaluation_report.json: cells[regime_k28].measured.value` | identical | identical | 0.008076 ± 0.000261 (n 2000) [0.007564, 0.008588] | -0.59 | -0.59 | agrees |
| d | 886/2000 = 44.30% [42.14%, 46.49%]<br>`evaluation_report.json: cells[regime_k28].informational.reject_skill_one_sided_5pct` | identical | 807/2000 = 40.35% [38.22%, 42.52%] | 823/2000 = 41.15% [39.01%, 43.32%] | +2.01 | -0.51 | agrees |
| c (no price) | 0.1255 ± 0.00119 (n 400) [0.1231, 0.1278]<br>`evaluation_report.json: risk[regime_null_h7].measured.regime_brier_skill` | identical | identical | 0.1242 ± 0.0011 (n 400) [0.1221, 0.1264] | +0.76 | +0.76 | agrees |
| c (no price) | 0.3082 ± 0.00242 (n 400) [0.3035, 0.313]<br>`evaluation_report.json: risk[regime_null_h7].measured.regime_log_skill` | identical | identical | 0.306 ± 0.00226 (n 400) [0.3016, 0.3104] | +0.67 | +0.67 | agrees |
| c (no price) | 0.02808 ± 0.000725 (n 400) [0.02666, 0.0295]<br>`evaluation_report.json: risk[regime_null_h28].measured.regime_brier_skill` | identical | identical | 0.02776 ± 0.0007 (n 400) [0.02638, 0.02913] | +0.32 | +0.32 | agrees |
| c (no price) | 0.06484 ± 0.00155 (n 400) [0.06181, 0.06788]<br>`evaluation_report.json: risk[regime_null_h28].measured.regime_log_skill` | identical | identical | 0.06443 ± 0.00151 (n 400) [0.06146, 0.06739] | +0.19 | +0.19 | agrees |
| d | 0.1247 ± 0.00109 (n 400) [0.1225, 0.1268]<br>`evaluation_report.json: risk[regime_h7].measured.regime_brier_skill` | identical | identical | 0.1231 ± 0.00115 (n 400) [0.1208, 0.1253] | +1.01 | +1.01 | agrees |
| d | 0.3073 ± 0.00221 (n 400) [0.303, 0.3116]<br>`evaluation_report.json: risk[regime_h7].measured.regime_log_skill` | identical | identical | 0.3037 ± 0.00235 (n 400) [0.2992, 0.3083] | +1.10 | +1.10 | agrees |
| d | 0.0281 ± 0.000708 (n 400) [0.02671, 0.02949]<br>`evaluation_report.json: risk[regime_h28].measured.regime_brier_skill` | identical | identical | 0.0274 ± 0.000718 (n 400) [0.02599, 0.02881] | +0.69 | +0.69 | agrees |
| d | 0.0652 ± 0.00154 (n 400) [0.06219, 0.06821]<br>`evaluation_report.json: risk[regime_h28].measured.regime_log_skill` | identical | identical | 0.06381 ± 0.00154 (n 400) [0.06078, 0.06684] | +0.64 | +0.64 | agrees |
| c (no price) | -5.857e-05 ± 0.000169 (n 1000) [-0.0003892, 0.000272]<br>`claim_ceilings.json: state_power[regime_null, regime].skill_sample` | identical | identical | 0.000191 ± 0.000162 (n 1000) [-0.0001268, 0.0005088] | -1.07 | -1.07 | agrees |
| c (no price) | -0.0001429 ± 0.00021 (n 1000) [-0.0005539, 0.0002682]<br>`claim_ceilings.json: state_power[regime_null, regime].skill_true_drift` | identical | identical | 0.000204 ± 0.000205 (n 1000) [-0.0001982, 0.0006061] | -1.18 | -1.18 | agrees |
| c (no price) | 65/1000 = 6.50% [5.13%, 8.20%]<br>`claim_ceilings.json: state_power[regime_null, regime].reject_favourable` | identical | 58/1000 = 5.80% [4.51%, 7.42%] | 61/1000 = 6.10% [4.78%, 7.76%] | +0.37 | -0.28 | agrees |
| c (no price) | 55/1000 = 5.50% [4.25%, 7.09%]<br>`claim_ceilings.json: state_power[regime_null, regime].reject_unfavourable` | identical | 56/1000 = 5.60% [4.34%, 7.20%] | 45/1000 = 4.50% [3.38%, 5.97%] | +1.03 | +1.12 | agrees |
| c (price) | -0.0006341 ± 0.000182 (n 1000) [-0.0009909, -0.0002773]<br>`claim_ceilings.json: state_power[regime_null, trend].skill_sample` | identical | identical | -0.0009317 ± 0.000188 (n 1000) [-0.001301, -0.0005624] | +1.14 | +1.14 | agrees |
| c (price) | 0.0001497 ± 0.000249 (n 1000) [-0.000338, 0.0006374]<br>`claim_ceilings.json: state_power[regime_null, trend].skill_true_drift` | identical | identical | 0.0001069 ± 0.000273 (n 1000) [-0.0004291, 0.0006428] | +0.12 | +0.12 | agrees |
| c (price) | 31/1000 = 3.10% [2.19%, 4.37%]<br>`claim_ceilings.json: state_power[regime_null, trend].reject_favourable` | identical | 50/1000 = 5.00% [3.81%, 6.53%] | 41/1000 = 4.10% [3.04%, 5.51%] | -1.20 | +0.97 | agrees |
| c (price) | 72/1000 = 7.20% [5.76%, 8.97%]<br>`claim_ceilings.json: state_power[regime_null, trend].reject_unfavourable` | identical | 53/1000 = 5.30% [4.07%, 6.87%] | 67/1000 = 6.70% [5.31%, 8.42%] | +0.44 | -1.32 | agrees |
| c (price) | -0.002225 ± 0.000167 (n 998) [-0.002553, -0.001897]<br>`claim_ceilings.json: state_power[regime_null, deep_drawdown].skill_sample` | identical | identical | -0.002333 ± 0.000164 (n 999) [-0.002653, -0.002012] | +0.46 | +0.46 | agrees |
| c (price) | -8.49e-05 ± 0.000243 (n 1000) [-0.0005613, 0.0003915]<br>`claim_ceilings.json: state_power[regime_null, deep_drawdown].skill_true_drift` | identical | identical | 0.0001302 ± 0.000255 (n 1000) [-0.0003688, 0.0006293] | -0.61 | -0.61 | agrees |
| c (price) | 23/998 = 2.30% [1.54%, 3.43%]<br>`claim_ceilings.json: state_power[regime_null, deep_drawdown].reject_favourable` | identical | 52/998 = 5.21% [4.00%, 6.77%] | 40/999 = 4.00% [2.95%, 5.41%] | -2.17 | +1.29 | agrees |
| c (price) | 139/998 = 13.93% [11.92%, 16.21%]<br>`claim_ceilings.json: state_power[regime_null, deep_drawdown].reject_unfavourable` | identical | 63/998 = 6.31% [4.96%, 8.00%] | 77/999 = 7.71% [6.21%, 9.53%] | +4.47 (beyond 3) | -1.22 | disagrees |
| a | holds (handoff: met; evidence is the test file and the selfcheck, rerun in `verification`)<br>`tests/test_lab_decision.py IdentityTest, EngineBridgeTest; lab.decision.selfcheck checks a_*` | holds (a break even closed form: True; a decomposition residual: True; a skill equals engine timing cov: True) | holds (a break even closed form: True; a decomposition residual: True; a skill equals engine sample covariance: True) | holds (break even closed form: 3.12e-17; decomposition: 1.78e-17; deferral window closed form: 6.66e-16; settle equals terminal: 0; skill equals engine sample covariance: 1.04e-17) | – | – | agrees |
| b | holds (handoff: met; evidence is the test file and the selfcheck, rerun in `verification`)<br>`tests/test_lab_decision.py PilotTest; lab.decision.selfcheck check b_pilot_v1_example` | holds (True) | holds (True) | holds (pilot quantity and wealth: 0; pilot split worst loss and drawdown: 0) | – | – | agrees |
| e | holds (claim ceilings.illustrative: True; evaluation report.illustrative: True)<br>`the two committed files: illustrative` | holds | holds | holds (claim ceilings.illustrative: True; evaluation report.illustrative: True; pilot parameters: illustrative; problem parameters: illustrative; reading illustrative: True) | – | – | agrees |

## 7. MEM-01 (Part A)

### 7.1 Handoff verification

| Check | Command | Result |
|---|---|---|
| tests at base | python -m unittest tests.test_lab_memory tests.test_lab_memory_merge tests.test_lab_memory_acceptance | 28 ran, 0 failed, 0 errors, 0 skipped |
| tests at task commit | python -m unittest tests.test_lab_memory tests.test_lab_memory_merge tests.test_lab_memory_acceptance | 24 ran, 0 failed, 0 errors, 0 skipped |
| probe C at b1 | python docs/lab/plan01/probes.py C --scale 1.5 --out <file> | against `docs/lab/results/mem01/probe_c_before_b1.json`: identical (20 leaves); promoted honest 102: 22/300; top_1: 297/300; top_3: 275/300; top_5: 242/300 |
| probe C at task commit | python docs/lab/plan01/probes.py C --scale 1.5 --out <file> | against `docs/lab/results/mem01/probe_c_after_core_patch.json`: identical (20 leaves); promoted honest 102: 0/300; top_1: 0/300; top_3: 0/300; top_5: 0/300 |
| probe C at base | python docs/lab/plan01/probes.py C --scale 1.5 --out <file> | against `docs/lab/results/mem01/probe_c_after_core_patch.json`: identical (20 leaves); promoted honest 102: 0/300; top_1: 0/300; top_3: 0/300; top_5: 0/300 |

Probe C is `docs/lab/plan01/probes.py C --scale 1.5`, the handoff's before/after command. The
committed "before" file is reproduced exactly at B1 and the committed "after" file exactly at
the task commit and at BASE.

### 7.2 Committed result files, regenerated with the worker's seeds

| Committed file | Command (worker's seeds) | At the task commit | At BASE |
|---|---|---|---|
| `docs/lab/results/mem01/acceptance.json` | `python tests/test_lab_memory_acceptance.py --report --out <file>` | identical (358 leaves) | 99 of 358 leaves differ (6 keys on one side only); largest numeric difference 36 |
| `docs/lab/results/mem01/tuning.json` | `python tests/test_lab_memory_acceptance.py --tune --out <file>` | identical (274 leaves) | 8 of 274 leaves differ (3 keys on one side only); largest numeric difference 0 |

At the task commit both files are reproduced exactly. At BASE they are not: the integrated
`tests/test_lab_memory_acceptance.py` writes another format name, adds keys that the committed
file does not have, hashes a longer list of code files, and its rates that pass through the
engine's test move. The numbers of the acceptance criteria on the worker's seeds at BASE are in
the column "Worker's seeds, BASE" of section 7.5.

### 7.3 Criteria

Coordinator seeds: the task's own `report(scale=1.0)` at BASE with its report base set to
127 010 000, so each measurement has the worker's number of worlds.

Comparisons with a z: 22 (declared 22); Bonferroni-corrected limit |z| ≤ 3.841.

| Criterion | z-comparisons | Exact statements holding on both sides | Largest \|z\| | Beyond 3 | Beyond the limit | Numbers identical at the task commit | Numbers identical at BASE (worker's seeds) | Largest change at BASE | Status |
|---|---|---|---|---|---|---|---|---|---|
| (a) | 10 | 1 of 1 | 0.365 (`a/honest_family_declared_first`) | 0 | 0 | 10 of 10 | 9 of 10 | 0.004 | agrees |
| (b) | 3 | 0 of 0 | 0 (`b/more_candidates_than_unwrapped`) | 0 | 0 | 3 of 3 | 3 of 3 | 0 | agrees |
| (c) | 4 | 0 of 0 | 0 (`c/order_independent`) | 0 | 0 | 4 of 4 | 4 of 4 | 0 | agrees |
| (d) | 0 | 1 of 1 | – | 0 | 0 | 0 of 0 | 0 of 0 | – | agrees |
| (e) | 3 | 0 of 0 | 0 (`e/spec_sets_recovered_exactly`) | 0 | 0 | 3 of 3 | 3 of 3 | 0 | agrees |
| (f) | 2 | 0 of 0 | 0 (`f/packs_with_a_leak`) | 0 | 0 | 2 of 2 | 1 of 2 | 0 | agrees |

- **(a)** The criterion statement itself (no re-declared family promotes more often than the
  honest family declared first) is evaluated as an exact statement on each side and holds on
  both; the honest family's rate is the one z-comparison with a non-zero z.
- **(d)** is a deterministic statement: in every merged ledger that reached a reserve check,
  exactly the policy limit of two looks was granted after five requests. It holds on both sides.
- **(e)** Precision and recall are reported on both sides as pair counts; the sets are the
  task's own generator.

### 7.4 Unresolved items of the handoff: minimal reproductions

Twenty planted worlds (`lab.worlds` linear, β 0.2; seeds 127 070 000–127 070 019), six rules on
the planted column as a fixed family, thirteen further rules as an open search. Each scenario
is run in a ledger of its own, at BASE and at the task commit. Nothing is fixed. Source:
`results/mem01_unresolved.json`; command: `python validation/acc01/acc01_mem01.py`.
(The free-text field `world` of that file says "twelve further rules"; the per-world field
`extra_specs` and the counts below say thirteen. The text is a wording error of the driver and
is left as written, because the driver is frozen; no number depends on it.)

| Tree | Scenario | Worlds | Worlds in which | Values seen per world | Reasons recorded for held rows | Exceptions |
|---|---|---|---|---|---|---|
| base | campaign budget overrun after a decision | 20 | over budget: 20/20; promotion reached: 20/20; promotion reached after overrun: 0/20; reserve look beyond the policy limit: 0/20; second reserve look reached: 20/20 | candidates frozen: 1; reserve looks granted: 2; reserve looks granted after overrun: 1; reserve policy limit per concept: 2; trial budget: 8; trials attempted: 19; trials completed by engine run beyond the budget: 11 | decision after overrun: “campaign: budget exceeded” in 20 worlds | none |
| base | campaign budget overrun before the decision | 20 | over budget: 20/20; promotion reached: 0/20; promotion reached after overrun: 0/20; reserve look beyond the policy limit: 0/20; second reserve look reached: 0/20 | candidates frozen: 0; reserve looks granted: 0; reserve policy limit per concept: 2; trial budget: 8; trials attempted: 19; trials completed by engine run beyond the budget: 11 | decision after overrun: “campaign: budget exceeded” in 20 worlds | none |
| base | family closed after decision and one look | 20 | family is closed in the ledger: 20/20; promotion reached after closing: 20/20; reserve look beyond the policy limit: 0/20; second reserve look reached: 20/20 | candidates frozen: 1; reserve looks granted: 2; reserve looks granted after closing: 1; reserve policy limit per concept: 2; trials completed after closing: 0 | decision after closing: “flags: suspect_leak” in 7 worlds, “redundant: a stronger configuration of the same concept was promoted” in 20 worlds | none |
| base | family closed half way then completed | 20 | family is closed in the ledger: 20/20; promotion reached after closing: 20/20; reserve look beyond the policy limit: 0/20; second reserve look reached: 20/20 | candidates frozen: 1; reserve looks granted: 2; reserve looks granted after closing: 2; reserve policy limit per concept: 2; trials completed after closing: 3 | decision after closing: “flags: suspect_leak” in 7 worlds, “redundant: a stronger configuration of the same concept was promoted” in 20 worlds | none |
| task commit | campaign budget overrun after a decision | 20 | over budget: 20/20; promotion reached: 20/20; promotion reached after overrun: 0/20; reserve look beyond the policy limit: 0/20; second reserve look reached: 20/20 | candidates frozen: 1; reserve looks granted: 2; reserve looks granted after overrun: 1; reserve policy limit per concept: 2; trial budget: 8; trials attempted: 19; trials completed by engine run beyond the budget: 11 | decision after overrun: “campaign: budget exceeded” in 20 worlds; decision of open search family: “selection not quantified: family is adaptive or its universe is incomplete” in 1 worlds | none |
| task commit | campaign budget overrun before the decision | 20 | over budget: 20/20; promotion reached: 0/20; promotion reached after overrun: 0/20; reserve look beyond the policy limit: 0/20; second reserve look reached: 0/20 | candidates frozen: 0; reserve looks granted: 0; reserve policy limit per concept: 2; trial budget: 8; trials attempted: 19; trials completed by engine run beyond the budget: 11 | decision after overrun: “campaign: budget exceeded” in 20 worlds; decision of open search family: “selection not quantified: family is adaptive or its universe is incomplete” in 1 worlds | none |
| task commit | family closed after decision and one look | 20 | family is closed in the ledger: 20/20; promotion reached after closing: 20/20; reserve look beyond the policy limit: 0/20; second reserve look reached: 20/20 | candidates frozen: 1; reserve looks granted: 2; reserve looks granted after closing: 1; reserve policy limit per concept: 2; trials completed after closing: 0 | decision after closing: “flags: suspect_leak” in 7 worlds, “redundant: a stronger configuration of the same concept was promoted” in 20 worlds | none |
| task commit | family closed half way then completed | 20 | family is closed in the ledger: 20/20; promotion reached after closing: 20/20; reserve look beyond the policy limit: 0/20; second reserve look reached: 20/20 | candidates frozen: 1; reserve looks granted: 2; reserve looks granted after closing: 2; reserve policy limit per concept: 2; trials completed after closing: 3 | decision after closing: “flags: suspect_leak” in 7 worlds, “redundant: a stronger configuration of the same concept was promoted” in 20 worlds | none |

What the table says, in the terms of the assignment:

- **Campaign budgets are not checked inside `Engine.run`.** With a trial budget of 8,
  `Engine.run` completes 11 further trials; the campaign then reports itself over budget.
  If the overrun happens *before* the family is decided, the decision promotes nothing (every
  row is held with "campaign: budget exceeded"), so this path reaches **neither a promotion nor
  a reserve look**. If the family was decided, promoted and looked at once *before* the overrun,
  a new decision after the overrun promotes nothing, but the already frozen candidate **does
  receive its second reserve look**.
- **A closed family is not locked.** A family closed half-way accepts the remaining trials, is
  then evaluated and decided, and **reaches a promotion and two reserve looks**. A family closed
  after its decision and one look is decided again with a promotion and **receives its second
  reserve look**.
- In no world of any scenario was a reserve look granted beyond the policy limit of two per
  concept, and no scenario raised an exception. The flags and counts are the same in all twenty
  worlds and on both trees; the one difference between the trees is a single world in which,
  at the task commit, the open-search family has a row held as "selection not quantified".

### 7.5 Integrated behaviour and numbers

`lab/campaign.py`, `lab/engine.py`, `tests/test_lab_memory.py` and
`tests/test_lab_memory_acceptance.py` differ between the task commit and BASE. Per criterion the
column "Worker's seeds, BASE" gives the number on the integrated candidate; "identical" means
the count did not change.

| Criterion | Worker's number (file, key) | Worker's seeds, task commit | Worker's seeds, BASE | Coordinator seeds, BASE | z (worker vs coordinator) | z (BASE worker's seeds vs coordinator) | Agree |
|---|---|---|---|---|---|---|---|
| a | 102/1000 = 10.20% [8.47%, 12.23%]<br>`acceptance.json: a_declaration_guard.honest_family_declared_first` | identical | 98/1000 = 9.80% [8.11%, 11.80%] | 107/1000 = 10.70% [8.93%, 12.77%] | -0.37 | -0.66 | agrees |
| a | 0/1000 = 0.00% [0.00%, 0.38%]<br>`acceptance.json: a_declaration_guard.redeclared.exact1.implemented` | identical | identical | 0/1000 = 0.00% [0.00%, 0.38%] | +0.00 | +0.00 | agrees |
| a | 0/1000 = 0.00% [0.00%, 0.38%]<br>`acceptance.json: a_declaration_guard.redeclared.exact3.implemented` | identical | identical | 0/1000 = 0.00% [0.00%, 0.38%] | +0.00 | +0.00 | agrees |
| a | 0/1000 = 0.00% [0.00%, 0.38%]<br>`acceptance.json: a_declaration_guard.redeclared.exact5.implemented` | identical | identical | 0/1000 = 0.00% [0.00%, 0.38%] | +0.00 | +0.00 | agrees |
| a | 0/1000 = 0.00% [0.00%, 0.38%]<br>`acceptance.json: a_declaration_guard.redeclared.halved1.implemented` | identical | identical | 0/1000 = 0.00% [0.00%, 0.38%] | +0.00 | +0.00 | agrees |
| a | 0/1000 = 0.00% [0.00%, 0.38%]<br>`acceptance.json: a_declaration_guard.redeclared.halved3.implemented` | identical | identical | 0/1000 = 0.00% [0.00%, 0.38%] | +0.00 | +0.00 | agrees |
| a | 0/1000 = 0.00% [0.00%, 0.38%]<br>`acceptance.json: a_declaration_guard.redeclared.halved5.implemented` | identical | identical | 0/1000 = 0.00% [0.00%, 0.38%] | +0.00 | +0.00 | agrees |
| a | 0/1000 = 0.00% [0.00%, 0.38%]<br>`acceptance.json: a_declaration_guard.redeclared.nudged1.implemented` | identical | identical | 0/1000 = 0.00% [0.00%, 0.38%] | +0.00 | +0.00 | agrees |
| a | 0/1000 = 0.00% [0.00%, 0.38%]<br>`acceptance.json: a_declaration_guard.redeclared.nudged3.implemented` | identical | identical | 0/1000 = 0.00% [0.00%, 0.38%] | +0.00 | +0.00 | agrees |
| a | 0/1000 = 0.00% [0.00%, 0.38%]<br>`acceptance.json: a_declaration_guard.redeclared.nudged5.implemented` | identical | identical | 0/1000 = 0.00% [0.00%, 0.38%] | +0.00 | +0.00 | agrees |
| a | holds (honest count: 102; honest family guard clean: True; largest redeclared count: 0; worlds: 1000)<br>`acceptance.json: a_declaration_guard: honest_family_guard_clean; every redeclared implemented count <= honest count` | holds (honest count: 102; honest family guard clean: True; largest redeclared count: 0; worlds: 1000) | holds (honest count: 98; honest family guard clean: True; largest redeclared count: 0; worlds: 1000) | holds (honest count: 107; honest family guard clean: True; largest redeclared count: 0; worlds: 1000) | – | – | agrees |
| b | 0/500 = 0.00% [0.00%, 0.76%]<br>`acceptance.json: b_vacuous_wrappers.more_candidates_than_unwrapped` | identical | identical | 0/500 = 0.00% [0.00%, 0.76%] | +0.00 | +0.00 | agrees |
| b | 0/500 = 0.00% [0.00%, 0.76%]<br>`acceptance.json: b_vacuous_wrappers.more_reserve_budgets_than_unwrapped` | identical | identical | 0/500 = 0.00% [0.00%, 0.76%] | +0.00 | +0.00 | agrees |
| b | 0/500 = 0.00% [0.00%, 0.76%]<br>`acceptance.json: b_vacuous_wrappers.more_clusters_than_unwrapped` | identical | identical | 0/500 = 0.00% [0.00%, 0.76%] | +0.00 | +0.00 | agrees |
| c | 200/200 = 100.00% [98.12%, 100.00%]<br>`acceptance.json: c_d_merge.order_independent` | identical | identical | 200/200 = 100.00% [98.12%, 100.00%] | +0.00 | +0.00 | agrees |
| c | 200/200 = 100.00% [98.12%, 100.00%]<br>`acceptance.json: c_d_merge.idempotent` | identical | identical | 200/200 = 100.00% [98.12%, 100.00%] | +0.00 | +0.00 | agrees |
| c | 200/200 = 100.00% [98.12%, 100.00%]<br>`acceptance.json: c_d_merge.conflict_reported` | identical | identical | 200/200 = 100.00% [98.12%, 100.00%] | +0.00 | +0.00 | agrees |
| c | 200/200 = 100.00% [98.12%, 100.00%]<br>`acceptance.json: c_d_merge.complete` | identical | identical | 200/200 = 100.00% [98.12%, 100.00%] | +0.00 | +0.00 | agrees |
| d | holds (ledgers: 104; policy limit: 2; values: [2])<br>`acceptance.json: c_d_merge.reserve_queries_granted_after_five_requests` | holds (ledgers: 104; policy limit: 2; values: [2]) | holds (ledgers: 101; policy limit: 2; values: [2]) | holds (ledgers: 76; policy limit: 2; values: [2]) | – | – | agrees |
| e | 200/200 = 100.00% [98.12%, 100.00%]<br>`acceptance.json: e_clusters.thresholds.0.9.spec_sets_recovered_exactly` | identical | identical | 200/200 = 100.00% [98.12%, 100.00%] | +0.00 | +0.00 | agrees |
| e | 75600/75600 = 100.00% [99.99%, 100.00%]<br>`acceptance.json: e_clusters.thresholds.0.9.pairs tp/(tp+fp)` | identical | identical | 75600/75600 = 100.00% [99.99%, 100.00%] | +0.00 | +0.00 | agrees |
| e | 75600/75600 = 100.00% [99.99%, 100.00%]<br>`acceptance.json: e_clusters.thresholds.0.9.pairs tp/(tp+fn)` | identical | identical | 75600/75600 = 100.00% [99.99%, 100.00%] | +0.00 | +0.00 | agrees |
| f | 0/200 = 0.00% [0.00%, 1.88%]<br>`acceptance.json: f_context_packs.packs_with_a_leak` | identical | identical | 0/200 = 0.00% [0.00%, 1.88%] | +0.00 | +0.00 | agrees |
| f | 0/3564 = 0.00% [0.00%, 0.11%]<br>`acceptance.json: f_context_packs.canaries_found_in_a_pack / canaries_planted` | identical | 0/3528 = 0.00% [0.00%, 0.11%] | 0/3560 = 0.00% [0.00%, 0.11%] | +0.00 | +0.00 | agrees |

## 8. Part B: BENCH-01, SEARCH-01, STAT-01, VAL-01 (limited)

For each task: the declared sample of committed cells, run with the same seeds at BASE and at
the task commit with two workers and compared leaf by leaf with the committed file (wall-clock
fields excluded); then, for the first sampled unit, a second run at BASE with two workers and a
run with one worker. No statement about any rate is made here: these rates depend on the
inference core.

### 8.1 BENCH-01

Committed file `docs/lab/results/bench01/dev_baseline.json`; 10 of 64 units sampled (11.39% of the worker's own timing).

| Code identity recorded by | Hashes |
|---|---|
| the committed file | code_sha256 `f9576fa70baf…`, compute_fingerprint `113ad4f591ea…` |
| the run at the task commit | code_sha256 `f9576fa70baf…`, compute_fingerprint `113ad4f591ea…` |
| the run at BASE | code_sha256 `02d5ddbdce0c…`, compute_fingerprint `7b0b9050087b…` |

| Sampled unit | Worker's timing (s) | BASE, two workers, against the committed file | Task commit, two workers, against the committed file |
|---|---|---|---|
| `effect/interaction@1` | 29.5 | identical (123 leaves) | identical (123 leaves) |
| `boundary/B/level@rows2500_regime100_drift0.003_rho0.9` | 95.7 | identical (112 leaves) | identical (112 leaves) |
| `equiv/break@0.06` | 28.3 | identical (109 leaves) | identical (109 leaves) |
| `equiv/ushape@0.12` | 28.8 | identical (109 leaves) | identical (109 leaves) |
| `market/regime/level_exogenous` | 39.6 | identical (117 leaves) | identical (117 leaves) |
| `effect/conditional@0.5` | 31.2 | identical (135 leaves) | identical (135 leaves) |
| `equiv/ushape@0.06` | 29.4 | identical (109 leaves) | identical (109 leaves) |
| `equiv/linear@0.12` | 29.0 | identical (109 leaves) | identical (109 leaves) |
| `equiv/missing@0.06` | 28.3 | identical (109 leaves) | identical (109 leaves) |
| `trap/A/price@2500` | 19.3 | identical (220 leaves) | identical (220 leaves) |

Determinism at BASE: unit `effect/interaction@1`: second run with two workers identical; one worker against two workers identical.

Unit tests at BASE: 48 ran, 1 failed, 0 errors, 0 skipped; failing: test_i1_candidate_positive_control_still_requires_power. At the task commit: 47 ran, 0 failed, 0 errors, 0 skipped.

The one failing test at BASE is
`test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`,
one of the two failures of the BASE baseline that the assignment sets aside.

### 8.2 SEARCH-01

Committed file `docs/lab/results/search01/report.json`; 2 of 27 units sampled (4.47% of the worker's own timing).

| Code identity recorded by | Hashes |
|---|---|
| the committed file | adaptive_sha256 `615cfb5546e9…`, spaces_sha256 `5842f94847e7…`, compute_fingerprint `113ad4f591ea…` |
| the run at the task commit | adaptive_sha256 `615cfb5546e9…`, spaces_sha256 `5842f94847e7…`, compute_fingerprint `113ad4f591ea…` |
| the run at BASE | adaptive_sha256 `97ee712c90a0…`, spaces_sha256 `5842f94847e7…`, compute_fingerprint `7b0b9050087b…` |

| Sampled unit | Worker's timing (s) | BASE, two workers, against the committed file | Task commit, two workers, against the committed file |
|---|---|---|---|
| `power/panel4/panel_sparse@0.12` | 177.6 | 519 of 691 leaves differ; largest numeric difference 102 | identical (691 leaves) |
| `power/pairs12/panel_nested@0.12` | 177.6 | 237 of 325 leaves differ; largest numeric difference 87 | identical (325 leaves) |

Determinism at BASE: unit `power/panel4/panel_sparse@0.12`: second run with two workers identical; one worker against two workers identical.

Unit tests at BASE: 29 ran, 1 failed, 0 errors, 1 skipped; failing: test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided. At the task commit: 29 ran, 0 failed, 0 errors, 0 skipped.

The sampled cells are reproduced exactly at the task commit and not at BASE. The failing test
at BASE is
`test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided`
which belongs to the BASE baseline that the assignment sets aside; one test of the file is
skipped at BASE (the baseline names
`GuidanceTest.test_committed_results_were_produced_by_this_code` as its one skip; the driver
records the count, not the name). Only two of 27 units fit the budget, both
from the `power` section; five units cost more than the budget on their own and could not be
drawn (`results/samples.json`, `excluded_by_cost`).

### 8.3 STAT-01

Committed file `docs/lab/results/stat01/report.json`; 5 of 47 units sampled (4.25% of the worker's own timing).

| Code identity recorded by | Hashes |
|---|---|
| the committed file | code_sha256 `ed74f17f3cf3…`, compute_fingerprint `113ad4f591ea…` |
| the run at the task commit | code_sha256 `8eb975f08332…` |
| the run at BASE | code_sha256 `de4e54de1524…` |

| Sampled unit | Worker's timing (s) | BASE, two workers, against the committed file | Task commit, two workers, against the committed file |
|---|---|---|---|
| `probe_b__grid__700_0.0_0.999__b0__r2500` | 162.3 | identical (207 leaves) | identical (207 leaves) |
| `probe_b__level__700_0.003_0.995__b0__r4000` | 149.7 | identical (207 leaves) | identical (207 leaves) |
| `single_power__linear__b0.06` | 11.6 | identical (1155 leaves) | identical (1155 leaves) |
| `probe_a__null_iid__b0` | 19.4 | identical (1299 leaves) | identical (1299 leaves) |
| `single_power__linear__b0.12` | 11.7 | identical (1155 leaves) | identical (1155 leaves) |

Determinism at BASE: unit `probe_b__grid__700_0.0_0.999__b0__r2500`: second run with two workers identical; one worker against two workers identical.

Unit tests at BASE: 38 ran, 0 failed, 0 errors, 0 skipped. At the task commit: 38 ran, 0 failed, 0 errors, 0 skipped.

The code hash in the committed file is that of neither tree. The handoff states that the
report was produced by the code of an earlier commit, before the core patch, and
`lab/engine.py` is one of the files `lab.sizemap.code_sha256()` hashes. The sampled cells are
nevertheless identical on both trees. Five units cost more than the budget on their own and
could not be drawn.

### 8.4 VAL-01

Committed file `validation/val01/result.json`; 11 of 85 units sampled (8.42% of the worker's own timing).

| Code identity recorded by | Hashes |
|---|---|
| the committed file | code_sha256 `106ae041abe1…`, lab_compute_fingerprint `113ad4f591ea…` |
| the run at the task commit | code_sha256 `106ae041abe1…`, lab_compute_fingerprint `113ad4f591ea…` |
| the run at BASE | code_sha256 `106ae041abe1…`, lab_compute_fingerprint `7b0b9050087b…` |

| Sampled unit | Worker's timing (s) | BASE, two workers, against the committed file | Task commit, two workers, against the committed file |
|---|---|---|---|
| `E.rows2500.beta0.03` | 42.5 | 12 of 30 leaves differ; largest numeric difference 12 | identical (30 leaves) |
| `M.volregime700.rho0.999` | 10.1 | 33 of 144 leaves differ; largest numeric difference 412 | identical (144 leaves) |
| `D.jump6` | 149.9 | 374 of 800 leaves differ; largest numeric difference 36 | identical (800 leaves) |
| `M.step1.h90` | 10.7 | 21 of 89 leaves differ; largest numeric difference 408 | identical (89 leaves) |
| `A.garch_t5.rows700` | 13.2 | 123 of 441 leaves differ; largest numeric difference 254 | identical (441 leaves) |
| `E.rows4000.beta0.06` | 60.0 | 12 of 30 leaves differ; largest numeric difference 24 | identical (30 leaves) |
| `E.rows2500.beta0.06` | 42.6 | 12 of 30 leaves differ; largest numeric difference 21 | identical (30 leaves) |
| `P.feedback.rho0.999.rows2500` | 6.1 | 65 of 124 leaves differ; largest numeric difference 230 | identical (124 leaves) |
| `A.gauss.rows700` | 12.2 | 122 of 443 leaves differ; largest numeric difference 276 | identical (443 leaves) |
| `D.gjr` | 11.4 | 189 of 389 leaves differ; largest numeric difference 36 | identical (389 leaves) |
| `M.volbreak1.8.trend3.gauss` | 1.2 | 5 of 39 leaves differ; largest numeric difference 1.24e+03 | identical (39 leaves) |

Determinism at BASE: unit `E.rows2500.beta0.03`: second run with two workers identical; one worker against two workers identical.

Unit tests at BASE: 18 ran, 2 failed, 0 errors, 0 skipped; failing: test_lab_and_independent_statistics_agree_on_fixed_inputs, test_one_world_of_a_cell_is_deterministic. At the task commit: 18 ran, 0 failed, 0 errors, 0 skipped.

The sampled cells are reproduced exactly at the task commit and not at BASE: VAL-01 measured
the B1 core, and the integrated core is another one. The two VAL-01 tests that fail at BASE are
`test_lab_and_independent_statistics_agree_on_fixed_inputs` and
`test_one_world_of_a_cell_is_deterministic`; these tests are under `validation/val01/`, outside
the suite `python -m unittest discover -s tests` whose baseline the assignment quotes.

## 9. Part C: STAT-02, CONF-01A, GEN-01A/B (limited)

All at BASE. The STAT-02 and CONF-01A cells are the exact reproductions the assignment names,
with the same seeds; those seeds are spent, and the result says whether the committed numbers
reproduce and nothing else.

### 9.1 STAT-02

| Check | Command | Result |
|---|---|---|
| unit tests | python -m unittest tests.test_lab_stat02 | 41 ran, 0 failed, 0 errors, 0 skipped |
| matrix rebuild | python -m lab.stat02_matrix docs/lab/results/stat02/report.json --out <work> --assess <work> | `docs/lab/results/stat02/admissibility.json`: byte-identical |
| matrix rebuild | python -m lab.stat02_matrix docs/lab/results/stat02/report.json --out <work> --assess <work> | `docs/lab/results/stat02/assessment.json`: byte-identical |
| tables | python docs/lab/results/stat02/summarise.py docs/lab/results/stat02/report.json | `docs/lab/results/stat02/report_tables.md`: identical line for line (434 lines) |
| code hash | – | lab.stat02_run.code_sha256() at BASE: `4d23cf48353a…`; report.json: `4d23cf48353a…`; equal: yes |

Sample: 7 of 80 units (7.86% of the worker's own timing) of `docs/lab/results/stat02/report.json`, same seeds, at BASE.

| Sampled unit | Worker's timing (s) | BASE, two workers, against the committed file |
|---|---|---|
| `tournament/trap/B/level@rows2500_regime400_drift0.003_rho0.995` | 202.8 | identical (87 leaves) |
| `family_resp/0:weak` | 185.8 | identical (51 leaves) |
| `family_null/0:null_iid` | 208.0 | identical (27 leaves) |
| `family_map/6:drift1400` | 222.7 | identical (51 leaves) |
| `tournament/boundary/B/level@rows2500_regime100_drift0.003_rho0.9` | 265.2 | identical (87 leaves) |
| `tournament/market/regime/grid_exogenous` | 355.8 | identical (87 leaves) |
| `map_market/1:market_regime_drift0.003` | 55.6 | identical (3003 leaves) |

### 9.2 CONF-01A

| Check | Command | Result |
|---|---|---|
| unit tests | python -m unittest tests.test_lab_conf01a tests.test_lab_conf01a_sim tests.test_lab_conf01a_tables | 71 ran, 0 failed, 0 errors, 0 skipped |
| analytic rebuild | python -m lab.conf01a_tables --analytic <work>/analytic.json | `docs/lab/results/conf01a/analytic.json`: byte-identical |
| code hash | – | declaration.json: `988756cdd081…`; lab.conf01a_sim.code_sha256() at BASE: `988756cdd081…`; report.json: `988756cdd081…`; tuning.json: `988756cdd081…`; equal: yes |

Sample: 25 of 29 units (46.80% of the worker's own timing) of `docs/lab/results/conf01a/report.json`, same seeds, at BASE.

| Sampled unit | Worker's timing (s) | BASE, two workers, against the committed file |
|---|---|---|
| `sequential garch/0.9/stable/0.5` | 0.3 | identical (80 leaves) |
| `comparators garch` | 18.3 | identical (2866 leaves) |
| `risk 2.0/0.75` | 0.6 | identical (516 leaves) |
| `size_power regime/stable` | 125.0 | identical (61324 leaves) |
| `size_power garch/regime` | 131.3 | identical (61324 leaves) |
| `sequential garch/0.9/regime/1.0` | 0.5 | identical (80 leaves) |
| `search regime` | 226.5 | identical (3748 leaves) |
| `sequential garch/0.9/stable/0.0` | 0.7 | identical (80 leaves) |
| `risk 1.25/0.75` | 0.6 | identical (516 leaves) |
| `risk 1.5/1.0` | 0.6 | identical (516 leaves) |
| `sequential regime/0.98/stable/0.0` | 0.7 | identical (80 leaves) |
| `sequential regime/0.9/stable/0.0` | 0.7 | identical (80 leaves) |
| `sequential garch/0.9/stable/1.5` | 0.3 | identical (80 leaves) |
| `risk 1.0/0.75` | 0.6 | identical (516 leaves) |
| `sequential heavy/0.9/stable/0.0` | 0.5 | identical (80 leaves) |
| `risk 1.5/0.75` | 0.6 | identical (516 leaves) |
| `sequential iid/0.9/stable/0.0` | 1.3 | identical (80 leaves) |
| `sequential garch/0.9/regime/1.5` | 0.5 | identical (80 leaves) |
| `sequential garch/0.9/regime/0.5` | 0.5 | identical (80 leaves) |
| `sequential heavy3/0.9/stable/0.0` | 0.5 | identical (80 leaves) |
| `risk 1.0/1.0` | 0.6 | identical (516 leaves) |
| `risk 2.0/1.0` | 0.6 | identical (516 leaves) |
| `comparators regime` | 19.8 | identical (2866 leaves) |
| `risk 1.25/1.0` | 0.6 | identical (516 leaves) |
| `sequential garch/0.9/stable/1.0` | 0.3 | identical (80 leaves) |

### 9.3 GEN-01A and GEN-01B

| Command | Result |
|---|---|
| python -m lab.gen01a --check docs/lab/results/gen01b | exit 0; artifacts match |
| python -m lab.gen01a --intact docs/lab/results/gen01a | exit 0; intact |
| python -m unittest tests.test_lab_gen01a | 44 ran, 0 failed, 0 errors, 0 skipped |
| `git status --porcelain docs/lab/results/gen01a docs/lab/results/gen01b` before and after | empty |

## 10. Mismatches, each with a one-command reproduction

Every command runs from the repository root in the lab environment, with full history of
`integration/p1-prep` and the seven wave-1 commits present (section 12). Each rewrites the named
result file; `git diff --stat validation/acc01/results/` then shows whether it is the committed
one.

| # | Mismatch | Size | Command | Where |
|---|---|---|---|---|
| 1 | DEC-01 `evaluation_report.json` and `claim_ceilings.json` are not reproduced at BASE (they are at the task commit) | section 6.2 | `python validation/acc01/acc01_dec01.py` | `results/dec01.json`, `reproduction` |
| 2 | DEC-01 (c), rules that read the price: `state/deep_drawdown/reject_unfavourable` beyond the limit | section 6.3 | `python validation/acc01/acc01_dec01.py && python validation/acc01/acc01_decide.py` | `results/agreement.json`, `tasks.DEC-01` |
| 3 | MEM-01 `acceptance.json` and `tuning.json` are not reproduced at BASE (they are at the task commit) | section 7.2 | `python validation/acc01/acc01_mem01.py` | `results/mem01.json`, `reproduction` |
| 4 | MEM-01: trials completed beyond a campaign's trial budget; second reserve look after the overrun | section 7.4 | `python validation/acc01/acc01_mem01.py` | `results/mem01_unresolved.json` |
| 5 | MEM-01: a closed family is run, decided and looked at again | section 7.4 | `python validation/acc01/acc01_mem01.py` | `results/mem01_unresolved.json` |
| 6 | SEARCH-01 sampled cells are not reproduced at BASE (they are at the task commit) | section 8.2 | `python validation/acc01/acc01_partb.py --task SEARCH-01` | `results/search01.json` |
| 7 | VAL-01 sampled cells are not reproduced at BASE (they are at the task commit) | section 8.4 | `python validation/acc01/acc01_partb.py --task VAL-01` | `results/val01.json` |
| 8 | VAL-01's own tests: 2 of 18 fail at BASE | section 8.4 | `python -m unittest discover -s validation/val01 -p "test_*.py"` | `results/val01.json`, `verification` |
| 9 | Ownership: paths outside the rows, module-level core hunks, order of the MEM-01 commits | section 4 | `python validation/acc01/acc01_ownership.py` | `results/ownership.json` |

For 1, 3, 6 and 7 a direct check without the driver is the task's own command at BASE written
to a scratch file and compared with the committed file, for example
`python -m lab.decision --report --suite report --sims 2000 --risk-sims 400 --workers 2 --out /tmp/evaluation_report.json`.

## 11. Run times

Wall-clock seconds of each step of `python validation/acc01/run.py`, two cores, every run in
order (`validation/acc01/runtimes.json`; this is the one committed file a rerun does not
reproduce, and it is not a result file). For each step the last figure is the complete second
run of `run.py --all` described in section 12; the figures before it are the run that wrote
the committed result file (two for `data01`, whose command was launched twice by mistake;
`decide` ran after M2 and again after M3; `tables` was added after the first run).

| Step | Runs | Seconds of each run, in order |
|---|---|---|
| run.py ownership | 2 | 0.8, 0.8 |
| run.py seeds | 2 | 0.4, 0.4 |
| run.py samples | 2 | 0.9, 0.8 |
| run.py data01 | 3 | 78.0, 52.5, 70.2 |
| run.py dec01 | 2 | 1057.1, 809.3 |
| run.py decide | 3 | 0.1, 0.1, 0.1 |
| run.py mem01 | 2 | 2005.6, 1922.9 |
| run.py bench01 | 2 | 514.0, 518.7 |
| run.py search01 | 2 | 2522.7, 2901.2 |
| run.py stat01 | 2 | 757.4, 453.7 |
| run.py val01 | 2 | 930.7, 661.0 |
| run.py stat02 | 2 | 1154.1, 600.0 |
| run.py conf01a | 2 | 430.2, 364.8 |
| run.py gen01 | 2 | 28.8, 28.6 |
| run.py tables | 1 | 0.1 |

Notes:

- The first `data01` figure, and the tests, selfcheck and `evaluation_report` regeneration
  inside the first `dec01` figure, shared the two cores with a duplicate launch of the same
  command (disclosed in the handoff); they are upper bounds.
- SEARCH-01 took 42 and 48 minutes, longer than the 30 minutes the assignment allows per Part B
  task: its sample was sized on the worker's own timing, and the integrated candidate runs the
  same cells more slowly.
- During the first run of the Part B and Part C steps the workspace evidently delivered about
  one core: a unit took as long with two workers as with one (the first STAT-01 unit: 121 s and
  119 s), where the second run took about half with two workers (59 s and 115 s). These
  per-unit times are in the ignored work log, not in a committed file. The outputs of the two
  runs are identical.

## 12. How to rerun, and what was not run

    pip install -r requirements-lab.txt                 # Python 3.12; numpy 2.5.5, pandas 3.1.1, scipy 1.18.1
    git fetch --unshallow origin integration/p1-prep    # full history, if the clone is shallow
    git fetch origin 08f8903162298c0b3373319258cc8b940c434274 06e55698b3eb51f59ff0116d4b42e1265127ef40 \
        84a1fd09d68f8346526a4ae36a74b42a8b57454a 6f632beea389a144dc9aca7ad7a6ad60da19dcea \
        2df9d4756fbb86a25b772a5013eebda8037ba38a 8573a7fa1365df22586fd0d9db8b7f72be32fbaf \
        32f394d033f57b5727e39fec4df3a16920d873b4        # the wave-1 commits are not ancestors of BASE
    python -m unittest discover -s validation/acc01 -p 'test_*.py'
    python validation/acc01/run.py --all --out validation/acc01/results
    python validation/acc01/acc01_tables.py --check validation/acc01/review_template.md docs/lab/reviews/ACC-01.md

A second complete run of `run.py --all` was made at the end, with every step re-executed and
nothing reused (2 h 19 min). It left every file under `validation/acc01/results/` byte-identical
to the committed one (`git status --short validation/acc01/` was empty after it). That run used
the same frozen drivers and the same seeds as the first; it is a reproduction and decides
nothing.

`run.py --list` prints the driver command behind each result file. Task commits are checked out
as detached worktrees under the ignored `data/ACC-01/work/trees/`; nothing in them or in any
task file is edited. Result files contain no clock, host name or absolute path.

Not run, and why:

- **Cross-OS hashes, DATA-01 (d):** one operating system here.
- **Part A regenerations were complete, not sampled;** nothing was left out of Part A.
- **Part B and Part C cells outside the declared samples** were not run: the assignment limits
  the compute per task. The share of each committed file that the sample covers is in
  section 2.
- **Determinism of Part B** was tested on the first sampled unit of each task only.
- **Part C at the task commits** was not run: those commits are ancestors of BASE and their
  files are unchanged in it (section 4), except the GEN-01A files, which GEN-01B changed.
- **Tuning files** of BENCH-01, SEARCH-01, STAT-01, VAL-01, STAT-02 and CONF-01A were not
  regenerated. MEM-01's `tuning.json` was (section 7.2).
- **Windows, Docker, the demo (`python -m lab demo`), protected suites and anything on real
  data** were not run.
- **No design critique, no fix and no acceptance statement** is made anywhere in this document.
