# BTC-Lab master development plan (PLAN-01)

Scientific architecture, dependency graph and parallel work packages for building the
autonomous research laboratory.

- **Status:** proposal for the owner and the coordinator. It activates nothing. The active policy
  is `RESEARCH_POLICY.md` (v2–v6). Proposed policy v7 remains inactive.
- **Reviewed baseline (B0):** `966725bcc783fc6108a1b7ee42069047bda70844` (official `main`,
  29 Nov 2026).
- **Scope of this review:** every file in `lab/` and `docs/lab/` was read in full, together with
  `RESEARCH_POLICY.md`, `AGENTS.md`, `docs/HOPLITE_MULTI.md`, `docs/DATA_CATALOG.md` and the latest
  status sections of `ROADMAP.md`. `DATA.md`, `ARCHITECTURE.md`, `RESEARCH_REGISTRY.json`, the
  agent harness (`research_controller.py`, `research_tools.py`, `research_provider.py`), the
  local runner and the journal/decision protocols were read through targeted summaries, not line
  by line. The legacy `research_*.py` study modules were inventoried, not audited.
- **No real market outcome, protected data, paid API or monitoring code was touched.** Every
  number produced by this review comes from synthetic data.

Evidence labels used throughout:

| Label | Meaning |
|---|---|
| **[V]** | Verified in this review by reading the code or running it |
| **[M]** | Measured in this review on synthetic data (`docs/lab/plan01/probes.py`, results in `docs/lab/plan01/probes_result.json`) |
| **[D]** | Documented by earlier work and not re-verified here |
| **[P]** | Proposal of this plan |
| **[A]** | Assumption |
| **[U]** | Unverified claim or open question |

---

## 1. Summary

**What exists.** A small, clean, well-tested synthetic prototype of a research engine: a
data-only experiment contract, causal feature transforms, an append-only hash-chained ledger,
evidence zones with physically truncated snapshots, a family-level selection screen, a
budgeted reserve check and a benchmark of 16 synthetic worlds. 443 repository tests pass, 50 of
them for the lab, and the demo reproduces its documented output [V]. Separately, a large amount
of data acquisition code and a minimal three-call agent harness exist. Nothing connects these
parts yet: no real-data adapter, no generator beyond one 102-configuration grid, no orchestrator,
no research memory beyond the ledger, no decision-policy evaluation, no confirmatory or
prospective execution.

**What this review found that changes the plan.** Five synthetic probes were run against the
unmodified core. Four of them expose problems that sit exactly on the owner's use cases.

1. **Rules computed from the price itself are biased under a true null [M].** With
   unpredictable returns, a "buy the dip" rule (price in the lowest quarter of its one-year
   range) is called favourable at a one-sided 5% in 11% of simulations at 2 500 rows and in
   12–19% at 700 rows, the size of the proposed reserve. A trend rule (price above its 200-bar
   mean) is biased the other way: wrongly unfavourable in 9–14% of simulations and favourable in
   1–2%. Buying confirmed uptrends, buying corrections and buying deep drawdowns are all
   price-derived rules. The bias has the same sign in exploration and in the reserve, so a
   reserve "replication" of such a rule is not independent evidence.
2. **Slow features in a market with long bull and bear regimes break the family screen [M].**
   For level rules on persistent features (the form valuation, on-chain supply and macro-level
   hypotheses take) the screen promoted something false in 14–40% of null searches at a nominal
   5% and in 22–52% at the policy's 10%. The lab's own 102-configuration grid is immune only
   because it standardises every feature over 90 bars or fewer, which also makes it unable to
   express those hypotheses.
3. **A "fixed" family can be declared after its members' outcomes are known [M].** Run a wide
   look, pick the best configuration, open a new `fixed` family containing only that
   configuration: the engine answers from the ledger as duplicates, evaluates the family as
   complete and promotes it to grade E2 in 99% of null worlds (92% for the best three, 81% for
   the best five). The honest full family promoted in 7%.
4. **One missing price bar silently destroys a trial [M].** A single NaN close turns every term
   of the inference series into NaN; the trial is recorded as `inconclusive` with t = 0 and
   p = 1. Real price archives have gaps.
5. **Power at plausible effect sizes is very low [M].** For a planted effect worth an ideal
   timing Sharpe ratio of about 0.4–0.6 a year, one prespecified one-sided test on 2 500–4 000
   daily bars has 13–21% power, and the 102-configuration search promotes a true rule in 3–9% of
   searches, which is at or below its false-promotion rate. An effect must be worth an ideal
   Sharpe ratio well above 1 before the search finds it more often than not: 23–43% at 1.15
   [M], 82–85% at 2.3 [D].

**Consequences.**

- The statistical core is the critical path. Generators, adaptive search, research memory and
  agents all amplify whatever the inference layer does; they must not be scaled up on real data
  before findings 1–4 are resolved and independently checked.
- The laboratory needs a second line of work beside return timing. Return-direction effects of
  realistic size cannot be confirmed on one asset within years, on a reserve or prospectively.
  Risk targets (volatility, drawdown probability, regime transitions) have far higher
  signal-to-noise and can be validated prospectively within months. Both tracks should exist,
  with different claim ceilings.
- The owner's actual question (buy now, wait, or buy part, on equal capital) is not represented
  in the contract. It can be, and a deferral decision maps onto the existing timing statistic,
  but the value of waiting depends on a future drift that history cannot pin down.

**Recommended staffing.** Seven workspaces in the first wave (six development, one blind
adversarial review of the inference layer), four in the second, three in the third: fourteen
assignments, executable on about ten workspaces if four first-wave workspaces continue in their
own domain. The number follows from the dependency graph in §5; more first-wave workers would
build on interfaces that do not exist yet.

**Decisions the owner must make** are listed in §10. Nothing in the first wave needs any of them
except the confirmation that synthetic-only development may proceed.

---

## 2. True current state

### 2.1 What was run in this review

| Check | Result |
|---|---|
| `python -m unittest discover -s tests` with `requirements-lab.txt` installed (Python 3.12.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0) | 443 tests, all pass, none skipped [V] |
| `python -m unittest discover -s tests -p 'test_lab_*.py'` | 50 tests pass [V] (`HANDOFF.md` says 48; two ledger-tool tests were added later) |
| `python -m lab demo` | Reproduces `BENCHMARK.md` §6: null world 29 naive hits and nothing promoted; planted world two candidates promoted, both `replicated`, grade R1; 434 ledger records; replay matches [V] |
| `python docs/lab/plan01/probes.py A B C D E --scale 1.5` | Five probes, about nine minutes on two cores; results in §2.3 [M] |

The committed benchmark (`benchmark_dev.json`, 90 minutes of compute) was not re-run. Its
numbers are quoted as [D].

### 2.2 Component status

| Component | Where | Status | Assessment |
|---|---|---|---|
| Experiment contract v1 | `lab/spec.py` | Complete for its scope, tested | Sound and minimal [V]. Expresses rules on one regular bar dataset with a thresholded or score position and two targets. Cannot express decision policies, graded tranches, risk targets, multi-dataset or event-time inputs. The stated sign of a hypothesis is not part of the computation's identity, so the first spec to run a computation fixes whether its family test is one- or two-sided. |
| Causal transforms | `lab/features.py` | Complete for 12 operators, tested | Correct by construction [V]. No exponentially weighted, drawdown-from-high, time-since-event or cross-column operator. |
| Point-in-time handling | `lab/access.py`, `lab/engine.py` | Partial | One constant integer lag per column, declared by the adapter and trusted [V]. Cannot represent irregular release calendars, revisions or vintages. `pit` status is a label, not a verification. No real-data adapter exists. |
| Evidence zones and snapshots | `lab/access.py` | Implemented, tested in-process | Truncated snapshots are real protection only once exploration runs in an environment that lacks the protected files; that isolation (task C1) does not exist [V]. |
| Ledger | `lab/ledger.py`, `lab/ledger_tools.py` | Complete for one writer, tested | Good design [V]. Single writer, manual stale-lock removal, no merge, no index, no campaign level. |
| Per-trial and family inference | `lab/evaluate.py`, `lab/engine.py` | Implemented; **validated only on a narrow class of worlds** | Near nominal for exogenous, quickly standardised features when returns are unpredictable [D]. Biased for price-derived rules, badly oversized for slow level rules under regime drift, and silently void when a price bar is missing [M]. |
| Promotion, freeze | `lab/engine.py` | Implemented, tested | The "fixed family" guarantee is not enforced; see §2.3 C [M]. The concept key is evaded by adding any second column, which the demo itself does: `f2` and `f2 in regime` were both promoted and each spent a reserve query [V]. |
| Reserve check | `Engine.reserve_check` | Implemented, tested on synthetic worlds | Inherits the bias for price-derived rules, in the same direction as discovery [M]. Low information per query for effects of plausible size [M, D]. |
| Method admission (policy §5.6) | — | Not enforced | `decide` promotes on any inference path, including `forward_min_return`, `linear_wf`, plugins and the controls baseline, none of which has a benchmark measurement [V, D]. |
| Plugins | `lab/engine.py` | Mechanism only | The hash covers one function's source, not its callees. The truncation test cuts at two fixed fractions, so lookahead confined to the last 15% of rows is not checked [V]. |
| Benchmark | `lab/benchmark.py`, `lab/worlds.py` | Implemented at one configuration | 2 500 rows, 102 configurations, horizons 7 and 28, exogenous features, effects of Sharpe 1.1–2.3. No protected run. Parameters are module constants [V, D]. |
| Hypothesis generation | `lab/search.py` | One fixed grid | No hypothesis space, no model-driven or language-model generator [V]. |
| Adaptive search | `lab/benchmark.py` (experiment only) | Demonstration | Shows the problem and one valid remedy for a two-stage toy search [D]. No reusable machinery. |
| Research memory | — | Missing | The ledger records exact duplicates. Nothing detects near-duplicates, summarises negative results, or serves memory to a generator. |
| Decision evaluation | `DECISION_PILOT.md` (manual), `timing_cov` | Missing in the lab | The owner's alternatives are not contract objects. Costs enter only one secondary number; cash yield is absent. |
| Confirmatory and prospective execution | — | Missing by design | The engine refuses levels 3 and 4. `confirmation_declared` is indexed by the ledger but nothing writes it [V]. |
| Orchestration | `research_controller.py` and friends | Unrelated minimal harness | Fixed three-call sequence, no persistence, no lab tools. Its transport, budget reservation and strict-JSON validation are reusable [D]. |
| Isolation and execution | `local_docker.py`, `local_runner.py` | Exists for unit tests and archive checks | No lab job type. The local image lacks the lab's statistical dependencies [D]. |
| Data acquisition | `collect_*.py`, `binance_*.py`, `spot_*.py`, … | Substantial, measurement-level | Many sources validated for coverage. Publication-time evidence is mostly missing; FRED/ALFRED is on a permissions hold; post-2023 data are separated by convention only [D]. |
| Legacy studies | `research_*.py`, protocols, registry | Closed | Frozen history. Their statistics are not reused by the lab. `research_gate.py` and `research_oi_gate.py` are superseded in purpose by the lab benchmark. Keep, do not extend. |
| Prospective journals | `buy_journal.py`, `risk_journal.py` | Operating, frozen | Independent of the lab and must stay so. Their issue–anchor–settle pattern is the model for the lab's prospective level. |

Documentation drift found [V]: `lab/__init__.py` points to `docs/lab/README.md`, which does not
exist; `HANDOFF.md` and `WORKSTREAMS.md` quote older test counts.

### 2.3 Probe results

All probes use the unmodified core at B0. Simulation counts are given with each probe; 95%
Wilson intervals for every rate are in `probes_result.json`.

**A. Price-derived rules on worlds where returns are unpredictable** (`null_garch`, 3 000
simulations per cell, the batch-means t-test the engine uses, nominal 5% in each tail).

| Rule | Rows | Horizon | Mean t | Rejected as favourable | Rejected as unfavourable |
|---|---|---|---|---|---|
| Dip: close in lowest quarter of 365-bar range | 2 500 | 28 | +0.39 | 11.0% | 2.3% |
| | 700 | 28 | +0.89 | 11.7% | 0.6% |
| | 700 | 90 | +1.08 | 18.7% | 0.4% |
| Dip: 30-bar return below −15% | 2 500 | 90 | +0.27 | 9.3% | 2.9% |
| Trend: close above its 200-bar mean | 2 500 | 28 | −0.29 | 2.3% | 8.8% |
| | 700 | 90 | −0.80 | 0.8% | 14.1% |
| Momentum: 90-bar return positive | 2 500 | 28 | −0.23 | 2.9% | 8.4% |
| | 700 | 90 | −0.60 | 1.1% | 11.4% |

The Gaussian world gives the same picture. Two-sided rejection stays at 5–9%, which hides the
problem: probability mass moves from one tail to the other. Cause, by derivation and consistent
with every measured sign: positions are centred by their full-sample mean, and for a rule
driven by past returns that mean is correlated with the sample's total return. It is the
finite-sample bias of predictive regressions with return-driven regressors, which
`SCIENTIFIC_RATIONALE.md` §4 item 1 names and item 7 marks as unmeasured for price-derived
features. The effect: mean reversion looks real, trend following looks harmful, and the
distortion grows as the sample shrinks.

