# Point-in-time data model (DATA-01)

Status: synthetic-only implementation of assignment DATA-01 of
[PLAN-01](MASTER_DEVELOPMENT_PLAN.md), decision FD-4. Nothing here reads a real archive,
downloads, or computes an outcome statistic. It authorises no real-data research; the active
policy stays v6. Code: `lab/pit/`. Tests: `tests/test_lab_pit*.py`. Check:
`python -m lab.pit.selfcheck`.

Labels used below: **[E]** enforced by code and tested; **[D]** declared by an adapter or the
owner and only recorded; **[P]** proposal, not implemented.

## 1. What is guaranteed, and by what

The aim of the assignment is that lookahead through data is impossible by construction rather
than tested for. What the construction delivers is narrower than that sentence, and the
boundary matters:

> A snapshot cannot contain, in any bit of its values, metadata or hash, anything that the
> store records as knowable later than the snapshot's last decision bar; and no cell can
> contain anything recorded as knowable later than its own bar. Whether the recorded knowledge
> times are true is outside the layer's reach (section 10).

| # | Guarantee | Mechanism | Test |
|---|---|---|---|
| G1 | A cell at bar `d` is chosen only among records with `known_at <= d`. | `asof.latest_known` reads a prefix of records sorted by knowledge time. | `test_lab_pit_asof.PropertyTest`, independent written-out reference |
| G2 | The choice does not depend on any value. | `asof` receives times only and returns row indices. | by signature; `test_every_cell_is_a_copy_of_a_stored_value` |
| G3 | Cells are copies of stored values or NaN: no interpolation, averaging, carrying past the declared validity, or substitution. | The builder indexes the stored value array with the indices of G1. | `GapTest`, selfcheck (e) |
| G4 | A snapshot is a function of what was knowable at its last bar, including metadata and hash. | The builder cuts the calendar to the view, then cuts the store at the last bar, before anything else is computed. | `TruncationTest`, `test_the_explore_snapshot_cannot_be_changed_by_anything_knowable_later` |
| G5 | A revision never overwrites. | Append-only files; one record per `(obs_time, known_at)`; no update or delete in the interface; a contradicting record is refused. | `AppendOnlyTest` |
| G6 | A value cannot be dated before the end of the period it describes. | `known_at >= obs_time`, checked on append and on every read. | `SchemaTest`, `StrictFileTest` |
| G7 | A source without a recorded permission for the use cannot enter a snapshot or a report. | `prepare()` settles permissions for all columns before a record is read; no bypass argument exists. | `PermissionTest`, selfcheck (c) |
| G8 | The level 0 report contains no function of values and nothing knowable after `as_of`. | `measure` works on `Store.timeline`, which has no values, on a store cut at `as_of`. | `NoOutcomeTest`, selfcheck (f) |
| G9 | No wall clock, local time, locale, directory order or hash seed enters a result. | Integer clock; canonical JSON; sorted traversal; explicit little-endian hashing in `lab.access`. | `PortabilityTest` |

## 2. Bitemporal store

Plain files, one canonical JSON object per line, written only by appending
(`lab/pit/store.py`).

```
<store>/store.json                 {"store": "btc-lab/pit-store/1", "clock": "utc_seconds"}
<store>/captures.jsonl             receipts of raw captures
<store>/series.jsonl               series entries, then later definition versions
<store>/records/s-<series>.jsonl   records of one series
```

Files are read strictly: canonical JSON (sorted keys, no spaces, shortest float form), `\n`
line ends, exact key sets, no carriage return, complete last line. Every record is validated
again on every read, so a file produced by other means cannot bypass a rule. Times are
integers on the one clock named in `store.json`; by convention UTC seconds.

### 2.1 Record

| Field | Meaning | Rule |
|---|---|---|
| `obs_time` | What the value describes: the instant, or the **end** of the period (a daily bar is stamped with its close). | integer [E] |
| `known_at` | Earliest time at which this value is claimed to have been knowable. | integer, `>= obs_time` [E]; its truth is [D] |
| `value` | The value as published. | finite float, or `null` for "published as missing / withdrawn" [E] |
| `grade` | How `known_at` is supported: `verified`, `assumed`, `unknown`, or `synthetic`. | section 2.3 [E] |
| `definition` | Definition version of the series under which the value was produced. | must exist in the series entry [E] |
| `capture` | Id of the raw-capture receipt that delivered the value. | must exist and belong to the series' source [E] |

