# Adaptive search: searching a declared universe without losing the error rate

**Status.** SEARCH-01 of PLAN-01, wave 1. Synthetic worlds only. Nothing here is evidence about
any market, and nothing here admits a method for real data. Code: `lab/spaces.py`,
`lab/adaptive.py`. Results: `docs/lab/results/search01/report.json` (reporting seeds),
`tables.md` (every table, generated from the report) and `tuning.json` (tuning seeds). Tags:
[M] measured in that report, [T] follows from the construction, [J] judgement, [U] unknown or
not validated. Rates are percentages; their 95% Wilson intervals are in `tables.md`.

## 1. Findings in brief

1. **All three modes held their level** [M]. Over 4 000 null searches per cell, false
   rejection at a nominal 5% / 10% was 4.2–5.5% / 8.7–10.8% for full-space accounting
   (16 cells, universes of 1 to 4 608 members), 5.0–5.8% / 10.3–10.8% for procedure-level
   calibration (four procedures, 10 cells) and 5.0–5.5% / 9.7–10.7% for the validation split.
   The largest upper bound is 6.6% at 5% and 11.8% at 10%, inside the plan's limit of 1.5 ×
   nominal. One of the 10 procedure-level cells is statistically above nominal (5.8%
   [5.1, 6.6]); that is the half point the underlying family test is already known to carry.
2. **Adjusting over what a search happened to visit failed in every cell** [M]: 10.4–21.5% at
   a nominal 5% and 19.6–35.4% at 10% for the four procedures; 73.5–97.3% at 5% for a family
   declared from the best five members after a full look.
3. **Procedure-level calibration is valid and buys nothing here** [M]. Calibrating with 100
   sign patterns computed 88–100% of every universe, so it saves no computation. Against a
   fixed grid of the same size it promoted a true member less often in 10 of 34 paired
   comparisons and more often in 1 (range −4.6 to +2.1 points at 10%). Against the full space
   the range is −6.3 to +4.4 points.
4. **Greedy forward selection finds what has a main effect and misses what has none** [M]:
   +3.6 points over the full space for an effect with a main effect and a condition, and half
   the full space's power (4.4% against 9.7%) for a pure interaction.
5. **The validation split is valid for an arbitrary search and expensive** [M]: 0 to 22 points
   less power than the full space (significantly less in 10 of 14 cells). It is valid for one
   list. Three lists in a row at the same level gave 9.4–14.9% at a nominal 5%; a list chosen
   by something that already knew the validation rows gave 53–75%.
6. **Sum against maximum** [M]. For six weak effects in one mechanism group, the group sum of
   squared t found the group in 50% of searches where the maximum found a member in 29%. For
   one strong effect it was 38% against 64%. The signed sum reached 70% when the weak effects
   agreed in sign and 3% when they did not.
7. **Universe size costs power through the number of concepts, not the number of variants**
   [M]. The effect found with 80% probability at 10% rose from a daily signal-to-noise ratio
   of 0.084 for one prespecified rule to 0.155 for 4 608 members (1.85 times). Going from 1 to
   48 variants of one feature moved it from 0.084 to 0.090; going from 1 to 96 features moved
   it to 0.145. At a ratio of 0.03, inside the range PLAN-01 probe E treats as plausible, one
   prespecified rule succeeded in 26% of searches and the 4 608-member universe in 0.8%.
8. **Compute is not the constraint; memory is** [M]. One process computes about 6 000 members
   a second including 1 999 sign patterns, and holds about 0.24 MB per member.
9. **Guidance** [J], from 1–8: declare a universe and compute all of it; spend the universe on
   few concepts; use the validation split only for a search that cannot be confined to a
   declared universe; treat procedure-level calibration as a special tool that needs a reason;
   declare a pooled statistic when the hypothesis is "this group carries signal". A language
   model may choose universes and may explore discovery rows. No mode removes what it already
   knows about the period (§6).

## 2. Universes (`lab/spaces.py`)

A hypothesis space is the grammar of the experiment contract. A **universe** is a finite subset
of it, written down as data before any member is computed. `lab/spaces.py` implements one form:
a union of **blocks**, each block the Cartesian product of five declared axes for one target,

> feature concept (raw column, mechanism group) × transform chain × condition × position rule × horizon.

```json
{"space": "btc-lab/space/1", "id": "toy432", "dataset": "world",
 "target": {"source": "close", "kind": "forward_log_return", "execution_lag": 1},
 "blocks": [{"name": "single",
   "features": [{"source": "f0", "group": "all"}, {"source": "f1", "group": "all"}],
   "transforms": [[{"op": "zscore", "w": 90}], [{"op": "zscore", "w": 90}, {"op": "lag", "k": 5}]],
   "conditions": [null, {"source": "regime", "transforms": [], "op": ">", "value": 0.0}],
   "positions": [{"kind": "threshold", "op": ">", "value": 0.0}],
   "horizons": [7, 28]}]}
```

- **Data only, validated strictly.** `declare` accepts no code and reads no data. Each axis
  value is checked by the experiment contract through one probe member; contract validity is
  separable across axes, so every member of an accepted declaration is a valid contract-v1
  spec [T]. Unknown fields, lookahead operators, repeated axis values, a computation that
  appears twice, and more than 1 000 000 members are rejected.
- **Hashed before computation.** `space_hash` is the SHA-256 of the normalised declaration.
  `describe` adds the size and the hash of the ordered list of member `compute_id`s. That pair
  is the `universe` field of a `procedure_declared` record, and `calibrate` refuses a universe
  that does not match it.
- **Members.** `members` returns normalised specs in declared order. Each carries its
  coordinates under `extensions["SEARCH-01"]` (ICD-E): space hash, index, block, axis
  coordinates, signal columns, condition column, mechanism groups, horizon. The declared
  provenance passes through, so a universe proposed by a language model keeps the `llm` origin
  in every member; the generator is recorded as the space format and hash.
