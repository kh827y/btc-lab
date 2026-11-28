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
