"""Snapshot builder: as-of panels on a decision calendar, emitted as `lab.access.Dataset`.

This is the trusted step that turns the store into what a worker may hold. Lookahead through
data is excluded by the order of operations, not by a check afterwards:

1. permissions are settled for every source before one of its records is read;
2. the calendar is cut to the rows the view may contain;
3. the store is cut to what was knowable at the last of those bars;
4. cells are chosen by `asof_index`, which never sees a value, and copied.

Nothing computed after step 3, values, metadata or hash, can depend on a record that became
knowable later. Columns carry availability lag 0 because the knowledge time is already applied.
"""
import json

import numpy as np

from . import BUILD, ZONE_PLAN
from ..access import VIEWS, AccessError, Dataset, materialize, zone_manifest
from ..canonical import canonical, digest
from ..spec import ID, NAME
from .asof import asof_index
from .registry import Registry
from .store import GRADES, KEY, T_LIMIT, Store

ROLES = ("price", "feature")
MIN_GRADES = ("assumed", "verified")
MAX_BARS = 10_000_000
SPEC_KEYS = {"dataset", "calendar", "columns"}
COLUMN_KEYS = {"name", "series", "role", "definitions", "max_age", "min_grade"}


def _int(x, what, low=None):
    if isinstance(x, bool) or not isinstance(x, int) or abs(x) >= T_LIMIT or (low is not None and x < low):
        raise ValueError(f"{what} must be an integer" + ("" if low is None else f" >= {low}"))
    return x


def zone_plan(dataset_id, domains, generation=1, note=""):
    """Zone manifests per data domain, and the manifest they imply for the dataset.

    `domains` maps a domain name to (explore_end, reserve_end or None). Each domain gets an
    ordinary `lab.access.zone_manifest`. A row is exploration data only if it is exploration
    data in every domain of the dataset, and likewise for the reserve, so the dataset's own
    manifest (`effective`) takes the earliest boundary of each kind.
    """
    if not isinstance(dataset_id, str) or not ID.match(dataset_id):
        raise ValueError("invalid dataset id")
    if not isinstance(domains, dict) or not domains or not isinstance(note, str):
        raise ValueError("a zone plan needs at least one domain and a text note")
    _int(generation, "generation", 1)
    per = {}
    for name in sorted(domains):
        if not isinstance(name, str) or not NAME.match(name):
            raise ValueError("invalid domain name")
        try:
            explore_end, reserve_end = domains[name]
        except (TypeError, ValueError):
            raise ValueError(f"domain {name}: (explore_end, reserve_end) required") from None
        _int(explore_end, "explore_end")
        if reserve_end is not None:
            _int(reserve_end, "reserve_end")
        per[name] = zone_manifest(dataset_id, explore_end, reserve_end, generation, f"domain:{name}")
    body = {"plan": ZONE_PLAN, "dataset": dataset_id, "generation": generation, "note": note, "domains": per}
    plan_id = digest(body)
    ends = [m["reserve_end"] for m in per.values() if m["reserve_end"] is not None]
    effective = zone_manifest(dataset_id, min(m["explore_end"] for m in per.values()),
                              min(ends) if ends else None, generation, f"pit-zones:{plan_id}")
    return {**body, "effective": effective, "id": plan_id}


def check_plan(plan):
    """A plan that was stored or passed around must still be the one its id names."""
    try:
        domains = {k: (m["explore_end"], m["reserve_end"]) for k, m in plan["domains"].items()}
        again = zone_plan(plan["dataset"], domains, plan["generation"], plan["note"])
    except (KeyError, TypeError, AttributeError):
        raise ValueError("malformed zone plan") from None
    if again != plan:
        raise ValueError("zone plan does not match its id")
    return again


def calendar_times(calendar):
    """Decision times of a calendar: {"start", "step", "n"} or {"times": [...]}."""
    if isinstance(calendar, dict) and set(calendar) == {"start", "step", "n"}:
        start, step = _int(calendar["start"], "calendar start"), _int(calendar["step"], "calendar step", 1)
        n = _int(calendar["n"], "calendar n", 1)
        if n > MAX_BARS or abs(start) + step * n >= T_LIMIT:
            raise ValueError("calendar is too long")
        return start + step * np.arange(n, dtype=np.int64)
    if isinstance(calendar, dict) and set(calendar) == {"times"} and isinstance(calendar["times"], list):
        times = [_int(t, "calendar time") for t in calendar["times"]]
        if not times or len(times) > MAX_BARS or any(b <= a for a, b in zip(times, times[1:])):
            raise ValueError("calendar times must be strictly increasing")
        return np.array(times, dtype=np.int64)
    raise ValueError('calendar must be {"start", "step", "n"} or {"times": [...]}')