- **Order is part of the declaration.** Axis values are listed most plausible first. The
  first member of any slice is its base configuration; `arms` then fixes the order in which a
  search may pull the rest (`pull_order`: base first, then a golden-ratio sequence, so every
  prefix is spread evenly over the slice). Reordering changes the hash.
- **Partitions.** `labels(specs, by)` partitions by any coordinates (feature concept and
  horizon for arms, mechanism group for pooled statistics); `hierarchy` gives the sets of raw
  columns each member reads, their level and which set extends which.

Checks [M]: the form reproduces the 432-member space of `BENCHMARK.md` §3.4 and the 102-member
`search.grid` exactly (equal sets of `compute_id`; `tests/test_lab_adaptive.py`).

Not covered [U]: more than one dataset or target in a universe (declare one universe per
target); `linear_wf` and plugin signals; the controls baseline; a declared sign per member
(every member is tested two-sided); arms of unequal size for halving and bandit allocation.

## 3. Three ways to search a universe (`lab/adaptive.py`)

**Common ground.** `null_statistics` computes every member with `engine.compute`, puts the
per-bar series on one calendar with `engine.family_matrix`, forms batch means with
`evaluate.batches` and `batch_matrix`, and calls `evaluate.sign_flip_t` once. The result is a
matrix `T` with one row per joint sign pattern of the batches (row 0 is the observed sample)
and one column per member. Everything below is arithmetic on `|T|`; no inference function is
changed or copied. All three modes therefore inherit the assumptions of the lab's family test
(batch means roughly independent and symmetric about zero when returns are unpredictable) and
its measured excess of about half a point at a nominal 5% (`BENCHMARK.md` §3.1). None can be
better than the test underneath it.

### 3.1 Full-space accounting — `full_space`

The whole declared universe is computed. A search may visit members in any order and stop
when it likes; the adjusted p-value of a member is the share of sign patterns under which the
largest `|t|` over the **whole universe** is at least that member's observed `|t|`. Nothing
about the search enters the calculation, so nothing about the search can break it [T]. It is
`evaluate.sign_flip_max_t` applied to the universe (bit-for-bit equal in the tests).

*Claim.* Family-wise error over every member. Control is strong, not only under the global
null: for any sign pattern the maximum over all members is at least the maximum over the true
nulls, so the critical value is at least the one a test of the true nulls alone would use, and
that test is exact when their batch means are jointly sign-symmetric [T]. How close the
symmetry is when other members are real is measured in §4.5.

*Cost.* Every member is computed once. A member without enough data keeps a zero column: it
is never promoted and still counts in the size.

### 3.2 Procedure-level calibration — `procedure_level`

A **procedure** is a deterministic function of `|T|` that returns, for every sign pattern, the
set of members the search computes there. It is *statistic-closed*: it may read a member's
statistic only after visiting that member (the tests replace every unvisited statistic by a
huge value and require the visited sets not to move). Under the null the batch means keep
their joint distribution when their signs change together, so the search re-run on a
sign-changed sample is a draw from the null distribution of the whole search. The adjusted
p-value of a visited member is the share of patterns under which the best statistic *that the
search finds there* is at least the member's observed `|t|` [T].

Implemented procedures, all over a declared partition of the universe into equal **arms**
(here: feature concept × horizon), each arm pulled in its declared order:

| Procedure | What it does | Parameters (fixed a priori, not tuned) |
|---|---|---|
| `staged` + `two_stage` | every arm's base member, then all members of the best arms (`BENCHMARK.md` §3.4) | keep 2 arms |
| `staged` + `halving` | successive halving: a few members of every arm, keep one arm in η, give survivors η times more | η = 3, first 1 |
| `bandit` | every arm's base member, then each pull to the arm with the largest "best so far + c·√(log pulls made / pulls of the arm)" | c = 1, budget of `two_stage` |
| `greedy_forward` | greedy forward selection over the columns a rule reads: all one-column rules, then rules that extend one of the best columns | beam 2 |

Halving and the bandit allocate **member computations**, not rows of data. A trial is the unit
of compute in this lab, a rule needs its whole history whatever rows it is scored on, and
statistics on a subset of batches would need a resampling interface that ICD-B does not
offer [J].

*Claim.* The test of the **global null over what the procedure can reach** is exact for any
statistic-closed procedure, however greedy [T]. Strong control (some members real) is not
proven for an adaptive visited set; it is measured in §4.5.

*Cost.* Calibration needs the statistic of every member the search reaches under **any** sign
pattern. §4.3 measures how many that is.

`visited_only` is the invalid shortcut, kept only as a comparator: adjust over the members the
observed search happened to visit as if that set had been fixed. `top_k` writes a family
declared after a full look (PLAN-01 probe C) as a visited set.

### 3.3 Internal validation split — `discover`, `validate`

For a search that cannot be re-run: a person, a language model. The exploration rows are cut
at a declared fraction. The search may do anything with the rows before the cut
(`discover` truncates the dataset before computing, so later rows cannot be read). It submits
a short **frozen list** of members, each with the direction it expects. `validate` tests that
list as a fixed family on decisions made after the cut plus one label maturity (the embargo
of `benchmark.reserve_outcome`), one-sided, with `evaluate.sign_flip_max_t`.

*Claim.* Family-wise error over the frozen list, on the validation rows only. No assumption
about how the list was found, **provided the list does not depend on the validation rows**:
with unpredictable returns the later per-bar terms have mean zero given everything earlier,
so the list is a fixed family there [T]. §4.6 measures what happens when that proviso fails.

*Cost.* Power (§4.4, §4.6). Not compute: discovery here computes the whole universe on fewer rows.

The split fraction and list length were chosen on tuning seeds only (§4.1).

### 3.4 Pooled statistics — `pooled`, `min_p`