A revision is a new record with the same `obs_time` and a later `known_at`. A record that
states what a stored record states is skipped, whichever capture delivers it again; a record
with the same `(obs_time, known_at)` and a different value, grade or definition is refused. A
changed value found in a later download can therefore only enter as a new vintage with a later
knowledge time, which is the honest reading of it.

### 2.2 Series entry and capture receipt

A series entry is immutable once written; only definition versions can be added.

| Field | Meaning |
|---|---|
| `id` | lowercase identifier (also the file name; safe on case-insensitive file systems) |
| `source` | id of the source in the permission registry |
| `domain` | data domain used by the zone plan (section 4.3) |
| `unit` | unit of the value; USD and USDT, flow and stock are different series |
| `cadence` | nominal spacing of observations, or `null` for irregular series; used only by the report |
| `max_age` | validity: how long after `obs_time` a value may still stand for "the current value". Required, never unbounded (section 3) |
| `revisions` | `none` (the source never revises), `tracked` (revisions are present as records), `untracked` (the source revises and only one vintage is held) |
| `release_timestamps` | the source itself states when each value was released |
| `synthetic` | generated data |
| `knowledge_rule` | text: how `known_at` is derived, with its margin |
| `definitions` | `{version: {"note", "venues"}}`; a change of method, base or venue composition is a new version |

A capture receipt is `{"sha256", "source", "retrieved_at", "url"}`, the receipt the collectors
already write next to raw bytes (plan section 4.1, raw layer). Its id is the hash of the receipt,
so identical bytes fetched twice are two captures.

### 2.3 Evidence grades

The plan defines `verified` (primary release timestamp or own capture), `assumed` (rule with a
stated margin) and `unknown`. The store enforces the part of this that can be checked, using
the retrieval time `R` of the record's capture:

| Claim | Accepted when |
|---|---|
| any grade with `known_at >= R` | always: the value was held from `R` on |
| `verified` with `known_at < R` | the series has `release_timestamps` and its revisions are not `untracked` |
| `assumed` with `known_at < R` | revisions are not `untracked` |
| `unknown` with `known_at < R` | always |
| `synthetic` | exactly the records of series marked `synthetic` |

The tightening relative to the plan: a time before the capture is a claim about the past, and
for a source that revises without keeping vintages a single late download holds revised values.
Dating those values by a release rule would be the latest-value panel in disguise, so such
records can only be `unknown`. A series declared `revisions: "none"` refuses a second vintage
of an observation, so the declaration that makes `assumed` admissible cannot be silently wrong.

A column of a snapshot carries the weakest grade among the records that actually supply a
cell (`unknown` if none does). `lab.engine` already blocks promotion for anything but
`verified` and `synthetic`; that behaviour is unchanged.

## 3. As-of materialisation

For a series restricted to the definition versions a column accepts, and a decision time `d`:

1. `E(d)` = records with `known_at <= d`.
2. `o*` = the greatest `obs_time` in `E(d)`: the latest observation known at `d`.
3. The supplying record is the vintage of `o*` with the greatest `known_at` in `E(d)`.
4. The cell is that record's value if `d - o* <= max_age` and the value is not null; otherwise
   NaN.

Consequences, all tested on the hand-written store:

- A value enters exactly at `known_at` (`known_at == d` is knowable at `d`).
- A revision of an older observation never replaces the latest observation; an older
  observation that arrives late is ignored.
- A withdrawn value is missing; it is not replaced by an earlier observation.
- A stale latest observation is not replaced by an earlier one. Late starts, outages and holes
  stay NaN.
- Across frequencies the same rule applies: a monthly value stands on each daily bar from its
  release until `max_age` after the month it describes; an hourly series contributes the last
  hour known at each daily bar.

**"No filling" needs a definition of a gap.** As-of materialisation carries a value forward
from its release to the next one, which is legitimate, and must not carry it across a hole,
which is filling. The two cannot be told apart without a declared validity, so `max_age` is
mandatory per series and has no unbounded form. A column may shorten it, never extend it.

**Price columns.** A column with role `price` must have `max_age` shorter than the smallest
bar spacing, otherwise the build is refused. A price carried from an earlier bar would make the
return between two rows span an interval that ends before the later row's features were
formed, which is an overlap of label and information that the engine cannot see.

