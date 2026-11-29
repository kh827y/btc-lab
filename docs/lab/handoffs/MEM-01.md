# MEM-01 handoff — research memory, family guard, campaign accounting, ledger merge

- Branch: `dev/mem-01`
- Base (B1): `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` (verified before branching: `HEAD`, `main` and `origin/main` all equal it; working tree clean)
- Dependencies on other tasks: none (wave 1). No other task's file was edited.
- Scope: PLAN-01 §7 MEM-01. Synthetic data only. Single agent, no model calls, no paid API.
- Environment: Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0 (`requirements-lab.txt`), 2 CPU cores.
- Full description, measurements and limits: `docs/lab/RESEARCH_MEMORY.md`.

## Status

| Item | State | Commit |
|---|---|---|
| Baseline checks at B1 | done | — |
| M1 family guard and probe C test | done | `d19e07e` |
| M2 campaign level and merge | done | `8a0c128` |
| M3 fingerprints and null records | done | `575f740` (with M4), refined in `6f25214` |
| M4 context packs | done | `575f740` |
| Core patch (core files only) | done | `d7e9862` |
| Acceptance simulations, committed results | done | `6f25214` |
| `docs/lab/RESEARCH_MEMORY.md`, this handoff | done | the commit after `6f25214` |

Nothing in the assignment is left unstarted. What is incomplete as science is listed under
"Not verified" and in `RESEARCH_MEMORY.md` §12.

## Files

| File | Content |
|---|---|
| `lab/campaign.py` | Derived ledger view; declaration guard; campaigns; `open_family` and `decide` used by the engine; `memory_note` |
| `lab/memory.py` | Fingerprints, similarity, clusters, behavioural concept; exposure; null records; closure; lookup; context packs |
| `lab/ledger_merge.py` | `merge`, `merge_all`, `state_digest`, `python -m lab.ledger_merge TARGET SHARD...` |
| `lab/engine.py`, `lab/spec.py`, `lab/ledger_tools.py` | Core patch `d7e9862` only |
| `tests/test_lab_memory.py` (14), `tests/test_lab_memory_merge.py` (7), `tests/test_lab_memory_acceptance.py` (3) | Tests; the third also holds the measurement code |
| `docs/lab/results/mem01/` | `probe_c_before_b1.json`, `probe_c_after_core_patch.json`, `tuning.json`, `acceptance.json` |

## Commands and results

| Command | Result |
|---|---|
| B1: `python -m unittest discover -s tests -p 'test_lab_*.py'` | 50 tests, OK |
| B1: `python -m lab demo --out <dir>` | Null world: 29 naive hits, nothing promoted. Planted world: `f2 z90>0 h7` and `f2 z90>0 in regime h7` promoted, both `replicated`, R1. 434 records. Replay matches. |
| B1: `python docs/lab/plan01/probes.py C --scale 1.5` | 300 null worlds: 99.0% / 91.7% / 80.7% (best 1 / 3 / 5); honest full family 7.3% |
| Final: `python -m unittest discover -s tests -p 'test_lab_*.py'` | 74 tests, OK, none skipped (50 existing unchanged + 24 new) |
| Final: `python -m unittest discover -s tests` | 467 tests, OK, none skipped |
| After core patch: `python -m lab demo --out <dir>` | Null world unchanged. Planted world: `f2 z90>0 h7` promoted, `replicated`, R1; four held as redundant. 432 records. Replay matches. |
| After core patch: `python docs/lab/plan01/probes.py C --scale 1.5` | 0 of 300 for best 1 / 3 / 5 (95% upper bound 1.3%). The probe's own "honest" family is also 0 of 300: the probe declares it after the wide look in the same ledger. |
| `python tests/test_lab_memory_acceptance.py --tune --out docs/lab/results/mem01/tuning.json` | 30 tuning sets, about 20 s. Threshold 0.90 adopted (see deviations). |
| `python tests/test_lab_memory_acceptance.py --report --out docs/lab/results/mem01/acceptance.json` | About 9 minutes on two cores. Results below. |

## Scientific acceptance (report seeds; counts and 95% intervals in `acceptance.json`)