A maximum finds one strong effect. `pooled` forms sum-type statistics under the same sign
patterns: the sum of squared t over a part of the universe (no direction needed), or the
absolute sum of t (only meaningful when the members are oriented alike). `min_p` combines
parts on different scales into adjusted p-values by single-step min-p over the same patterns.
With randomly drawn patterns that is the usual one-layer approximation, not an exact
test [T]; its size is measured.

*Claim.* A rejection says that a **part** (a mechanism group, a feature concept, the
universe) contains signal. It does not say which member, so it cannot promote a member.

### 3.5 Records (ICD-D)

`declaration(...)` returns the body of a `procedure_declared` record: universe (`describe`),
mode, statistic, level, procedure and parameters or split, number of sign patterns, the claim
the mode supports, and the hashes of `adaptive.py`, `spaces.py` and the compute path.
`calibrate(declared, universe, dataset, seed, frozen=None)` runs the declared search and returns
the body of a `procedure_calibrated` record: declaration hash, dataset hash, batches, patterns,
inference path, members computed on the observed sample and for calibration, the global
p-value and the promoted members. Both bodies are plain JSON and append to the unmodified
ledger (tested). Nothing in the engine reads them yet; that is CORE-02's decision.

## 4. Measurements

### 4.1 Design

| | |
|---|---|
| Universes | `toy432`: the space of `BENCHMARK.md` §3.4 on the six features of `lab.worlds` (12 arms of 36). `panel4`: 24 features in four mechanism groups, 48 threshold rules each (z-score windows 90, 30, 60, 120; lag 0 or 5; thresholds 0, −0.5, 0.5; horizons 7 and 28): 1 152 members, 48 arms of 24. `pairs12`: 12 features: 24 single rules, 528 rules conditioned on another feature being high or low, 132 pairwise products: 684 members. `panel16`: 96 features, 4 608 members; its first features and first variants give 12 nested universes from 1 member up. |
| Worlds | `lab.worlds` unchanged: `null_iid`, `null_garch`, `linear`, `delayed`. Panel worlds (`adaptive.make`, random namespace 106): the returns of `null_garch`; independent AR(1) features with the persistences of `lab.worlds`, unrelated to returns and volatility; planted effects `panel_sparse` (one feature), `panel_dense` (six features of one group, equal weights), `panel_dense_mixed` (the same with alternating signs), `panel_nested` (one feature, active only while another is positive), `panel_pair` (product of two signs, no main effect). `beta` is the total daily signal-to-noise ratio of the planted signal. |
| Effect sizes | 0.06 and 0.12 as in `BENCHMARK.md` (annual Sharpe of the true signal 1.15 and 2.3: large). The size–effect table uses 0.03 to 0.24. |
| Sample | 2 500 exploration rows, 40 batches, 1 999 sign patterns, two-sided statistics. |
| Same searches | Every analysis of a cell runs on the same worlds. Differences between two analyses are judged on the searches where they disagree. |
| Seeds | Tuning 106 000 000 onward, reporting 106 500 000 onward; disjoint from each other and from the seeds of `lab.benchmark` and the PLAN-01 probes. |
| Tuned | Only the split fraction and list length of §3.3, on 300 tuning worlds per power cell, by a rule fixed beforehand (highest mean rate of promoting a true member at 10%). Selected: fraction 0.5, list of 3 (22.6%). The surface is flat: 21.9–22.6% for fractions 0.4–0.5 and lists of 3–10; 16.3% for fraction 0.7 with a list of 10. |
| Not tuned | Procedure parameters (§3.2), simulation counts and the effect grid, all fixed before the reporting run and chosen without reporting seeds. |
| Reporting run | Once, from commit `646f92c`, 2 h 13 min on two cores. An earlier launch from `6154555` was stopped after about three minutes, before any section finished; it wrote nothing and showed no result. |
| Intervals | 95% Wilson for rates; a normal interval from the discordant searches for paired differences. |
| Acceptance | Read mechanically by `adaptive.acceptance`: (a) a mode holds if the upper end of the two-sided 95% Wilson interval is at most 1.5 × nominal in every null cell at both levels; (b) the shortcut fails if the lower end is above nominal in every cell. |

### 4.2 Level on null worlds, and the visited-only shortcut

False rejection in %, nominal 5% / 10%, 4 000 searches per cell.

| Analysis | `toy432` `null_iid` | `toy432` `null_garch` | `panel4` `panel_null` | `pairs12` `panel_null` |
|---|---|---|---|---|
| **Full space** | 5.1 / 10.7 | 5.0 / 10.8 | 5.3 / 10.4 | 5.5 / 10.1 |
| **Procedure level**, two-stage | 5.2 / 10.3 | 5.1 / 10.5 | 5.8 / 10.7 | – |
| **Procedure level**, halving | 5.2 / 10.7 | 5.1 / 10.7 | 5.6 / 10.5 | – |
| **Procedure level**, bandit | 5.3 / 10.7 | 5.0 / 10.5 | 5.5 / 10.4 | – |
| **Procedure level**, greedy forward | – | – | – | 5.2 / 10.8 |
| **Validation split**, one list | 5.1 / 9.7 | 5.0 / 10.3 | 5.4 / 10.2 | 5.5 / 10.7 |
| Fixed grid of the two-stage size | 5.6 / 10.6 | 5.3 / 11.1 | 5.9 / 10.6 | 5.5 / 10.5 (greedy size) |
| Visited only, two-stage | 14.6 / 25.1 | 15.3 / 26.4 | 21.2 / 35.4 | – |
| Visited only, halving | 16.4 / 27.4 | 16.9 / 28.3 | 19.8 / 33.9 | – |
| Visited only, bandit | 15.3 / 25.8 | 15.2 / 26.6 | 21.5 / 35.4 | – |
| Visited only, greedy forward | – | – | – | 10.4 / 19.6 |
| Family declared from the best five | 73.5 / 90.3 | 75.0 / 90.7 | 97.3 / 99.7 | 96.6 / 99.8 |
| Split: three lists, same level each | 9.7 / 18.4 | 9.4 / 19.2 | 14.9 / 28.9 | 13.6 / 24.9 |
| Split: three lists, level shared | 3.5 / 6.8 | 3.1 / 6.1 | 5.0 / 10.1 | 4.8 / 9.5 |
| Split: list chosen knowing the later rows | 54.3 / 74.5 | 53.2 / 72.7 | 73.3 / 89.2 | 75.0 / 89.5 |
| Pooled statistics (four kinds) | – | – | 5.3–5.5 / 10.3–11.0 | – |

