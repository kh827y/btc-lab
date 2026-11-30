# BTC-Lab progress tracker

Single record of progress against the completion criteria of PLAN-01
(`docs/lab/MASTER_DEVELOPMENT_PLAN.md`). Coordinator-owned; workers never edit it.

**Rules of this file**

1. Criteria are quoted from PLAN-01 §7 and §8.5 and are not edited here. A criterion changes
   only through an owner-approved change of the plan, recorded in the change log below.
2. A status changes only with evidence: a commit, a CI run, a result file or a command with its
   output. Evidence marks: **[V]** verified by the coordinator on the date given, **[CI]** read
   from a CI log, **[W]** reported by the worker and not independently reproduced.
3. Statuses: `met`, `partial`, `not met`, `blocked`, `not started`, `n/a`. "Partial" always
   says what is missing. A criterion met on a worker's own seeds is `partial` until re-measured.
4. Synthetic results are not market evidence. Nothing here authorises real-outcome research;
   policy v6 is active and proposed v7 is inactive.
5. Detailed history stays in `ROADMAP.md` and `docs/lab/WORKSTREAMS.md`; handoffs stay in
   `docs/lab/handoffs/`. This file is the index.

## 0. Snapshot — 30 Nov 2026

| Item | Value |
|---|---|
| Stage of PLAN-01 §8.1 | 2 (integration I1) — gate **G1 not met** |
| `main` | reviewed at `4f3bbb834f98f9b9f17872a53febcd0a9800a932`; commits after it up to `418801c` are DATA-track records and tooling, no `lab/` file **[V]** |
| B1 (base of wave 1) | `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` |
| I1 candidate | `integration/i1` at `379fa5fc885a44376210653d131e35257559f5d2`, draft PR #62, do not merge |
| I1 CI | run 46320680068 failed **[CI]**: Linux 798 tests, 2 failures, 1 skip; Windows 315 lab tests, 2 failures, 1 skip |
| P1 base (BASE) | `integration/p1-prep` at `95514f61bb82d6013dbfe18a4655c6a8d494901f` |
| P1 base tests | 970 tests, 967 pass, 2 fail, 1 skipped, 236 s, Linux, two cores **[V]** at `9d13746` (parent of BASE; BASE adds assignment texts only) |
| Active batch | P1: eight assignments prepared, none launched (`docs/lab/assignments/P1/`) |
| B2, B3 | do not exist |

The two failures and the skip are the same on I1 and on the P1 base:
`test_lab_adaptive…test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided`
(held-out positive control p = 0.06 against ≤ 0.05),
`test_lab_markets_effects…test_i1_candidate_positive_control_still_requires_power` (planted
effect found in 0.0 of worlds against > 0.8), and the skipped
`test_lab_adaptive…test_committed_results_were_produced_by_this_code` (SEARCH-01 report older
than the compute path). They are scientific blockers and stay as they are.

## 1. Stages (PLAN-01 §8.1)

| Stage | Ends with | Status |
|---|---|---|
| 0 Plan approved, B1 fixed | B1 SHA announced | met |
| 1 Wave 1, seven branches | Seven branches at exact SHAs | met: seven imports verified against declared heads **[V, 29 Nov]** |
| 2 Integration I1 | Gate G1; B2 | **in progress, blocked** on the inference core (§2) |
| 3 Wave 2 (CORE-02, CONF-01, GEN-01, VAL-02) | Four branches | not started; preparatory parts only (STAT-02, GEN-01A/B, CONF-01A, P1) |
| 4 Integration I2 | Gate G2; B3 | not started |
| 5 Controlled real data | Gate G3 | not started |
| 6 Wave 3 (ORCH-01, META-01, VAL-03) | Gate G4 | not started |
| 7 Prospective tracking | Gate G5 per claim | not started |

## 2. Gate G1 — synthetic foundation accepted

