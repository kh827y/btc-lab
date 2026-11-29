"""Synthetic fixtures for the point-in-time layer. Generated numbers only; no real data.

Random streams follow plan section 6.1: `[105, stream, seed]`. Stream 1 serves the unit tests
and was used while the code was written; stream 2 is reserved for the counts that
`python -m lab.pit.selfcheck` reports. Values are small integers scaled by powers of two, so a
fixture is the same on every platform down to the last bit.
"""
import numpy as np

from . import NAMESPACE
from ..canonical import sha256_hex
from .build import zone_plan
from .registry import Registry
from .store import Store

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


# --- stores -----------------------------------------------------------------------------------

DAY, HOUR = 86400, 3600
T0 = 1_577_836_800          # a label for bar zero (2020-01-01T00:00:00Z); nothing real is attached
ALL_USES = ["evaluate", "explore", "measure", "model_context"]
SOURCES_SYNTHETIC = [
    {"id": "syn-exchange", "title": "Synthetic exchange", "licence": "public",
     "licence_note": "generated data", "uses": ALL_USES, "synthetic": True},
    {"id": "syn-agency", "title": "Synthetic statistics agency", "licence": "public",
     "licence_note": "generated data", "uses": ALL_USES, "synthetic": True},
    {"id": "syn-vendor", "title": "Synthetic data vendor", "licence": "internal_only",
     "licence_note": "generated data; stands in for terms that forbid redistribution",
     "uses": ["evaluate", "explore", "measure"], "synthetic": True},
    {"id": "syn-held", "title": "Synthetic source on hold", "licence": "hold",
     "licence_note": "generated data; stands in for a source whose permissions are suspended",
     "uses": [], "synthetic": True},
    {"id": "syn-unchecked", "title": "Synthetic source with unchecked terms", "licence": "unverified",
     "licence_note": "generated data; stands in for a source whose terms were not read yet",
     "uses": ["measure"], "synthetic": True},
]


def registry(entries=SOURCES_SYNTHETIC):
    return Registry([dict(e) for e in entries])


def series_entry(sid, source, domain, unit, cadence, max_age, rule, definitions=None, **changes):
    return {"id": sid, "source": source, "domain": domain, "unit": unit, "cadence": cadence,
            "max_age": max_age, "revisions": "tracked", "release_timestamps": True, "synthetic": True,
            "knowledge_rule": rule,
            "definitions": definitions or {"v1": {"note": "generated series", "venues": []}}, **changes}


def _capture(store, source, label, retrieved_at):
    return store.add_capture({"sha256": sha256_hex(f"{source}/{label}".encode()), "source": source,
                              "retrieved_at": int(retrieved_at), "url": f"synthetic://{source}/{label}"})


def _record(obs, known, value, capture, definition="v1"):
    return {"obs_time": int(obs), "known_at": int(known), "value": None if value is None else float(value),
            "grade": "synthetic", "definition": definition, "capture": capture}


