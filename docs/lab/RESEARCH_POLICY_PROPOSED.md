# BTC-Lab research policy v7 — PROPOSED

**Status: proposal for owner review. Not active.** `RESEARCH_POLICY.md` (v2–v6) stays in force
until the owner approves this text. Nothing here changes the frozen BUY-001 and RISK journals,
DECISION-PILOT-v1 or the weekly shadow reviews of v6; they continue unchanged under §12.

The machine-readable part is `lab/policy_v7_proposed.json`; the code that enforces it is
`lab/policy.py`, `lab/spec.py`, `lab/access.py`, `lab/ledger.py` and `lab/engine.py`. Where this
text and the code disagree, the stricter reading applies until the difference is fixed.
History and what each earlier version contributed: `POLICY_CHANGELOG.md`. Reasons for the
statistical choices: `SCIENTIFIC_RATIONALE.md`.

## 1. Purpose

BTC-Lab searches broadly and automatically for relationships that could help an unleveraged,
long-only investor with a horizon of weeks to months decide whether to buy now, later or in
parts, and how much risk of further decline or overheating there is. The specialisation sets
priorities and evaluation criteria. It does not restrict which data, model classes or methods
may be explored.

The policy has one job: let exploration be cheap, large and autonomous, and make it impossible
for an exploratory result to be mistaken for a validated one.

## 2. Five kinds of research

| Level | What it is | Data it may touch | Approval | What may be claimed |
|---|---|---|---|---|
| 0 Measurement | Coverage, units, timing, revisions, agreement between sources | Any zone, without joining outcomes | None | A property of the data. Nothing about returns. |
| 1 Exploratory | Search over variables, transforms, interactions, models, AI-proposed ideas | Exploration zone only | None per trial, inside §9 limits | "Observation" (grade E1) or "candidate" (E2). Never an effect. |
| 2 Descriptive | A definition fixed before its outcome is computed, with all listed comparisons reported | Exploration zone | None; adaptive families excluded | What happened in a stated sample, with dependence-aware uncertainty and the number of distinct episodes (D1). |
| 3 Confirmatory | A preregistered test of a frozen candidate on observations that played no part in finding it | Reserve or prospective zone, through the evaluator only | Owner-signed freeze | Graded by independence: R0, R1, C1 (§6). |
| 4 Prospective investment validation | A frozen decision rule followed forward against the owner's real alternatives | Prospective zone | Owner | Whether acting on it helped, after costs, in the period observed (V1). |

Levels 3 and 4 answer different questions. Level 3 asks whether a relationship is real.
Level 4 asks whether acting on it improves a purchase decision; a real relationship can still
fail level 4.

Exploratory results never enter the weekly decision sheet or a purchase discussion as evidence.
A candidate may be mentioned there only with its grade.

## 3. Exploration (level 1)

1. **Free within boundaries.** Any spec that validates against the experiment contract may run
   on the exploration zone without individual approval: single variables, combinations,
   nonlinear and regime-conditional rules, lagged effects, fitted models, and reviewed plugins
   for methods the contract cannot express.
2. **Everything is recorded automatically.** The engine writes every attempt to the trial
   ledger: completed, failed, invalid and duplicate, with the generator, model and prompt
   identifiers, data snapshot and code fingerprint. A result that is not in the ledger does not
   exist for the purposes of this policy. Outcome-informed work outside the engine (a notebook,
   a chat session reading forward returns) is a violation, not a shortcut.
3. **Families are the unit of selection.** Before the first outcome of a search is computed the
   family is opened with its generator and its search mode:
   - `fixed`: the complete list of computations is declared up front. Selection inside the
     family can then be quantified.
   - `adaptive`: later trials may depend on earlier results (greedy search, a model reacting to
     feedback, a person iterating). Selection cannot be quantified from the visited
     configurations alone; see §5.3.
4. **Grades.** A single trial is E1: its statistic is not adjusted for the search. A
   configuration becomes an E2 candidate only if it passes the family screen of §5 in a complete
   `fixed` family and carries no blocking flag (`suspect_leak`, `few_episodes`,
   `pit_unverified`). One candidate per concept is promoted; weaker variants are recorded as
   redundant.
5. **A candidate is a reason to test, nothing more.** With thousands of families, many E2
   candidates are expected to be false. That is acceptable because E2 carries no claim; the
   error control that matters sits at level 3.
6. **Negative and inconclusive results are results.** Each trial ends with a verdict:
   `unadjusted_signal`, `inconclusive`, `bounded_null` (a useful effect is excluded by the
   interval, when the spec states a minimum useful effect) or `insufficient_data`. "Not
   significant" is never reported as "no effect"; the minimum detectable effect is reported with
   every result.

## 4. Descriptive work (level 2)

A descriptive study fixes its definitions, sample and comparisons before computing outcomes and
reports all of them. Uncertainty uses the lab's dependence-aware interval. Episode counts are
reported next to row counts. If a definition was chosen by looking at outcomes on the same
data, the result is exploratory, whatever it is called.