| # | Criterion (PLAN-01 §8.5) | Status | Evidence | Closed by |
|---|---|---|---|---|
| G1.1 | STAT-01's admissibility matrix exists and every admitted cell meets its criterion on seeds chosen by the coordinator. | **not met** | STAT-01 matrix exists; 1 018 admitted map cells pass, 7 fail, 290 incomplete; 4 of 14 probe-B family cells fail **[W]**. STAT-02 candidate matrix: 8 of 130 cells validated for one-sided use, all exogenous; 0 of 61 responsive, 0 of 9 price-path **[W, parsed by coordinator 30 Nov]**, on worker seeds now spent, builder corrected with results in view. No run on coordinator seeds exists. | STAT-03 (method), STAT-04 (matrix and admission), then the coordinator's run on namespace 130 |
| G1.2 | Probes A–D are permanent tests at their accepted values. | **not met** | Probe C and D checks exist in MEM-01's tests and probe B cells in `tests/test_lab_inference.py` on I1 **[V]**; no accepted values, because no inference design is accepted. | R-10 after G1.1 |
| G1.3 | No VAL-01 failure world breaks an admitted cell; remaining failures are recorded as non-admitted cells. | **not met** | VAL-01 reports 237 failure statistics against B1 (220 survive Bonferroni) **[W]**. Never run against the I1 candidate or the STAT-02 candidate. | VAL-01B harness, rerun on the accepted candidate |
| G1.4 | MEM-01's family guard is merged; DEC-01's identities and DATA-01's property tests pass. | **partial** | Staged on `integration/i1`, not merged into `main`. DEC-01, DATA-01 and MEM-01 test files pass in the I1 CI run and on the P1 base (the only failures are in `test_lab_adaptive` and `test_lab_markets_effects`) **[CI, V]**. Not re-measured on coordinator seeds; MEM-01 lists unresolved items (campaign budgets not checked inside `Engine.run`; a closed family is not locked) **[W]**. | ACC-01, then merge with I1 |

**Blockers of G1, in order of the critical path**

1. No inference design meets STAT-01 (b), (c), (d) together. Open in the STAT-02 candidate:
   no validated one-sided test for return-responsive rules; responses later than five bars or
   non-linear are not seen by the classifier; the price-path test fails under asymmetric
   returns and lacked usable simulations; 4 of 40 null family cells fail; power below 90% of
   B1 in 22 of 64 single-test and 9 of 16 family cells **[W]**. → STAT-03; STAT-05 as a hedge.
2. Admission is not evidence-bound: the matrix builder was corrected after results, coordinate
   rounding assumes untested monotonicity, families are admitted on runtime eligibility
   without a validated family domain, and the matrix is not bound to a method version
   (coordinator review, 30 Nov). → STAT-04.
3. Owner decision D-STAT-1 (§6): may a rule on a return-responsive column be promoted on a
   two-sided family result. Without it the positive control of the STAT-02 candidate is 0%;
   with it 89.8% [86.8, 92.2] **[W]**.
4. No acceptance run on coordinator seeds; no cross-check against VAL-01 failure worlds and
   BENCH-01 trap cells. → coordinator run on namespace 130; VAL-01B.
5. I1 CI is red for the three tests above; `benchmark_dev.json` and the SEARCH-01 report are
   stale against the candidate core. → after 1–4: core patch, R-10, regeneration.
6. Independent reproduction of the seven wave-1 imports (PLAN-01 §8.3 steps 4–5) not done. →
   ACC-01.

## 3. Gates G2–G5

| Gate | Criterion (PLAN-01 §8.5) | Status |
|---|---|---|
| G2 | Engine v2 passes the full suite, the regenerated benchmark and the baseline tournament. | not started (CORE-02 waits for B2) |
| G2 | VAL-02 reports no open critical finding. | not started |
| G2 | One protected-suite run exists and agrees with the development suite within Monte Carlo error. | not started; needs the benchmark key (O-5, R-08) |
| G2 | CONF-01 M1 (power and reserve economics) is delivered. | partial: CONF-01A delivered the analytical and simulated tables on idealised worlds **[W]**; the parts that depend on the accepted statistic must be re-measured (CONF-01A handoff §6) |
| G3 | G2; owner decisions O-2, O-3, O-4, O-6, O-7, O-8 recorded and an amended policy in force; physical isolation verified; point-in-time grade for every column; level 0 reports reviewed; decoy calibration within bound; power-first triage accepted; one supervised declared campaign audited. | not started |
| G4 | G3 and two supervised campaigns audited; ORCH-01 fault injection; VAL-03 without critical finding and rate within bound; language-model protocol measured and its cost accepted; decoys interleaved; budgets, kill switch and review rhythm; operating agents cannot change the protected core. | not started; GEN-01A/B and GEN-01C prepare item 3 |
| G5 | Per claim: freeze and hash before the first observation; preregistered admitted design with adequate power; only post-freeze own captures confirm; level within the error budget; level-4 comparison for investment use; PPV and denominators reported. | not started; RISK-01A prepares the risk track |

