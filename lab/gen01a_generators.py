"""GEN-01A: deterministic, enumerable generators of research spaces. Unprotected.

A research space is a JSON declaration: a generator name and its parameters. `members` turns
it into a fixed list of hypotheses (lab.gen01a_grammar) in a fixed order, `size` counts that
list without building it, and `describe` pins it by hash before any member has an outcome,
which is what full-space accounting needs (docs/lab/ADAPTIVE_SEARCH.md).

No generator multiplies indicators by parameters. The primitive generator instantiates the
mechanisms of the taxonomy: typed states of named concepts, short ladders, the horizons of the
mechanism's theme. The others grow a space one declared element at a time:

    mechanisms    taxonomy mechanisms; tier "core" (one member per binding) or "ladder"
    conditional   single states of a base space inside declared regimes (versus rest/outside)
    residual      single states of a base space after declared controls
    pairs         joint states of two single states whose quantities a mechanism links
    expand        the same steps applied only to admitted parents: hierarchical search
    union         several spaces, first occurrence kept

`closed: true` adds every simpler component of every member, so a complex hypothesis is never
in a space without the parts it is made of. Which parents are admitted to `expand` is data
supplied by a declared search procedure; no generator reads an outcome.
"""
import itertools
import math

from . import gen01a_grammar as G
from . import gen01a_taxonomy as T
from .canonical import digest

SPACE = "btc-lab/research-space/0"
GENERATOR = "lab.gen01a/1"
GENERATORS = {
    "mechanisms": ("ids", "themes", "tier"),
    "conditional": ("base", "regimes", "versus"),
    "residual": ("base", "controls"),
    "pairs": ("base", "links", "form"),
    "expand": ("base", "admitted", "steps"),
    "union": ("spaces",),
}
TIERS = ("core", "ladder")
LINKS = ("taxonomy", "cross_group", "all")
FORMS = ("joint", "agreement", "within")
MAX_MEMBERS = 1_000_000            # the administrative cap of lab.spaces, kept
_MEMO = {}


class SpaceError(ValueError):
    pass


def declare(space):
    """Validated copy of a declaration. Builds no member. Anything malformed is a SpaceError."""
    try:
        return _declare(space)
    except (TypeError, AttributeError, KeyError) as e:      # wrong types inside a declaration
        raise SpaceError(f"malformed declaration ({e!r})") from None


def _declare(space):
    if not isinstance(space, dict) or set(space) - {"space", "id", "generator", "params", "closed"} \
            or space.get("space") != SPACE or space.get("generator") not in GENERATORS:
        raise SpaceError(f"object with space {SPACE!r} and a generator from {sorted(GENERATORS)} required")
    p, g = space.get("params", {}), space["generator"]
    if not isinstance(p, dict) or set(p) - set(GENERATORS[g]) or not isinstance(space.get("id"), str) \
            or not G.NAME.match(space["id"]) or not isinstance(space.get("closed", False), bool):
        raise SpaceError(f"{g}: id, closed and params from {GENERATORS[g]} required")
    p = dict(p)
    if g == "mechanisms":
        ids, themes = p.get("ids"), p.get("themes")
        if p.setdefault("tier", "core") not in TIERS \
                or (ids is not None and not set(ids) <= set(T.BY_ID)) \
                or (themes is not None and not set(themes) <= set(T.THEMES)):
            raise SpaceError("mechanisms: unknown tier, mechanism id or theme")
    for key in ("base",) if "base" in GENERATORS[g] else ():
        p[key] = declare(p.get(key))
    if g == "conditional" and (not set(p.setdefault("regimes", sorted(T.REGIMES))) <= set(T.REGIMES)
                               or p.setdefault("versus", "rest") not in ("rest", "outside")):
        raise SpaceError("conditional: unknown regime or versus")
    if g == "residual" and not set(p.setdefault("controls", sorted(T.CONTROLS))) <= set(T.CONTROLS):
        raise SpaceError("residual: unknown control")
    if g == "pairs" and (p.setdefault("links", "taxonomy") not in LINKS
                         or p.setdefault("form", "joint") not in FORMS):
        raise SpaceError(f"pairs: links from {LINKS} and form from {FORMS} required")
    if g == "expand":
        steps, admitted = p.get("steps"), p.get("admitted")
        if not isinstance(steps, list) or not steps or not isinstance(admitted, list) \
                or any(not isinstance(a, str) or not G.HEX64.match(a) for a in admitted):
            raise SpaceError("expand: steps and a list of admitted structure ids required")
        p["admitted"] = sorted(set(admitted))
        p["steps"] = [declare({"space": SPACE, "id": space["id"], "generator": s.get("generator"),
                               "params": {**s.get("params", {}), "base": p["base"]}})
                      for s in steps if isinstance(s, dict)]
        if len(p["steps"]) != len(steps) or any(
                s["generator"] not in ("conditional", "residual", "pairs") for s in p["steps"]):
            raise SpaceError("expand: steps must be conditional, residual or pairs")
    if g == "union":
        if not isinstance(p.get("spaces"), list) or not p["spaces"]:
            raise SpaceError("union: a non-empty list of spaces required")
        p["spaces"] = [declare(s) for s in p["spaces"]]
    return {"space": SPACE, "id": space["id"], "generator": g, "params": p,
            "closed": space.get("closed", False)}