**Definitions.** A column lists the definition versions it accepts; none is implied. Records
of other versions do not exist for that column. When a source reissues its history on a new
basis, the reissued values are known only from the reissue on, so the new version starts
there and the old one ends there; the history before does not become knowable in retrospect.

**`min_grade`.** Optional per column (`assumed` or `verified`). A cell whose supplying record
is weaker becomes NaN; an older, stronger record is never substituted. This is the hook for
"prospective evaluation uses captured values only".

## 4. Snapshot builder

`lab/pit/build.py`. `build(store, registry, spec, plan, view)` returns
`(lab.access.Dataset, zone manifest)`; `write(..., root)` passes them to the unchanged
`lab.access.materialize`.

### 4.1 Panel spec

```json
{"dataset": "panel-id",
 "calendar": {"start": 1577923200, "step": 86400, "n": 240},
 "columns": [{"name": "close", "series": "px.close.1d", "role": "price",
              "definitions": ["v1"], "max_age": null, "min_grade": null}]}
```

`calendar` may also be `{"times": [...]}`. Unknown or missing fields are refused.

### 4.2 Order of operations

1. Permissions and catalogue for every column (`prepare`). A refusal happens before any record
   is read and before anything is written.
2. The calendar is cut to the rows the view may hold (`t < explore_end` or `t < reserve_end`).
3. The store is cut at the last of those bars.
4. Columns are selected (section 3) and copied; metadata is derived from the cut store only.

Because of step 3 the exploration snapshot is bit-identical whatever the store holds for later
times, and its rows are the first rows of the evaluation snapshot.

### 4.3 Zones per data domain

`zone_plan(dataset_id, {domain: (explore_end, reserve_end)}, generation, note)` creates one
ordinary `lab.access.zone_manifest` per domain (its `note` is `domain:<name>`) and the
manifest of the dataset, `effective`, whose boundaries are the earliest of each kind. A row is
exploration data only if it is exploration data in every domain of the dataset. The plan must
name exactly the domains of the dataset's columns. The dataset manifest's `note` carries the
plan id, so the zone id the engine records in each trial binds the trial to the whole plan,
and the plan itself is stored in the snapshot metadata.

### 4.4 What is emitted

ICD-A unchanged: `Dataset(id, t, columns, meta)` with `t` the decision times,
`meta["columns"][name] = {"availability_lag": 0, "pit": grade, "role": role}` exactly as
existing datasets have it. The lag is 0 because the knowledge time is already applied.
Provenance lives in one additional block, `meta["pit"]`, which the content hash covers:

```
meta["pit"] = {"build": "btc-lab/pit-build/1", "clock": ..., "spec": <panel spec>,
               "zones": <zone plan with domain manifests>,
               "columns": {name: {"series", "source", "domain", "unit", "licence", "revisions",
                                  "definitions", "max_age", "min_grade",
                                  "records", "records_sha256"}}}
```

`records_sha256` is the digest of the eligible records of the column (canonical order,
independent of file order). A world from `lab.worlds` sent through store and builder gives the
same columns bit for bit, and the unchanged engine computes the same statistics on it
(`EngineRoundTripTest`).

## 5. Source permission registry

`lab/pit/registry.py`; format `btc-lab/pit-sources/1`.

```json
{"id": "source-id", "title": "...", "licence": "public | internal_only | unverified | hold",
 "licence_note": "where the terms were read", "uses": ["explore", "measure"], "synthetic": false}
```

Uses: `measure` (level 0 report), `explore` and `evaluate` (the two snapshot views),
`model_context` (not consumed here; the hook for MEM-01 and GEN-01 is
`Registry.require(source, "model_context")`). Fail closed: an unknown source, an unknown use or
a use not listed is refused with `lab.access.AccessError`. The licence flag bounds what `uses`
may grant: `hold` nothing, `unverified` measurement only. A source and its series must agree on
being synthetic, so the grade `synthetic` cannot be given to real data by one mislabel alone.

No registry of real sources is shipped. Which sources may be used is owner decision O-8; the
fixtures model a source on hold and a source with unchecked terms.

## 6. Level 0 measurement

`measure(store, registry, spec, as_of)` in `lab/pit/measure.py`; format `btc-lab/pit-level0/1`.
Per column of a panel spec, as it could be measured at `as_of`:

