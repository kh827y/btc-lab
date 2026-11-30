# ACC-01 — Independent reproduction and coordinator-seed acceptance measurements

Read `COMMON.md` in this directory first. Priority P1. PLAN-01 §8.3 requires the coordinator to
reproduce and challenge every incoming branch before integration, and gate G1 requires that
"MEM-01's family guard is merged; DEC-01's identities and DATA-01's property tests pass". The
seven wave-1 imports and the three post-I1 deliverables were reviewed by reading only: no
result has been reproduced independently. This task does that measurement work. It decides
nothing; the coordinator decides from your tables.

## Role

You are an auditor of numbers, not a reviewer of design and not a developer. You run what the
workers ran, you re-measure their key rates on seeds they did not use, and you report agreement
or disagreement with intervals. You do not fix, tune, extend or judge the methods.

## Inputs (exact commits, all ancestors of BASE or published review branches)

| Task | Commit | Worker handoff |
|---|---|---|
| B1 (common base of wave 1) | `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` | — |
| DATA-01 | `08f8903162298c0b3373319258cc8b940c434274` | `docs/lab/handoffs/DATA-01.md` |
| DEC-01 | `06e55698b3eb51f59ff0116d4b42e1265127ef40` | `docs/lab/handoffs/DEC-01.md` |
| MEM-01 | `84a1fd09d68f8346526a4ae36a74b42a8b57454a` | `docs/lab/handoffs/MEM-01.md` |
| BENCH-01 | `6f632beea389a144dc9aca7ad7a6ad60da19dcea` | `docs/lab/handoffs/BENCH-01.md` |
| SEARCH-01 | `2df9d4756fbb86a25b772a5013eebda8037ba38a` | `docs/lab/handoffs/SEARCH-01.md` |
| STAT-01 | `8573a7fa1365df22586fd0d9db8b7f72be32fbaf` | `docs/lab/handoffs/STAT-01.md` |
| VAL-01 | `32f394d033f57b5727e39fec4df3a16920d873b4` | `docs/lab/handoffs/VAL-01.md` |
| I1 candidate | `379fa5fc885a44376210653d131e35257559f5d2` | `docs/lab/WORKSTREAMS.md` |
| STAT-02 | `1b0b5143081f50c00b8206a1937f421fc8f45407` | `docs/lab/handoffs/STAT-02.md` |
| GEN-01A / GEN-01B | `c890ca3c879159d7df468ad11ed149b65fc8fd5c` / `aa418b9ed2d68701322aae133420e12ae204cd8e` | `docs/lab/handoffs/GEN-01A.md`, `GEN-01B.md` |
| CONF-01A | `47df02f910e20510b329ee6210a54572f3c33dec` | `docs/lab/handoffs/CONF-01A.md` |

Read PLAN-01 §6.2 (ownership), §8.3 (procedure), §8.5 (G1) and, for each task, its assignment
in §7 (acceptance only) and its handoff. Read source only as far as needed to run and to write
a driver.

## Coordinator seeds

Fresh seed integers `127 000 000 – 127 099 999`, passed as the `seed` argument of each task's
own generators (the stream is then `[that task's namespace, stream, seed]`). Before use,
confirm from each handoff that the task did not use these integers and record the
confirmation. Where a task's command takes a stream or a seed offset, use it (DATA-01:
`python -m lab.pit.selfcheck --stream 11 --trials 2000 --markets 24`). Where a suite hard-codes
its seeds, write a small driver under `validation/acc01/` that calls the task's public
functions with the coordinator seeds. Never edit a task's file to change its seeds. Your own
random choices (for example which committed cells to sample) use namespace 127.

## Work

**Part A, the three G1 tasks, on the integrated candidate (BASE), in full.**

For each of DATA-01, DEC-01 and MEM-01:

1. *Ownership.* `git diff --name-only a818d4b..<task commit>` against the task's row of PLAN-01
   §6.2. List every path outside it, and every core-file hunk outside the functions the task
   was allowed to patch.
2. *Reproduce.* Run the verification commands of the handoff at BASE. Regenerate the committed
   result files, or a declared random sample of their cells when a full run exceeds two hours,
   with the same seeds. They must match exactly; report every difference with its size.
3. *Challenge.* For every acceptance criterion locate the number in the committed result file
   (ignore the prose), then re-measure it on the coordinator seeds with at least the worker's
   number of simulations. State agreement within Monte Carlo error: give both estimates, both
   intervals and a z-score, and use |z| ≤ 3 after a Bonferroni correction over the comparisons
   of that task as the declared rule.
4. *Integrated behaviour.* The workers measured on B1 plus their own files. BASE contains the
   STAT-01 and MEM-01 core patches. Say for each criterion whether its number changed on the
   integrated candidate, and by how much.

Criteria, quoted from PLAN-01 (do not alter):

