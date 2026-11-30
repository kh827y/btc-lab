# STAT-05 seed declaration

Committed at milestone M1, before any seed of the tuning or of the reporting block was drawn.
Synthetic data only.

## Streams

Own random draws use `numpy.random.default_rng([129, stream, seed])` (`lab.stat05.signs`):

| Stream | Name | Use |
|---|---|---|
| 0 | `single` | Sign patterns of single tests in the runner; `seed` is the seed of the simulated world |
| 1 | `family` | Sign patterns of family tests; `seed` is the seed of the simulated world or the seed the caller passes |
| 2 | `engine` | Sign patterns of `lab.stat05_engine.single_test`; `seed` is derived from the computation id and the data hash, so it is outside every block below by construction (48-bit hash) and decides nothing in this task |
| 3 | `worlds` | Reserved for worlds of this task, should one be added |
| 4 | `experiment` | Sign patterns of scripts under `experiments/` |

## Worlds of other namespaces

The null and effect worlds this task must use belong to earlier tasks and keep their own streams
(`lab.worlds` namespace 1, `lab.stress_worlds` 101, `lab.markets` 103, `lab.stat02_worlds` 121).
Their generators take one integer seed. For seed `s` of namespace 129 the integer handed to such a
generator is

    129 000 000 000 + s        (lab.stat05.world_seed)

Reason: several P1 tasks number their seeds 0 – 10^9 inside their own namespace. Handing those
integers to a shared generator unchanged would give two tasks the same worlds. The offset keeps
the worlds of this task apart from every integer used before (the largest earlier integers are
the 121 xxx xxx of STAT-02, the 104 – 106 xxx xxx of wave 1 and whatever the other P1 tasks pass)
and below the protected seeds of `lab.markets` (above 2^52). Tournament oracle worlds
(`lab.markets` block `oracle`, 100 000 – 199 999) estimate population truth, are shared by every
pipeline and are never scored.

## Blocks of namespace 129

| Range | Block | Use |
|---|---|---|
| 0 – 9 999 | test/development | Exploratory development runs before M1 (`experiments/dev/`). **Spent**: 0 – 799 were used |
| 100 000 – 199 999 | test/development | Smoke runs of the runner (`--suite smoke`): section `i` starts at 100 000 + 1 000 `i` |
| 900 000 – 900 999 | test/development | Unit tests (`tests/test_lab_stat05.py`) |
| 1 000 000 – 1 999 999 | tuning | Suite `tune`: section `i` of the plan starts at 1 000 000 + 10 000 `i` |
| 2 000 000 – 2 499 999 | tuning | Suite `tune`, tournament cells: cell `k` starts at 2 000 000 + 2 500 `k` |
| 3 000 000 – 3 999 999 | tuning | Scripts under `experiments/`: script `k` starts at 3 000 000 + 10 000 `k` |
| 50 000 000 – 50 999 999 | reporting | Suite `report`: section `i` starts at 50 000 000 + 10 000 `i` |
| 51 000 000 – 51 499 999 | reporting | Suite `report`, tournament cells: cell `k` starts at 51 000 000 + 2 500 `k` |

Everything else in 1 000 000 – 49 999 999 and above 50 000 000 is unused and stays unused by this
task. No smoke run, timing run or test touches the reporting block: `--suite smoke` runs the same
plan on the development block. Namespace 130 is the coordinator's and is not drawn from.

The ranges actually drawn, with the commit that drew them, are listed in
`docs/lab/handoffs/STAT-05.md` and marked spent there.
