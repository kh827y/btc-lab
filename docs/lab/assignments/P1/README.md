# P1 batch — parallel assignments after the post-I1 review (30 Nov 2026)

Coordinator-owned. Status of every task and of every gate criterion is tracked in
`docs/lab/PROGRESS.md` on `main`; this directory holds only the assignment texts.

Each worker receives a short launch message naming its task and the exact BASE commit, and
reads `COMMON.md` and its task file at that commit. The files are the assignment; the launch
message adds nothing to them.

## Tasks

| Task | Priority | Model | Purpose | Owns (write set) | Namespace |
|---|---|---|---|---|---|
| [STAT-03](STAT-03.md) | P0 | strong | Inference method: directional tests for return-responsive rules, asymmetry-robust randomisation, families, power | `lab/stat03*.py`, `tests/test_lab_stat03*.py`, `docs/lab/results/stat03/` | 124 |
| [STAT-04](STAT-04.md) | P0 | strong | Admission layer: fail-closed matrix builder, domain rule, family domain, runtime enforcement (unapplied patch) | `lab/stat04*.py`, `tests/test_lab_stat04*.py`, `docs/lab/results/stat04/` | 125 |
| [VAL-01B](VAL-01B.md) | P1 | strong, fresh, blind | G1 cross-check harness (VAL-01 failure worlds, BENCH-01 traps) and new attacks on classification and admission | `validation/val01b/`, `docs/lab/reviews/VAL-01B.md` | 126 |
| [ACC-01](ACC-01.md) | P1 | strong or mid | Independent reproduction and coordinator-seed measurements for DATA-01, DEC-01, MEM-01; sampled reproduction of the rest | `validation/acc01/`, `docs/lab/reviews/ACC-01.md` | 127 |
| [GEN-01C](GEN-01C.md) | P1 | strong | Finish GEN-01B (property tests, genuine MEM context, audit), dry-run protocol harness, detectable effect per theme | `lab/gen01a*.py`, `lab/gen01b*`, `lab/gen01c*.py`, `tests/test_lab_gen01*.py`, `docs/lab/results/gen01b/`, `docs/lab/results/gen01c/` | 122 |
| [RISK-01A](RISK-01A.md) | P2 | strong | Risk-forecast track: targets, proper scores, reference models, valid score comparison, power and duration | `lab/risk01a*.py`, `tests/test_lab_risk01a*.py`, `docs/lab/results/risk01a/` | 128 |
| [STAT-05](STAT-05.md) | P2, optional | strong | Independent inference approach of a different kind behind the same adapter (hedge) | `lab/stat05*.py`, `tests/test_lab_stat05*.py`, `docs/lab/results/stat05/` | 129 |
| [R-02A](R-02A.md) | P3 | inexpensive | Benchmark parameters with default identity; no long runs | `lab/benchmark.py` (`run` and its helpers), `lab/__main__.py` (`benchmark` options), `tests/test_lab_benchmark_params.py` | — |

Every task also owns `docs/lab/handoffs/<TASK-ID>.md`.

## Why these run in parallel without conflict

- **Write sets are disjoint.** No two tasks own the same path. Nobody but R-02A touches a
  shared core file, and R-02A touches only `lab/benchmark.py` and the `benchmark` options of
  `lab/__main__.py`, which no other task imports for its results. No task applies a core patch.
- **No task consumes another P1 task's output.** All start from the same BASE and deliver
  independently. What they share is frozen in `COMMON.md` §5: the method adapter (ICD-H) and
  the measurement file (ICD-G).
- **Separation of method, admission and attack.** STAT-03 (and STAT-05) produce methods that
  report eligibility only; STAT-04 alone turns measurements into admission; VAL-01B alone
  attacks, blind. A method cannot admit itself and the matrix builder cannot be shaped by the
  results it will judge.
- **One line per open question.** STAT-05 is the only deliberate overlap: a second method of a
  different kind for the same interface. PLAN-01 §5.2 forbids two replacement cores; neither
  STAT-03 nor STAT-05 patches the core, and at most one is integrated after the coordinator's
  run.

## Recommended staffing

| Agents available | Launch |
|---|---|
| 2 | STAT-03, STAT-04 |
| 3 | + VAL-01B |
| 5 | + ACC-01, GEN-01C |
| 6 | + RISK-01A |
| 7 | + STAT-05 |
| any spare inexpensive model | R-02A |

## What happens after the batch (coordinator, not part of any assignment)

1. Review of each branch by PLAN-01 §8.3: history, ownership, regression, reproduction,
   challenge. ACC-01's tables serve the wave-1 imports; they do not replace the review of P1
   branches.
2. Composition on an integration branch: STAT-03's method (or STAT-05's) behind ICD-H, STAT-04's
   builder and lookup.
3. Coordinator acceptance run of the frozen composed candidate on namespace 130, protocol
   committed first; matrix built by STAT-04's builder. This is the run gate G1 criterion 1
   refers to.
4. VAL-01B's cross-check rerun against the composed candidate and its matrix (G1 criterion 3).
5. Owner decision D-STAT-1 (two-sided promotion of responsive rules) on the measured numbers.
6. Core patch in the order of PLAN-01 §8.3 step 6, probes A–D as permanent tests (R-10),
   regeneration of `benchmark_dev.json` and of the SEARCH-01 report, CI green on the I1 pull
   request, G1 decision, B2.

## Not launched in this batch, on purpose

- CORE-02, the full CONF-01 (confirmation and prospective engines), VAL-02: PLAN-01 makes them
  wait for I1 and B2.
- R-07 (adapters from real archives to the DATA-01 store): waits for DATA-01's acceptance and
  touches real data.
- Any run on real outcomes, any policy change, any paid or live model call.
