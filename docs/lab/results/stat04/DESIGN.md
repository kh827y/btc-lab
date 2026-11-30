# STAT-04 — admission layer: declared design

Rules `btc-lab/stat04-rules/1`. Written and committed (milestone M1) before any measurement file
was processed by this layer and before its author parsed any existing result file. Synthetic
study only. Nothing here admits a method, and nothing here is evidence about a market.

The layer turns ICD-G measurement files (`COMMON.md` §5) into an admissibility matrix and answers
one question at run time: *may this trial, or this family, of this method be used as evidence for
this declared use?* Every rule on the way from a file to that answer is below. Where a rule
leaves a doubt, the answer is refusal.

## 0. What the author had seen when this was written

- The assignment (`STAT-04.md`, `COMMON.md`); PLAN-01 §4.5, §8.3, §8.5 and the STAT-01 and
  CORE-02 assignments; `lab/stat02.py`, `lab/stat02_matrix.py`, `lab/stat02_engine.py`; the
  registry of `lab/inference.py`; `lab/engine.py` and `lab/campaign.py` `decide`;
  `docs/lab/results/stat02/PROTOCOL.md` and `INTEGRATION.md`; `REPORT.md` §6.2–6.3 and §10;
  `docs/lab/handoffs/STAT-02.md` from "Deviations" to "Unresolved".
- For one interface question (which coordinates a runner will write): the "Measurement design"
  and items 2–6 of `STAT-03.md` and the composition steps of the P1 `README.md`.
- **Not opened:** any JSON result file (`report.json`, `admissibility*.json`, `assessment.json`,
  tuning files), any P1 `dev/*` branch, anything under `data/`.
- Disclosure: `REPORT.md` §6.3 quotes aggregate counts of the STAT-02 matrix and the reasons for
  them (a hidden response, a few simulations given another class, price-path cells short of
  simulations). Those sentences were in view. No constant below was chosen to make a particular
  STAT-02 cell pass or fail; §12 lists every constant with its origin.

## 1. Terms

| Term | Meaning |
|---|---|
| file | one ICD-G document |
| record | one element of `single` or `family` |
| design | the single records of one file that share `(world, rule, horizon, bars)`; they partition the simulations of one experiment by assigned class. **The design is the unit called a "measurement" for single tests** |
| complete / short | a record (or a pooled design) with at least / fewer than 2 000 eligible simulations |
| point | one null single record, placed at its `(class_assigned, horizon, bars, tau)` |
| contribution | what a point does for one use: `validated`, `failed`, `incomplete` or `minority` |
| neighbourhood | all points of the trial's class and horizon within one octave of its bars and memory (§5). **This is the "cell" of a single-test lookup** |
| family cell | a discrete key of a family (§6) |
| use | `one_sided` or `two_sided`; for a family the only use is `family` |
| binding | `(method, code_sha256, protocol_commit)` |
| primary / foreign | a point whose file carries the protocol commit the caller declares / any other |

## 2. Input validation (V)

A file is valid only if every rule holds. **One invalid file voids the whole build**: the matrix
is written with `status: "void"`, the errors, and no evidence, and it admits nothing. A bad file
is never skipped, because a skipped file could be the one that holds the failures.

- **V1** The bytes are UTF-8 and one JSON value. `NaN`, `Infinity`, `-Infinity` and a repeated
  key in any object are errors.
- **V2** The top level is an object with exactly the keys `schema`, `method`, `code_sha256`,
  `protocol_commit`, `namespace`, `seed_block`, `nominal`, `single`, `family`.
- **V3** `schema` is `"btc-lab/measurement/1"`. `method` is a non-empty string of at most 200
  characters without leading or trailing white space. `code_sha256` is 64 lower-case hexadecimal
  characters. `protocol_commit` is a full commit id: 40 lower-case hexadecimal characters.
  `namespace` is an integer ≥ 0. `seed_block` is two integers `0 ≤ first ≤ last`. `nominal` is
  the number 0.05. `single` and `family` are lists.
- **V4** A boolean is never accepted where an integer or a number is required. An integer field
  must be a JSON integer (`2000.0` is an error). Every number is finite.
