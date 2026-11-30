"""Declared hypothesis universes: finite, enumerable subsets of the experiment grammar.

Unprotected, like lab.search: whatever a universe emits is validated, recorded and judged by the
protected core. A universe is data only (JSON), so a program, a person or a language model can
propose one without being able to run anything. It is a union of blocks, and each block is a
Cartesian product of declared axes for one target:

    feature concept (source, mechanism group) x transform chain x condition x position rule
    x horizon

Every member is a complete contract-v1 experiment spec. `describe` hashes the declaration and
the list of member computations without touching data, so "the whole declared space" is a
checkable statement before any outcome exists (lab.adaptive, docs/lab/ADAPTIVE_SEARCH.md).

Convention: axis values are listed most plausible first. The first member of any slice is then
its base configuration, and `arms` fixes the order in which a search may pull the others.
"""
import itertools
import math

import numpy as np

from . import CONTRACT
from .canonical import digest
from .spec import ID, SpecError, compute_id, normalize

SPACE = "btc-lab/space/1"
TASK = "SEARCH-01"                 # members carry their coordinates under extensions[TASK] (ICD-E)
MAX_MEMBERS = 1_000_000            # administrative cap on one declaration, not a scientific limit
AXES = ("features", "transforms", "conditions", "positions", "horizons")
_TOP = ("space", "id", "dataset", "provenance", "target", "blocks")
_BLOCK = ("name", "signal") + AXES
_DEFAULT = {"conditions": [None], "positions": [{"kind": "threshold", "op": ">", "value": 0.0}]}


class SpaceError(ValueError):
    """A declaration that is malformed, too large, or has invalid or repeated members."""


def _pairs(k):
    return list(itertools.combinations(range(k), 2))


def _shape(block):
    k = len(block["features"])
    first = k if block["signal"] == "feature" else len(_pairs(k))
    return (first,) + tuple(len(block[a]) for a in AXES[1:])


def _chain(transforms):
    return "|".join(t["op"] + "".join(f"{t[k]:g}" for k in sorted(t) if k != "op")
                    for t in transforms) or "raw"


def _raw(u, block, coords, index=None, sha=None):
    """The contract-v1 document of one member. Validation is left to lab.spec."""
    fi, ti, ci, pi, hi = (int(c) for c in coords)
    chain, cond = block["transforms"][ti], block["conditions"][ci]
    pos, h = block["positions"][pi], block["horizons"][hi]
    picked = [block["features"][fi]] if block["signal"] == "feature" \
        else [block["features"][k] for k in _pairs(len(block["features"]))[fi]]
    feats = [{"name": f"x{k}", "source": f["source"], "transforms": chain}
             for k, f in enumerate(picked)]
    signal = {"kind": "feature", "feature": "x0"} if block["signal"] == "feature" \
        else {"kind": "product", "features": ["x0", "x1"]}
    sources = sorted(f["source"] for f in picked)
    rule = f"{pos['op']}{pos['value']:g}" if pos.get("kind") == "threshold" else "score"
    title = f"{'*'.join(sources)} {_chain(chain)} {rule}"
    spec = {"contract": CONTRACT, "family": u["id"], "evidence_level": "exploratory",
            "question": "Does this state at the close predict the forward return relative to an "
                        "always-on position of the same average size?",
            "provenance": {**u["provenance"], "generator": f"{SPACE}:{sha}"},
            "data": {"dataset": u["dataset"], "zone": "explore"}, "signal": signal,
            "position": pos, "target": {**u["target"], "horizon": h}}
    if cond is not None:
        feats.append({"name": "c", "source": cond["source"], "transforms": cond["transforms"]})
        spec["condition"] = {"feature": "c", "op": cond["op"], "value": cond["value"]}
        title += f" if {cond['source']} {_chain(cond['transforms'])} {cond['op']}{cond['value']:g}"
    title += f" h{h}"
    spec.update(title=title, features=feats, hypothesis={
        "statement": f"{title} is related to the {h}-bar forward return.", "expected_sign": "any"})
    spec["extensions"] = {TASK: {
        "space": sha, "index": index, "block": block["name"], "coords": [fi, ti, ci, pi, hi],
        "signal": sources, "condition": None if cond is None else cond["source"],
        "groups": sorted({f["group"] for f in picked}), "horizon": h}}
    return spec