Full-space accounting on the 12 nested universes of `panel16` (1 to 4 608 members, 4 000
searches): 4.2–5.2% / 8.7–10.4%; the level does not drift with size (§4.8).

- **Criterion (a)** [M]. Met for all three modes in every cell at both levels: 32 cell-levels
  for the full space, 20 for procedure level, 8 for the split, never fewer than 4 000
  searches. Extremes: full space 5.5% [4.8, 6.2]; procedure level 5.8% [5.1, 6.6]
  (`two_stage` on `panel4`); split 5.5% [4.9, 6.3].
- **What the criterion does not show.** A limit of 1.5 × nominal cannot tell 5% from 7%.
  Counting cells whose interval lies wholly above nominal: none of 32 for the full space, 1 of
  20 for procedure level, none of 8 for the split, 5 of 20 for the plain fixed grids (the
  two-stage and bandit grids are the same grid, counted twice), 1 of 8 for the pooled
  statistics (`group_sum_sq` at 10%: 11.0% [10.0, 12.0]). The modes sit where the family test
  underneath them sits, a little above nominal.
- **Criterion (b)** [M]. The visited-only shortcut is above nominal in every one of 28
  cell-levels; the mildest case is greedy forward selection at 10%: 19.6% [18.4, 20.9].
- **Why the shortcut fails** [T, M]. The search keeps the arms whose first members look best,
  and members of an arm move together (variants of one feature), so the kept arms hold more
  large statistics than a fixed set of that size would. With independent members the shortcut
  does no harm (unit test on symmetric noise at a nominal 10%: about 10% with and without
  calibration when members are independent; about 10% calibrated and 22% uncalibrated when
  the members of an arm are correlated).

### 4.3 What calibrating a search costs

Members whose statistics are needed, mean over null searches.

| Universe | Procedure | Observed search | 20 patterns | 100 patterns | 500 patterns | Universe size |
|---|---|---|---|---|---|---|
| `toy432` | two-stage / halving / bandit | 82 / 59 / 82 | 421 / 371–372 / 399–402 | 432 / 432 / 432 | 432 | 432 |
| `panel4` | two-stage / halving / bandit | 94 / 146 / 94 | 679 / 822 / 537 | 1 133 / 1 139 / 1 017 | 1 152 / 1 152 / 1 149 | 1 152 |
| `pairs12` | greedy forward | 234 | 684 | 684 | 684 | 684 |

The observed search touches 8–34% of a universe. Calibrating it touches nearly all of it,
because under each sign pattern the search goes somewhere else [M]. Procedure-level
calibration therefore costs what full-space accounting costs.

### 4.4 Power at equal compute

A true member promoted at 10%, in %, 1 000 searches per cell. In brackets: members the
observed search computes. The fixed grid computes the same number of members, allocated round
robin over the arms in the declared pull order instead of adaptively (for `pairs12`: every
one-column rule, then an even spread over the two-column rules).

| `toy432` | delayed 0.06 | delayed 0.12 | linear 0.06 | linear 0.12 |
|---|---|---|---|---|
| Full space (432) | 31.6 | 89.7 | 29.0 | 87.6 |
| Procedure level: two-stage (82) | 26.2 | 83.4 | 30.6 | 88.9 |
| Procedure level: halving (59) | 27.6 | 86.1 | 29.5 | 88.6 |
| Procedure level: bandit (82) | 29.1 | 88.5 | 29.9 | 88.4 |
| Fixed grid (82) | 30.7 | 87.8 | 31.8 | 88.4 |
| Fixed grid (59) | 32.2 | 89.0 | 29.1 | 86.5 |
| Validation split | 19.5 | 67.9 | 16.0 | 68.0 |

| `panel4` | dense 0.06 | dense 0.12 | dense mixed 0.06 | dense mixed 0.12 | sparse 0.06 | sparse 0.12 |
|---|---|---|---|---|---|---|
| Full space (1 152) | 7.7 | 28.6 | 6.1 | 27.7 | 10.6 | 64.1 |
| Procedure level: two-stage (94) | 8.4 | 30.5 | 7.5 | 29.3 | 12.4 | 68.5 |
| Procedure level: halving (146) | 7.7 | 29.4 | 6.4 | 28.5 | 11.1 | 65.7 |
| Procedure level: bandit (94) | 8.2 | 29.3 | 6.9 | 28.5 | 11.9 | 67.4 |
| Fixed grid (94) | 9.5 | 33.3 | 8.3 | 33.1 | 12.4 | 66.5 |
| Fixed grid (146) | 9.4 | 29.2 | 6.8 | 29.0 | 12.3 | 66.9 |
| Validation split | 6.7 | 19.1 | 4.7 | 19.0 | 7.4 | 47.1 |

| `pairs12` | nested 0.06 | nested 0.12 | pair 0.06 | pair 0.12 |
|---|---|---|---|---|
| Full space (684) | 5.3 | 36.4 | 1.0 | 9.7 |
| Procedure level: greedy forward (234) | 6.3 | 40.0 | 0.6 | 4.4 |
| Fixed grid (234) | 6.0 | 41.4 | 0.5 | 5.4 |
| Validation split | 4.5 | 26.5 | 0.9 | 5.8 |

Paired differences over the 34 procedure-by-cell combinations, in points at 10% [M]:

