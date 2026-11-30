# Research memory, declaration guard, campaigns and ledger merge (MEM-01)

Status: development on synthetic worlds only. Nothing here is market evidence and nothing here
activates policy v7. Results are in `docs/lab/results/mem01/`; the code is `lab/campaign.py`,
`lab/memory.py`, `lab/ledger_merge.py` and a core patch to `lab/engine.py`, `lab/spec.py` and
`lab/ledger_tools.py`.

## 1. What this adds

| Question | Before (B1) | Now |
|---|---|---|
| Was a `fixed` family really declared before its outcomes? | Not checked. A family declared from the best members of an earlier look was promoted in 99.5% of null worlds. | Recorded at declaration from the ledger and enforced at promotion. |
| How do several families add up? | No level above the family. | A campaign declares a budget of families, trials and promotion level; family levels add. |
| Are two specs the same bet? | Concept key: any extra column made a new concept. | Behaviour on the data: exposure paths, their correlation, the columns the behaviour depends on. |
| What did a null result establish? | One verdict word per trial. | "Excluded" or "not detected", with data-quality and code provenance, reopened when the code or data is declared defective. |
| Can several workers write? | One writer. | Per-worker shards merged into one evaluator ledger; state independent of arrival order. |
| What may a generator see? | A rule in prose. | A pack built from an allow-list of exploration-zone fields, with a leak check. |

## 2. What a `fixed` family must prove

### 2.1 Rule

`Engine.open_family(..., "fixed", specs)` now writes a `guard` into the `family_opened` record:

```
guard = {rule, status: clean | exposed | unverified, prior_outcomes, prior_exact,
         prior_families, windows: {dataset: {content_sha256, first_t, last_t}}}
```

- **Outcome**: a completed trial whose result carries a return statistic, of any family and any
  concept.
- **Exposed**: at least one outcome in the ledger uses rows of the same dataset that overlap the
  rows the family can use. Rows are compared as the span from the first decision to the last
  label, so a family that starts where every earlier label has ended is clean
  (`campaign.first_clean_time`).
- `prior_exact` counts members that repeat an earlier computation on the same snapshot. This is
  the condition PLAN-01 names. It is reported, and it is not the rule.
- **Unverified**: the data could not be read, or the family was first declared in a shard (§7).

`Engine.decide` promotes only from a family that is fixed, complete and `clean`. Everything
else is held with the reason "selection not quantified".

### 2.2 Why the rule is wider than the plan's wording

PLAN-01 asks that no *member* has a prior outcome on the same snapshot. That is necessary and
not sufficient: a relative of an examined rule is informed by the examination, and the family
test does not know it. Measured on 1 000 null worlds (report seeds, 3 200 rows, the 102-rule
grid as the wide look; `acceptance.json`, section `a_declaration_guard`):

| Family declared after the wide look | B1 rule | Guard on exact repeats | Guard on behavioural twins (≥ 0.9) | Implemented |
|---|---|---|---|---|
| Best 1 / 3 / 5, unchanged (probe C) | 99.5% / 93.1% / 83.2% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| Best 1 / 3 / 5, one threshold moved by 1e-6 | 99.5% / 93.1% / 83.2% | 99.5% / 93.1% / 83.2% | 0 / 0 / 0 | 0 / 0 / 0 |
| Best 1 / 3 / 5, every window halved | 56.2% / 59.6% / 56.6% | 56.2% / 59.6% / 56.6% | 53.2% / 49.1% / 40.1% | 0 / 0 / 0 |
| Honest family of 102, declared first, own ledger | — | — | — | 10.2% (95% interval 8.5–12.2%) |

Each zero is 0 of 1 000 (95% upper bound 0.38%); intervals for the other cells are in the JSON.
The promotion level is 10%. A guard on exact repeats is passed by changing one digit. A guard
on behavioural twins is passed by a different parameterisation of the same idea (median
similarity to the closest examined rule 0.77–0.88) and still promotes four to five times too
often. Only the time order of declaration and outcomes closes it, which is also what the grade
says: "enumerated before any outcome was computed".

