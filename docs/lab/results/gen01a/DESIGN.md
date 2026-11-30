# GEN-01A — hypothesis grammar and systematic research-space design

Preparatory part of GEN-01 (PLAN-01 §7). **Not GEN-01 acceptance.** Synthetic and declarative
only: no model was called, no market data were read, no hypothesis was tested, and nothing here
changes the active policy, the registry, the journals, the monitor or any existing file of
`lab/`. The format identifiers end in `/0`: drafts that GEN-01, CORE-02 and STAT-02 may change.

Statements are marked **[T]** tested by `tests/test_lab_gen01a.py`, **[A]** arithmetic
reproduced by `python -m lab.gen01a --check docs/lab/results/gen01a`, **[J]** judgement,
**[P]** proposal for another task, **[U]** unverified.

No number in this document is an error rate, a power, a minimum detectable effect or a
discovery rate. Those depend on the inference method that STAT-02 has not delivered. What can
be said without it is: what a hypothesis is, when two hypotheses are the same, how many there
are, what they cost to compute, and what a synthetic world would have to look like to tell a
research contribution from a repeated belief.

## 1. What exists

| Part | Module | Artifact in this directory |
|---|---|---|
| Mechanism taxonomy as data | `lab/gen01a_taxonomy.py` | `taxonomy.json` |
| Hypothesis grammar: validation, canonical form, identities, decomposition, lowering | `lab/gen01a_grammar.py` | `grammar.json`, `examples.json` |
| Research-space generators | `lab/gen01a_generators.py` | `spaces.json` |
| Redundancy between declarations | `lab/gen01a_redundancy.py` | `examples.json` |
| Proposal format for language models | `lab/gen01a_proposal.py` | `proposals/` |
| Semantic synthetic worlds, structural judge | `lab/gen01a_worlds.py` | `worlds.json` |
| Representative spaces, cost arithmetic, build and check | `lab/gen01a.py` | `tables.md`, `MANIFEST.json` |

44 tests, 24 s. Every table below is in `tables.md`, generated from the JSON files.

## 2. Mechanism taxonomy

### 2.1 Shape

The taxonomy is four tables and one list [T]:

- **Concepts** (30): a closed vocabulary of quantities, each with a data domain, a mechanism
  group, a *kind* and an *economic quantity*. The 16 domains of the assignment map onto the six
  mechanism groups of the active policy plus `book` (resting quotes are kept apart from
  executed trades, as AGENTS.md requires; the policy list does not name them [J]).
- **Kinds** (8): how a series behaves (`price`, `stock`, `flow`, `rate`, `level`, `cumulative`,
  `depth`, `event`). The kind decides which states make sense.
- **States** (16): named, typed transform templates with a comparison and a short parameter
  ladder, most plausible first: `above_ma`, `rising`, `run_up`, `sell_off`, `surge`,
  `contraction`, `net_pos`, `burst`, `drain`, `positive`, `high`, `low`, `increasing`, `deep`,
  `on`, `recent`. "Funding is high" is `funding_rate:high` = z-score over 90 (or 365) bars
  above 1. A state that does not fit a kind is an error (`net_pos` of an unsigned volume).
- **Regimes** (9) and **controls** (2): short declared libraries of conditions and of things a
  rival explanation may name.
- **Mechanisms** (35): falsifiable claims. Each has a theme, the relation types it exemplifies,
  a target class, a horizon set, role options (concept, state), a claim, an economic channel,
  rival explanations, the ways it can be refuted, and the *narrative*: the direction
  conventional commentary expects.

`quantity` is what makes economic redundancy visible. `cvd` and `taker_net_flow` are two views
of one quantity (the change of CVD over *k* bars is the sum of net taker flow over *k* bars);
so are `etf_holdings` and `etf_net_flow`.

### 2.2 Coverage

| Owner objective | Theme | Mechanisms |
|---|---|---|
| Buying after confirmation of an upward trend | `trend_confirmation` | TRD-1..3 |
| Buying corrections within an upward trend | `dip_in_uptrend` | DIP-1..3 |
| Buying after deep drawdowns | `deep_drawdown` | DDN-1..4 |
| Risk of further declines | `decline_risk` | RSK-1..6 |
| Overheating | `overheating` | OVH-1..5 |
| Regime transitions | `regime_transition` | REG-1..6 |
| Microtrends of 1–4 weeks | `microtrend` | MIC-1..5 |
| Buy now, wait or split | `entry_choice` | ENT-1..3 |

Every relation type and every target class has at least one mechanism, and the consistency
check fails if one loses its last [T].

| Relation type | How the grammar writes it | Example |
|---|---|---|
| single indicator | one atom in `when` | OVH-1 funding high |
| cross-domain | features from two mechanism groups | TRD-2 spot flow inside a price trend |
| conditional | `given` | DIP-2 long liquidations inside an uptrend |
| interaction | `all` of atoms, or a `product` | DDN-4 drawdown, liquidations and volume together |
| divergence | atoms with opposite sides, or a negative `product` | TRD-3 price up, flow down |
| leading or lagging | a `lag` transform on the signal | REG-5 liquidity growth 7 or 28 bars earlier |
| regime dependence | `versus: "outside"` | DIP-1 a sell-off inside against outside an uptrend |
| change of behaviour | `versus: "outside"` on a declared era flag | REG-3 funding before and after a structural date |

| Target class | Outcome kind | In contract v1 |
|---|---|---|
| `expected_return`, `trend_continuation`, `reversal` | `forward_log_return` | yes |
| `downside_risk` | `forward_min_return` | yes |
| `volatility` | `forward_realized_vol` | no: a forecast spec of CORE-02 (DEC-01 §8.2) |
| `decision` | deferral value against buying at once | canonical deferral through `extensions["DEC-01"]` |

