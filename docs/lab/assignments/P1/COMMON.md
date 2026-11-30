# P1 batch — rules common to every assignment

Read this file completely, then your task file in this directory. Together they are your whole
assignment. They are coordinator-owned: do not edit anything under `docs/lab/assignments/`.

P1 is the parallel batch that follows the post-I1 review of STAT-02, GEN-01B and CONF-01A.
It does not replace PLAN-01 (`docs/lab/MASTER_DEVELOPMENT_PLAN.md`); it works towards gate G1 of
that plan and prepares wave 2. No acceptance criterion of the plan is changed by this batch.

## 1. Where you work

- Official repository: `kh827y/btc-lab` (public). You work in it directly, on your own branch.
- **BASE** is the exact commit SHA given in your launch message. It is the commit of branch
  `integration/p1-prep` that contains this file. After checkout run `git rev-parse HEAD` and
  compare. If BASE is missing or differs, stop and report; do not pick another commit.
- Create exactly one branch, `dev/<task-id-lowercase>` (for example `dev/stat-03`), from BASE.
  Push only to that branch and always with an explicit refspec
  (`git push origin HEAD:dev/<task-id-lowercase>`). Never push to `main`, `integration/*`,
  `review/*` or another task's branch. No force push, no history rewrite, no branch deletion,
  no `git clean`.
- After your first milestone open **one draft pull request from your branch into
  `integration/p1-prep`** (never into `main`), titled `<TASK-ID>: <short description>`. Keep it
  a draft. Never merge it, never enable auto-merge, never mark it ready for review, never
  approve or merge another pull request. The coordinator reviews and integrates.
- The lab CI workflow runs only for pull requests into `main`, so no check will run on your pull
  request. Do not edit, add or dispatch workflows. Verification is local: report the exact
  commands and their results.
- Do not read or build on another P1 task's `dev/*` branch. What you may read of earlier tasks
  is listed in your task file. Interface questions go to the coordinator through your handoff
  file and a comment on your pull request; continue with whatever the question does not block.

## 2. What BASE is, and what it is not

BASE = I1 candidate (`integration/i1` at `379fa5f`) + STAT-02 (`1b0b514`) + GEN-01A/GEN-01B
(`aa418b9`) + CONF-01A (`47df02f`) + reviewed `main` (`4f3bbb8`) + these assignment files.

- **Nothing in BASE is accepted.** Gate G1 is not met. The I1 statistical core, the STAT-02
  candidate, the GEN-01B checkpoint and the CONF-01A tables are candidates or preparatory
  deliverables. A file being present is not evidence that its method is valid.
- Baseline of `python -m unittest discover -s tests` (lab dependencies installed), measured by
  the coordinator on Linux at `9d13746`, the parent of BASE (BASE adds only this directory):
  **970 tests, 967 pass, 2 fail, 1 skipped**, about four minutes on two cores. The failures are
  `test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided`
  and
  `test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`.
  The skip is `test_lab_adaptive.GuidanceTest.test_committed_results_were_produced_by_this_code`
  (the SEARCH-01 report predates the present compute path).
- Those three tests record open scientific blockers (lost discovery power of the I1 candidate
  and a stale report) and belong to the coordinator. Do not fix, skip, weaken, rename or edit
  them, and do not count them against your own work. Any other failure, error or skip in your
  final run is yours to explain.
- Environment: Python 3.12, `pip install -r requirements-lab.txt` (numpy 2.5.5, pandas 3.1.1,
  scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0). No new dependency, no version change.

## 3. Hard boundaries

These restate `AGENTS.md` and PLAN-01 §6.4. If your task file seems to conflict with them, the
narrower reading wins; stop before exceeding it.

1. English only. Single agent. No subagents, no swarm, no external or paid model call, no paid
   API.
2. **Synthetic data only.** Do not read, load, summarise or plot real market data, the
   journals, registry outcomes or anything under `data/`. No network access for data. Policy v6
   stays active; proposed v7 stays inactive. A green synthetic result is not market evidence,
   and nothing you write may claim a relationship in the Bitcoin market.
3. No general audit of the project. Read the files your task file lists, and beyond them only
   what a concrete question requires.
