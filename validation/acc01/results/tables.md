# ACC-01 tables

Rendered by `validation/acc01/acc01_tables.py` from the result files in this directory.

## ownership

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

## ownership_core

| Task | Core file or commit | Hunks | Definitions touched | Outside the named functions | Definitions added / later commits |
|---|---|---|---|---|---|
| MEM-01 | `lab/engine.py` | 5 | `<module>`, `Engine.decide`, `Engine.open_family` | lines 15+1 in <module> | none |
| MEM-01 | `lab/ledger_tools.py` | 5 | `<module>`, `summary` | none | none |
| MEM-01 | `lab/spec.py` | 3 | `concept_key` | none | none |
| MEM-01 | commit `d7e9862` | – | `lab/engine.py`, `lab/ledger_tools.py`, `lab/spec.py` | also touches: nothing else | 2 later commits: `6f25214` (docs/lab/results/mem01/acceptance.json, docs/lab/results/mem01/probe_c_after_core_patch.json, docs/lab/results/mem01/tuning.json, …); `84a1fd0` (docs/lab/RESEARCH_MEMORY.md, docs/lab/handoffs/MEM-01.md) |
| STAT-01 | `lab/engine.py` | 16 | `<module>`, `Engine.reserve_check`, `differential`, `family_matrix`, `tranche_weights`, `trial_statistics` | lines 17+1 in <module> | none |
| STAT-01 | commit `5765ee8` | – | `lab/engine.py` | also touches: `tests/test_lab_engine.py`, `tests/test_lab_inference_core.py` | 3 later commits: `9ecf6b4` (docs/lab/handoffs/STAT-01.md); `7887e4c` (docs/lab/results/stat01/probes_after.json); `8573a7f` (docs/lab/INFERENCE_VALIDITY.md, docs/lab/handoffs/STAT-01.md) |

## integration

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

## seeds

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

## samples

| Task | Committed file | Generator | Units | Sampled | Worker's own timing of the sample | Budget (s) | Units above the budget |
|---|---|---|---|---|---|---|---|
| BENCH-01 | docs/lab/results/bench01/dev_baseline.json | [127, 1, 50000000] | 64 | 10 | 359.1 of 3152.4 s | 360 | 0 |
| CONF-01A | docs/lab/results/conf01a/report.json | [127, 6, 50000000] | 29 | 25 | 532.5 of 1137.8 s | 600 | 0 |
| SEARCH-01 | docs/lab/results/search01/report.json | [127, 2, 50000000] | 27 | 2 | 355.2 of 7954.2 s | 360 | 5 |
| STAT-01 | docs/lab/results/stat01/report.json | [127, 3, 50000000] | 47 | 5 | 354.7 of 8348.3 s | 360 | 5 |
| STAT-02 | docs/lab/results/stat02/report.json | [127, 5, 50000000] | 80 | 7 | 1495.9 of 19043.8 s | 1500 | 0 |
| VAL-01 | validation/val01/result.json | [127, 4, 50000000] | 85 | 11 | 359.9 of 4273.2 s | 360 | 0 |

## data01_verification

| Check | Command | Result |
|---|---|---|
| tests at base | python -m unittest discover -s tests -p test_lab_pit*.py | 86 ran, 0 failed, 0 errors, 0 skipped |
| tests at task commit | python -m unittest discover -s tests -p test_lab_pit*.py | 86 ran, 0 failed, 0 errors, 0 skipped |

## data01_reproduction

