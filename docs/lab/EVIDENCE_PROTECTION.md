# Data access and evidence protection

Status of each part is marked **[implemented, tested]**, **[implemented, not exercised on real
infrastructure]** or **[proposal]**.

## 1. What is protected, and from what

Evidence is worth something only if the observations it rests on could not have shaped the
hypothesis. Three things can break that: the search saw the observations, an earlier study
saw them and its conclusions steered the search, or the proposer (a person or a language model)
already knew what happened. The first is preventable by engineering. The second is controllable
by accounting. The third is not preventable for any period that is already history, and this
design does not pretend otherwise.

## 2. What the laboratory has already looked at

Recovered from `RESEARCH_REGISTRY.json` and `ROADMAP.md` at `498a2c4`; machine-readable copy in
`lab/legacy_exposure.json`. A test fails if a registry study has no entry
(`tests/test_lab_contract.py`). The number of configurations tried is **unknown for every
entry**: the registry itself says it is not a count of hypotheses and that ad hoc attempts are
not fully enumerated. No trial records were invented.

| Period | Exposure |
|---|---|
| Up to 2023-12-31 | Heavily used. Forward outcomes scored for price, drawdown, trend, spot flow, valuation, funding, open interest, macro and combined families (FLOW, VALUE, FUND, OI, MACRO, COMB, DD, RISK, DVOL, TREND-001/002, ABSORB, DELEVER, and the development halves of CPI and BUY). |
| 2024-01-01 onward: outcomes scored | CPI-001 (reaction to CPI releases) and BUY-001 (weekly accumulation rules, logistic risk model) ran their "historical final" on 2024–2026. |
| 2024 onward: data seen without forward returns | A November 2026 probe of same-day return and taker imbalance by year (recorded under ABSORB-001); dashboard history and weekly market-state packets shown to the owner and to assistant models. |
| 2024 onward: fitted, not scored | The RISK and BUY prospective journals train on matured outcomes through each cutoff. |
| All of history | Public knowledge. Every person and language model involved knows the price path. |

Consequences:

- **No part of history is a pristine holdout.** The period from 2024 is the least exposed: the
  lab has scored forward outcomes there only for price-path families (CPI, BUY), not for flow,
  derivatives, on-chain or macro relationships.
- The 2024-01-01 boundary is already the convention of every earlier protocol. Moving it would
  expose more, not less.

## 3. Zones

Each dataset has a zone manifest (`lab.access.zone_manifest`) with two boundaries.
**[implemented, tested]**

| Zone | Rows | Who may read | Purpose |
|---|---|---|---|
| Exploration | time < `explore_end` | Exploration workers | Unlimited, fully logged search |
| Restricted reserve | `explore_end` ≤ time < `reserve_end` | Evaluator only | A small number of budgeted checks of frozen candidates |
| Prospective | time ≥ `reserve_end`, i.e. observations that arrive after activation | Evaluator only | The only observations that can be independent of discovery |

A zone manifest is hashed; its identifier is recorded in every snapshot and every trial. A
reserve *generation* number distinguishes successive reserves.

**Recommended first configuration [proposal, owner decision D1 in `HANDOFF.md`]:**
`explore_end` = 2024-01-01 for every dataset, `reserve_end` = the activation date,
generation 1.

## 4. Enforcement: what is real protection and what is a safeguard

| Mechanism | Kind | Status |
|---|---|---|
| `materialize(..., view="explore")` writes a snapshot that does not contain reserve or prospective rows. A test opens the file and checks. | **Protection**, if the worker's environment holds only that snapshot | implemented, tested |
| Exploration worker runs with only the exploration snapshot mounted read-only, no network, no other host folders (the existing Docker task pattern in `local_docker.py`) | **Protection** | proposal; the mount and task wiring is follow-up task C1 and could not be tested here (no Docker in this environment) |
| Specs are data. They name dataset identifiers, never paths, URLs or code. Path-like identifiers are rejected. | **Protection** against a spec reaching other files | implemented, tested |
| Protected rows are read by a separate evaluator role, which executes frozen candidates only and returns one of three words; numbers go to a vault directory outside the exploration mounts | **Protection** of outcomes from the search loop | implemented, tested in-process; process separation is task C1 |
| Reserve query budgets per concept and per generation, counted from the ledger | **Protection** against wearing the reserve out | implemented, tested |
| `Broker` refuses a snapshot whose view the role may not read; `Engine.reserve_check` refuses the exploration role | Safeguard against accidents. Code in the same process could open files directly. | implemented, tested |
| Snapshot content hash checked on every load | Safeguard against silent data changes | implemented, tested |
| Ledger hash chain | Tamper-evidence, not prevention. Needs an external anchor to be meaningful. | implemented, tested |

The distinction matters: until the worker runs in an environment that physically lacks
protected files, the reserve is protected by convention plus safeguards, and should be
described that way.

## 5. Leak channels and how each is treated

