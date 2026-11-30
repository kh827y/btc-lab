# Development workstreams (pre-activation)

This is a coordination record, not a scientific registration or authorization to inspect market outcomes. The source of scientific requirements remains RESEARCH_POLICY.md and docs/lab/HANDOFF.md; proposed v7 is inactive.

## Handoff protocol

- Every task has a stable ID independent of the Hoplite account or workspace alias. A continuation keeps the task ID, receives a new workspace alias if needed, and starts from an explicitly identified commit.
- Coordinator assigns one scope, starting SHA, allowed paths, required inputs, dependencies, verification commands, output branch and completion criteria. No agent edits another agent's branch or silently changes the protected core.
- Separate independent investigations from implementation: an independent reviewer initially receives only the common baseline and question; a dependent implementer can receive a specifically reviewed shared branch at an exact SHA.
- One task = one development branch. Before context/quota exhaustion, commit partial work with an honest handoff (completed, remaining, assumptions, test results, exact commands). Do not mark a task done merely because a session ended. Never transfer protected data, secrets, local credentials, or owner benchmark seeds.
- Coordinator collects and reviews exact SHAs, resolves interfaces in an integration branch, runs checks, then merges approved code. Only reviewed main is the common starting point for a new batch. Avoid simultaneous edits to the same module unless intentionally comparing alternative designs.
- For a strong-model plan, ask Fable to establish the scientific dependency graph, ownership boundaries, experiment matrix, acceptance criteria and staged parallelism. This record intentionally does not preempt that scientific planning.
- The owner operates account/workspace registration and credential prompts. All usage must respect service terms. No automatic account creation or bypass of usage restrictions.

## Status record