### 2.3 What follows for working practice

- Declare every fixed family of a campaign before running any of them. Families declared
  together are all clean (tested).
- A later idea on the same rows is exploratory there. It can be quantified on rows no outcome
  has reached (a validation part: `data.start >= first_clean_time(...)`), on new data, or by a
  procedure SEARCH-01 calibrates as a whole.
- A reopened family (`reopens=`) inherits the exposure of its predecessor by this rule, which is
  what proposed policy §10 requires.

### 2.4 Limits

- The guard sees the ledger it is asked about. Outcomes seen elsewhere (an unmerged shard, the
  legacy studies in `lab/legacy_exposure.json`, a model's knowledge of history) are invisible to
  it. On real history every family would overlap legacy exposure; this is not encoded.
- One dataset identifier is assumed to keep one time axis. The same data under another
  identifier is not recognised; that needs lineage from DATA-01.
- Reserve accesses are not mapped to rows, because `access` records carry a zone identifier and
  not its boundaries. Releasing a queried reserve into exploration is therefore not guarded.
- The guard establishes that the family's composition did not depend on recorded outcomes. It
  says nothing about the validity of the family test itself (STAT-01).

## 3. Campaigns

`campaign.open_campaign(ledger, id, title, question, {"families", "trials", "promotion_alpha"})`
writes `campaign_opened`. `open_family(..., campaign=id, alpha=share)` checks the budget before
the family exists: number of families, declared trials (the universe of a fixed family; one free
trial for an adaptive one) and the sum of family levels. A refusal is written as a
`memory_note` and raised. `decide` uses the family's own level and holds everything when the
campaign has outgrown its trial budget. `campaign_state` returns what was declared and used,
resource totals and the bound.

The bound is the union bound: if every family test is valid at its level and every family was
declared before outcomes, the chance of any false promotion in the campaign is at most the sum
of the levels. Measured on 1 000 null worlds with three families of 26 rules declared together
(`campaign_level`): any promotion in 9.4% (7.7–11.4%) with a declared total of 10% split in
three, against 28.2% (25.5–31.1%) when each family uses the policy level.

Not provided: any control across campaigns or over time, any statistic for adaptive search
(SEARCH-01), enforcement of trial budgets inside `Engine.run` (outside this task's patch
surface; the budget is checked at opening and at decision).

## 4. One bet, one candidate

### 4.1 Fingerprint and similarity

`memory.fingerprint(spec, panel)` is the rule's exposure path on a reference panel: for each
bar, the summed centred position of the tranches held over it. `memory.similarity` is the
absolute correlation of two paths over the rows where both rules are active. When returns are
unpredictable this is the correlation of the two rules' per-bar test statistics, so it measures
how much a second look repeats the first. The evaluation window of a spec is ignored (the same
rule on other dates is the same rule), a mirrored rule is the same bet, and a longer warm-up
alone does not lower the similarity. The panel is the snapshot the rules ran on; fingerprints
from different panels are not comparable and are recomputed, never stored as truth.

The fingerprint uses only the frozen result keys of `engine.compute` (ICD-B), not
`tranche_weights`, so a change of centring by STAT-01 does not move it.

### 4.2 Clusters and the threshold

`memory.clusters` returns the connected components of "similarity ≥ threshold". The threshold
(`campaign.DEFAULT_SIMILARITY = 0.9`; policy key `exploration.behaviour_similarity` overrides
it) was chosen on 30 tuning spec sets (`tuning.json`). The criterion written before the tuning
run (largest threshold with recall ≥ 0.99 in every tier and precision ≥ 0.99) selects 0.95,
where 3 of 30 sets have a missed duplicate. It was replaced, after the tuning table and before
any report seed, by "largest threshold at which every tuning set is recovered exactly", which
selects 0.90. Reason: a missed duplicate lets a re-parameterised rule count as a new bet; a
false merge only holds a candidate back. Both selections are in the file.

Report seeds, 200 spec sets of 126 members (18 ideas on six independent columns; duplicates by
construction in three tiers: position provably unchanged, a control with random warm-up, a
window moved 2–10% or a threshold moved slightly), section `e_clusters`:

| Measure at 0.9 | Value |
|---|---|
| Pair precision (against rules on other, independent columns) | 1.000 (0 false merges in 1 323 000 pairs) |
| Pair recall, all tiers / exact / wrapped / near | 1.000 (75 600 pairs) / 1.000 / 1.000 / 1.000 |
| Spec sets recovered exactly | 200 of 200 (95% lower bound 98.1%) |
| Pairs on one column with another rule shape, merged | 0 of 176 400 |

Pairs inside a set are dependent, so only the count of sets carries an interval. These sets are
easy by construction. Edits whose status is a matter of judgement were left unlabelled and are
reported as they fall:

| Unlabelled edit of a rule | Median similarity to its base | Share treated as the same bet |
|---|---|---|
| Horizon 7 → 28 | 0.59 | 0% |
| Decision every 7th bar | 0.73 | 1.3% |
| Window halved | 0.80 | 0.9% |
| Signal lagged 10 bars | 0.29 | 0% |
| Conditioned on the regime | 0.73 | 0.1% |
| Same rule on a column correlated 0.8 / 0.9 / 0.95 / 0.99 with its own | 0.69 / 0.81 / 0.89 / 0.96 | 0% / 0% / 22% / 100% |

The last row is the practical limit: two columns must correlate above about 0.95 before the
same rule on them is recognised as one bet, although at 0.9 the two statistics already
correlate 0.8.

### 4.3 Concept by the columns that matter

`memory.effective_sources` scrambles, one at a time, each column the signal reads and keeps
the columns whose scrambling moves the exposure path. A factor of constant sign or an input a
model ignores drops out. `memory.behavioural_concept` is the concept key over those columns.
Conditions and controls never enter a concept (core patch to `spec.concept_key`).

### 4.4 Promotion and reserve budgets

`decide` promotes at most one candidate per behavioural concept and per behaviour, across the
families of the ledger on one dataset: a row is held if a stronger row of the decision, or a
candidate another family promoted, has the same concept or a similarity at or above the
threshold. A behavioural twin on another column marks that column's concept as taken. Since
only promoted candidates can be frozen and only frozen candidates reach `reserve_check`, a
rule held here has no path to the reserve.

Measured on 500 planted worlds (section `b_vacuous_wrappers`): a family of six rules plus the
same rules wrapped in an always-true condition and in a factor of constant sign never promoted
more candidates, opened more reserve budgets or contained more behavioural clusters among its
candidates than the six rules alone (0 of 500 each, upper bound 0.76%). Under the B1 rule the
unwrapped family promoted the planted column more than once in 61.4% of worlds and the wrapped
family opened more than one reserve budget in 99.6%.

### 4.5 Limits

- `Engine.reserve_check`, `freeze` and `evaluate_family` are outside this task's patch surface,
  so the reserve budget is still keyed by the recorded concept key. The promotion gate keeps
  wrapped copies from being frozen; the budget key itself is not behavioural. CORE-02 or
  CONF-01 should record the behavioural concept in `candidate_frozen` and budget on it.
- The policy flag is still "one candidate per concept". Behaviour is added to it, it does not
  replace it: a level rule and a tail rule on one column remain one concept by policy although
  their similarity is about 0.7.
- The similarity equals the correlation of test statistics only for the per-bar statistic under
  unpredictable returns of constant variance. For `forward_min_return`, control baselines and
  fitted signals (`linear_wf`, plugins) it is a proxy with no benchmark cell.
- Single linkage can chain. No adversarial chain was tested.
- `effective_sources` is validated on constant-sign factors only.

## 5. Null records, closure and reopening

`memory.nulls(ledger)` derives one record per trial that showed no signal: concept, target,
horizon, baseline, conditioning, sample (rows, non-overlapping windows, coverage, period),
estimate, interval, `mde80`, the minimum useful effect the spec declared, data-quality flags and
the code fingerprint.

| Class | Meaning | Discourages a retry |
|---|---|---|
| `excluded` | The interval rules out the declared useful effect, the snapshot was profiled (`measurement` record), the price column has no gap and no blocking flag is set | Yes, while standing, for effects at least as large as the excluded one |
| `not_detected` | Everything else, including any result on unprofiled data or on a price column with a gap | No |

A record is `reopened` when a `memory_note` declares its code fingerprint or its snapshot
defective (`code_superseded`, `data_superseded`; policy §10 condition 2) or reopens a scope
explicitly with a condition number. `memory.more_information` checks condition 1 against the
rows now available. Condition 3 is structural: a null covers only the same target, horizon,
baseline and conditioning. Conditions 4–6 need a stated note.

Probe D in this model: one missing close turns all six results of the test family into
`not_detected` with the flag `price_gaps`; none can be recorded as an exclusion (tested).

`memory.close_family` writes `family_closed` (reason, statement, counts by class, code
fingerprints, ledger head). Closing is a statement, not a lock: `Engine.run` is outside the
patch surface and does not refuse later trials. `open_family(..., reopens={family, condition,
statement})` links a new family to a closed one.

Limits: "excluded" is the engine's per-trial 95% interval. It inherits every inference defect
PLAN-01 lists (probes A and B), is not adjusted for the number of nulls, and is only as
meaningful as the useful effect the spec declared.

## 6. Memory query API

| Call | Returns |
|---|---|
| `campaign.view(ledger)` | The derived index (rebuilt from records, extended as the ledger grows) |
| `campaign.family_guard`, `first_clean_time` | Declaration evidence; the first time no outcome has reached |
| `campaign.campaign_state(ledger, id)` | Budget, use, quantified families, bound |
| `memory.exposure(ledger)` | Looks per dataset, concept, target and horizon (trials, families, snapshots, period, verdicts, median `mde80`); reserve queries per generation and concept |
| `memory.nulls(ledger)` | Null records with class, quality, code, status |
| `memory.lookup(ledger, spec, panel=None)` | Advice before running: `duplicate`, `excluded`, `near_duplicate`, `retry_allowed`, `new` |
| `memory.fingerprint`, `similarity`, `clusters`, `effective_sources`, `behavioural_concept` | Behaviour |
| `memory.context_pack(ledger, limit, boundaries)` | What a generator may see (§8) |
| `ledger_merge.merge`, `merge_all`, `state_digest` | §7 |

## 7. Merging shards

A shard is an ordinary ledger written by one worker. The evaluator ledger is the only place
where families are declared with authority, evaluated, decided, frozen and checked against the
reserve. `merge(target, shard_path)` reconciles states and appends one `shard_merged` record.

| Situation | Result |
|---|---|
| Trial unknown to the target | Copied (reservation and terminal record) |
| Same trial, same result | One trial; membership of the shard's family is recorded |
| Same trial, different results | Trial becomes invalid, both hashes are reported; never resolved by arrival order |
| Completed in one place, failed or interrupted in another | Completed |
| Family declared identically in the target | Trials join it; the target's guard stands |
| Family first seen in a shard | Recorded with guard `unverified`: never quantified |
| Family declared differently | Reported; `decide` holds everything |
| Evaluation, decision, freeze, closure in a shard | Not replayed; counted in the report |
| `access` or `confirmation_declared` in a shard | Replayed so budgets count it, and reported as a violation |
| Same shard again / shard grown / shard rewritten | Nothing appended / merged from where it stopped / refused |

"Independent of shard order" is defined on `state_digest`: every trial (computation, state,
outcome or the set of conflicting outcomes, family memberships), every family (declaration,
guard status, counts), every reserve access. The bytes of an append-only file depend on arrival
order by nature; `merge_all` sorts shards by identity so one call writes the same bytes for any
argument order. Measured on 200 random configurations of three shards, 90 with a conflicting
fourth, in every arrival order (6 or 24): digest equal, re-merge appends nothing, the conflict
is reported exactly, no trial is lost — 200 of 200 each (95% lower bound 98.1%). In 104 merged
ledgers with a promoted candidate, five reserve requests were granted exactly 2 times, the
policy limit.

A reserve look taken inside a shard cannot be undone. The merge counts it against the single
budget and reports it; with two shards that each spent two looks the evaluator ledger shows
four and grants none (tested). Preventing the look is the job of role and snapshot separation.

Assumptions: workers repeat the target's declaration exactly, including campaign and level; a
shard is identified by the hash of its genesis record; a worker cannot see outcomes that are
not yet in the ledger it declares in.

## 8. Context packs

`memory.context_pack` returns rule structure and exploration-zone outcomes:

- only trials whose snapshot was an exploration view and whose spec names the exploration zone
  (optionally also before a stated boundary), and evaluations and decisions of families made
  only of such trials;
- per trial: the canonical computation core, verdict, rounded t, rows, windows, `mde80`, flags,
  null class;
- no reserve access, vault content, frozen candidate, note or closure statement; no title,
  hypothesis, provenance or `extensions`; feature labels and family names replaced by hashes;
  plugin parameters replaced by a hash.

Before returning, every string and full-precision number that occurs in the ledger only outside
the allow-listed fields is searched for in the pack; a hit raises. Measured: 3 564 canaries
planted in 200 ledgers (forged and real reserve accesses, a trial run on the evaluation view,
notes, closure statements, freeze plans, and the free-text fields of later exploration specs),
none in a pack (0 of 200 packs, upper bound 1.9%).

Limits: a proposer who has seen protected numbers can encode them in a rule's parameters; no
filter removes that. The check compares values, not meanings. Generators get no free text at
all; if GEN-01 needs mechanisms in prose, text written before the first reserve access can be
admitted by time order, which is not built.

## 9. Records

New kinds (ICD-D, owned by MEM-01):

| Kind | Body |
|---|---|
| `campaign_opened` | `campaign`, `title`, `question`, `budget {families, trials, promotion_alpha}`, `policy` |
| `family_closed` | `family`, `reason` (completed, abandoned, superseded), `statement`, `counts`, `nulls {excluded, not_detected, reopened}`, `promoted`, `code_fingerprints`, `ledger_head_before` |
| `shard_merged` | `shard`, `source {records, head, from_record}`, `families`, `trials`, `replayed`, `not_replayed`, `conflicts`, `violations`, `appended` |
| `memory_note` | `note` in (code_superseded, data_superseded, reopen, refusal, annotation) and its fields |

Additive fields in existing kinds: `family_opened.guard`, and where used `campaign`, `alpha`,
`reopens`; `decision.rule.alpha` is the family's level, `decision.concepts` maps each promoted
trial to its behavioural concept, `decision.campaign`; `trial_invalid.results` and
`trial_duplicate.merged_from` in records written by a merge; `access.shard` on a replayed
access. `procedure_declared` and other tasks' kinds are copied by the merge unread.

## 10. Core patch and what changes after it

One commit, core files only: `Engine.open_family` and `Engine.decide` delegate to
`lab/campaign.py`; `spec.concept_key` reads the signal's columns only; `ledger_tools.summary`
adds guard status, campaigns, merges and closures. `lab/ledger.py` is not changed.

| After the core patch | |
|---|---|
| 50 lab tests of B1 | Pass unchanged |
| Trial keys, ledger hashes | All change: `engine.py` and `spec.py` are on the compute path |
| `python -m lab demo` | Planted world promotes one candidate (`f2 z90>0 h7`, replicated, R1) instead of two; four held as redundant; 432 records instead of 434. Null world unchanged: 29 naive hits, nothing promoted. Replay matches. |
| `probes.py C` | 0 of 300 for the post-hoc families (before: 99.0%, 91.7%, 80.7%). The probe's own "honest" family is also 0 of 300, because the probe declares it after the wide look in the same ledger. The honest rate, declared first, is 10.2% in §2.2. |
| A fixed family without specs | `ValueError` (was `TypeError`) |

## 11. Acceptance

| Criterion | Result | Evidence |
|---|---|---|
| (a) Probe C promotes no more often than the honest full family | 0 of 1 000 for each of nine re-declared families (upper bound 0.38%) against 10.2% (8.5–12.2%) | §2.2, `probes.py C` |
| (b) A vacuous condition or control creates no new cluster or reserve budget | 0 of 500 worlds with more candidates, budgets or clusters (upper bound 0.76%); similarity 1.00; unit test including the freeze refusal | §4.4 |
| (c) Merge deterministic, order-independent, idempotent, reports conflicts | 200 of 200 configurations in every order; byte-identical canonical merge | §7 |
| (d) A reserve budget cannot be spent twice through shards | Granted exactly 2 in 104 ledgers; looks taken in shards are counted and block further grants | §7, with the stated limit |
| (e) Cluster precision and recall on known duplicates | 1.000 / 1.000 on 200 sets, with the unlabelled cells of §4.2 | §4.2 |
| (f) A canary in reserve-zone records never appears in a pack | 0 of 3 564 canaries | §8 |

Commands:

```
python -m unittest discover -s tests -p 'test_lab_*.py'
python tests/test_lab_memory_acceptance.py --tune --out docs/lab/results/mem01/tuning.json
python tests/test_lab_memory_acceptance.py --report --out docs/lab/results/mem01/acceptance.json
python docs/lab/plan01/probes.py C --scale 1.5
python -m lab demo --out <new directory>
```

Tuning seeds start at 107 000 000, report seeds at 107 500 000, test seeds at 107 900 000.
Both result files carry the hash of the code that produced them (`code.sha256`).

## 12. Unvalidated assumptions, unsupported methods, incomplete cells

- Every rate above is measured on `null_garch` and `linear` worlds of `lab/worlds.py` with the
  102-rule grid. No price-derived rule, no slow level rule under regime drift, no missing bars
  in the rate simulations. The honest family's 10.2% is the present inference on a world where
  it is known to be near nominal; it is not a validation of that inference.
- The campaign bound is conditional on valid family tests. It was measured with three families
  on one null world type.
- Cluster precision was measured against independent columns only. Recall was measured on
  duplicates this task constructed. Correlated columns have one unlabelled measurement (§4.2).
- No cell for fitted signals, plugins, `forward_min_return` or control baselines in behaviour.
- The 0.9 threshold is a convention for "same bet", tuned on the sets above.
- Null classes rest on the engine's interval (§5).
- Process isolation between explorer and evaluator is not verified by this task.
- The merge was exercised with up to four shards of at most 21 trials.

## 13. Disagreements with PLAN-01 and requests to the coordinator

1. The guard is wider than "no member has a prior outcome on the same snapshot" (§2.2).
2. Clusters supplement the concept key instead of replacing it, and the reserve budget key is
   unchanged, because the functions that write and read it are outside the patch surface (§4.5).
3. `lab/campaign.py`, `lab/memory.py` and `lab/ledger_merge.py` now hold the promotion rule and
   should be added to `protected_paths` in the policy file, which this task may not edit.
4. `lab/ledger.py` was left unpatched; nothing required it.
5. `docs/lab/plan01/probes.py C` should declare its honest family in a ledger of its own.
6. `docs/lab/results/mem01/` and the simulation code in `tests/test_lab_memory_acceptance.py`
   are not named in the ownership table; they follow the pattern of the other tasks.
7. `memory.context_pack` imports the private `spec._canonical_core` instead of copying it.