4. **You write only the paths your task file lists under "Owns".** Where a task file names
   specific functions of a file listed below as owned, exactly those functions are yours and
   nothing else in that file. Everything else is read-only for you, in particular:
   - the shared core: `lab/engine.py`, `lab/evaluate.py`, `lab/inference.py`, `lab/spec.py`,
     `lab/features.py`, `lab/access.py`, `lab/canonical.py`, `lab/comparators.py`,
     `lab/ledger*.py`, `lab/memory.py`, `lab/campaign.py`, `lab/search.py`, `lab/adaptive.py`,
     `lab/worlds.py`, `lab/benchmark.py`, `lab/policy.py`, `lab/policy_v7_proposed.json`;
   - every other task's modules, tests, results, reviews and handoffs, including the frozen
     candidates `lab/stat02*.py`, `lab/conf01a*.py` and all committed result files;
   - coordinator files: `ROADMAP.md`, `AGENTS.md`, `ARCHITECTURE.md`, `README.md`, `DATA.md`,
     `LOCAL_RUNNER.md`, `RESEARCH_POLICY*.md`, `RESEARCH_REGISTRY.json`, `docs/lab/HANDOFF.md`,
     `docs/lab/WORKSTREAMS.md`, `docs/lab/PROGRESS.md`, `docs/lab/MASTER_DEVELOPMENT_PLAN.md`,
     `docs/lab/BENCHMARK.md`, `docs/lab/assignments/`, requirements files, `.github/`;
   - the dashboard, collectors, runner, monitoring and research scripts in the repository root.
5. Additive only: do not remove or rename a function, record kind, contract field, file or
   committed result. Earlier reports, protocols and result files are evidence; they stay
   byte-identical.
6. No private copies. If you need something another task owns, import it. If you need it
   changed, write the request in your handoff; do not reimplement or patch it.
7. Temporary output goes to an ignored local directory (`data/<task-id>/work/`). Commit only
   the result files that feed your tables, each with the hash of the code that produced it.
   No secrets, tokens, private URLs or large binary files in any commit.
8. If you find a defect in a file you do not own, record a minimal reproduction in your handoff
   and continue. Do not fix it.

## 4. Statistical discipline

1. **Random streams.** `numpy.random.default_rng([NAMESPACE, stream, seed])` with the namespace
   of §6. Declare your seed blocks (test, tune, report) in a committed declaration file before
   the first draw from the tune or report block. Blocks are disjoint. Never draw from a block
   that §6 or an earlier handoff marks spent or reserved, except for a bit-for-bit reproduction
   that your task file asks for; a reproduction decides nothing.
2. **Freeze before reporting.** Commit the code and a protocol (methods, constants, cells,
   simulation counts, and the decision rule of every criterion, including how incomplete,
   dropped and misclassified simulations are treated) before the first reporting seed is
   evaluated. Quote that commit in the report. After it: no retuning, no re-run of a cell, no
   change of the decision rule or of the script that applies it. Anything corrected with
   reporting results in view is "post hoc, not binding" and needs a new protocol and fresh
   seeds to count.
3. Every rate carries its count, its number of simulations and a two-sided 95% Wilson interval.
   Every criterion is decided by a committed script from numbers in a committed result file.
   Prose never overrides the file.
4. **Criteria are fixed.** The acceptance criteria quoted in your task file come from PLAN-01
   and earlier assignments. Do not relax, reinterpret, replace or silently narrow one. If a
   criterion is not met, report "not met" with the numbers. A smaller validated domain with
   everything outside it explicitly refused is an acceptable result. A criterion that passes
   because it was changed is a failed assignment.
5. Keep every rejected or failed approach with its output. Negative results are deliverables.
6. Your reporting run is not acceptance. The coordinator re-measures on seeds no worker has
   seen (namespace 130). Do not ask for those seeds and do not guess them.
7. Compute: assume two cores. State the runtime of every long command. Long runs must write
   partial results and resume, and must survive a tool time limit (run them in the background
   and poll). A run that was interrupted and restarted is disclosed in the handoff.

## 5. Shared interfaces for P1

These are frozen for the batch so that parallel work composes. Propose changes in your handoff;
do not deviate.

**ICD-H, method adapter** (implemented by STAT-03 in `lab/stat03_engine.py` and by STAT-05 in
`lab/stat05_engine.py`; called by VAL-01B and by the coordinator). Same call shapes as the
frozen `lab/stat02_engine.py`:

    METHOD_ID: str                      # changes with any change of code path or constant
    def classify(n, series, raw=None) -> dict          # {"class": one of lab.stat02.CLASSES, ...}; inputs only, never a later return
    def single_test(n, ds, series, matrix=None) -> dict
        # at least: "class", "method", "t", "p_two", "p_upper", "p_lower", "eligible",
        #           "coords" {"horizon", "bars", "tau"} (raw, not rounded), "reasons"
    def family_evaluation(specs, series, ds, reps, seed, sides=None) -> (rows, summary)

