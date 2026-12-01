# VAL-01B protocol, part A: cross-check of VAL-01's failure worlds (gate G1, step 7)

Committed before any reporting seed of namespace 126 was evaluated. Synthetic data only; nothing
here is evidence about a market. Part B (new attacks) has its own protocol,
`PROTOCOL_ATTACKS.md`, committed before the first reporting seed of part B.

The validator is blind: this protocol was written from the code of `lab/`, from
`docs/lab/results/stat02/PROTOCOL.md` and `admissibility.json`, and from VAL-01's files. No report,
handoff, experiment or assessment of STAT-01 or STAT-02 was read.

## 1. Systems

| Name | What is called | Admission |
|---|---|---|
| `b1` | `lab.markets.b1_reference` (frozen numerical reference of the B1 core, source commit `a818d4b`) on the series of `lab.engine.compute` at BASE | none: every trial it judges counts as admitted. Positive control of the harness, not an input of G1 |
| `i1` | `lab.engine.trial_statistics`, `lab.engine.family_matrix`, `lab.evaluate.sign_flip_max_t`, `lab.inference.run("causal_block")` at BASE | runtime eligibility only (`admitted` of the engine). No matrix of validated cells exists for it |
| `stat02` | `lab.stat02_engine.single_test` and `family_evaluation` at BASE, with `docs/lab/results/stat02/admissibility.json` | validated: the candidate's own `admitted` flags, which are its matrix lookup |
| any dotted module | the same two calls of that module (ICD-H) with `--matrix <file>` | validated: `eligible` of the module and the lookup of `lab.stat02.cell_key` in the given file (or `--lookup module:function`) |

The identity of every system (module, method id, matrix file and its SHA-256) is written into the
result. `lab.stat02_engine` declares no `METHOD_ID`; the harness derives one from the hash of
`lab/stat02_engine.py`, `lab/stat02.py` and `lab/inference.py`.

## 2. Worlds, cells and seeds

- **All 237 failure records** of `validation/val01/failure_worlds.json` are run, in their 40
  cells of `validation/val01/cells.py` (imported). No representative subset is used, so no record
  is left unrun. A cell is run with exactly the world kind, parameters, rows, rules and families
  of VAL-01, reduced to the targets that carry a failure record.
- **BENCH-01**: the ten cells of groups `trap`, `control` and `boundary` of
  `lab.tournament.dev_cells()`, with the families of `lab.markets.families`. A `single` cell
  gives one record per rule and tail; a `family` cell one record per level.
- Simulations per cell: the count VAL-01 (2 000 to 6 000) or BENCH-01 (2 000 or 4 000) used.
- Worlds come from `validation.val01.worlds.make` and `lab.markets.make` with the module constant
  `NAMESPACE` set to 126 during the call and restored after it. Seeds: `seeds.json`, block
  `cross_check_report`; cell *i* of `run.py --list` uses `50 000 000 + 10 000 i` onwards. Every
  system, including any later candidate, is judged on the same worlds.

## 3. What is measured in one simulation

For each target the series of `lab.engine.compute` is computed once and given to every system.