def market_store(folder, seed, days=240, stream=STREAM_TEST, hourly=True):
    """A small market-like store with the difficulties the layer exists for.

    px.close.1d         daily close known at the close; a three-day outage, one day published
                        as missing, one close corrected three days later
    flow.net.1h         hourly flow known five minutes after the hour; a thirty-hour outage
    macro.index.1m      monthly figure on an irregular release calendar (10 to 45 days after
                        the month), revised up to three times, then rebased: at one moment the
                        whole history is reissued under definition v2
    chain.metric.1w     weekly figure that starts late, has a four-week hole and is restated
    held.rate.1d        a series of a source on hold
    unchecked.gauge.1d  a series of a source whose terms were not checked
    """
    g = rng(stream, seed)
    store = Store.create(folder)
    label, after = f"{stream}/{seed}/{days}", T0 + (days + 60) * DAY

    def bar(i):                                                          # close of day i
        return T0 + (i + 1) * DAY

    cap = _capture(store, "syn-exchange", label, after)
    store.add_series(series_entry(
        "px.close.1d", "syn-exchange", "price", "USD per BTC", DAY, HOUR,
        "generated: final at the close of the daily bar",
        {"v1": {"note": "close of the UTC day on one synthetic USD venue", "venues": ["syn-usd-venue"]}}))
    level = 30000.0 + 0.25 * np.cumsum(g.integers(-400, 401, size=days))
    first_dark = int(g.integers(days // 4, days // 2))
    outage = set(range(first_dark, first_dark + 3))
    missing = int(g.integers(days // 2, 3 * days // 4))
    candidates = [i for i in range(5, days - 10) if i not in outage and i != missing]
    corrected = candidates[int(g.integers(0, len(candidates)))]
    records = [_record(bar(i), bar(i), None if i == missing else level[i], cap)
               for i in range(days) if i not in outage]
    records.append(_record(bar(corrected), bar(corrected) + 3 * DAY + 7 * HOUR, level[corrected] + 12.5, cap))
    store.append("px.close.1d", records)

    if hourly:
        store.add_series(series_entry("flow.net.1h", "syn-exchange", "flow", "BTC per hour", HOUR, 2 * HOUR,
                                      "generated: published five minutes after the hour", revisions="none"))
        flow = g.integers(-800, 801, size=days * 24) / 8.0
        dark = int(g.integers(24, days * 24 - 60))
        store.append("flow.net.1h", [_record(T0 + (h + 1) * HOUR, T0 + (h + 1) * HOUR + 300, flow[h], cap)
                                     for h in range(days * 24) if not dark <= h < dark + 30])

    cap = _capture(store, "syn-agency", label, after)
    store.add_series(series_entry("macro.index.1m", "syn-agency", "macro", "index points", 30 * DAY, 80 * DAY,
                                  "generated: release time printed on each release",
                                  {"v1": {"note": "original basis", "venues": []}}))
    store.add_definition("macro.index.1m", "v2", "rebased: every level is 100 points higher", [])
    rebase = bar(int(0.7 * days)) + 9 * HOUR
    vintages = []                                                        # (obs, known, value on the v1 basis)
    for m in range(days // 30):
        obs, value = T0 + (m + 1) * 30 * DAY, 100.0 + float(g.integers(-80, 81)) / 8.0
        known = obs + int(g.integers(10, 46)) * DAY + 13 * HOUR + 1800
        for _ in range(1 + int(g.integers(0, 4))):
            vintages.append((obs, known, value))
            known += int(g.integers(20, 61)) * DAY
            value += float(g.integers(-16, 17)) / 8.0
    records = [_record(o, k, v + (100.0 if k > rebase else 0.0), cap, "v2" if k > rebase else "v1")
               for o, k, v in vintages]
    for obs in sorted({o for o, k, _ in vintages if k <= rebase}):        # the whole history, reissued
        latest = max((k, v) for o, k, v in vintages if o == obs and k <= rebase)
        records.append(_record(obs, rebase, latest[1] + 100.0, cap, "v2"))
    store.append("macro.index.1m", records)

    cap = _capture(store, "syn-vendor", label, after)
    store.add_series(series_entry("chain.metric.1w", "syn-vendor", "onchain", "ratio", 7 * DAY, 10 * DAY,
                                  "generated: published two days and six hours after the week"))
    weeks = range(int(0.4 * days) // 7, days // 7)
    hole = weeks[0] + int(g.integers(2, max(3, len(weeks) - 6)))
    records = []
    for w in weeks:
        if hole <= w < hole + 4:
            continue
        obs, value = T0 + (w + 1) * 7 * DAY, float(g.integers(8, 65)) / 16.0
        records.append(_record(obs, obs + 2 * DAY + 6 * HOUR, value, cap))
        if g.random() < 0.2:
            records.append(_record(obs, obs + 16 * DAY + 6 * HOUR, value + 0.125, cap))
    store.append("chain.metric.1w", records)

    for sid, source in (("held.rate.1d", "syn-held"), ("unchecked.gauge.1d", "syn-unchecked")):
        cap = _capture(store, source, label, after)
        store.add_series(series_entry(sid, source, "macro", "percent", DAY, 2 * DAY,
                                      "generated: published one day later"))
        rate = g.integers(0, 41, size=days) / 8.0
        store.append(sid, [_record(bar(i), bar(i + 1), rate[i], cap) for i in range(days)])
    return store


def column(name, series, role="feature", definitions=("v1",), max_age=None, min_grade=None):
    return {"name": name, "series": series, "role": role, "definitions": sorted(definitions),
            "max_age": max_age, "min_grade": min_grade}


def market_spec(days=240, dataset="pit-market", hourly=True):
    columns = [column("close", "px.close.1d", "price"), column("macro", "macro.index.1m", definitions=("v1", "v2")),
               column("macro_v1", "macro.index.1m"), column("chain", "chain.metric.1w")]
    if hourly:
        columns.insert(1, column("flow", "flow.net.1h"))
    return {"dataset": dataset, "calendar": {"start": T0 + DAY, "step": DAY, "n": days}, "columns": columns}


def market_plan(days=240, dataset="pit-market", hourly=True):
    """Exploration ends after 60% of the bars, the reserve after 85%, in every domain."""
    ends = (T0 + DAY + int(0.6 * days) * DAY, T0 + DAY + int(0.85 * days) * DAY)
    domains = ("price", "macro", "onchain") + (("flow",) if hourly else ())
    return zone_plan(dataset, {d: ends for d in domains})


def random_store(folder, seed, stream=STREAM_TEST):
    """An adversarial random store with its panel spec and zone plan: (store, spec, plan).

    One to four series from `random_records` with random validity, definitions, domains and
    domain boundaries, on a random decision calendar whose bars collide with knowledge times.
    """
    g = rng(stream, seed)
    store = Store.create(folder)
    span, step, start = int(g.integers(60, 400)), int(g.integers(1, 30)), int(g.integers(0, 40))
    times = np.arange(start, span + 300, step)
    columns, domains = [], {}
    for i in range(int(g.integers(1, 5))):
        source = ("syn-exchange", "syn-agency", "syn-vendor")[int(g.integers(0, 3))]
        cap = _capture(store, source, f"random/{stream}/{seed}/{i}", 10_000)
        names = ("v1", "v2") if g.random() < 0.4 else ("v1",)
        domain = f"d{int(g.integers(0, 3))}"
        store.add_series(series_entry(f"r{i}", source, domain, "units", None, int(g.integers(0, 300)), "generated",
                                      {d: {"note": f"definition {d}", "venues": []} for d in names}))
        store.append(f"r{i}", random_records(g, cap, n_obs=int(g.integers(1, 50)), span=span,
                                             revise=float(g.random()), null=0.15 * float(g.random()),
                                             definitions=names))
        accepted = names if g.random() < 0.7 else (names[int(g.integers(0, len(names)))],)
        price = i == 0 and g.random() < 0.5
        columns.append(column(f"c{i}", f"r{i}", "price" if price else "feature", accepted,
                              min(store.series(f"r{i}")["max_age"], step - 1) if price else None))
        if domain not in domains:
            explore_end = int(times[int(g.integers(1, len(times)))])
            domains[domain] = (explore_end, None if g.random() < 0.3 else explore_end + int(g.integers(1, 200)))
    spec = {"dataset": f"pit-random-{seed}", "calendar": {"start": start, "step": step, "n": len(times)},
            "columns": columns}
    return store, spec, zone_plan(spec["dataset"], domains)


def literal_store(folder):
    """A hand-written store without any random number: the anchor of the cross-platform hash.

    The expected panel is written out in tests/test_lab_pit_build.py. The values include
    numbers that are awkward to print and parse (0.1, a subnormal, the largest double, -0.0).
    """
    store = Store.create(folder)
    cap = _capture(store, "syn-agency", "literal", 500)
    store.add_series(series_entry("lit.level", "syn-agency", "macro", "index points", 10, 25, "written by hand"))
    store.add_definition("lit.level", "v2", "rebased by hand", ["venue-a", "venue-b"])
    store.append("lit.level", [
        _record(10, 12, 1.0, cap), _record(20, 23, 2.0, cap), _record(10, 30, 1.5, cap), _record(5, 35, 0.5, cap),
        _record(20, 41, None, cap), _record(30, 44, 0.1, cap), _record(30, 47, -0.30000000000000004, cap),
        _record(40, 52, 1e-300, cap, "v2"), _record(50, 61, 123456789.12345679, cap, "v2"),
        _record(60, 66, -0.0, cap, "v2"), _record(70, 72, 5e-324, cap, "v2"),
        _record(80, 95, 1.7976931348623157e308, cap, "v2")])
    cap = _capture(store, "syn-exchange", "literal", 500)
    store.add_series(series_entry("lit.px", "syn-exchange", "price", "USD per BTC", 5, 2, "written by hand"))
    store.append("lit.px", [_record(t, t, 100.0 + t / 8.0, cap) for t in range(5, 100, 5) if t not in (40, 45)]
                 + [_record(70, 71, None, cap)])
    spec = {"dataset": "pit-literal", "calendar": {"start": 5, "step": 5, "n": 19},
            "columns": [column("px", "lit.px", "price"), column("level", "lit.level", definitions=("v1", "v2")),
                        column("level_v1", "lit.level", max_age=15)]}
    return store, spec, zone_plan("pit-literal", {"price": (60, None), "macro": (65, 100)})


def copy_store(store, folder, cut=None, relabel=None):
    """A physically separate store with the records knowable at `cut` (all if None).

    `relabel(series_id, value)` may replace every value; the checks use it to show that a
    report does not depend on values.
    """
    out = Store.create(folder, store.clock)
    for sid in store.series_ids():
        out.add_series(store.series(sid))
        records = [r for r in store.rows(sid).records() if cut is None or r["known_at"] <= cut]
        for r in records:
            out.add_capture(store.capture(r["capture"]))
        if relabel is not None:
            records = [{**r, "value": None if r["value"] is None else relabel(sid, r["value"])} for r in records]
        out.append(sid, records)
    return out


class ExampleReleaseAdapter:
    """Example for the adapter specification: a synthetic agency file with one line per release.

        period_end,released_at,value        an empty value is a release that withholds the figure
    """
    source = "syn-agency"
    series = [series_entry("example.index.1m", "syn-agency", "macro", "index points", 30 * DAY, 80 * DAY,
                           "generated: the file prints the release time of every figure")]

    def records(self, raw, receipt):
        out = []
        for line in raw.decode("ascii").split("\n")[1:]:
            if line:
                period_end, released_at, value = line.split(",")
                out.append({"series": "example.index.1m", "obs_time": int(period_end), "known_at": int(released_at),
                            "value": float(value) if value else None, "grade": "synthetic", "definition": "v1"})
        return out


def example_release_file(seed, months=12, stream=STREAM_TEST):
    """Bytes of a synthetic release file for `ExampleReleaseAdapter`, with revisions."""
    g, lines = rng(stream, seed), ["period_end,released_at,value"]
    for m in range(months):
        obs = T0 + (m + 1) * 30 * DAY
        known, value = obs + int(g.integers(10, 46)) * DAY + 13 * HOUR + 1800, 800 + int(g.integers(-80, 81))
        for _ in range(1 + int(g.integers(0, 3))):
            lines.append(f"{obs},{known},{'' if g.random() < 0.05 else value / 8.0!r}")
            known, value = known + int(g.integers(20, 61)) * DAY, value + int(g.integers(-16, 17))
    return ("\n".join(lines) + "\n").encode("ascii")
