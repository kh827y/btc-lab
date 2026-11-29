# DATA-01 handoff — point-in-time store and snapshot builder

- Branch: `dev/data-01`
- Base (B1): `a818d4bf8a99e5ffc3c3da8649e2413171f32c94`, verified as `HEAD`, `main` and `origin/main` of the workspace before branching.
- Dependencies on other assignments: none.
- Environment of every result below: Linux, Python 3.12.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0, pandas 3.1.1 (`requirements-lab.txt`). `lab/pit/` itself needs numpy only.
- Synthetic data only. No download, no real file, no collector change, no outcome statistic.

## Status

| Milestone | State |
|---|---|
| M1 schema and as-of join with property tests | Done (`d21b111`) |
| M2 builder, zones, permissions | Done |
| M3 measurement report and adapter specification | Not started |

## Completed

### M1
- `lab/pit/store.py`: bitemporal store on plain files (append-only canonical JSON lines). Enforced on append and again on every read: `known_at >= obs_time`; one record per `(obs_time, known_at)`; a revision is a new record; finite float or null values; grade rules tied to the capture's retrieval time; exact keys; canonical bytes; no CR.
- `lab/pit/asof.py`: value-blind as-of selection (`latest_known`, `asof_index`).
- `lab/pit/fixtures.py`: random adversarial series (stream `[105, 1, seed]`) and the latest-value negative control.
- `tests/test_lab_pit_store.py`, `tests/test_lab_pit_asof.py`.

### M2
- `lab/pit/registry.py`: source permission registry (`measure`, `explore`, `evaluate`, `model_context`), fail closed; the licence flag bounds what `uses` may grant (`hold`: nothing, `unverified`: measurement only).
- `lab/pit/build.py`: panel spec, `zone_plan` (one ordinary `lab.access.zone_manifest` per data domain; the dataset's manifest takes the earliest boundary), `build` and `write`. Order of operations: permissions, then the calendar of the view, then the store cut at the last bar of the view, then the value-blind join. Emission through the unchanged `lab.access.materialize`.
- `lab/pit/store.py`: a series declared `revisions: "none"` now refuses a second vintage of an observation (added at M2; the declaration is what makes an `assumed` grade admissible, so it must not be silently wrong).
- `lab/pit/fixtures.py`: market-like store (outage, withdrawn value, correction, irregular release calendar, revisions, rebasing, late start, hole, sources on hold and with unchecked terms), adversarial random stores, hand-written literal store, synthetic registry.
- `tests/test_lab_pit_build.py` (32 tests): acceptance (a) to (e) through the builder, zones, permissions, strict specs, grades, portability anchors, and a round trip of a `lab.worlds` panel through store and builder into `engine.compute`.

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

M1:

```
python -m unittest tests.test_lab_pit_store tests.test_lab_pit_asof     # Ran 31 tests, OK (1.0 s)
```

Development-seed counts (stream 1, seeds 1000–1599, one random cut each; these are not the
reported rates, which come from the selfcheck on stream 2 at M3):

- as-of join: 0 of 600 cases change a bar at or before the cut when later knowledge is removed;
- latest-value control: differs from the as-of panel in 595 of 600, fails the same check in 253 of 600;
- latest-value control with the most favourable constant lag (longest first-release delay, chosen with hindsight): fails in 49 of 600.

M2:

```
python -m unittest tests.test_lab_pit_store tests.test_lab_pit_asof tests.test_lab_pit_build     # Ran 64 tests, OK (5.5 s)
python -m unittest discover -s tests -p 'test_lab_*.py'                                          # Ran 114 tests, OK
python -c "from lab import policy as P; print(P.compute_fingerprint())"                          # unchanged: 113ad4f5...464d0
```

Snapshot hash anchors recorded in `tests/test_lab_pit_build.py` (produced on Linux):

- literal store, explore view: `18ce912757bcb0a1e868690825fdd2c6b1ecc5b89a3af5ff9538ec3291955740`
- literal store, evaluate view: `fd9a7aa828c51a7b1bb955fbc99f83d26337fed28a61c4ebe54128b56aa244ee`
- market store seed 0, 240 days, evaluate view: `db56d906b299126dfdade82f3433e35efa7a5d4dc1a8bc8e6f494c5e3670539f` (also depends on numpy's integer stream)

Check that the tests can fail (not committed; leaks patched into `lab.pit.build.asof_index` / `Store.truncated` at run time, 18 builder tests run each time):

| Planted fault | Tests failing |
|---|---|
| none | 0 |
| bars see what becomes knowable one time unit later | 4, including the truncation property and the hand-derived panel |
| latest-value panel instead of the as-of join | 10 |
| values carried forward without limit | 8 |
| builder does not cut the store at the last bar | 5, including "the explore snapshot cannot be changed by anything knowable later" |

## Assumptions

See `docs/lab/PIT_DATA_MODEL.md` (written at M3).

## Deviations and notes

- The first draft of the control test asserted guessed thresholds (`> n/2`, `> n/4`, `> n/10`) before any count had been seen; the constant-lag control produced 49 of 600, below the guessed 60. The thresholds were not acceptance criteria and were replaced by what the logic needs: at least one counterexample on random cases, plus a hand-written planted case with exact expected panels. No property of the as-of join was relaxed.
- One builder test first expected an empty run of at least 28 bars for a four-week hole. The exact value is 27 (validity 10 days, next value 35 days younger and known 2.25 days after its week); the per-bar check in the same test was already exact and passed. The assertion now states 27 with the arithmetic.

## Remaining

M3 (level 0 measurement report, adapter interface and specification), the data model document, the selfcheck.

## Next step

Implement `lab/pit/measure.py` (value-blind level 0 report on a panel spec, bounded by an explicit `as_of`), `lab/pit/adapter.py` (adapter interface and ingestion), `lab/pit/selfcheck.py`, their tests and `docs/lab/PIT_DATA_MODEL.md`, then commit M3.