| Comparison | Range | Significantly better | Significantly worse |
|---|---|---|---|
| Procedure level − fixed grid of the same size | −4.6 to +2.1 | 1 | 10 |
| Procedure level − full space | −6.3 to +4.4 | 14 | 7 |
| Validation split − full space (14 cells) | −21.8 to −0.1 | 0 | 10 |

- **Criterion (c)** [M]. At equal compute an adaptive search with valid calibration was not
  better than a fixed grid. Where it differs it is mostly worse: the search spends its budget
  where noise is largest, and its calibration charges for that.
- A calibrated search is sometimes a little better than the full space (it tests fewer
  members when the effect sits in the base rules, as in `linear` and the panel worlds) and
  sometimes worse (when the effect is clearer in members the search does not reach, as in
  `delayed`, where lagged rules are stronger than base rules). A small fixed grid has the
  same advantage without the risk.
- Greedy forward selection inherits the usual weakness of forward selection: `panel_pair` has
  no main effect, so the first step picks columns by noise and the second step usually never
  computes the true pair (4.4% [3.3, 5.9] against 9.7% [8.0, 11.7] for the full space). Even
  the full space finds a pure interaction of this very large size in one search in ten.

### 4.5 False promotions when an effect is present

A provably unrelated member promoted while a real effect exists, in %, over the 14 power
cells (34 procedure-by-cell combinations for procedure level and fixed grids).

| Analysis | Nominal 5% | Nominal 10% | Cells above nominal |
|---|---|---|---|
| Full space | 2.8–5.3 | 6.3–10.4 | 0 |
| Procedure level | 1.1–4.7 | 2.7–9.7 | 0 |
| Validation split, one list | 2.4–6.5 | 5.1–11.0 | 1 at 5% (`panel4` sparse 0.06: 6.5 [5.1, 8.2]) |
| Fixed grid | 3.1–5.7 | 6.4–10.4 | 0 |
| Pooled, by part | 3.2–5.0 | 6.3–10.1 | 0 |
| Visited only | 4.6–17.8 | 8.1–30.5 | 27 and 30 of 34 |
| Split: list chosen knowing the later rows | 32.9–68.7 | 40.6–85.0 | all |

Strong control is proven for the full space and the split (§3) and is consistent with these
rates. For procedure-level calibration it is not proven; in these worlds it was conservative
(a real effect draws the search away from the unrelated members) [M]. The one split cell above
nominal is one interval in 28; it is reported, not explained.

### 4.6 The validation split

- **Valid for the most selective search** [M]. The stand-in for "any search" takes the largest
  `|t|` on the discovery rows, one per set of columns, with its sign: 5.0–5.5% / 9.7–10.7% on
  null worlds.
- **Power** [M]. Half of the rows are spent on discovery, and the test then has half of the
  rows and one-sided alternatives. Net: 0.1 to 21.8 points below the full space, 9–22 points
  wherever the full space has real power.
- **One list per validation part** [M]. Submitting a second and a third list after a failure,
  each at the full level, gave 9.4–14.9% at a nominal 5% and 18.4–28.9% at 10%. Sharing the
  level over a declared number of submissions (each list at level / 3) is valid and
  conservative: 3.1–5.0% / 6.1–10.1%.
- **The proviso matters most** [M]. A list chosen with knowledge of the validation rows (here:
  the best of the whole sample) and then "validated" on those rows was promoted in 53–75% of
  null searches at 5% and 73–90% at 10%. A split protects against what the search learned
  from the discovery rows. It does not protect against what the proposer already knew about
  the later rows.

### 4.7 Sum against maximum

`panel4`, the part that holds the effect promoted, in %, at 10% (at 5% in brackets). For the
maximum, "part" means a true member. 1 000 searches per cell.

| Statistic | Claim | dense 0.06 | dense 0.12 | dense mixed 0.12 | sparse 0.06 | sparse 0.12 |
|---|---|---|---|---|---|---|
| Maximum over members (full space) | a member | 7.7 (3.3) | 28.6 (19.5) | 27.7 (18.5) | 10.6 (7.3) | 64.1 (56.1) |
| Sum of squares per feature, min-p over 24 | a feature | 6.3 (4.0) | 25.3 (15.6) | 22.5 (14.8) | 6.1 (4.0) | 46.6 (36.2) |
| Sum of squares per group, min-p over 4 | a group | 11.1 (6.4) | 50.1 (37.9) | 49.5 (37.0) | 7.7 (4.7) | 37.8 (27.2) |
| Signed sum per group, min-p over 4 | a group | 22.4 (15.9) | 70.4 (60.4) | 2.8 (1.4) | 3.6 (2.1) | 10.0 (5.6) |
| Sum of squares over the universe | the universe | 19.6 (11.8) | 47.9 (35.6) | 46.2 (33.5) | 17.6 (10.2) | 39.4 (27.6) |

- Six weak effects in one group: the group sum of squares finds the group about twice as
  often as the maximum finds a member. One strong effect: the maximum wins by 26 points [M].
- The signed sum is the strongest statistic when the members of a group agree in sign and
  useless when they do not (2.8% at a size where the unsigned sum reaches 49.5%). It may be
  declared only for a group whose members are oriented by the hypothesis [M].
- The universe-wide sum is competitive everywhere and claims the least: "something in this
  universe", with no part named.
- Pooling the 48 variants of one feature was worse than the maximum in every cell: variants
  are too alike to add information.

### 4.8 Universe size against detectable effect

`panel16` on the sparse world; the true feature is in every nested universe. "Detectable": the
daily signal-to-noise ratio at which a true member is promoted in 80% of searches, by linear
interpolation between simulated ratios (250 searches each). 4 000 null searches for the
critical values and levels. Nominal 10%; the 5% table is in `tables.md`.