**B. Slow regimes and level rules** (2 500 rows, expected return switching ±0.3% a day, 900
simulations per cell; "level" is a 48-configuration family of raw-level, 365-bar z-score and
730-bar rank rules on six features unrelated to returns).

| Mean regime length | Feature persistence | Lab grid, any false at 5% | Level family, any false at 5% / 10% | One level test at 5% |
|---|---|---|---|---|
| 100 | 0.9 | 4.8% | 7.0% / 14.3% | 4.7% |
| 400 | 0.98 | 5.3% | 13.6% / 22.1% | 7.6% |
| 400 | 0.995 | 5.9% | 29.9% / 41.8% | 13.7% |
| 700 | 0.995 | 6.8% | 30.8% / 42.7% | 15.7% |
| 700 | 0.999 | 5.2% | 40.3% / 52.4% | 16.4% |
| 700, no drift | 0.999 | 5.8% | 5.3% / 10.4% | 4.0% |
| 700, 4 000 rows | 0.995 | 4.3% | 26.4% / 39.9% | 16.8% |

Persistence alone is harmless and drift alone is harmless; together they are not, and more rows
do not help because the effective sample is the number of regimes.

**C. Post-hoc "fixed" family** (300 null worlds). A wide look in an `adaptive` family, then a
new `fixed` family declared from its best members: promoted to E2 in 99.0% (best one), 91.7%
(best three), 80.7% (best five). Honest full family: 7.3%.

**D. Missing price bar.** One NaN close in 3 200: 3 109 of 3 109 inference terms become NaN;
recorded t = 0, p = 1, verdict `inconclusive`. With the complete price the same trial had
t = 1.90.

**E. Power** (planted linear effect, 600 simulations per cell).

| Daily signal-to-noise | Ideal timing Sharpe per year | One prespecified one-sided test, 2 500 / 4 000 rows | Search of 102 promotes a true rule, 2 500 / 4 000 rows |
|---|---|---|---|
| 0.02 | 0.38 | 12.7% / 15.2% | 2.8% / 4.2% |
| 0.03 | 0.57 | 17.8% / 21.3% | 6.0% / 9.2% |
| 0.06 | 1.15 | 37.0% / 49.0% | 23.3% / 42.7% |

"Ideal timing Sharpe" is the Sharpe ratio of a position proportional to the true signal; any
tested rule captures less. Whether effects of any of these sizes exist in the Bitcoin market is
unknown [U].

### 2.4 What is sound and should be kept

- Specs as data, validated strictly, with separate identities for document, computation and
  trial [V].
- Reserve-before-compute ledger with replay, torn-tail recovery and duplicate accounting [V].
- Physical truncation of snapshots as the meaning of "protected" [V].
- Method admission by measurement, and the benchmark as the instrument for it [D]. This review
  used exactly that principle to find the problems above.
- The per-bar rewriting of overlapping horizons [D]. It solves the overlap problem; it does not
  solve centring bias or regime dependence, which are separate.
- Grading historical reserve results below prospective ones, and refusing significance language
  for exploratory trials.

---

## 3. Foundational decisions

Each of these must be settled before the components that depend on it are built. "Science"
means a strong-model assignment produces the evidence and a recommendation; "owner" means the
owner chooses.

| # | Decision | Why it comes first | Settled by | Blocks |
|---|---|---|---|---|
| FD-1 | **Inference core.** Which statistic, centring, batch design and null model are admitted for which feature class, target, horizon and sample size. | Probes A, B and D. Promotion, reserve verdicts, `bounded_null` memory entries and every benchmark number depend on it. | STAT-01, checked blind by VAL-01 | Everything that produces evidence |
| FD-2 | **Estimands for investor decisions.** How "buy now, wait, buy part" and "how much to deploy in a deep decline" become contract objects, and which quantities are primary. | `timing_cov` measures skill against matched exposure, not value against the owner's default. | DEC-01; owner supplies or declines parameters | Contract v2, level 4, reporting |
| FD-3 | **Unit of multiplicity above the family.** How selection across families, campaigns and time is accounted, and what a `fixed` family must prove. | Probe C. Without it E2 and R1 mean less than the policy says. | MEM-01 (records and enforcement), SEARCH-01 (statistics) | Generators, adaptive search, orchestration |
| FD-4 | **Point-in-time data model.** Constant lag per column versus a bitemporal store with as-of materialisation. | A constant lag cannot express release calendars or revisions. Every real snapshot depends on it. | DATA-01 | Real-data adapters, first real campaign |
| FD-5 | **Contract v2 scope.** Targets, positions, policies, multi-dataset inputs, plugin hardening. | Contract fields are append-only; a wrong early addition is permanent. | CORE-02, from FD-1, FD-2, FD-4 | Generators at scale, orchestration |
| FD-6 | **What may be claimed, given power.** The claim ceiling for return-timing findings and the role of risk targets. | Probe E. It determines what the lab optimises for. | This plan proposes (§4.10); CONF-01 quantifies; owner accepts | Confirmation design, owner expectations |
| FD-7 | **Evidence zones.** Reserve boundary, generations, and the treatment of data domains that exist only after 2024. | Irreversible in one direction. Fixes which rows any real snapshot may contain. | Owner, after CONF-01 reports reserve economics | First real snapshot |
| FD-8 | **Benchmark realism and its governance.** Which world families gate admission, who holds the protected key, how many protected evaluations a method may consume. | A method tuned on the worlds that judge it proves nothing. | BENCH-01; owner holds the key | Admission of any method, self-improvement |
| FD-9 | **Trust model for operating agents.** Tools, context, budgets and what an inexpensive model may see. | A generator that sees reserve-period summaries, or whose loop cannot be accounted for, invalidates grades. | MEM-01 (context firewall), GEN-01, ORCH-01; owner approves providers and budgets | Autonomous operation |
| FD-10 | **Policy.** Whether and when an amended v7 replaces v6. | v6 forbids broad factor screens and autonomous discovery on real data. | Owner, not before gate G3 (§8) | Any real-outcome exploration |

Order of resolution: FD-1 and FD-3 first (they are defects in what exists), FD-2 and FD-4 in
parallel (they are missing foundations), then FD-5, which consumes all four. FD-6 to FD-10 are
needed before real data, not before synthetic development.

---

## 4. Target research system

Everything in this section is a proposal [P] unless labelled otherwise.

### 4.0 Shape

Three rules organise the design.

1. **Code computes, models propose.** Generators of any kind emit data that a protected core
   validates, executes, records and grades. This is the existing principle and it is right.
2. **Every claim has a measured error rate on worlds where the truth is known, for the class of
   hypothesis it belongs to.** Admission is per cell of an explicit matrix (feature class ×
   target × horizon × sample size), not per method name.
3. **The lab's whole process is measured, not only its tests.** Generator, search, promotion and
   reporting are run end to end on synthetic and decoy data, and the false-discovery rate of the
   process is an observed quantity.

```mermaid
flowchart TB
  subgraph TRUSTED["Trusted, owner side"]
    RAW[Raw captures, content-addressed] --> PIT[Bitemporal store]
    PIT --> SNAP[Snapshot builder: as-of panels, zone manifests]
    SNAP --> EXV[(Explore snapshots)]
    SNAP --> PRV[(Reserve and prospective snapshots)]
    KEY[Benchmark key, vault, anchors]
  end
  subgraph CORE["Protected core"]
    CONTRACT[Contract v2: specs, policies, targets]
    ENGINE[Engine: causal compute, truncation checks]
    INF[Inference registry and admissibility matrix]
    LEDGER[Ledger: trials, families, campaigns]
    EVAL[Evaluator: reserve and prospective]
  end
  subgraph OPT["Optimisable, untrusted"]
    GEN[Generators: programmatic, model-driven, language-model]
    SEARCH[Search procedures with declared spaces]
    ORCH[Orchestrator: campaigns, budgets, recovery]
  end
  subgraph META["Measurement of the lab itself"]
    WORLDS[Synthetic and decoy markets]
    TOUR[Whole-pipeline tournament, protected suite]
    METHODS[Methodology ledger]
  end
  MEM[Research memory: derived, exploration-safe]
  EXV --> ENGINE
  PRV --> EVAL
  GEN --> CONTRACT --> ENGINE --> INF --> LEDGER
  SEARCH --> GEN
  ORCH --> SEARCH
  LEDGER --> MEM --> GEN
  LEDGER --> EVAL
  WORLDS --> TOUR --> INF
  TOUR --> METHODS --> ORCH
  EVAL --> REPORT[Evidence map and decision sheet, graded]
  LEDGER --> REPORT
```

### 4.1 Historical data and point-in-time features

- **Raw layer.** Immutable source bytes addressed by SHA-256 with retrieval time, source URL and
  licence flag. The collectors and `data_catalog.py` already work this way [D].
- **Bitemporal store.** Every observation carries the time it describes and the time it became
  knowable. A revision is a new row, never an overwrite. Knowledge time is evidence-graded:
  `verified` (primary release timestamp or own capture), `assumed` (rule with a stated margin),
  `unknown`.
- **As-of materialisation.** A snapshot builder joins sources onto a decision calendar using only
  rows whose knowledge time is at or before each decision bar, without filling gaps, and emits a
  `lab.access.Dataset` whose columns carry lag 0 and the evidence grade. The constant-lag field
  remains for sources that truly have a constant lag.
- **Permissions.** A source registry records what each source may be used for. A source on hold
  (FRED/ALFRED today) cannot enter an exploration snapshot or a model context; the builder
  refuses it.
- **Own captures from now on.** History reconstructed later may be revised history. Values
  captured on the day are the only certain point-in-time record, and prospective evaluation uses
  those only.
- **Measurement before outcomes.** Each new panel gets a level 0 report (coverage, gaps,
  definition breaks, venue composition, revision frequency) before any spec may reference it.

Data need not be complete before the rest is built: the engine, benchmark and generators
develop on synthetic panels with the same interface. Late-starting series are part of the design:
a missing early history is NaN and the trial reports the usable sample.

### 4.2 Hypothesis generation and combination

A **hypothesis space** is a typed grammar: feature concept (mechanism group, source, definition)
× transform chain × condition × position rule × target × horizon. A **universe** is a finite,
enumerable subset of the grammar, declared with a hash before any member is computed.
Generators differ in how they choose universes, not in what they are allowed to emit:

- programmatic enumerators over the grammar (successors of `search.grid`);
- combination generators that build conditions and interactions from members of earlier
  universes;
- residual generators that look for structure left after declared controls;
- literature and human proposals, entered as specs with their origin recorded;
- language-model generators that propose *universes with a stated mechanism*, not single
  winners.

Mechanism groups follow policy v5: price and realised volatility; spot executed flow and ETF;
derivatives quantity and price of leverage; options; holders and supply; macro and events;
news. Dependence is counted per group, not per indicator.

### 4.3 Systematic exploration of large spaces

Computation is cheap and evidence is scarce, so the design spends computation to protect
evidence.

- **Compute whole universes.** A trial takes milliseconds. When the whole declared universe is
  computed, adaptivity inside it disappears as a statistical problem.
- **Power-first triage.** Before a universe runs, the minimum detectable effect for its size,
  horizon and usable sample is computed from the data's coverage alone, without outcomes.
  Universes that cannot detect an effect of a stated plausible size are recorded as untestable
  and not run. Probe E shows why: the critical value of a maximum grows slowly with universe
  size, but the baseline detectable effect is already large.
- **Pooled statistics for weak, dense effects.** A maximum over configurations finds one strong
  effect. A sum-type statistic over a mechanism group finds many weak ones. Both use the same
  null resampling; which one a universe uses is declared in advance.
- **Coverage map.** Research memory records which regions of the grammar have been searched, at
  what power, so the next universe goes where information is highest and not where a model's
  attention drifts.

### 4.4 Adaptive and model-driven research

Three admissible modes, in order of preference:

1. **Full-space accounting.** The search may visit configurations in any order; the adjustment
   covers the whole declared space, which is computed in full. Valid whatever the search does.
2. **Procedure-level calibration.** A deterministic search procedure whose decisions depend on
   the data only through statistics that can be recomputed under the null resampling is re-run
   under each resample. This covers successive halving, greedy forward selection and bandit
   allocation. [D] shows it works for a two-stage toy search.
3. **Internal validation split.** A search that cannot be re-run (a language model in the loop,
   a person) explores a discovery part of the exploration zone and submits a short frozen list
   to a validation part, where the list is a fixed family. Costs power; makes no assumption
   about the search.

A language model that knows market history carries selection that no split removes. Its
candidates keep the `llm` origin and its historical ceiling (R0) regardless of mode.

### 4.5 Statistical validity and multiple-testing control

- **Inference registry.** Each method is a named entry with its required inputs and an
  admissibility predicate. The engine consults a committed admissibility matrix; a trial whose
  cell is not admitted can be computed and recorded but cannot be promoted. This implements
  policy §5.6, which is currently prose.
- **Bias-free statistic for return-driven rules.** Candidates for STAT-01 to measure, not
  conclusions: causal (expanding) centring of positions and returns, a fixed design exposure,
  or a bias correction estimated under the null. The acceptance test is probe A returning
  nominal rates in both tails.