- **V5 single record**: exactly the sixteen keys of ICD-G. `world`, `rule` non-empty strings;
  `true_null` boolean; `class_assigned` one of `lab.stat02.CLASSES`; `class_true` one of them or
  null; `horizon`, `bars` integers ≥ 1; `tau` null or a number > 0; `seen`, `eligible`, `upper`,
  `lower`, `two_sided` integers ≥ 0; `dropped` an object of non-empty reason → integer ≥ 0;
  `sum_t` a number; `sum_t2` a number ≥ 0.
  Identities: `seen = eligible + Σ dropped`; `upper`, `lower`, `two_sided` ≤ `eligible`;
  `sum_t² ≤ eligible · sum_t2 · (1 + 1e-9) + 1e-9`; with `eligible = 0` both sums are 0.
- **V6 family record**: exactly the fourteen keys of ICD-G, plus the optional key `tier_mix`
  (§6, §14). `world`, `family` non-empty strings; `true_null` boolean; `size`, `horizon`, `bars`
  integers ≥ 1; the counts integers ≥ 0; `class_mix` an object of class → integer ≥ 0 whose
  classes are in `lab.stat02.CLASSES` and whose values sum to `size`; `tier_mix`, if present, an
  object of tier label → integer ≥ 0 whose values sum to at most `size`. A tier label is a
  decimal integer string other than `"0"`: the batch length in bars, or `"-1"` for a tier that
  has no batches.
  Identities: `eligible ≤ seen`; `any_false_05 ≤ any_false_10 ≤ eligible`;
  `any_true_05 ≤ any_true_10 ≤ eligible`; `admitted_members ≤ eligible · size`; a record with
  `true_null: true` has `any_true_05 = any_true_10 = 0`.
- **V7 one record per key.** Within a file no two single records share
  `(world, rule, horizon, bars, class_assigned)`, and no two family records share
  `(world, family, size, horizon, bars, class_mix, tier_mix)`.
- **V8 across files.** All files of one build carry the same `method` and the same
  `code_sha256`. No file is given twice (same bytes). No two files with the same `namespace`
  have intersecting seed blocks, because their simulations would not be independent. A build
  without any file is void.
  `protocol_commit` may differ between files (§8, L3).
- **V9 reporting seeds.** A file whose `seed_block` starts below 50 000 000 is *not a reporting
  file*: its records can refuse and can never support (`COMMON.md` §6: seeds below that are test
  and tuning seeds).

The validator trusts three things it cannot check: the `true_null` label, the truth of the
counts, and that the seeds of the block were not used before. They are the runner's and the
coordinator's responsibility and are part of the residual assumption (§5.4).

## 3. Criteria (C) — unchanged numbers

All intervals are two-sided 95% Wilson intervals (`lab.evaluate.wilson`).

- **C1 single, `one_sided`:** upper bound of `upper / eligible` ≤ 0.075 **and** upper bound of
  `lower / eligible` ≤ 0.075 **and** `|sum_t / eligible|` ≤ 0.1, with `eligible` ≥ 2 000.
- **C2 single, `two_sided`:** upper bound of `two_sided / eligible` ≤ 0.075, with `eligible`
  ≥ 2 000. This use is STAT-02's proposal. It is kept apart everywhere and is never reported as
  meeting criterion (b).
- **C3 family:** upper bound of `any_false_05 / eligible` ≤ 0.075 **and** upper bound of
  `any_false_10 / eligible` ≤ 0.15, with `eligible` ≥ 2 000 searches.
- **C4 demonstrated failure.** Evidence *for* validity needs 2 000 simulations; evidence
  *against* it counts at any number. A short record is `failed` for a use if the **lower** Wilson
  bound of a rate that the use limits exceeds its limit (0.075; 0.15 for `any_false_10`). The
  mean t of a short record is not judged.

## 4. Treatment of every simulation (S) — single tests

Only records with `true_null: true` are evidence about the level. A single record with
`true_null: false` measures power; it is listed and has no effect.

| Kind of simulation | Treatment |
|---|---|
| seen | Reported. Never enters a rate |
| eligible | The denominator of every rate and of the mean t. Completeness is counted in eligible simulations only |
| dropped, any reason | Not a rejection and not in a denominator: at run time such a trial is not eligible and cannot be admitted. A dropped simulation never helps to reach 2 000. Reported by reason |
| assigned to another class | Stays in its own record, as ICD-G requires, and is judged by S3–S5 |

- **S1** Records are grouped into designs. A design never spans two files.
- **S2 own verdict of a record, per use.** Complete: `validated` or `failed` by C1 or C2 on its
  own counts. Short: `failed` by C4, otherwise `short`.
