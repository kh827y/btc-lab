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
   searches, which is at or below its false-promotion rate. An effect must be worth a Sharpe
   ratio above roughly 1 before the search finds it more often than not.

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

All probes use the unmodified core at B0. Rates are followed by the number of simulations; 95%
Wilson intervals are in `probes_result.json`.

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
problem: probability mass moves from one tail to the other. Cause [V, by derivation]: positions
are centred by their full-sample mean, and for a rule driven by past returns that mean is
correlated with the sample's total return. It is the finite-sample bias of predictive
regressions with return-driven regressors, which `SCIENTIFIC_RATIONALE.md` §4 item 1 names and
item 7 marks as unmeasured for price-derived features. The effect: mean reversion looks real,
trend following looks harmful, and the distortion grows as the sample shrinks.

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
