# VAL-01 handoff — blind adversarial review of the inference layer

Status: **complete** for milestones M1, M2 and M3 of PLAN-01 §7 VAL-01, with the limits listed
under "Not verified" and "Remaining". Report: `docs/lab/reviews/VAL-01.md`.

- Branch `dev/val-01`, base B1 `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` (verified: the workspace
  head was exactly that commit before the branch was created).
- Synthetic data only. No file under `lab/` or `tests/` is edited. No other worker's branch,
  design or result was fetched or read. Single agent; no subagents, external models or paid calls.
- Owned files only: `validation/val01/`, `docs/lab/reviews/VAL-01.md`, this file.

## Completed

| Milestone | Content | Commit |
|---|---|---|
| Before M1 | Independent implementation, worlds, agreement check | `66dcbd5` |
| M1–M3 code | Probes, attack cells, deterministic checks, runner, tabulation | `fe97ba3` |
| M1–M3 results | Final cells, `result.json`, `failure_worlds.json`, `tuning.json`, report | the commit that contains this file |

- **M1** Independent implementation agrees with the lab on 13 of 13 fixed inputs (largest
  difference below 1e-12) and on the first 20 worlds of each of 85 cells. Probes A, B, C, D, E
  confirmed.
- **M2** First failure class beyond the plan: `forward_min_return` when volatility has levels.
- **M3** Report with ten ranked failures, ten attack classes that found nothing, the coverage
  table and the end-to-end (E2 then R1) measurements.

## Exact commands and results (Linux, Python 3.12.3, numpy 2.5.5, scipy 1.18.1, pandas 3.1.1, statsmodels 0.15.0, 2 cores)

| Command | Result |
|---|---|
| `git rev-parse HEAD` before branching | `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` |
| `python -m pip install -r requirements-lab.txt` | installed; the setup had installed `requirements.txt` only |
| `python -m unittest discover -s tests -p "test_lab_*.py"` at B1 | 50 tests OK |
| `python -m lab demo` at B1 | 434 ledger records; null world promotes nothing, best adjusted p 0.778; planted world best adjusted p 0.0004; replay matches |
| `python -m unittest discover -s tests` on the final tree | 443 tests OK, none skipped |
| `python -m unittest discover -s validation/val01 -p "test_*.py"` | 18 tests OK |
| `python validation/val01/run.py --all --out validation/val01/result.json` | 85 cells, 197 700 simulated worlds, 4 283 s; agreement accepted 13/13; simulation code hash `106ae041abe11298611252ed1351207915a2fb1ac5773ba0f2e246e03c07d292`; lab compute fingerprint `113ad4f591ea46b1…` (the one `BENCHMARK.md` quotes) |
| `python validation/val01/digest.py validation/val01/result.json --update` | 1 267 statistics with a nominal level; 237 failure statistics; 220 survive Bonferroni |
| `python validation/val01/digest.py validation/val01/result.json --failures validation/val01/failure_worlds.json` | 237 failure records |
| `python validation/val01/tables.py validation/val01/result.json --build validation/val01/report_template.md docs/lab/reviews/VAL-01.md` | report rendered |
| `python validation/val01/tables.py validation/val01/result.json --check docs/lab/reviews/VAL-01.md` | every percentage and interval end in the report is a rate or interval end of `result.json` |
| `python validation/val01/run.py --tuning --out validation/val01/tuning.json` | tuning cells on tuning seeds |

`result.json` records `git_head_at_run` `fe97ba3`: the run started from that commit with the last
cell edits in the working tree. Those edits are in the commit that contains this file, and the
code hash above is the hash of the committed simulation files (`python -c "import sys;
sys.path.insert(0,'validation/val01'); import run; print(run.code_sha256())"`).

## Scientific acceptance (plan §7 VAL-01)

