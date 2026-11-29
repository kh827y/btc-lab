"""Synthetic fixtures for the point-in-time layer. Generated numbers only; no real data.

Random streams follow plan section 6.1: `[105, stream, seed]`. Stream 1 serves the unit tests
and was used while the code was written; stream 2 is reserved for the counts that
`python -m lab.pit.selfcheck` reports. Values are small integers scaled by powers of two, so a
fixture is the same on every platform down to the last bit.
"""
import numpy as np

from . import NAMESPACE

STREAM_TEST, STREAM_REPORT = 1, 2


def rng(stream, seed):
    return np.random.default_rng([NAMESPACE, int(stream), int(seed)])


def random_records(g, capture, n_obs=40, span=400, revise=0.5, null=0.1, definitions=("v1",),
                   grade="synthetic"):
    """Records of one adversarial random series on a coarse integer grid.

    Release lags are irregular, some observations arrive after newer ones, about half are
    revised up to three times and some are published as missing. The grid is coarse on
    purpose: knowledge times collide with each other and with decision bars.
    """
    out = []
    for o in np.sort(g.choice(span, size=min(n_obs, span), replace=False)):
        k = int(o) + int(g.integers(0, 60))
        if g.random() < 0.1:                                   # arrives late, out of order
            k += int(g.integers(60, 200))
        vintages = 1 + (int(g.integers(1, 4)) if g.random() < revise else 0)
        for _ in range(vintages):
            value = None if g.random() < null else float(g.integers(-50, 51)) / 4.0
            out.append({"obs_time": int(o), "known_at": k, "value": value, "grade": grade,
                        "definition": definitions[int(g.integers(0, len(definitions)))],
                        "capture": capture})
            k += int(g.integers(1, 80))
    return out


def naive_latest_index(known_at, obs_time, calendar, max_age, lag=0):
    """NEGATIVE CONTROL. Never use it to build a panel.

    The usual latest-value panel: each bar takes the newest vintage present in the file of the
    latest observation with obs_time + lag <= bar. It ignores when a vintage became knowable,
    so a release lag longer than `lag`, or any later revision, puts information into a bar
    that did not exist at that bar. Rows are sorted by (known_at, obs_time), as in the store.
    """
    out = np.full(len(calendar), -1, dtype=np.int64)
    if not len(obs_time):
        return out
    n = len(obs_time)
    obs, first_reversed = np.unique(obs_time[::-1], return_index=True)
    final = n - 1 - first_reversed                              # newest vintage of each observation
    p = np.searchsorted(obs + lag, calendar, side="right") - 1
    hit = p >= 0
    hit[hit] = calendar[hit] - obs[p[hit]] <= max_age
    out[hit] = final[p[hit]]
    return out
