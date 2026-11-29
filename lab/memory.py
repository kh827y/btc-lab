"""Research memory: a derived, rebuildable index over the ledger (MEM-01).

The ledger stays the only source of truth. This module answers questions about it: which
rules are the same bet whatever their text (behavioural fingerprints), what has been looked at
and how often (exposure), what was excluded as opposed to merely not detected (null records),
and what a generator may be shown without anything from a protected zone (context packs).
"""
import numpy as np

from . import engine as G
from .access import AccessError

FINGERPRINT = "held-exposure/1"
MIN_COMMON_ROWS = 250


# -- behavioural fingerprints -----------------------------------------------------------------
def fingerprint(n, panel, cache=None):
    """Exposure path of a rule on a reference panel, or None if it has no behaviour there.

    path[s] is the summed centred position of the tranches held over bar s, the weight the
    return of bar s receives in the rule's per-bar statistic. The evaluation window of the
    spec is ignored: the same rule on other dates is the same rule. Built from the frozen
    result keys of `engine.compute`, so it does not move with the inference functions.
    """
    m = {**n, "data": {**n["data"], "start": None, "end": None}}
    try:
        s = G.compute(m, panel, cache=cache)
    except (KeyError, ValueError, AccessError):       # column or plugin not available here
        return None
    v, p = s["valid"], s["p"]
    if int(v.sum()) < 2 or float(p[v].std()) == 0.0:
        return None
    x = np.where(v, p - p[v].mean(), 0.0)
    lag, h = m["target"]["execution_lag"], m["target"]["horizon"]
    cs, idx = np.concatenate([[0.0], np.cumsum(x)]), np.arange(len(x))
    rows = np.flatnonzero(v)
    return {"path": cs[np.clip(idx - lag, 0, None)] - cs[np.clip(idx - lag - h, 0, None)],
            "lo": int(rows[0]), "hi": int(min(len(x), rows[-1] + lag + h + 1))}


def similarity(a, b):
    """|correlation| of two exposure paths over the rows where both rules are active.

    With unpredictable returns this is the correlation of the two per-bar test statistics, so
    it measures how much a second look repeats the first. The sign is dropped: a rule and its
    mirror image are one bet. Warm-up rows of either rule are outside the common span, so a
    longer warm-up alone does not make a rule look different. None: too little common span.
    """
    lo, hi = max(a["lo"], b["lo"]), min(a["hi"], b["hi"])
    if hi - lo < MIN_COMMON_ROWS:
        return None
    x, y = a["path"][lo:hi], b["path"][lo:hi]
    x, y = x - x.mean(), y - y.mean()
    den = float(np.sqrt((x @ x) * (y @ y)))
    return abs(float(x @ y)) / den if den > 0 else None