- DATA-01: (a) for random cut times, a snapshot built from data truncated at the cut equals
  the full snapshot up to the cut; (b) on a fixture with revisions, a naive latest-value panel
  and the as-of panel differ and only the as-of panel passes (a); (c) a restricted source
  cannot enter an exploration snapshot; (d) snapshot hashes are identical across operating
  systems; (e) gaps and late starts remain NaN; (f) the measurement report contains no
  forward-looking quantity. You have one operating system: report (d) as "not verified here"
  and reproduce the recorded hashes on yours.
- DEC-01: (a) the identities hold exactly in tests; (b) the v1 pilot arithmetic is reproduced
  exactly on synthetic prices; (c) on null worlds skill is zero and value against "buy at
  once" equals minus the drift cost, within Monte Carlo error; (d) on planted worlds the
  planted value is recovered; (e) every parameter grid is labelled illustrative; (f) the
  document states plainly which questions cannot be tested and why. The worker reports (c) as
  met only for rules that do not read the price. Measure both kinds and report them apart.
- MEM-01: (a) probe C promotes no more often than the honest full family; (b) adding a vacuous
  condition or control to a spec does not create a new cluster or a new reserve budget;
  (c) merge is deterministic, independent of shard order, idempotent, and reports conflicting
  results for one trial key; (d) a reserve budget cannot be spent twice through shards; (e) on
  synthetic spec sets with known duplicates, cluster precision and recall are reported; (f) a
  canary value planted in reserve-zone records never appears in a context pack. The handoff
  lists unresolved items (campaign budgets not checked inside `Engine.run`, a closed family is
  not locked). Write a minimal reproduction for each and report whether it reaches a promotion
  or a second reserve look; do not fix it.

**Part B, the other imports, limited.** For BENCH-01, SEARCH-01, STAT-01 and VAL-01: step 1
(ownership) in full; step 2 on a declared random sample of committed cells sized for at most
30 minutes of compute per task; determinism (two runs, and one worker against two workers,
give identical output). No acceptance statement: their rates depend on the inference core,
which is not accepted.

**Part C, the post-I1 deliverables, limited.** Step 1 against the files each handoff says it
owns. Then:

- STAT-02: `python -m unittest tests.test_lab_stat02`; `python -m lab.stat02_matrix
  docs/lab/results/stat02/report.json` rebuilds `admissibility.json` and `assessment.json`
  exactly; `python docs/lab/results/stat02/summarise.py ...` reproduces `report_tables.md`;
  `lab.stat02_run.code_sha256()` equals the hash in `report.json`; a declared random sample of
  reporting cells (at most 45 minutes) regenerated with the same seeds matches bit for bit.
  The reporting suite was never repeated by its author, so this is the first reproduction.
  Those seeds are spent: your sample confirms or refutes reproducibility and nothing else.
- CONF-01A: the three test files; `python -m lab.conf01a_tables --analytic` regenerates
  `analytic.json` exactly; a declared sample of `report.json` cells regenerated with the same
  seeds; the code hash agrees across `declaration.json`, `tuning.json` and `report.json`.
- GEN-01A/B: `python -m lab.gen01a --check docs/lab/results/gen01b`, `--intact
  docs/lab/results/gen01a`, `python -m unittest tests.test_lab_gen01a`.

## Owns

`validation/acc01/` (drivers, declarations, result files, tests of the drivers),
`docs/lab/reviews/ACC-01.md`, `docs/lab/handoffs/ACC-01.md`. Namespace 127.

## Deliverables

`docs/lab/reviews/ACC-01.md` with, per task: the ownership finding; a table "criterion |
worker's number (file, key) | reproduced with the worker's seeds | coordinator seeds | agree";
every mismatch with a one-command reproduction; runtimes; what was not run and why. All numbers
come from `validation/acc01/results/*.json`, each with the hash of the driver that wrote it.

## Acceptance

(a) Every criterion of DATA-01, DEC-01 and MEM-01 has a row with all four entries, or an
    explicit "not verifiable here" with the reason.
(b) The sampling rules and the agreement rule were committed before the runs they govern.
(c) Every command in the review can be rerun from the repository root and gives the committed
    result file.
(d) No statement of the form "accepted", "valid" or "G1 met" appears; statuses are "agrees",
    "disagrees", "not reproduced", "not verifiable here".
(e) Nothing outside "Owns" differs from BASE.

## Milestones

- **M1** Declarations (samples, agreement rule, seed confirmation) and ownership findings for
  all tasks.
- **M2** DATA-01 and DEC-01, Part A.
- **M3** MEM-01, Part A, with the reproductions of its unresolved items.
- **M4** Part B and Part C.
- **M5** Review document and handoff.

## Verification

    python -m unittest discover -s validation/acc01 -p 'test_*.py'
    python validation/acc01/run.py --all --out validation/acc01/results
    python -m unittest discover -s tests

## Out of scope

Design critique, fixes, new methods, a general audit, real data, any acceptance decision, and
any run on the STAT-02 or CONF-01A seed ranges other than the exact reproductions named above.
