# VAL-01B: blind adversarial review and the G1 cross-check harness

Synthetic data only. This directory imports `lab` and `validation/val01` and edits neither.
Review: `docs/lab/reviews/VAL-01B.md`. Handoff: `docs/lab/handoffs/VAL-01B.md`.

| File | What it is |
|---|---|
| `PROTOCOL.md`, `PROTOCOL_ATTACKS.md` | Protocols of part A (cross-check) and part B (attacks), each committed before its reporting seeds |
| `seeds.json` | Seed blocks of namespace 126 |
| `adapters.py` | ICD-H adapters: B1 reference, I1 engine at BASE, `lab.stat02_engine`, any module by dotted name |
| `decide.py` | The decision rule; `python validation/val01b/decide.py <result file>` re-applies it to a file |
| `xcheck.py` | Cells, counting, resumable runner, records and the ICD-G writer |
| `attack_worlds.py`, `attacks.py` | Worlds (ICD-C) and cells of part B, checks of the admission lookup |
| `run.py` | Runner: `--list`, `--cross-check`, `--attacks`, `--system`, `--matrix`, `--out`, `--workers` (also `--lookup`, `--cells`, `--sims`, `--dev`, `--tune`) |
| `icdh_example.py` | A minimal ICD-H module with the call shapes of COMMON.md section 5, used by the tests |
| `summarize.py` | Prints `TABLES.md` from the result files and builds the review from `review_template.md` |
| `test_val01b.py` | `python -m unittest validation.val01b.test_val01b` |
| `crosscheck_b1.json`, `crosscheck.json` | Part A results: positive control alone, and all three systems |
| `tuning.json`, `tuning2.json` | Part B tuning scans on tuning seeds, reduced to counts; they decide nothing |
| `result.json` | Part B reporting run |
| `failure_worlds.json`, `measurements.json` | New failure worlds (VAL-01's format) and the null measurements of part B (ICD-G) |
| `TABLES.md`, `review_template.md` | Every table of the review, and the prose the tables are inserted into |

## One command for a later candidate (acceptance d)

    python validation/val01b/run.py --cross-check --system lab.stat03_engine \
        --matrix path/to/new_matrix.json --out crosscheck_stat03.json

The module needs `single_test(n, ds, series, matrix=None)` and
`family_evaluation(specs, series, ds, reps, seed, sides)` with the result keys of
`lab.stat02_engine` (ICD-H). Validated admission is applied by the harness: `eligible` of the module
and the cell of `lab.stat02.cell_key` marked `validated` in the matrix for the use; a module that
returns its own `admitted` flags, as `lab.stat02_engine` does, is taken at its word and every
disagreement with the harness lookup is counted. A matrix with other coordinates is supported by
`--lookup module:function`, a function
`(cells, class, horizon, bars, tau, use) -> (validated, cell name)`. The worlds and seeds are those
of the committed cross-check, so the new records are comparable one by one with `crosscheck.json`;
the chunks of systems already run are reused from `data/VAL-01B/work/` when present. The part B
cells run against a module in the same way: `run.py --attacks --system <module> --matrix <file>`; the
records and their statuses are complete for any system, while the summary blocks of that file
(coverage, Bonferroni, failure worlds) are computed for the system named `stat02`.

## Statuses

`breaks_admitted`, `refused`, `holds`, `inconclusive`, `not_applicable`: `PROTOCOL.md` section 4 and
`decide.py`. Every record carries three tiers of counts (`computed`, `eligible`, `admitted`); only
the `admitted` tier decides a status.

## Reproducing one record

Every record of `crosscheck.json`, `result.json` and `failure_worlds.json` has a `reproduce` field,
for example

    python validation/val01b/run.py --attacks --system stat02 --cells r.c4.sched.biweekly.rows5500.a2.5.reg1400

which reruns the cell on its reporting seeds and prints the records (nothing is written without
`--out`). Reporting seeds are refused while the protocol or the code has uncommitted changes;
`--dev` runs the same cell on development seeds.
