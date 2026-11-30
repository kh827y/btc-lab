# ACC-01 handoff — independent reproduction and coordinator-seed measurements

Status: **complete. All five milestones are done and the final verification was run.**

**Nothing in this task is an acceptance decision.**

ACC-01 measures and reports. It makes no decision about any task; the coordinator decides from
`docs/lab/reviews/ACC-01.md` and the result files behind it.

- Task ACC-01 (P1). Branch `dev/acc-01`. BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f`, verified
  with `git rev-parse HEAD` before the branch was created (it is the tip of `integration/p1-prep`).
- Draft pull request into `integration/p1-prep`: kh827y/btc-lab#72. Not merged, not marked ready.
- Single agent, no subagents, synthetic data only, no model or paid call, no network access for
  data. Nothing under `data/` was read except this task's own ignored work directory
  `data/ACC-01/work/`.
- Environment: Linux x86-64, 2 cores, Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1,
  statsmodels 0.15.0, arch 9.0.0 (`pip install -r requirements-lab.txt`, with pandas pinned to
  the 3.1.1 that COMMON.md names, in a virtual environment outside the repository).

## 1. Milestones

| Milestone | State | Commit |
|---|---|---|
| Declaration (seed blocks, sampling rule, agreement rule) and first drivers, before any report draw | done | `817383d` |
| **M1** samples drawn, seed confirmation, ownership findings for all eleven tasks | done | `9ea3731` |
| DATA-01 and DEC-01 drivers and the decision script, frozen before the coordinator seeds | done | `bd1e7c6` |
| **M2** DATA-01 and DEC-01, Part A | done | `56dfa62` |
| MEM-01 driver with the two reproductions, frozen before the coordinator seeds | done | `7955852` |
| **M3** MEM-01, Part A, with the reproductions of its unresolved items | done | `fc92527` |
| Part B and Part C drivers, frozen before the sampled cells were run | done | `cca0f3d` |
| **M4** Part B and Part C | done | `7c14a06` |
| Table renderer (presentation only) | done | `a9997e5` |
| **M5** review document | done | `4c97a62` (first rendering), final in the commit that contains this file |
| **M5** final verification and this handoff | done | the commit that contains this file |

## 2. Acceptance criteria of the assignment

| Criterion | Evidence | Result |
|---|---|---|
| (a) Every criterion of DATA-01, DEC-01 and MEM-01 has a row with all four entries, or an explicit "not verifiable here" with the reason | Review sections 5.3, 5.5, 6.3, 6.5, 7.3, 7.5: 18 criteria; 16 have rows with the worker's number, both regenerations and the coordinator-seed number; DATA-01 (d) across operating systems and DEC-01 (f) are "not verifiable here" with their reasons. `test_every_criterion_of_part_a_has_a_status_from_the_declared_list` | met |
| (b) The sampling rules and the agreement rule were committed before the runs they govern | Rules `817383d` → samples `9ea3731` → drivers `bd1e7c6`, `7955852`, `cca0f3d` → results `56dfa62`, `fc92527`, `7c14a06`. No result-writing driver changed after its commit (the committed result files carry the hash of the present drivers; `test_driver_hashes`) | met |
| (c) Every command in the review can be rerun from the repository root and gives the committed result file | Second complete run of `python validation/acc01/run.py --all --out validation/acc01/results` with the step cache moved aside: all 15 steps re-executed (8333 s); `git status --short validation/acc01/` empty afterwards, so the 15 JSON result files and `tables.md` are byte-identical to the committed ones. `acc01_tables.py --check`: the review is what the template renders. Not covered: a rerun on another machine or library build | met on this machine |
| (d) No statement of the form "accepted", "valid" or "G1 met"; statuses are "agrees", "disagrees", "not reproduced", "not verifiable here" | `test_no_acceptance_statement` (word search of the review), `test_every_criterion_…` (statuses) | met |
| (e) Nothing outside "Owns" differs from BASE | `git diff --name-only BASE..HEAD`, section 10 | met |

What the measurements found is in the review, section 1. In one paragraph: DATA-01 reproduces
byte for byte at the task commit and at BASE and agrees on stream 11 for every criterion that
can be measured here; DEC-01 and MEM-01 reproduce exactly at their task commits and not at BASE;
on the coordinator seeds every MEM-01 criterion agrees, every DEC-01 criterion agrees except
(c) for rules that read the price, where one of twelve comparisons is beyond the declared
limit (the worker's number comes from the B1 core; BASE on the worker's own seeds agrees with
the coordinator seeds); both MEM-01 unresolved items are reproduced, one reaches a second
reserve look, the other a promotion and a second reserve look.

## 3. Files (all inside "Owns")

| File | Content |
|---|---|
| `validation/acc01/declaration.json` | Seed blocks, coordinator-seed allocation, sampling rule, agreement rule, ownership rows, volatile keys |
| `validation/acc01/acc01_common.py` | Hashes, Wilson intervals, the agreement arithmetic, exact JSON comparison, task worktrees, step cache, the sampler |
| `validation/acc01/acc01_ownership.py`, `acc01_seeds.py`, `acc01_sample.py` | Step 1 for every task; the seed confirmation; the declared samples |
| `validation/acc01/acc01_parta.py`, `acc01_data01.py`, `acc01_dec01.py`, `acc01_mem01.py` | Part A drivers; `acc01_mem01.py` also holds the two reproductions of the unresolved items |
| `validation/acc01/acc01_partb.py`, `acc01_partc.py` | Part B and Part C drivers |
| `validation/acc01/acc01_decide.py` | The committed script that applies the agreement rule to the Part A result files |
| `validation/acc01/acc01_tables.py`, `review_template.md` | Tables of the review from the result files; the review's prose with table placeholders |
| `validation/acc01/run.py` | One command for every result file; `--list` prints the driver command behind each |
| `validation/acc01/test_acc01.py` | 25 tests of the drivers' arithmetic and bookkeeping |
| `validation/acc01/results/*.json`, `results/tables.md` | Result files (15 JSON documents), each with the SHA-256 of the driver that wrote it |
| `validation/acc01/runtimes.json` | Wall-clock seconds of each step; the one committed file a rerun does not reproduce; not a result file |
| `docs/lab/reviews/ACC-01.md` | The review: `review_template.md` rendered |
| `docs/lab/handoffs/ACC-01.md` | This file |

## 4. Seeds used and spent

Own namespace 127, `numpy.random.default_rng([127, stream, seed])`:

| Block | Range | Use | State |
|---|---|---|---|
| test | seeds 0–999 (used: stream 9, seeds 3, 4, 5) | unit tests of the sampler | used for tests only |
| tune | — | nothing is tuned; no draw | not used |
| report | seed 50 000 000, streams 1–6 | one draw per sampled task: the permutation of its committed cells | **spent** |

Coordinator integers 127 000 000–127 099 999, as `seed` of the tasks' own generators:

| Task (namespace) | Integers | Use | State |
|---|---|---|---|
| DEC-01 (104; `lab.worlds` 1) | 127 000 000–127 001 999 | evaluation (2000 / 400) and ceilings (1000 / 500) suites | **spent** |
| DEC-01 | 127 002 000–127 002 199 | identities and pilot arithmetic on 200 worlds | **spent** |
| MEM-01 (107; `lab.worlds` 1) | 127 010 000–127 010 999, 127 020 000–127 020 999, 127 030 000–127 030 199, 127 040 000–127 040 499, 127 050 000–127 050 199, 127 060 000–127 060 199 | guard, campaign, clusters, wrappers, merge, canaries | **spent** |
| MEM-01 | 127 070 000–127 070 019 | reproductions of the unresolved items | **spent** |
| DATA-01 (105) | none of the block; **stream 11**, seeds 0–1999, 1 000 000–1 001 999, markets 0–23 | `python -m lab.pit.selfcheck --stream 11 --trials 2000 --markets 24` | **spent** |
| — | 127 002 200–127 009 999, 127 011 000–127 019 999 and the other gaps, 127 070 020–127 099 999 | not drawn | free |

Driver-test block (not in the assignment; see deviations): 127 900 000–127 999 999 and DATA-01
stream 12, tiny counts, feeds no table. Used: DATA-01 stream 12 (20 trials, 2 markets); DEC-01
127 900 000–127 900 019 and 127 905 000–127 905 009; MEM-01 four seeds from each of
127 900 000, 127 910 000, 127 920 000, 127 930 000, 127 940 000, 127 950 000 and
127 970 000–127 970 001.

Same-seed reproductions (they decide nothing): the workers' own seeds of DATA-01 (streams 2, 3),
DEC-01 (104 500 000…), MEM-01 (107 000 000… tuning, 107 500 000… report), the probe-C seeds of
PLAN-01, and the sampled cells of BENCH-01, SEARCH-01, STAT-01, VAL-01, STAT-02 (121 6xx xxx,
121 8xx xxx) and CONF-01A (namespace 123, report block). No other run was made on the STAT-02
or CONF-01A ranges.

No imported task used the coordinator integers: `validation/acc01/results/seed_confirmation.json`,
all eleven tasks `confirmed`.

## 5. Commands and results

Setup (the seven wave-1 commits are not ancestors of BASE; they are fetched by SHA, read-only):

    git fetch --unshallow origin integration/p1-prep
    git fetch origin 08f8903162298c0b3373319258cc8b940c434274 06e55698b3eb51f59ff0116d4b42e1265127ef40 \
        84a1fd09d68f8346526a4ae36a74b42a8b57454a 6f632beea389a144dc9aca7ad7a6ad60da19dcea \
        2df9d4756fbb86a25b772a5013eebda8037ba38a 8573a7fa1365df22586fd0d9db8b7f72be32fbaf \
        32f394d033f57b5727e39fec4df3a16920d873b4

(In this workspace they were fetched from the published `review/*` branches; fetching by SHA
was checked to work on a scratch clone.)

| Command | Result | Seconds (first run) |
|---|---|---|
| `python -m unittest discover -s validation/acc01 -p 'test_*.py'` | 25 tests, OK, none skipped | 1 |
| `python validation/acc01/run.py --only ownership seeds samples` | three result files | 3 |
| `python validation/acc01/acc01_data01.py` | 86 + 86 tests pass; both committed files byte-identical at the task commit and at BASE; stream 11: exit 0, all six checks pass | 78 (shared cores), 52 alone |
| `python validation/acc01/acc01_dec01.py` | 36 + 36 tests pass; selfcheck passes on both trees; committed files identical at the task commit, 36 and 199 leaves differ at BASE; coordinator seeds: 47 of 47 of the task's own comparisons within its limit | 1057 (partly shared cores) |
| `python validation/acc01/acc01_mem01.py` | 28 tests pass at BASE, 24 at the task commit; probe C files reproduced at B1, the task commit and BASE; committed files identical at the task commit, 8 and 99 leaves differ at BASE; 20-world reproductions on both trees | 2006 |
| `python validation/acc01/acc01_decide.py` | DATA-01 28, DEC-01 72, MEM-01 22 z-comparisons; one beyond its limit (DEC-01) | 0.1 |
| `python validation/acc01/acc01_partb.py --task BENCH-01` | 10 of 10 units identical at BASE and at the task commit; determinism holds | 514 |
| `python validation/acc01/acc01_partb.py --task SEARCH-01` | 2 of 2 identical at the task commit, 0 of 2 at BASE; determinism holds; exit 1 (mismatch recorded) | 2523 |
| `python validation/acc01/acc01_partb.py --task STAT-01` | 5 of 5 identical at both; determinism holds | 757 |
| `python validation/acc01/acc01_partb.py --task VAL-01` | 11 of 11 identical at the task commit, 0 of 11 at BASE; determinism holds; VAL-01's tests 2 of 18 fail at BASE; exit 1 | 931 |
| `python validation/acc01/acc01_partc.py --task STAT-02` | 41 tests pass; matrix and assessment byte-identical; tables identical line for line; code hash equal; 7 of 7 sampled units identical | 1154 |
| `python validation/acc01/acc01_partc.py --task CONF-01A` | 71 tests pass; `analytic.json` byte-identical; one code hash in three files and the code; 25 of 25 sampled units identical | 430 |
| `python validation/acc01/acc01_partc.py --task GEN-01` | `--check` "artifacts match"; `--intact` "intact"; 44 tests pass | 29 |
| `python validation/acc01/run.py --all --out validation/acc01/results` (second complete run, nothing reused) | 15 steps; exit codes as in the first run (0, except SEARCH-01 and VAL-01, which exit 1 for the recorded mismatch at BASE); every result file byte-identical to the committed one | 8333 |
| `python validation/acc01/acc01_tables.py --check validation/acc01/review_template.md docs/lab/reviews/ACC-01.md` | "the review is what the template renders" | 1 |
| `python -m unittest discover -s tests` | 970 tests: 967 pass, 2 fail, 1 skipped; the baseline of COMMON.md §2 | 171 |

Every step's wall-clock time, for every run, is in `validation/acc01/runtimes.json` and in
section 11 of the review.

## 6. What was not verified

- DATA-01 (d) across operating systems: one operating system here. The handoff's Windows CI run
  was not repeated.
- DEC-01 (f): a documentary criterion; only the existence of the section was recorded.
- Part B and Part C cells outside the declared samples (the review's section 2 gives the share
  of each committed file covered); determinism beyond the first sampled unit of each task.
- Tuning files other than MEM-01's; Part C at the task commits; Windows; Docker; the demo;
  protected suites; anything on real data.
- Whether any criterion of any task is met. Out of scope by assignment.

## 7. Deviations from the protocol and from the assignment, and disclosures

1. **The M2 command was started twice.** `python validation/acc01/run.py --only data01 dec01
   decide` was launched in the background, wrongly taken for dead, and launched again. For about
   ten minutes two processes ran the same deterministic steps on the same two cores; the second
   was then killed by a tool time limit and the first ran to the end. The DATA-01 stream-11
   command was therefore executed twice by the same frozen code (one output); the DEC-01
   coordinator-seed step ran once. The run times of `data01` and of part of `dec01` in the first
   run are upper bounds.
2. **SEARCH-01 took 42 minutes**, above the 30 minutes the assignment allows per Part B task. The
   sample was sized, as declared, on the worker's own committed timing (355 s for two units);
   at BASE the same units take 478 s and 236 s with two workers, and the one-worker determinism
   run 859 s. In the second complete run the step took 48 minutes. The declared sample was run
   as declared; nothing was dropped afterwards.
3. **A second complete run of every step** was made as the assignment's verification command
   (`run.py --all`), with the step cache moved aside. It re-executed, with the unchanged frozen
   drivers, the coordinator-seed measurements and the STAT-02 / CONF-01A same-seed
   reproductions. Every result file of the second run is byte-identical to the first run's. No cell, rule or script was changed between the two runs.
4. **A driver-test block** (section 4) that the assignment does not name was used so that no
   coordinator seed is spent on testing a driver. The Part B driver was tested at 2% of the
   simulation count on the first two sampled units of each task (a prefix of those cells' own
   seeds), and two more STAT-01 units at the minimum count; these outputs were compared with
   nothing and feed no table. The Part C driver has no reduced mode; its GEN-01 step (no seeds)
   was tried once before the M4 commit.
5. **`run.py` was edited after M1** (`a9997e5`): the step list names each result file and ends
   with the tables step. It writes no result file itself.
6. **A wording error in a frozen driver.** The free-text field `world` of
   `results/mem01_unresolved.json` says "twelve further rules"; there are thirteen (the per-world
   field `extra_specs` is right). The driver was not edited after its run; the review states the
   correct number.
7. **One sentence of the review rests on a comparison that is not stored in a result file:** the
   list of which leaves of `claim_ceilings.json` differ at BASE (section 6.2). The result file
   holds the count, the largest difference and the first twelve paths.
8. **Run times of the first run of the Part B and Part C steps reflect about one core.** In that
   run a unit took as long with two workers as with one; in the second run about half (review,
   section 11). Outputs are identical.
9. In this sandbox background processes advance only while a tool call is active; long runs were
   driven by repeated waits. Each driver step is cached under `data/ACC-01/work/steps/` and an
   interrupted command resumes after the last finished step. No step was interrupted other than
   the duplicate of item 1.

## 8. Assumptions and questions for the coordinator

1. **Agreement rule.** "|z| ≤ 3 after a Bonferroni correction over the comparisons of that task"
   is read as keeping the two-sided level of one |z| ≤ 3 (0.0027) for the whole task:
   |z| ≤ Φ⁻¹(1 − 0.0027/(2m)), i.e. 3.90, 4.12 and 3.84 for m = 28, 72 and 22. The other reading
   (3 applied to every comparison) is shown beside every z. Under either reading the same single
   comparison is beyond the threshold; `d1/regime_k7/reject_skill` (z 2.64) and no other is
   between 2.5 and 3. *Question: which reading is intended?*
2. **DEC-01 (c), rules that read the price.** The status `disagrees` compares a number measured
   on the B1 core with a number measured on the integrated core. On the same core the worker's
   seeds and the coordinator seeds do not disagree. *Question: should DEC-01's committed tables
   be regenerated on the integrated core before they are compared again? That is not this
   task's file to change.*
3. **DATA-01 on stream 11**, as the assignment's own example command prescribes, rather than on
   integers of the coordinator block (its selfcheck has no seed offset).
4. **Comparisons counted.** For DATA-01 each rate is compared with both worker files (streams 2
   and 3), which doubles m; DEC-01's 72 comprise the task's 47 closed-form comparisons, the two
   means of the price-reading cell, the eleven rejection rates and the twelve numbers of the
   three state rules on the null regime world.
5. **Ownership rows for the post-I1 deliverables** were transcribed from the handoffs
   (`declaration.json`, `ownership.tasks`).
6. **Part B budget** read as covering all four runs of a task.

## 9. Unresolved items and requests

- Requests to other tasks or to the coordinator about files this task does not own (no fix was
  attempted; reproductions are in section 10 of the review):
  - MEM-01: `Engine.run` does not enforce a campaign's trial budget; a closed family is not
    locked. `python validation/acc01/acc01_mem01.py` writes `results/mem01_unresolved.json`.
  - VAL-01: `python -m unittest discover -s validation/val01 -p "test_*.py"` fails 2 of 18 at
    BASE (`test_lab_and_independent_statistics_agree_on_fixed_inputs`,
    `test_one_world_of_a_cell_is_deterministic`) and passes at `32f394d`. These tests are outside
    the suite whose baseline COMMON.md quotes.
  - DEC-01, MEM-01, SEARCH-01, VAL-01: the committed result files are those of the task commits,
    not of BASE.
  - STAT-01: the code hash in `docs/lab/results/stat01/report.json` is that of neither the task
    commit nor BASE (the handoff says the report predates the core patch).
- Nothing of this task's own is left open except the two questions of section 8.

## 10. `git diff --name-only BASE..HEAD`

    docs/lab/handoffs/ACC-01.md
    docs/lab/reviews/ACC-01.md
    validation/acc01/acc01_common.py
    validation/acc01/acc01_data01.py
    validation/acc01/acc01_dec01.py
    validation/acc01/acc01_decide.py
    validation/acc01/acc01_mem01.py
    validation/acc01/acc01_ownership.py
    validation/acc01/acc01_parta.py
    validation/acc01/acc01_partb.py
    validation/acc01/acc01_partc.py
    validation/acc01/acc01_sample.py
    validation/acc01/acc01_seeds.py
    validation/acc01/acc01_tables.py
    validation/acc01/declaration.json
    validation/acc01/results/agreement.json
    validation/acc01/results/bench01.json
    validation/acc01/results/conf01a.json
    validation/acc01/results/data01.json
    validation/acc01/results/dec01.json
    validation/acc01/results/gen01.json
    validation/acc01/results/mem01.json
    validation/acc01/results/mem01_unresolved.json
    validation/acc01/results/ownership.json
    validation/acc01/results/samples.json
    validation/acc01/results/search01.json
    validation/acc01/results/seed_confirmation.json
    validation/acc01/results/stat01.json
    validation/acc01/results/stat02.json
    validation/acc01/results/tables.md
    validation/acc01/results/val01.json
    validation/acc01/review_template.md
    validation/acc01/run.py
    validation/acc01/runtimes.json
    validation/acc01/test_acc01.py

All paths are under `validation/acc01/`, or are `docs/lab/reviews/ACC-01.md` or this file.

## 11. Full test suite against the baseline

`python -m unittest discover -s tests` at the final code: **Ran 970 tests in 169 s: 967 pass, 2 fail, 1 skipped.**
This is the baseline of COMMON.md §2 (970 tests, 967 pass, 2 fail, 1 skipped), test for test:

- FAIL `test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided`
- FAIL `test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`
- skipped `test_lab_adaptive.GuidanceTest.test_committed_results_were_produced_by_this_code`
  (name confirmed with `python -m unittest -v tests.test_lab_adaptive`)

No other failure, error or skip. The suite does not include `validation/`; the ACC-01 tests are
run by the first command of section 5.

## 12. Next step

The coordinator reads `docs/lab/reviews/ACC-01.md` (section 1 first), answers the two questions
of section 8, and decides. If DEC-01's or MEM-01's committed tables are regenerated on the
integrated core, `python validation/acc01/acc01_dec01.py` / `acc01_mem01.py` followed by
`acc01_decide.py` re-measures against the new files; that would be a new protocol on fresh
coordinator seeds (127 002 200 and above are free), not a rerun of this one.
