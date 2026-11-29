"""Read-only owner tools for the append-only laboratory ledger.

No reserve verdicts, trial results, hypothesis text or data values in the summary.
A head receipt is not an external timestamp: publish it separately when authorised.
Parallel-ledger merging is deliberately outside this module (lab/ledger_merge.py); the summary
only counts what merges recorded.
"""
from collections import Counter, defaultdict
from pathlib import Path
import math

from .ledger import Ledger, LedgerError


def verified_closed_ledger(path):
    path = Path(path)
    if not path.is_file():
        raise LedgerError("Ledger file does not exist.")
    lock = path.with_name(path.name + ".lock")
    if lock.exists():
        raise LedgerError("Close the ledger writer before reading a stable owner receipt.")
    ledger = Ledger(path, writer=False)
    if ledger.torn or not ledger.records() or ledger.records()[0]["kind"] != "genesis":
        raise LedgerError("Incomplete or missing ledger chain; do not anchor.")
    receipt = ledger.verify()
    if lock.exists():
        raise LedgerError("Ledger writer started during verification.")
    return ledger, receipt


def _resources():
    return {"recorded_completed_runs": 0, "wall_s": 0.0, "cpu_s": 0.0}


def _add_resources(dst, resource):
    dst["recorded_completed_runs"] += 1
    for key in ("wall_s", "cpu_s"):
        value = resource.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0:
            dst[key] += value


def head_receipt(path):
    _, receipt = verified_closed_ledger(path)
    return {"format": "btc-lab/ledger-head/1", **receipt}


def summary(path):
    ledger, receipt = verified_closed_ledger(path)
    families, generators = {}, {}
    by_family = defaultdict(_resources)
    total_resources = _resources()
    seen = set()
    for record in ledger.records("trial_completed"):
        body = record["body"]
        key = body["trial_key"]
        if key in seen:
            raise LedgerError("Repeated completed record for one trial key.")
        seen.add(key)
        resource = body.get("resources", {})
        _add_resources(by_family[body["family"]], resource)
        _add_resources(total_resources, resource)

    for family in sorted(ledger.families):
        descriptor = ledger.families[family]["body"].get("generator", {})
        if isinstance(descriptor, dict):
            generator = str(descriptor.get("kind", "unknown")) + ":" + str(descriptor.get("id", "unknown"))
        else:
            generator = "unknown"
        counts = ledger.family_counts(family)
        resources = by_family[family]
        declared = ledger.families[family]["body"]
        families[family] = {"generator": generator, "counts": counts,
                            "actual_completed_resources": resources,
                            "search_mode": declared.get("search_mode"),
                            "campaign": declared.get("campaign"),
                            # "clean": declared before any outcome on its rows was recorded.
                            "guard": (declared.get("guard") or {}).get("status")}
        group = generators.setdefault(generator, {"families": 0, "membership_counts": {},
                                                   "actual_completed_resources": _resources()})
        group["families"] += 1
        for key, value in counts.items():
            group["membership_counts"][key] = group["membership_counts"].get(key, 0) + value
        for key, value in resources.items():
            group["actual_completed_resources"][key] += value

    from .campaign import campaign_state, view      # needs numpy; the rest of this module does not
    state = view(ledger)
    merged = list(state.shards.values())
    return {
        "campaigns": {name: {k: v for k, v in campaign_state(ledger, name).items()
                             if k not in ("campaign", "resources")}
                      for name in sorted(state.campaigns)},
        "merges": {"shards": len(merged),
                   "trial_conflicts": len(state.merge_conflicts),
                   "family_conflicts": len(state.family_conflicts),
                   "violations": sum(len(m.get("violations", []))
                                     for m in ledger.records("shard_merged"))},
        "closed_families": sorted(state.closed),
        "format": "btc-lab/ledger-summary/1",
        "receipt": receipt,
        "unique_trial_states": dict(Counter(t["state"] for t in ledger.trials.values())),
        "invalid_without_trial_key": ledger.invalid_specs,
        "duplicate_requests": len(ledger.records("trial_duplicate")),
        "actual_completed_resources": total_resources,
        "families": families,
        "generators": generators,
        "limitations": [
            "Family and generator membership counts can include reused trials; do not sum them as unique computations.",
            "Resource totals cover recorded completed computations only; failed/interrupted work and model costs are not measured here.",
            "A hash chain is not independently time-anchored by this command."
        ],
    }
