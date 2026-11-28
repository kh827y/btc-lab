# Experiment contract and trial ledger

Everything here is **implemented and tested** unless marked otherwise. Code: `lab/spec.py`,
`lab/features.py`, `lab/engine.py`, `lab/ledger.py`. Examples: `lab/examples/`.

## 1. Experiment contract `btc-lab/experiment/1`

A spec is a JSON object. It contains no code, file paths or URLs. Unknown fields are rejected,
so a typo cannot silently change an experiment.

| Field | Meaning |
|---|---|
| `contract` | Must be `btc-lab/experiment/1`. |
| `title`, `question` | Human-readable; not part of the computation's identity. |
| `hypothesis` | `statement`, `expected_sign` (`+`, `-`, `any`), optional `mechanism` and `falsifier`. A stated sign makes the family test one-sided for that spec. |
| `family` | Identifier of the unit of selection. The family must be opened first. |
| `evidence_level` | `exploratory`, `descriptive`, `confirmatory`, `prospective`. Engine v1 executes the first two; frozen candidates reach protected data through `Engine.reserve_check`. |
| `provenance` | `origin` (`programmatic`, `llm`, `human`, `literature`, `residual`), `generator`, optional `generator_version`, `run`, `model`, `prompt_sha256`, `knowledge_cutoff`, `parents` (spec ids), `context_sha256`. Model origin requires model and prompt hash. |
| `data` | `dataset` identifier, `zone`, optional `start`/`end` in the dataset's time unit, `step` between decision rows. |
| `features` | Up to 16 named features: a `source` column and an ordered list of causal `transforms`. |
| `signal` | `feature` (one feature), `product` (interaction of two), `linear_wf` (walk-forward linear model with optional interaction terms and ridge penalty), or `plugin` (reviewed code, hash-pinned). |
| `position` | `threshold` (`>` or `<` a value: hold 1 or 0) or `score` (hold the signal value). |
| `condition` | Optional regime restriction: decide only where a feature is above or below a value. |
| `target` | `source` price column, `kind` (`forward_log_return` or `forward_min_return`, the worst move from entry within the horizon), `horizon` and `execution_lag` in bars. |
| `baseline` | `exposure_matched` (an always-on position of the same average size) or `controls` (the target is first residualised on listed features by a walk-forward regression: incremental value over a stronger baseline). |
| `evaluation` | `primary_metric` (`timing_cov`), `min_obs`, optional `minimum_useful_effect`. |
| `missing` | `policy: skip` (no decision where the signal is missing; nothing is interpolated) and `max_fraction`. |
| `costs` | `fee_bps_per_side`. See §1.3. |
| `seed` | Reserved for stochastic methods. |
| `preregistration` | `candidate`, `alpha`, `readout`; required for confirmatory and prospective levels. |
| `extensions` | Free-form object ignored by the engine. New optional information goes here first. |

### 1.1 Timing

A decision at bar *t* may use values whose timestamp plus `availability_lag` is at most *t*.
It is executed at the close of bar *t + execution_lag* (minimum 1: same-bar execution is
rejected) and measured over the next `horizon` bars. The label is known at
*t + execution_lag + horizon*; walk-forward fitting uses only labels known at fit time.

Transforms (`lag`, `diff`, `logret`, `rmean`, `rstd`, `zscore`, `rank`, `abs`, `sign`, `neg`,
`sq`, `clip`) use trailing windows only. There is no lead, centred window or full-sample
statistic. A missing value anywhere in a window yields a missing output.

### 1.2 Primary metric

`timing_cov` is the covariance between the position and the forward outcome over decision
rows: how much more the rule earns per decision than an always-on position of the same average
size. For an on/off rule it equals exposure × (1 − exposure) × (mean outcome when on − mean
when off). It is zero under no predictability whatever the drift of the asset, which a
comparison with cash or with buy-and-hold is not. Each result also reports the interval, the
minimum detectable effect, the number of non-overlapping windows and on-episodes, the
position–outcome correlation and the excess over always-long.

### 1.3 Costs

Under tranche accounting the rule and its exposure-matched baseline trade the same volume, so
proportional fees cancel in `timing_cov`. They do affect `excess_vs_always_long`, which is
reported. Rules evaluated by position switching, where turnover differs, need a different
accounting and are an extension (§1.5).

### 1.4 Identifiers

| Identifier | Hash of | Used for |
|---|---|---|
| `spec_id` | The whole normalised spec | Attribution: who proposed what, with which words |
| `compute_id` | Only what determines the numbers, with feature labels replaced by content-derived names and unused features dropped | Recognising the same computation proposed twice |
| `concept` | The raw columns the signal, condition and baseline use, plus the target | Reserve budgets and one-candidate-per-concept promotion |
| `trial_key` | `compute_id`, snapshot content hash, code fingerprint of the compute path | Idempotent execution. New data or new evaluator code gives a new key; an unrelated commit does not. |

### 1.5 What needs custom code, and how the contract grows

Expressible as data today: single variables, pairwise interactions, thresholds and tails,
U-shapes (`abs`, `sq`), lags, regime-conditional rules, incremental value over controls, linear
walk-forward models with interactions.