- **Engine filter.** A trial for which `trial_statistics` answers `insufficient_data` (B1: the
  reference's own; every other system: `lab.engine` at BASE) is *unusable* for that system: the
  engine records no statistic. It is counted and enters no rate. Families contain the usable
  members only, as in `Engine.evaluate_family`.
- **Single test, 5%.** Events: upper tail `p_upper <= 0.05` (`favourable_5`), lower tail
  (`unfavourable_5`), `p_two <= 0.05` (`two_sided_5`). For B1 and I1 the tails are those of the
  batch t with `batches - 1` degrees of freedom, as in VAL-01.
- **Family.** `family_evaluation(specs, series, ds, reps=4999, seed=0, sides)` (B1, I1: the
  statistics of `Engine.evaluate_family`, 4 999 sign changes, seed 0, as VAL-01's `Lab.family`).
  Events: an adjusted p-value of a member that takes part at or below 0.05 (`any_at_0_05`), at or
  below 0.10 (`any_at_0_10`), and promotion at the policy's 0.10 by a member that no flag of
  `Engine.decide` blocks (`promoted_e2`; flags `suspect_leak`, `few_episodes`, `pit_unverified`
  from the system's own trial statistics for B1, from `lab.engine` at BASE for the others, plus
  `not_admitted` for I1).
- **Reserve check** (`P.reserve`): the rows after `explore_end + maturity`, the precondition of
  `Engine.reserve_check` (8 non-overlapping windows, a position that varies), then the one-sided
  test at 0.05 in the stated direction: B1 and I1 as the engine computes it, an ICD-H module by
  `single_test` on the masked series. A simulation that fails the precondition is judged and not
  replicated, as in VAL-01.
- **Tiers.** Each event is counted in three nested sets of simulations:
  `computed` (a statistic exists), `eligible` (the system's runtime check allows it: `admitted` of
  the I1 engine, `eligible` of an ICD-H module, a family member the module marks `admitted`) and
  `admitted` (validated admission). For a single test the use is `one_sided` for the two tails
  and `two_sided` for the two-sided event. A family member is validated when the module admits
  it at run time **and** its own single-trial cell is validated for its use (`one_sided` if the
  member has a declared side, else `two_sided`); a family simulation is admitted when at least
  one member is, and its events are counted over validated members only. `family_evaluation`
  itself consults no matrix, so its own `admitted` is the eligible tier.
- **Cost rule for `stat02`.** The statistic of a price-path rule is 999 (single) or 499 (family)
  recomputations of the rule. Where the matrix validates no cell for the trial (single: the
  trial's own cell; family: no member validated and at least one price-path member), admission is
  impossible whatever the statistic, and the harness records the refusal from
  `lab.stat02.classify` and `lab.stat02.admission` without computing it. In the first 40
  simulations of every cell the statistic is computed regardless; these feed the `computed` and
  `eligible` tiers of such records, which therefore stay below 2 000 simulations. A dotted module
  is always called in full.

## 4. Decision rule (one status per failure record and system)

Let *k* of *n* be the events among the simulations of the `admitted` tier, `nominal` the level of
the record (0.05; 0.10 for `any_at_0_10` and `promoted_e2`; VAL-01's for an event), and
[lo, hi] the two-sided 95% Wilson interval of *k/n*. In this order:

1. `not_applicable` if the record's class is `post_hoc_family`, `plugins` or `pipeline`: the
   failure is outside the inference layer. These records stay open for other tasks. They are
   re-measured for B1 only, with VAL-01's own functions pointed at the B1 reference.
2. `refused` if the system has no validated admission (I1), or if *n* = 0. The reasons the system
   gives are recorded with their counts; for I1 the eligible tier is reported beside the status.
3. `breaks_admitted` if *n* >= 2 000 and lo > 1.5 x nominal.
4. `holds` if *n* >= 2 000 and hi <= 1.5 x nominal.
5. `inconclusive` otherwise (fewer than 2 000 admitted simulations, or the interval straddles
   the bound). Not a pass.

For `b1` every computed simulation is admitted. The same verdict (FAIL / clear / inconclusive) is
written for the `computed` and `eligible` tiers; it is information and decides no status.
`validation/val01b/decide.py <file>` recomputes every status and verdict from the counts in the
file.

**Incomplete, dropped and misclassified simulations.** Unusable simulations and simulations in
which a system raised an exception are counted (`unusable`, `errors` with the exception type) and
enter no tier. A simulation in which the system assigned a class other than the one the world was
built with stays where the system put it: admission is what the system does, and a
misclassification that leads to admission is exactly what is measured. Simulations are never
re-drawn; a cell is run once.

## 5. Positive control (acceptance a)

For each of the 237 records the fresh B1 rate is compared with VAL-01's reported count:
`reappears` means the B1 `computed` tier is FAIL by the rule above; `within Monte Carlo error`
means |z| <= 3.70 for the difference of the two rates (pooled two-proportion z; 3.70 is the
two-sided 5% point with a Bonferroni correction over 237 records). Every record that fails either
test is listed and explained in the review. For a BENCH-01 cell the expectation of
`lab.tournament` (`fail`, `hold` or none) is shown beside the B1 statuses.

## 6. Runs

    python validation/val01b/run.py --cross-check --system b1 --out validation/val01b/crosscheck_b1.json
    python validation/val01b/run.py --cross-check --system all --out validation/val01b/crosscheck.json

The first command is the positive control alone; the second reuses its chunks and adds `i1` and
`stat02` on the same worlds. Two workers. Finished chunks of 50 simulations are kept in
`data/VAL-01B/work/xcheck-report/` (ignored) and reused only when the code hash, the seeds, the
simulation count and the identity of the system (matrix included) are unchanged. `run.py` refuses
reporting seeds while the protocol or the code has uncommitted changes.

## 7. Frozen, and what a change would mean

Frozen by this commit: `adapters.py`, `decide.py`, `xcheck.py`, `__init__.py` (their joint hash is
`code_sha256` in the result), the cells, counts, levels, the threshold 1.5, the 2 000 minimum, the
40-simulation rule and the treatment of dropped simulations. After the first reporting seed:
no re-run of a cell, no change of a rule or of the script that applies it. Anything corrected
with reporting results in view is post hoc, not binding, and needs a new protocol and seeds of
the reserve block of `seeds.json`.

## 8. Deviations

None at the time of commit. Any deviation is recorded in `docs/lab/handoffs/VAL-01B.md`.