def space_hash(space):
    """Identity of the declaration: fixed before any member exists."""
    return digest(declare(space))


# -- the primitive generator ------------------------------------------------------------------
def _selected(p):
    return [m for m in T.MECHANISMS if (p.get("ids") is None or m["id"] in p["ids"])
            and (p.get("themes") is None or m["theme"] in p["themes"])]


def _axes(m, tier):
    """Independent choices of one mechanism: role options with their ladders, then horizon,
    lag and deferral schedule. Each axis is a list; a member is one pick from every axis."""
    full = tier == "ladder"
    axes = []
    for role in sorted(m["roles"]):
        picks = []
        for i, (_, state) in enumerate(m["roles"][role]):
            ladder = T.STATES[state.lstrip("!")]["ladder"]
            keys = sorted(ladder)
            for idx in itertools.product(*[range(len(ladder[k]) if full else 1) for k in keys]):
                picks.append((role, i, dict(zip(keys, idx))))
        axes.append(picks)
    horizons, lags = T.HORIZONS[m["horizons"]], m["lags"] or [0]
    offs = ("wait", "split") if m["target"] == "decision" else (None,)
    cut = lambda xs: list(xs) if full else list(xs)[:1]
    return axes + [cut(horizons), cut(lags), cut(offs)]


def _label(concept, state, chain, value):
    params = [f"{k}={v}" for t in chain for k, v in t.items() if k != "op"]
    if T.STATES[state.lstrip("!")]["ladder"].get("v"):
        params.append(f"v={value:g}")
    return f"{concept}:{state}" + (f"[{','.join(params)}]" if params else "")


def instantiate(mid, picks, horizon, lag=0, off=None, provenance=None):
    """One hypothesis document from a taxonomy mechanism.

    picks: {role: (option index, {ladder name: index})}. The hypothesis is two-sided: the
    narrative of the mechanism is not turned into an expectation.
    """
    m = T.BY_ID[mid]
    feats, atoms, labels, signal = [], {}, [], set()
    used = [m["when"]] if isinstance(m["when"], str) else m["when"][1:]
    for role in sorted(m["roles"]):
        i, level = picks[role]
        concept, state = m["roles"][role][i]
        chain, op, value = T.state_atom(concept, state, level)
        if lag and role in used:
            chain = chain + [{"op": "lag", "k": lag}]
        feats.append({"name": role, "concept": concept, "transforms": chain})
        atoms[role] = {"feature": role, "op": op, "value": value}
        labels.append(_label(concept, state, chain, value))
        if role in used:
            signal.add(T.CONCEPTS[concept]["quantity"])
    if isinstance(m["when"], str):
        when = atoms[m["when"]]
    elif m["when"][0] == "product":
        when = {"product": list(m["when"][1:]), "op": ">", "value": 0.0}
    else:
        when = {"all": [atoms[r] for r in m["when"][1:]]}
    rivals, codes = [], set(m["refuted_by"])
    for r in m["rivals"]:
        control = None
        c = T.CONTROLS.get(r["control"])
        if c and T.CONCEPTS[c["concept"]]["quantity"] not in signal:
            control = f"k_{r['control']}"
            if control not in {f["name"] for f in feats}:
                feats.append({"name": control, **c})
        rivals.append({"statement": r["statement"], "control": control})
    if not any(r["control"] for r in rivals):
        codes.discard("explained_by_controls")
    doc = {
        "grammar": G.GRAMMAR,
        "title": f"{mid} {' '.join(labels)}{f' lag{lag}' if lag else ''} h{horizon}"
                 f"{f' {off}' if off else ''}"[:200],
        "mechanism": {"ref": mid, "statement": m["claim"], "channel": m["channel"]},
        "features": feats, "when": when, "versus": m["versus"],
        "target": {"class": m["target"], "horizon": horizon},
        "expected": {"direction": "any"},
        "falsifier": {"statement": "Refuted if " + "; or ".join(
            T.REFUTERS[c] for c in sorted(codes)) + ".", "refuted_by": sorted(codes)},
        "rivals": rivals,
        "assumptions": ["Evidence ceiling: descriptive; too few independent episodes for a test."]
        if m["ceiling"] else [],
        "provenance": provenance or {"origin": "programmatic", "generator": GENERATOR}}
    if m["given"]:
        doc["given"] = atoms[m["given"]]
    if off:
        doc["decision"] = {"deadline": horizon, "off": off}
    return doc