- **S3 pooled verdict of a design, per use.** `N` = Σ `eligible` over all records of the design.
  `K` = Σ rejections over the records whose own verdict for that use is not `failed`. If
  `N` < 2 000 the design is `incomplete`. Otherwise it is `validated` if the upper bounds of
  `K_upper / N` and `K_lower / N` (one-sided) or of `K_two / N` (two-sided) are ≤ 0.075, else
  `failed`. The pool carries no mean-t condition: the mean-t limit is a property of one
  statistic and is judged on every complete record (S2); a short record never supports
  admission, so no admission rests on an unchecked mean t.
- **S4 contribution of a record to its point, per use:**

  | Own verdict | Pooled verdict | Contribution |
  |---|---|---|
  | `failed` | any | `failed` |
  | not failed | `failed` | `failed` |
  | not failed | `incomplete` | `incomplete` |
  | `validated` (complete) | `validated` | `validated` |
  | `short` | `validated` | `minority` — neither supports nor blocks |

- **S5 pooling and independence.** The only pooling in this design is S3: across the assigned
  classes of one design in one file. Every simulation has exactly one assigned class, so the
  pooled count equals the number of independent simulations of that design; nothing is counted
  twice. There is **no pooling across rules, worlds, horizons, sample sizes, files or
  protocols**, and none may be added after results are seen. Rules of one world may share
  simulated paths; because they are never pooled, that dependence does not enter any interval.

What S3–S4 establish. For a null design whose pooled verdict is `validated`, the frequency of a
rejection *that an admitted cell could turn into evidence* is bounded whatever the classifier
did in a given simulation: the simulations given a rare class are in the pool with their own
rejections. A few simulations given another class therefore no longer block a neighbourhood as
"incomplete" (the STAT-02 artefact), and they cannot hide either: if they push the pool over the
limit every point of the design is `failed`, and if they reject often enough to show it (C4)
their own point is `failed`. What is *not* established is the rejection rate conditional on the
rare class; it is covered at design level only (§5.4, A1-d).

## 5. Single-test domain (D)

### 5.1 Rule

A lookup has a class `c`, a use `u`, the raw coordinates `horizon` (integer), `bars` (integer)
and `tau` (a positive number, or absent for a statistic without a memory coordinate), and a
declared binding.

- **D1 candidates:** the points with `class_assigned = c`, the **same horizon exactly**, and
  the same presence of `tau` (a point without `tau` is never compared with a trial that has one).
- **D2 neighbourhood:** the candidates within one octave in every remaining coordinate:
  `m ≤ 2·x` and `x ≤ 2·m` for bars, and for `tau` where present (bounds included).
- **D3 blockers:** every point of the neighbourhood, primary or foreign, reporting or not,
  whose contribution for `u` is `failed` or `incomplete`. **One blocker refuses.**
- **D4 supporters:** the primary points of the neighbourhood from reporting files whose
  contribution for `u` is `validated`.
- **D5 bracketing:** for every combination of sides — bars at most / at least the trial's, and
  the same for `tau` where present (four combinations, or two) — at least one supporter lies on
  that combination of sides. A supporter with an equal coordinate is on both sides of it.
- **D6 worlds:** the supporters come from at least four different `world` values.
- **Admitted** iff D3 finds nothing and D5 and D6 hold.

The world, the rule and the file are never coordinates: a neighbourhood is judged by the worst
of everything measured in it. `class_true` is never used for admission: the class the engine
can observe is the assigned one. It is reported, so that a classifier can be judged.

### 5.2 Why this rule

- STAT-02 rounded a trial to a grid cell, which assumes validity is monotone in each coordinate.
  D5 does not assume a direction: the trial must be surrounded.
- D5 implies that the trial lies in the convex hull of the supporters, so nothing beyond the
  measured hull is admitted. A trial with a memory shorter than every measured one is refused,
  even if short memories are believed to be easy.
- Horizon is a declared integer that a runner controls exactly, so it is matched exactly and no
  smoothness in the horizon is assumed. Bars and memory are realised quantities that scatter;
  they are bracketed.
- The blocking distance equals the supporting distance. A failure therefore refuses a region
  that is fixed by the failure alone (one octave around it) and that no other measurement can
  shrink (§9). A trial that sits exactly on a validated design is still refused when a failed
  design lies within an octave: between a failure and a success the layer does not guess where
  the boundary is.

### 5.3 What a runner must supply for a claim at a trial

For the class, the use and the exact horizon of the trial, null designs on reporting seeds of
the protocol the caller will declare, such that:

1. every design in the octave around the trial's (bars, memory) is complete and passes C1 or C2,
   in every world measured there;
