"""GEN-01A: deterministic, enumerable generators of research spaces. Unprotected.

A research space is a JSON declaration: a generator name and its parameters. `members` turns
it into a fixed list of hypotheses (lab.gen01a_grammar) in a fixed order, `size` counts that
list without building it, and `describe` pins it by hash before any member has an outcome,
which is what full-space accounting needs (docs/lab/ADAPTIVE_SEARCH.md).

No generator multiplies indicators by parameters. The primitive generator instantiates the
mechanisms of a taxonomy version: typed states of named concepts, short ladders, the horizons
of the mechanism's theme. The others grow a space one declared element at a time:

    mechanisms    taxonomy mechanisms; tier "core" (one member per binding) or "ladder"
    conditional   single states of a base space inside declared regimes (versus rest/outside)
    residual      single states of a base space after declared controls
    pairs         joint states of two single states whose quantities a mechanism links
    expand        the same steps applied only to admitted parents: hierarchical search
    union         several spaces, first occurrence kept

`closed: true` adds every simpler component of every member, so a complex hypothesis is never
in a space without the parts it is made of. Which parents are admitted to `expand` is data
supplied by a declared search procedure; no generator reads an outcome.

GEN-01B. A space is declared on one taxonomy version (`vocab`, by default the base). A member
is one computation: documents with the same exact structure are merged, and `attributions`
keeps every mechanism that was merged into a member, so that two explanations of one
computation are not reduced to the first. `describe` counts a space in every unit a
multiplicity account may be kept in; none of the counts is a number of independent tests.
"""
import itertools
import math

from . import gen01a_grammar as G
from . import gen01a_taxonomy as T
from .canonical import digest