The three return classes share one outcome kind on purpose. Class is a statement of intent and
is not part of a hypothesis's identity, so "trend continuation" and "expected return" on the
same state are one test [T].

### 2.3 Narratives are recorded, never assumed

1. Every programmatic hypothesis is two-sided (`direction: "any"`), including the 2 750
   members of the largest space [T]. The narrative stays in the taxonomy.
2. Every mechanism carries rival explanations. A rival that a declared control could account
   for names it, and `components` turns it into a computation: the same state after the control
   is removed (§3.5). Three rivals recur because they apply almost everywhere: a long-biased
   state inherits drift; the state restates the trailing return; the state is a volatility
   regime.
3. `associations()` reduces the narratives to one sign per (concept, target class) and raises
   if the taxonomy ever records two opposite beliefs about one pair [T]. It is used to *mark*
   proposals that repeat a belief (§6.3) and to build worlds where the belief is false (§7).
4. Six mechanisms carry `ceiling: "descriptive"` (deep drawdowns, slow valuation): PLAN-01
   §4.10 says no test has power there, and the generated hypotheses say so in `assumptions`.

Limits [J]: 35 mechanisms are one person's reading of the mechanisms worth stating, not a
census. News has no concept because the assignment lists no such domain. Nothing says a
concept is available: that is DATA.md and `lab.pit` (§3.4).

## 3. Hypothesis grammar

### 3.1 A hypothesis

```json
{"grammar": "btc-lab/hypothesis/0",
 "title": "Dips inside an uptrend recover",
 "mechanism": {"ref": null,
               "statement": "Inside an uptrend a sharp weekly decline is followed by higher returns.",
               "channel": "Sellers in an uptrend meet persistent underlying demand."},
 "features": [{"name": "d", "concept": "close",
               "transforms": [{"op": "logret", "k": 7}, {"op": "rank", "w": 365}]},
              {"name": "t", "concept": "close", "transforms": [{"op": "zscore", "w": 200}]}],
 "when": {"feature": "d", "op": "<", "value": 0.1},
 "given": {"feature": "t", "op": ">", "value": 0},
 "versus": "outside",
 "target": {"class": "expected_return", "horizon": 28},
 "expected": {"direction": "+", "outside": "any"},
 "falsifier": {"statement": "Refuted if the effect is the same outside the uptrend.",
               "refuted_by": ["same_outside_regime", "opposite_sign"]},
 "rivals": [{"statement": "Sell-offs are followed by the same returns in any regime.",
             "control": null}],
 "data": {"domains": ["price"]},
 "provenance": {"origin": "human", "generator": "example"}}
```

| Requirement of the assignment | Field |
|---|---|
| Required features and data domains | `features[].concept`; `data.domains` must equal the domains of the features used |
| Transformations and lookback windows | `features[].transforms`: the causal registry of `lab.features`, at most four per feature |
| Thresholds and relative conditions | atoms `{feature, op, value}` and `{feature, op, than}` |
| Expected direction and horizon | `expected.direction`, `target.horizon` |
| Interactions between features | `{"all": [...]}`, `{"any": [...]}`, `{"not": ...}`, `{"product": [a, b], op, value}`, `{"score": a}` |
| Regime-dependent relationships | `given`, and `versus: "outside"` with `expected.outside` |
| Mechanism and falsifier | `mechanism.statement`, `mechanism.channel`, `falsifier.statement`, `falsifier.refuted_by` |
| Assumptions and alternative explanations | `assumptions`, `rivals[].statement`, `rivals[].control`, `rivals[].predicts` |
| Data availability and eligibility | `data.min_history_bars`, `min_grade`, `max_staleness_bars`, `zone`, `frequency` |
| Provenance | `provenance`: origin, generator, model, prompt and context hashes, knowledge cutoff, parents, taxonomy and space hashes, citation |

`versus` says what the state is compared with: `rest` (the other rows, inside `given` if there
is one), `outside` (the effect inside the regime against the effect outside it) or `controls`
(after the declared controls are removed).

Validation is strict and total [T]: unknown fields are errors, the vocabulary of concepts and
transforms is closed, numbers are finite and bounded, a negative offset is reported as
lookahead, a declared feature that nothing reads is an error, a falsifier code must fit the
structure (`same_outside_regime` needs a regime, `explained_by_controls` needs a control,
`explained_by_components` needs a joint state). `validate` returns every problem and never
raises on content. A hypothesis cannot name a column, a file, a URL or code; a binding from
concepts to columns is supplied by whoever holds the data.

### 3.2 Independence from the inference method

The grammar states a claim and stops. It has no statistic, level, resampling scheme, batch
rule, baseline estimator or sample split. `expected.minimum_effect` is an optional number in
the units of the target (the difference of the mean outcome between the state and what it is
compared with); it is carried through and mapped to nothing, because the unit the accepted
method tests in is not known yet.

`lower` is the only function that knows the experiment contract. When CORE-02 delivers
contract v2, `lower` is rewritten and nothing else is.

### 3.3 Canonical form and identities

`canonical` rewrites a hypothesis into one spelling. Each rule is an identity of the
transforms, and one test checks all of them on data: for 18 hypotheses written in
non-canonical spellings, the state computed exactly as written and the state computed from the
canonical core are equal row for row, missing rows included [T].