| Criterion | Result | Met |
|---|---|---|
| (a) Probe C promotes no more often than the honest full family | Re-declared families: 0 of 1 000 each (upper bound 0.38%). Honest family declared first: 10.2% (8.5–12.2%) | yes |
| (b) Vacuous condition or control: no new cluster, no new reserve budget | 0 of 500 worlds with more candidates, reserve budgets or clusters than the unwrapped family (upper bound 0.76%) | yes, at the promotion gate; the budget key itself is unchanged (unresolved 1) |
| (c) Merge deterministic, order-independent, idempotent, reports conflicts | 200 of 200 random configurations, every arrival order (lower bound 98.1%) | yes, with order independence defined on state |
| (d) Reserve budget cannot be spent twice through shards | Exactly 2 grants in 104 merged ledgers; looks taken inside shards are counted and block further grants | yes for the evaluator ledger; a look already taken in a shard cannot be undone |
| (e) Cluster precision and recall reported | 1.000 / 1.000 on 200 sets (200 of 200 recovered exactly, lower bound 98.1%); unlabelled cells reported | reported; sets are easy by construction |
| (f) Canary never in a context pack | 0 of 3 564 canaries in 200 packs | yes |

Additional measurements: an exact-repeat guard is passed by moving one threshold by 1e-6
(99.5% / 93.1% / 83.2% promoted), a behavioural-twin guard by halving the windows (53.2% /
49.1% / 40.1%); three families declared together with a split level promote in 9.4%
(7.7–11.4%) of null worlds against a declared 10%, and in 28.2% without the split.

## Deviations from PLAN-01

1. Guard wider than the plan's wording: any outcome on overlapping rows of the dataset, not only members with a prior outcome. Measured reason above.
2. Behavioural clusters supplement the concept key; they do not replace it, and the reserve budget is still keyed by the recorded concept key.
3. `lab/ledger.py` not patched (the patch surface allowed it; nothing needed it).
4. Results directory `docs/lab/results/mem01/` and measurement code inside `tests/test_lab_memory_acceptance.py`: neither is named in the ownership table.
5. M3 and M4 share one commit.
6. Similarity threshold: the criterion written before the tuning run selects 0.95; it was replaced after the tuning table, before any report seed, by a stricter recall requirement that selects 0.90. Both are in `tuning.json`.
7. After the core patch commit, owned files changed again (`6f25214`): behavioural concepts in the promotion rule. No core file changed after `d7e9862`.
8. `open_family` raises `ValueError` instead of `TypeError` for a fixed family without specs.

## Unresolved

1. `Engine.reserve_check`, `freeze` and `evaluate_family` are outside the patch surface, so the reserve budget key is not behavioural. Wrapped copies are stopped at promotion, not at the budget.
2. `lab/campaign.py`, `lab/memory.py`, `lab/ledger_merge.py` hold the promotion rule and are not in `protected_paths` (coordinator-owned policy file).
3. Trial budgets of a campaign are checked at opening and at decision, not inside `Engine.run`. Closing a family does not lock it.
4. The guard does not see legacy exposure, other dataset identifiers for the same data, or the rows of earlier reserve accesses.
5. Two columns correlated below about 0.95 are treated as different bets.
6. `docs/lab/plan01/probes.py C` measures its honest family in the same ledger as the wide look; after the patch that number is 0 by construction.

## Not verified

- Validity of the family test itself on any world beyond the grid on `null_garch` and `linear`.
- Behaviour of fingerprints for fitted signals, plugins, `forward_min_return`, control baselines.
- Process isolation between roles; Windows; Docker; any real data; any source access.
- STAT-01's core patch was not available; the order "STAT-01, then MEM-01" was not rehearsed. The two patches touch different functions of `lab/engine.py`; the import line added at the top of the file is the only shared region.

## Assumptions

- One dataset identifier keeps one time axis across snapshots.
- Workers cannot see outcomes that are not yet in the ledger they declare in, and repeat the target's declaration exactly.
- A shard is identified by the hash of its genesis record.
- Returns unpredictable with constant variance, for the reading of similarity as the correlation of test statistics.

## Next step

Integration I1: apply STAT-01's core patch, then `d7e9862`; rerun the 74 lab tests, the demo and
`probes.py C`; regenerate `acceptance.json` (the code hash changes with `engine.py`) and compare
with the table above. Then decide items 1 and 2 of "Unresolved": add the three files to
`protected_paths`, and let CORE-02 or CONF-01 record the behavioural concept in
`candidate_frozen` and budget the reserve on it.