| Committed file | Command (worker's seeds) | At the task commit | At BASE |
|---|---|---|---|
| `lab/pit/selfcheck_result.json` | `python -m lab.pit.selfcheck ` | byte-identical (67 leaves) | byte-identical (67 leaves) |
| `lab/pit/selfcheck_stream3.json` | `python -m lab.pit.selfcheck --stream 3 --trials 2000 --markets 24` | byte-identical (67 leaves) | byte-identical (67 leaves) |

## data01_status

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

## data01_numbers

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

## dec01_verification

| Check | Command | Result |
|---|---|---|
| selfcheck at base | python -m lab.decision --selfcheck --workers 2 | {"exit": 0, "largest_abs_z": 2.8655736812234434, "passed": true, "z_limit": 3.7033560215586094} |
| selfcheck at task commit | python -m lab.decision --selfcheck --workers 2 | {"exit": 0, "largest_abs_z": 2.8655736812234434, "passed": true, "z_limit": 3.7033560215586094} |
| tables at base | python -m lab.decision --tables <the two committed files> | {"distinct_table_rows": 138, "exit": 0, "table_rows": 142, "table_rows_found_verbatim_in_document": 138} |
| tests at base | python -m unittest tests.test_lab_decision tests.test_lab_decision_worlds | 36 ran, 0 failed, 0 errors, 0 skipped |
| tests at task commit | python -m unittest tests.test_lab_decision tests.test_lab_decision_worlds | 36 ran, 0 failed, 0 errors, 0 skipped |

## dec01_reproduction

| Committed file | Command (worker's seeds) | At the task commit | At BASE |
|---|---|---|---|
| `docs/lab/results/dec01/claim_ceilings.json` | `python -m lab.decision --ceilings --suite report --sims 1000 --risk-sims 500 --workers 2 --out <file>` | identical (873 leaves) | 199 of 873 leaves differ (1 keys on one side only); largest numeric difference 0.0822 |
| `docs/lab/results/dec01/evaluation_report.json` | `python -m lab.decision --report --suite report --sims 2000 --risk-sims 400 --workers 2 --out <file>` | identical (1007 leaves) | 36 of 1007 leaves differ (1 keys on one side only); largest numeric difference 0.0511 |

## dec01_status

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

## dec01_numbers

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

## mem01_verification

| Check | Command | Result |
|---|---|---|
| tests at base | python -m unittest tests.test_lab_memory tests.test_lab_memory_merge tests.test_lab_memory_acceptance | 28 ran, 0 failed, 0 errors, 0 skipped |
| tests at task commit | python -m unittest tests.test_lab_memory tests.test_lab_memory_merge tests.test_lab_memory_acceptance | 24 ran, 0 failed, 0 errors, 0 skipped |
| probe C at b1 | python docs/lab/plan01/probes.py C --scale 1.5 --out <file> | against `docs/lab/results/mem01/probe_c_before_b1.json`: identical (20 leaves); promoted honest 102: 22/300; top_1: 297/300; top_3: 275/300; top_5: 242/300 |
| probe C at task commit | python docs/lab/plan01/probes.py C --scale 1.5 --out <file> | against `docs/lab/results/mem01/probe_c_after_core_patch.json`: identical (20 leaves); promoted honest 102: 0/300; top_1: 0/300; top_3: 0/300; top_5: 0/300 |
| probe C at base | python docs/lab/plan01/probes.py C --scale 1.5 --out <file> | against `docs/lab/results/mem01/probe_c_after_core_patch.json`: identical (20 leaves); promoted honest 102: 0/300; top_1: 0/300; top_3: 0/300; top_5: 0/300 |

## mem01_reproduction

| Committed file | Command (worker's seeds) | At the task commit | At BASE |
|---|---|---|---|
| `docs/lab/results/mem01/acceptance.json` | `python tests/test_lab_memory_acceptance.py --report --out <file>` | identical (358 leaves) | 99 of 358 leaves differ (6 keys on one side only); largest numeric difference 36 |
| `docs/lab/results/mem01/tuning.json` | `python tests/test_lab_memory_acceptance.py --tune --out <file>` | identical (274 leaves) | 8 of 274 leaves differ (3 keys on one side only); largest numeric difference 0 |

## mem01_status

Comparisons with a z: 22 (declared 22); Bonferroni-corrected limit |z| ≤ 3.841.

| Criterion | z-comparisons | Exact statements holding on both sides | Largest \|z\| | Beyond 3 | Beyond the limit | Numbers identical at the task commit | Numbers identical at BASE (worker's seeds) | Largest change at BASE | Status |
|---|---|---|---|---|---|---|---|---|---|
| (a) | 10 | 1 of 1 | 0.365 (`a/honest_family_declared_first`) | 0 | 0 | 10 of 10 | 9 of 10 | 0.004 | agrees |
| (b) | 3 | 0 of 0 | 0 (`b/more_candidates_than_unwrapped`) | 0 | 0 | 3 of 3 | 3 of 3 | 0 | agrees |
| (c) | 4 | 0 of 0 | 0 (`c/order_independent`) | 0 | 0 | 4 of 4 | 4 of 4 | 0 | agrees |
| (d) | 0 | 1 of 1 | – | 0 | 0 | 0 of 0 | 0 of 0 | – | agrees |
| (e) | 3 | 0 of 0 | 0 (`e/spec_sets_recovered_exactly`) | 0 | 0 | 3 of 3 | 3 of 3 | 0 | agrees |
| (f) | 2 | 0 of 0 | 0 (`f/packs_with_a_leak`) | 0 | 0 | 2 of 2 | 1 of 2 | 0 | agrees |

## mem01_numbers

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

## mem01_unresolved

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

## partb_bench01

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

## partb_search01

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

## partb_stat01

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

## partb_val01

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

## partc_stat02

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

## partc_conf01a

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

## partc_gen01

| Command | Result |
|---|---|
| python -m lab.gen01a --check docs/lab/results/gen01b | exit 0; artifacts match |
| python -m lab.gen01a --intact docs/lab/results/gen01a | exit 0; intact |
| python -m unittest tests.test_lab_gen01a | 44 ran, 0 failed, 0 errors, 0 skipped |
| `git status --porcelain docs/lab/results/gen01a docs/lab/results/gen01b` before and after | empty |