def _mechanisms(p, prov):
    for m in _selected(p):
        for combo in itertools.product(*_axes(m, p["tier"])):
            *roles, horizon, lag, off = combo
            yield instantiate(m["id"], {r: (i, level) for r, i, level in roles}, horizon, lag,
                              off, prov)


# -- growing a space --------------------------------------------------------------------------
def _single(n):
    """True for a bare single state: the only kind of member the growing generators extend."""
    return n["given"] is None and n["versus"] == "rest" and n["decision"] is None \
        and "feature" in n["when"] and "value" in n["when"]


def _stem(n):
    """(signal feature, its quantity and group) of a single state."""
    f = next(f for f in n["features"] if f["name"] == n["when"]["feature"])
    c = T.CONCEPTS[f["concept"]]
    return f, c["quantity"], c["group"]


def _child(n, title, statement, codes=(), **changes):
    used = G._names(changes.get("when", n["when"]))
    h = {k: v for k, v in n.items() if k not in ("given", "decision")}
    h.update(title=title[:200], rivals=[], assumptions=[],
             data={k: v for k, v in n["data"].items() if k != "domains"},
             mechanism={**n["mechanism"], "statement": statement[:G.LIMITS["text"]]},
             expected={"direction": "any"},
             falsifier={"statement": n["falsifier"]["statement"],
                        "refuted_by": sorted(set(n["falsifier"]["refuted_by"]) - {
                            "explained_by_controls", "explained_by_components",
                            "same_outside_regime"} | set(codes))},
             provenance={**n["provenance"], "parents": [G.hypothesis_id(n)]})
    h.update(changes)
    h["features"] = [f for f in h["features"] if f["name"] in used or f["name"] in (
        "g", *h.get("controls", []))]
    return h


def _regimes(n, p):
    f, quantity, _ = _stem(n)
    for rid in p["regimes"]:
        concept, state = T.REGIMES[rid]
        if T.CONCEPTS[concept]["quantity"] == quantity:
            continue                                   # a state is not conditioned on itself
        chain, op, value = T.state_atom(concept, state)
        yield rid, {"name": "g", "concept": concept, "transforms": chain}, \
            {"feature": "g", "op": op, "value": value}


def _conditional(base, p):
    for n in filter(_single, base):
        for rid, feature, atom in _regimes(n, p):
            outside = p["versus"] == "outside"
            yield _child(
                n, f"{n['title']} | {rid}{' vs outside' if outside else ''}",
                (f"The relation differs inside and outside the regime {rid}: " if outside
                 else f"Inside the regime {rid}: ") + n["mechanism"]["statement"],
                ("same_outside_regime",) if outside else (),
                features=n["features"] + [feature], given=atom, versus=p["versus"])


def _controls(n, p):
    _, quantity, _ = _stem(n)
    return [cid for cid in p["controls"]
            if T.CONCEPTS[T.CONTROLS[cid]["concept"]]["quantity"] != quantity]


def _residual(base, p):
    for n in filter(_single, base):
        for cid in _controls(n, p):
            name = f"k_{cid}"
            feats = [f for f in n["features"] if f["name"] != name] + [{"name": name, **T.CONTROLS[cid]}]
            yield _child(n, f"{n['title']} after {cid}",
                         f"After removing {cid}: {n['mechanism']['statement']}",
                         ("explained_by_controls",), features=feats, versus="controls",
                         controls=[name])


def linked():
    """Pairs of economic quantities that some taxonomy mechanism sets side by side."""
    out = set()
    for m in T.MECHANISMS:
        qs = sorted({T.CONCEPTS[c]["quantity"] for options in m["roles"].values() for c, _ in options})
        out.update(itertools.combinations(qs, 2))
    return out