- identity: series, source, domain, unit, role, licence flag, revision policy, knowledge rule;
- coverage on the decision calendar: bars with a value, and bars without one by reason
  (`not_yet_known`, `stale`, `known_missing`, `below_min_grade`); first and last bar with a
  value; runs of empty bars;
- observations: records, distinct observations, expected observations from the cadence;
- definition breaks: bars at which the supplying definition changes; per definition its note,
  venue composition, records and bars supplied;
- revision frequency: observations revised, later vintages, later vintages that changed,
  delay after the first vintage;
- release lag (`known_at - obs_time` of first vintages, with the count of zero lags) and the
  age of the supplying observation at use;
- bars per evidence grade.

`as_of` is required; the report has no clock of its own. The report is deliberately blind to
values (G8). That is stronger than "no outcome statistic" and has a cost stated in section 9.

## 7. Adapter specification

For routine task R-07. Interface: `lab/pit/adapter.py`; worked example:
`lab.pit.fixtures.ExampleReleaseAdapter`.

An adapter is an object with `source` (one registry id), `series` (the entries it may write)
and `records(raw, receipt)`, which returns a list of
`{"series", "obs_time", "known_at", "value", "grade", "definition"}`. Records enter a store
only through `ingest(store, adapter, raw, retrieved_at, url)`, which hashes the bytes, builds
the receipt, runs the adapter twice and refuses differing output, validates every record of
every series before writing any, and is repeatable.

Rules for an adapter author:

1. `records` is a pure function of the bytes and the receipt. No network, file, clock, random
   number or environment. Plain Python `int`, `float`, `str`, `None` only.
2. One adapter reads one source. It cannot name a capture; the receipt is attached by `ingest`.
3. `obs_time` is the end of the period described, on the store clock. An exchange candle is
   stamped with its close, not its open.
4. `known_at` states when the value was knowable and `grade` how that is supported
   (section 2.3). Take a release time only from the document itself. Otherwise state the rule
   and its margin in `knowledge_rule` and grade `assumed`. When nothing supports a time, use the
   capture's retrieval time. Do not date a value at its observation time unless that is true.
5. A value published as missing is a record with `null`. An observation that is absent has no
   record. Never zero, interpolate, forward-fill, or take the value from another venue.
6. A change of method, base, unit or venue composition is a new definition version with its
   venues listed. Never splice versions into one. USD and USDT, flow and stock, quotes and
   trades are different series.
7. Values are the published numbers. A derived quantity (an aggregate, a ratio, a conversion)
   is a different series with its own definition and knowledge rule.
8. When a later capture disagrees with stored history, emit the new value as a new vintage
   dated at that capture's retrieval time. The store refuses anything else.
9. Declare `revisions` truthfully. `untracked` limits history before the capture to `unknown`;
   that is the purpose of the flag.

Tests required before an adapter is used (synthetic bytes only in the repository): expected
records for a hand-written fixture; repeatability; a truncation test through the builder as in
`AdapterTest`; refusal of malformed input; and a level 0 report read by a person, with
attention to zero release lags, definition breaks and the share of `unknown` bars.

A failed ingestion may leave the receipt and the series entry registered; it writes no record.

## 8. Proposed extension of ICD-A and of the contract [P]

For CORE-02. Nothing below is implemented and `lab/access.py` is untouched.

1. **Standardise `meta["pit"]`** as emitted here, and let the broker refuse a non-synthetic
   dataset without it, so that real data can reach the engine only through the builder.
2. **Row-level grade.** One `int8` array per column in `data.npz` with the grade of the
   supplying record, so that a trial can report the share of its sample resting on `assumed`
   or `unknown` times instead of inheriting the weakest grade of the column.
3. **Age companion.** An optional column `<name>__age` (bars since the supplying observation),
   so that specs can condition on freshness of slow series.
4. **As-of transforms.** Row transforms (`diff`, `logret`, `zscore`) on a slow or revised
   as-of column mix vintages and count bars, not observations. Needed: "previous observation as
   known now" and "change since the previous release within one vintage", computed by the
   builder from the store, not by the engine from the panel.
5. **Outcome role.** Today one price column serves as feature source and as label and both use
   the value known at the bar. A separate role for labels, filled with the settled vintage and
   barred as a feature source, would let outcomes use corrected prices without leaking them.
