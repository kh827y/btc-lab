# ACC-01 handoff — independent reproduction and coordinator-seed measurements

Status: **in progress (M1 done).** This file is rewritten at every milestone. ACC-01 measures and
reports; it decides nothing about any task.

- Branch `dev/acc-01`, BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f` (verified with
  `git rev-parse HEAD` before the branch was created; it is the tip of `integration/p1-prep`).
- Single agent, synthetic data only, no model or paid call. Nothing outside `validation/acc01/`,
  `docs/lab/reviews/ACC-01.md` and this file is changed.
- Environment: Linux x86-64, 2 cores, Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1,
  statsmodels 0.15.0, arch 9.0.0 (`pip install -r requirements-lab.txt` with pandas pinned to
  3.1.1, in a virtual environment outside the repository).

## Milestones

| Milestone | State | Commit |
|---|---|---|
| Declaration and drivers, before any report draw | done | `817383d` |
| M1 declarations (samples, agreement rule, seed confirmation), ownership findings | done | this commit |
| M2 DATA-01 and DEC-01, Part A | not started | |
| M3 MEM-01, Part A, with the reproductions of its unresolved items | not started | |
| M4 Part B and Part C | not started | |
| M5 review document and handoff | not started | |

## Inputs fetched

The seven wave-1 commits are not ancestors of BASE. They were fetched from the published review
branches, read-only, into remote-tracking refs:

    git fetch --unshallow origin integration/p1-prep
    git fetch origin '+refs/heads/review/hoplite/*/dev/data-01:refs/remotes/origin/review/data-01'   # and dec-01,
        # mem-01, bench-01, search-01, stat-01, val-01 (exact ref names: `git ls-remote origin 'refs/heads/review/*'`)

Each task commit of the assignment table resolves to a commit object and B1 `a818d4b` is its
merge base with B1 (`results/ownership.json`, `base_is_ancestor`).

## Seeds

- Own namespace 127, `default_rng([127, stream, seed])`: test block 0–999 (unit tests of the
  sampler); no tuning draw; report block seed 50 000 000, streams 1–6, one draw per sampled task
  (the permutation of its committed cells). **Spent:** `[127, 1..6, 50000000]`.
- Coordinator block 127 000 000–127 099 999, as `seed` of the tasks' own generators: allocation in
  `validation/acc01/declaration.json` (`seeds.coordinator_block.allocation`). Nothing drawn yet.
- Driver-test block 127 900 000–127 999 999 (and DATA-01 stream 12): tiny runs that test the
  drivers; decides nothing. Nothing drawn yet. This block is not in the assignment; see
  "Assumptions".
- Confirmation that no handoff used the coordinator integers: `results/seed_confirmation.json`,
  all eleven tasks `confirmed`.

## Commands so far

    python -m unittest discover -s validation/acc01 -p 'test_*.py'          # 20 tests, OK, 1 skipped (review not written)
    python validation/acc01/run.py --only ownership seeds samples --out validation/acc01/results   # 3 s

## Assumptions (to be confirmed by the coordinator)

1. Agreement rule: "|z| ≤ 3 after a Bonferroni correction over the comparisons of the task" is
   read as keeping the two-sided level of a single |z| ≤ 3 (0.0027) for the whole task, i.e.
   |z| ≤ Φ⁻¹(1 − 0.0027/(2m)). The uncorrected flag |z| ≤ 3 is written beside every comparison,
   so the other reading can be taken from the same table.
2. The Part B budget of 30 minutes per task is read as covering all runs of the task (BASE,
   task commit, two determinism runs). Samples are sized at 360 s of the worker's own committed
   two-worker timings.
3. A driver-test block outside the coordinator block is used so that no coordinator seed is
   spent on testing a driver.
4. DATA-01 takes a stream, not a seed offset: its fresh draws are stream 11 as the assignment
   prescribes, not integers of the coordinator block.

## Next step

Write and freeze the DATA-01 and DEC-01 drivers and the decision script, commit, then run them
(M2).