## 5. Statistical rules for exploration

These are scientific requirements. They change only by a policy revision made before the
affected results exist.

1. **Inference series.** For forward-return targets, overlapping decisions are rewritten as one
   term per bar (position held × that bar's return). When returns are unpredictable the terms
   are uncorrelated at any horizon, so label overlap is removed by construction and cannot be
   switched off in a spec. Other targets use the per-decision series, purged by the label
   overlap.
2. **Family screen.** Selection-adjusted p-values come from joint sign changes of contiguous
   batch means with a max-statistic over all completed configurations of the family
   (`sign_flip_max_t`). Promotion threshold: adjusted p ≤ 0.10. On the development benchmark
   this rule promoted something in 11.1% of null searches at that threshold (interval
   10.5–11.8; 5.8% at a nominal 5%), while the bootstrap Reality Check, Holm on Newey–West
   p-values and a surrogate-shift test promoted in 8–14% at a nominal 5% (`BENCHMARK.md`).
   The measured rate, not the nominal one, is what an E2 grade may be quoted with. It holds
   for one fixed family under the null of no predictability on worlds like the benchmark's. It
   does not extend across families, across time, or to the choices made when the family was
   designed.
3. **Adaptive families are not promoted automatically.** Adjusting over the configurations an
   adaptive search happened to visit understates the selection effect (measured in
   `BENCHMARK.md`). An adaptive family may be promoted only after (a) its whole search space is
   declared and evaluated as a fixed family, or (b) the search procedure itself is re-run under
   the null resampling and its best statistic calibrated that way. Until then its results stay
   E1 with the flag "selection not quantified".
4. **No per-trial significance language.** Individual p-values of exploratory trials are
   screening numbers. They are not reported as error probabilities.
5. **No online false-discovery procedure in exploration.** Those procedures need a valid
   p-value for every hypothesis in the stream. Exploratory hypotheses are chosen after looking
   at the same history they are tested on, so their p-values are not valid inputs, and no
   bookkeeping can repair that. The lab therefore restricts the claim (E1/E2) instead of
   printing a false-discovery rate it cannot support.
6. **Method admission.** A statistical method may be used for promotion or for any level 3
   decision only after its false-positive rate and power have been measured on the benchmark's
   null and planted worlds at the sample sizes and horizons in question, with Monte Carlo
   intervals, and recorded. Reputation and citation counts are not evidence.
7. **Implausible strength is a data warning.** A position–outcome correlation of 0.3 or more in
   absolute value is flagged `suspect_leak` and blocks promotion until the availability of
   every input has been checked.

## 6. Confirmation (level 3)

1. **Freeze first.** A candidate is frozen by a ledger record containing its full spec, the
   discovery statistics, the family's trial counts and the data snapshot. The record's hash is
   anchored outside the repository before any confirmatory observation is used, the same way
   the BUY/RISK journals use external receipts.
2. **Independence classes.** Evidence is graded by how the observations relate to discovery:

   | Grade | Observations | Independent of | Not independent of |
   |---|---|---|---|
   | R0 | Restricted reserve; candidate from a person, the literature or a language model | Nothing that can be shown | The originator may have known the period |
   | R1 | Restricted reserve; candidate from a complete `fixed` programmatic family | The selection among the enumerated configurations | The design of the search; public knowledge of the period; earlier lab exposure (`EVIDENCE_PROTECTION.md`) |
   | C1 | Created after the freeze | The whole discovery process | — |

   Only C1 supports the word "confirmed". R1 supports "replicated on reserved history". R0
   supports "consistent with reserved history".
3. **Reserve access is scarce.** A frozen candidate gets at most two reserve checks per concept
   and the lab at most thirty per reserve generation. Each check returns one of three words:
   `replicated`, `contradicted`, `inconclusive`. The numbers stay in the evaluator's vault.
   These limits are scientific parameters: each answer leaks information about the reserve, and
   a reserve that is queried freely becomes exploration data.
4. **Prospective tests.** A C1 test states, before the first prospective observation: the
   primary comparison, the test and its admitted method (§5.6), the level α, the readout date or
   dates, the minimum useful effect and the power the design has for it. Unplanned looks turn
   the result into exploration. Several planned looks split α among themselves.
5. **Error accounting without hidden assumptions.** Every confirmatory test declares its α in
   the ledger. The sum of declared α over all tests ever run bounds the expected number of
   false confirmations, whatever the dependence between tests, because expectations add. The
   lab reports that running sum with every confirmation and keeps it at or below 0.25 per
   calendar year unless the owner revises the budget before the tests are frozen. The earlier
   cap of three confirmatory studies per quarter is retired: a count limits workload, it does
   not control error.
6. **Why not online false-discovery control here either.** The standard procedures with useful
   power are proven under independence or positive dependence of the p-values. Confirmatory
   tests on one asset over overlapping calendar time are dependent in unknown ways, and there
   will be few of them. Procedures valid under arbitrary dependence exist and are deferred until
   the lab runs enough confirmations for a false-discovery proportion to mean something
   (`SCIENTIFIC_RATIONALE.md` §4).
7. **Power before access.** If the planned observations cannot detect the minimum useful effect
   with at least moderate power, the outcome is not opened for confirmation. The candidate
   keeps collecting prospective observations or is closed as untestable for now.

## 7. Prospective investment validation (level 4)

A decision rule is evaluated forward against the owner's actual alternatives on equal budget
and a common end date: buy now, buy later, split, wait. Records are issued before outcomes and
anchored externally. The report separates whether information changed the action from whether
the action improved the result, and includes costs and executable prices. A single favourable
outcome is not evidence of skill. The owner decides sales and position sizes; the lab does not
infer personal risk tolerance.

## 8. Data access and evidence protection

Three zones per dataset: exploration, restricted reserve, prospective. Exploration workers hold
a snapshot that physically lacks reserve and prospective rows. Protected data are read only by
a separate evaluator that executes frozen specs and returns coarse answers. Every dataset
column declares its availability lag and point-in-time status; unknown status is allowed in
exploration and blocks promotion. Details, the exposure history of earlier research and the
limits of what protection can achieve: `EVIDENCE_PROTECTION.md`.

## 9. Scientific requirements versus administrative limits

| Scientific requirement (changes only by policy revision before results) | Administrative limit (owner may change at any time) |
|---|---|
| Zone boundaries and reserve query budgets | Trials per family (20 000) |
| Automatic recording of every outcome-informed trial | Rows per dataset, compute time, storage |
| Declared family and search mode before outcomes | Spending on model calls, tokens per day |
| Promotion rule, its threshold and blocking flags | Number of parallel workers |
| Freeze, anchoring, independence grades | Owner minutes, strong-model reviews |
| Declared α and the running sum | Which data sources are purchased |
| Method admission by benchmark | Scheduling |

Raising an administrative limit never changes what a result may be called. Changing a
scientific parameter after seeing results that depend on it invalidates those results for
levels 2–4.

## 10. Reopening closed directions

No data category, model class or method is closed because an individual study failed. A closed
family may be reopened as a new family linked to the old one when at least one of these holds
and is stated in the opening record:

1. materially more independent information exists (new history, a new data domain, or enough
   new prospective time to raise the number of distinct episodes by half or more);
2. a defect is found in the data or implementation of the closing study;
3. the hypothesis differs in mechanism, target, horizon, baseline or conditioning, not merely in
   a parameter;
4. a method has been admitted (§5.6) that the benchmark shows to be more powerful at the same
   error rate for this kind of effect;
5. market structure changed in a way that makes the earlier conclusion inapplicable;
6. a prospective observation contradicts the reason for closure.

The reopened family inherits the exposure history of its predecessor. Where the earlier search
was not enumerated, as for all research before this ledger, results on the same history stay
exploratory until tested on observations that search did not use.

## 11. Language models and other generators

- Generators are untrusted. Whatever proposes a spec — code, a cheap model, a strong model, a
  person — the same contract, ledger and grading apply. Specs from a model record the model
  identifier, prompt hash and, where known, knowledge cutoff.
- A model's knowledge of market history cannot be removed by access control. Candidates of
  model or human origin therefore receive at most R0 from historical data; only observations
  created after the freeze are independent for them.
- Models do not compute statistics, assign probabilities or open outcomes. Code computes;
  models propose, read, criticise and explain.
- Model output is data. It is never executed. New methods enter as reviewed, hash-pinned
  plugins and must pass the engine's lookahead test on every run.
- Paid calls need an owner-approved budget (administrative).

## 12. Standing commitments and protected core

- The frozen BUY-001 and RISK journals, DECISION-PILOT-v1 and the v6 weekly shadow reviews run
  unchanged. Their records are not edited, backfilled or re-scored by this system.
- No retroactive preregistration claims. Research before the ledger is listed in
  `lab/legacy_exposure.json` with its trial counts marked unknown.
- The protected core is the set of files named in `protected_paths` of the policy JSON: policy,
  contract, access, ledger, evaluator, engine, benchmark and exposure map. Automated
  optimisation may change generators, prompts, model assignments and search strategies. It may
  not change the protected core, the reserve, the protected benchmark seeds, budgets or
  permissions. Changes to the core go through a review branch and an owner merge, and every
  ledger record carries the policy and code fingerprints it was produced under.
- Improvements to the lab's own methods are judged first on the protected benchmark and then
  on how promoted candidates fare on later data, never on counts of hypotheses or experiments.

## 13. Activation

Owner decisions required before this policy becomes active are listed in `HANDOFF.md` §1. On
activation, `RESEARCH_POLICY.md` is replaced by this text, the previous file is kept verbatim as
`RESEARCH_POLICY_HISTORY.md`, and the policy JSON loses its "proposed" marker in the same
commit.