6. **Zones version 2.** Carry the domain boundaries in the manifest itself and let the engine
   refuse a spec whose columns belong to a domain not open on the rows it uses (section 9, D5).
7. **Clock and calendar** recorded in `meta`, and a check of regular spacing where the engine
   counts horizons in rows.
8. **Contract.** Until CORE-02, specs may carry
   `extensions["DATA-01"] = {"build": "btc-lab/pit-build/1", "zone_plan": "<id>", "min_grade": ...}`
   as a statement of what the spec expects of its snapshot; the engine ignores it.

## 9. Departures from the plan and challenges to it

- **D1. The acceptance property was strengthened.** Criterion (a) compares values up to the
  cut. Here the snapshot built on the bars up to the cut is additionally the same object,
  metadata and hash included, whether or not later records exist, and the exploration view is
  built from a store already cut at its last bar. Equality of values alone would allow
  metadata to describe the future.
- **D2. Criterion (a) cannot detect a wrong knowledge time.** Truncation is defined by
  `known_at`. A store whose release times are too early is self-consistent and passes. The
  criterion shows that the layer adds no lookahead; it cannot show that the data have none.
- **D3. "No filling" was made operational** by a mandatory validity (`max_age`), and price
  columns are barred from any carry (section 3). The plan does not state either.
- **D4. Grades were tightened** for sources with untracked revisions (section 2.3). With the
  plan's wording alone, a single late download of a revised series could be graded `assumed`.
- **D5. Per-domain manifests cannot protect outcomes for a late-starting domain.** With the
  earliest-boundary rule a dataset that mixes price (reserve from 2024) and a domain that
  exists only after 2024 has no exploration rows for that domain. Opening those rows means
  placing the price domain's boundary later in a plan for that dataset, which physically
  exposes those returns to every spec run on it, including price-only specs. Whether that is
  acceptable is FD-7 / O-3 for the owner after CONF-01; the mechanism records the choice and
  cannot make it safe. A spec-level domain check in the engine (section 8, item 6) would
  narrow it.
- **D6. The level 0 report is blind to values.** This makes criterion (f) structural, and it
  excludes value diagnostics that are not forward-looking (ranges, outliers, unit sanity,
  revision size). A second report for those would need its own review; it is not built.
- **D7. A constant lag cannot be repaired by a longer lag.** With the most favourable constant
  lag, chosen with hindsight as the longest first-release delay, the latest-value panel still
  fails criterion (a) on revised data (section 11). This is the evidence for FD-4.
- **D8. The column grade is the weakest grade in use,** not a property of the source. It
  can differ between the exploration and evaluation views of one dataset.

## 10. Unvalidated assumptions, unsupported methods, incomplete cells

Unvalidated assumptions:

- **Knowledge times are claims.** The store checks `known_at >= obs_time` and the grade rules
  of section 2.3, nothing more. An adapter that stamps a daily candle with a knowledge time at
  its open, or a release with the wrong time zone, produces a leak that every check here
  passes. The level 0 report shows release lags so that a person can catch it.
- **Receipts are trusted.** `retrieved_at` comes from the collector's clock.
- **Decision at the bar.** A value with `known_at == d` is used at bar `d` with lag 0. Whether
  a decision can really be taken at that instant is a property of the calendar chosen, and of
  the engine's execution lag, not of this layer.
- **Labels use the first print.** A price corrected later does not change the bar it belonged
  to, for features and labels alike (section 8, item 5).
- **Regular calendars.** The engine counts horizons in rows. The builder accepts irregular
  calendars and does not police the engine's assumption.
- **Trusted side.** The store holds reserve and prospective records. It must stay where
  exploration workers cannot read it; only written exploration snapshots may be mounted for
  them. Physical isolation is still convention (EVIDENCE_PROTECTION.md, C1).
- **Knowledge of people and models** about history is untouched by any of this.

Unsupported:

- aggregation of faster series onto slower calendars (hourly flow to a daily sum);
- vintage-consistent changes and growth rates (section 8, item 4);
- splicing definition versions; parallel bases of one series at one time (two series needed);
- values announced in advance of the period they describe (`known_at < obs_time` is refused;
  record the announcement as the observation);
- several datasets per spec; non-numeric values; value-based measurement;
- concurrent writers, and recovery of a torn last line (the store refuses to read it);
- stores too large for memory: records of a series are parsed in full (fine for daily and
  hourly history, not measured for minute history).

