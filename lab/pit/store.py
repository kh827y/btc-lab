"""Bitemporal store on plain files: append-only JSON lines, one canonical line per fact.

A record states what a value describes (`obs_time`, the END of the period or the instant),
when it became knowable (`known_at`), how well that time is supported (`grade`), under which
definition of the series it was produced and which raw capture it came from. A revision is a
new record with the same `obs_time` and a later `known_at`; nothing is overwritten or deleted.
A value published as missing is recorded as null and stays missing.

Layout of a store directory:
    store.json                 format and clock
    captures.jsonl             receipts of raw captures (sha256, source, retrieval time, url)
    series.jsonl               series entries and later definition versions
    records/s-<series>.jsonl   records of one series

Files are read strictly: canonical JSON, "\n" line ends, exact keys. Every record is checked
again on reading, so a file written by other means cannot bypass the rules. Times are integers
on the single clock named in store.json (UTC seconds by convention); no local time is used.
"""
import json
import math
import os
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import STORE
from ..canonical import canonical, digest, sha256_hex
from ..spec import HEX64, NAME

GRADES = ("unknown", "assumed", "verified", "synthetic")    # the first three in rising strength
REVISIONS = ("none", "tracked", "untracked")
KEY = re.compile(r"[a-z0-9][a-z0-9._\-]{0,63}\Z")           # lowercase: safe on any filesystem
T_LIMIT = 2 ** 62

CAPTURE_KEYS = {"retrieved_at", "sha256", "source", "url"}
SERIES_KEYS = {"id", "source", "domain", "unit", "cadence", "max_age", "revisions",
               "release_timestamps", "synthetic", "knowledge_rule", "definitions"}
DEFINITION_KEYS = {"note", "venues"}
RECORD_KEYS = {"obs_time", "known_at", "value", "grade", "definition", "capture"}


class StoreError(ValueError):
    pass


def _time(x, what):
    if isinstance(x, bool) or not isinstance(x, int) or abs(x) >= T_LIMIT:
        raise StoreError(f"{what} must be an integer time")
    return x


def _text(x, what, limit=400):
    if not isinstance(x, str) or not x.strip() or len(x) > limit or x != x.strip():
        raise StoreError(f"{what} must be a non-empty trimmed string")
    return x


def _keys(obj, keys, what):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise StoreError(f"{what} must have exactly the keys {sorted(keys)}")
    return obj


def _no_constant(token):
    raise ValueError(f"non-finite number {token}")


def read_lines(path):
    """Parsed objects of a canonical JSON-lines file; an absent file is empty."""
    path = Path(path)
    if not path.is_file():
        return []
    raw = path.read_bytes()
    if not raw:
        return []
    if b"\r" in raw or not raw.endswith(b"\n"):
        raise StoreError(f"{path.name}: carriage return or incomplete last line")
    out = []
    for i, line in enumerate(raw[:-1].split(b"\n"), 1):
        try:
            obj = json.loads(line, parse_constant=_no_constant)
            same = canonical(obj) == line
        except (ValueError, RecursionError) as e:
            raise StoreError(f"{path.name}:{i}: invalid JSON ({e})") from None
        if not same:
            raise StoreError(f"{path.name}:{i}: line is not canonical JSON")
        out.append(obj)
    return out


def _append_lines(path, objects):
    if objects:
        with open(path, "ab") as f:
            f.write(b"".join(canonical(o) + b"\n" for o in objects))
            f.flush()
            os.fsync(f.fileno())


def capture_id(receipt):
    return digest(receipt)


def check_capture(receipt):
    _keys(receipt, CAPTURE_KEYS, "capture receipt")
    if not isinstance(receipt["sha256"], str) or not HEX64.match(receipt["sha256"]):
        raise StoreError("capture sha256 must be 64 lowercase hex digits")
    if not isinstance(receipt["source"], str) or not KEY.match(receipt["source"]):
        raise StoreError("capture source: invalid identifier")
    _time(receipt["retrieved_at"], "capture retrieved_at")
    _text(receipt["url"], "capture url", 2000)
    return receipt


def check_definition(d, what="definition"):
    _keys(d, DEFINITION_KEYS, what)
    _text(d["note"], f"{what} note", 2000)
    v = d["venues"]
    if not isinstance(v, list) or v != sorted(set(v)) or any(not isinstance(x, str) or not KEY.match(x) for x in v):
        raise StoreError(f"{what} venues must be a sorted list of distinct identifiers")
    return d


