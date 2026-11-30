"""As-of selection on integer times. Value-blind by construction.

The functions here receive knowledge times, observation times and the decision calendar, and
return row indices. They never receive a value, so a panel built from their result can only
copy stored values: nothing is interpolated, averaged or filled, and no cell can depend on a
row whose knowledge time is later than its decision bar.
"""
import numpy as np


def _int64(x, what):
    a = np.asarray(x)
    if a.dtype != np.int64 or a.ndim != 1:
        raise ValueError(f"{what} must be an int64 vector")
    return a


def latest_known(known_at, obs_time, calendar):
    """For each decision time d: the row holding the latest vintage, among rows with
    known_at <= d, of the observation with the greatest obs_time among those rows; -1 when no
    row is knowable at d.

    Rows must be sorted by (known_at, obs_time) and unique in that pair. Bar d reads only the
    prefix of rows with known_at <= d, so rows that become knowable later cannot change it.
    """
    known_at, obs_time = _int64(known_at, "known_at"), _int64(obs_time, "obs_time")
    calendar = _int64(calendar, "calendar")
    if known_at.shape != obs_time.shape:
        raise ValueError("known_at and obs_time must be aligned")
    out = np.full(len(calendar), -1, dtype=np.int64)
    if not len(known_at) or not len(calendar):
        return out
    step_k, step_o = np.diff(known_at), np.diff(obs_time)
    if (step_k < 0).any() or ((step_k == 0) & (step_o <= 0)).any():
        raise ValueError("rows must be sorted by (known_at, obs_time) without duplicates")
    # A row becomes the current one when it describes the latest observation seen so far: a
    # newer observation, or a later vintage of the same one. Older observations never do.
    current = obs_time == np.maximum.accumulate(obs_time)
    state = np.maximum.accumulate(np.where(current, np.arange(len(obs_time), dtype=np.int64), -1))
    last = np.searchsorted(known_at, calendar, side="right") - 1
    seen = last >= 0
    out[seen] = state[last[seen]]
    return out


def asof_index(known_at, obs_time, calendar, max_age):
    """`latest_known`, with -1 also where that observation is older than `max_age` at the bar.

    A stale latest observation is not replaced by an earlier one and nothing is carried past
    `max_age`: gaps and late starts stay empty.
    """
    if isinstance(max_age, bool) or not isinstance(max_age, int) or max_age < 0:
        raise ValueError("max_age must be a non-negative integer")
    calendar = _int64(calendar, "calendar")
    idx = latest_known(known_at, obs_time, calendar)
    hit = idx >= 0
    stale = np.zeros(len(idx), dtype=bool)
    stale[hit] = calendar[hit] - np.asarray(obs_time)[idx[hit]] > max_age
    idx[stale] = -1
    return idx