Needs a reviewed plugin: tree and boosting models, event-sequence features, residual-pattern
mining, anything with its own fitting loop. A plugin is a Python function registered in code
and referenced by name and source hash; a spec with a wrong hash is rejected, and every run
must pass the truncation test, so a plugin cannot use labels before they mature or statistics
of the full sample without being caught.

Extension rules, so earlier records stay valid:

1. New optional fields with defaults that reproduce old behaviour may be added within
   contract version 1. Changing the meaning of an existing field requires version 2; version 1
   specs remain readable.
2. New transforms, targets, signal kinds and baselines are additive registry entries. They
   change the compute fingerprint, which is recorded with every trial.
3. A method that fits none of this can still be recorded: run it as reviewed code that writes
   through the engine with a plugin spec. What may not happen is an outcome-informed result
   with no ledger record.

## 2. Trial ledger `btc-lab/ledger/1`

An append-only file of JSON lines. Each record holds a sequence number, a UTC timestamp, a
kind, a body, the previous record's hash and its own hash. State is derived by replaying the
file. Corrections are new records.

| Record | Written when | Answers |
|---|---|---|
| `measurement` | A dataset is profiled without outcomes | What did the data look like? |
| `family_opened` | Before any trial of a search | What was the generator, the search mode, the declared universe? |
| `trial_reserved` | Before computing | What exactly was attempted, on which snapshot, with which code and policy? Holds the full spec. |
| `trial_completed` | After computing | Result, result hash, decision-time range, label maturity, evidence grade, wall and CPU time |
| `trial_invalid` | Validation, policy, access, universe or lookahead failure | Which attempts were rejected, and why |
| `trial_failed` | An exception during computation | Error type and message |
| `trial_duplicate` | The same computation was requested again | Who else proposed it; nothing is recomputed |
| `trial_resumed` | A reserved trial is picked up after an interruption | — |
| `family_evaluated` | Selection adjustment over a family | Counts of attempted, completed, failed, invalid, duplicate; batches; adjusted p-value of every member; whether the declared universe is complete |
| `decision` | The promotion rule is applied | Promoted, held with reasons, rule and threshold, who decided |
| `candidate_frozen` | A promoted candidate is frozen | Spec, discovery statistics, exposure scope, ledger head before the freeze. Its hash is the anchor to publish. |
| `access` | A reserve check, granted or denied | Candidate, concept, zone manifest, generation, coarse outcome, grade, hash of the vault detail |
| `replay` | A trial is recomputed | Whether the result hash matched |
| `recovery` | A torn final line was set aside | How many bytes, their hash |

### 2.1 Guarantees and their limits

- **Complete accounting.** A trial is reserved before it runs, so an attempt leaves a record
  even if the process dies. Invalid specs are recorded with their reasons.
- **No accidental double execution.** A repeated request for a finished trial is answered from
  the ledger and logged as a duplicate. `Engine.run_all` skips finished work silently, which is
  what a restart should do.
- **Safe interruption.** A killed process leaves at most a torn last line and a lock file. The
  next writer moves the torn bytes aside, records a `recovery`, and resumes the reserved trial.
  The lock file must be removed by hand after confirming no writer is running; this is
  deliberate.
- **Deterministic replay.** Results are a pure function of spec, snapshot and code. On the
  same machine a replay reproduces the result hash exactly; two ledgers filled in different
  orders hold identical result hashes (tested). Across machines with different numerical
  libraries, last-digit differences are possible: statistics are rounded to twelve significant
  digits before hashing, which makes mismatches rare, not impossible. A mismatch is recorded,
  never hidden.
- **Tamper-evidence.** Any edit, removal or reordering in the middle of the file breaks the
  chain and the ledger refuses to open. Someone who can rewrite the whole file can rebuild the
  chain; only an externally published head hash defends against that.
- **Scale.** Records are one to two kilobytes. Tens of thousands of trials are tens of
  megabytes and load in seconds. Past roughly a million records, add an index; the file remains
  the source of truth.
- **Single writer.** Parallel workers must write separate ledgers that a single process merges,
  or send results to one writer. Not built yet (task C5).

### 2.2 Questions the ledger answers

| Question | Where |
|---|---|
| How was this candidate found? | `candidate_frozen.discovery`, the family's `family_opened`, `family_evaluated`, `decision` |
| What else was tried? | Every `trial_reserved` of the family; `trial_invalid`, `trial_failed`, `trial_duplicate` |
| Which observations influenced the selection? | `data_scope` and `snapshot` of each trial; zone manifest identifier |
| Why was it promoted or held? | `decision.rule`, `decision.held[].reason`, flags in the trial result |
| Is its performance a selection effect? | `p_sign_flip` against the family size and null quantiles of the maximum in `family_evaluated` |
| What evidence is independent of discovery? | `access` records with their grades; observations after the freeze timestamp |

What the ledger does not contain: research done before it existed (see
`lab/legacy_exposure.json`), and anything a person or model looked at outside the engine.