- **Levels of control.** Inside a universe: family-wise control by joint resampling, with strong
  control established or the claim limited to the global null. Across universes in a campaign:
  a declared alpha split or a hierarchical gate. Across campaigns and time: no exploratory
  control is claimed; error control sits at confirmation, where every test declares its level
  and levels add.
- **Estimates.** A promoted candidate reports a selection-corrected or shrunk effect and the
  measured positive predictive value of its grade for its cell, never the raw in-sample
  estimate.

### 4.6 Temporal dependence and changing regimes

- **Regime-robust inference.** Candidates: a batch-length ladder (the statistic must survive as
  batches lengthen toward regime scale), cycle-level clustering, residualising returns on a
  causal trend state so that a slow feature is tested for information beyond the price regime,
  and regime-preserving surrogates. Probe B is the acceptance test.
- **Effective sample is stated.** Every result carries the number of non-overlapping windows,
  on-episodes and distinct regimes, and a leave-one-regime-out range.
- **Instability is a result.** An effect that exists in one cycle is recorded as such. Break
  detection and recency of the last supporting evidence are part of the candidate record.
- **Decay.** A relationship that becomes known can weaken. Candidates are tracked forward from
  the freeze and their evidence is dated.

### 4.7 Experiment execution and reproducibility

Keep the present model: pure function of spec, snapshot hash and code fingerprint; reserved
before computed; replayable. Add: per-worker ledger shards with a deterministic merge; a job
queue with leases in place of the manual lock; resource accounting per campaign; pinned
environment recorded with each shard; explicit failure for non-finite inputs instead of silent
propagation; plugin hashes over the full source closure; truncation tests at random cut points
including the final rows.

### 4.8 Negative-result memory and redundancy prevention

Research memory is a **derived, rebuildable index over the ledger**, never a second source of
truth.

- **Null records** state what was excluded: concept, target, horizon, sample, interval, minimum
  detectable effect, code fingerprint and data-quality flags. "Not detected at low power" and
  "a useful effect is excluded" are different records and only the second discourages retries.
- **Behavioural fingerprints.** Two specs are near-duplicates when their position series
  correlate strongly on a reference panel, whatever their text. Clusters, not specs, are the
  unit for promotion, reserve budgets and the count of independent ideas.
- **Reopening** follows the conditions of proposed policy §10, checked by code where possible.
  A negative result produced by a code version later found defective is automatically
  reopenable. Probe D is the reason: a bug manufactures nulls.
- **Context packs** for generators are built only from exploration-zone records and contain no
  reserve verdicts or post-boundary summaries. A canary test enforces this.

### 4.9 Discovery of interactions

Interactions multiply the space and the present grid finds a planted one in about one search
in five even at a very large effect size [D]. The design:

- test an interaction as *incremental* to its main effects, so that a strong main effect is not
  counted again;
- search hierarchically: within and between mechanism groups first, then inside pairs whose
  marginal or group statistic justified it, with full-space accounting;
- allow fitted models (trees, boosted ensembles) only as hash-pinned plugins with walk-forward
  training and a resampling-based importance test, admitted per cell like any other method;
- benchmark on worlds with planted conditional and multiplicative effects of plausible size.

### 4.10 Investment decision evaluation and what may be claimed

- **Decision problems as contract objects.** A decision problem fixes a capital budget, a set
  of deployment schedules (all now, all at +k days, split, reserve retained), a deadline and a
  common terminal date. A policy maps the information state at origin to a schedule.
- **Two quantities, never merged.** *Skill*: does the policy's timing covary with the outcome
  beyond its average exposure. *Value against the owner's default*: terminal BTC and wealth
  against buying at once, including the cost of being out of a drifting market, fees and cash
  yield. For schedules that deploy fully by a deadline the value depends only on prices inside
  the deferral window, so "wait or buy" is a statement about the next *k*-day return. The
  second quantity depends on future drift, which history does not determine; it is reported as
  a break-even drift, not as a point estimate.
- **Path risk.** Drawdown of wealth, further decline after entry and time to recovery with
  censoring are reported as distributions over fixed illustrative fractions. No optimum is
  computed without owner tolerances.
- **Claim ceilings by question.**

  | Question | Independent evidence available | Ceiling |
  |---|---|---|
  | Risk state: volatility, drawdown probability, regime transition | Many, high signal-to-noise | Prospectively confirmable within months, scored with proper scoring rules against the RISK-journal references |
  | Timing at 1–4 weeks | Tens of non-overlapping windows per year | Exploratory candidates with shrunk estimates; prospective confirmation only for large effects or pooled candidate streams |
  | Trend confirmation and dips within trends | A few dozen episodes | Descriptive base rates and candidates; confirmation over years |
  | Deep drawdowns | A handful of episodes in the whole history | Descriptive only. No test has power; the lab says so. |

### 4.11 Protected confirmation and prospective validation

- **Freeze and anchor.** As designed: a frozen record whose hash is published before any
  confirmatory observation exists.
- **Prospective engine.** A generalisation of the journal pattern (issue before outcome, anchor,
  settle from own captures) for frozen candidates and decision policies. The BUY and RISK
  journals are not touched or absorbed.
- **Sequential design.** Planned looks with alpha spending first; anytime-valid processes after
  benchmark study. Each test states its minimum useful effect and power before it starts, and
  is not opened if power is inadequate.
- **Pooled candidate stream.** The primary prospective test of the *lab* is one preregistered
  test of a fixed-rule composite of all frozen candidates. It has more power than any single
  candidate and answers the question that matters first: does the process produce anything.
- **Reserve.** Used sparingly and preferably for pooled or batch checks. It detects selection
  noise and decay. It does not detect a point-in-time error, which repeats in the reserve; only
  own-captured prospective data does.
- **Evidence ladder with measured likelihood ratios.** Each grade carries the positive
  predictive value measured on the benchmark for its cell and effect-size prior, so a grade is
  a quantity and not a word.

### 4.12 Scientific benchmarking and synthetic markets

- **Market-like generators.** Long regimes, volatility clustering with long memory, jumps,
  leverage effect; features with realistic structure: price-derived, flow-like (contemporaneous
  feedback), leverage-like (responding to past returns), slow valuation-like, macro-like (step
  series with publication lags and revisions), sparse events, late-starting series, definition
  breaks.
- **Effect library at plausible sizes** (ideal Sharpe 0.2–1.0), conditional, decaying and
  regime-bound, together with **trap worlds** built to reproduce probes A and B. A benchmark
  that the present engine passes on the trap worlds is defective.
- **Decoys from real panels.** Real exploration-zone features with surrogate returns, and real
  returns with surrogate features. Null by construction, with the real dependence structure on
  one side. Needs owner approval because real exploration-zone data are involved (§10, O-7).
- **Whole-pipeline tournament.** A lab configuration (generator, search, promotion, reporting)
  is scored on false-candidate rate, true-discovery rate by effect size, calibration of
  reported effects and cost.
- **Admission is worst-case over world families**, not an average, and is repeated on a
  protected suite whose seeds derive from an owner key and whose evaluations are budgeted.

### 4.13 Autonomous improvement of methodology

A method change is an experiment on the lab and is treated like one.

- **Methodology ledger.** Every change to a generator, search procedure, allocation rule or
  threshold is a versioned record with a preregistered comparison.
- **Two-sided criterion.** No loss of size control in any admitted cell; a gain in discovery at
  plausible effect sizes or in cost.
- **Three holdouts.** Protected seeds; *world families* written by a blind party that method
  developers never see; and the forward record of the lab's own frozen candidates.
- **Scope.** Automated optimisation may change `optimizable_paths` only. The protected core,
  budgets, zones and the benchmark key change by reviewed human decision.
- **Decoy campaigns in operation.** The orchestrator periodically runs the full pipeline on
  decoy panels. Any discovery there is a counted false discovery. The ratio of decoy to real
  discoveries is a running estimate of the process's false-discovery rate that includes
  language-model behaviour, which no closed-form adjustment covers.

### 4.14 Agent orchestration, resource allocation and controlled tools

- **Developing agents and operating agents are different populations.** Fable workspaces and the
  coordinator build and review the lab. The operating lab runs code under an orchestrator and
  calls inexpensive models (DeepSeek) for bounded tasks through typed tools.
- **Operating roles.** Proposer (universes with mechanisms), critic (duplicates against memory,
  mechanism plausibility, data validity), analyst (notes on results, written to memory). The
  planner that allocates budget is code first; a model may advise.
- **Tools.** `memory.query`, `catalog.describe`, `spec.validate`, `universe.declare`,
  `universe.run`, `universe.evaluate`, `notes.append`, `budget.status`. No file, shell, network
  or raw-row access. Model output is schema-validated data and is never executed.
- **Budgets.** A campaign holds explicit budgets for compute, model tokens, trials, reserve
  queries and confirmation alpha. Reservation precedes spending, as in the existing provider
  transport [D].
- **Allocation.** Fixed proportional shares first. Result-dependent allocation is an adaptive
  procedure at campaign level and is declared as one.

### 4.15 Recovery

- The ledger is the source of truth; orchestrator state is rebuilt from it and from a campaign
  journal. Trial keys make re-execution idempotent [V].
- Leases with heartbeats replace the manual lock for workers; the evaluator stays single-writer.
- Budget exhaustion writes a pause record with the exact resumable frontier.
- Failures are classified (data, numeric, timeout, policy, provider) with bounded retries; a
  repeated numeric failure quarantines the universe instead of producing nulls.
- Fault injection (kill during write, torn ledger, malformed model output, provider outage,
  clock skew) is part of the acceptance test for autonomous operation.

### 4.16 Verdict on the existing foundation

| Part | Verdict |
|---|---|
| Contract, canonical hashing, identifiers | Keep. Extend to v2 additively. |
| Ledger | Keep. Add campaign level, shards and merge, family guard. |
| Zones and snapshots | Keep the mechanism. Revisit the boundary design (FD-7). Feed from the bitemporal store. |
| Per-bar series for overlap | Keep. |
| Full-sample centring in `tranche_weights` and `differential` | **Replace** or correct; biased for return-driven rules. |
| Batch means with 40 batches as the only design | **Extend**; invalid when dependence spans batches. |
| `sign_flip_max_t` | Keep as one admitted method for its measured cells; add pooled statistics. |
| Concept key | **Replace** by behavioural clusters; the present key is trivially evaded. |
| Promotion rule | Keep the structure. Enforce admission and the family guard. |
| Benchmark | Keep the harness idea. Parametrise it; add trap worlds, plausible effect sizes and the whole-pipeline tournament. |
| `search.grid` | Keep as a regression fixture. It is not a generator for real research. |
| Agent harness (`research_controller.py`) | Reuse transport, budget and validation patterns. Do not extend the three-call controller. |

---

## 5. Dependency graph

```mermaid
flowchart LR
  B1([B1: reviewed main with this plan])
  subgraph W1["Wave 1: start immediately"]
    STAT[STAT-01 inference validity]
    VAL1[VAL-01 blind attack on inference]
    BENCH[BENCH-01 markets and tournament]
    DEC[DEC-01 decision evaluation]
    DATA[DATA-01 point-in-time store]
    MEM[MEM-01 memory and search accounting]
    SEARCH[SEARCH-01 adaptive search calibration]
  end
  I1{{I1 integration, gate G1}}
  subgraph W2["Wave 2"]
    CORE[CORE-02 contract and engine v2]
    CONF[CONF-01 confirmation and evidence economics]
    GEN[GEN-01 generators and model protocol]
    VAL2[VAL-02 blind red team of the core]
  end
  I2{{I2 integration, gate G2}}
  subgraph W3["Wave 3"]
    ORCH[ORCH-01 orchestrator]
    METAT[META-01 methodology governance]
    VAL3[VAL-03 blind end-to-end audit]
  end
  G3{{G3 controlled real-data exploration}}
  G4{{G4 autonomous research}}
  G5{{G5 confirmatory and prospective claims}}
  B1 --> STAT & VAL1 & BENCH & DEC & DATA & MEM & SEARCH
  STAT & VAL1 & BENCH & DEC & DATA & MEM & SEARCH --> I1
  I1 --> CORE & CONF & GEN
  CORE --> VAL2
  CORE & CONF & GEN & VAL2 --> I2
  I2 --> ORCH & METAT
  I2 --> G3
  ORCH --> VAL3
  METAT --> VAL3
  VAL3 --> G4
  G3 --> G4
  CONF --> G5
  G4 --> G5
```

### 5.1 Critical path

`STAT-01 → I1 → CORE-02 → VAL-02 → I2 → ORCH-01 → VAL-03 → G4`

STAT-01 is the first link because every later component consumes its output: the engine patch,
the admissibility matrix, the benchmark cells, the power tables. If STAT-01 slips or its result
is disputed by VAL-01, nothing in wave 2 should start except GEN-01's work on the hypothesis
grammar. The data path (`DATA-01 → real adapters → measurement`) runs beside the critical path
and joins it at G3; it is not on it, which is why data acquisition need not finish first.

### 5.2 What is and is not parallel