| Features | Variants each | Members | Critical \|t\| | Effective tests | False rejection, % | Detectable ratio | Formula | Annual Sharpe of the true signal |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 1 | 1.68 | 1 | 10.0 | 0.084 | 0.084 | 1.60 |
| 1 | 6 | 6 | 2.23 | 3 | 9.5 | 0.086 | 0.102 | 1.64 |
| 1 | 48 | 48 | 2.77 | 12 | 10.3 | 0.090 | 0.121 | 1.72 |
| 6 | 1 | 6 | 2.44 | 5 | 8.7 | 0.111 | 0.110 | 2.12 |
| 6 | 6 | 36 | 2.93 | 19 | 9.2 | 0.113 | 0.126 | 2.15 |
| 6 | 48 | 288 | 3.46 | 79 | 9.4 | 0.119 | 0.144 | 2.28 |
| 24 | 1 | 24 | 2.95 | 20 | 9.9 | 0.130 | 0.127 | 2.48 |
| 24 | 6 | 144 | 3.41 | 69 | 9.7 | 0.133 | 0.143 | 2.53 |
| 24 | 48 | 1 152 | 3.93 | 315 | 10.4 | 0.140 | 0.160 | 2.67 |
| 96 | 1 | 96 | 3.41 | 69 | 10.0 | 0.145 | 0.142 | 2.77 |
| 96 | 6 | 576 | 3.85 | 248 | 9.9 | 0.148 | 0.158 | 2.83 |
| 96 | 48 | 4 608 | 4.37 | 1 193 | 10.1 | 0.155 | 0.175 | 2.97 |

A true member promoted at 10%, in %, at smaller effects:

| Universe | ratio 0.03 | 0.06 | 0.09 | 0.12 |
|---|---|---|---|---|
| 1 rule | 25.6 | 56.4 | 86.4 | 97.2 |
| 1 feature × 48 variants | 20.4 | 48.4 | 80.0 | 94.4 |
| 24 features × 1 variant | 3.6 | 15.2 | 41.2 | 73.6 |
| 24 features × 48 variants | 1.6 | 11.2 | 34.0 | 66.0 |
| 96 features × 48 variants | 0.8 | 3.6 | 20.4 | 49.6 |

- **Criterion (d).** Both tables are reproduced by `python -m lab.adaptive --report --only
  mde_null mde_power` and printed by `--tables` (§10).
- **Variants are cheap, concepts are expensive** [M]. Forty-eight variants of one feature
  count as about 12 tests and move the detectable ratio by 7%. Ninety-six features with one
  rule each count as about 69 tests and move it by 73%. Whole universes of variants hold about
  a quarter of their size in effective tests (1 193 of 4 608).
- **The slow growth of the critical value is not a small cost** [M]. The detectable ratio less
  than doubles over 4 608 members, but at a fixed moderate effect the power collapses: at
  0.06, from 56% for one rule to 15% for 24 features and 4% for the full 4 608.
- **The baseline is the larger problem** [M]. One prespecified two-sided rule needs a ratio of
  0.084 (annual Sharpe of the true signal 1.6) for 80% power in 2 500 rows. At 0.03 it has
  26%. No universe size and no search mode changes that. This agrees with PLAN-01 probe E.
- **Formula for triage** [M, U]. "Effective tests" is the number of independent t-statistics
  with 39 degrees of freedom whose maximum has the measured critical value. The formula column
  solves, for that critical value, the non-centrality at which a t-statistic exceeds it with
  probability 0.8, and divides by the t per unit of ratio of the reference rule (30.1 here:
  roughly 0.6 × ratio × √rows). It is within 4% of the simulation for one variant per feature
  and 7–34% too high when a feature has several variants, because the best of several true
  variants helps. It needs no outcomes once the effective number of tests is known. Whether
  effective tests can be estimated without outcomes (for example from the universe run against
  simulated returns) was not measured [U]. Extrapolated with this formula, not measured: 10⁴
  effective tests give a critical \|t\| of 5.05 and a detectable ratio of 0.20; 10⁶ give 6.50
  and 0.25.

### 4.9 Compute cost

One process on this machine (two cores available, one used), best of three.

| Universe | Members | Declare and enumerate, s | Statistics with 1 999 patterns, s | Members per second |
|---|---|---|---|---|
| `toy432` | 432 | 0.013 | 0.069 | 6 276 |
| `panel4` | 1 152 | 0.033 | 0.187 | 6 146 |
| `panel16` | 4 608 | 0.207 | 0.783 | 5 888 |

Resampling is a small part of the time (0.69 s without patterns against 0.78 s with them for
4 608 members). Peak memory after the largest universe was 1.1 GB, about 0.24 MB per member:
the engine's per-member series for the whole sample, the per-bar matrix and the pattern
matrix. Timings are machine dependent and are not part of the result hash.

## 5. Guidance

**5.1 When to compute a whole universe and when to search it** [J, from §4.3, §4.4, §4.9].
Compute it whenever it fits. At about 6 000 members a second a universe of 10⁵ members is 17
seconds of compute. What stops it first is memory: about 0.24 MB per member, so about 30 000
members per process with 8 GB. Searching inside a universe that fits has no measured
advantage: with valid calibration it computes the same members, and at equal compute it does
not beat a fixed grid.

For a universe that does not fit, in order of preference: (1) make it smaller by declaring
fewer concepts, which is also what power asks for (§4.8); (2) split it into declared
sub-universes and share the level among them (valid by the union bound, because each part is
fixed in advance); (3) procedure-level calibration with few sign patterns, which computes at
most patterns × visited members and is cheaper only when the universe is much larger than
that. Option (3) was not measured at such sizes [U], and with 99 patterns the smallest
p-value is 0.01.

**5.2 Choosing a mode** [J].

| Situation | Mode | Why |
|---|---|---|
| The search can be confined to a declared universe that fits | Full space | Valid whatever the search does; strong control; highest or near-highest power; already what a `fixed` family is in the engine |
| The search cannot be confined (a person, a model proposing freely) | Validation split, one list, declared level | Only mode that needs no description of the search; costs 9–22 points of power where there is power |
| A staged campaign over a universe too large to compute, with a rule that is a function of statistics only | Procedure level | Exact for the global null; needs a stated reason, because here it bought nothing |
| The hypothesis is about a group, not a rule | Pooled statistic, declared with the universe | Twice the power of the maximum for dense weak effects; a rejection names a part, not a member |
| Anything adjusted over what was visited, or a family declared after looking | Not admissible | 10–97% false rejection at a nominal 5% |