2. passing designs lie on all four sides (smaller bars and shorter memory, smaller and longer,
   larger and shorter, larger and longer; two sides for a statistic without memory);
3. those passing designs come from at least four null worlds.

A product design (rules of graded memory × sample sizes, with neighbouring values at most a
factor two apart, in every null world, at every horizon to be used) supplies this for the
interior of its range and for nothing outside it.

### 5.4 Residual assumption A1, and the measurement that tests it

**A1 — no interior excess within an octave.** If the method meets the criterion at every
measured null design within one octave of a trial's bars and memory, at the trial's horizon and
class, on all four sides of the trial and in at least four null worlds, then it meets the
criterion at the trial's own coordinates. In parts:

- **(a) shape:** as a function of (log bars, log memory) the null rejection rates and the mean t
  have no interior maximum, inside the box spanned by bracketing designs at most two octaves
  wide, that exceeds the limits when the measured designs do not. Monotone dependence in each
  coordinate, in either direction, is a special case.
- **(b) worlds:** the null worlds and rules measured stand for the process that produced the
  trial's data. Four worlds is a floor, not a proof.
- **(c) location:** a record is placed at one `tau`, although the memory varies between the
  simulations of a design. The runner must write the mean over the eligible simulations.
- **(d) class:** a trial whose assigned class is rare for its kind of rule is covered by the
  pooled design rate (§4), not by a rate conditional on that class.
- **(e) labels:** `true_null`, the counts and the freshness of the seeds are as declared.

**Test of A1(a):** interior probes. For a bracket that an admission used, measure new null
designs whose realised (bars, memory) fall strictly inside it, near its geometric centre, in the
same worlds and on fresh seeds. A1 predicts that they pass. The builder needs no change to use
them: a probe is a point, and a failing probe blocks its octave. A1(b) is what VAL-01B attacks;
its file, built into the same matrix, can only refuse (§8, L3).

## 6. Family domain (F)

### 6.1 Cell

A family is admitted only at measured coordinates within a declared tolerance; there is no
interpolation between family cells. The cell of a family is the tuple:

| Coordinate | Quantisation |
|---|---|
| horizon | exact; a family whose members differ in horizon has no cell |
| bars | octave: `[2^k, 2^(k+1))` |
| size (members) | octave: 1, 2–3, 4–7, 8–15, 16–31, 32–63, 64–127, … |
| class mix | for each class of `lab.stat02.CLASSES`: 0 if absent, else the quarter of its share of the members, 1 to 4 (`ceil(4·members/size)`) |
| tier mix | for each tier label, and for `none` (members in no tier): the quarter of its share, as above; tiers with no member are omitted |
| admitted share | 0 if no member takes part, else the quarter of (members that take part / size) |

For a record, the admitted share is `admitted_members / (eligible · size)`; a record without an
eligible search has an unknown admitted share. For a trial it comes
from the adapter: `size` = number of members, `class_mix` from the members' classes, `tier_mix`
from their tier or batch length, the admitted count from the members the family test admitted.

ICD-G/1 has no field for the tier or batch length, which the assignment requires as a family
coordinate. The validator therefore accepts the optional key `tier_mix` (V6). A family record
without it has an unknown tier coordinate: it can never support a cell, and if it blocks, it
blocks every cell that agrees with it on the other coordinates. With files that follow ICD-G/1
to the letter, **no family can be validated**; that is the declared, fail-closed consequence and
it is reported to the coordinator (§14).

### 6.2 Verdict of a family record

- `true_null: true`: complete → `validated` or `failed` by C3; short → `failed` by C4, otherwise
  `incomplete`. There is no pooling of family records.
- `true_null: false` (a family with true members): never supports and is never required. It is
  `failed` if it is complete and fails C3, or short and fails by C4; otherwise it has no effect.
  A false promotion beside true members is still a false promotion.
- Searches that are seen and not eligible are not false promotions and are in no denominator.

### 6.3 Status of a family cell and lookup

- **blockers:** every record, primary or foreign, reporting or not, that falls into the cell (or
  matches it with an unknown coordinate) and is `failed` or `incomplete`. One blocker refuses.
- **supporters:** primary null records from reporting files in the cell that are `validated`.
- **validated** iff there is no blocker and the supporters come from at least four worlds.
- A family that is not validated is **`eligible_not_validated`**: its adjusted p-values may be
  computed and recorded, and nothing may be promoted on them.
- A record in which no member took part validates only cells with admitted share 0. A family
  that holds its level because its members were refused is therefore never read as calibrated
  for a family whose members take part.

