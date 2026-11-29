# DATA-01 handoff — point-in-time store and snapshot builder

- Branch: `dev/data-01`
- Base (B1): `a818d4bf8a99e5ffc3c3da8649e2413171f32c94`, verified as `HEAD`, `main` and `origin/main` of the workspace before branching.
- Dependencies on other assignments: none.
- Environment of every result below: Linux, Python 3.12.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0, pandas 3.1.1 (`requirements-lab.txt`). `lab/pit/` itself needs numpy only.
- Synthetic data only. No download, no real file, no collector change, no outcome statistic.

## Status

| Milestone | State |
|---|---|
| M1 schema and as-of join with property tests | Done |
| M2 builder, zones, permissions | Not started |
| M3 measurement report and adapter specification | Not started |

## Completed

### M1
- `lab/pit/store.py`: bitemporal store on plain files (append-only canonical JSON lines). Enforced on append and again on every read: `known_at >= obs_time`; one record per `(obs_time, known_at)`; a revision is a new record; finite float or null values; grade rules tied to the capture's retrieval time; exact keys; canonical bytes; no CR.
- `lab/pit/asof.py`: value-blind as-of selection (`latest_known`, `asof_index`).
- `lab/pit/fixtures.py`: random adversarial series (stream `[105, 1, seed]`) and the latest-value negative control.
- `tests/test_lab_pit_store.py` (19 tests), `tests/test_lab_pit_asof.py` (12 tests).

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

## Assumptions

See `docs/lab/PIT_DATA_MODEL.md` (written at M3).

## Deviations and notes

- The first draft of the control test asserted guessed thresholds (`> n/2`, `> n/4`, `> n/10`) before any count had been seen; the constant-lag control produced 49 of 600, below the guessed 60. The thresholds were not acceptance criteria and were replaced by what the logic needs: at least one counterexample on random cases, plus a hand-written planted case with exact expected panels. No property of the as-of join was relaxed.

## Remaining

M2, M3, the data model document, the selfcheck.

## Next step

Implement `lab/pit/build.py` (panel spec, zone plan with per-domain manifests, permission check before any record is read, emission through `lab.access.materialize`) and its tests, then commit M2.