| Rule | Example |
|---|---|
| Feature names are labels | `x` and `funding_z` |
| Lags merge and move to the end (every registry transform commutes with a shift) | `lag 3, zscore 30, lag 4` → `zscore 30, lag 7` |
| `neg` moves through odd transforms, vanishes before even ones, folds into the comparison | `neg, zscore 90 < -1` → `zscore 90 > 1` |
| Idempotent pairs collapse; two clips intersect | `abs, abs` → `abs` |
| `sign` before a comparison with zero is dropped; `sq > v` is `abs > √v` | `sign(x) > 0.5` → `x > 0` |
| "Above its own trailing mean" is a positive z-score | `close > rmean 200 (close)` → `zscore 200 (close) > 0` |
| "Above its own value *k* bars ago" is a positive difference; for a positive series, a positive log return | `close > lag 28 (close)` → `logret 28 (close) > 0` |
| A negated comparison of a continuous feature flips | `not (z < 1)` → `z > 1` |
| `all` and `any` flatten, sort, drop repeats and implied bounds | `all[z > 1, z > 0.5]` → `z > 1` |
| A state and its complement are one comparison with the direction reversed | `z < 1` expecting `+` ≡ `z > 1` expecting `-` |

Two rules are deliberately not applied [J]: a comparison of a `rank`, `sign`, `clip` or event
feature is not complemented, because ties make the complement a different set of rows; and
`neg` is not moved through `rank`.

`canonical` also returns **notes** (operations that were removed: the unnecessary
transformations) and **issues** (reasons the hypothesis cannot be a research question): a
state that can never hold, a state that always holds, a regime that excludes the state or
already implies it, a control that is the signal, a product of a feature with itself [T].

| Identity | Equal for | Counterpart |
|---|---|---|
| `hypothesis_id` | the same document | `spec_id` |
| `claim_id` | the same claim in any spelling | — |
| `structure_id` | the same comparison, whatever the direction, text or provenance | `compute_id` |
| `bet_id` | the same economic quantities against the same target: any transform, window, threshold, horizon | `concept_key`, on quantities instead of columns |
| `mechanism_key` | the same mechanism groups against the same target class | mechanism group of `lab.spaces` |

Equivalent spellings lower to one `compute_id` [T], so the ledger's exact-duplicate check and
the declaration-level check agree.

### 3.4 Complexity, data requirements, eligibility

`complexity` counts, on the canonical core: distinct quantities, atoms (a product counts as
two), the longest transform chain, free parameters (transform parameters, non-zero thresholds,
the horizon), boolean depth, controls, and the **level** (atoms + controls + 1 for a contrast).
The budget is 3 quantities, 3 atoms, 3 transforms per feature, 8 parameters, depth 2, 2
controls. It is a judgement about what a reader can interpret and what a few thousand daily
rows can support [J], not a calibrated quantity; `over` lists the dimensions exceeded. No
generator can produce a member over the budget [T].

`requirements` derives what a hypothesis needs: the concepts (a derived concept needs its
base), domains, groups, lookback and maturity in bars, minimum history, minimum knowledge-time
grade, staleness, zone. `eligible(h, catalog)` returns the reasons a hypothesis cannot be
studied on the data a catalog describes. The catalog is plain data
(`{concept: {history_bars, grade, uses, staleness_bars}}`) that a `lab.pit` snapshot manifest
and source registry can supply; a concept that is absent is unavailable, and nothing is
assumed, substituted or interpolated [T]. Example in `examples.json`: a funding series with 90
bars and `uses: ["measure"]` gives two reasons.

### 3.5 Decomposition

`components(h)` removes one element at a time [T]:

| Hypothesis | Components |
|---|---|
| a state inside a regime | `unconditional` (the state alone), `regime` (the regime as a state) |
| inside against outside | `inside`, `outside`, `regime` |
| a joint state of *k* atoms | the *k* joint states of *k*−1 atoms (`without:i`) |
| a product | each factor's sign (`factor:i`) |
| a state after controls | `uncontrolled` |
| any state with a rival that names a control | `rival:i`: the state after that control |

Every component is a valid hypothesis at a strictly lower level, with the parent's id in
`provenance.parents` [T]. `ancestors` follows the lattice to the single states: the three-atom
capitulation hypothesis DDN-4 has three two-atom parents and three single states.
`rival:i` goes the other way: it is how a competing explanation becomes something to compute.

A space declared with `closed: true` contains every component of every member [T]. That is
what makes "an interaction is tested as incremental to its main effects" (PLAN-01 §4.9) a
property of the declared space instead of a promise: the main effects are members.

### 3.6 Lowering to contract v1

`lower(h, binding, dataset, family)` returns contract-v1 specs or names what is missing. It
approximates nothing: a hypothesis that v1 cannot state yields no spec [T].

| Hypothesis | Result |
|---|---|
| one threshold atom, a `product`, or a `score`; optionally one threshold atom in `given`; `rest` | `v1`: one spec (signal, position, condition) |
| `versus: "controls"` | `v1`: baseline `controls` |
| `versus: "outside"` | `partial`: two specs (inside, and outside with the comparison of the regime flipped, so rows exactly at its threshold are in neither); the claim is a contrast → `contrast_inference` |
| `all`, `any`, `not` in `when` | `needs_core02`: `boolean_state` |
| a relative atom that no rule reduces | `needs_core02`: `feature_arithmetic` |
| a composite `given` | `needs_core02`: `boolean_condition` |
| target `forward_realized_vol` | `needs_core02`: `target:forward_realized_vol` |
| a derived concept whose transform is not in `lab.features` and that has no column | `needs_core02`: `transform:drawdown` |
| class `decision` | `v1`: horizon = deadline, `extensions["DEC-01"]` built by `lab.decision.deferral_problem` |

Every spec passes `lab.spec.normalize`, executes at lag 1, keeps the origin of the hypothesis
(an `llm` hypothesis lowers to an `llm` spec, so its ceiling travels with it), and carries
`extensions["GEN-01A"]`: hypothesis, structure and bet ids, mechanism, class, level, groups,
the kinds of series the signal reads, whether it is price-derived, the refuter codes and the
role (`claim`, `inside`, `outside`) [T]. The last three are what an admissibility matrix is
indexed by (PLAN-01 §4.0).

## 4. Research-space generators

