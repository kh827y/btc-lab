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

{{samples}}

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

{{seeds}}

## 4. Ownership

`git diff --name-only <base>..<task commit>` against the task's row of PLAN-01 §6.2 (wave 1,
plus the task's own handoff file) or against the files the handoff says it owns (post-I1
deliverables). Core-file hunks are attributed to the enclosing function. Source:
`results/ownership.json`; command: `python validation/acc01/acc01_ownership.py`.

{{ownership}}

Core files, and whether the core patch is a separate final commit:

{{ownership_core}}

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

{{integration}}

## 5. DATA-01 (Part A)

### 5.1 Handoff verification

{{data01_verification}}

### 5.2 Committed result files, regenerated with the worker's seeds

{{data01_reproduction}}

Both regenerations are byte-identical to the committed files at the task commit and at BASE
(`results/data01.json`, `reproduction.*.byte_identical`), and a third run at BASE under another
hash seed and time zone is byte-identical as well.

### 5.3 Criteria

Fresh draws: `python -m lab.pit.selfcheck --stream 11 --trials 2000 --markets 24` at BASE, the
size of the worker's own confirmation run on stream 3 and four times its reporting run on
stream 2. Each rate is compared with both worker files.

{{data01_status}}

Criterion (d) asks for identical snapshot hashes across operating systems. This workspace has
one (Linux x86-64), so (d) is **not verifiable here**; what can be said is that the three
recorded hashes are reproduced on it at the task commit, at BASE and in the stream-11 run. The
handoff reports a Windows run through CI; it was not repeated.

### 5.4 Integrated behaviour

No DATA-01 file differs between the task commit and BASE, and every number is identical at
BASE.

### 5.5 Numbers

{{data01_numbers}}

## 6. DEC-01 (Part A)

### 6.1 Handoff verification

{{dec01_verification}}

The selfcheck check that compares the log-form skill with the engine has another name at BASE
(`a_skill_equals_engine_sample_covariance`) than at the task commit
(`a_skill_equals_engine_timing_cov`): the integrated `lab/decision.py` compares with the
engine's sample covariance, not with its corrected timing statistic. Every table row that
`python -m lab.decision --tables` renders from the two committed files is found verbatim in
`docs/lab/DECISION_EVALUATION.md`.

### 6.2 Committed result files, regenerated with the worker's seeds

{{dec01_reproduction}}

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

{{dec01_status}}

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

{{dec01_numbers}}

## 7. MEM-01 (Part A)

### 7.1 Handoff verification

{{mem01_verification}}

Probe C is `docs/lab/plan01/probes.py C --scale 1.5`, the handoff's before/after command. The
committed "before" file is reproduced exactly at B1 and the committed "after" file exactly at
the task commit and at BASE.

### 7.2 Committed result files, regenerated with the worker's seeds

{{mem01_reproduction}}

At the task commit both files are reproduced exactly. At BASE they are not: the integrated
`tests/test_lab_memory_acceptance.py` writes another format name, adds keys that the committed
file does not have, hashes a longer list of code files, and its rates that pass through the
engine's test move. The numbers of the acceptance criteria on the worker's seeds at BASE are in
the column "Worker's seeds, BASE" of section 7.5.

### 7.3 Criteria

Coordinator seeds: the task's own `report(scale=1.0)` at BASE with its report base set to
127 010 000, so each measurement has the worker's number of worlds.

{{mem01_status}}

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

{{mem01_unresolved}}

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

{{mem01_numbers}}

## 8. Part B: BENCH-01, SEARCH-01, STAT-01, VAL-01 (limited)

For each task: the declared sample of committed cells, run with the same seeds at BASE and at
the task commit with two workers and compared leaf by leaf with the committed file (wall-clock
fields excluded); then, for the first sampled unit, a second run at BASE with two workers and a
run with one worker. No statement about any rate is made here: these rates depend on the
inference core.

### 8.1 BENCH-01

{{partb_bench01}}

The one failing test at BASE is
`test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`,
one of the two failures of the BASE baseline that the assignment sets aside.

### 8.2 SEARCH-01

{{partb_search01}}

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

{{partb_stat01}}

The code hash in the committed file is that of neither tree. The handoff states that the
report was produced by the code of an earlier commit, before the core patch, and
`lab/engine.py` is one of the files `lab.sizemap.code_sha256()` hashes. The sampled cells are
nevertheless identical on both trees. Five units cost more than the budget on their own and
could not be drawn.

### 8.4 VAL-01

{{partb_val01}}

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

{{partc_stat02}}

### 9.2 CONF-01A

{{partc_conf01a}}

### 9.3 GEN-01A and GEN-01B

{{partc_gen01}}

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

{{runtimes}}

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
