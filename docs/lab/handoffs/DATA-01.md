# DATA-01 handoff — point-in-time store and snapshot builder

- Branch: `dev/data-01`
- Base (B1): `a818d4bf8a99e5ffc3c3da8649e2413171f32c94`, verified as `HEAD`, `main` and `origin/main` of the workspace before branching. `main` was not modified.
- Dependencies on other assignments: none.
- Checkpoints: M1 `d21b111`, M2 `f864ecf`, M3 `b441506`; the commit after it only adds the count of hash comparisons to the selfcheck output and brings this file up to date (final SHA: see `git log` and the final report).
- Environment of every result below: Linux x86-64, Python 3.12.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0, pandas 3.1.1 (`pip install -r requirements-lab.txt`). `lab/pit/` itself imports numpy and the standard library only.
- Synthetic data only. No download, no real file, no collector change, no new service or background process, no outcome statistic, no paid or model call, no change to policy, protocols, journals or monitoring.
- Files touched, all inside the DATA-01 ownership of plan section 6.2: `lab/pit/`, `tests/test_lab_pit*.py`, `docs/lab/PIT_DATA_MODEL.md`, this file. `lab/access.py` is unchanged; ICD-A is emitted as it is.

## Status

| Milestone | State |
|---|---|
| M1 schema and as-of join with property tests | Done |
| M2 builder, zones, permissions | Done |
| M3 measurement report and adapter specification | Done |
| Acceptance (d) on a second operating system | Done for Windows (CI run 46290560140 at `ec864e5`); macOS not run |

## Completed

| Objective of the assignment | Where |
|---|---|
| (1) Bitemporal schema on plain files | `lab/pit/store.py`; `PIT_DATA_MODEL.md` section 2 |
| (2) As-of materialisation onto a decision calendar, no filling | `lab/pit/asof.py`, `lab/pit/build.py`; section 3 |
| (3) Snapshot builder emitting `lab.access.Dataset` with zone manifests, including one per data domain | `lab/pit/build.py` (`build`, `write`, `zone_plan`); section 4 |
| (4) Source permission registry enforced at build time | `lab/pit/registry.py`, `build.prepare`; section 5 |
| (5) Level 0 measurement report without outcomes | `lab/pit/measure.py`; section 6 |
| (6) Adapter interface and specification | `lab/pit/adapter.py`, `fixtures.ExampleReleaseAdapter`; section 7 |
| Proposed ICD-A extension, in writing | section 8 |
| Synthetic fixtures with planted revisions and release calendars | `lab/pit/fixtures.py` (streams `[105, 1, seed]` and `[105, 2, seed]`) |
| Verification command | `lab/pit/selfcheck.py`; results `lab/pit/selfcheck_result.json` (stream 2) and `lab/pit/selfcheck_stream3.json` (stream 3) |

## Commands and results

Baseline at B1, before any change:

```
python -m unittest discover -s tests -p 'test_lab_*.py'     # Ran 50 tests, OK
python -c "from lab import policy as P; print(P.compute_fingerprint())"
    # 113ad4f591ea46b1283f19cd9ce01da8d98d3568dcee47e30f9daf3d484464d0
python -m lab demo --out <new dir>
    # null world: 29 naive p<0.05, nothing promoted; planted world: 2 promoted, both R1;
    # 434 ledger records; replay_matches true (as in plan section 2.1)
```

At the M3 commit:

```
python -m unittest discover -s tests                         # Ran 529 tests, OK, none skipped (443 at B1 + 86 new)
python -m unittest discover -s tests -p 'test_lab_*.py'      # Ran 136 tests, OK (50 at B1 + 86 new)
python -m unittest discover -s tests -p 'test_lab_pit*.py'   # Ran 86 tests, OK: store 21, asof 11, build 33, measure 16, selfcheck 5
python -m lab.pit.selfcheck                                  # exit 0; six checks PASS; 5.5 s
python -c "from lab import policy as P; print(P.compute_fingerprint())"     # unchanged: 113ad4f5...464d0
python -m lab demo --out <new dir>                           # same output as at B1
```

The demo prints four run-specific fields (`ledger.head`, `output_dir`, two `anchor_hash`) that differ between any two runs, also between two runs of B1 itself; every other line is identical to B1.

`python -m lab.pit.selfcheck` is deterministic: two runs, and a run with `PYTHONHASHSEED=7 TZ=Asia/Tokyo`, give byte-identical output, equal to the committed `lab/pit/selfcheck_result.json`. `tests/test_lab_pit_selfcheck.py` fails when that file is not what the current code produces.

### Scientific acceptance (reporting stream `[105, 2, seed]`; 95% Wilson intervals)

| Criterion | Measured | Result |
|---|---|---|
| (a) | 500 independent trials (fresh random store, one random cut), 45,235 cells: 0 violations, interval [0, 0.76%]; 0 hash mismatches in 1,000 comparisons of snapshots from the full and the cut store | pass |
| (b) | Latest-value control on the same trials: differs from as-of in 498/500 [98.6%, 99.9%]; fails (a) in 367/500 [69.4%, 77.1%]; with the most favourable constant lag still fails in 124/500 [21.2%, 28.8%]. Fixture with planted revisions and rebasing, every bar as the cut: as-of 0 violations in 2,160 cuts; control differs and fails in 12/12 fixtures [75.8%, 100%] | pass |
| (c) | 6/6 attempts refused (source on hold, unchecked terms, unknown source; both views), before any record is read; nothing written | pass |
| (d) | Three recorded snapshot hashes reproduced; unchanged under other hash seeds, time zones, directories and file write orders | pass on Linux and Windows; macOS not run |
| (e) | 8,640 cells on 12 fixtures: 0 disagreements with the written-out rule; 2,254 late-start bars, none filled; 0 cells that are not copies of stored values | pass |
| (f) | 12 fixtures: replacing every value changes 0 reports; removing everything knowable after `as_of` changes 0 reports; the module never receives a value | pass |