SPACE = "btc-lab/research-space/0"
GENERATOR = "lab.gen01a/1"
GENERATORS = {
    "mechanisms": ("ids", "themes", "tier", "directions"),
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


def declare(space, vocab=None):
    """Validated copy of a declaration. Builds no member. Anything malformed is a SpaceError.

    A declaration on a later taxonomy version carries that version's hash under `taxonomy`;
    one on the base version does not, so GEN-01A declarations keep their hashes.
    """
    try:
        return _declare(space, vocab or T.vocabulary())
    except (TypeError, AttributeError, KeyError) as e:      # wrong types inside a declaration
        raise SpaceError(f"malformed declaration ({e!r})") from None


def _declare(space, vocab):
    keys = {"space", "id", "generator", "params", "closed", "taxonomy"}
    if not isinstance(space, dict) or set(space) - keys \
            or space.get("space") != SPACE or space.get("generator") not in GENERATORS:
        raise SpaceError(f"object with space {SPACE!r} and a generator from {sorted(GENERATORS)} required")
    if space.get("taxonomy", vocab.sha256) != vocab.sha256:
        raise SpaceError("the space was declared on another taxonomy version")
    p, g = space.get("params", {}), space["generator"]
    if not isinstance(p, dict) or set(p) - set(GENERATORS[g]) or not isinstance(space.get("id"), str) \
            or not G.NAME.match(space["id"]) or not isinstance(space.get("closed", False), bool):
        raise SpaceError(f"{g}: id, closed and params from {GENERATORS[g]} required")
    p = dict(p)
    if g == "mechanisms":
        ids, themes = p.get("ids"), p.get("themes")
        if p.setdefault("tier", "core") not in TIERS \
                or p.get("directions", "any") not in ("any", "declared") \
                or (ids is not None and not set(ids) <= set(vocab.by_id)) \
                or (themes is not None and not set(themes) <= set(T.THEMES)):
            raise SpaceError("mechanisms: unknown tier, directions, mechanism id or theme")
        if p.get("directions") == "any":
            del p["directions"]                 # the default is not written, so hashes are stable
    for key in ("base",) if "base" in GENERATORS[g] else ():
        p[key] = _declare(p.get(key), vocab)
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
        p["steps"] = [_declare({"space": SPACE, "id": space["id"], "generator": s.get("generator"),
                                "params": {**s.get("params", {}), "base": p["base"]}}, vocab)
                      for s in steps if isinstance(s, dict)]
        if len(p["steps"]) != len(steps) or any(
                s["generator"] not in ("conditional", "residual", "pairs") for s in p["steps"]):
            raise SpaceError("expand: steps must be conditional, residual or pairs")
    if g == "union":
        if not isinstance(p.get("spaces"), list) or not p["spaces"]:
            raise SpaceError("union: a non-empty list of spaces required")
        p["spaces"] = [_declare(s, vocab) for s in p["spaces"]]
    u = {"space": SPACE, "id": space["id"], "generator": g, "params": p,
         "closed": space.get("closed", False)}
    return u if vocab.parent is None else {**u, "taxonomy": vocab.sha256}


def space_hash(space, vocab=None):
    """Identity of the declaration: fixed before any member exists."""
    return digest(declare(space, vocab))


# -- the primitive generator ------------------------------------------------------------------
def _selected(p, vocab):
    return [m for m in vocab.mechanisms if (p.get("ids") is None or m["id"] in p["ids"])
            and (p.get("themes") is None or m["theme"] in p["themes"])]


def _axes(m, tier, vocab):
    """Independent choices of one mechanism: role options with their ladders, then horizon,
    lag and deferral schedule. Each axis is a list; a member is one pick from every axis."""
    full = tier == "ladder"
    axes = []
    for role in sorted(m["roles"]):
        picks = []
        for i, (_, state) in enumerate(m["roles"][role]):
            ladder = vocab.states[state.lstrip("!")]["ladder"]
            keys = sorted(ladder)
            for idx in itertools.product(*[range(len(ladder[k]) if full else 1) for k in keys]):
                picks.append((role, i, dict(zip(keys, idx))))
        axes.append(picks)
    horizons, lags = T.HORIZONS[m["horizons"]], m["lags"] or [0]
    offs = ("wait", "split") if m["target"] == "decision" else (None,)
    cut = lambda xs: list(xs) if full else list(xs)[:1]
    return axes + [cut(horizons), cut(lags), cut(offs)]


def _label(concept, state, chain, value, vocab):
    params = [f"{k}={v}" for t in chain for k, v in t.items() if k != "op"]
    if vocab.states[state.lstrip("!")]["ladder"].get("v"):
        params.append(f"v={value:g}")
    return f"{concept}:{state}" + (f"[{','.join(params)}]" if params else "")


def instantiate(mid, picks, horizon, lag=0, off=None, provenance=None, vocab=None, declared=False):
    """One hypothesis document from a taxonomy mechanism.

    picks: {role: (option index, {ladder name: index})}. The hypothesis is two-sided unless
    `declared`: the direction a mechanism records is then carried as its declared prediction.
    Either way nothing here decides how a direction is tested.
    """
    vocab = vocab or T.vocabulary()
    m = vocab.by_id[mid]
    feats, atoms, labels, signal = [], {}, [], set()
    used = [m["when"]] if isinstance(m["when"], str) else m["when"][1:]
    for role in sorted(m["roles"]):
        i, level = picks[role]
        concept, state = m["roles"][role][i]
        chain, op, value = T.state_atom(concept, state, level, vocab)
        if lag and role in used:
            chain = chain + [{"op": "lag", "k": lag}]
        feats.append({"name": role, "concept": concept, "transforms": chain})
        atoms[role] = {"feature": role, "op": op, "value": value}
        labels.append(_label(concept, state, chain, value, vocab))
        if role in used:
            signal.add(vocab[concept]["quantity"])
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
        if c and vocab[c["concept"]]["quantity"] not in signal:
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
        "expected": {"direction": m["narrative"] if declared and m["narrative"] else "any"},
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


def _mechanisms(p, prov, vocab):
    for m in _selected(p, vocab):
        for combo in itertools.product(*_axes(m, p["tier"], vocab)):
            *roles, horizon, lag, off = combo
            yield instantiate(m["id"], {r: (i, level) for r, i, level in roles}, horizon, lag,
                              off, prov, vocab, p.get("directions") == "declared")


# -- growing a space --------------------------------------------------------------------------
def _single(n):
    """True for a bare single state: the only kind of member the growing generators extend."""
    return n["given"] is None and n["versus"] == "rest" and n["decision"] is None \
        and "feature" in n["when"] and "value" in n["when"]


def _stem(n, vocab):
    """(signal feature, its quantity and group) of a single state."""
    f = next(f for f in n["features"] if f["name"] == n["when"]["feature"])
    c = vocab[f["concept"]]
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


def _regimes(n, p, vocab):
    f, quantity, _ = _stem(n, vocab)
    for rid in p["regimes"]:
        concept, state = T.REGIMES[rid]
        if vocab[concept]["quantity"] == quantity:
            continue                                   # a state is not conditioned on itself
        chain, op, value = T.state_atom(concept, state, None, vocab)
        yield rid, {"name": "g", "concept": concept, "transforms": chain}, \
            {"feature": "g", "op": op, "value": value}


def _conditional(base, p, vocab):
    for n in filter(_single, base):
        for rid, feature, atom in _regimes(n, p, vocab):
            outside = p["versus"] == "outside"
            yield _child(
                n, f"{n['title']} | {rid}{' vs outside' if outside else ''}",
                (f"The relation differs inside and outside the regime {rid}: " if outside
                 else f"Inside the regime {rid}: ") + n["mechanism"]["statement"],
                ("same_outside_regime",) if outside else (),
                features=n["features"] + [feature], given=atom, versus=p["versus"])


def _controls(n, p, vocab):
    _, quantity, _ = _stem(n, vocab)
    return [cid for cid in p["controls"]
            if vocab[T.CONTROLS[cid]["concept"]]["quantity"] != quantity]


def _residual(base, p, vocab):
    for n in filter(_single, base):
        for cid in _controls(n, p, vocab):
            name = f"k_{cid}"
            feats = [f for f in n["features"] if f["name"] != name] + [{"name": name, **T.CONTROLS[cid]}]
            yield _child(n, f"{n['title']} after {cid}",
                         f"After removing {cid}: {n['mechanism']['statement']}",
                         ("explained_by_controls",), features=feats, versus="controls",
                         controls=[name])


def linked(vocab=None):
    """Pairs of economic quantities that some taxonomy mechanism sets side by side."""
    vocab, out = vocab or T.vocabulary(), set()
    for m in vocab.mechanisms:
        qs = sorted({vocab[c]["quantity"] for options in m["roles"].values() for c, _ in options})
        out.update(itertools.combinations(qs, 2))
    return out


def _pairable(a, b, p, table, vocab):
    (_, qa, ga), (_, qb, gb) = _stem(a, vocab), _stem(b, vocab)
    if qa == qb or a["target"] != b["target"] or (
            p["form"] == "agreement" and (a["when"]["value"] or b["when"]["value"])):
        return False                 # sign agreement is defined for quantities centred on zero
    return p["links"] == "all" or (p["links"] == "cross_group" and ga != gb) \
        or (p["links"] == "taxonomy" and tuple(sorted((qa, qb))) in table)


def _pairs(base, p, vocab, anchor=None):
    """Two single states together. `joint`: both hold, against the rest. `agreement`: the sign
    of the product of two centred quantities. `within`: one state inside the other, both ways.
    Contract v1 can state the last two; a joint state needs a boolean position (CORE-02)."""
    singles, table = list(filter(_single, base)), linked(vocab)
    for i, a in enumerate(singles):
        for b in singles[i + 1:]:
            if not _pairable(a, b, p, table, vocab) or (anchor is not None and not {
                    G.structure_id(a, vocab), G.structure_id(b, vocab)} <= anchor):
                continue
            for x, y in ((a, b), (b, a)) if p["form"] == "within" else ((a, b),):
                fx, fy = _stem(x, vocab)[0], _stem(y, vocab)[0]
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


def _raw(u, vocab=None):
    """Every document a declaration emits, before validation and deduplication."""
    vocab = vocab or T.vocabulary()
    g, p = u["generator"], u["params"]
    prov = {"origin": "programmatic", "generator": GENERATOR, "taxonomy_sha256": vocab.sha256}
    if g == "mechanisms":
        return _mechanisms(p, prov, vocab)
    if g == "union":
        return itertools.chain.from_iterable(members(s, vocab) for s in p["spaces"])
    base = members(p["base"], vocab)
    if g == "conditional":
        return _conditional(base, p, vocab)
    if g == "residual":
        return _residual(base, p, vocab)
    if g == "pairs":
        return _pairs(base, p, vocab)
    admitted = set(p["admitted"])
    kept = [n for n in base if G.structure_id(n, vocab) in admitted]
    return itertools.chain(kept, *[
        _pairs(base, s["params"], vocab, admitted) if s["generator"] == "pairs"
        else (_conditional if s["generator"] == "conditional" else _residual)(kept, s["params"], vocab)
        for s in p["steps"]])


def _built(space, vocab):
    vocab = vocab or T.vocabulary()
    u = declare(space, vocab)
    key = digest([u, vocab.sha256, sorted(vocab.pending)])
    if key not in _MEMO:
        out, seen, merged = [], {}, {}

        def add(n, how):
            sid = G.structure_id(n, vocab)
            merged.setdefault(sid, []).append({"mechanism": n["mechanism"]["ref"], "via": how,
                                               "direction": n["expected"]["direction"],
                                               "title": n["title"]})
            if sid in seen:
                return False
            seen[sid] = len(out)
            out.append(n)
            return True

        for doc in _raw(u, vocab):
            n = G.normalize(doc, vocab)
            issues = G.canonical(n, vocab)["issues"]
            if issues:
                raise SpaceError(f"{n['title']}: {issues}")
            if add(n, "emitted") and u["closed"]:
                for a in G.ancestors(n, vocab):
                    add(a, "component")
            if len(out) > MAX_MEMBERS:
                raise SpaceError(f"more than {MAX_MEMBERS} members")
        _MEMO[key] = (out, merged)
    return _MEMO[key]


def members(space, vocab=None):
    """Every member as a normalised hypothesis, in declared order, each computation once.

    A document a generator emits is validated like any other; one with a canonical issue is a
    defect of the generator and raises. With `closed`, the simpler components of every member
    follow it. Documents with one exact structure are one member; see `attributions`.
    """
    return list(_built(space, vocab)[0])


def attributions(space, vocab=None):
    """{structure id: [{"mechanism", "via", "direction", "title"}, ...]} for every document that
    was merged into a member, the member's own first. More than one entry means the space
    reached one computation by several routes: explanations to tell apart, not extra tests."""
    return {k: list(v) for k, v in _built(space, vocab)[1].items()}


def size(space, vocab=None):
    """Number of documents the declaration emits, by arithmetic: no hypothesis is built.

    Exact for the documents emitted; `describe` reports how many distinct structures remain
    after deduplication and closure. For the primitive generator this is a closed form; a
    growing generator is counted from the single states of its base.
    """
    vocab = vocab or T.vocabulary()
    u = declare(space, vocab)
    g, p = u["generator"], u["params"]
    if g == "mechanisms":
        return sum(math.prod(len(a) for a in _axes(m, p["tier"], vocab)) for m in _selected(p, vocab))
    if g == "union":
        return sum(len(members(s, vocab)) for s in p["spaces"])
    base = members(p["base"], vocab)
    count = {
        "conditional": lambda b, q: sum(sum(1 for _ in _regimes(n, q, vocab)) for n in filter(_single, b)),
        "residual": lambda b, q: sum(len(_controls(n, q, vocab)) for n in filter(_single, b)),
    }
    if g in count:
        return count[g](base, p)
    table, singles = linked(vocab), list(filter(_single, base))
    pairs = lambda xs, q: (2 if q["form"] == "within" else 1) * sum(
        _pairable(a, b, q, table, vocab) for i, a in enumerate(xs) for b in xs[i + 1:])
    if g == "pairs":
        return pairs(singles, p)
    admitted = set(p["admitted"])
    kept = [n for n in base if G.structure_id(n, vocab) in admitted]
    held = [n for n in singles if G.structure_id(n, vocab) in admitted]
    return len(kept) + sum(pairs(held, s["params"]) if s["generator"] == "pairs"
                           else count[s["generator"]](kept, s["params"]) for s in p["steps"])


def units(ms, vocab=None):
    """A list of hypotheses counted in every unit a multiplicity account may be kept in.

    computations: exact structures (what is computed). claims: predictions staked on them.
    tie_classes: structures that differ only on ties, rounding or constant windows.
    contrasts: a state and its complement counted once. forms: constructions, free of numbers.
    bets: economic quantities against a target. mechanism_keys: mechanism groups against a
    target class. Which unit an adjustment is charged on is for the accepted inference and
    SEARCH-01 to decide; no count here is a number of independent tests.
    """
    count = lambda fn: len({fn(n) for n in ms})
    return {"declarations": len(ms),
            "claims": count(lambda n: G.claim_id(n, vocab)),
            "computations": count(lambda n: G.structure_id(n, vocab)),
            "tie_classes": count(lambda n: G.structure_id(n, vocab, "ties")),
            "contrasts": count(lambda n: G.structure_id(n, vocab, "mirror")),
            "forms": count(lambda n: (G.form_id(n, vocab), n["target"]["horizon"])),
            "bets": count(lambda n: G.bet_id(n, vocab)),
            "mechanism_keys": count(lambda n: G.mechanism_key(n, vocab))}


def describe(space, binding=None, vocab=None):
    """What a record needs to pin a space, and what the space costs.

    Without a binding: declaration hash, sizes, the counts of `units`, members by level and by
    theme, and how many members were reached by more than one route. With a binding
    ({concept: column}) also how many members contract v1 can express, what the others need,
    and the hash of the member computations in the form of `lab.spaces.describe`.
    """
    vocab = vocab or T.vocabulary()
    u = declare(space, vocab)
    ms, merged = _built(u, vocab)
    out = {"space": SPACE, "id": u["id"], "sha256": digest(u), "taxonomy": vocab.sha256,
           "emitted": size(u, vocab), "size": len(ms),
           "members_sha256": digest([G.structure_id(n, vocab) for n in ms]),
           **{k: v for k, v in units(ms, vocab).items() if k not in ("declarations", "computations")},
           "several_routes": sum(len(v) > 1 for v in merged.values()),
           "levels": _tally(G.complexity(n, vocab)["level"] for n in ms),
           "classes": _tally(n["target"]["class"] for n in ms),
           "themes": _tally(vocab.by_id[n["mechanism"]["ref"]]["theme"] if n["mechanism"]["ref"]
                            else "none" for n in ms)}
    if binding is not None:
        low = lowered(u, binding, "dataset", "family", vocab)
        out.update(specs=len(low["specs"]), status=low["status"], needs=low["needs"],
                   unbound=low["unbound"], specs_sha256=low["members_sha256"])
    return out


def _tally(values):
    out = {}
    for v in values:
        out[str(v)] = out.get(str(v), 0) + 1
    return dict(sorted(out.items()))


def lowered(space, binding, dataset, family, vocab=None):
    """Contract-v1 specs of a space on one binding: each computation once, in member order.

    Returns {"specs", "status": {status: members}, "needs": {capability: members},
    "unbound": members whose concepts the binding lacks, "members_sha256"}. The hash covers the
    member computations (`lab.spec.compute_id`), as `lab.spaces.describe` does.
    """
    from .spec import compute_id
    specs, seen, status, needs, unbound = [], set(), {}, {}, 0
    for n in members(space, vocab):
        try:
            low = G.lower(n, binding, dataset, family, vocab)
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
