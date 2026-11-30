# STAT-03: integration notes

Nothing in `lab/engine.py`, `lab/inference.py`, `lab/stat02*.py` or any other file outside the
owned paths was changed by this task, and no patch of the core is delivered (the assignment asks
for a list instead). Everything below is for the coordinator. Synthetic evidence only; none of
it authorises research on real outcomes, and nothing here chooses between the readings R1 and R2
of the open owner decision.

## 1. What exists

| File | Role | Imported by the engine today |
|---|---|---|
| `lab/stat03.py` | Class of a rule (STAT-02 classes plus the extended response scan), rescaled batch test, randomised price paths, tiered family test on the rescaled terms, tournament pipelines | no |
| `lab/stat03_engine.py` | ICD-H adapter: `METHOD_ID`, `classify`, `single_test`, `family_evaluation` | no |
| `lab/stat03_worlds.py` | Worlds with recorded truth for responses and asymmetry | no |
| `lab/stat03_run.py`, `lab/stat03_assess.py` | Suites and the assessment that writes `measurements.json` (ICD-G) | no |
| `docs/lab/results/stat03/measurements.json` | The ICD-G file STAT-04's matrix builder reads | no |

## 2. The adapter (ICD-H)

    from lab import stat03_engine as A
    A.METHOD_ID                                   # "stat03/<12 hex>": changes with any constant of CONSTANTS
    A.classify(n, series, raw=None)               # {"class": "exogenous" | "responsive" | "price_path", ...}
    A.single_test(n, ds, series, matrix=None)     # class, method, t, p_two, p_upper, p_lower, eligible, coords, reasons
    A.family_evaluation(specs, series, ds, reps, seed, sides=None)   # (rows, summary)

- `single_test` and `family_evaluation` report **eligibility only**: whether the statistic was
  computed for this trial. `matrix` is accepted for the call shape and never read. No result
  field says "admitted". Admission is STAT-04's lookup of the cell (`class`, `coords`) in a
  matrix built from `measurements.json`, applied by the caller.
- `coords` are raw: `horizon`, `bars` (bars of the trial's series) and `tau` (memory of the
  tranche weights, the same quantity as in STAT-02), not rounded.
- Deterministic in the spec, the data and the seed. A price-path single test draws its paths
  from `[124, 0, lab.stat02_engine.seed_of(n, ds)]`; a family draws sign patterns from
  `[124, 1, seed]`.
- `family_evaluation(..., two_sided=A.TWO_SIDED)`: classes whose members are tested two-sided
  whatever direction was declared. The default `("responsive", "price_path")` is the behaviour
  of the STAT-02 candidate and belongs to reading R2. `two_sided=()` tests every member in its
  declared direction. **The caller chooses; the adapter does not.** `sides` and `two_sided` are
  the only places where the open decision enters the method.

## 3. What an integration would have to change in `lab/engine.py`

Listed, not patched. The three blocks are those of `docs/lab/results/stat02/core.patch`.

1. **`trial_statistics`, per-bar path.** Call `stat03_engine.single_test(n, ds, series)` in
   place of `I.causal_block` and the batch test on `differential`. Fields to carry into the
   result: `class` (as `rule_class`), `method`, `t`, `p_two`, `p_upper`, `p_lower`, `eligible`,
   `coords`, `reasons`, `q` (batches; `None` for a price-path rule), `paths` (reference paths of
   a price-path rule). For a price-path rule `t` is the statistic standardised by its reference
   law and the p-values are ranks among 99 paths, so the smallest one-sided p-value is 0.01.
   The engine then asks STAT-04 whether the cell is admitted for the use it wants (two-sided,
   upper, lower) and treats "eligible and not admitted" as it treats a refused trial today.
2. **`evaluate_family`.** Call `stat03_engine.family_evaluation(specs, series, ds, reps, seed,
   sides, two_sided=...)`. Rows keep `t_batch` and `p_sign_flip` (read by `lab/campaign.py`
   `decide`) and carry `eligible`, `rule_class`, `tier_bars` (−1 for a member judged by
   randomised paths, which the default configuration does not use) and `reason`. The record's
   `sign_flip` becomes `{"method": METHOD_ID, "tiers", "members", "p_global"}`. A member that is
   eligible in the family still needs STAT-04's admission before it may be promoted.
3. **`reserve_check`.** The one-sided p-value comes from `single_test` (`p_upper` or `p_lower`
   in the declared direction) and needs the one-sided admission of the cell from STAT-04.
4. **A missing price bar.** A batch trial drops the affected decisions and reports
   `gap_rows`; a price-path trial is not eligible, with the reason `price path: a bar without a
   price …`. The engine should surface that reason instead of a p-value.

## 4. What else has to change, outside the engine

- `lab/policy.py`: add `stat03.py` and `stat03_engine.py` (and, through them, `stat02.py`,
  which they import) to `COMPUTE_PATH`, so that a change of the method changes the fingerprint.
- `lab/tournament.py`: `python -m lab.tournament --pipeline lab.stat03:pipeline` and
  `lab.stat03:pipeline_refuse` work today without registration. `pipeline` admits every class
  to an undirected (two-sided) family test; `pipeline_refuse` leaves responsive members out.
- STAT-04: `measurements.json` follows ICD-G. Records are per (world, rule, horizon, bars,
  assigned class); a simulation in which the classifier assigned another class is in the record
  of that class. `seen = eligible + sum(dropped)`. `tau` is the mean memory over eligible
  simulations. Family records carry `admitted_members` summed over searches and `class_mix`.
  The method labels and costs that ICD-G has no field for are in `report.json`.
- The STAT-02 candidate is imported, not copied: `lab.stat02.classify`, `batch_design`,
  `family_test`, `path_reasons`, `sources`. It must stay importable.

## 5. Proposals for the shared interfaces (not adopted here)

1. ICD-G has no field for the share of simulations a record represents when a rule is split
   between two assigned classes. It can be derived (`seen` of the record over the sum of `seen`
   of the records of the same world, rule, horizon and bars), which is what the assessment does.
2. ICD-H `family_evaluation` has no argument for the classes that are tested two-sided. This
   adapter adds the keyword `two_sided` with the STAT-02 behaviour as default; a caller that
   never passes it gets the frozen call shape.