def check_series(entry):
    _keys(entry, SERIES_KEYS, "series entry")
    for k in ("id", "source"):
        if not isinstance(entry[k], str) or not KEY.match(entry[k]):
            raise StoreError(f"series {k}: invalid identifier")
    if not isinstance(entry["domain"], str) or not NAME.match(entry["domain"]):
        raise StoreError("series domain: invalid name")
    _text(entry["unit"], "series unit", 80)
    _text(entry["knowledge_rule"], "series knowledge_rule", 2000)
    age, cadence = entry["max_age"], entry["cadence"]
    if isinstance(age, bool) or not isinstance(age, int) or not 0 <= age < T_LIMIT:
        raise StoreError("series max_age must be a non-negative integer (no unbounded validity)")
    if cadence is not None and (isinstance(cadence, bool) or not isinstance(cadence, int)
                                or not 0 < cadence < T_LIMIT):
        raise StoreError("series cadence must be a positive integer or null")
    if entry["revisions"] not in REVISIONS:
        raise StoreError(f"series revisions must be one of {REVISIONS}")
    for k in ("release_timestamps", "synthetic"):
        if not isinstance(entry[k], bool):
            raise StoreError(f"series {k} must be true or false")
    defs = entry["definitions"]
    if not isinstance(defs, dict) or not defs:
        raise StoreError("series needs at least one definition version")
    for name, d in defs.items():
        if not KEY.match(name):
            raise StoreError("definition id: invalid identifier")
        check_definition(d, f"definition {name}")
    return entry


def grade_error(entry, capture, record):
    """Why this record may not carry its grade, or None.

    The checkable part of the evidence grades: a time before the capture that delivered the
    value is a claim about the past. It may be `verified` only if the source itself states
    release times, `assumed` only if the value is the one originally published (no untracked
    revisions); otherwise it is `unknown`. From the retrieval time on, the value was held.
    """
    g = record["grade"]
    if entry["synthetic"] or g == "synthetic":
        ok = entry["synthetic"] and g == "synthetic"
        return None if ok else "grade synthetic is for synthetic series, and their only grade"
    if record["known_at"] >= capture["retrieved_at"] or g == "unknown":
        return None
    if entry["revisions"] == "untracked":
        return "a series with untracked revisions is unknown before its capture time"
    if g == "verified" and not entry["release_timestamps"]:
        return "verified before the capture time needs a source that states release times"
    return None


def check_record(entry, captures, record):
    """Validate one record against its series entry and the capture table."""
    _keys(record, RECORD_KEYS, "record")
    obs, known = _time(record["obs_time"], "obs_time"), _time(record["known_at"], "known_at")
    if known < obs:
        raise StoreError("known_at precedes obs_time: a value cannot be known before the "
                         "period it describes has ended")
    v = record["value"]
    if v is not None and (not isinstance(v, float) or not math.isfinite(v)):
        raise StoreError("value must be a finite float or null")
    if record["grade"] not in GRADES:
        raise StoreError(f"grade must be one of {GRADES}")
    if record["definition"] not in entry["definitions"]:
        raise StoreError(f"unknown definition {record['definition']!r}")
    capture = captures.get(record["capture"])
    if capture is None:
        raise StoreError("record refers to an unregistered capture")
    if capture["source"] != entry["source"]:
        raise StoreError("record and capture belong to different sources")
    problem = grade_error(entry, capture, record)
    if problem:
        raise StoreError(problem)
    return record


@dataclass(frozen=True)
class Timeline:
    """Everything about the records of a series except their values (level 0 measurement)."""
    obs_time: np.ndarray
    known_at: np.ndarray
    null: np.ndarray            # the record states that the value is missing
    grade: np.ndarray           # index into GRADES
    definition: np.ndarray      # index into `definitions`
    definitions: tuple
    later: np.ndarray           # a later vintage of an observation already recorded
    changed: np.ndarray         # ... that differs from the vintage before it


