"""Deterministic merge of per-worker ledger shards into the single evaluator ledger (MEM-01).

A shard is an ordinary ledger written by one worker. The evaluator ledger is the only place
where families are declared with authority, evaluated, decided, frozen and checked against
the reserve; shards contribute computations. `merge` reconciles states instead of copying
lines, so the resulting state does not depend on the order in which shards arrive:

* one trial key, one outcome: identical results are one trial, different results are a
  conflict that leaves the trial invalid and is reported, never resolved by arrival order;
* a family declared only in a shard is recorded but cannot be quantified;
* evaluations, decisions and freezes made inside a shard are not replayed;
* reserve or confirmation spending found in a shard is replayed so that budgets count it,
  and reported as a violation. Merging can count a look; it cannot undo one.

Usage: python -m lab.ledger_merge TARGET SHARD [SHARD ...]
"""
import json
import sys
from pathlib import Path

from .campaign import GUARD_RULE, view
from .canonical import digest
from .ledger import TERMINAL, Ledger, LedgerError
from .ledger_tools import verified_closed_ledger

SKIPPED = ("genesis", "recovery", "trial_reserved", "trial_resumed") + tuple(TERMINAL)
AUTHORITY = ("family_opened", "family_evaluated", "decision", "candidate_frozen", "family_closed",
             "campaign_opened", "shard_merged")
BUDGET = ("access", "confirmation_declared")
CONFLICT = "merge conflict: shards recorded different results for one trial key"
_KIND = {state: kind for kind, state in TERMINAL.items()}


def _declared(body):
    return {k: v for k, v in body.items() if k != "guard"}


def _token(trial):
    """A trial's outcome as one comparable value; None while it has none."""
    result = trial["result"] or {}
    if trial["state"] == "completed":
        return result.get("result_sha256") or digest(result.get("result"))
    if trial["state"] == "invalid":
        return "invalid:" + digest(result.get("errors"))
    return None


def _families(target, new, report):
    for rec in new:
        if rec["kind"] != "family_opened":
            continue
        body = rec["body"]
        known = target.families.get(body["family"])
        if known is None:
            declared = _declared(body)
            if body.get("search_mode") == "fixed":
                declared["guard"] = {"rule": GUARD_RULE, "status": "unverified", "reason":
                                     "declared in a shard, not in this ledger before its trials existed"}
            target.append("family_opened", declared)
            report["families"]["unverified"] += 1
        elif _declared(known["body"]) == _declared(body):
            report["families"]["matched"] += 1
        else:
            report["families"]["conflict"] += 1
            report["conflicts"].append({"family": body["family"], "declarations": sorted(
                {digest(_declared(known["body"])), digest(_declared(body))})})


def _trial(target, shard, key, start, conflicts, report):
    mine, theirs = target.trials.get(key), shard.trials[key]
    new = _token(theirs)
    if mine is None:
        target.append("trial_reserved", start)
        if theirs["state"] != "reserved":
            target.append(_KIND[theirs["state"]], theirs["result"])
        report["trials"]["new"] += 1
    elif key in conflicts:
        if new is not None and new not in conflicts[key]:
            conflicts[key].add(new)
            report["conflicts"].append({"trial_key": key, "results": sorted(conflicts[key])})
    elif new is None:
        if mine["state"] == "reserved" and theirs["state"] == "failed":
            target.append("trial_failed", theirs["result"])
    elif _token(mine) is None:
        if mine["state"] == "reserved":
            target.append("trial_resumed", {"trial_key": key})
        target.append(_KIND[theirs["state"]], theirs["result"])
        report["trials"]["upgraded"] += 1
    elif _token(mine) == new:
        report["trials"]["duplicate"] += 1
    else:
        conflicts[key] = {_token(mine), new}
        report["trials"]["conflict"] += 1
        report["conflicts"].append({"trial_key": key, "results": sorted(conflicts[key])})
        target.append("trial_invalid", {"trial_key": key, "family": mine["family"],
                                        "errors": [CONFLICT], "results": sorted(conflicts[key])})