No acceptance criterion was relaxed. Criterion (a) was strengthened (hash identity including metadata).

Confirmation on a stream nothing had used before, four times larger, run once after the code was final:

```
python -m lab.pit.selfcheck --stream 3 --trials 2000 --markets 24 --out lab/pit/selfcheck_stream3.json     # exit 0; 19 s
```

(a) 0 violations in 2,000 trials, 165,895 cells, interval [0, 0.19%], 0 hash mismatches in 4,000 comparisons. (b) control differs 1,996/2,000 [99.5%, 99.9%], fails 1,431/2,000 [69.5%, 73.5%], constant lag fails 454/2,000 [20.9%, 24.6%]; revised fixture: as-of 0 violations in 4,320 cuts, control fails in 24/24 fixtures [86.2%, 100%]. (c) 6/6 refused. (e) 0 disagreements in 17,280 cells. (f) 0 changed reports on 24 fixtures. The rates agree with stream 2 within Monte Carlo error.

Development-seed counts seen while writing the tests (stream 1, seeds 1000–1599; not the reported rates): as-of 0/600; latest-value control differs 595/600, fails 253/600; constant-lag control fails 49/600.

Do the tests bite? Faults patched in at run time (not committed), 18 builder tests each:

| Planted fault | Tests failing |
|---|---|
| none | 0 |
| bars see what becomes knowable one time unit later | 4, including the truncation property and the hand-derived panel |
| latest-value panel instead of the as-of join | 10 |
| values carried forward without limit | 8 |
| builder does not cut the store at the last bar | 5 |

Snapshot hash anchors (`lab.pit.selfcheck.ANCHORS`, produced on Linux):

- literal store, explore view: `18ce912757bcb0a1e868690825fdd2c6b1ecc5b89a3af5ff9538ec3291955740`
- literal store, evaluate view: `fd9a7aa828c51a7b1bb955fbc99f83d26337fed28a61c4ebe54128b56aa244ee`
- market store seed 0, 240 days, evaluate view: `db56d906b299126dfdade82f3433e35efa7a5d4dc1a8bc8e6f494c5e3670539f` (this one also depends on numpy's integer random stream)

## Assumptions

Listed in full in `docs/lab/PIT_DATA_MODEL.md` section 10. The ones a reader must not miss:

1. Knowledge times are claims of the adapter. The layer adds no lookahead; it cannot detect a wrong `known_at`, and neither can acceptance criterion (a).
2. `max_age` (validity) is a declared parameter per series. No value was chosen for any real series.
3. Labels use the price known at the bar (first print).
4. The store sits on the trusted side; physical isolation from exploration workers is still convention.
5. Python parses and prints floats identically on every platform (correct rounding). This is what the cross-platform claim rests on, together with explicit little-endian hashing in `lab.access`.

## Unresolved

- **(d) is verified on Linux and Windows, not on macOS.** With the owner's approval the unchanged workflow `.github/workflows/lab_tests.yml` was dispatched once on `dev/data-01` at `ec864e5` (`gh workflow run lab_tests.yml --ref dev/data-01`, run 46290560140). Both jobs succeeded: `ubuntu-latest` 529 tests, `windows-latest` 136 lab tests, no skipped lab test. On Windows the three hash anchors, the hash-seed and time-zone test and "the committed result is what this code produces" all passed, so the seeded counts are the same there too. The commit after `ec864e5` changes only this file and the data model document. No existing job covers macOS or a big-endian machine.
- Per-domain zone manifests record the owner's choice for domains that exist only after 2024; they cannot make that choice safe (D5 in the document; FD-7, O-3).
- No real adapter, no registry of real sources, no zone plan for real data: R-07, O-8, O-3.
- Unsupported, by design or for lack of need so far: aggregation across frequencies, vintage-consistent changes, splicing of definitions, values announced in advance, several datasets per spec, value diagnostics in the level 0 report, minute-scale stores (not measured).

## Deviations from the plan

- Acceptance (a) strengthened to identity of the snapshot hash, metadata included; the exploration view is built from a store already cut at its last bar.
- Mandatory `max_age` per series as the operational meaning of "no filling"; price columns may not carry a value across bars.
- Evidence grades tightened: history of a source with untracked revisions can only be `unknown` before its capture time; a series declared never revised refuses a second vintage.
- The level 0 report is blind to values, which is stronger than "no outcomes" and excludes value diagnostics.
- The result JSON lives in `lab/pit/selfcheck_result.json`, because DATA-01 owns no `docs/lab/results/` directory.
- A record repeated by a later capture is skipped rather than refused (first capture kept as provenance). Introduced at M3 when the adapter test showed that overlapping captures could otherwise never be ingested.
- Test-writing notes: two assertions were first written with guessed numbers and corrected to derived ones (control thresholds replaced by existence checks plus an exact planted case; an empty run of 27 bars, not 28; ages 5/15/20 in the literal report). None concerned a property of the layer.

## Remaining

Nothing inside the assignment. Follow-on work belongs to other tasks: the ICD-A extension to CORE-02; adapters to R-07; zone and permission decisions to the owner.

## Next step

Open the branch for integration as a new-file branch (plan section 8.3, step 6) (the `lab_tests.yml` matrix will run again on the pull request). The coordinator can re-measure (a), (b), (e) and (f) on seeds of their own choice with `python -m lab.pit.selfcheck --stream <n> --trials <n> --markets <n>` (streams 1, 2 and 3 are used), and then write the first R-07 adapter (daily price) against `docs/lab/PIT_DATA_MODEL.md` section 7, starting with a level 0 report and no outcome.