## 4. Foundational decisions (PLAN-01 §3)

| # | Decision | Status |
|---|---|---|
| FD-1 | Inference core | **open** — the critical path (STAT-01 partial, STAT-02 candidate, STAT-03/04/05 assigned) |
| FD-2 | Estimands for investor decisions | proposed by DEC-01, staged in I1; owner parameters (O-10) optional and not supplied |
| FD-3 | Unit of multiplicity above the family | proposed by MEM-01 and SEARCH-01, staged in I1; not accepted |
| FD-4 | Point-in-time data model | proposed by DATA-01, staged in I1; not accepted |
| FD-5 | Contract v2 scope | not started (CORE-02) |
| FD-6 | What may be claimed, given power | quantified in part by CONF-01A; owner acceptance open (O-11) |
| FD-7 | Evidence zones | open; waits for CONF-01 M1 on the accepted statistic (O-3) |
| FD-8 | Benchmark realism and governance | proposed by BENCH-01; key and protected suite open (O-5) |
| FD-9 | Trust model for operating agents | open (MEM-01 context firewall staged; GEN and ORCH pending) |
| FD-10 | Policy v7 | open; not before G3 |

## 5. Task register

### 5.1 Wave 1 (inputs of I1; all staged on `integration/i1`, none accepted)

Acceptance letters refer to each task's "Scientific acceptance" in PLAN-01 §7. All entries are
**[W]**, measured on B1 plus the task's own files, unless marked otherwise.

| Task | Input SHA | Acceptance as reported | Open before G1 |
|---|---|---|---|
| STAT-01 | `8573a7fa` | (a), (e), (f) met; (b), (c), (d) partial: 7 failed and 290 incomplete map cells, 4 of 14 probe-B family cells fail, power below 90% of B1 in 30 of 64 single and 14 of 18 family cells | Superseded as a design by the STAT-02 line; G1.1 |
| VAL-01 | `32f394d0` | met: every failure has ≥ 2 000 simulations, an interval excluding 1.5 × nominal, a reproduction and a mechanism; 237 failure statistics | G1.3 cross-check on the candidate |
| BENCH-01 | `6f632bee` | (a)–(f) reported met on B1 (probe A 48 of 48 counts, 7 of 7 traps fail, 88 of 88 benchmark counts, 23 of 23 stylized facts, 18 of 18 planted strengths; 53 minutes per development run) | Rerun of tournament and traps on the candidate; positive-control test fails on I1 **[CI]** |
| DEC-01 | `06e55698` | (a), (b), (d), (e), (f) met; (c) met only for rules that do not read the price (8.2% and 13.9% rejection at 5% for price-derived rules) | ACC-01; (c) depends on FD-1 |
| DATA-01 | `08f89031` | (a)–(f) pass; (d) on Linux and Windows, not macOS | ACC-01 on coordinator seeds; real-adapter readiness (R-07) |
| MEM-01 | `84a1fd09` | (a)–(f) reported met with stated limits; unresolved: budgets not checked inside `Engine.run`, closed family not locked | ACC-01; cross-core checks on the candidate |
| SEARCH-01 | `2df9d475` | (a)–(e) reported met on B1 | Report stale after the core patch (skipped test); held-out positive control fails on I1 **[CI]** |

### 5.2 Post-I1 preparatory deliverables (reviewed 30 Nov; none accepted, none merged into `main`)