| Relation | Tasks | Why |
|---|---|---|
| Independent | DATA-01 with every other wave 1 task; BENCH-01 with DEC-01; VAL-01 with everything | They share only interfaces that this plan freezes (§6) |
| Parallel across a fixed interface | STAT-01 ↔ SEARCH-01 (inference API); MEM-01 ↔ SEARCH-01 (ledger record kinds); STAT-01 ↔ BENCH-01 (world and procedure interfaces); DEC-01 ↔ STAT-01 (inference series) | Each side codes to the interface in §6 and neither edits the other's files |
| Must wait | CORE-02, CONF-01, GEN-01 (for I1); VAL-02 (for CORE-02); ORCH-01, META-01 (for I2); VAL-03 (for ORCH-01); all real-outcome work (for G3) | They consume results, not interfaces |
| Would produce incompatible designs if parallelised | Two designs of contract v2; two owners of ledger record kinds; two replacement inference cores; generators at scale before the universe and accounting model exists; an orchestrator before its tools exist | One owner each; see the ownership table |
| Would duplicate effort | A general audit by every worker; a second benchmark harness inside STAT-01; a second memory inside GEN-01 or ORCH-01 | Each assignment names what it must not rebuild |

### 5.3 Number of workspaces

| Wave | Assignments | Fresh workspaces needed | May continue in an existing workspace |
|---|---|---|---|
| 1 | STAT-01, VAL-01, BENCH-01, DEC-01, DATA-01, MEM-01, SEARCH-01 | 7 | — |
| 2 | CORE-02, CONF-01, GEN-01, VAL-02 | 1 (VAL-02, must be unexposed) | CONF-01 in the STAT-01 workspace; CORE-02 in the MEM-01 or DEC-01 workspace; GEN-01 in the SEARCH-01 workspace |
| 3 | ORCH-01, META-01, VAL-03 | 2 (ORCH-01, VAL-03) | META-01 in the BENCH-01 workspace |

Ten workspaces cover the plan if four first-wave workspaces have budget left for a second
assignment; fourteen if every assignment gets a fresh one. Blind validators are always fresh and
never receive another worker's conclusions. An eighth first-wave workspace is justified for one
thing only: starting the theory and simulation half of CONF-01 early (reserve economics and
power tables on the unmodified core), because the owner's zone decision waits for it. Beyond
that, more first-wave workers would have no stable interface to build on.

---

## 6. Shared interfaces and conflict prevention

### 6.1 Frozen interfaces for wave 1

| ID | Interface | Rule |
|---|---|---|
| ICD-A | `lab.access.Dataset`, `save`, `load`, `materialize`, the snapshot manifest | Frozen. DATA-01 emits it and proposes extensions in a document, not in `access.py`. |
| ICD-B | `engine.compute(n, ds)` result keys; `engine.differential(n, series) -> (values, gap, row0)`; `engine.family_matrix(specs, series) -> (D, gap)`; `evaluate.batches`, `batch_matrix`, `batch_means`, `sign_flip_t`, `sign_flip_max_t` | Signatures and present behaviour frozen until I1. New methods get new names. Only STAT-01 may patch these, in a separate final commit. |
| ICD-C | World interface: `make(kind, seed, n, **params) -> (Dataset, truth)` with `truth` containing at least `kind`, `beta`, `effect`, `sources` | New worlds live in new modules. `lab/worlds.py` and its `_STREAM` tuple are frozen in wave 1 so `benchmark_dev.json` stays reproducible. |
| ICD-D | Ledger record kinds | Existing kinds frozen. Reserved new kinds: MEM-01 owns `campaign_opened`, `family_closed`, `shard_merged`, `memory_note`; SEARCH-01 owns `procedure_declared`, `procedure_calibrated`; CONF-01 owns `confirmation_declared`, `prospective_issued`, `prospective_settled`. |
| ICD-E | Experiment contract v1 | Frozen until CORE-02. Proposed fields go under `extensions["<TASK-ID>"]`, which the engine ignores, and into a written proposal. |
| ICD-F | Benchmark procedure: `procedure(specs, series, ds, seed) -> {"promoted": bool[K], "p_adj": float[K]}`; pipeline run: `run(dataset, budget, seed) -> list of {compute_id, grade, claimed_effect}` | BENCH-01 owns the pipeline interface and publishes it in its first checkpoint. |

Random streams: `lab.worlds` seeds its generator with `[1, stream, seed]`. New modules seed with
`[namespace, stream, seed]`, namespace 101 STAT-01, 102 VAL-01, 103 BENCH-01, 104 DEC-01,
105 DATA-01, 106 SEARCH-01, 107 MEM-01, 108–120 reserved for later waves.

### 6.2 File ownership in wave 1

| Task | Creates and owns | May patch in a separate, final "core patch" commit | Must not touch |
|---|---|---|---|
| STAT-01 | `lab/inference.py`, `lab/stress_worlds.py`, `lab/sizemap.py`, `tests/test_lab_inference*.py`, `docs/lab/INFERENCE_VALIDITY.md`, `docs/lab/results/stat01/` | `lab/evaluate.py`, `lab/comparators.py`; in `lab/engine.py` only `tranche_weights`, `differential`, `trial_statistics`, `family_matrix` and the statistical lines of `reserve_check` | `Engine.open_family`, `run`, `decide`, `freeze`; `lab/spec.py`; ledger; benchmark |
| VAL-01 | `validation/val01/`, `docs/lab/reviews/VAL-01.md` | Nothing | All of `lab/` |
| BENCH-01 | `lab/markets/`, `lab/tournament.py`, `tests/test_lab_markets*.py`, `docs/lab/BENCHMARK_V2.md`, `docs/lab/results/bench01/` | Nothing | `lab/benchmark.py`, `lab/worlds.py`, `lab/evaluate.py`, `lab/engine.py` |
| DEC-01 | `lab/decision.py`, `tests/test_lab_decision*.py`, `docs/lab/DECISION_EVALUATION.md` | Nothing | `lab/spec.py`, `lab/engine.py`, `DECISION_PILOT.md`, journals |
| DATA-01 | `lab/pit/`, `tests/test_lab_pit*.py`, `docs/lab/PIT_DATA_MODEL.md` | Nothing | `lab/access.py`, collectors, `DATA.md` |
| MEM-01 | `lab/memory.py`, `lab/campaign.py`, `lab/ledger_merge.py`, `tests/test_lab_memory*.py`, `docs/lab/RESEARCH_MEMORY.md` | `lab/ledger.py` (`_index` and new queries), `Engine.open_family`, `Engine.decide`, `spec.concept_key`, `lab/ledger_tools.py` | Statistical functions of `engine.py`; `lab/evaluate.py` |
| SEARCH-01 | `lab/adaptive.py`, `lab/spaces.py`, `tests/test_lab_adaptive*.py`, `docs/lab/ADAPTIVE_SEARCH.md`, `docs/lab/results/search01/` | `lab/search.py` (optimisable) | `lab/evaluate.py`, `lab/engine.py`, ledger |

Coordinator only: `lab/policy.py` (`COMPUTE_PATH`), `lab/policy_v7_proposed.json`,
`docs/lab/HANDOFF.md`, `WORKSTREAMS.md`, `BENCHMARK.md`, `ARCHITECTURE.md`, `README.md`,
`ROADMAP.md`, `AGENTS.md`, `RESEARCH_POLICY*.md`, `RESEARCH_REGISTRY.json`, requirements files,
workflows. Each worker writes its own `docs/lab/handoffs/<TASK-ID>.md` instead.

### 6.3 Rules that prevent incompatible implementations

1. **New files first.** A task implements in files it owns. Changes to shared core files are a
   separate last commit, limited to the functions named above, so the coordinator can apply
   core patches in a fixed order: STAT-01, then MEM-01.
2. **Additive only.** No task removes or renames a function, record kind or contract field.
3. **No private copies.** A task that needs something another task owns imports it or states the
   need in its handoff. It does not reimplement it.
4. **Regression anchors.** Every branch must still pass the 50 lab tests and reproduce the demo
   output of §2.1 until its core patch commit, and must state what changes after it.
5. **Probes as shared tests.** `docs/lab/plan01/probes.py` is the common reference for the four
   defects. STAT-01 and MEM-01 turn their probes into permanent tests with expected values.
6. **Dependencies travel as exact SHAs.** A wave 2 task receives reviewed branches through the
   transport of `docs/HOPLITE_MULTI.md` and names the SHAs it built on in its report.

### 6.4 Rules common to every assignment

- English only. Single agent. No subagents, swarm or external model calls.
- Synthetic data only. No real market outcomes, no protected data, no paid API, no change to
  the monitoring system, the journals or any frozen protocol. Policy v7 stays inactive.
- No general audit of the project. Read the sections of this plan named in the assignment, the
  listed files and nothing more unless a concrete question requires it.
- One development branch per task, named `dev/<task-id-lowercase>`. The `main` branch of a
  workspace is never modified by the agent.
- **Checkpoints.** Commit after each milestone listed in the assignment. Keep
  `docs/lab/handoffs/<TASK-ID>.md` current with: completed, remaining, assumptions, exact
  commands and their results, open questions, and the next step in one paragraph. If the
  session is ending, stop feature work, bring that file up to date and commit. A partial result
  with an honest handoff is acceptable; a result marked complete that is not is a failure.
- **Final report.** Branch, base SHA, final SHA, dependency SHAs, what was verified and how,
  what was not verified, disagreements with this plan.
- Every measured rate carries its simulation count and a 95% interval. Results that feed tables
  are committed as JSON with a hash of the code that produced them. No tuning of a method on
  the seeds that then report its error rate.

---

## 7. Agent assignments

Each assignment is self-contained and inherits the common rules of §6.4. "B1" is the reviewed
official `main` that contains this plan (lab code identical to B0). "B2" and "B3" are `main`
after integrations I1 and I2. Wave 1 file ownership is in §6.2 and is not repeated.

### Wave 1 — start from B1, in parallel

#### STAT-01 — Inference validity map and corrected inference core

- **Objective.** Establish for which hypotheses the lab's statistics are valid, and replace or
  correct what is not. (1) Map size in both tails, and power, of the present statistic over
  feature class (exogenous at persistence 0.5–0.999; same-day feedback; price-derived trend,
  momentum, dip and valuation-like ratios; volatility-linked) × horizon (7, 28, 56, 90) × rows
  (700, 1 200, 2 500, 4 000) × null (independent, GARCH, autocorrelated returns, regime drift of
  mean length 100, 400, 700, 1 400). (2) Design and measure corrections: causal centring of
  positions and returns or an equivalent bias-free statistic; batch designs robust to
  dependence longer than a batch; a test of slow features for information beyond the price
  regime; strong control for the family test; a pooled statistic for weak dense effects.
  (3) Measure or explicitly exclude `forward_min_return`, `linear_wf`, the controls baseline
  and conditional rules. (4) Make missing price bars explicit. (5) Explain or bound the
  half-point excess of the family test and check the one-sided 5% use of the batch t-test for
  4–40 batches of unequal variance.
- **Why a strong model.** It requires deriving finite-sample biases, inventing and comparing
  statistics under a size–power trade-off, and the discipline not to tune on the seeds that
  report the result.
- **Inputs.** B1. Read §2.3, §4.5, §4.6 of this plan; `lab/evaluate.py`, `lab/engine.py`,
  `lab/comparators.py`, `lab/benchmark.py`, `lab/worlds.py`; `SCIENTIFIC_RATIONALE.md`,
  `BENCHMARK.md`; `docs/lab/plan01/probes.py`.
- **Interfaces.** Preserves ICD-B until its core patch commit. Defines the inference registry
  (`lab/inference.py`: name → callable, required inputs, admissibility predicate) and the
  format of `admissibility.json` (cell → method → status, rates, simulations, seeds).
- **Exclusions.** No benchmark harness beyond a size-map runner; no market realism work
  (BENCH-01); no decision metrics (DEC-01); no adaptive search (SEARCH-01); no tuning to
  rescue a method.
- **Deliverables.** Size and power map of the present core (JSON and tables); the chosen
  design with measured alternatives, including rejected ones; `admissibility.json`; a core
  patch commit; tests; `docs/lab/INFERENCE_VALIDITY.md`.
- **Scientific acceptance.** (a) Probes A, B and D are reproduced on the unmodified core
  within Monte Carlo error before anything is changed. (b) For every admitted cell, the
  rejection rate in each tail and the family any-false rate have a 95% upper bound at or below
  1.5 × nominal on at least 2 000 reporting simulations, and the mean null t-statistic is
  within ±0.1. (c) Every cell of probes A and B is either admitted under (b) or marked not
  admitted with a predicate the engine can evaluate. (d) Power at daily signal-to-noise 0.06
  and 0.12 on the committed worlds is at least 90% of the present method's, or the loss is
  quantified and argued. (e) One missing price bar changes a trial only locally or fails it
  loudly. (f) Tuning seeds and reporting seeds are disjoint and listed.
- **Verification.** `python -m unittest discover -s tests -p 'test_lab_*.py'`;
  `python -m lab.sizemap --suite report --out docs/lab/results/stat01/report.json`;
  `python docs/lab/plan01/probes.py A B D` before and after the core patch, both outputs
  committed.
- **Integration conflicts.** `lab/engine.py` with MEM-01 (different functions; STAT-01 is
  applied first). The compute fingerprint changes, so the coordinator regenerates
  `benchmark_dev.json`. SEARCH-01 and BENCH-01 call the frozen signatures.