Incomplete or not run:

- **Criterion (d) was run on two systems only.** The selfcheck numbers are from Linux,
  x86-64, little-endian. The anchors are fixed hashes in the tests; one owner-approved manual
  dispatch of the unchanged workflow `lab_tests.yml` at commit `ec864e5` (run 46290560140)
  passed on `ubuntu-latest` and `windows-latest`, including the three hash anchors and the
  equality of the committed selfcheck result. macOS and big-endian machines are not covered
  by any existing job and were not run.
- No real adapter exists (R-07), so no statement is made about any real source.
- No registry of real sources, no zone plan for real data (O-3, O-8).
- Performance is measured only at fixture size (a 240-day store with about 6,500 records
  builds both views in about 0.06 s).

## 11. Acceptance results

Produced by `python -m lab.pit.selfcheck`; committed as `lab/pit/selfcheck_result.json`, which
records the hash of the `lab/pit/*.py` source that produced it (a test fails when the file is
not what the current code produces). Random stream `[105, 2, seed]`, which was used
for nothing else; development and unit tests use stream 1. No parameter of the layer was
chosen on either stream: the checks are properties, not tuned quantities. Intervals are 95%
Wilson intervals. Environment: Linux x86-64, Python 3.12.3, numpy 2.5.5.

| Criterion | Measured | Result |
|---|---|---|
| (a) truncation | 500 independent trials (one fresh adversarial random store and one random cut each), 45,235 cells compared: 0 violations, rate interval [0, 0.76%]; 0 hash mismatches in 1,000 comparisons of snapshots built from the full and the cut store (both views) | pass |
| (b) latest-value control, random stores | same 500 trials: differs from the as-of panel in 498 (99.6%, [98.6%, 99.9%]); fails (a) in 367 (73.4%, [69.4%, 77.1%]); with the most favourable constant lag fails (a) in 124 (24.8%, [21.2%, 28.8%]) | control fails |
| (b) fixture with planted revisions and rebasing | 12 fixtures, every bar tried as the cut (2,160 cuts): as-of 0 violations; control differs in 12 of 12 and fails in 12 of 12 fixtures ([75.8%, 100%]); 1,779 of 2,160 cuts violated (cuts within a fixture are not independent) | pass |
| (c) restricted source | 6 of 6 attempts refused (source on hold, source with unchecked terms, unknown source; both views); nothing written; a permitted snapshot is written | pass |
| (d) hashes | the three recorded snapshot hashes are reproduced; the unit tests also reproduce them under other hash seeds, time zones, directories and file write orders | pass on Linux and on Windows (CI run 46290560140); macOS not run |
| (e) gaps and late starts | 12 fixtures, 8,640 cells: 0 disagreements with the written-out rule; 2,254 late-start bars, none filled; 2,866 empty cells; 0 cells that are not copies of stored values | pass |
| (f) measurement | 12 fixtures: replacing every value changed 0 reports; removing everything knowable after `as_of` changed 0 reports; 0 times after `as_of`; no outcome-like field | pass |

A second run on a stream that nothing had used before, four times larger
(`--stream 3 --trials 2000 --markets 24`, committed as `lab/pit/selfcheck_stream3.json`),
agrees: (a) 0 violations in 2,000 trials and 165,895 cells, interval [0, 0.19%], 0 hash
mismatches in 4,000 comparisons; the control differs in 1,996 (99.8%, [99.5%, 99.9%]), fails (a) in 1,431 (71.6%,
[69.5%, 73.5%]) and with the most favourable constant lag in 454 (22.7%, [20.9%, 24.6%]);
revised fixture: as-of 0 violations in 4,320 cuts, control fails in 24 of 24 fixtures
([86.2%, 100%]); (c) 6 of 6 refused; (e) 0 disagreements in 17,280 cells; (f) 0 changed
reports on 24 fixtures.

The fixtures are synthetic and were written by the author of the code; a pass shows that the
implementation matches its definition on them, not that any market series is free of
lookahead.

Reproduce:

```
pip install -r requirements-lab.txt
python -m unittest discover -s tests -p 'test_lab_pit*.py'
python -m lab.pit.selfcheck --out <new-file.json>      # compare with lab/pit/selfcheck_result.json
python -m lab.pit.selfcheck --stream <n> --trials <n>  # the same checks on seeds of the reviewer's choice
```
