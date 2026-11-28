"""Append-only, hash-chained trial ledger. Protected core.

One JSON record per line; each record carries the hash of its predecessor. Status is derived by
replaying records, and corrections are new records. The chain makes accidental edits and
truncation in the middle detectable; it does not stop someone with write access from rebuilding
the whole file, so the head hash should be anchored externally (the same way the BUY/RISK
journals use external receipts) whenever a candidate is frozen.

Single writer: a lock file guards the append handle. A crash can leave at most a torn last
line, which is moved aside on the next writer open and reported in a `recovery` record.
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from . import LEDGER_FORMAT
from .canonical import canonical, plain, sha256_hex

GENESIS = "0" * 64
TERMINAL = {"trial_completed": "completed", "trial_failed": "failed", "trial_invalid": "invalid"}


class LedgerError(RuntimeError):
    pass


class LedgerLocked(LedgerError):
    pass


def _utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def record_hash(rec):
    return sha256_hex(canonical({k: rec[k] for k in ("seq", "ts", "kind", "body", "prev")}))


class Ledger:
    def __init__(self, path, *, writer=True, clock=None, fsync=True):
        self.path = Path(path)
        self.writer, self._clock, self._fsync = writer, clock or _utc_now, fsync
        self._lock = self.path.with_name(self.path.name + ".lock")
        self._handle = None
        self.torn = False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if writer:
            try:
                fd = os.open(self._lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                raise LedgerLocked(f"{self._lock} exists: another writer is active, or a crashed "
                                   "one left it. Confirm no writer is running, then delete it.")
            os.write(fd, f"{os.getpid()} {self._clock()}".encode())
            os.close(fd)
        try:
            torn = self._load()
            if writer:
                self._handle = open(self.path, "ab")
                if not self._records:
                    self.append("genesis", {"format": LEDGER_FORMAT})
                if torn:
                    self.append("recovery", {"removed_bytes": len(torn),
                                             "removed_sha256": sha256_hex(torn)})
        except BaseException:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        if self._handle:
            self._handle.close()
            self._handle = None
        if self.writer and self._lock.exists():
            self._lock.unlink()
        self.writer = False

    # -- loading and verification -------------------------------------------------------------
    def _reset(self):
        self._records, self._head = [], GENESIS
        self.trials, self.families, self.candidates = {}, {}, {}
        self.access, self.alpha_declared, self.invalid_specs = [], 0.0, 0

    def _load(self):
        self._reset()
        raw = self.path.read_bytes() if self.path.exists() else b""
        cut = raw.rfind(b"\n") + 1
        good, torn = raw[:cut], raw[cut:]
        lines = good.split(b"\n")[:-1]
        for i, line in enumerate(lines):
            try:
                rec = json.loads(line)
                ok = (rec["seq"] == len(self._records) and rec["prev"] == self._head
                      and rec["hash"] == record_hash(rec))
            except (ValueError, KeyError, TypeError):
                ok = False
            if not ok:
                if i == len(lines) - 1:      # damaged final line: treat as part of the torn tail
                    torn = line + b"\n" + torn
                    good = b"".join(x + b"\n" for x in lines[:-1])
                    break
                raise LedgerError(f"ledger chain broken at line {i + 1}; refusing to continue")
            self._index(rec)
        if torn:
            self.torn = True
            if self.writer:
                stamp = self._clock().replace(":", "").replace("-", "")
                self.path.with_name(f"{self.path.name}.torn-{stamp}").write_bytes(torn)
                with open(self.path, "r+b") as f:
                    f.truncate(len(good))
                    f.flush()
                    os.fsync(f.fileno())
        return torn

    def verify(self):
        """Re-read the file from disk and check the whole chain."""
        check = Ledger.__new__(Ledger)
        check.path, check.writer, check._clock = self.path, False, self._clock
        check._load()
        if check._head != self._head or len(check._records) != len(self._records):
            raise LedgerError("ledger on disk differs from the state in memory")
        return {"records": len(self._records), "head": self._head}

    # -- appending ----------------------------------------------------------------------------
    def append(self, kind, body):
        if not self._handle:
            raise LedgerError("ledger is not open for writing")
        rec = {"seq": len(self._records), "ts": self._clock(), "kind": kind,
               "body": plain(body), "prev": self._head}
        rec["hash"] = record_hash(rec)
        self._handle.write(canonical(rec) + b"\n")
        self._handle.flush()
        if self._fsync:
            os.fsync(self._handle.fileno())
        self._index(rec)
        return rec

    def _index(self, rec):
        self._records.append(rec)
        self._head = rec["hash"]
        kind, b = rec["kind"], rec["body"]
        if kind == "family_opened":
            self.families[b["family"]] = {"seq": rec["seq"], "body": b, "trials": [],
                                          "duplicates": 0, "invalid": 0, "evaluation": None,
                                          "decision": None}
        elif kind == "trial_reserved":
            self.trials[b["trial_key"]] = {"state": "reserved", "seq": rec["seq"],
                                           "family": b["family"], "spec": b["spec"],
                                           "compute_id": b["compute_id"], "result": None}
            self.families[b["family"]]["trials"].append(b["trial_key"])
        elif kind in TERMINAL:
            key = b.get("trial_key")
            if key in self.trials:
                self.trials[key].update(state=TERMINAL[kind], result=b, result_seq=rec["seq"])
            else:
                self.invalid_specs += 1
                if b.get("family") in self.families:
                    self.families[b["family"]]["invalid"] += 1
        elif kind == "trial_duplicate":
            fam = self.families[b["family"]]
            fam["duplicates"] += 1
            if b["trial_key"] not in fam["trials"]:      # computed earlier for another family
                fam["trials"].append(b["trial_key"])
        elif kind == "family_evaluated":
            self.families[b["family"]]["evaluation"] = b
        elif kind == "decision":
            self.families[b["family"]]["decision"] = b
        elif kind == "candidate_frozen":
            self.candidates[b["candidate"]] = {"seq": rec["seq"], "body": b}
        elif kind == "access":
            self.access.append(b)
        elif kind == "confirmation_declared":
            self.alpha_declared += b["alpha"]

    # -- queries ------------------------------------------------------------------------------
    def records(self, kind=None):
        return [r for r in self._records if kind is None or r["kind"] == kind]

    def head(self):
        return {"seq": len(self._records) - 1, "hash": self._head}

    def trial(self, key):
        return self.trials.get(key)

    def interrupted(self):
        """Trials reserved but never finished, e.g. because the process was killed."""
        return [k for k, v in self.trials.items() if v["state"] == "reserved"]

    def family_counts(self, family):
        f = self.families[family]
        states = [self.trials[k]["state"] for k in f["trials"]]
        return {"attempted": len(states) + f["invalid"],
                "completed": states.count("completed"), "failed": states.count("failed"),
                "invalid": states.count("invalid") + f["invalid"],
                "interrupted": states.count("reserved"), "duplicate_requests": f["duplicates"]}

    def reserve_queries(self, generation, concept=None):
        return sum(1 for a in self.access if a["generation"] == generation
                   and a["outcome"] != "denied" and concept in (None, a["concept"]))