### 6.4 Residual assumption A2, and its test

**A2 — homogeneity within a family cell.** Families that agree in every coordinate of §6.1 have
a family-wise error no worse than the worst family measured in the cell, in at least four null
worlds. The cell does not see the dependence between members, the sides of the member tests
(ICD-G/1 does not record them) or anything finer than a quarter or an octave.
**Test:** measure, on fresh seeds and in the same cell, families built differently: strongly
correlated members and independent ones, one-sided and two-sided members, the extreme
compositions of each quarter. A2 predicts that they pass; one that fails blocks the cell.

## 7. Matrix (M)

- **M1** The matrix is a function of the set of file contents and of these rules, and of
  nothing else: not of file names, argument order, time or machine. Files are ordered by the
  SHA-256 of their bytes.
- **M2** It records: format `btc-lab/stat04-admissibility/1`; `status` (`built` or `void`) and
  errors; the rules id and every constant of §12; the SHA-256 of `lab/stat04.py` (line endings
  normalised to LF); the binding (`method`, `code_sha256`, the sorted protocol commits); per
  input its SHA-256, size, namespace, seed block, protocol commit and whether it is a reporting
  file; every point with its counts, verdicts and contributions; every family record with its
  cell and verdict; a table of cells per protocol commit (the lookup of §5 evaluated at every
  measured coordinate, and every family cell); and `sha256`, the hash of the canonical JSON of
  everything else.
- **M3** Written as JSON with sorted keys and LF line ends. Rebuilding from the same files gives
  the same bytes.
- **M4** A matrix is usable only if it parses under V1, has the expected format and rules id,
  `status: "built"`, a `sha256` that matches its content, and a builder hash equal to the hash
  of the `lab/stat04.py` that is running. Anything else — absent, unreadable, void, edited by
  hand, built by other rules or other code — admits nothing.

## 8. Lookup (L)

    admission(method_id, code_sha256, coords, cls, use, matrix, protocol_commit=None)
    family_admission(method_id, code_sha256, coords, matrix, protocol_commit=None)

Both return, always: `admitted`, `status`, `use`, `cell`, `relied_on` (the supporters),
`reasons` (one entry for every ground of refusal found at the stage that refused; `relied_on` is
empty when the answer is a refusal), and the
binding and matrix hash that answered. They never raise on bad input; they refuse.

- **L1 matrix.** Not usable by M4 → refused.
- **L2 method and code.** `method_id` or `code_sha256` differs from the matrix → refused
  (stale).
- **L3 protocol.** `protocol_commit` must be given and be one of the matrix's protocol commits;
  otherwise refused (stale). Only primary points and records support. **Foreign ones block
  exactly as primary ones do and never support**, so an adversarial file (VAL-01B) or a second
  run can be built into the same matrix and can only take admission away. The protocol commit is
  a seventh argument because P1 names it as part of staleness; a call without it is refused.
- **L4 query.** `use` not in (`one_sided`, `two_sided`), `cls` not in `lab.stat02.CLASSES`, or
  coordinates that are missing, of the wrong type, boolean, non-finite or non-positive →
  refused.
- **L5 domain.** §5 for a single test, §6 for a family.
- **L6 uses are separate.** A lookup for a use reads the contributions of that use only.
  `two_sided` evidence never answers a `one_sided` lookup, and the reverse.
- **L7 eligibility is not admission.** The lookup judges coordinates. A caller admits a trial
  only if the method reports it eligible **and** the lookup admits it; `admit_trial` and
  `admit_family` do exactly this for an ICD-H result and refuse when `eligible` is not `true`.

## 9. Why evidence is monotone (P3)

- A blocker refuses by itself (D3, §6.3), and neither supporters nor other files are consulted
  to decide whether it blocks. Adding any measurement — validated, failed or incomplete — leaves
  every existing blocker in place. So a validated measurement cannot weaken a refusal that
  another measurement caused.
- A failed or incomplete design contributes only `failed`, `incomplete` or `minority` (S4);
  none of these is a supporter. Designs do not change each other's contributions (S1, S5), and
  family records do not either. So adding a failed or incomplete measurement adds blockers and
  no supporter: it cannot turn a refusal into an admission.
- Adding a file can also void the build (V8), which admits nothing.
- The region a failure refuses is one octave around it at its class and horizon, or its family
  cell. It is defined without reference to any other measurement.
- Uses are separate (L6), and a cell has no world coordinate, so a pass in one world cannot
  outvote a failure in another.

## 10. What a method runner must write