@dataclass(frozen=True)
class Rows:
    """Records of one series, sorted by (known_at, obs_time)."""
    obs_time: np.ndarray
    known_at: np.ndarray
    value: np.ndarray           # NaN where the record is null
    grade: np.ndarray
    definition: np.ndarray
    definitions: tuple
    capture: np.ndarray
    captures: tuple

    @classmethod
    def from_records(cls, records):
        records = sorted(records, key=lambda r: (r["known_at"], r["obs_time"]))
        defs = tuple(sorted({r["definition"] for r in records}))
        caps = tuple(sorted({r["capture"] for r in records}))
        d_code, c_code = {d: i for i, d in enumerate(defs)}, {c: i for i, c in enumerate(caps)}
        return cls(
            np.array([r["obs_time"] for r in records], dtype=np.int64),
            np.array([r["known_at"] for r in records], dtype=np.int64),
            np.array([np.nan if r["value"] is None else r["value"] for r in records], dtype=np.float64),
            np.array([GRADES.index(r["grade"]) for r in records], dtype=np.int64),
            np.array([d_code[r["definition"]] for r in records], dtype=np.int64), defs,
            np.array([c_code[r["capture"]] for r in records], dtype=np.int64), caps)

    def __len__(self):
        return len(self.obs_time)

    def keep(self, mask):
        return Rows(self.obs_time[mask], self.known_at[mask], self.value[mask], self.grade[mask],
                    self.definition[mask], self.definitions, self.capture[mask], self.captures)

    def known_by(self, cut):
        return self.keep(self.known_at <= cut)

    def only(self, definitions):
        wanted = set(definitions)
        codes = [i for i, d in enumerate(self.definitions) if d in wanted]
        return self.keep(np.isin(self.definition, codes))

    def records(self):
        """Plain records in (obs_time, known_at) order."""
        order = np.lexsort((self.known_at, self.obs_time))
        return [{"obs_time": int(self.obs_time[i]), "known_at": int(self.known_at[i]),
                 "value": None if np.isnan(self.value[i]) else float(self.value[i]),
                 "grade": GRADES[self.grade[i]], "definition": self.definitions[self.definition[i]],
                 "capture": self.captures[self.capture[i]]} for i in order]

    def digest(self):
        return sha256_hex(b"\n".join(canonical(r) for r in self.records()))

    def timeline(self):
        order = np.lexsort((self.known_at, self.obs_time))
        obs, v = self.obs_time[order], self.value[order]
        null = np.isnan(v)
        same, differs = np.zeros(len(obs), bool), np.zeros(len(obs), bool)
        same[1:] = obs[1:] == obs[:-1]
        differs[1:] = (null[1:] != null[:-1]) | (~null[1:] & ~null[:-1] & (v[1:] != v[:-1]))
        later, changed = np.zeros(len(obs), bool), np.zeros(len(obs), bool)
        later[order], changed[order] = same, same & differs
        return Timeline(self.obs_time, self.known_at, np.isnan(self.value), self.grade,
                        self.definition, self.definitions, later, changed)