| Channel | Treatment | Residual risk |
|---|---|---|
| **Already contaminated history** | Recorded in the exposure map. The reserve is graded R0/R1, never C1. | A reserve result is weak evidence by construction. |
| **Cross-family leakage** (a reserve answer for one idea steers the next) | Budgets attach to a *concept key* computed from the spec's raw columns and target, not to the free-text family name, so re-parameterising a tested idea does not buy new looks. A per-generation cap bounds the total number of answers ever given. Every answer is a ledger record. | The concept key is coarse. Two different column sets can encode one idea; reviewing concept lineage is a human or strong-model task. |
| **Knowledge inside AI models** | Cannot be isolated. Origin, model identifier, prompt hash and knowledge cutoff are part of the spec. Historical evidence for model- or human-proposed candidates is capped at R0. Independence starts at the freeze. | Future models will know today's prospective period; candidates frozen before a period remain clean for it. |
| **Aggregates and reports** | The evaluator returns `replicated`, `contradicted` or `inconclusive`, at most log2(3) ≈ 1.6 bits per query. Detailed numbers live in the vault. Reports that summarise reserve-period outcomes must not be placed in a generator's context. | Context assembly for generators is not built yet (task C6); until then this is a rule, not a mechanism. |
| **Repeated access** | Two checks per concept, thirty per generation, enforced from the ledger; refused requests are recorded. | The numbers 2 and 30 are judgment (see §6). |
| **Outcome-dependent feature construction** | Features come from a registry of causal transforms; there is no full-sample statistic to fit. Thresholds and windows are ordinary search dimensions and are counted. New transforms change the code fingerprint, so trials before and after are distinguishable. Designing a transform after studying outcomes is exploration and inherits that grade. | Design-level leakage into R1 ("not independent of how the search was designed"). |
| **Point-in-time availability** | Every column declares `availability_lag` and a status (`verified`, `assumed`, `unknown`, `synthetic`). The engine delays each value by its lag before any transform. `unknown` or `assumed` inputs flag the trial `pit_unverified`, which blocks promotion. Any fitted or plugin signal must pass a truncation test on every run: signals before a cut may not change when later rows are removed. Correlations of 0.3 or more are quarantined as suspected leaks. | A column whose declared lag is wrong and whose effect is modest passes all automatic checks. Only source verification catches that. |
| **Versioned data and frozen specs** | A trial key is the hash of the computation, the snapshot content and the code fingerprint. Freezing a candidate stores its spec and the ledger head; the record hash is to be anchored externally. | Anchoring is manual (task C4). |
| **Prospective observations** | Independence comes from time order, proven by the anchored freeze, not from secrecy. | Slow: a year adds about 13 non-overlapping 28-day windows. |

## 6. Is a restricted historical late block worth having?

**What it costs.** With the boundary at 2024-01-01, exploration loses roughly a quarter of the
2015–2026 daily history and all of the spot-ETF era. Relationships that exist only in that era
cannot be explored on history at all.

**What it can show.** For a candidate found by a complete, pre-enumerated programmatic search on
earlier data, a reserve check is independent of the selection among the enumerated
configurations. It is not independent of the people and models who designed the search, nor of
the lab's earlier price-path work there. So it supports "replicated on reserved history" (R1)
and nothing stronger. For human- or model-proposed candidates it supports only "consistent"
(R0).

**How informative one check is.** The benchmark measures this directly (`BENCHMARK.md`, Table
4): on a 700-bar reserve, a false in-sample winner was called `replicated` in 4–7% of cases,
the level of the test. A true winner was called `replicated` in about 25% of cases for the
weaker planted effects and 47–63% for the stronger ones, and `inconclusive` otherwise. An
effect that had ended before the reserve replicated at the 5% level. One answer therefore moves
belief modestly. The reserve earns its keep in aggregate: the replication rate across a batch
of promoted candidates is an early signal of whether the search process is producing anything
real, long before prospective data can say so.

**Alternatives considered.**

- *No reserve; all history is exploration, confirmation is prospective only.* Most data for
  discovery, and nothing false is claimed. Rejected for now because it is irreversible, and
  because the first campaigns of a new engine are when leaks and bugs are most likely and a
  fast independent check is most valuable.
- *Interleaved reserve blocks across all of history.* Lets exploration see every regime. It
  tests whether a result is a within-regime fluke, not whether it survives into a later,
  different period, which is the question that matters for use. Neighbouring blocks also share
  slow-moving conditions, so false candidates tied to a regime replicate. Rejected as the
  primary design; the zone manifest could be extended to intervals if ever needed.
- *Rolling quarantine of the most recent months.* Equivalent to the generational scheme below
  with a short generation; a twelve-month reserve has too few windows to say anything about a
  single candidate.

**Decision and when to revisit it.** Keep 2024-01-01 → activation as reserve generation 1, with
tight budgets. Locking is reversible; unlocking is not. Revisit when any of these holds:

1. the generation's thirty answers are used;
2. twelve to eighteen months of prospective observations have accumulated, which can then
   become generation 2 — a reserve the lab has never explored — while generation 1 is released
   to exploration;
3. a research direction with a strong prior can only be explored on the ETF era.

Releasing a generation is an owner decision recorded as a new zone manifest.

## 7. Using a short history efficiently

- **No information is discarded to handle overlap.** The per-bar series keeps every decision
  and every bar; in the benchmark it roughly doubled detection power relative to purged,
  non-overlapping treatment at the same error rate.
- **Each observation is used twice, in the right order**: first as prospective evidence for
  candidates frozen before it existed, later as exploration data.
- **Mechanisms can be tested where data are plentiful.** A mechanism that implies a signature
  at shorter horizons or in other assets can be examined there, with dependence modelled.
  Correlated assets are not independent Bitcoin cycles.
- **Episodes are counted, not rows.** Every trial reports non-overlapping windows and on-state
  episodes, and flags too few.

## 8. Open items

1. Process-level separation of explorer and evaluator (task C1).
2. Context assembly that keeps reserve-period summaries out of generator prompts (task C6).
3. Point-in-time verification of each real dataset before it leaves `assumed` status (task C2).
4. Integrity reports on reserve and prospective rows that reveal no outcomes (level 0 work on
   protected zones currently runs only through the evaluator role).
5. Whether the concept key is the right granularity for reserve budgets (strong-model task S6).