def _pairable(a, b, p, table):
    (_, qa, ga), (_, qb, gb) = _stem(a), _stem(b)
    if qa == qb or a["target"] != b["target"] or (
            p["form"] == "agreement" and (a["when"]["value"] or b["when"]["value"])):
        return False                 # sign agreement is defined for quantities centred on zero
    return p["links"] == "all" or (p["links"] == "cross_group" and ga != gb) \
        or (p["links"] == "taxonomy" and tuple(sorted((qa, qb))) in table)


def _pairs(base, p, anchor=None):
    """Two single states together. `joint`: both hold, against the rest. `agreement`: the sign
    of the product of two centred quantities. `within`: one state inside the other, both ways.
    Contract v1 can state the last two; a joint state needs a boolean position (CORE-02)."""
    singles, table = list(filter(_single, base)), linked()
    for i, a in enumerate(singles):
        for b in singles[i + 1:]:
            if not _pairable(a, b, p, table) or (
                    anchor is not None and not {G.structure_id(a), G.structure_id(b)} <= anchor):
                continue
            for x, y in ((a, b), (b, a)) if p["form"] == "within" else ((a, b),):
                fx, fy = _stem(x)[0], _stem(y)[0]
                if p["form"] == "within":
                    h = _child(x, f"{x['title']} | {y['title']}",
                               f"Inside the state ({y['title']}): {x['mechanism']['statement']}",
                               features=[{**fx, "name": "x"}, {**fy, "name": "g"}],
                               when={**x["when"], "feature": "x"}, given={**y["when"], "feature": "g"})
                else:
                    joint = p["form"] == "joint"
                    h = _child(
                        x, f"{x['title']} {'&' if joint else 'x'} {y['title']}",
                        ("The joint state carries more than either state alone: " if joint else
                         "The sign agreement of the two quantities carries more than either alone: ")
                        + f"({x['title']}) and ({y['title']}).", ("explained_by_components",),
                        features=[{**fx, "name": "a"}, {**fy, "name": "b"}],
                        when={"all": [{**x["when"], "feature": "a"}, {**y["when"], "feature": "b"}]}
                        if joint else {"product": ["a", "b"], "op": ">", "value": 0.0})
                h["mechanism"] = {**h["mechanism"], "ref": None, "channel": None}
                yield h


def _raw(u):
    """Every document a declaration emits, before validation and deduplication."""
    g, p = u["generator"], u["params"]
    prov = {"origin": "programmatic", "generator": GENERATOR, "taxonomy_sha256": T.export()["sha256"]}
    if g == "mechanisms":
        return _mechanisms(p, prov)
    if g == "union":
        return itertools.chain.from_iterable(members(s) for s in p["spaces"])
    base = members(p["base"])
    if g == "conditional":
        return _conditional(base, p)
    if g == "residual":
        return _residual(base, p)
    if g == "pairs":
        return _pairs(base, p)
    admitted = set(p["admitted"])
    kept = [n for n in base if G.structure_id(n) in admitted]
    return itertools.chain(kept, *[
        _pairs(base, s["params"], admitted) if s["generator"] == "pairs"
        else (_conditional if s["generator"] == "conditional" else _residual)(kept, s["params"])
        for s in p["steps"]])


def members(space):
    """Every member as a normalised hypothesis, in declared order, each structure once.

    A document a generator emits is validated like any other; one with a canonical issue is a
    defect of the generator and raises. With `closed`, the simpler components of every member
    follow it.
    """
    u = declare(space)
    key = digest(u)
    if key not in _MEMO:
        out, seen = [], set()

        def add(n):
            sid = G.structure_id(n)
            if sid not in seen:
                seen.add(sid)
                out.append(n)
                return True
            return False

        for doc in _raw(u):
            n = G.normalize(doc)
            issues = G.canonical(n)["issues"]
            if issues:
                raise SpaceError(f"{n['title']}: {issues}")
            if add(n) and u["closed"]:
                for a in G.ancestors(n):
                    add(a)
            if len(out) > MAX_MEMBERS:
                raise SpaceError(f"more than {MAX_MEMBERS} members")
        _MEMO[key] = out
    return list(_MEMO[key])