def check_spec(spec):
    """Validated copy of a panel spec. Unknown or missing fields are refused."""
    if not isinstance(spec, dict) or set(spec) != SPEC_KEYS:
        raise ValueError(f"panel spec must have exactly the keys {sorted(SPEC_KEYS)}")
    if not isinstance(spec["dataset"], str) or not ID.match(spec["dataset"]):
        raise ValueError("invalid dataset id")
    calendar_times(spec["calendar"])
    columns = spec["columns"]
    if not isinstance(columns, list) or not columns:
        raise ValueError("panel spec needs at least one column")
    names = set()
    for c in columns:
        if not isinstance(c, dict) or set(c) != COLUMN_KEYS:
            raise ValueError(f"column must have exactly the keys {sorted(COLUMN_KEYS)}")
        if not isinstance(c["name"], str) or not NAME.match(c["name"]) or c["name"] in names:
            raise ValueError("column name is invalid or repeated")
        names.add(c["name"])
        if not isinstance(c["series"], str) or not KEY.match(c["series"]) or c["role"] not in ROLES:
            raise ValueError(f"column {c['name']}: invalid series or role")
        d = c["definitions"]
        if not isinstance(d, list) or not d or d != sorted(set(d)) or not all(isinstance(x, str) for x in d):
            raise ValueError(f"column {c['name']}: definitions must be a sorted list of the versions "
                             "the column accepts; none is implied")
        if c["max_age"] is not None:
            _int(c["max_age"], f"column {c['name']} max_age", 0)
        if c["min_grade"] is not None and c["min_grade"] not in MIN_GRADES:
            raise ValueError(f"column {c['name']}: min_grade must be null or one of {MIN_GRADES}")
    return json.loads(canonical(spec))


def prepare(store, registry, spec, plan, use):
    """Everything that is settled before a record is read: (spec, plan, entries, sources)."""
    if not isinstance(store, Store) or not isinstance(registry, Registry):
        raise AccessError("a point-in-time store and a source registry are required")
    spec = check_spec(spec)
    entries, sources = {}, {}
    for c in spec["columns"]:
        entry = store.series(c["series"])
        source = registry.require(entry["source"], use)
        if source["synthetic"] != entry["synthetic"]:
            raise AccessError(f"series {c['series']} and source {entry['source']} disagree on being synthetic")
        unknown = [d for d in c["definitions"] if d not in entry["definitions"]]
        if unknown:
            raise ValueError(f"column {c['name']}: unknown definitions {unknown}")
        if c["max_age"] is not None and c["max_age"] > entry["max_age"]:
            raise ValueError(f"column {c['name']}: max_age may shorten the validity of the series, not extend it")
        entries[c["name"]], sources[c["name"]] = entry, source
    if plan is not None:
        plan = check_plan(plan)
        if plan["dataset"] != spec["dataset"]:
            raise ValueError("zone plan belongs to another dataset")
        if set(plan["domains"]) != {e["domain"] for e in entries.values()}:
            raise ValueError("the zone plan must name exactly the data domains of the dataset")
    return spec, plan, entries, sources


def max_age_of(column, entry):
    return entry["max_age"] if column["max_age"] is None else column["max_age"]


def select(rows, times, column, entry):
    """Supplying row of each bar, or -1, for rows already limited to the column's definitions."""
    idx = asof_index(rows.known_at, rows.obs_time, times, max_age_of(column, entry))
    if column["min_grade"] is not None and not entry["synthetic"]:
        hit = idx >= 0
        weak = np.zeros(len(idx), dtype=bool)
        weak[hit] = rows.grade[idx[hit]] < GRADES.index(column["min_grade"])
        idx[weak] = -1
    return idx


def build(store, registry, spec, plan, view):
    """The as-of panel of one view: (Dataset, zone manifest of the dataset)."""
    if view not in VIEWS:
        raise ValueError("unknown view")
    if plan is None:
        raise ValueError("a snapshot needs a zone plan")
    spec, plan, entries, sources = prepare(store, registry, spec, plan, view)
    zones = plan["effective"]
    end = zones["explore_end"] if view == "explore" else zones["reserve_end"]
    calendar = calendar_times(spec["calendar"])
    spacing = int(np.diff(calendar).min()) if len(calendar) > 1 else None
    times = calendar if end is None else calendar[calendar < end]
    if not len(times):
        raise ValueError(f"the {view} view of this calendar is empty")
    visible = store.truncated(int(times[-1]))
    columns, public, info = {}, {}, {}
    for c in spec["columns"]:
        entry, age = entries[c["name"]], max_age_of(c, entries[c["name"]])
        if c["role"] == "price" and spacing is not None and age >= spacing:
            # A price carried over from an earlier bar would make consecutive labels overlap
            # what features of the later bar already contain.
            raise ValueError(f"column {c['name']}: a price column needs max_age below the bar spacing")
        rows = visible.rows(c["series"]).only(c["definitions"])
        idx = select(rows, times, c, entry)
        col = np.full(len(times), np.nan, dtype=np.float64)
        col[idx >= 0] = rows.value[idx[idx >= 0]]
        used = idx[~np.isnan(col)]
        grade = "synthetic" if entry["synthetic"] else GRADES[int(rows.grade[used].min())] if len(used) else "unknown"
        columns[c["name"]] = col
        public[c["name"]] = {"availability_lag": 0, "pit": grade, "role": c["role"]}
        info[c["name"]] = {
            "series": entry["id"], "source": entry["source"], "domain": entry["domain"],
            "unit": entry["unit"], "licence": sources[c["name"]]["licence"], "revisions": entry["revisions"],
            "definitions": {d: entry["definitions"][d] for d in c["definitions"]}, "max_age": age,
            "min_grade": c["min_grade"], "records": len(rows), "records_sha256": rows.digest()}
    meta = {"columns": public,
            "pit": {"build": BUILD, "clock": store.clock, "spec": spec, "zones": plan, "columns": info}}
    return Dataset(spec["dataset"], times, columns, meta), zones


def write(store, registry, spec, plan, view, root):
    """Build one view and write it with `lab.access.materialize`; returns the snapshot manifest."""
    ds, zones = build(store, registry, spec, plan, view)
    return materialize(ds, zones, view, root)