| Criterion | Result |
|---|---|
| Independent and lab statistics agree to 1e-9 on at least three fixed inputs, or the discrepancy is explained | Met: 13 of 13; one explained discrepancy (purge gap of per-decision families with step above one, shown by imposing the lab's gap) |
| Each reported failure has at least 2 000 simulations, an interval that excludes 1.5 × nominal, a minimal reproduction and a stated mechanism | Met for every record in `failure_worlds.json`. Statistics with fewer usable trials are labelled supporting. Deterministic failures (missing bar, crash) have no rate. |
| The coverage table lists every attack class tried | Met: report §7; classes that found nothing in §6 |
| `run.py --all` reproduces every number in the report | Tables are rendered from `result.json`, which is one from-scratch execution of the committed code. That full execution was not repeated; four of its cells were re-executed afterwards and were bit-identical, as were all cells with unchanged counts across the earlier executions. |

## Results in one paragraph

Probes A–E confirmed. New failures: `forward_min_return` under volatility levels with slow
features (N1 returns); trending or cycle features under one change of the expected return;
full-sample selection inside a plugin passing the truncation test; the purge gap of
per-decision families with a step above one; the `linear_wf` intercept bias; a crash of
`evaluate_family` on one missing close. Probe B is mitigated at 2 500 rows by the `suspect_leak`
flag and not at 4 000 or 5 500 rows. Ten attack classes found nothing. Numbers: the report.

## Assumptions

- Null kinds N1 and N2 as defined in report §2.1; N2 worlds violate the lab's stated assumption
  on purpose.
- "Nominal" for each statistic as in report §2.2; the joint nominal of the end-to-end cells is
  the product of the two stage levels.
- Plausibility for Bitcoin is judgment; no market data were used.

## Not verified

- A second full execution of the final code. Determinism is shown by earlier executions agreeing
  on all cells with unchanged counts (75 of 75, then 67 of 67) and by four cells re-executed from
  the final tree (`M.step14.h90`, `T.regime.randomwalk`, `W.mds`, `Y.plugin.gauss`: identical).
- Other platforms (Windows, other library versions). No protected-seed run (no key exists).
- `Engine.reserve_check` through frozen candidates and the vault: the reserve statistic is
  reproduced from its statistical lines and matches `lab.benchmark.reserve_outcome` on 15 cases.
- `linear_wf`, `controls` and plugins have no independent implementation.
- STAT-01's design or results: not seen, by construction.

## Deviations from the plan

1. "Each failure is committed when found": failures were found in tuning scans and are committed
   together with the final result file, not one commit per failure.
2. The reporting cells were executed three times; simulation counts of fifteen cells were raised
   once after the second execution and three cells were added (report §2.3). No cell was dropped
   and no parameter of an existing cell was changed.
3. Added to the plan's rule: a Bonferroni bound for every failure statistic, and the statistic
   "promoted to E2" that applies the flags of `Engine.decide`.
4. The report is rendered from a template (`validation/val01/report_template.md`) so that no
   table is typed by hand. Edit the template, not the rendered file.
5. Lab dependencies were installed into the workspace environment with pip (`requirements-lab.txt`).

## Open questions for the coordinator

- Should a held candidate (`suspect_leak`, `few_episodes`) count as a rejection of the lab? The
  report gives both the bare family test and the promotion rate.
- Is 0.10 × 0.05 the intended joint level of E2 then R1? The documents do not say.
- Failure 1 (post-hoc family) and failure 6 (plugin selection) are outside the inference core.
  Who owns them at I1?

## Remaining

- After I1: point the four calls of `validation/val01/harness.py` class `Lab` at the corrected
  core and rerun `--all`. Unresolved failures block G1 by the plan.
- Not mapped: failure 7 at other steps and horizons and for mixed families; failure 4 beyond
  5 500 rows and at other amplitudes on reporting seeds; power loss from failure 8 and from
  `suspect_leak` at long horizons; changes that fall inside the reserve rows; a second reserve look.

## Next step

Nothing further is needed from this workspace for VAL-01. The coordinator reviews the branch at
its final SHA, reruns `python validation/val01/run.py --all --out /tmp/result.json` (about 75
minutes on two cores) to confirm the cells, and after integration I1 repeats it against the
STAT-01 core. An interrupted run resumes from `<out>.partial`; do not edit `cells.py` during a
run, because the lab hashes plugin source from the file at call time.