- **Checkpoints.** M1 diagnosis reproduced and present-core map committed. M2 candidates
  measured on tuning seeds. M3 design chosen, reporting-seed results and matrix committed.
  M4 core patch and tests. M1 alone is a usable deliverable; after M2 a successor can finish
  from the handoff without repeating simulations.

#### VAL-01 — Blind adversarial review of the inference layer

- **Objective.** Independently attack the present inference and report where it fails. Blind
  means: never sees STAT-01's branch, design or results. (1) Re-implement the per-bar series,
  batch-means test and sign-flip maximum from their written definitions without importing
  `lab.evaluate` or `lab.engine`, and compare with the lab on fixed inputs. (2) Confirm or
  refute probes A–E with independent code. (3) Search for further null worlds in which the
  lab rejects at more than 1.5 × nominal: skewed and jumpy returns, very heavy tails, long
  memory in volatility, calendar effects, decision steps above one, rare on-states, block
  missingness, deterministic trends in features, volatility breaks, mixed one- and two-sided
  families, short samples. (4) Probe the unmeasured paths: `forward_min_return`, `linear_wf`,
  the controls baseline, plugins.
- **Why a strong model.** Constructing plausible counterexamples to a statistical procedure is
  open-ended reasoning, and an independent implementation is the only check on a shared
  misunderstanding.
- **Inputs.** B1 only. Read §2.3 of this plan, `CONTRACT_AND_LEDGER.md` §1,
  `SCIENTIFIC_RATIONALE.md`, `BENCHMARK.md`, then the code.
- **Interfaces.** Defines a failure-world record: generator, parameters, seeds, measured
  rates, mechanism, plausibility for Bitcoin. Uses namespace 102.
- **Exclusions.** Designs no replacement method. Edits nothing in `lab/`.
- **Deliverables.** `validation/val01/` with the independent implementation and generators;
  `docs/lab/reviews/VAL-01.md` with a ranked list of failures, a list of attack classes that
  found nothing, and the verdict on each probe of this plan.
- **Scientific acceptance.** Independent and lab statistics agree to 1e-9 on at least three
  fixed inputs, or the discrepancy is explained. Each reported failure has at least 2 000
  simulations, an interval that excludes 1.5 × nominal, a minimal reproduction and a stated
  mechanism. The coverage table lists every attack class tried.
- **Verification.** `python validation/val01/run.py --all --out validation/val01/result.json`
  reproduces every number in the report.
- **Integration conflicts.** None. After I1 the coordinator runs VAL-01's failure worlds
  against the STAT-01 core; unresolved failures block G1.
- **Checkpoints.** M1 independent implementation and probe verdicts. M2 first failure class.
  M3 full report. Each failure is committed when found.

#### BENCH-01 — Market-like synthetic worlds and whole-pipeline tournament

- **Objective.** Build the instrument that judges the lab. (1) Generators with long regimes,
  long-memory volatility, jumps and leverage effect, and with feature classes that mirror real
  panels: price-derived, flow-like, leverage-like, slow valuation-like, macro-like with
  publication lags and revisions, sparse events, late-starting series, definition breaks.
  (2) A planted-effect library specified in ideal Sharpe ratio (0.2–1.0): linear, threshold,
  conditional, interaction, decaying, single-regime. (3) Trap worlds that reproduce probes A
  and B. (4) Decoy construction for any `Dataset`: surrogate returns for given features,
  surrogate features for given returns. (5) A tournament that scores a whole pipeline:
  false-candidate rate, true-discovery rate by effect size, calibration of reported effects,
  cost. (6) Governance: protected seeds from an owner key, a budget of protected evaluations
  per method version, aggregates only, and a protocol for world families written by a blind
  party.
- **Why a strong model.** A benchmark that flatters the method is worse than none. Deciding
  what must be realistic, and building worlds meant to break the lab, is judgment.
- **Inputs.** B1. Read §2.3, §4.12, §4.13; `lab/worlds.py`, `lab/benchmark.py`,
  `BENCHMARK.md`.
- **Interfaces.** Implements ICD-C in `lab/markets/`; defines ICD-F and publishes it in the
  first checkpoint; namespace 103. Defines the parameter file a later calibration to
  exploration-zone stylized facts would fill.
- **Exclusions.** No change to `lab/benchmark.py` or `lab/worlds.py`. No new inference method.
  No real data: every stylized-fact target is labelled an assumption with its source or
  reasoning.
- **Deliverables.** `lab/markets/`, `lab/tournament.py`, tests, `docs/lab/BENCHMARK_V2.md`,
  committed development results.
- **Scientific acceptance.** (a) The present engine fails the trap cells at rates consistent
  with probes A and B: the benchmark detects known defects. (b) On cells equivalent to the
  committed benchmark the present engine reproduces its documented rates. (c) Generated paths
  meet each stated stylized-fact target within a tested tolerance. (d) The realised strength
  of every planted effect is verified by an oracle rule. (e) Tournament scores carry
  intervals and are deterministic in the seed. (f) The compute cost of a full development
  run is stated.
- **Verification.** Tests; `python -m lab.tournament --suite dev --pipeline baseline --out …`
  reproduces the committed tables.
- **Integration conflicts.** STAT-01 also writes stress nulls. At I1 the coordinator registers
  both sets as tournament cells; BENCH-01 does not import `lab/stress_worlds.py`.
- **Checkpoints.** M1 interface document and trap worlds. M2 generators with stylized-fact
  tests. M3 effect library and tournament. M4 governance document.

#### DEC-01 — Evaluation of investment decisions

- **Objective.** Make the owner's questions computable without inventing preferences.
  (1) Formalise a decision problem (budget, schedules, deadline, common terminal date, fees,
  cash yield) and a policy (information state → schedule). (2) Derive and test the
  identities: value of deferral as a function of prices in the deferral window; relation of
  policy value to timing covariance, average exposure and drift. (3) Define three reported
  quantities: skill, value against a stated default with break-even drift, path risk.
  (4) Treat D2 (deployment in deep declines) and D3 (credibility of recovery or regime
  change) as distribution and risk-forecast problems with proper scoring rules. (5) State for
  each estimand which inference series it yields. (6) Quantify the claim ceilings of §4.10:
  episodes available and power on market-like synthetic worlds. (7) Propose contract v2
  objects for decision problems and graded positions.
- **Why a strong model.** The step from "a forecast" to "a better purchase decision" is where
  the earlier studies stalled; it needs careful definitions and resistance to supplying
  missing owner parameters.
- **Inputs.** B1. Read §4.10; `RESEARCH_POLICY.md` (decisions D1–D3, v4, v6), `DECISION_PILOT.md`,
  `CONTRACT_AND_LEDGER.md` §1, `lab/engine.py` (`compute`, `tranche_weights`,
  `trial_statistics`).
- **Interfaces.** Uses ICD-B for inference. Puts proposed fields under
  `extensions["DEC-01"]`. Defines the decision-problem schema that CORE-02 adopts.
- **Exclusions.** No real prices. No owner tolerance, optimum fraction or utility function. No
  change to DECISION-PILOT-v1 or the journals. No new inference method.
- **Deliverables.** `lab/decision.py`, tests, `docs/lab/DECISION_EVALUATION.md` including the
  contract proposal and the claim-ceiling tables.
- **Scientific acceptance.** (a) The identities hold exactly in tests. (b) The v1 pilot
  arithmetic is reproduced exactly on synthetic prices. (c) On null worlds skill is zero and
  value against "buy at once" equals minus the drift cost, within Monte Carlo error. (d) On
  planted worlds the planted value is recovered. (e) Every parameter grid is labelled
  illustrative. (f) The document states plainly which questions cannot be tested and why.
- **Verification.** Tests; `python -m lab.decision --selfcheck`.
- **Integration conflicts.** Overlap with STAT-01 on path-dependent targets: DEC-01 defines
  estimands and series, STAT-01 decides their admissibility.
- **Checkpoints.** M1 definitions and identities with tests. M2 evaluation on synthetic worlds.
  M3 claim ceilings and contract proposal.

#### DATA-01 — Point-in-time store and snapshot builder

- **Objective.** Give the lab a data model in which lookahead through data is structurally
  impossible. (1) A bitemporal schema (what a value describes, when it became knowable,
  evidence grade, source, licence flag, definition version) on plain files. (2) As-of
  materialisation onto a decision calendar across frequencies, with no filling. (3) Snapshot
  builder that emits `lab.access.Dataset` with zone manifests, including manifests per data
  domain. (4) A source permission registry enforced at build time. (5) Level 0 measurement
  reports without outcomes. (6) An adapter interface so that routine adapters for existing
  archives can be written by the coordinator.
- **Why a strong model.** Revisions, irregular calendars, late-starting and redefined series
  interact in ways that produce silent leaks; the design must make them impossible rather
  than tested for.
- **Inputs.** B1. Read §4.1; `lab/access.py`, `EVIDENCE_PROTECTION.md`,
  `docs/DATA_CATALOG.md`, the summary sections of `DATA.md`, one collector as an example
  (`collect_treasury.py`).
- **Interfaces.** Emits ICD-A unchanged. Proposes its extension in writing. Namespace 105.
- **Exclusions.** No download, no real file, no collector change, no new service or
  background process, no outcome statistic.
- **Deliverables.** `lab/pit/`, tests on synthetic fixtures with planted revisions and release
  calendars, `docs/lab/PIT_DATA_MODEL.md`, the adapter specification.
- **Scientific acceptance.** (a) Property test: for random cut times, a snapshot built from
  data truncated at the cut equals the full snapshot up to the cut. (b) On a fixture with
  revisions, a naive latest-value panel and the as-of panel differ and only the as-of panel
  passes (a). (c) A restricted source cannot enter an exploration snapshot. (d) Snapshot
  hashes are identical across operating systems. (e) Gaps and late starts remain NaN.
  (f) The measurement report contains no forward-looking quantity.
- **Verification.** Tests; `python -m lab.pit.selfcheck`.
- **Integration conflicts.** None in wave 1. CORE-02 applies the ICD-A extension.
- **Checkpoints.** M1 schema and as-of join with property tests. M2 builder, zones,
  permissions. M3 measurement report and adapter specification.

#### MEM-01 — Research memory, family guard, campaign accounting, ledger merge

- **Objective.** Make the record of what was tried complete, queryable and impossible to
  game by re-declaration. (1) Close probe C: a `fixed` family none of whose members may have
  a prior outcome on the same snapshot, or else it is graded as adaptive. (2) A campaign
  level above families with budgets and an exposure index (which concepts and periods have
  been looked at, how often). (3) Behavioural fingerprints and clusters to replace the
  concept key for promotion and reserve budgets. (4) Null records that separate "excluded"
  from "not detected", carry code and data-quality provenance and reopen automatically when
  the code that produced them is superseded for cause. (5) Deterministic merge of per-worker
  ledger shards, with reserve budgets held only by the single evaluator ledger. (6) Context
  packs for generators that provably contain nothing from protected zones.
- **Why a strong model.** The accounting model defines what E2 and R1 mean. Getting it subtly
  wrong, as the present concept key and family rule did, is invisible in tests.
- **Inputs.** B1. Read §2.3 C, §4.8, §4.3; `lab/ledger.py`, `lab/ledger_tools.py`,
  `lab/spec.py` (identifiers), `lab/engine.py` (`Engine` methods),
  `CONTRACT_AND_LEDGER.md`, `EVIDENCE_PROTECTION.md` §5.
- **Interfaces.** Owns the record kinds reserved for it in ICD-D and their schemas. Defines the
  memory query API that generators and the orchestrator use. Namespace 107.
- **Exclusions.** No statistics of adaptive search (SEARCH-01). No change to statistical
  functions. No language-model call. No database service.
- **Deliverables.** `lab/memory.py`, `lab/campaign.py`, `lab/ledger_merge.py`, a core patch
  commit, tests, `docs/lab/RESEARCH_MEMORY.md`.
- **Scientific acceptance.** (a) Probe C promotes no more often than the honest full family.
  (b) Adding a vacuous condition or control to a spec does not create a new cluster or a new
  reserve budget. (c) Merge is deterministic, independent of shard order, idempotent, and
  reports conflicting results for one trial key. (d) A reserve budget cannot be spent twice
  through shards. (e) On synthetic spec sets with known duplicates, cluster precision and
  recall are reported. (f) A canary value planted in reserve-zone records never appears in a
  context pack.
- **Verification.** Tests; `python docs/lab/plan01/probes.py C` before and after the core
  patch.
- **Integration conflicts.** `lab/engine.py` with STAT-01 (applied second). Record schemas
  with SEARCH-01: MEM-01 stores `procedure_declared` bodies opaquely.
- **Checkpoints.** M1 family guard and probe C test. M2 campaign level and merge. M3
  fingerprints and null records. M4 context packs.

#### SEARCH-01 — Search over declared spaces with valid selection accounting

- **Objective.** Turn the adaptive-search demonstration into machinery and guidance.
  (1) A space description (`lab/spaces.py`): enumerable universes over the grammar of §4.2
  with a hash. (2) The three modes of §4.4 as reusable code: full-space accounting,
  procedure-level calibration for statistic-closed procedures (successive halving, greedy
  forward selection, bandit allocation), internal validation split. (3) Measured size and
  power of each mode. (4) Max-type against sum-type statistics on sparse-strong and
  dense-weak worlds. (5) A table of universe size against minimum detectable effect, and a
  compute cost model (trials per second), to decide when computing a whole universe is
  preferable to searching it. (6) What can and cannot be claimed for a search with a language
  model in the loop.