def size(space):
    """Number of documents the declaration emits, by arithmetic: no hypothesis is built.

    Exact for the documents emitted; `describe` reports how many distinct structures remain
    after deduplication and closure. For the primitive generator this is a closed form; a
    growing generator is counted from the single states of its base.
    """
    u = declare(space)
    g, p = u["generator"], u["params"]
    if g == "mechanisms":
        return sum(math.prod(len(a) for a in _axes(m, p["tier"])) for m in _selected(p))
    if g == "union":
        return sum(len(members(s)) for s in p["spaces"])
    base = members(p["base"])
    count = {
        "conditional": lambda b, q: sum(sum(1 for _ in _regimes(n, q)) for n in filter(_single, b)),
        "residual": lambda b, q: sum(len(_controls(n, q)) for n in filter(_single, b)),
    }
    if g in count:
        return count[g](base, p)
    table, singles = linked(), list(filter(_single, base))
    pairs = lambda xs, q: (2 if q["form"] == "within" else 1) * sum(
        _pairable(a, b, q, table) for i, a in enumerate(xs) for b in xs[i + 1:])
    if g == "pairs":
        return pairs(singles, p)
    admitted = set(p["admitted"])
    kept = [n for n in base if G.structure_id(n) in admitted]
    held = [n for n in singles if G.structure_id(n) in admitted]
    return len(kept) + sum(pairs(held, s["params"]) if s["generator"] == "pairs"
                           else count[s["generator"]](kept, s["params"]) for s in p["steps"])


def describe(space, binding=None):
    """What a record needs to pin a space, and what the space costs.

    Without a binding: declaration hash, sizes, distinct bets and mechanism keys, members by
    level and by theme. With a binding ({concept: column}) also how many members contract v1
    can express, what the others need, and the hash of the member computations in the form of
    `lab.spaces.describe`.
    """
    u = declare(space)
    ms = members(u)
    out = {"space": SPACE, "id": u["id"], "sha256": digest(u), "emitted": size(u), "size": len(ms),
           "members_sha256": digest([G.structure_id(n) for n in ms]),
           "bets": len({G.bet_id(n) for n in ms}),
           "mechanism_keys": len({G.mechanism_key(n) for n in ms}),
           "levels": _tally(G.complexity(n)["level"] for n in ms),
           "classes": _tally(n["target"]["class"] for n in ms),
           "themes": _tally(T.BY_ID[n["mechanism"]["ref"]]["theme"] if n["mechanism"]["ref"]
                            else "none" for n in ms)}
    if binding is not None:
        low = lowered(u, binding, "dataset", "family")
        out.update(specs=len(low["specs"]), status=low["status"], needs=low["needs"],
                   specs_sha256=low["members_sha256"])
    return out


def _tally(values):
    out = {}
    for v in values:
        out[str(v)] = out.get(str(v), 0) + 1
    return dict(sorted(out.items()))


def lowered(space, binding, dataset, family):
    """Contract-v1 specs of a space on one binding: each computation once, in member order.

    Returns {"specs", "status": {status: members}, "needs": {capability: members},
    "unbound": members whose concepts the binding lacks, "members_sha256"}. The hash covers the
    member computations (`lab.spec.compute_id`), as `lab.spaces.describe` does.
    """
    from .spec import compute_id
    specs, seen, status, needs, unbound = [], set(), {}, {}, 0
    for n in members(space):
        try:
            low = G.lower(n, binding, dataset, family)
        except G.LowerError:
            unbound += 1
            continue
        status[low["status"]] = status.get(low["status"], 0) + 1
        for need in low["needs"]:
            needs[need] = needs.get(need, 0) + 1
        for s in low["specs"]:
            cid = compute_id(s["spec"])
            if cid not in seen:
                seen.add(cid)
                specs.append(s["spec"])
    return {"specs": specs, "status": dict(sorted(status.items())), "needs": dict(sorted(needs.items())),
            "unbound": unbound, "members_sha256": digest([compute_id(s) for s in specs])}


def naive_product(concepts=len(T.CONCEPTS), windows=5, thresholds=5, horizons=5, chain=2):
    """Size of the unrestricted Cartesian product this design avoids, by formula.

    Every concept, every chain of up to `chain` registry transforms with `windows` values per
    windowed parameter, `thresholds` values on both sides, optionally conditioned on any other
    such state, at `horizons` horizons. An illustration of scale, not a space anyone declared.
    """
    steps = sum(windows if params else 1 for op, params in G.F.REGISTRY.items() if op != "clip")
    chains = sum(steps ** k for k in range(chain + 1))
    states = concepts * chains * thresholds * 2
    return {"transform_steps": steps, "chains": chains, "states": states,
            "single": states * horizons, "conditional": states * states * horizons,
            "pairs": states * (states - 1) // 2 * horizons}
