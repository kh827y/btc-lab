# ACC-01 handoff — independent reproduction and coordinator-seed measurements

Status: **in progress (M1 to M4 done; review document pending).** This file is rewritten at every milestone. ACC-01 measures and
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
| M1 declarations (samples, agreement rule, seed confirmation), ownership findings | done | `9ea3731` |
| DATA-01 and DEC-01 drivers and the decision script, frozen before the coordinator seeds | done | `bd1e7c6` |
| M2 DATA-01 and DEC-01, Part A | done | `56dfa62` |
| MEM-01 driver with the unresolved-item reproductions, frozen before the coordinator seeds | done | `7955852` |
| M3 MEM-01, Part A, with the reproductions of its unresolved items | done | `fc92527` |
| Part B and Part C drivers, frozen before the sampled cells were run | done | `cca0f3d` |
| M4 Part B and Part C | done | this commit |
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
  `validation/acc01/declaration.json` (`seeds.coordinator_block.allocation`). **Spent so far:** DEC-01
  127 000 000–127 001 999 (evaluation and ceilings) and 127 002 000–127 002 199 (identities); DATA-01
  stream 11 (seeds 0–1999, 1 000 000–1 001 999, markets 0–23); MEM-01 127 010 000–127 010 999,
  127 020 000–127 020 999, 127 030 000–127 030 199, 127 040 000–127 040 499, 127 050 000–127 050 199,
  127 060 000–127 060 199 and, for the unresolved-item reproductions, 127 070 000–127 070 019.
- Driver-test block 127 900 000–127 999 999 (and DATA-01 stream 12): tiny runs that test the
  drivers; decides nothing. **Used:** DATA-01 stream 12 (20 trials, 2 markets); DEC-01
  127 900 000–127 900 019 and 127 905 000–127 905 009; MEM-01 four seeds from each of 127 900 000,
  127 910 000, …, 127 950 000 and 127 970 000–127 970 001. This block is not in the assignment; see
  "Assumptions".
- Confirmation that no handoff used the coordinator integers: `results/seed_confirmation.json`,
  all eleven tasks `confirmed`.

## Commands so far

    python -m unittest discover -s validation/acc01 -p 'test_*.py'          # 20 tests, OK, 1 skipped (review not written)
    python validation/acc01/run.py --only ownership seeds samples --out validation/acc01/results   # 3 s

## Disclosures

- **The M2 command was started twice.** `python validation/acc01/run.py --only data01 dec01 decide`
  was launched in the background, wrongly taken for dead, and launched again. For about ten
  minutes two processes ran the same deterministic steps on the same two cores; the second one
  was then killed by a tool time limit and the first ran to the end. Consequences: (1) the
  DATA-01 stream-11 command was executed twice by the same frozen code, with one output (the
  step is deterministic); (2) the DEC-01 coordinator-seed step ran once, after the second
  process was gone; (3) the runtimes of the DATA-01 steps and of the DEC-01 tests, selfcheck and
  `evaluation_report` regenerations include that contention and are upper bounds. No cell was
  retuned, no rule or script changed.
- In this sandbox processes advance only while a tool call is active, so long runs are driven by
  repeated waits; every step is cached under `data/ACC-01/work/steps/` and a restarted command
  resumes after the last finished step.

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

## M2 results in one paragraph (numbers: `validation/acc01/results/agreement.json`)

DATA-01: both committed selfcheck files are regenerated byte-identically at the task commit and
at BASE; all 28 z-comparisons against stream 11 are within the limit (largest |z| 0.82 of 3.90);
status `agrees` for (a), (b), (c), (e), (f) and for the local hashes of (d); (d) across operating
systems is `not verifiable here`. DEC-01: both committed files are regenerated identically at the
task commit; at BASE 36 and 199 leaves differ (code hash, compute fingerprint and every quantity
that passes through the engine's test, which the integrated core changed; no measured mean
changes). 71 of 72 z-comparisons are within the limit 4.12; the one beyond it is the
wrong-direction rejection rate of the deep-drawdown rule on the null regime world (worker
139/998 on the B1 core, coordinator 77/999 at BASE, z 4.47), where BASE on the worker's own
seeds gives 63/998 (z -1.22 against the coordinator). Status: (a), (b), (c, rules that do not
read the price), (d), (e) `agrees`; (c, rules that read the price) `disagrees`; (f) `not
verifiable here`.

## M3 results in one paragraph (numbers: `results/mem01.json`, `mem01_unresolved.json`, `agreement.json`)

MEM-01: `tuning.json` and `acceptance.json` are regenerated identically at the task commit. At
BASE 8 and 99 leaves differ: the integrated measurement code writes a different format with
additional keys, the code hashes differ, and the rates that pass through the engine's test move
(honest family declared first 102/1000 at the task commit, 98/1000 at BASE on the same seeds).
Probe C: the committed before/after files are reproduced exactly at B1 and at the task commit
and also at BASE. All 22 z-comparisons against the coordinator seeds are within the limit
(largest |z| 0.37 of 3.84); status `agrees` for (a) to (f). Unresolved items, 20 planted worlds,
same outcome in every world at BASE and at the task commit: `Engine.run` completes 11 trials
beyond a campaign's trial budget; a decision taken after the overrun promotes nothing
("campaign: budget exceeded"), but a candidate frozen before the overrun still receives its
second reserve look; a closed family accepts further trials, is decided again with a promotion
and receives reserve looks; no world shows a reserve look beyond the policy limit of two per
concept.

## M4 results in one paragraph (numbers: `results/bench01.json` … `gen01.json`)

Sampled committed cells, same seeds. BENCH-01: 10 of 10 units identical at BASE and at the task
commit. STAT-01: 5 of 5 identical at both. SEARCH-01: 2 of 2 identical at the task commit, 0 of 2
at BASE (519 and 237 leaves differ). VAL-01: 11 of 11 identical at the task commit, 0 of 11 at
BASE; its own tests fail 2 of 18 at BASE and pass at the task commit. Determinism (second run
with two workers, and one worker against two) holds for the first sampled unit of all four
tasks. STAT-02: 41 tests pass, `admissibility.json` and `assessment.json` rebuilt byte-identically,
`report_tables.md` reproduced line for line, code hash equal, 7 of 7 sampled reporting units
identical. CONF-01A: 71 tests pass, `analytic.json` rebuilt byte-identically, one code hash in
the three files and in the present code, 25 of 25 sampled units identical. GEN-01A/B: `--check`
"artifacts match", `--intact` "intact", 44 tests pass. Run times: BENCH-01 514 s, SEARCH-01
2523 s (above the 30-minute budget, see below), STAT-01 757 s, VAL-01 931 s, STAT-02 1154 s,
CONF-01A 430 s, GEN-01 29 s.

SEARCH-01 exceeded the budget of 30 minutes: the sample was sized on the worker's own timing
(355 s for the two units), but the same two units take 478 s and 236 s at BASE with two
workers, and the one-worker determinism run about twice the first. Nothing was cut after the
fact; the declared sample was run as declared.

## Next step

Write the review document from the result files, run the full verification (`run.py --all` as a
second complete run, the ACC-01 tests, the full test suite), final handoff (M5).