- **Why a strong model.** Selective inference under adaptivity is the subtlest part of the
  lab, and the answer shapes how every generator is allowed to work.
- **Inputs.** B1. Read §4.3, §4.4, §4.9; `lab/benchmark.py` (`adaptive_world`),
  `lab/evaluate.py`, `lab/search.py`, `SCIENTIFIC_RATIONALE.md` D4–D5, `BENCHMARK.md` §3.4.
- **Interfaces.** Calls ICD-B only. Owns `procedure_declared` and `procedure_calibrated`
  bodies. Namespace 106. Measures only on cells where the present inference is known to be
  valid (exogenous, quickly standardised features), so that its results survive STAT-01.
- **Exclusions.** No change to inference functions. No language-model call. No ledger change.
  No hypothesis content for real markets.
- **Deliverables.** `lab/spaces.py`, `lab/adaptive.py`, tests, `docs/lab/ADAPTIVE_SEARCH.md`,
  committed results.
- **Scientific acceptance.** (a) Each mode holds its family-wise level on null worlds with a
  95% upper bound at or below 1.5 × nominal over at least 2 000 searches. (b) The naive
  visited-only adjustment is shown to fail on the same searches. (c) Power is compared at
  equal compute against the fixed grid. (d) The size–effect table is reproduced by a
  command. (e) The recommendation for model-in-the-loop search follows from measurements
  and states its residual assumptions.
- **Verification.** Tests; `python -m lab.adaptive --report --out docs/lab/results/search01/report.json`.
- **Integration conflicts.** If STAT-01 changes how batches are formed, SEARCH-01's resampling
  wrapper is adapted at I1; its logic is independent of that choice.
- **Checkpoints.** M1 spaces and full-space mode. M2 procedure-level calibration. M3
  validation split and pooled statistics. M4 guidance tables.

### Wave 2 — start from B2 after integration I1

#### CORE-02 — Contract v2 and engine v2

- **Objective.** Merge the accepted wave 1 results into one coherent protected core.
  (1) Contract v2, additive: decision problems and graded positions (from DEC-01); targets
  for forward maximum drawdown, realised volatility and probability or quantile forecasts
  scored by proper rules; transforms for exponentially weighted moments, drawdown from a
  running high, time since an event, and ratios or spreads of two columns; as-of inputs (from
  DATA-01); declared search modes (from SEARCH-01); campaign references (from MEM-01).
  (2) Method admission enforced in `decide` from `admissibility.json`. (3) Plugin hardening:
  hash over the full source closure, truncation at random cuts including the final rows, no
  runtime mutation of the registry. (4) The stated sign of a hypothesis becomes part of the
  declared universe. (5) Explicit handling of non-finite values on every path.
- **Why a strong model.** Contract fields and record kinds are permanent, and causal
  correctness of new transforms and targets cannot be established by tests alone.
- **Inputs.** B2 and the accepted SHAs of STAT-01, DEC-01, DATA-01, MEM-01, SEARCH-01; the
  VAL-01 report.
- **Owns.** `lab/spec.py`, `lab/features.py`, `lab/engine.py`, `lab/access.py`,
  `docs/lab/CONTRACT_AND_LEDGER.md` (v2 edition), tests. Sole owner of these files in wave 2.
- **Interfaces.** Defines contract v2 and engine v2. Keeps contract v1 specs readable.
- **Exclusions.** No new inference method, generator or orchestrator. No real data.
- **Deliverables.** Contract v2 specification and validator, engine v2, migration notes,
  proposal for `COMPUTE_PATH` and `protected_paths`, tests.
- **Scientific acceptance.** (a) Both example specs and the 102 grid specs validate under v2
  and give statistics identical to B2. (b) Every new transform passes a truncation property
  test; every new target has a truth-known world and an admissibility status. (c) A test
  shows that promotion is impossible in a cell that is not admitted. (d) A changed callee and
  a lookahead confined to the final rows are both detected in plugins. (e) Probes A–D exist
  as permanent tests with fixed expected values and pass. (f) The BENCH-01 baseline
  tournament runs unchanged on v2.
- **Verification.** Full test suite; `python -m lab demo`; baseline tournament command.
- **Integration conflicts.** CONF-01 and GEN-01 run in parallel and must not edit core files;
  they request hooks in their handoffs.
- **Checkpoints.** M1 contract v2 document and validator. M2 transforms and targets. M3
  admission and plugin hardening. M4 migration and regression.

#### CONF-01 — Confirmation, prospective validation and evidence economics

- **Objective.** Define what the lab can ever confirm and build the machinery for it.
  (1) Power and duration tables for the owner's horizons and plausible effect sizes, on a
  reserve of given length and on prospective data, for single candidates and pooled streams.
  (2) Reserve economics: information per query, verdict coarseness, pooled against
  per-candidate use, generation length, and data domains that exist only after 2024, ending
  in a quantified recommendation for decision FD-7. (3) Sequential designs: alpha spending,
  then anytime-valid processes measured on heavy-tailed and regime worlds.
  (4) Selection-corrected or shrunk estimates for promoted candidates. (5) The evidence
  ladder: likelihood ratio and positive predictive value of each grade under stated priors.
  (6) A prospective engine (issue, anchor, settle from own captures) for candidates, decision
  policies and risk forecasts, exercised on synthetic streams. (7) The risk-forecast track:
  scoring against simple reference models.
- **Why a strong model.** Sequential inference under heavy tails, inference after selection,
  and stating honestly how little some designs can show.
- **Inputs.** B2 and the accepted SHAs of STAT-01, DEC-01, BENCH-01.
- **Owns.** `lab/confirm.py`, `lab/prospective.py`, `docs/lab/CONFIRMATION.md`,
  `docs/lab/results/conf01/`, tests. Owns the record kinds reserved for it in ICD-D.
- **Exclusions.** No reserve or prospective real data. No change to the BUY or RISK journals.
  No core file edits.
- **Scientific acceptance.** (a) Every sequential design holds its level under optional
  stopping on null worlds, including heavy tails and regime drift. (b) Power tables are
  reproduced by one command. (c) On tournament worlds, corrected estimates of true promoted
  candidates are centred near the truth and those of false ones near zero; both are measured.
  (d) The ladder table is given for priors of 1%, 5% and 20% true candidates. (e) The gain of
  the pooled stream over single candidates is measured. (f) The zone recommendation states
  its trade-offs in numbers. (g) A settled prospective record cannot be altered undetected,
  and settlement uses only data that became knowable after issue.
- **Checkpoints.** M1 power tables and reserve economics (this alone unblocks the owner's zone
  decision). M2 sequential designs. M3 estimates and ladder. M4 prospective engine.

#### GEN-01 — Hypothesis grammar, generators and the language-model protocol

- **Objective.** Give the lab something worth searching and a measured way to use inexpensive
  models. (1) The grammar and mechanism taxonomy as data, covering the owner's themes (trend
  confirmation, corrections within a trend, deep drawdowns, overheating, regime transition,
  risk) across data domains. (2) Programmatic universe generators, including combination,
  hierarchical interaction and residual generators. (3) The language-model protocol: context
  from MEM-01 packs, output schema (a universe with mechanism, expected sign and falsifier),
  validation, duplicate check, provenance. (4) A measurement harness on *semantic* synthetic
  worlds, which carry realistic names but a truth independent of real history, including
  worlds where the familiar story is false. It reports validity rate, duplicate rate,
  discovery per unit cost against the programmatic baseline, and the rate of proposals driven
  by prior belief instead of data. (5) Guidance on which model role is worth paying for.
- **Why a strong model.** Designing the hypothesis space and an honest test of whether a
  language model adds anything are open design problems.
- **Inputs.** B2 and the accepted SHAs of MEM-01, SEARCH-01, BENCH-01; the DEC-01 document.
  `research_provider.py` may be read for transport and budget patterns.
- **Owns.** `lab/grammar.py`, `lab/generators/`, `lab/llm_protocol.py`,
  `docs/lab/GENERATORS.md`, tests.
- **Exclusions.** No paid or live model call: a dry-run transport with recorded responses
  only; live runs are launched by the owner. No hypothesis is run on real data. No
  orchestrator. No core file edits.
- **Scientific acceptance.** (a) Every generated spec validates and every universe is
  enumerable and hashed. (b) Each owner theme has at least one universe with its minimum
  detectable effect stated. (c) The harness runs end to end on the dry-run transport and
  reports the four measures with intervals. (d) The canary test of MEM-01 passes through the
  protocol. (e) The semantic-world design is documented, including how names are decoupled
  from truth. (f) A cost model per thousand specs is given.
- **Checkpoints.** M1 grammar and programmatic generators. M2 protocol and dry-run harness.
  M3 semantic worlds and measures.

#### VAL-02 — Blind red team of the integrated core

- **Objective.** Break engine v2 before real data reach it. Starts when CORE-02 delivers, in a
  workspace that has seen no other task. Attacks: lookahead through data, plugin and target;
  zone escape; post-hoc families; cluster evasion; ledger tampering and merge inconsistency;
  admission bypass; non-finite propagation; replay mismatch; revision leaks in the
  point-in-time store; context-pack leaks. Statistical attacks on the admitted methods with
  world families written by VAL-02 itself; these become the first blind-authored holdout
  families for META-01.
- **Why a strong model.** Adversarial search over a system's assumptions.
- **Inputs.** B2 plus the CORE-02 SHA. Not the wave 1 reviews or handoffs.
- **Owns.** `validation/val02/`, `docs/lab/reviews/VAL-02.md`.
- **Exclusions.** Reports and reproductions only; no fixes in `lab/`.
- **Scientific acceptance.** An attack matrix with one result per attack; every success has a
  minimal reproduction and a severity; statistical failures meet the VAL-01 standard.
  No open critical finding is a condition of gate G2.
- **Checkpoints.** Each successful attack is committed when found.

### Wave 3 — start from B3 after integration I2

#### ORCH-01 — Orchestrator for autonomous campaigns

- **Objective.** Run campaigns without supervision and without the ability to do harm.
  A campaign state machine rebuilt from the ledger; the typed tool set of §4.14; budget
  reservation for compute, tokens, trials, reserve queries and alpha; worker leases; failure
  classification and bounded retries; pause and resume at budget exhaustion; decoy campaigns
  interleaved with real ones; a kill switch; a code planner whose allocation rule is a
  declared procedure. A job specification for the local Docker runner (the coordinator wires
  it).
- **Why a strong model.** Result-dependent allocation is itself adaptive selection, and the
  trust boundaries between model output, tools and budgets must hold under failure.
- **Inputs.** B3 and the accepted SHAs of CORE-02, GEN-01, CONF-01, MEM-01.
- **Owns.** `lab/orchestrator/`, `docs/lab/ORCHESTRATION.md`, tests.
- **Exclusions.** No live model call, no real data, no change to the runner's security
  settings, no new background service.
- **Scientific acceptance.** (a) Killed at random points in 200 synthetic campaigns, the final
  ledger holds the same trial keys and results as an uninterrupted run and no budget is spent
  twice. (b) A property test shows no budget can be exceeded. (c) Malformed or hostile model
  output is recorded and never executed. (d) Decoy discoveries are counted and reported.
  (e) On development tournament worlds the autonomous pipeline stays within its declared
  false-candidate bound. (f) No tool accepts a path, URL or command.
- **Checkpoints.** M1 state machine and budgets. M2 tools and dry-run agents. M3 fault
  injection. M4 tournament run.

#### META-01 — Methodology governance and tournament campaign

- **Objective.** Make improvement of the lab's own methods measurable and hard to fake.
  A methodology ledger; a preregistered comparison protocol with the two-sided criterion of
  §4.13; handling of blind-authored world families and the protected-suite budget; a
  development tournament comparing the baseline pipeline with the wave 2 pipeline; validation
  of decoys (does the decoy-based estimate track the true false-discovery proportion where
  the truth is known); a demonstration that a deliberately overfitted method is rejected.
- **Why a strong model.** Guarding against overfitting the benchmark is a design problem with
  no checklist.
- **Inputs.** B3 and the accepted SHAs of BENCH-01, CORE-02, GEN-01; the coordinator's
  aggregated results on VAL-02's world families, never their code.
- **Owns.** `lab/methodology.py`, `docs/lab/METHODOLOGY_GOVERNANCE.md`,
  `docs/lab/results/meta01/`.
- **Exclusions.** No access to the code of holdout world families or to protected seeds. No
  change to any protected path. No real data.
- **Scientific acceptance.** (a) The decoy estimate is within a stated tolerance of the true
  proportion on each world family, or its failure modes are documented. (b) An optimiser
  tuned on development worlds gains there and is rejected on holdout families. (c) A test
  shows that automated changes cannot reach protected paths. (d) Tournament tables are
  reproduced by one command.
- **Checkpoints.** M1 protocol and ledger. M2 tournament comparison. M3 decoy validation and
  overfitting trap.

#### VAL-03 — Blind end-to-end audit before autonomy

- **Objective.** In a fresh workspace, run the autonomous lab on world families of its own
  making, audit every claim in the reports against the ledger, feed hostile model output
  through the dry-run transport, attempt budget and tool evasion, and check that reports show
  denominators. Deliver a verdict for gate G4.