| ID | Task | Status / gate |
|---|---|---|
| PREP-01 | Integrate scientific foundation as inactive synthetic prototype | Merged and full Linux CI passed (PR #3, 344 tests); no real outcome access |
| PREP-02 | Multi-private-repository transport | Merged (PR #4); 13 transport tests passed on each of Linux and Windows; real account smoke pending |
| PREP-03 | Portable test and demo checks | Linux CI verified; Windows CI expanded in readiness PR; owner-machine smoke and protected benchmark remain pending |
| PLAN-01 | Scientific decomposition and prioritization | Strong-model assignment in PLAN_01.md; starts from the final reviewed preparation baseline |
| C1–C9 | Routine follow-ups | Described individually in HANDOFF.md; schedule against PLAN-01, owner decisions and prerequisites |
| S1–S8 | Strong-model follow-ups | Described individually in HANDOFF.md; not yet assigned |
| D1–D6 | Owner policy and evidence decisions | Pending; no real-outcome studies or policy v7 activation |

Use a record for each scheduled task:

```yaml
id: S4
status: queued # queued / assigned / checkpoint / review / integrated / blocked
depends_on: []
baseline_sha: null
input_shas: []
allowed_paths: []
acceptance: []
output_branch: null
checkpoint_sha: null
review: null
remaining: []
```

No actual private URLs or credentials in this public file. The workspace mapping is local in data/hoplite_review/targets.json. The eventual parallel execution plan should replace provisional scheduling, not erase prior checkpoints or scientific limitations.

## Ledger preparation

Read-only commands: `python -m lab ledger summary <ledger.jsonl>` and `python -m lab ledger head <ledger.jsonl>`. Close the writer first. They do not reveal trial outcomes or reserve verdicts, modify the ledger, or perform external anchoring. Family membership counts can include reused trials; actual recorded completed resources are counted once. Cross-worker merging remains open (C3) pending the scientific/accounting design; do not concatenate hash chains or duplicate reserve budgets.


## I1 integration checkpoint — candidate, not accepted (2026-11-29 UTC)

All seven owner-reviewed imports verified identical to their declared final heads, common base B1 `a818d4bf8a99e5ffc3c3da8649e2413171f32c94`. Their final tree changes and handoffs were checked; independent full code-history review and reproduction remain pending. Original review refs and report bytes retained. No worker report is treated as scientific acceptance of the integrated core.

| Task | Exact input SHA | Status / remaining |
|---|---|---|
| DATA-01 | `08f8903162298c0b3373319258cc8b940c434274` | Staged new files; independent property checks and real adapter readiness pending |
| BENCH-01 | `6f632beea389a144dc9aca7ad7a6ad60da19dcea` | Staged; benchmark/tournament must be rerun on candidate; protected suite not run |
| DEC-01 | `06e55698b3eb51f59ff0116d4b42e1265127ef40` | Staged; identities and claim ceilings need integrated checks |
| SEARCH-01 | `2df9d4756fbb86a25b772a5013eebda8037ba38a` | Staged; prior report stale after statistical patch, resampling/admission compatibility pending |
| STAT-01 | `8573a7fa1365df22586fd0d9db8b7f72be32fbaf` | Staged and M4 applied on candidate; 7 failed/290 incomplete map cells, 4/14 failed Probe B families, power loss, admission enforcement missing; G1 blocked |
| MEM-01 | `84a1fd09d68f8346526a4ae36a74b42a8b57454a` | Staged and core patch applied after STAT; cross-core guards, probe C and calibration pending |
| VAL-01 | `32f394d033f57b5727e39fec4df3a16920d873b4` | Staged independent B1 audit; failure worlds not yet rerun against candidate |

Integration branch `integration/i1`: new-file staging `bab5ea0b202217caf07aa813391456169a95f0c0` (95 exact source blobs; no existing main file changed); STAT core `7c7c279ef5821805283dcd1807531664a725c931` (includes the disclosed changed legacy identity test for synthetic review); MEM core `2f3f52cbaa3ed41c7af02d2d2a7cc68254942cad` (verified MEM context hunks reproduce its source, retained both overlapping import additions); protection `f2694b16080d7c856d108ec7f6ff7d6f9f02bfb5` (compute identity now includes inference.py, inactive proposed v7 protected paths include inference, campaign, memory and ledger_merge; no parameters changed).

[Draft PR #62](https://github.com/kh827y/btc-lab/pull/62), CI run 46314049750 pending at checkpoint. **Do not merge or label B2.** Reconcile test incompatibilities without weakening assertions, ensure not_admitted and failed/incomplete/unvalidated combinations cannot produce accepted evidence, adapt dependent interfaces, preserve historical reports, and calibrate on fresh independent seeds and VAL/BENCH worlds. No real outcomes, policy activation or wave 2 launch. A narrower validated domain or a fresh scientific redesign must be justified after checks, not chosen by relaxing acceptance criteria.


## Post-I1 preparatory review — 30 Nov 2026

Exact public review refs verified, task-local comparisons verified (all ahead, no divergent base); no merge into main or application of the STAT patch.

| Task | Exact SHA | Review disposition |
|---|---|---|
| STAT-02 | `1b0b5143081f50c00b8206a1937f421fc8f45407` | 6 commits from ae7d4a4; 39 added files, no shared core edit; diagnostic/candidate only |
| GEN-01B | `aa418b9ed2d68701322aae133420e12ae204cd8e` | 3 commits from c890ca3; generator changes and separate artifacts; incomplete checkpoint |
| CONF-01A | `47df02f910e20510b329ee6210a54572f3c33dec` | 4 commits from ae7d4a4; 16 added files; preparatory deliverable received, not CONF-01 acceptance |

Reviewed handoffs, changed-path lists, STAT-02 protocol/matrix/integration and selected actual source functions, GEN proposal/MEM context path, CONF analytic functions and report limits. No independent test execution, full history security audit or simulation reproduction in this review. STAT-02 matrix parsed directly: 8/60 exogenous, 0/61 responsive, 0/9 price-path cells validated for either single-test use on spent reporting seeds. Family test sets admitted on runtime batch/recursive eligibility without a validated family-domain lookup; adapter passes that flag on. Distinguish eligibility from evidence, and do not let two-sided exploratory signals silently substitute directional confirmation. Lagged/nonlinear response can evade classifier; rounding matrix coordinates is not proof of monotonic validity. Matrix-builder corrections after seeing reports require a new frozen protocol and independent seeds. I1 draft PR #62 remains unmerged at 379fa5fc885a44376210653d131e35257559f5d2. G1 blocked.

Recommended next assignments, not yet launched: STAT-03 redesign (preserve all failures, explicit estimands, directional inference, strong/weak alternatives, dependence and family admission; fresh tuning and report seeds), independent complementary statistical approach from common baseline if resources allow (no duplicate broad audit, compare distinct method on fresh synthetic worlds), GEN-01B completion from exact checkpoint (adversarial/property tests, genuine MEM context, fail-closed provenance/boundary checks, audit and full regression). CONF-01A remains useful planning only; full CONF-01 waits for accepted inference. Optional independent preparatory risk-score/continuous-target design may proceed synthetic-only without editing core or claiming validity. Do not start full wave 2 CORE-02/CONF-01/VAL-02 or activate v7 until G1 and dependencies are satisfied. No protected outcomes, new policy, or agent launch. Existing autonomy-install-001 attention remains separate, owner has confirmed imports only, not runner installation.