def declare(universe):
    """Validated, normalised copy of a declaration. Reads no data and computes no member.

    Each axis value is checked by the experiment contract through one probe member, and contract
    validity is separable across axes, so every member of an accepted declaration is valid.
    """
    if not isinstance(universe, dict) or set(universe) - set(_TOP) \
            or universe.get("space") != SPACE:
        raise SpaceError(f"object with keys {list(_TOP)} and space {SPACE!r} required")
    blocks, target = universe.get("blocks"), universe.get("target")
    prov = universe.get("provenance", {"origin": "programmatic"})
    if not isinstance(blocks, list) or not blocks or not isinstance(target, dict) \
            or not isinstance(prov, dict) or "generator" in prov or "horizon" in target:
        raise SpaceError("blocks (non-empty list), target (without horizon) and provenance "
                         "(without generator) required")
    u = {"space": SPACE, "id": universe.get("id"), "dataset": universe.get("dataset"),
         "provenance": dict(prov), "target": dict(target), "blocks": []}
    if not all(isinstance(u[k], str) and ID.match(u[k]) for k in ("id", "dataset")):
        raise SpaceError("id and dataset must be identifiers")
    errors, total = [], 0
    for i, raw in enumerate(blocks):
        where = f"blocks[{i}]"
        if not isinstance(raw, dict) or set(raw) - set(_BLOCK):
            raise SpaceError(f"{where}: object with keys {list(_BLOCK)} required")
        b = {"name": raw.get("name", f"b{i}"), "signal": raw.get("signal", "feature")}
        for axis in AXES:
            b[axis] = raw.get(axis, _DEFAULT.get(axis))
            if not isinstance(b[axis], list) or not b[axis]:
                raise SpaceError(f"{where}.{axis}: non-empty list required")
            try:
                distinct = len({digest(v) for v in b[axis]})
            except (TypeError, ValueError) as e:
                raise SpaceError(f"{where}.{axis}: values must be plain JSON ({e})") from None
            if distinct != len(b[axis]):
                raise SpaceError(f"{where}.{axis}: repeated value")
        if not isinstance(b["name"], str) or not ID.match(b["name"]) \
                or b["name"] in {x["name"] for x in u["blocks"]} \
                or b["signal"] not in ("feature", "product"):
            raise SpaceError(f"{where}: unique name and signal 'feature' or 'product' required")
        if any(not isinstance(f, dict) or set(f) != {"source", "group"}
               or not isinstance(f["group"], str) for f in b["features"]) \
                or any(c is not None and (not isinstance(c, dict) or set(c) != {
                    "source", "transforms", "op", "value"}) for c in b["conditions"]) \
                or any(not isinstance(p, dict) for p in b["positions"]) \
                or len(b["features"]) < (2 if b["signal"] == "product" else 1):
            raise SpaceError(f"{where}: features need source and group; conditions need source, "
                             "transforms, op and value; a product block needs two features")
        total += math.prod(_shape(b))
        if total > MAX_MEMBERS:
            raise SpaceError(f"more than {MAX_MEMBERS} members")
        last = len(b["features"]) - 2
        for axis, name in enumerate(AXES):                  # one probe member per axis value
            for k in range(len(b[name])):
                coords = [0] * len(AXES)
                coords[axis] = k
                if axis == 0 and b["signal"] == "product":  # pair (k, k+1): every feature once
                    coords[0] = _pairs(last + 2).index((min(k, last), min(k, last) + 1))
                try:
                    normalize(_raw(u, b, coords, 0, "0" * 64))
                except SpecError as e:                      # the contract names the field
                    errors += [f"{where}: {m}" for m in e.errors]
                except (KeyError, TypeError, ValueError) as e:
                    errors.append(f"{where}.{name}[{k}]: malformed value ({e!r})")
        u["blocks"].append(b)
    if errors:
        raise SpaceError("; ".join(sorted(set(errors))))
    return u


def size(universe):
    return sum(math.prod(_shape(b)) for b in declare(universe)["blocks"])


def space_hash(universe):
    """Identity of the declaration: fixed before any member is computed."""
    return digest(declare(universe))


def members(universe):
    """Every member as a normalised spec, in declared order. Repeated computations are an error."""
    u = declare(universe)
    sha, out, seen = digest(u), [], {}
    for b in u["blocks"]:
        for coords in np.ndindex(*_shape(b)):
            n = normalize(_raw(u, b, coords, len(out), sha))
            cid = compute_id(n)
            if cid in seen:
                raise SpaceError(f"member {len(out)} ({n['title']}) repeats the computation of "
                                 f"member {seen[cid]}")
            seen[cid] = len(out)
            out.append(n)
    return out


def describe(universe, specs=None):
    """What a record needs to pin a universe: declaration hash, size, hash of its computations."""
    u = declare(universe)
    specs = members(u) if specs is None else specs
    return {"space": SPACE, "id": u["id"], "sha256": digest(u), "size": len(specs),
            "members_sha256": digest([compute_id(n) for n in specs]),
            "blocks": {b["name"]: math.prod(_shape(b)) for b in u["blocks"]}}


def coordinates(specs):
    return [n["extensions"][TASK] for n in specs]


def labels(specs, by):
    """Partition of a universe by member coordinates: (label per member, key of each label).

    `by` names fields of extensions["SEARCH-01"], for example ("signal", "horizon") for one
    part per feature concept and horizon, or ("groups",) for mechanism groups. "sources" is the
    set of raw columns a member reads (signal and condition). Labels follow declared order.
    """
    keys, index = [], {}
    out = np.empty(len(specs), dtype=int)
    for i, e in enumerate(coordinates(specs)):
        e = {**e, "sources": sorted(set(e["signal"]) | ({e["condition"]} - {None}))}
        key = digest([e[f] for f in by])
        if key not in index:
            index[key] = len(keys)
            keys.append([e[f] for f in by])
        out[i] = index[key]
    return out, keys


def pull_order(m):
    """A fixed order over m members with the base (index 0) first and every prefix spread evenly
    over the rest (golden-ratio sequence). The same order serves an adaptive search and the
    fixed grid it is compared with, so they differ only in how pulls are allocated."""
    return np.argsort((np.arange(m) * 0.6180339887498949) % 1.0, kind="stable")


def arms(specs, by):
    """(arms, members per arm) matrix of member indices in pull order. Arms must be equal in
    size; successive halving and bandit allocation are not defined here for ragged partitions."""
    lab, keys = labels(specs, by)
    rows = [np.flatnonzero(lab == a) for a in range(len(keys))]
    if len({len(r) for r in rows}) != 1:
        raise SpaceError("arms differ in size")
    return np.array([r[pull_order(len(r))] for r in rows]), keys


def hierarchy(specs):
    """Source sets for hierarchical search: (set label per member, level of each set, child[s, p]
    true when set p is set s minus one source). Level is the number of raw columns read."""
    lab, keys = labels(specs, ("sources",))
    sets = [frozenset(k[0]) for k in keys]
    level = np.array([len(s) for s in sets])
    child = np.array([[p < s and len(p) == len(s) - 1 for p in sets] for s in sets])
    return lab, level, child