- **Why a strong model.** The last independent check before unsupervised operation has to
  find what three waves of developers and two earlier validators did not look for.
- **Inputs.** B3 plus the ORCH-01 and META-01 SHAs. No earlier reviews.
- **Exclusions.** Reports and reproductions only; no fixes in `lab/`. No live model call, no
  real data.
- **Owns.** `validation/val03/`, `docs/lab/reviews/VAL-03.md`.
- **Scientific acceptance.** As VAL-02; in addition, the measured false-candidate rate of the
  autonomous pipeline on VAL-03's own null worlds, with an interval.

### 7.1 Routine work for the coordinator or inexpensive models

| ID | Task | When | Notes |
|---|---|---|---|
| R-01 | Docker jobs: exploration (explore snapshot read-only, ledger folder, no network) and evaluator (plus protected folder and vault); test that the exploration container cannot list the protected path (was C1) | During wave 1 | Needs the lab dependencies in the local image |
| R-02 | Expose rows, horizons and family size in `lab.benchmark.run` without changing default results; run the missing configurations of `HANDOFF.md` §2 (was C9) | Parametrise immediately; spend the long runs after I1, on the merged core | Report, do not tune. Wave 1 branches do not edit `lab/benchmark.py`, so this merges cleanly |
| R-03 | Windows run of the lab tests and demo; compare the compute fingerprint with Linux (was C5) | Immediately | Owner machine |
| R-04 | Regression guard: lab tests in the local job; a small benchmark whenever a protected file changes (was C7) | After R-01 | |
| R-05 | Documentation drift: missing `docs/lab/README.md`, test counts, line-by-line check of documents against code | Immediately | |
| R-06 | Continue acquisition (DATA-23 onward) with same-day raw capture; record licence and permitted use per source | Ongoing | Independent of every wave |
| R-07 | Adapters from existing archives to the DATA-01 store; daily price first; level 0 measurement only (was C2) | After DATA-01 is accepted | No outcome statistics |
| R-08 | Create the benchmark key, the vault and protected folders outside the repository; script for publishing ledger heads and freeze hashes | Before G2 | Owner action |
| R-09 | Integrations I1 and I2: apply core patches in order, update `COMPUTE_PATH` and `protected_paths`, regenerate `benchmark_dev.json` and tables | After each wave | Procedure in §8.3 |
| R-10 | Turn probes A–D into permanent tests once STAT-01 and MEM-01 are merged | I1 | Expected values from the accepted branches |
| R-11 | Transport plumbing for GEN-01's harness: dry-run and live transports, cost accounting, reusing `research_provider.py` | Wave 2 | Live runs launched by the owner |
| R-12 | Ledger summaries and an evidence-map renderer for the owner | Wave 3 | Presentation only |
| R-13 | Label legacy study modules as closed in `ARCHITECTURE.md`; delete nothing | Any time | |

### 7.2 Earlier task list mapped to this plan

| `HANDOFF.md` | Here |
|---|---|
| S1 prospective and sequential design; S2 estimates for promoted candidates | CONF-01 |
| S3 adaptive and model-driven search | SEARCH-01, GEN-01 |
| S4 size distortions; S5 batch design and other targets | STAT-01, checked by VAL-01 |
| S6 reserve economics | MEM-01 (cluster key), CONF-01 (budgets, generations) |
| S7 decision policies | DEC-01 |
| S8 benchmark realism and self-improvement | BENCH-01, META-01 |
| C1, C2, C5, C7, C9 | R-01, R-07, R-03, R-04, R-02 |
| C3 ledger tooling | Summary and head exist; merge is in MEM-01 |
| C4 additive contract growth and admission enforcement | CORE-02 |
| C6 generator context | MEM-01 (packs), GEN-01 (use) |
| C8 model-generated specs on synthetic worlds | GEN-01 with R-11 |

### 7.3 Verification, conflicts and continuation for waves 2 and 3

| Task | Reproducible verification | Likely integration conflict | If the session ends early |
|---|---|---|---|
| CORE-02 | Full test suite; `python -m lab demo`; baseline tournament; probes A–D as tests | Any other edit to core files in wave 2 (forbidden); fingerprint change forces a benchmark rerun | The contract v2 document and validator (M1) are usable alone; later milestones continue from the handoff |
| CONF-01 | `python -m lab.confirm --tables --out docs/lab/results/conf01/tables.json`; tests | Needs evaluator hooks from CORE-02: requested in the handoff, applied at I2 | M1 (power and reserve economics) is the priority and unblocks the zone decision |
| GEN-01 | Tests; `python -m lab.llm_protocol --dry-run --report` | Contract v2 fields land during the task: generators target v1 plus `extensions` and are migrated at I2 | The grammar and programmatic generators (M1) stand alone |
| VAL-02 | `python validation/val02/run.py --all` | None; reports only | Every confirmed attack is already committed |
| ORCH-01 | Tests including fault injection; `python -m lab.orchestrator --synthetic-campaign --dry-run` | Memory and prospective APIs must be final: built on B3 only | State machine and budgets (M1) first; agents and decoys later |
| META-01 | `python -m lab.methodology --tournament dev` | Holdout world families must not reach any development branch | Protocol document first; runs are repeatable by the coordinator |
| VAL-03 | `python validation/val03/run.py --all` | None; reports only | Findings committed as found |

---

## 8. Staged execution and integration

### 8.1 Stages

| Stage | What happens | Who | Ends with |
|---|---|---|---|
| 0 | Owner reads this plan; coordinator imports the branch after review; B1 is fixed. R-02, R-03, R-05, R-06 start. | Owner, coordinator | B1 SHA announced |
| 1 | Wave 1: seven workspaces in parallel from B1. R-01 in parallel. | Fable workers, coordinator | Seven branches at exact SHAs |
| 2 | Integration I1. VAL-01's failure worlds and BENCH-01's trap cells are run against the merged core. | Coordinator | **Gate G1**; B2 |
| 3 | Wave 2: CORE-02, CONF-01, GEN-01 from B2; VAL-02 when CORE-02 delivers. R-07, R-08, R-11 in parallel. | Fable workers, coordinator, owner | Four branches |
| 4 | Integration I2. Full benchmark and tournament rerun; protected suite run with the owner key. | Coordinator, owner | **Gate G2**; B3 |
| 5 | Owner decisions on policy, zones and parameters. Real data enter in three steps: measurement, decoy calibration, one supervised campaign. | Owner, coordinator | **Gate G3** |
| 6 | Wave 3: ORCH-01 and META-01 from B3; VAL-03 when both deliver. | Fable workers | **Gate G4** |
| 7 | First frozen candidates and risk forecasts enter prospective tracking under a preregistered design. | Owner, coordinator | **Gate G5** applies to each claim |

Stages 5 and 6 may overlap: wave 3 is synthetic-only and does not wait for real data.

### 8.2 What is transferred between workspaces

| From | To | Artifact | Form |
|---|---|---|---|
| Coordinator | All wave 1 workspaces | B1 | Sync of `main` at one SHA |
| Each wave 1 worker | Coordinator | Development branch, handoff file, result JSON | Collected at the exact reported SHA |
| Coordinator | Wave 2 workspaces | B2, which contains the merged wave 1 work | Sync of `main` |
| Coordinator | CORE-02 only | VAL-01 report | Shared branch at exact SHA; not merged into `main` while VAL-02 is pending |
| CORE-02 | VAL-02 | CORE-02 branch | Shared branch at exact SHA; nothing else |
| VAL-02 | Coordinator only | Blind-authored world families | Kept with the benchmark key outside the repository; **never merged into the public `main`**, or they stop being a holdout |
| Coordinator | META-01 | Aggregated results on the holdout families, not their code | Result files |
| Owner | Nobody | Benchmark key, protected seeds, reserve snapshots, vault | Never leave the owner's machine |

No worker receives another worker's unreviewed branch.

"Blind" means independent of the developer's own assessment. A blind validator receives the
code and its specification documents. It is told not to open `docs/lab/handoffs/` or
`docs/lab/reviews/`, and the coordinator merges those two directories into `main` only after
the validations of the same wave are closed. VAL-01 in addition never receives the STAT-01
branch in any form.

### 8.3 How the coordinator validates and integrates a branch

1. **Collect** the exact SHA and inspect the complete incoming history for secrets, data and
   protected outcomes, as `docs/HOPLITE_MULTI.md` requires.
2. **Ownership.** `git diff --name-only <base>..<sha>` must stay inside the task's files. The
   core patch must be in separate final commits that touch only the named functions.
3. **Regression.** Full test suite and demo at the commit before the core patch: the compute
   fingerprint must equal B1's. At the final commit: tests pass and the fingerprint has
   changed only if a core file changed.
4. **Reproduce.** Run the task's verification commands. Regenerate a sample of the committed
   result cells with the same seeds; they must match exactly.
5. **Challenge.** For every acceptance criterion, find the number in the result JSON and
   ignore the prose. Re-measure the key rates on seeds the worker did not use; they must agree
   within Monte Carlo error.
6. **Merge order at I1.** New-file branches first (DATA-01, BENCH-01, DEC-01, SEARCH-01, the
   new files of STAT-01 and MEM-01), then the STAT-01 core patch, then the MEM-01 core patch,
   then `COMPUTE_PATH` and `protected_paths`, then probes A–D as tests (R-10), then the
   benchmark rerun.
7. **Cross-check.** Run VAL-01's failure worlds and BENCH-01's trap cells against the merged
   core. Any world in which an *admitted* cell still fails is a blocker.
8. **Disagreement** between a developer and a blind validator is settled by a targeted
   simulation both sides would accept in advance. If that fails, a short adjudication
   assignment goes to a fresh strong workspace with both reports.
9. **Record** the integration in `WORKSTREAMS.md`: task, SHA, criteria met and not met,
   deviations accepted and why.

### 8.4 When a blind review is necessary

| Necessary | Not necessary |
|---|---|
| Any change to how evidence is graded: inference, admission, family and campaign accounting (VAL-01, VAL-02) | Data adapters: property tests and the coordinator's check suffice |
| Before real data reach the engine (VAL-02) | Generators and prompts: untrusted by design, judged by the tournament |
| Before unsupervised operation (VAL-03) | Reports and renderers |
| Before the first confirmatory or prospective design is frozen: one blind read of the preregistration | Routine tasks R-01 to R-13 |
| After G3, any later change to a protected file | Changes confined to `optimizable_paths`, which the methodology protocol governs |

### 8.5 Gates

**G1 — synthetic foundation accepted.**
- STAT-01's admissibility matrix exists and every admitted cell meets its criterion on seeds
  chosen by the coordinator.
- Probes A–D are permanent tests at their accepted values.
- No VAL-01 failure world breaks an admitted cell; remaining failures are recorded as
  non-admitted cells.
- MEM-01's family guard is merged; DEC-01's identities and DATA-01's property tests pass.

**G2 — integrated core accepted.**
- Engine v2 passes the full suite, the regenerated benchmark and the baseline tournament.
- VAL-02 reports no open critical finding.
- One protected-suite run exists and agrees with the development suite within Monte Carlo
  error.
- CONF-01 M1 (power and reserve economics) is delivered.

**G3 — controlled real-data exploration.** All of:
1. G2.
2. Owner decisions O-2, O-3, O-4, O-6, O-7 and O-8 of §10 recorded; an amended policy in
   force.
3. Physical isolation verified on the owner's machine (R-01, R-08): the exploration
   environment cannot list protected folders.
4. Every column used has a point-in-time grade with evidence; restricted sources are excluded
   by the builder.
5. Level 0 measurement reports reviewed for each panel.
6. Decoy calibration passed: on real exploration-zone features with surrogate returns, and on
   real returns with surrogate features, the full pipeline's false-candidate rate is within
   its declared bound.
7. Power-first triage for the first campaign is accepted by the owner: the minimum detectable
   effects are stated before any outcome is computed.
8. The first campaign is one small, fully declared universe, run under supervision, with its
   ledger audited against its report afterwards. It is not autonomous.

**G4 — autonomous research.** All of:
1. G3 and at least two supervised real campaigns whose ledgers matched their reports.
2. ORCH-01 passes fault injection; VAL-03 reports no open critical finding and a measured
   false-candidate rate within the declared bound.
3. The language-model protocol has been measured on semantic synthetic worlds (GEN-01) and
   its cost per useful proposal is accepted by the owner.
4. Decoy campaigns are interleaved and their discoveries are reported with every summary.
5. Administrative budgets, a kill switch and a fixed review rhythm for the owner are in place.
6. Operating agents can change nothing in the protected core, zones, budgets or key.

**G5 — confirmatory and prospective claims.** For each claim:
1. The candidate or policy was frozen and its hash published before the first observation
   used.
2. The design was preregistered with primary comparison, admitted method, level, looks,
   minimum useful effect and power; inadequate power means the test is not opened.
3. Only observations created after the freeze, taken from own captures, support the word
   "confirmed". Reserve results are reported as R0 or R1 and never as confirmation.
4. The declared level is within the running error budget.
5. A claim of investment usefulness additionally needs the level 4 comparison against the
   owner's actual alternatives on equal capital, after costs.
6. The report gives the grade's measured positive predictive value and the denominators: how
   many candidates were frozen, how many tested, how many failed.

