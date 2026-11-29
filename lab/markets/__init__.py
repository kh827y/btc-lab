"""Market-like synthetic worlds for the BENCH-01 tournament (PLAN-01 ICD-C). Synthetic only.

    make(kind, seed, n, **params) -> (Dataset, truth)

`truth` holds at least `kind`, `beta`, `effect` and `sources`, as `lab.worlds` does, plus what a
judge needs and a research pipeline must never see: which columns are null by construction,
which are entangled with returns, and under `hidden` the planted conditional mean, the latent
regime and the volatility path. A tournament hands the Dataset to the pipeline and keeps truth.

Nothing here is fitted to market data. Every parameter and stylized-fact target is an assumption
recorded in `params_v1.json` (docs/lab/BENCHMARK_V2.md, section 3). A world shows how a research
method behaves when the truth is known; it is not evidence about the Bitcoin market.
"""
import numpy as np

from ..access import Dataset

VERSION = 1
NAMESPACE = 103                 # PLAN-01 section 6.1: random streams of BENCH-01
# Random stream of each component. Frozen: a new component takes the next free number, so adding
# one never changes existing worlds. Generators seed with [NAMESPACE, stream, seed].
_STREAM = {k: i for i, k in enumerate((
    "trap_price", "trap_slow", "market.regime", "market.vol", "market.shock", "market.jump",
    "market.flow", "market.lev", "market.val", "market.slow", "market.macro", "market.event",
    "market.late", "market.brk", "decoy.returns", "decoy.features", "bootstrap"))}
# Public seed blocks. Parameters were chosen on `tune` only; every committed table uses `dev`;
# `oracle` worlds estimate population truth and are never scored. Protected seeds need the
# owner's key (lab.markets.governance) and lie above 2**52.
SEED_BLOCKS = {"tune": (0, 1000), "dev": (1000, 100000), "oracle": (100000, 200000)}


def rng(stream, seed):
    return np.random.default_rng([NAMESPACE, _STREAM[stream], int(seed)])


def seeds(suite, count, key=None, cell=""):
    """Seeds of a suite. `cell` separates the protected seeds of different tournament cells."""
    if suite in SEED_BLOCKS:
        lo, hi = SEED_BLOCKS[suite]
        if count > hi - lo:
            raise ValueError(f"the {suite} block holds {hi - lo} seeds")
        return list(range(lo, lo + count))
    if suite == "protected":
        from .governance import protected_seeds
        return protected_seeds(key, cell, count)
    raise ValueError(f"unknown suite {suite}")


def dataset(name, cols, source, lags=None):
    """A synthetic Dataset; `lags` gives availability lags for columns that are published late."""
    lags = lags or {}
    cols = {k: np.ascontiguousarray(v, dtype=np.float64) for k, v in cols.items()}
    meta = {k: {"availability_lag": int(lags.get(k, 0)), "pit": "synthetic",
                "role": "price" if k == "close" else "feature"} for k in cols}
    n = len(next(iter(cols.values())))
    return Dataset(name, np.arange(n, dtype=np.int64), cols,
                   {"columns": meta, "frequency": "1D", "source": f"lab.markets/{VERSION}/{source}"})


def head(ds, rows):
    """The first `rows` bars: what an exploration worker is given."""
    return Dataset(ds.id, ds.t[:rows], {k: v[:rows] for k, v in ds.columns.items()}, ds.meta)


def kinds():
    from . import process, traps
    return {"trap_price": traps.trap_price, "trap_slow": traps.trap_slow, "market": process.market}


def make(kind, seed, n=3200, **params):
    """ICD-C. Deterministic in (VERSION, kind, seed, n, params)."""
    table = kinds()
    if kind not in table:
        raise ValueError(f"unknown market kind {kind}")
    return table[kind](int(seed), int(n), **params)