A method reports runtime *eligibility* only. It never reads an admissibility matrix and never
declares a trial admitted: validated admission is STAT-04's lookup, applied by the caller.
Results are deterministic in the spec, the data and the seed.

**ICD-G, measurement file** (written by STAT-03, STAT-05 and VAL-01B runners; read by STAT-04's
matrix builder). One JSON document:

    {"schema": "btc-lab/measurement/1", "method": METHOD_ID, "code_sha256": str,
     "protocol_commit": str, "namespace": int, "seed_block": [first, last], "nominal": 0.05,
     "single": [ {"world": str, "true_null": bool, "rule": str,
                  "class_true": str | null,        # from the world's truth, where it is known
                  "class_assigned": str,           # by the classifier under test
                  "horizon": int, "bars": int, "tau": float | null,   # raw trial coordinates
                  "seen": int,                     # simulations attempted
                  "eligible": int,                 # simulations in which the statistic was computed
                  "dropped": {reason: count},      # every simulation that is seen and not eligible
                  "upper": int, "lower": int, "two_sided": int,       # rejections at the nominal level
                  "sum_t": float, "sum_t2": float} ... ],
     "family": [ {"world": str, "true_null": bool, "family": str, "size": int,
                  "horizon": int, "bars": int, "seen": int, "eligible": int,
                  "any_false_05": int, "any_false_10": int,           # searches with a false promotion
                  "any_true_05": int, "any_true_10": int,             # searches that promote a true member
                  "admitted_members": int,         # summed over eligible searches
                  "class_mix": {class: members}} ... ]}

One record per (world, rule, horizon, bars, assigned class): simulations in which the classifier
assigned another class go to a record of their own and are never dropped. `seen` equals
`eligible` plus the sum of `dropped`.

## 6. Namespaces and seed blocks

| Namespace | Owner | State |
|---|---|---|
| 1 | `lab.worlds` | frozen |
| 101–107 | wave 1 (STAT-01, VAL-01, BENCH-01, DEC-01, DATA-01, SEARCH-01, MEM-01) | used; see each handoff |
| 108–120 | reserved by PLAN-01 for waves 2 and 3 | do not use |
| 121 | STAT-02 | every range in `docs/lab/handoffs/STAT-02.md` is spent |
| 122 | GEN-01A, GEN-01B, GEN-01C | stream 6 (`audit`) reserved for GEN-01C property tests |
| 123 | CONF-01A | blocks of `docs/lab/handoffs/CONF-01A.md` §3 are spent |
| 124 | STAT-03 | new |
| 125 | STAT-04 | new |
| 126 | VAL-01B | new |
| 127 | ACC-01 | new; coordinator seed block in the task file |
| 128 | RISK-01A | new |
| 129 | STAT-05 | new |
| 130 | coordinator acceptance runs | reserved; no worker draws from it |

Inside your namespace: seeds 0–999 999 tests and development, 1 000 000–49 999 999 tuning,
50 000 000 and above reporting. Record the exact ranges you used and mark them spent.

## 7. Checkpoints, handoff and final report

- Commit and push after every milestone of your task file. A milestone commit message starts
  with `<TASK-ID> M<n>:`.
- Keep `docs/lab/handoffs/<TASK-ID>.md` current. It contains: a milestone table with commits;
  every acceptance criterion with its numbers and "met" or "not met"; files; seed ranges used
  and spent; exact commands with results and runtimes; what was not verified; deviations from
  the protocol and from this assignment; assumptions; unresolved items; requests to the
  coordinator or to other tasks; and the next step in one paragraph.
- If your session or quota is ending: stop feature work, bring the handoff up to date, commit
  and push. A partial result with an honest handoff is acceptable. A result marked complete
  that is not is a failure.
- Before the final commit run `python -m unittest discover -s tests` and state the result
  against the baseline of §2, and paste the output of `git diff --name-only BASE..HEAD` into the
  handoff. It must list only paths you own.
- Final report (pull request description and your last message): task, branch, BASE SHA, final
  SHA, milestone SHAs, what was verified and how, what was not verified, disagreements with
  PLAN-01 or with this assignment, and open questions for the coordinator and the owner.

## 8. When to stop and report instead of proceeding

- You would have to edit a path you do not own, or use real data, to continue.
- A criterion looks unreachable: document the evidence and the limit; do not redefine it.
- BASE, the baseline or a listed input does not match what this file says.
- Anything that needs an owner decision. Record the question and both readings; do not choose
  on the owner's behalf.
