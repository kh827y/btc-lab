# STAT-03 seed declaration

Committed at milestone M1, before the first draw from a tuning or reporting block. Synthetic data
only. The same blocks are constants of `lab/stat03.py` (`BLOCKS`), and
`tests/test_lab_stat03.py` checks that they are disjoint and inside the ranges of
`docs/lab/assignments/P1/COMMON.md` section 6.

## 1. Streams

Random streams of this task are `numpy.random.default_rng([124, stream, seed])`.

| Stream | Number | Use |
|---|---|---|
| `randomise` | 0 | randomised paths of a single test or of a recursive family tier |
| `family` | 1 | sign patterns of a family test |
| `world_resp` | 10 | world `resp` of `lab.stat03_worlds`: symmetric returns, columns with a known response |
| `world_asym` | 11 | world `skew`: skewed shocks |
| `world_respa` | 12 | world `respa`: the response panel on asymmetric returns (added before its first draw) |
| `world_lev` | 13 | world `lev`: asymmetric volatility (added before its first draw) |
| `world_svjump` | 14 | world `svjump`: stochastic volatility with leverage and jumps (added before its first draw) |

A new stream takes a new number and is added here before it is drawn from.

Generators of other tasks (`lab.worlds`, `lab.stress_worlds`, `lab.stat02_worlds`,
`lab.markets`, `docs/lab/plan01/probes.py`) keep their own namespaces and take one integer
seed. They are given `124 000 000 000 + seed` (`lab.stat03.world_seed`). No earlier task used an
integer in that range: STAT-02 used 121 000 000–121 999 999, `lab.sizemap` values below
303 000, `lab.markets` 0–199 999 and protected seeds above 2^52. The oracle worlds of the
tournament (`lab.markets` block `oracle`, 100 000–199 999) estimate population truth, are never
scored, and are used as the tournament uses them.

## 2. Blocks of in-namespace seeds

| Block | First | Last | Use |
|---|---|---|---|
| `test` | 0 | 999 999 | unit tests (1–9 999), development and smoke runs (100 000–999 999) |
| `tune_scratch` | 1 000 000 | 1 999 999 | exploratory scripts in `experiments/`, 10 000 seeds per script |
| `tune_suite` | 2 000 000 | 3 999 999 | tuning suite, 20 000 seeds per section |
| `tune_tournament` | 4 000 000 | 4 999 999 | tuning tournament cells, 10 000 seeds per cell |
| not used | 5 000 000 | 49 999 999 | left for a later tuning round; nothing is drawn |
| `report_suite` | 50 000 000 | 51 999 999 | reporting suite, 20 000 seeds per section |
| `report_tournament` | 52 000 000 | 52 999 999 | reporting tournament cells, 10 000 seeds per cell |
| not used | 53 000 000 | 999 999 999 | nothing is drawn |

Rules:

1. Section `i` of a suite uses the seeds from `first + 20 000 * i`; tournament cell `i` from
   `first + 10 000 * i`. The section and cell order is fixed in `lab/stat03_run.py` and listed
   in `PROTOCOL.md` at the freeze.
2. A smoke run of the reporting suite is made on the `test` block (`--suite smoke`), never on a
   reporting seed. No reporting seed is evaluated before the commit that freezes code and
   protocol (M4).
3. A block of 20 000 seeds per section leaves room to reach 2 000 eligible simulations in a
   cell whose rule is not usable on every observed path. The number of simulations of each
   section is fixed in the protocol, not adapted to the results.
4. The exact ranges drawn are recorded in the handoff and marked spent.

## 3. Reproduction of STAT-02 tuning cells (M1)

Declared before it was run. `python -m lab.stat03_run --baseline` evaluates three sections of
the STAT-02 *tuning* suite with the frozen STAT-02 code and compares every cell with
`docs/lab/results/stat02/tuning_v1.json`:

| Section | STAT-02 seeds | Simulations | Cells |
|---|---|---|---|
| `map_market` | 121 020 000–121 020 599 | 600 | 80 |
| `power` | 121 030 000–121 030 999 | 1 000 | 96 |
| `flip_lab` | 121 060 000–121 060 399 | 400 | 21 |

These seeds are spent STAT-02 tuning seeds. The reproduction is bit-for-bit, decides nothing and
draws no seed of namespace 124.

## 4. Namespaces not used

130 (coordinator acceptance), 108–120 (reserved by PLAN-01), and every namespace of another
task. This task does not ask for or guess a seed of namespace 130.