1. One ICD-G file per namespace and seed block, valid under §2; `protocol_commit` the full
   commit id of the protocol; `code_sha256` computed as the adapter will compute it at run time.
2. Reporting seeds only (first seed ≥ 50 000 000) for anything meant to support.
3. For each design all class records with the **same** `horizon` and `bars`; `tau` the mean
   memory of the record's eligible simulations. Records of one design that differ in `bars` are
   different designs here, and a short one blocks its octave.
4. Runs sized so that every design intended as support has ≥ 2 000 eligible simulations in its
   main class, after drops.
5. The coverage of §5.3 for every region in which admission is wanted; nothing is inferred
   outside it.
6. For families: `tier_mix`, one record per composition, ≥ 2 000 eligible searches, at least
   four null worlds per cell (§6).
7. Every null design that was run, including failed and short ones. The builder cannot see an
   omitted file.

## 11. Enforcement (P8) — plan

To be established by tests at BASE: `lab.campaign.decide` (I1 commit `352506a`) holds a
candidate whose trial result lacks `admitted: true`; that flag is the run-time predicate of
`lab.inference` and no matrix is consulted anywhere in `lab/engine.py`.

- A wrapper in `lab/stat04_enforce.py` asks this layer for the admission of the family and of
  every candidate (use from the declared sign of the hypothesis: a direction is `one_sided`,
  `any` is `two_sided`; a reserve check is `one_sided`), and lets the unmodified engine decide
  with refused trials marked not admitted, so that the engine's own hold applies. With no
  matrix, or an empty one, nothing is promoted and no reserve check returns `replicated` or
  `contradicted`.
- `enforcement.patch` (unapplied) states the same calls inside `Engine.decide`,
  `Engine.reserve_check` and `lab.campaign.decide`. Tests apply it to a copy of `lab/` in a
  temporary directory and repeat the demonstration there.
- Whether a member that follows returns may be promoted on a two-sided family test (the open
  owner question of STAT-02) is not decided here. The layer answers for the use it is asked
  about and never upgrades one use to the other.

## 12. Constants

| Constant | Value | Origin |
|---|---|---|
| nominal level | 0.05 (and 0.10 for `any_false_10`) | assignment |
| interval | two-sided 95% Wilson | assignment |
| rate limits | 0.075; 0.15 at 10% | assignment (1.5 × nominal) |
| mean-t limit | 0.1 | assignment |
| minimum eligible simulations / searches | 2 000 | assignment |
| reporting seeds start | 50 000 000 | `COMMON.md` §6 |
| octave (neighbourhood and bands) | factor 2 | this design: the spacing of the STAT-01/02 sample sizes and memory grid, so a product design of that kind can bracket |
| minimum worlds | 4 | this design: not below the strictest value `lab.stat02_matrix` used (4, 4, 3) |
| share quantum (family) | quarter | this design |

## 13. Random streams

Namespace 125, `numpy.random.default_rng([125, stream, seed])`, for fabricated fixtures of
property tests only. Streams: 0 validator, 1 builder and lookup, 2 monotonicity, 3 family,
4 fixtures, 5 enforcement worlds. Seeds 0–999 999 (tests and development). This task draws
nothing from the tuning block (1 000 000–49 999 999) or the reporting block (50 000 000 up), and
simulates no error rate. The enforcement tests build synthetic datasets with
`lab.worlds.make_world` and the small integer seeds the existing engine tests use; they are
fixtures of an engine run, and no rate is estimated from them.

## 14. Questions for the coordinator (work continues without them)

1. **ICD-G has no tier or batch-length field for families**, and P5 requires that coordinate.
   Reading A: the coordinate is mandatory, so no ICD-G/1 file can validate a family. Reading B:
   runners add `tier_mix` to family records. This design implements both at once: the key is
   optional, and without it family admission is refused. A runner should not add it without the
   coordinator's word, because ICD-G is frozen.
2. **How `code_sha256` is computed** is not fixed by ICD-G or ICD-H. The engine must be able to
   recompute it for the adapter it runs; a function in the adapter (`code_sha256()`) is
   proposed.
3. **`protocol_commit` is required here as a full 40-character id.** ICD-G says `str`.
4. **A design's class records must share `bars`** (§10 item 3), and `tau` is read as a mean.
5. ICD-G family records carry one `horizon` and no sides; families of mixed horizon are refused.

## 15. Changes after M1

None at the time of this commit. Any later change of a rule is listed here with its reason and
with what had been seen when it was made.