**5.3 Shaping a universe** [J, from §4.8]. Count concepts, not members. Parameter variants of
a concept are nearly free, so there is no reason to tune them by search. Each further
independent concept costs power at every effect size. Before a universe is run, compute its
detectable effect from its effective number of tests and record it; a universe that cannot
detect an effect of the size its own hypothesis claims should be recorded as untestable and
not run (PLAN-01 §4.3).

**5.4 Maximum or sum** [J, from §4.7]. Declare one of them with the universe. The maximum for
"one of these rules works". The sum of squares per mechanism group for "this mechanism
carries signal in several of its measures". The signed sum only when every member has a
direction fixed by the hypothesis. Running both and keeping the better is a search over
statistics and needs a level split between them.

## 6. Search with a language model in the loop

**What the measurements support.**

1. *A model may choose the universe.* If the declaration is hashed before any member has an
   outcome on that data, full-space accounting holds whatever the model then reads, in whatever
   order, and however it decides to stop [T, M: §4.2]. The model's proposals are data only and
   are validated by the contract (§2).
2. *A model may not have its visited set treated as the family.* A reactive search that is
   adjusted over what it visited rejected a true null in 10–22% of searches at a nominal 5%,
   and a family assembled from the best results in 73–97% [M: §4.2]. A model reacting to
   feedback is at least as selective as the procedures measured.
3. *A model that cannot be confined to a universe may use the validation split.* It may use
   any tools and any number of looks on the discovery rows and submits one frozen list with
   directions. This is valid for the most selective list measured [M: §4.6] and costs 9–22
   points of power where there is power [M: §4.4]. Feedback from the validation rows ends the
   validity: a second and third list at the same level gave 9–15% [M].
4. *No mode removes what the model already knows about the period.* A list chosen with
   knowledge of the validation rows was "validated" in 53–75% of null searches [M: §4.6].
   The same holds, by the same argument, for a universe chosen with knowledge of the sample:
   the declaration is then not prior to the outcomes in any sense that matters [T].

**Recommendation** [J]. A language model generates universes with a stated mechanism, not
winners (PLAN-01 §4.2). Each universe is computed in full and judged by full-space accounting.
The validation split is the fallback for free-form exploration, with one submission per
validation part or a declared number of submissions sharing the level. Candidates of `llm`
origin keep their origin in every member and keep the historical ceiling (R0) in every mode,
on any data that lies inside the model's knowledge.

**What can be claimed.** For a universe declared by a model and computed in full: "under the
assumptions of the lab's family test, the probability of promoting any unrelated member *by
selection inside this universe on this sample* is at most the level". For a split: the same
for the frozen list on the validation rows.

**What cannot be claimed.** That the result is independent of the period's outcomes. A model
trained on text about that period, a researcher who has seen the chart and a published
finding from the same sample all carry selection that happened before the declaration and
that the ledger cannot see.

**Residual assumptions.**

- The base test's assumptions hold for the features in the universe (§9).
- The declaration really preceded every outcome of its members on that data, including
  outcomes of near-identical members in earlier families. This is a matter of records and
  enforcement (MEM-01), not of statistics.
- The model has no knowledge of the outcomes on the rows used for the test. For historical
  market data this is false by default. It can hold only for rows after the model's
  knowledge cutoff, and only if nothing derived from those rows reaches its context
  (PLAN-01 FD-9).
- Validation rows are used once, or a declared number of times with a shared level.
- Discovery and validation rows are independent given unpredictable returns and the embargo.
  Slow regimes of the kind in PLAN-01 probe B could carry over the cut [U].
- Re-running a model's loop under every sign pattern (procedure-level calibration of a model)
  was not attempted: no model call is authorised here. It would cost patterns × calls, would
  need the model to see statistics only, and would still not remove prior knowledge [U].

## 7. Multiplicity above the family (PLAN-01 FD-3, the statistics)

- **The unit is everything a campaign could have reached on one dataset content.** Inside a
  declared universe that is the universe. A family whose *content* depends on earlier outcomes
  on the same data is a step of an adaptive search whatever its label says. A family built
  from the best five members of a wide look was promoted in 73–97% of null searches at 5%
  [M: §4.2]; PLAN-01 probe C found the same through the engine.
- **Order may adapt; content may not.** A campaign that declares its universes up front may
  visit them in any order, stop early and share the level among them: each test is marginally
  valid, so the levels add. A campaign that writes a later universe from earlier results
  cannot share a level that way, because the later test is not valid given how its members
  were chosen [T].
- **Three valid ways to let content adapt**, the modes again one level up: declare the union
  of what could be reached and account over it; declare the rule that writes the next universe
  as a statistic-closed procedure and calibrate it; or test the later universe on rows the
  earlier ones did not use.
- **What a `fixed` family must prove** [J]. That its declaration hash was recorded before any
  of its members, or any member of the same concept, had a completed outcome on that dataset
  content in any family, unless both belong to one declared universe or procedure. Adding
  the earlier family's members to the adjustment afterwards does not repair it: the reachable
  set is what the later family *could* have been, not what was computed.
- **Across campaigns and time** no exploratory control is claimed (PLAN-01 §4.5). Error
  control sits at confirmation, where every test declares its level and levels add.

## 8. Where this differs from PLAN-01

Disagreements with the proposed methodology, each from a measurement:

1. **Procedure-level calibration is ranked second in PLAN-01 §4.4. Here it earned no rank.**
   It is valid, but it computes the whole universe to calibrate (§4.3) and is not more powerful
   than a fixed grid of the same size (§4.4). It should stay available for staged campaigns
   over universes too large to compute, and need a stated reason each time.
