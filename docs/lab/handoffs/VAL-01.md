# VAL-01 handoff — blind adversarial review of the inference layer

Status: **in progress** (checkpoint before M1). Nothing here is complete until this line says so.

- Branch `dev/val-01`, base B1 `a818d4bf8a99e5ffc3c3da8649e2413171f32c94`.
- Synthetic data only. No file under `lab/` is edited. No other worker's branch was fetched or read.

## Completed

- Baseline verified at B1: `python -m unittest discover -s tests -p "test_lab_*.py"` → 50 tests OK;
  `python -m lab demo` → 434 ledger records, null world promotes nothing (best adjusted p 0.778),
  planted world best adjusted p 0.0004, replay matches.
- `validation/val01/indep.py`: independent per-bar series, batch-means t-test and sign-flip
  maximum (no import from `lab`).
- `validation/val01/worlds.py`: generators with the ICD-C interface, random namespace 102.
- `validation/val01/agree.py`: 13 fixed inputs, all agree with the lab to better than 1e-12.
- `validation/val01/test_val01.py`: 15 unit tests pass.

## Remaining

- Reporting cells for probes A–E (M1), the attack classes (M2, M3), the report and `result.json`.

## Next step

Finish the tuning scan on tuning seeds, fix the reporting cells, run
`python validation/val01/run.py --all --out validation/val01/result.json`.
