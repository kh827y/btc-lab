"""Level 0 measurement of a panel before any spec may use it: coverage, gaps, definition
breaks, venue composition, revision frequency, release lags.

The report cannot contain an outcome or any other function of the data's values, because
this module never receives a value: it works on `Store.timeline`, which carries times, flags
and labels only. It is also bounded in time by an explicit `as_of`: records that became
knowable later and bars after it do not exist for the report.
"""
import numpy as np

from . import LEVEL0
from ..canonical import plain
from .asof import latest_known
from .build import calendar_times, max_age_of, prepare
from .store import GRADES, T_LIMIT

STATES = ("value", "not_yet_known", "stale", "known_missing", "below_min_grade")
MAX_LISTED = 20


def _spread(x):
    """Minimum, lower median and maximum of integers; None when there are none."""
    if not len(x):
        return None
    x = np.sort(np.asarray(x, dtype=np.int64))
    return {"min": int(x[0]), "median": int(x[(len(x) - 1) // 2]), "max": int(x[-1])}


def bar_states(line, times, column, entry):
    """State of every bar (index into STATES) and the record that supplies or explains it."""
    j = latest_known(line.known_at, line.obs_time, times)
    state = np.full(len(times), STATES.index("not_yet_known"), dtype=np.int64)
    known = j >= 0
    row = j[known]
    age = times[known] - line.obs_time[row]
    part = np.full(len(row), STATES.index("value"), dtype=np.int64)
    if column["min_grade"] is not None and not entry["synthetic"]:
        part[line.grade[row] < GRADES.index(column["min_grade"])] = STATES.index("below_min_grade")
    part[line.null[row]] = STATES.index("known_missing")
    part[age > max_age_of(column, entry)] = STATES.index("stale")
    state[known] = part
    return state, j


def _column(line, times, column, entry, source):
    state, j = bar_states(line, times, column, entry)
    has = state == STATES.index("value")
    rows = j[has]
    # Maximal runs of consecutive bars in one state other than "value".
    edges = np.flatnonzero(np.diff(state)) + 1
    starts, ends = np.concatenate([[0], edges]), np.concatenate([edges, [len(state)]])
    runs = [(int(a), int(b)) for a, b in zip(starts, ends) if len(state) and not has[a]]
    supplied = line.definition[rows]
    breaks = np.flatnonzero(np.diff(supplied)) + 1
    bars_of = times[has]
    first = ~line.later
    order = np.lexsort((line.known_at, line.obs_time))
    obs_sorted, known_sorted = line.obs_time[order], line.known_at[order]
    new_obs = np.concatenate([[True], obs_sorted[1:] != obs_sorted[:-1]]) if len(order) else np.zeros(0, bool)
    group = np.cumsum(new_obs) - 1
    per_obs = np.bincount(group) if len(order) else np.zeros(0, np.int64)
    first_known = known_sorted[new_obs][group] if len(order) else known_sorted
    cadence = entry["cadence"]
    return {
        "series": entry["id"], "source": entry["source"], "domain": entry["domain"], "unit": entry["unit"],
        "role": column["role"], "licence": source["licence"], "revisions": entry["revisions"],
        "release_timestamps": entry["release_timestamps"], "knowledge_rule": entry["knowledge_rule"],
        "cadence": cadence, "max_age": max_age_of(column, entry), "min_grade": column["min_grade"],
        "records": len(line.obs_time), "observations": int(new_obs.sum()),
        "obs_time": _spread(line.obs_time), "known_at": _spread(line.known_at),
        "expected_observations": (int(obs_sorted[-1] - obs_sorted[0]) // cadence + 1
                                  if cadence and len(order) else None),
        "bars": {name: int((state == i).sum()) for i, name in enumerate(STATES)},
        "coverage": float(has.sum()) / len(times) if len(times) else None,
        "first_bar_with_value": int(bars_of[0]) if len(bars_of) else None,
        "last_bar_with_value": int(bars_of[-1]) if len(bars_of) else None,
        "empty_runs": {"count": len(runs), "longest_bars": max((b - a for a, b in runs), default=0),
                       "listed": [{"from": int(times[a]), "to": int(times[b - 1]), "bars": b - a,
                                   "state": STATES[state[a]]} for a, b in runs[:MAX_LISTED]]},
        "definitions": {d: {**entry["definitions"][d],
                            "records": int((line.definition == line.definitions.index(d)).sum())
                            if d in line.definitions else 0,
                            "bars": int((supplied == line.definitions.index(d)).sum())
                            if d in line.definitions else 0} for d in column["definitions"]},
        "definition_breaks": {"count": len(breaks),
                              "listed": [{"bar": int(bars_of[i]), "from": line.definitions[supplied[i - 1]],
                                          "to": line.definitions[supplied[i]]} for i in breaks[:MAX_LISTED]]},
        "grades": {g: int((line.grade[rows] == i).sum()) for i, g in enumerate(GRADES)
                   if (line.grade[rows] == i).any()},
        "vintages": {"observations_revised": int((per_obs > 1).sum()), "later": int(line.later.sum()),
                     "later_changed": int(line.changed.sum()),
                     "most_per_observation": int(per_obs.max()) if len(per_obs) else 0,
                     "delay_after_first": _spread((known_sorted - first_known)[~new_obs])},
        "release_lag": {**(_spread((line.known_at - line.obs_time)[first]) or {}),
                        "zero": int(((line.known_at - line.obs_time)[first] == 0).sum())},
        "age_at_use": _spread(bars_of - line.obs_time[rows]),
    }


def measure(store, registry, spec, as_of):
    """Level 0 report of the panel `spec` as it could be measured at time `as_of`."""
    if isinstance(as_of, bool) or not isinstance(as_of, int) or abs(as_of) >= T_LIMIT:
        raise ValueError("as_of must be an integer time; the report takes no clock of its own")
    spec, _, entries, sources = prepare(store, registry, spec, None, "measure")
    calendar = calendar_times(spec["calendar"])
    times = calendar[calendar <= as_of]
    visible = store.truncated(as_of)
    columns = {c["name"]: _column(visible.timeline(c["series"], c["definitions"]), times, c,
                                  entries[c["name"]], sources[c["name"]]) for c in spec["columns"]}
    return plain({"report": LEVEL0, "dataset": spec["dataset"], "clock": store.clock, "as_of": as_of,
                  "bars": len(times), "first_bar": int(times[0]) if len(times) else None,
                  "last_bar": int(times[-1]) if len(times) else None, "columns": columns})