2. **"Compute whole universes" is right, and universe size is still not free.** Adaptivity
   inside a computed universe disappears as a statistical problem, but power at a fixed effect
   falls steeply with the number of concepts (§4.8). The lever is fewer concepts, not a smarter
   search.
3. **The validation split does make one assumption about the search**: that the list does not
   depend on the validation rows. PLAN-01 says this of language models; it is general, and it
   is the largest effect measured here (53–75% at a nominal 5%).
4. **Acceptance at 1.5 × nominal is loose.** It would pass a true rate of 7% at a nominal 5%.
   §4.2 therefore also reports which cells are statistically above nominal.
5. **A sum-type rejection is a different kind of claim.** "Declared in advance" is not
   enough: it names a part, so it cannot produce a promoted member (§3.4).

Implementation choices where the assignment left room:

- Successive halving and the bandit allocate member computations over arms, not rows of data
  (§3.2). Greedy forward selection is selection over the columns a rule reads, in the sense of
  PLAN-01 §4.9, not a fitted model.
- Null cells have 4 000 searches (at least 2 000 were asked for), decided before the reporting
  run. The bound used is the upper end of the two-sided 95% Wilson interval, which is stricter
  than a one-sided 95% bound.
- Added because they answer acceptance (e): the post-hoc family, repeated submissions, the
  list chosen with knowledge of the later rows, paired comparisons, the mixed-sign dense world.
- The size–effect table stops at 4 608 measured members; larger sizes are a formula.
- `lab/search.py` is unchanged and there is no core patch.

## 9. What is not validated, not supported or incomplete

- **Worlds.** Only the cell in which the present inference was measured as near nominal:
  exogenous features with persistence up to 0.98 standardised over at most 120 bars,
  unpredictable returns, 2 500 rows, forward log returns at horizons 7 and 28 against matched
  exposure. Not run: features computed from price, slow level rules under regime drift, a
  missing price bar (PLAN-01 probes A, B, D), autocorrelated returns, `null_ar`,
  `null_persistent`, `null_feedback`, `null_drift`, other sample sizes and horizons. A change
  of the inference core at I1 requires the report to be re-run.
- **Inference path.** Only the per-bar path. `null_statistics` reports `inference`; any value
  other than `per_bar_tranche_series` (path-dependent targets, the controls baseline) is
  outside what was measured.
- **One-sided universes.** Modes 1 and 2 use `|t|`. Declared signs per member are not
  supported.
- **Strong control for procedure-level calibration**: measured as conservative in 34 cells,
  not proven.
- **Min-p with randomly drawn patterns** is an approximation; measured on one universe
  (`panel4`), where one of eight cell-levels is statistically above nominal.
- **Paired intervals** use a normal approximation.
- **Incomplete cells.** Pooled statistics only on `panel4`. Greedy forward selection only on
  `pairs12`; the arm procedures not on `pairs12`. Effect sizes 0.06 and 0.12 only, apart from
  the sparse world's grid. Universes above 4 608 members not run; larger sizes in §4.8 are
  formula extrapolations. Halving and bandit allocation only for equal arms and only over
  member computations, not rows of data. No protected-suite run, no Windows run.
- **Shared worlds.** The first 250 worlds of `mde_power` at 0.06 and 0.12 share their returns
  and first 24 features with the `panel4` sparse power cells, so §4.4 and §4.8 are not
  independent of each other.
- **Timings and memory** are for one machine.
- **Summary order.** The order of list entries under `summary` in the report follows the
  order in which sections were computed. Values do not depend on it and `result_sha256`
  covers the sections only.

## 10. Reproduction

```
python -m unittest discover -s tests -p 'test_lab_adaptive*.py'
python -m lab.adaptive --tune --workers 2 --out docs/lab/results/search01/tuning.json
python -m lab.adaptive --report --workers 2 --out docs/lab/results/search01/report.json
python -m lab.adaptive --tables docs/lab/results/search01/report.json
```

`--report` writes the file after each section, and `--resume` keeps sections the same code
already produced. `--only size mde_null power mde_power cost` selects sections, `--scale` shrinks
the simulation counts for a quick look, and `--suite tune` uses tuning seeds. The result is
deterministic in the seeds and does not depend on `--workers`. `result_sha256` in the report
covers every section except `cost`; for the committed report it is
`e74c7556d1505501981e2bb3135ecce3cb8806badcb82f12204cba6af3911cce`. The report names the
hashes of `lab/adaptive.py`, `lab/spaces.py` and the compute path; a test fails if the first
two no longer match and is skipped, with a message, if the compute path has changed.

## 11. Requests for integration I1

1. **A family matrix on a stated calendar.** `engine.family_matrix` returns the per-bar series
   trimmed to the rows where the family holds something, without the offset. A variant that
   takes or returns the calendar would let a universe be computed in chunks with identical
   batches (removing the memory limit of §5.1) and would allow statistics on a subset of rows.
2. **If STAT-01 changes how batches are formed or which statistic is resampled**, only
   `adaptive.null_statistics` and the call in `adaptive.validate` need to follow. Everything
   else is arithmetic on the pattern-by-member matrix. The report must then be re-run.
3. **CORE-02.** The declared search modes are `full_space`, `procedure_level` and
   `validation_split`, with the record bodies of §3.5. Full-space accounting is already what a
   complete `fixed` family is: a test runs the members of a universe through the unmodified
   engine and gets the same adjusted p-values. A pooled rejection names a part and needs its
   own grade semantics; it must not promote a member.
4. **MEM-01.** `procedure_declared` bodies can be stored opaquely. What needs enforcing: a
   universe hash precedes the outcomes of its members and of same-concept members on that
   data, and the number of lists submitted to one validation part.
5. **Module size.** `lab/adaptive.py` holds the panel worlds, the modes and the measurement
   harness, because wave 1 gives this task two files in `lab/`. Splitting the harness out is
   routine work for after I1.
