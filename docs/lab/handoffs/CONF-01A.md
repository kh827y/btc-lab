# CONF-01A handoff — power, confirmation economics and evidence limits

Preparatory deliverable for CONF-01 (theory and simulation half, mainly M1). Synthetic data
only, random namespace 123. Policy v6 stays active; nothing here authorises real-outcome
research, activates a policy, queries a reserve or decides a zone allocation.

- Branch: `dev/conf-01a`
- Base: `ae7d4a48b77e48ad3d60336eb93e073562b41d65` (`integration/lab-foundation`, I1)
- Status: **in progress — milestone 1 (code, tests and seed declaration) committed; no
  experiment has been run on tuning or reporting seeds yet.**

## Milestones

| # | Content | State |
|---|---|---|
| 1 | Analytical module, synthetic worlds, experiment runner, tests, seed and tuning-rule declaration | done (this commit) |
| 2 | Tuning suite on tuning seeds; sequential settings frozen in `lab/conf01a_choice.py` | not started |
| 3 | Reporting suite on reporting seeds; `report.json` | not started |
| 4 | Analytical tables, written report, references, final handoff | not started |

## Files (all inside the assigned ownership)

| File | Content |
|---|---|
| `lab/conf01a.py` | Formulas and numerical integrals: power, effective sample size, multiplicity, discovery and replication economics, reserve allocation, alpha spending, mixture e-values, economic translation, triage |
| `lab/conf01a_worlds.py` | Synthetic worlds, streams `[123, stream, seed]`, declared seed blocks |
| `lab/conf01a_sim.py` | Experiments `size_power`, `comparators`, `search`, `sequential`, `risk`; suites `smoke`, `tune`, `check`, `report`; the declaration writer |
| `lab/conf01a_choice.py` | Sequential settings frozen after tuning (`None` until milestone 2) |
| `tests/test_lab_conf01a.py`, `tests/test_lab_conf01a_sim.py` | 63 tests on identities, published constants and test seeds |
| `docs/lab/results/conf01a/declaration.json` | Seed blocks, offsets, grids, simulation counts and the tuning rule, written before any experiment |

## Seeds (declared before experiments)

| Block | Seeds | Use |
|---|---|---|
| test | 0–999 | development and permanent tests; never reported |
| tune | 10 000–19 999 | tuning suite and the dry run `check` |
| report | 50 000–99 999 | reporting suite only |

Only test seeds were used while the code was written.

## Exact resumption instructions

    pip install -r requirements-lab.txt
    python -m unittest tests.test_lab_conf01a tests.test_lab_conf01a_sim
    python -m lab.conf01a_sim --suite tune --out docs/lab/results/conf01a/tuning.json

Then copy `selected[family]["design"]` of `tuning.json` into `SEQ_CHOICE` of
`lab/conf01a_choice.py` (a dict family -> tuple), commit, and only then run

    python -m lab.conf01a_sim --suite report --out docs/lab/results/conf01a/report.json

Do not change `lab/conf01a.py`, `lab/conf01a_worlds.py` or `lab/conf01a_sim.py` between the
tuning and the reporting run: the result files carry their hash and a test compares it.