---

## 9. How the laboratory could mislead despite correct software

### 9.1 Failure modes

| # | Failure | Why correct software does not prevent it | Safeguard | Experiment that detects it |
|---|---|---|---|---|
| 1 | **A biased statistic that replicates.** Price-derived rules are biased in the same direction in exploration and reserve (probe A). | The code computes the documented statistic exactly. | A bias-free statistic (STAT-01). A standing panel of placebo rules, built from price alone and known to be null under unpredictability, evaluated on every snapshot. | Placebo panel rates in both tails on null and decoy data. |
| 2 | **Spurious association of slow features with a few regimes** (probe B). | Batches are treated as independent; the effective sample is the number of cycles. | Regime-robust inference; batch-length ladder; leave-one-regime-out range; slow level rules not admitted until measured. | Trap worlds with long regimes; decoys with real slow features and surrogate returns. |
| 3 | **Adaptive selection outside the accounted unit**: re-declared families (probe C), many families over time, choices made when a universe is designed. | Each family's test is valid for that family. | Family guard; campaign-level accounting; whole-universe computation; internal validation split; error control placed at confirmation. | Tournament of the whole pipeline on null worlds; decoy campaigns in operation. |
| 4 | **Correlated hypotheses counted as many.** Thousands of variants of one idea produce many "candidates". | Each is a distinct computation. | Behavioural clusters as the unit of promotion and budget; effective number reported. | Cluster recall on synthetic duplicates; candidates per cluster in reports. |
| 5 | **Contaminated knowledge.** A person or a language model proposes what the same history already taught them. | No access control removes what a proposer knows. | Origin recorded; historical ceiling R0 for such candidates; confirmation only on data created after the freeze. | Semantic synthetic worlds where the familiar story is false: how often does the model propose it anyway and how often does the pipeline promote it. |
| 6 | **Nonstationarity and decay.** A real effect ends, or weakens once known. | The historical test was valid for the history. | Dated evidence; forward tracking from the freeze; break monitoring; no use without recent support. | `break` and decaying-effect worlds; forward record of frozen candidates. |
| 7 | **Too few independent episodes** (probe E). | Tests are valid and almost powerless; a promoted candidate is then more likely false than true. | Power-first triage; published minimum detectable effects; claim ceilings; a confirmable risk track; pooled tests. | Positive predictive value of each grade measured on the tournament at plausible effect sizes. |
| 8 | **Synthetic markets that flatter the method.** | The benchmark reports what its worlds contain. | Trap worlds; decoys built from real panels; worst-case admission over world families; families written by a blind party; a protected suite. | VAL-01 and VAL-02: can a plausible null world break an admitted cell. |
| 9 | **Overfitting the methodology.** Methods, thresholds and generators are tuned until the benchmark looks good. | Every individual run is honest. | Methodology ledger; preregistered comparisons; budgeted protected evaluations; holdout world families; forward scoreboard. | The overfitting trap of META-01: a method tuned on development worlds must be rejected. |
| 10 | **Revised history.** Backfilled or recomputed series make the past look knowable. A reserve check repeats the error. | The data layer serves what it was given. | Bitemporal store; evidence-graded knowledge times; own captures; prospective evaluation on captured values only. | Compare captured values with later downloads of the same dates; revision worlds in DATA-01. |
| 11 | **Real but useless.** A relationship exists and does not improve a purchase decision once drift, costs and timing are counted. | The relationship test is not a decision test. | Level 4 comparison against the owner's default on equal capital; break-even drift. | DEC-01 worlds where skill is positive and value is negative. |
| 12 | **Bugs that manufacture nulls** (probe D). A silent failure writes "nothing here" into memory and the direction is never revisited. | The ledger records faithfully what the engine returned. | Loud failure on non-finite inputs; null records carry code and data-quality provenance; automatic reopening when that code is superseded for cause; positive controls. | Planted effects injected into decoy data must be recovered at the expected rate in every campaign. |
| 13 | **Selective reporting to the owner.** Only survivors are shown. | Reports are downstream of the ledger. | Every summary carries denominators: universes run, candidates, tested, failed, decoy discoveries. | VAL-03 audits reports against the ledger. |
| 14 | **Survivorship and definition drift in sources.** Venues disappear; metrics are redefined. | Each file is internally consistent. | Venue composition and definition version as part of the data model; level 0 reports. | Measurement reports flag breaks before any spec may use the column. |

### 9.2 Telling a genuine improvement from an apparent one

A change to the lab's methods is accepted only if all of the following hold.

1. **It was specified before it was measured**: the comparison, the worlds and the criterion
   are in the methodology ledger first.
2. **Size does not get worse anywhere.** Non-inferiority on false-candidate rates in every
   admitted cell, worst case over world families, including trap worlds.
3. **The gain appears at plausible effect sizes**, not only for effects worth a Sharpe ratio
   above 1.
4. **The gain survives worlds the developers never saw**: protected seeds, and world families
   written by a blind party and kept outside the public repository.
5. **The decoy rate in operation does not rise.** A method that finds more on real panels and
   equally more on decoys has found nothing.
6. **Planted effects are still recovered.** Positive controls guard against a method that is
   merely more conservative.
7. **Reported effects stay calibrated.** The estimate attached to a candidate is compared
   with the truth on the tournament and, over time, with the forward record.

The forward record is the final arbiter and the slowest. It scores the lab's stated positive
predictive values against what its frozen candidates did afterwards. Until it exists, every
statement about the lab's ability to discover is a statement about synthetic and decoy worlds.

---

## 10. Decisions for the owner

| # | Decision | Recommendation | Needed by |
|---|---|---|---|
| O-1 | Approve synthetic-only development under this plan. | Approve. It needs no policy change. | Stage 0 |
| O-2 | Policy: keep v6, or activate an amended v7. | Do not decide yet. Amend v7 with the results of STAT-01, MEM-01 and CONF-01 first; the present text overstates what E2 and R1 guarantee. | G3 |
| O-3 | Evidence zones. | Keep the 2024-01-01 boundary locked and unqueried for now: locking is reversible. Decide after CONF-01 M1 between (a) the proposed reserve, (b) no reserve with prospective confirmation only, (c) a reserve used only for pooled checks, and (d) separate manifests for domains that exist only after 2024, such as ETF flows, which the proposed boundary makes unexplorable. | G3 |
| O-4 | Scientific parameters: promotion threshold, reserve budgets, error budget. | Do not approve the proposed numbers. They were derived for a statistic that will change. | G3 |
| O-5 | Location of protected files, vault and benchmark key; who holds the key. | Create them now, outside the repository and outside any agent workspace (R-08). | G2 |
| O-6 | External anchoring of freezes and ledger heads. | Same mechanism as the journal receipts. | G3 |
| O-7 | May decoy calibration use real exploration-zone panels (real features with surrogate returns; real returns with surrogate features) before any real hypothesis is tested? | Yes, as a measurement of the method. It reveals nothing about any real hypothesis. It does touch real pre-2024 returns, so it is the owner's call. | G3 |
| O-8 | Source permissions: which sources may enter experiments and model contexts. | Keep the FRED/ALFRED hold. Record a permitted-use entry per source before its first adapter. | G3 |
| O-9 | Language models in operation: providers, models, budgets, and what context they may receive. | Decide after GEN-01 reports cost per useful proposal on synthetic worlds. Live calls remain owner-launched. | G4 |
| O-10 | Owner parameters for decision evaluation: horizons, illustrative deployment fractions, a minimum useful effect, risk limits. | Optional. Without them the lab reports trade-offs and break-even values and computes no optimum. Any value supplied is recorded as the owner's, with a date. | Before DEC-01 is merged, or never |
| O-11 | Expectations. Accept that return-timing findings of realistic size will stay exploratory for years, and that the lab runs a second, confirmable track on risk. | Accept, or redirect the plan now. This is the largest strategic choice in the document. | Stage 0 |
| O-12 | Workspaces and timing: seven now, reuse for wave 2, three fresh blind validators over the project; whether an access window forces a different schedule. | As §5.3. If only a short window is available, run wave 1 and nothing else; do not start wave 2 early. | Stage 0 |
| O-13 | Where campaigns compute and with what budget. | The owner's machine in the isolated Docker job. State a budget in core-hours per week. | G3 |
| O-14 | The official repository is public. May methodology, universes and frozen-candidate hashes be published; where do blind-authored world families live. | Publish methodology and hashes. Keep holdout world families, the key and all protected results private. | G2 |

---

## 11. Assumptions, disagreements and remaining uncertainty

### 11.1 Disagreements with `HANDOFF.md` and the proposed policy

| # | Earlier statement | This review | How to settle it |
|---|---|---|---|
| 1 | Size distortions (S4) are one of eight parallel strong tasks. | They are the critical path; three of four probes land there. | Already measured (§2.3). |
| 2 | Regime-dependent drift "did not disturb the batch rule". | True for the grid, whose features are standardised over 90 bars. False for level rules on slow features. | Probe B; STAT-01 maps the boundary. |
| 3 | R1 is "independent of the selection among the enumerated configurations". | Not when the family was declared after the fact (probe C), and not for rules whose estimator is biased identically in both zones (probe A). | MEM-01 guard; STAT-01 statistic; probes as tests. |
| 4 | Reserve budgets attach to a concept key so that re-parameterising an idea buys no new looks. | Adding any second column changes the key; the demo promotes and reserve-checks `f2` twice. | MEM-01 acceptance (b). |
| 5 | Admission enforcement in `decide` is a routine item (C4). | It is the mechanism of policy §5.6 and belongs to CORE-02 with the admissibility matrix. | — |
| 6 | Do not point the engine at real outcomes before D1, D4, C1 and C2. | Necessary and not sufficient: also not before G1–G3. | Gates in §8.5. |
| 7 | Approve promotion at adjusted p ≤ 0.10 and the reserve budgets (D3). | Premature; the statistic they calibrate will change. | Re-derive after STAT-01 and CONF-01. |
| 8 | "The error control that matters sits at level 3." | Agreed, and level 3 has little power for effects of plausible size. Hence the claim ceilings and the risk track. | CONF-01 M1 quantifies. |
| 9 | Planted effects of daily signal-to-noise 0.06–0.12 are "large by the standards of published predictability". | Agreed, and it should be stated in decision units: ideal Sharpe ratios of 1.1–2.3. The benchmark has no cell at plausible sizes. | BENCH-01 effect library. |

### 11.2 Assumptions made here

- [A] Bull and bear regimes lasting 400–700 bars with expected returns of ±0.3% a day are a
  fair caricature of Bitcoin's cycles. Not measured on real data in this review.
- [A] "Plausible" effect sizes are ideal Sharpe ratios of 0.2–1.0. No evidence about the
  Bitcoin market supports or contradicts this; it is a planning prior.
- [A] Risk targets are much easier to validate than return direction. This is a general
  property of financial series and is not measured here; CONF-01 must quantify it on
  synthetic worlds before the risk track is relied on.
- [A] Each workspace can complete one assignment of the size written here; the milestones
  are ordered so that a partial result is still usable.
- [A] Fable workers have no web access; assignments require no literature retrieval.
- [A] The probe worlds are relevant. They are simple and public; VAL-01 exists to find what
  they miss.

### 11.3 What this review did not verify

- The committed 90-minute benchmark was not re-run; its tables are quoted.
- Each probe was run at one configuration family. Probe A covers four rules, probe B one drift
  size; the boundaries of both problems are STAT-01's first milestone.
- `DATA.md`, the first 300 lines of `ROADMAP.md`, `ARCHITECTURE.md`, `README.md` and the
  registry were read through summaries. The legacy study modules were not audited.
- No local data, archive or journal content was available or opened. Statements about data
  coverage and point-in-time status repeat the repository's own documents.
- The Windows behaviour of the lab, the local Docker runner and the multi-workspace transport
  were not exercised.
- Whether a causal-centring statistic actually removes the bias of probe A at acceptable power
  is a derivation, not a measurement. It is STAT-01's task and may fail.
- Whether decoys built from real panels preserve the false-discovery behaviour of the real
  pipeline is unproven; META-01 tests it where the truth is known.

---

## Appendix A. Reproducing this review

```
pip install -r requirements-lab.txt
python -m unittest discover -s tests                       # 443 tests
python -m lab demo --out data/lab/demo-plan01              # output of §2.1
python docs/lab/plan01/probes.py A B C D E --scale 1.5 --out data/lab/plan01-probes.json
```

The probe run takes about nine minutes on two cores and should reproduce
`docs/lab/plan01/probes_result.json` exactly on the library versions of §2.1. `--scale`
multiplies the simulation counts (3 000, 900, 300 and 600 at 1.5). The probes import the lab
and modify nothing.

## Appendix B. Continuation

This plan is complete as a planning deliverable. Work a successor could add without changing
its structure:

1. Map the boundary of probe A over more rules and of probe B over drift sizes (this is
   STAT-01 M1 and should not be duplicated outside it).
2. A line-by-line read of `DATA.md` to turn §4.1 into a per-source table of point-in-time
   evidence (routine; part of R-07).
3. A measured comparison of risk targets against return targets on synthetic worlds
   (CONF-01 M1).
4. Assignment prompts: each block of §7 together with §6.4 is intended to be pasted as the
   task text, preceded by the B1 SHA.