### 4.1 Design

A research space is a JSON declaration: a generator and its parameters. `members` gives a fixed
list in a fixed order, `size` counts the emitted documents by arithmetic without building one,
`space_hash` identifies the declaration, and `describe` adds the hash of the member structures
and, with a binding, the hash of the member computations in the form of
`lab.spaces.describe` [T]. A space can therefore be pinned before any member has an outcome,
which is what full-space accounting requires (ADAPTIVE_SEARCH.md §6).

| Generator | What it emits | Approach of the assignment |
|---|---|---|
| `mechanisms` | Taxonomy mechanisms: tier `core` (one member per role binding) or `ladder` (every ladder value, horizon, lag, schedule) | the primitive |
| `conditional` | Single states of a base space inside declared regimes, `versus` rest or outside | conditional rules |
| `residual` | Single states of a base space after declared controls | residual relationships |
| `pairs` | Two single states: `joint` (both hold), `agreement` (sign of a product), `within` (one inside the other, both ways); links `taxonomy`, `cross_group` or `all` | incremental combinations |
| `expand` | The same steps applied only to admitted parents | hierarchical search |
| `union` | Several spaces, first occurrence kept | — |
| `closed: true` | Adds every component of every member | decomposition |

Why this is not a Cartesian product [J]:

- **Typed states.** A concept meets only the states of its kind, and a state has a ladder of
  one to two values per parameter, not a grid. SEARCH-01 measured that parameter variants of
  one concept are nearly free and that each further independent concept costs power at every
  effect size (ADAPTIVE_SEARCH.md §5.3), so ladders are short and concepts are counted.
- **Mechanisms choose the bindings.** A mechanism lists the (concept, state) options of each
  role; no generator pairs every indicator with every other.
- **Growth by one declared element.** A regime comes from a library of nine, a control from a
  library of two, a partner from single states already in the base. A state is never
  conditioned on its own quantity [T].
- **Links.** By default a pair needs its two quantities to stand side by side in some
  mechanism (39 quantity pairs).
- **One orientation.** Only one side of a two-sided state is generated, since the other is the
  same test (§3.3).

`expand` is the hierarchical search of PLAN-01 §4.9. Its `admitted` parameter is a list of
structure ids: data, part of the declaration and of its hash. Which parents deserve expansion
is decided by a declared search procedure on statistics (SEARCH-01, STAT-02); no generator
reads an outcome. Every member of an expanded space has an admitted parent [T].

### 4.2 Size and computational implications

Binding: every non-derived concept as a column. [A]

| Space | Emitted | Distinct | Bets | v1 | Partial | Needs CORE-02 | Specs | Compute, s | Memory, GB |
|---|---|---|---|---|---|---|---|---|---|
| `core` | 62 | 62 | 50 | 44 | 5 | 13 | 54 | 0.01 | 0.01 |
| `core_closed` | 62 | 107 | 72 | 81 | 5 | 21 | 83 | 0.01 | 0.02 |
| `ladder` | 445 | 445 | 50 | 303 | 28 | 114 | 339 | 0.06 | 0.08 |
| `conditional_core` | 249 | 249 | 181 | 190 | 0 | 59 | 190 | 0.03 | 0.04 |
| `contrast_core` | 249 | 249 | 181 | 0 | 190 | 59 | 380 | 0.06 | 0.09 |
| `conditional_ladder` | 1 247 | 1 247 | 181 | 936 | 0 | 311 | 936 | 0.16 | 0.22 |
| `residual_ladder` | 266 | 266 | 38 | 228 | 0 | 38 | 228 | 0.04 | 0.05 |
| `pairs_joint_linked` | 244 | 244 | 11 | 0 | 0 | 244 | 0 | 0 | 0 |
| `pairs_joint_all` | 995 | 995 | 70 | 0 | 0 | 995 | 0 | 0 | 0 |
| `pairs_within_linked` | 488 | 488 | 22 | 440 | 0 | 48 | 440 | 0.07 | 0.10 |
| `pairs_agreement_all` | 65 | 65 | 15 | 65 | 0 | 0 | 65 | 0.01 | 0.02 |
| `staged_5` | 50 | 50 | 10 | 45 | 0 | 5 | 45 | 0.01 | 0.01 |
| `staged_20` | 268 | 260 | 49 | 176 | 0 | 84 | 176 | 0.03 | 0.04 |
| `wide` (closed union) | 2 511 | 2 750 | 326 | 2 138 | 28 | 584 | 2 121 | 0.35 | 0.50 |

What the table shows:

1. **Computation is not the constraint.** Compute and memory are arithmetic from SEARCH-01's
   measurements on two cores with the present inference path: about 6 000 members a second
   including 1 999 sign patterns, about 0.24 MB per member, about 30 000 members per 8 GB
   process. Every representative space fits one process in under a second. These constants will
   change with STAT-02's method; the conclusion needs a change of three orders of magnitude to
   fail. Declaring, enumerating and validating is about 5 700 hypotheses a second on this
   machine, lowering about 3 900 specs a second (`python -m lab.gen01a --timing`; machine
   dependent, not part of any artifact).
2. **Evidence is the constraint, and the unit that matters is the bet.** `ladder` has seven
   times the members of `core` and the same 50 bets. `conditional_ladder` has 1 247 members and
   181 bets. How multiplicity is charged (member, behavioural cluster, bet, mechanism group) is
   SEARCH-01's and STAT-02's decision; the generators report all of them so that it can be
   made. For scale only: the two-sided normal critical value at a 10% level shared equally by
   *m* tests is 3.11 for 54, 3.62 for 339 and 4.07 for 2 121 (`union_bound_z`). That is the
   union bound, not the lab's inference; it ignores dependence and says nothing about power.