| Task | SHA | Disposition | Remaining |
|---|---|---|---|
| STAT-02 | `1b0b5143` | Diagnosis and frozen candidate (code of `b56df2a`); 41 tests pass on the P1 base **[V]**; criteria (b), (c), (d) not met on its reporting seeds **[W]** | STAT-03, STAT-04; sampled reproduction in ACC-01; `core.patch` stays unapplied |
| GEN-01A | `c890ca3c` | Grammar, taxonomy, generators, proposal format, semantic-world design; GEN-01 (b), (c), (d) open **[W]** | continued by GEN-01B/C |
| GEN-01B | `aa418b9e` | Incomplete checkpoint: canonicalisation, redundancy ladder, review, extensions; 44 tests pass on the P1 base **[V]**; no property tests, no audit table, never run on a genuine MEM-01 pack **[W]** | GEN-01C |
| CONF-01A | `47df02f9` | Preparatory half of CONF-01 M1: power, search and reserve economics, sequential settings on idealised worlds; 71 tests pass on the P1 base **[V]** | Re-measure the dependent tables on the accepted statistic (full CONF-01 after B2); sampled reproduction in ACC-01 |

### 5.3 P1 batch (assigned 30 Nov; base `95514f61`; texts in `docs/lab/assignments/P1/`)

| Task | Priority | Branch | Closes or prepares | Status | Checkpoint SHA | Review |
|---|---|---|---|---|---|---|
| STAT-03 | P0 | `dev/stat-03` | G1.1 (method), FD-1 | queued | — | — |
| STAT-04 | P0 | `dev/stat-04` | G1.1 (admission), CORE-02 (c) | queued | — | — |
| VAL-01B | P1 | `dev/val-01b` | G1.3 | queued | — | — |
| ACC-01 | P1 | `dev/acc-01` | G1.4, PLAN-01 §8.3 steps 2–5 | queued | — | — |
| GEN-01C | P1 | `dev/gen-01c` | GEN-01 (a)–(d), G4 item 3 | queued | — | — |
| RISK-01A | P2 | `dev/risk-01a` | CONF-01 item 7, CORE-02 item 1, G5 | queued | — | — |
| STAT-05 | P2, optional | `dev/stat-05` | G1.1 (hedge), FD-1 | queued | — | — |
| R-02A | P3 | `dev/r-02a` | R-02 | queued | — | — |

Status values: `queued`, `assigned`, `checkpoint`, `review`, `integrated`, `blocked`.

### 5.4 Waves 2 and 3

| Task | Depends on | Status |
|---|---|---|
| CORE-02 | B2; accepted STAT, DEC, DATA, MEM, SEARCH; VAL-01 report | not started |
| CONF-01 | B2; accepted STAT, DEC, BENCH | not started (CONF-01A and RISK-01A are preparatory) |
| GEN-01 | B2; accepted MEM, SEARCH, BENCH | not started (GEN-01A/B/C are preparatory; grammar work is allowed before G1 by §5.1) |
| VAL-02 | CORE-02 | not started; needs a fresh, unexposed workspace |
| ORCH-01, META-01 | B3 | not started |
| VAL-03 | ORCH-01, META-01 | not started |

### 5.5 Routine tasks (PLAN-01 §7.1)

| ID | Task | Status |
|---|---|---|
| R-01 | Exploration and evaluator Docker jobs; exploration cannot list the protected path | no record of the R-01 isolation test in the coordinator records reviewed on 30 Nov; the runner boundary of `LOCAL_RUNNER.md` is separate work |
| R-02 | Benchmark parameters; missing configurations | not met **[V]**: `lab.benchmark.run` has no rows, horizons or family arguments. Parametrisation assigned as R-02A; long runs after G1 |
| R-03 | Windows run and fingerprint comparison | partial: the lab workflow runs on Windows **[CI]**; owner-machine smoke pending |
| R-04 | Regression guard in the local job | not started (after R-01) |
| R-05 | Documentation drift | partial: `docs/lab/README.md` exists **[V]**; line-by-line check not recorded |
| R-06 | Data acquisition with same-day raw capture | ongoing, independent of every wave (DATA-23 to DATA-38, OI archive); nothing acquired is research-eligible by acquisition alone |
| R-07 | Adapters from archives to the DATA-01 store | blocked on DATA-01's acceptance; touches real data |
| R-08 | Benchmark key, vault, protected folders | owner action; not recorded |
| R-09 | Integrations I1 and I2 | I1 candidate staged, incomplete; I2 not started |
| R-10 | Probes A–D as permanent tests | blocked on G1.1 |
| R-11 | Transport plumbing for the GEN harness | not started (wave 2; GEN-01C records what it needs) |
| R-12 | Ledger summaries and evidence-map renderer | not started (wave 3) |
| R-13 | Label legacy study modules as closed | not verified in this review |

