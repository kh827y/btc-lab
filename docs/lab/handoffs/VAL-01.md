# VAL-01 handoff — blind adversarial review of the inference layer

Status: **in progress** (checkpoint: code for M1–M3 written, reporting run not yet committed).
Nothing here is complete until this line says so.

- Branch `dev/val-01`, base B1 `a818d4bf8a99e5ffc3c3da8649e2413171f32c94`.
- Synthetic data only. No file under `lab/` is edited. No other worker's branch was fetched or read.

## Completed

- Baseline verified at B1: `python -m unittest discover -s tests -p "test_lab_*.py"` → 50 tests OK;
  `python -m lab demo` → 434 ledger records, null world promotes nothing (best adjusted p 0.778),
  planted world best adjusted p 0.0004, replay matches.
- `validation/val01/`: independent implementation, worlds, harness, agreement check, deterministic
  checks, tuning and reporting cells, runner, tabulation, 18 unit tests (all pass).
- Tuning scan on tuning seeds done (two rounds); reporting cells fixed from it.
- A first full reporting run finished most cells and confirmed probes A, B, C, D and E. It was made
  before the last code change (flag-aware promotion statistic, end-to-end cells), so its file is
  not committed.

## Remaining

- Final `--all` run with the committed code, `result.json`, `failure_worlds.json`, `tuning.json`.
- `docs/lab/reviews/VAL-01.md`.

## Next step

Run `python validation/val01/run.py --all --out validation/val01/result.json` (about 70 minutes on
two cores; an interrupted run resumes from `result.json.partial`), then
`python validation/val01/digest.py validation/val01/result.json --failures validation/val01/failure_worlds.json`
and `python validation/val01/run.py --tuning --out validation/val01/tuning.json`, then write the
report from `result.json` only.