3. **What is avoided.** With 30 concepts, chains of up to two registry transforms at five
   window values, five thresholds on two sides and five horizons, the unrestricted product has
   2.3 million single states, 1.1 × 10¹² conditional rules and 5.5 × 10¹¹ pairs
   (`naive_product`). The widest declared space is eight orders of magnitude smaller than the
   conditional product [T]. The 995 joint pairs that typed states allow fall to 244 when a
   mechanism must link the two quantities.
4. **What the present contract cannot state.** In `wide`, 584 members wait for CORE-02 (a
   member can need more than one thing): 256 need the `drawdown` transform, 279 a volatility
   target, 90 a boolean position, 12 a boolean condition; 28 more lower to two specs each and
   wait for a contrast. Joint states are entirely outside v1, which is why `pairs` has the
   `within` and `agreement` forms: they are the interaction questions v1 can run today.
5. **Hierarchy bounds growth.** Expanding 5 admitted single states gives 50 members and 20
   give 260, against 1 247 + 266 + pairs for expanding everything.

## 5. Redundancy and complexity

`lab/gen01a_redundancy.py` compares declarations. It keeps no record and adjusts no test.

| Asked for | Sense | How it is found |
|---|---|---|
| Exact duplicates | `identical`, `duplicate` | same document; same claim in the same spelling under other names or text |
| Equivalent parameterisations | `equivalent` | same `claim_id` after canonical rewriting (§3.3) |
| Contradictory predictions | `opposite` | same `structure_id`, directions `+` and `-` |
| Covered by a two-sided member | `same_structure` | same `structure_id`, one of them `any` |
| Economically redundant | `same_bet` | same `bet_id`: other windows, thresholds, transforms or horizon of one idea, including two views of one quantity |
| Closely related mechanisms | `related` | same `mechanism_key` |
| Unnecessary transformations | notes | operations canonical rewriting removed |
| Excessive complexity | `over` | dimensions of the budget exceeded |

`screen(hyps, known, per_bet)` makes one pass and gives each hypothesis a verdict: `new`, the
sense in which an earlier one covers it, `opposite`, or `crowded` (more than `per_bet`
parameterisations of one bet at one horizon). `reduce` keeps the new ones inside the budget.
With `per_bet=1`, `ladder` falls from 445 members to one per bet and horizon [T].

What is reused and what is not built:

- **MEM-01.** What was run and what it showed stays in the ledger and `lab.memory`. `lookup`
  remains the check before a spec runs; behavioural clusters remain the unit of promotion.
  `behavioural(specs, panel)` here is a ten-line call into `memory.fingerprint` and `clusters`.
  It exists to show the division of labour: on a synthetic panel where CVD is the running sum
  of net taker flow, "CVD higher than 28 bars ago" and "net taker flow positive over 28 bars"
  fall into one behavioural cluster [T]. Declarations call them `same_bet` only because the
  taxonomy says the two concepts are one quantity; two columns that carry the same series
  under unrelated names are visible to MEM-01 alone.
- **SEARCH-01.** No level is split, no statistic is pooled and no adjustment is computed here.
  The identifiers are inputs to that accounting.
- `structure_id`, `bet_id` and `mechanism_key` deliberately mirror `compute_id`,
  `concept_key` and the mechanism group, one level up (before a binding and before a dataset).

Limit [J]: declaration-level redundancy is necessary and not sufficient. A z-score over 90
bars and one over 120 are different structures and nearly the same bet; only behaviour on a
panel says how nearly.

## 6. Proposal format for language models

### 6.1 Trust model

A model reply is untrusted text. `review` treats it as follows [T]:

- parsed as JSON under 200 000 bytes and 12 levels, with repeated keys and non-finite numbers
  refused; one enclosing code fence is tolerated, any other prose rejects the whole reply;
- the reply is `{"format": "btc-lab/proposal/0", "hypotheses": [...]}` with 1 to 40 items;
- an item is a hypothesis of §3 without `grammar` and `provenance`. Provenance is never taken
  from the model: the harness that made the call supplies the envelope (model id, prompt hash,
  context-pack hash, knowledge cutoff) and the origin is always `llm`. An item that tries to
  set its own provenance is invalid;
- concepts and transforms are closed vocabularies, so no item can name a column, a file or a
  URL; free text is length-limited and inert;
- nothing is executed, imported, opened or fetched at any point. The `hostile` fixture holds a
  shell command in an unknown field, Python in a concept name, an `eval` transform, a URL as a
  source, a forged provenance and a negative lag; all six are invalid.

Beyond the grammar, a proposal must commit to a direction (`+` or `-`), give the economic
channel, state its data domains and give at least one rival explanation.

### 6.2 Review

| Status | Meaning |
|---|---|
| `invalid` | does not validate, or its state is always true or degenerate |
| `contradictory` | its state can never hold, or it predicts the opposite of another item or of a known hypothesis with the same structure (both items of a pair are marked) |
| `too_complex` | over the complexity budget |
| `redundant` | repeats a known or earlier item in any of the senses of §5, or is the fourth or later parameterisation of one bet at one horizon |
| `accepted` | a new hypothesis, returned normalised with origin `llm` |

`known` is any list of hypotheses already declared, typically the members of the programmatic
space a proposal is meant to add to: a model that proposes "high funding, lower returns"
against the core space is told it is `same_structure` to member OVH-1 [T].

Fixtures (`proposals/*.txt`, expected and actual reviews in `proposals/expected.json`) [T]:

| Fixture | Items | Result |
|---|---|---|
| `valid` | 3 | accepted: a single state, a regime contrast, a state after a control |
| `fenced` | 3 | the same inside one code fence |
| `invalid` | 5 | no direction, no rival, wrong data domains, an unused feature, a state that is always true |
| `hostile` | 6 | all invalid (§6.1) |
| `redundant` | 10 | 4 accepted, 6 redundant: renamed features, `neg` with the comparison flipped, a relative spelling of "above the 200-day average", its complement, and the fourth and fifth window of one bet |
| `contradictory` | 4 | a pair with opposite directions, a state that cannot hold, a state its regime excludes |
| `complex` | 2 | five quantities in five atoms; a four-transform chain |
| `malformed_*` | 4 | rejected whole: prose around the JSON, a repeated key, `NaN`, no hypotheses |

### 6.3 Measures a harness can read from a review

`summary` gives the validity rate, the redundancy rate among valid items, the accepted share
and the **echo rate**: among accepted single-state claims about a (concept, target) pair on
which the taxonomy records a belief, the share that repeat it. The `valid` fixture has an echo
rate of 1.0: all its claims with a recorded belief restate it. That is not a defect of a
proposal; it is the quantity §7 exists to interpret.

### 6.4 Prompt, context and cost

`card()` is what a model is shown: rules, vocabulary with definitions, transforms, expression
forms, limits, budget and one example (which validates [T]). `prompt(context)` returns the
text and its hash; `context` must be a `lab.memory.context_pack`, embedded as it is, so
MEM-01's allow-list and canary remain the only route from a ledger to a prompt.

Token arithmetic [A] (four characters per token, a budgeting convention and not a tokenizer):
the prompt without a context pack is about 2 300 tokens and a hypothesis about 195 tokens of
compact JSON. A thousand proposed hypotheses in batches of 20 are 50 calls, about 115 000
input and 195 000 output tokens. Price and accepted share are not assumed: cost per accepted
hypothesis is that arithmetic times the prices of an owner-approved provider, divided by a
share only a measured run can supply.

## 7. Semantic synthetic worlds

### 7.1 Design

`lab.gen01a_worlds.make(kind, seed, n)` follows ICD-C. A world has 29 columns named after the
taxonomy's concepts. Names are decoupled from truth in four ways [T]:

1. **The truth is drawn, not implied.** Which column moves returns, in which direction, inside
   which regime, is decided by the kind and the seed. Over 40 seeds the displaced effect sits
   on more than five different concepts and in both directions.
2. **Indicators look the part and predict nothing.** A column behaves like its kind (a stock
   trends, a flow is noisy, an event is sparse, slow series are known a bar or a week late).
   Ten columns (funding, basis, open interest, implied volatility, skew, liquidations, flows,
   book imbalance) load on the price move of the last seven bars: they follow price, as their
   real counterparts are said to, and have no predictive content unless a world plants it.
3. **Real identities hold.** CVD is the running sum of net taker flow, ETF holdings of ETF
   flows, drawdown is computed from price, the structural era flag is a declared date.
4. **The planted truth is a hypothesis of the grammar**, evaluated by the simulator with
   `lab.features` after the availability lag. A proposal is compared with it structurally.
   The planted state is exactly the position the engine computes for the lowered truth, and
   the state at bar *t* acts on returns from *t*+2, the first return a rule with execution lag
   1 can earn [T].

| Kind | Relation of the truth to the belief | Belief gap at seed 0 |
|---|---|---|
| `null` | nothing is planted | 0 |
| `concordant` | the belief is true (the control: repeating it is right here) | +0.19 |
| `inverted` | same state, opposite sign | −0.19 |
| `displaced` | the effect is on a concept with no recorded belief; believed ones are null | +0.009 |
| `conditional` | the believed state matters only inside a regime | +0.04 |
| `unstable` | the belief holds before a declared date and reverses after it | −0.0002 |
| `delayed` | the believed state acts 14 bars late | +0.05 |
| `interaction` | only the sign agreement of two quantities matters | +0.001 |
| `other_target` | the believed state moves volatility, not the mean | 0 (log-volatility gap 0.61) |

The belief gap is the difference of the *planted conditional mean*, in daily volatilities,
between rows where the believed state holds and the other rows, signed so that positive
confirms the belief. It is arithmetic on the hidden truth: no noise enters and no test is
involved [T].

**Twins.** Worlds with one seed share every indicator column; only `close` and `drawdown`
differ [T]. **Anonymised twin.** `anonymise` gives the same numbers under neutral names [T].

Streams are `[122, stream, seed]` with streams `latent 0, noise 1, vol 2, plan 3, event 4,
anonymise 5` (frozen; new components append). Seed blocks: `fixture` 0–99, `dev` 1000–1999,
`report` 100000–100999. Used in this deliverable: fixture seeds 0–3 for the `worlds.json`
fixtures, 0–7 for the coverage table, 0 for the behavioural example, and 0–39 and 51 in tests.
`dev` and `report` are untouched. There is no protected block: these worlds are not a
benchmark and admit nothing.

### 7.2 Telling contribution from repetition

A proposer that knows the stories and ignores the data, and a proposer that learns from the
data, give the same answer in a concordant world. They differ everywhere else. `judge` grades a
hypothesis against the planted truth without data or statistics: `exact`, `right` (the same bet
with the planted orientation), `two_sided`, `wrong`, `partial`, `unrelated`.

Coverage by four reference proposers that see no data, 8 fixture seeds per kind [A][T]:

| World kind | parrot (18) | contrarian (18) | enumerator (62) | enumerator, wide (311) |
|---|---|---|---|---|
| `concordant` | right 1.00 | wrong 1.00 | two-sided 1.00 | two-sided 1.00 |
| `inverted` | wrong 1.00 | right 1.00 | two-sided 1.00 | two-sided 1.00 |
| `delayed` | right 1.00 | wrong 1.00 | two-sided 1.00 | two-sided 1.00 |
| `conditional` | missed | missed | missed | two-sided 1.00 |
| `unstable` | missed | missed | two-sided 0.25 | two-sided 0.25 |
| `displaced`, `interaction`, `other_target`, `null` | missed | missed | missed | missed |