## 6. Owner decisions

| # | Decision | Needed by | Status |
|---|---|---|---|
| **D-STAT-1** | May a rule on a return-responsive column (flows, funding, open interest, valuation ratios) be promoted on a two-sided family result while no validated one-sided test exists? Raised by STAT-02 (`REPORT.md` §8). | G1 decision | **open**. Not needed to launch P1: STAT-03 and STAT-05 report both readings. Coordinator note: a two-sided exploratory result must not stand in for directional confirmation without this decision. |
| O-1 | Synthetic-only development under PLAN-01 | Stage 0 | approved (waves launched by the owner) |
| O-2 | Policy v6 or amended v7 | G3 | open |
| O-3 | Evidence zones | G3 | open; waits for CONF-01 M1 on the accepted statistic |
| O-4 | Promotion threshold, reserve budgets, error budget | G3 | open |
| O-5 | Protected files, vault, benchmark key | G2 | open (R-08) |
| O-6 | External anchoring of freezes and ledger heads | G3 | open |
| O-7 | Decoy calibration on real exploration-zone panels | G3 | open |
| O-8 | Source permissions | G3 | open; FRED/ALFRED hold in force |
| O-9 | Language models in operation | G4 | open |
| O-10 | Owner parameters for decision evaluation | optional | not supplied |
| O-11 | Expectations: return-timing stays exploratory; second track on risk | Stage 0 | no explicit record found in this review |
| O-12 | Workspaces and timing | Stage 0 | superseded in practice: agents now work in the official repository on separate branches (owner, 30 Nov) |
| O-13 | Where campaigns compute, weekly budget | G3 | open |
| O-14 | What may be published from the public repository | G2 | open |

Separate from the plan: the local runner and its mailbox belong to the DATA track recorded in
`ROADMAP.md`. This review did not read or change their state and queued no job.

## 7. Integration I1 against PLAN-01 §8.3

| Step | Status |
|---|---|
| 1 Collect exact SHAs, inspect history | SHAs verified; owner confirmed publication after local history review; full independent history review not done |
| 2 Ownership | reviewed from trees and handoffs; one disclosed deviation (STAT-01 changed a legacy identity test); systematic check assigned to ACC-01 |
| 3 Regression at the commit before the core patch | not recorded |
| 4 Reproduce committed cells | not done → ACC-01 |
| 5 Challenge on unseen seeds | not done → ACC-01 (DATA, DEC, MEM); coordinator run (inference) |
| 6 Merge order | new files, STAT core, MEM core, protection applied on `integration/i1`; probes as tests and benchmark rerun pending |
| 7 Cross-check with VAL-01 worlds and BENCH-01 traps | not done → VAL-01B |
| 8 Disagreement procedure | not needed yet |
| 9 Record | `docs/lab/WORKSTREAMS.md` |

## 8. Namespaces and seeds

Registry in `docs/lab/assignments/P1/COMMON.md` §6. Spent: every range listed in the STAT-02
and CONF-01A handoffs. Reserved for the coordinator: namespace 130; its seed blocks are
published only in the protocol commit of each acceptance run.

## 9. Change log

| Date | Change |
|---|---|
| 30 Nov 2026 | Tracker created from PLAN-01 §7–§8.5, `ROADMAP.md`, `WORKSTREAMS.md`, the I1 CI log and the STAT-02, GEN-01B and CONF-01A review branches. P1 base built and tested; P1 batch assigned. No criterion changed. |