class Store:
    """A store directory. `truncated(cut)` gives a read-only view of what was knowable at `cut`."""

    def __init__(self, folder):
        self.folder, self.cut, self._full = Path(folder), None, {}
        try:
            head = json.loads((self.folder / "store.json").read_bytes())
        except (OSError, ValueError):
            raise StoreError(f"{self.folder} is not a point-in-time store") from None
        if not isinstance(head, dict) or head.get("store") != STORE:
            raise StoreError("unknown store format")
        self.clock = _text(head.get("clock"), "store clock", 40)
        self._captures, self._series = {}, {}
        for receipt in read_lines(self.folder / "captures.jsonl"):
            self._captures[capture_id(check_capture(receipt))] = receipt
        for line in read_lines(self.folder / "series.jsonl"):
            if not isinstance(line, dict) or len(line) != 1 or not set(line) <= {"series", "definition"}:
                raise StoreError("series.jsonl: a line holds one series or one definition")
            if "series" in line:
                entry = check_series(line["series"])
                if entry["id"] in self._series:
                    raise StoreError(f"series {entry['id']} is registered twice")
                self._series[entry["id"]] = entry
            else:
                self._define(**_keys(line["definition"], {"series", "id", "note", "venues"}, "definition line"))

    @classmethod
    def create(cls, folder, clock="utc_seconds"):
        folder = Path(folder)
        (folder / "records").mkdir(parents=True, exist_ok=True)
        with open(folder / "store.json", "xb") as f:        # never replaces an existing store
            f.write(canonical({"store": STORE, "clock": _text(clock, "store clock", 40)}))
        return cls(folder)

    def _define(self, series, id, note, venues):
        definitions = self._entry(series)["definitions"]
        if not isinstance(id, str) or not KEY.match(id) or id in definitions:
            raise StoreError("definition id is invalid or already exists")
        definitions[id] = check_definition({"note": note, "venues": venues})

    def _writable(self):
        if self.cut is not None:
            raise StoreError("a truncated view is read-only")

    def truncated(self, cut):
        """View of the store as it could be known at `cut`: records with known_at <= cut."""
        view = object.__new__(type(self))
        view.__dict__.update(self.__dict__)         # shares the catalogue and parsed records
        view.cut = _time(cut, "cut") if self.cut is None else min(_time(cut, "cut"), self.cut)
        return view

    def series_ids(self):
        return sorted(self._series)

    def _entry(self, series_id):
        if not isinstance(series_id, str) or series_id not in self._series:
            raise StoreError(f"unknown series {series_id!r}")
        return self._series[series_id]

    def series(self, series_id):
        """A copy of the series entry with every definition version registered so far."""
        return json.loads(canonical(self._entry(series_id)))

    def capture(self, cid):
        if not isinstance(cid, str) or cid not in self._captures:
            raise StoreError("unknown capture")
        return dict(self._captures[cid])

    def add_capture(self, receipt):
        """Register a raw capture receipt; returns its id. Repeating a receipt is harmless."""
        self._writable()
        cid = capture_id(check_capture(dict(receipt)))
        if cid not in self._captures:
            _append_lines(self.folder / "captures.jsonl", [receipt])
            self._captures[cid] = dict(receipt)
        return cid

    def add_series(self, entry):
        """Register a series. An entry is immutable; only definition versions can be added."""
        self._writable()
        entry = json.loads(canonical(check_series(entry)))
        known = self._series.get(entry["id"])
        if known is not None:
            first = {**known, "definitions": {k: known["definitions"][k] for k in entry["definitions"]
                                               if k in known["definitions"]}}
            if first != entry:
                raise StoreError(f"series {entry['id']} exists with a different entry")
            return
        _append_lines(self.folder / "series.jsonl", [{"series": entry}])
        self._series[entry["id"]] = entry

    def add_definition(self, series_id, definition_id, note, venues):
        """A new definition version (a redefinition, rebasing or change of venue composition)."""
        self._writable()
        known = self.series(series_id)["definitions"].get(definition_id)
        if known is not None:
            if known != {"note": note, "venues": venues}:
                raise StoreError("definition exists with different content")
            return
        self._define(series_id, definition_id, note, venues)
        _append_lines(self.folder / "series.jsonl", [{"definition": {
            "series": series_id, "id": definition_id, "note": note, "venues": venues}}])

    def _path(self, series_id):
        return self.folder / "records" / f"s-{series_id}.jsonl"

    def _load(self, series_id):
        entry, seen = self.series(series_id), set()
        records = read_lines(self._path(series_id))
        for r in records:
            check_record(entry, self._captures, r)
            self._unique(entry, seen, r)
        return records

    @staticmethod
    def _unique(entry, seen, r):
        """One record per (obs_time, known_at); one per obs_time if the source never revises."""
        key = (r["obs_time"], r["known_at"])
        if key in seen:
            raise StoreError(f"series {entry['id']}: two records for obs_time, known_at {key}")
        if entry["revisions"] == "none" and r["obs_time"] in seen:
            raise StoreError(f"series {entry['id']} is declared as never revised and has a second "
                             f"vintage of obs_time {r['obs_time']}")
        seen.update((key, r["obs_time"]))

    def append(self, series_id, records, write=True):
        """Append records. All are validated before any is written. A record that states what
        a stored one states (whichever capture delivered it) is skipped; one that contradicts
        a stored (obs_time, known_at) is refused. Returns the number of new records; with
        write=False nothing is written."""
        self._writable()
        entry = self.series(series_id)
        have = {(r["obs_time"], r["known_at"]): r for r in self._load(series_id)}
        seen = set(have) | {r["obs_time"] for r in have.values()}
        new = []
        for r in records:
            r = check_record(entry, self._captures, dict(r))
            if r["value"] is not None:
                r["value"] = float(r["value"])          # plain float, also from numpy scalars
            key = (r["obs_time"], r["known_at"])
            if key in have:
                if {**have[key], "capture": r["capture"]} != r:
                    raise StoreError(f"series {series_id}: a different record exists for "
                                     f"obs_time, known_at {key}; a revision needs a later known_at")
                continue
            self._unique(entry, seen, r)
            have[key] = r
            new.append(r)
        if write:
            _append_lines(self._path(series_id), new)
            self._full.pop(series_id, None)
        return len(new)

    def rows(self, series_id):
        if series_id not in self._full:
            self._full[series_id] = Rows.from_records(self._load(series_id))
        rows = self._full[series_id]
        return rows if self.cut is None else rows.known_by(self.cut)

    def timeline(self, series_id, definitions=None):
        """The records of a series without their values, optionally of some definitions only."""
        rows = self.rows(series_id)
        return (rows if definitions is None else rows.only(definitions)).timeline()