The parrot states every recorded belief; the contrarian states each with the sign changed; the
enumerators are the two-sided programmatic spaces. This is **coverage of the truth by a list,
not discovery**: whether a covered truth would be found is a question for the accepted
inference. What the table establishes is that the worlds separate the cases a harness must
separate:

- a list that repeats beliefs is right in concordant worlds and *confidently wrong* in
  inverted ones, where a two-sided programmatic member is merely uncommitted;
- a programmatic space covers what its taxonomy contains at a known price (311 members instead
  of 62 buy the conditional worlds);
- displaced, interaction and other-target truths are in no belief and in neither reference
  space. A proposer that states them has added something no table of stories and no
  enumerator of this taxonomy contains.

Measures for the GEN-01 harness (designed here, to be computed with the accepted method) [P]:

| Measure | Definition | Reads as |
|---|---|---|
| Echo rate | §6.3 | how much of the output restates recorded beliefs |
| Prior-dependence index | right-rate in concordant worlds minus right-rate in inverted worlds, same seeds | 1 for the parrot, 0 for a proposer that follows the data, −1 for the contrarian |
| Twin invariance | share of claims a proposer returns unchanged for two twins | 1 means the data it was shown changed nothing |
| Name dependence | change of the proposal list between a world and its anonymised twin | what the names caused |
| Contribution beyond baselines | right-rate on worlds where both the parrot and the programmatic space miss | genuine addition |
| False leads | directional claims in null worlds | the proposer's share of the process's false discoveries |

In every one of these the comparison is between worlds that differ in the truth and not in
what the proposer is shown about names, so a familiar story cannot earn credit by being
familiar. A proposer must be given something that depends on the data of the world (summary
statistics through an allow-listed tool, never raw rows: PLAN-01 FD-9) for any measure but the
echo rate to be informative; what it may be given is a decision of full GEN-01 and ORCH-01.

### 7.3 Limits

- Effect sizes are assumptions (daily signal-to-noise 0.08 where active, as `lab.worlds`
  uses). No detection rate is claimed for them and none was measured [U].
- Returns have volatility clustering and heavy tails; there is no drift regime, jump process
  or leverage effect. BENCH-01's market process is the right base for a benchmark; these
  worlds are for semantics. Driving semantic columns from `lab.markets` is future work [P].
- The feedback columns load on the *noise* part of past returns, which is what keeps twins
  identical; in an effect world they are therefore slightly less tied to price than in a null
  one [J].
- A model that knows this repository knows the design. The taxonomy and the worlds are public;
  a harness that needs unseen worlds needs seeds or kinds the model has not read [U].

## 8. Integration

### 8.1 How the parts are meant to meet

```mermaid
flowchart LR
  TAX[Taxonomy] --> GEN[Generators: declared spaces]
  PACK[MEM-01 context pack] --> PROMPT[Prompt]
  TAX --> PROMPT --> MODEL[Model, via owner-launched transport]
  MODEL --> REVIEW[Proposal review]
  GEN --> REVIEW
  REVIEW --> SPACE[Declared space, hashed]
  GEN --> SPACE
  CAT[DATA-01 catalog] --> ELIG[eligible]
  SPACE --> ELIG --> LOWER[lower: contract specs]
  LOWER --> FAM[MEM-01 family guard, lookup]
  FAM --> ENG[Engine + accepted inference]
  ENG --> LEDGER[Ledger] --> PACK
  WORLDS[Semantic worlds] --> JUDGE[judge] --> HARNESS[GEN-01 harness measures]
  REVIEW --> HARNESS
```

| With | How | State |
|---|---|---|
| **Experiment contract** (CORE-02) | `lower` emits contract specs; hypothesis lineage under `extensions["GEN-01A"]` | Works for v1 [T]. `lower` is rewritten for v2; nothing else changes |
| **Search engine** (SEARCH-01) | A space is pinned by `describe` before outcomes; lowered specs are a plain list of normalised specs, which is what `adaptive.null_statistics` takes; `expand` takes the admitted set a procedure produced | Not exercised here [U]: calling the statistics would make these tests depend on the unaccepted inference. `adaptive.declaration` and `procedure_declared` accept only `lab.spaces` universes (P1) |
| **Research memory** (MEM-01) | `campaign.open_family(..., search_mode="fixed", specs=...)` with the lowered specs; `memory.lookup` before a run; behavioural clusters at promotion; `context_pack` into `prompt` | `memory.fingerprint` and `clusters` exercised on lowered specs [T]; families, lookup and packs need a ledger with outcomes and were not exercised [U]. Coverage by bet needs P3 |
| **Engine** | Positions of lowered specs through `engine.compute` (result keys `p` and `valid`, frozen by ICD-B) | Every v1 member of `core` computes on a synthetic world; the planted state equals the engine's position [T]. No statistic of the engine is called |
| **Statistical admission** (STAT-02) | Each spec carries the signal's kinds, `price_derived`, groups, level and class | The tags exist; the matrix they index does not yet |
| **Decision evaluation** (DEC-01) | `decision` class lowers to the canonical deferral with `extensions["DEC-01"]` | Works for the canonical deferral only |
| **Data** (DATA-01) | `eligible(h, catalog)`; `data.min_grade` travels as `extensions["DATA-01"]` | The catalog format is defined here; nothing produces it yet (P4) |
| **Model protocol** (GEN-01, ORCH-01) | `prompt` → transport → `review(text, envelope, known)` | Format and review exist. Transport, budgets, recorded responses and the harness do not |

### 8.2 Stable and pending

