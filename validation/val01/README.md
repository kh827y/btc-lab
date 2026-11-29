# VAL-01 — blind adversarial review of the inference layer

Synthetic data only. Nothing under `lab/` is edited. Report: `docs/lab/reviews/VAL-01.md`.
Handoff: `docs/lab/handoffs/VAL-01.md`.

| File | Role |
|---|---|
| `indep.py` | Independent re-implementation of the per-bar series, the batch-means t-test and the sign-flip maximum. Imports nothing from `lab`. |
| `worlds.py` | Synthetic worlds, interface ICD-C: `make(kind, seed, n, **params) -> (Dataset, truth)`. Random namespace 102. |
| `harness.py` | Rules, families, and class `Lab`: the only place that calls `lab.engine` and `lab.evaluate` (the system under test). |
| `agree.py` | 13 fixed inputs on which lab and independent statistics are compared (tolerance 1e-9). |
| `checks.py` | Deterministic checks through the real `Engine`: missing price bar, post-hoc family, purge gap. |
| `cells.py` | Every simulated cell: tuning cells (tuning seeds) and reporting cells (reporting seeds). |
| `run.py` | Runner. |
| `digest.py`, `notes.json` | Tabulation of a result file into failure records and tables. Computes no rate. |
| `test_val01.py` | Unit tests of this package. |
| `result.json` | Reporting run: every number quoted in the report. |
| `failure_worlds.json` | Failure-world records: generator, parameters, seeds, measured rates, mechanism, plausibility. |
| `tuning.json` | Parameter scan on tuning seeds. Decides nothing and is quoted nowhere as an error rate. |

## Commands (from the repository root, lab dependencies installed)

```
python -m pip install -r requirements-lab.txt
python -m unittest discover -s validation/val01 -p "test_*.py"
python validation/val01/run.py --all --out validation/val01/result.json        # about 70 minutes on 2 cores
python validation/val01/digest.py validation/val01/result.json --failures validation/val01/failure_worlds.json
python validation/val01/run.py --tuning --out validation/val01/tuning.json    # about 12 minutes
python validation/val01/run.py --list                                         # cell ids
python validation/val01/run.py --cells M.step14 --out /tmp/one.json           # one failure, 4 000 worlds, 1 minute
python validation/val01/digest.py validation/val01/result.json --cells A. --verdicts FAIL
```

An interrupted `--all` run keeps finished cells in `<out>.partial` and reuses them when restarted
with unchanged code.

## Seeds

`numpy.random.default_rng([102, stream of the world kind, seed, component])`.
Tuning seeds start at 0, reporting seeds at 1 000 000, fixed inputs at 9 000 000. A parameter was
chosen on tuning seeds; its rate is reported on reporting seeds.

## Reading a result

A statistic is `FAIL` when the lower end of its 95% Wilson interval is above 1.5 × nominal,
`clear` when the upper end is below, `inconclusive` otherwise. A failure is reported only with at
least 2 000 simulations. `survives_bonferroni` repeats the test with an interval adjusted for
every statistic in the file.

## Rerunning against a corrected core

`harness.Lab` holds the four calls into the lab (`single`, `family`, `reserve`, `series`).
Point them at the corrected functions and rerun `--all`; worlds, seeds and cells do not change.
