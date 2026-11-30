"""STAT-03: inference method for the three rule classes of STAT-02. Synthetic study only.

Nothing here is used by `lab.engine`. The adapter an integration would call is
`lab.stat03_engine` (ICD-H); measurements are in docs/lab/results/stat03/. Measured rates are
properties of synthetic worlds, not guarantees on market data.

Random streams of this task are `numpy.random.default_rng([124, stream, seed])`. Seed blocks are
declared in docs/lab/results/stat03/SEEDS.md, which was committed before the first draw from a
tuning or reporting block.
"""
import numpy as np

NAMESPACE = 124
# First and last in-namespace seed of every block (docs/lab/results/stat03/SEEDS.md).
BLOCKS = {
    "test": (0, 999_999),                       # unit tests, development and smoke runs
    "tune_scratch": (1_000_000, 1_999_999),     # exploratory scripts, 10 000 seeds per script
    "tune_suite": (2_000_000, 3_999_999),       # tuning suite, 20 000 seeds per section
    "tune_tournament": (4_000_000, 4_999_999),  # tuning tournament cells, 10 000 seeds per cell
    "report_suite": (50_000_000, 51_999_999),   # reporting suite, 20 000 seeds per section
    "report_tournament": (52_000_000, 52_999_999),  # reporting tournament cells, 10 000 per cell
}
STREAMS = {"randomise": 0, "family": 1, "world_resp": 10, "world_asym": 11}
# Generators of other tasks keep their own namespaces and take one integer seed. They get
# WORLD_BASE + seed, an integer range no other namespace uses, so that a world of this task was
# never drawn by another task and the block of the in-namespace seed is still readable from it.
WORLD_BASE = NAMESPACE * 10 ** 9


def block_of(seed):
    """Name of the declared block an in-namespace seed belongs to, or None."""
    for name, (first, last) in BLOCKS.items():
        if first <= seed <= last:
            return name
    return None


def rng(stream, seed):
    """Generator of one stream of this task: [124, stream, seed]."""
    return np.random.default_rng([NAMESPACE, STREAMS[stream], int(seed)])


def world_seed(seed):
    """Integer seed handed to a generator of another task for in-namespace seed `seed`."""
    seed = int(seed)
    if not 0 <= seed < 10 ** 9:
        raise ValueError("in-namespace seeds are 0 .. 999 999 999")
    return WORLD_BASE + seed