def merge(target, shard_path):
    """Reconcile one closed shard into `target` (open for writing) and record a `shard_merged`.

    Merging the same shard again appends nothing. A shard that grew is merged from where the
    last merge stopped, after checking that it still starts with what was merged before.
    """
    shard, receipt = verified_closed_ledger(shard_path)
    records = shard.records()
    shard_id = records[0]["hash"]
    if shard_id == target.records()[0]["hash"]:
        raise LedgerError("a ledger cannot be merged into itself")
    state = view(target)
    before = state.shards.get(shard_id)
    done = before["source"]["records"] if before else 0
    if before:
        if len(records) < done or records[done - 1]["hash"] != before["source"]["head"]:
            raise LedgerError("shard does not extend the records that were merged before")
        if len(records) == done:
            return {"shard": shard_id, "status": "already_merged", "appended": 0}
    new, first = records[done:], len(target.records())
    report = {"shard": shard_id,
              "source": {"records": len(records), "head": receipt["head"], "from_record": done},
              "families": {"matched": 0, "unverified": 0, "conflict": 0},
              "trials": {"new": 0, "duplicate": 0, "upgraded": 0, "conflict": 0},
              "replayed": {}, "not_replayed": {}, "conflicts": [], "violations": []}
    _families(target, new, report)
    conflicts = {k: set(v) for k, v in state.merge_conflicts.items()}
    starts = {r["body"]["trial_key"]: r["body"] for r in records if r["kind"] == "trial_reserved"}
    touched = dict.fromkeys(r["body"]["trial_key"] for r in new
                            if r["kind"] in SKIPPED and r["body"].get("trial_key") in shard.trials)
    for key in touched:
        _trial(target, shard, key, starts[key], conflicts, report)
    for rec in new:
        kind, body = rec["kind"], rec["body"]
        if kind == "trial_invalid" and "trial_key" not in body:      # a rejected attempt
            target.append(kind, body)
        elif kind in SKIPPED:
            continue
        elif kind in AUTHORITY:
            if kind != "family_opened":
                report["not_replayed"][kind] = report["not_replayed"].get(kind, 0) + 1
            continue
        elif kind in BUDGET:
            target.append(kind, {**body, "shard": shard_id})
            report["violations"].append({
                "kind": kind, "shard_seq": rec["seq"],
                "reason": "reserve and confirmation budgets are held by the evaluator ledger only"})
        else:                                   # measurements, replays, notes, other tasks' kinds
            target.append(kind, body)
        report["replayed"][kind] = report["replayed"].get(kind, 0) + 1
    # A trial this shard computed for a family must be a member of that family here as well.
    for key in touched:
        for family, fam in shard.families.items():
            if key in fam["trials"] and key not in target.families[family]["trials"]:
                target.append("trial_duplicate", {"trial_key": key, "family": family,
                                                  "first_family": target.trials[key]["family"],
                                                  "merged_from": shard_id})
    report["appended"] = len(target.records()) - first
    return target.append("shard_merged", report)["body"]


def merge_all(target, shard_paths):
    """Merge several shards in a canonical order, so the bytes written do not depend on the
    order of the arguments (given the same clock)."""
    def shard_id(path):
        return verified_closed_ledger(path)[0].records()[0]["hash"]
    return [merge(target, p) for p in sorted(shard_paths, key=shard_id)]


def state_digest(ledger):
    """Hash of what a ledger says happened, independent of the order of its records.

    Covers every trial (computation, state, outcome or the set of conflicting outcomes, family
    memberships), every family (declaration, guard status, counts) and every reserve access.
    Counters of repeated requests are bookkeeping of arrival and are left out.
    """
    state = view(ledger)
    members = {}
    for name, fam in ledger.families.items():
        for key in fam["trials"]:
            members.setdefault(key, []).append(name)
    trials = {}
    for key, t in ledger.trials.items():
        clash = sorted(state.merge_conflicts.get(key, ()))
        trials[key] = {"compute_id": t["compute_id"], "state": "conflict" if clash else t["state"],
                       "outcome": clash or _token(t), "families": sorted(members.get(key, []))}
    families = {}
    for name, fam in ledger.families.items():
        counts = ledger.family_counts(name)
        clash = name in state.family_conflicts
        families[name] = {
            "declared": sorted(state.family_conflicts[name]) if clash else _declared(fam["body"]),
            "guard": None if clash else (fam["body"].get("guard") or {}).get("status"),
            "counts": {k: counts[k] for k in ("attempted", "completed", "failed", "invalid",
                                              "interrupted")}}
    return digest({"trials": trials, "families": families,
                   "access": sorted(digest(a) for a in ledger.access),
                   "invalid_without_trial_key": ledger.invalid_specs})


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 2:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    with Ledger(Path(argv[0])) as target:
        reports = merge_all(target, argv[1:])
        out = {"merged": reports, "state": state_digest(target), "head": target.head()}
    print(json.dumps(out, indent=1, sort_keys=True))
    return 1 if any(r.get("conflicts") or r.get("violations") for r in reports) else 0


if __name__ == "__main__":
    sys.exit(main())