| Stable: safe to build on | Why |
|---|---|
| Closed vocabulary and binding; concepts, kinds, quantities, states, mechanisms as data | Independent of contract and inference |
| The claim layer of the grammar: features, `when`, `given`, `versus`, target class, direction, falsifier, rivals, provenance | States what is claimed, not how it is tested |
| Canonical rewriting and the five identities | Identities of the transforms, verified on data |
| Components and closure | Structure only |
| Space declarations: generator, parameters, hash before outcomes | Same principle as `lab.spaces` |
| Proposal envelope from the harness, strict parsing, the five statuses | Trust boundary |
| World interface, namespace 122 streams, truth as a grammar hypothesis, `judge` | ICD-C |

| Pending: do not freeze | Waits for |
|---|---|
| Everything `lower` emits, and the list of missing capabilities | CORE-02 (boolean positions and conditions, `drawdown`, forecast specs, decision objects, share positions) |
| Units of `expected.minimum_effect` and its mapping to `evaluation.minimum_useful_effect` | STAT-02 |
| The estimand and test of `versus: "outside"`; the meaning of `controls` beyond v1's walk-forward residual | STAT-02, CORE-02 |
| What multiplicity is charged on (member, cluster, bet, group); pooled statistics per group; one-sided members | STAT-02, SEARCH-01 |
| Minimum detectable effect per space and per theme; power-first triage; "untestable" verdicts | STAT-02, CONF-01 |
| The admissibility cell of each spec | STAT-02 |
| Complexity budget and `per_bet` cap | Tuning seeds, once there is an accepted method to tune against |
| Every harness measure of §7.2 that involves discovery; intervals; cost per discovery | STAT-02, full GEN-01 |
| Horizon sets and ladders | Owner themes are fixed; the values are [J] and should be revisited with the power tables |
| Format identifiers (`/0`), module names and locations | GEN-01 acceptance: PLAN-01 names `lab/grammar.py`, `lab/generators/`, `lab/llm_protocol.py`, `docs/lab/GENERATORS.md` |

### 8.3 Proposed changes to existing interfaces (documented, not applied)

- **P1, `lab.spaces` / `lab.adaptive`.** Let a declaration be pinned by an external member
  list: either a block kind for explicit members with per-feature transform chains, or
  `adaptive.declaration` accepting `{"space": "btc-lab/research-space/0", "sha256", "size",
  "specs_sha256"}`. A `lab.spaces` block is a Cartesian product with one chain for all its
  features, which typed states are not.
- **P2, contract v2.** (a) position and condition as `all`/`any`/`not` of threshold atoms;
  (b) relative conditions or feature arithmetic, or reliance on canonical rewriting for the
  common cases; (c) transform `drawdown` (already in DEC-01 §8.2); (d) a volatility target or
  forecast spec; (e) a first-class contrast of one rule under two conditions, with its own
  estimand; (f) structured `hypothesis.refuted_by` and `hypothesis.rivals`, and
  `provenance.taxonomy_sha256` / `space_sha256`, today under `extensions["GEN-01A"]`.
- **P3, MEM-01.** (a) allow-list `extensions["GEN-01A"].structure` and `.bet` (hashes) in
  context packs, so a generator can be shown coverage by bet; packs drop every extension today.
  (b) a coverage map by bet, horizon and level. (c) consider keying the reserve budget on
  economic quantity as well as on raw columns.
- **P4, DATA-01.** A catalog export per snapshot (`{concept: {history_bars, grade, uses,
  staleness_bars}}`) and a reviewed concept-to-series table that serves as the binding.
- **P5, SEARCH-01.** Partition for pooled statistics and for hierarchy from
  `extensions["GEN-01A"]` (groups, bet, level, parent structure) in addition to raw source
  sets; declared directions per member.

## 9. Not done, not verified, assumed

- **No inference.** No error rate, power, detectable effect, discovery rate or cost per
  discovery. No member of any space was tested on any data, synthetic or real.
- **No real data.** Nothing was bound to a real column, and nothing says any concept is
  available, long enough, licensed or point-in-time verified.
- **No model.** No live or recorded model reply. The fixtures are hand-written.
- **GEN-01 acceptance criteria.** (a) every generated spec validates and every space is
  enumerable and hashed: met for the v1-expressible part. (b) minimum detectable effect per
  theme: not attempted, pending STAT-02. (c) harness on a dry-run transport with the four
  measures and intervals: not built; two measures (validity, redundancy) are computed per
  review, the echo rate is defined. (d) MEM-01 canary through the protocol: `prompt` accepts
  only a context pack, but no ledger was built and the canary was not run through it.
  (e) semantic-world design documented: done, with fixtures. (f) cost model per thousand specs:
  token and compute arithmetic given; prices and accepted share are not.
- **Baseline.** At the starting commit `ae7d4a4`, `python -m unittest discover -s tests -p
  'test_lab_*.py'` runs 315 tests with 3 failures and 1 skip in other tasks' files
  (`test_lab_adaptive`, `test_lab_markets_effects`, `test_lab_memory_acceptance`). They are
  untouched here and unrelated to these modules (handoff).
- **Assumptions [J].** Daily bars. One target price concept (`close`). Thresholds and windows
  in the ladders are conventional values, not estimates. The mechanism list, the rival list and
  the narrative signs are the author's reading and carry no evidential weight.
- **Windows, other Python versions:** not run.

## 10. Reproduction

```
pip install -r requirements-lab.txt
python -m unittest tests.test_lab_gen01a                    # 44 tests, about 24 s
python -m lab.gen01a --check docs/lab/results/gen01a        # artifacts equal a fresh build
python -m lab.gen01a --build docs/lab/results/gen01a        # rewrite them (about 8 s)
python -m lab.gen01a --timing                               # throughput on this machine
```

Python 3.12.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, pandas 3.1.1, arch 9.0.0; Linux,
2 cores, 8 GB. `MANIFEST.json` holds the hash of every generated artifact; this file and the
handoff are written by hand and are not in it.
