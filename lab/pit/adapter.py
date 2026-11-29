"""Adapter interface: how the bytes of a raw capture become records of the store.

An adapter is an object with

    source                  id of the one source it reads (as in the permission registry)
    series                  list of the series entries it may write (see store.check_series)
    records(raw, receipt)   list of dicts with the keys of RECORD: one per stated fact

`records` must be a pure function of the capture's bytes and its receipt: no network, file,
clock, random number or environment. The receipt is {"sha256", "source", "retrieved_at",
"url"} as written by the collector that fetched the bytes. The full rules an adapter must
follow, and the tests it needs, are in docs/lab/PIT_DATA_MODEL.md, "Adapter specification".

`ingest` is the only way adapter output enters a store. It validates every record before it
writes one, and repeating it for the same capture adds nothing.
"""
from ..canonical import canonical, sha256_hex
from .store import KEY, StoreError, capture_id, check_capture, check_series

RECORD = {"series", "obs_time", "known_at", "value", "grade", "definition"}


def check_adapter(adapter):
    """The declared series of an adapter, by id."""
    source = getattr(adapter, "source", None)
    if not isinstance(source, str) or not KEY.match(source) or not callable(getattr(adapter, "records", None)):
        raise StoreError("an adapter needs a source id and a records(raw, receipt) method")
    declared = {}
    for entry in getattr(adapter, "series", None) or []:
        check_series(entry)
        if entry["source"] != source or entry["id"] in declared:
            raise StoreError("adapter series must be distinct and belong to the adapter's source")
        declared[entry["id"]] = entry
    if not declared:
        raise StoreError("an adapter must declare the series it writes")
    return declared


def ingest(store, adapter, raw, retrieved_at, url):
    """Run `adapter` on one raw capture and append what is new: {"capture", "appended"}."""
    declared = check_adapter(adapter)
    if not isinstance(raw, bytes):
        raise StoreError("a raw capture is bytes")
    receipt = check_capture({"sha256": sha256_hex(raw), "source": adapter.source,
                             "retrieved_at": retrieved_at, "url": url})
    cid, by_series = capture_id(receipt), {}
    first, again = list(adapter.records(raw, dict(receipt))), list(adapter.records(raw, dict(receipt)))
    try:
        same = canonical(first) == canonical(again)
    except (TypeError, ValueError) as e:
        raise StoreError(f"adapter output is not plain data ({e})") from None
    if not same:
        raise StoreError("adapter output differs between two runs on the same capture")
    for r in first:
        if not isinstance(r, dict) or set(r) != RECORD:
            raise StoreError(f"an adapter record must have exactly the keys {sorted(RECORD)}")
        if r["series"] not in declared:
            raise StoreError(f"adapter wrote to a series it did not declare: {r['series']!r}")
        by_series.setdefault(r["series"], []).append({**{k: v for k, v in r.items() if k != "series"}, "capture": cid})
    store.add_capture(receipt)
    for sid in sorted(by_series):
        entry = declared[sid]
        known = store.series(sid)["definitions"] if sid in store.series_ids() else None
        if known is None:
            store.add_series(entry)
        else:
            store.add_series({**entry, "definitions": {k: v for k, v in entry["definitions"].items() if k in known}})
            for name in sorted(set(entry["definitions"]) - set(known)):
                store.add_definition(sid, name, entry["definitions"][name]["note"], entry["definitions"][name]["venues"])
    for sid in sorted(by_series):                           # everything is checked before anything is written
        store.append(sid, by_series[sid], write=False)
    return {"capture": cid, "appended": {sid: store.append(sid, by_series[sid]) for sid in sorted(by_series)}}
