"""Protected benchmark suite: seeds from an owner key, a budget of evaluations, aggregates only.

Development seeds are public, so anything tuned on them can overfit them. The protected suite
runs the same cells on seeds derived from a secret that only the owner holds:

* `protected_seeds` derives every seed with HMAC-SHA256 from the key, the cell and the index.
  Without the key the seeds cannot be computed or recognised.
* `Register` is an append-only, hash-chained file kept by the owner outside the repository. A
  protected run is entered **before** it starts and counts against the budget of its method
  version whether or not it finishes, so a run cannot be watched and abandoned for free.
* A report holds cell-level aggregates only. No seed, world or per-world outcome leaves the
  process, and nothing is cached on disk.

This is a procedure aid, not a security boundary: whoever holds the key can do anything. The
protocol, including world families written by a blind party, is in docs/lab/BENCHMARK_V2.md
section 8. No key exists yet and no protected run has been made.
"""
import hashlib
import hmac
import json
import time
from pathlib import Path

from ..canonical import canonical, digest, sha256_hex

DOMAIN = b"btc-lab/bench01/protected/1"
OFFSET = 2 ** 52                 # protected seeds lie above every public seed block
MIN_KEY_BYTES = 16
DEFAULT_BUDGET = 3               # protected evaluations of one method version (proposal)
KEY_BUDGET = 20                  # protected evaluations under one key, all methods (proposal)
GENESIS = "0" * 64


class BudgetExhausted(PermissionError):
    pass


def _check(key):
    if not key:
        raise PermissionError("the protected suite needs the owner's benchmark key")
    if len(key) < MIN_KEY_BYTES:
        raise PermissionError(f"the benchmark key must have at least {MIN_KEY_BYTES} bytes")


def protected_seeds(key, cell, count):
    _check(key)
    return [OFFSET + int.from_bytes(
        hmac.new(key, DOMAIN + f"/{cell}/{i}".encode(), hashlib.sha256).digest()[:6], "big")
        for i in range(count)]


def key_id(key):
    """Names a key in the register without revealing it."""
    _check(key)
    return hmac.new(key, DOMAIN + b"/key-id", hashlib.sha256).hexdigest()[:16]


def method_id(name, version, compute_fingerprint, source_sha256):
    """One method version: the pipeline, the engine it runs on and the file that defines it."""
    return digest({"name": name, "version": version, "compute_fingerprint": compute_fingerprint,
                   "source_sha256": source_sha256})


class Register:
    """Owner-held record of protected evaluations. Each line carries the hash of the previous."""

    def __init__(self, path):
        self.path = Path(path)

    def records(self):
        out, prev = [], GENESIS
        if self.path.is_file():
            for line in self.path.read_text("utf-8").splitlines():
                rec = json.loads(line)
                body = {k: v for k, v in rec.items() if k != "hash"}
                if rec.get("prev") != prev or rec.get("hash") != sha256_hex(canonical(body)):
                    raise ValueError(f"protected register {self.path} is not an intact chain")
                out.append(rec)
                prev = rec["hash"]
        return out

    def _append(self, body):
        recs = self.records()
        body = dict(body, prev=recs[-1]["hash"] if recs else GENESIS, n=len(recs),
                    at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        rec = dict(body, hash=sha256_hex(canonical(body)))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(canonical(rec).decode("utf-8") + "\n")
        return rec

    def used(self, method, key):
        return sum(r["kind"] == "opened" and r["method"] == method and r["key"] == key
                   for r in self.records())

    def open(self, method, key, budget, detail, key_budget=KEY_BUDGET):
        """Enter a protected evaluation before it runs; refuse when a budget is spent.

        Two budgets apply. One per method version, so a method is not tuned on the protected
        suite. One per key over all methods, so renaming a method buys nothing: when it is spent
        the owner retires the key and results under different keys are not compared.
        """
        used = self.used(method, key)
        total = sum(r["kind"] == "opened" and r["key"] == key for r in self.records())
        if total >= key_budget:
            raise BudgetExhausted(f"key {key} has been used for {total} of {key_budget} protected "
                                  "evaluations; the owner retires it and issues a new one")
        if used >= budget:
            raise BudgetExhausted(f"method {method[:16]} has used {used} of {budget} protected "
                                  "evaluations; a new method version or an owner decision is needed")
        return self._append({"kind": "opened", "method": method, "key": key, "budget": budget,
                             "use": used + 1, "detail": detail})

    def close(self, opened, scores_sha256):
        return self._append({"kind": "completed", "opened": opened["hash"],
                             "method": opened["method"], "key": opened["key"],
                             "scores_sha256": scores_sha256})
