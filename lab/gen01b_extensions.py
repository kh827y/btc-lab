"""GEN-01B: proposing, approving and versioning extensions of the taxonomy. Unprotected.

The vocabulary a hypothesis may use is closed (lab.gen01a_taxonomy). This module is how it
grows without ever being open. Five things are kept apart:

    proposal      an inert declaration of a new concept, state, mechanism or operator.
                  `review` validates it and reports what it would add. Nothing is approved.
    approval      a record made by a person (owner or coordinator) for the exact hash of an
                  item, kept in a registry file that changes only through reviewed commits.
    versioning    `load` rebuilds a taxonomy version from the base and the registry, checking
                  every link. A version is its parent plus items; nothing is changed or removed,
                  so every earlier hypothesis keeps its meaning and its identifiers.
    data binding  a concept is a name for a quantity, not a column. Which column, if any,
                  carries it in a dataset is a separate statement (lab.gen01a_grammar.lower).
    eligibility   `status` says why a hypothesis can or cannot be executed now: invalid,
                  unapproved, missing data, unsupported by the engine, or executable.

What a proposal can contain is itself closed. A derived concept is a registry transform chain
on one concept, or one of three fixed combinators (`sub`, `mul`, `ratio`) of two such chains.
An operator can be asked for by name and prose; approving the name makes it nameable and never
makes it executable, because only reviewed code in lab.features does that. There is no field
for code, a file, a URL or a formula in free text, and none of the text is ever interpreted.

Every concept, state and operator of a pack must be used by a mechanism of the same pack: a
quantity enters with a falsifiable claim about it or not at all, and a mechanism is bounded in
the number of members it can add.
"""
import itertools
import json
import re
from pathlib import Path

from . import features as F
from . import gen01a_generators as S
from . import gen01a_grammar as G
from . import gen01a_taxonomy as T
from .canonical import digest

EXTENSION = "btc-lab/taxonomy-extension/0"
REGISTRY = "btc-lab/taxonomy-registry/0"
OFFICIAL = Path(__file__).with_name("gen01b_registry.json")
TYPES = ("operator", "concept", "state", "mechanism")           # also the order of review
APPROVERS = ("owner", "coordinator")
CADENCES = ("1D", "1W", "1M", "event")
COMBINATORS = tuple(G.COMBINE)
LIMITS = {"items": 24, "roles": 3, "options": 4, "ladder": 3, "ladder_names": 2, "lags": 2,
          "members": 64, "bytes": 200_000, "depth": 12}
STATUS = ("invalid", "unapproved", "missing_data", "unsupported", "partial", "executable")
NAME = re.compile(r"[a-z][a-z0-9_]{2,31}\Z")
PARAM = re.compile(r"[a-z][a-z0-9_]{0,15}\Z")
MECHANISM = re.compile(r"[A-Z]{2,4}-[0-9]{1,3}\Z")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
_M = ("id", "theme", "relations", "target", "horizons", "roles", "when", "given", "versus",
      "narrative", "claim", "channel", "rivals", "refuted_by", "ceiling", "lags")


class RegistryError(ValueError):
    pass


# -- strict JSON ------------------------------------------------------------------------------
def _pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"repeated key {k!r}")
        out[k] = v
    return out


def _refuse(token):
    raise ValueError(f"non-finite number {token}")


def _depth(obj, limit, level=1):
    if level > limit:
        raise ValueError("nesting too deep")
    for v in obj.values() if isinstance(obj, dict) else obj if isinstance(obj, list) else ():
        _depth(v, limit, level + 1)


def strict_json(text, max_bytes=LIMITS["bytes"], max_depth=LIMITS["depth"]):
    """(object, None) or (None, reason). Size and depth are bounded; repeated keys and
    non-finite numbers are refused; one enclosing code fence is tolerated."""
    if not isinstance(text, str) or len(text.encode("utf-8", "replace")) > max_bytes:
        return None, f"text of at most {max_bytes} bytes required"
    body = text.strip()
    if body.startswith("```") and body.endswith("```") and body.count("```") == 2:
        body = body[3:-3].removeprefix("json").strip()
    try:
        obj = json.loads(body, object_pairs_hook=_pairs, parse_constant=_refuse)
        _depth(obj, max_depth)
    except (ValueError, RecursionError) as e:
        return None, f"not acceptable JSON ({e})"
    return obj, None


# -- items ------------------------------------------------------------------------------------
def _new(v, name, taken, pattern=NAME):
    if not isinstance(name, str) or not pattern.match(name) or name in taken:
        v.err("x.id", "an identifier that is not in use is required: an extension adds, it does "
                      "not redefine")
        return None
    return name


def _operator(v, raw, vocab):
    r = v.obj(raw, "x", ("type", "id", "params", "definition", "causal", "rationale"),
              ("id", "params", "definition", "causal", "rationale"))
    params, spec = r.get("params"), {}
    if not isinstance(params, dict) or len(params) > 2:
        v.err("x.params", "object of at most two integer parameters required")
        params = {}
    for key in sorted(params):
        b = params[key]
        if not PARAM.match(str(key)) or not isinstance(b, list) or len(b) != 2 \
                or any(isinstance(x, bool) or not isinstance(x, int) for x in b) \
                or not 0 <= b[0] <= b[1] <= F.MAX_WINDOW:
            v.err(f"x.params.{key}", f"[low, high] with 0 <= low <= high <= {F.MAX_WINDOW} required")
        else:
            spec[key] = [b[0], b[1]]
    if r.get("causal") is not True:
        v.err("x.causal", "lookahead: an operator may read no value after the bar it is computed for")
    return {"type": "operator", "id": _new(v, r.get("id"), G._ops(vocab)), "params": spec, "causal": True,
            "definition": v.text(r.get("definition"), "x.definition"),
            "rationale": v.text(r.get("rationale"), "x.rationale")}


def _leaf(v, raw, path, vocab):
    r = v.obj(raw, path, ("concept", "transforms"), ("concept",))
    c = r.get("concept")
    if not isinstance(c, str) or c not in vocab:
        v.err(path + ".concept", "unknown concept: the vocabulary is closed")
        c = None
    elif "op" in (vocab[c]["derive"] or {}):
        v.err(path + ".concept", "a definition may not build on a two-input feature")
    chain = G._transforms(v, r.get("transforms", []), path + ".transforms", G._ops(vocab))
    return {"concept": c, "transforms": G.simplify_chain(chain)[0] if c else chain}


def _concept(v, raw, vocab):
    r = v.obj(raw, "x", ("type", "id", "domain", "kind", "signed", "quantity", "cadence",
                         "definition", "unit", "derive", "data", "rationale"),
              ("id", "domain", "kind", "signed", "definition", "unit", "rationale"))
    name, derive, data = _new(v, r.get("id"), vocab), r.get("derive"), None
    if not isinstance(r.get("signed"), bool):
        v.err("x.signed", "true or false required")
    quantity = r.get("quantity", name)
    if not isinstance(quantity, str) or not NAME.match(quantity):
        v.err("x.quantity", "identifier of the economic quantity required")
    if derive is None:
        d = v.obj(r.get("data"), "x.data", ("measurement", "availability"),
                  ("measurement", "availability"))
        data = {"measurement": v.text(d.get("measurement"), "x.data.measurement"),
                "availability": v.text(d.get("availability"), "x.data.availability")}
    elif r.get("data") is not None:
        v.err("x.data", "a derived concept has a definition instead of a source")
    elif isinstance(derive, dict) and "from" in derive:
        d = v.obj(derive, "x.derive", ("from", "transforms"), ("from", "transforms"))
        leaf = _leaf(v, {"concept": d.get("from"), "transforms": d.get("transforms")}, "x.derive", vocab)
        if not leaf["transforms"]:
            v.err("x.derive", "a definition without a transform is another name for its input")
        derive = {"from": leaf["concept"], "transforms": leaf["transforms"]}
    else:
        d = v.obj(derive, "x.derive", ("op", "args"), ("op", "args"))
        args = d.get("args") if isinstance(d.get("args"), list) and len(d.get("args")) == 2 else None
        if args is None or v.choice(d.get("op"), "x.derive.op", COMBINATORS) is None:
            v.err("x.derive", f"one of {list(COMBINATORS)} of exactly two inputs required")
            args = []
        leaves = [_leaf(v, a, f"x.derive.args[{i}]", vocab) for i, a in enumerate(args)]
        if len(leaves) == 2 and leaves[0] == leaves[1]:
            v.err("x.derive", "degenerate: both inputs are the same series")
        derive = {"op": d.get("op"), "args": sorted(leaves, key=digest) if d.get("op") == "mul" else leaves}
    return {"type": "concept", "id": name, "domain": v.choice(r.get("domain"), "x.domain", tuple(T.DOMAINS)),
            "kind": v.choice(r.get("kind"), "x.kind", tuple(T.KINDS)), "signed": r.get("signed"),
            "quantity": quantity, "cadence": v.choice(r.get("cadence", "1D"), "x.cadence", CADENCES),
            "definition": v.text(r.get("definition"), "x.definition"),
            "unit": v.text(r.get("unit"), "x.unit", 80), "derive": derive, "data": data,
            "rationale": v.text(r.get("rationale"), "x.rationale")}


def _state(v, raw, vocab):
    r = v.obj(raw, "x", ("type", "id", "kinds", "chain", "op", "value", "ladder", "signed_only",
                         "meaning", "rationale"),
              ("id", "kinds", "chain", "op", "value", "meaning", "rationale"))
    kinds, ladder, chain = r.get("kinds"), r.get("ladder", {}), r.get("chain")
    if not isinstance(kinds, list) or not kinds or not set(map(str, kinds)) <= set(T.KINDS):
        v.err("x.kinds", f"non-empty list from {sorted(T.KINDS)} required")
        kinds = []
    if not isinstance(ladder, dict) or len(ladder) > LIMITS["ladder_names"] or any(
            not PARAM.match(str(k)) or not isinstance(x, list) or not 1 <= len(x) <= LIMITS["ladder"]
            or len(set(map(repr, x))) != len(x)
            or any(isinstance(y, bool) or not isinstance(y, (int, float)) or not -1e12 <= y <= 1e12 for y in x)
            for k, x in ladder.items()):
        v.err("x.ladder", f"at most {LIMITS['ladder_names']} names, each with 1..{LIMITS['ladder']} "
                          "distinct numbers, most plausible first")
        ladder = {}
    steps, used = [], set()
    for i, step in enumerate(v.items(chain, "x.chain", G.LIMITS["transforms"])):
        if not isinstance(step, list) or len(step) != 2 or not isinstance(step[0], str) \
                or not isinstance(step[1], dict):
            v.err(f"x.chain[{i}]", "[operator, {parameter: number or ladder name}] required")
            continue
        used |= {x for x in step[1].values() if isinstance(x, str)}
        steps.append([step[0], dict(step[1])])
    value = r.get("value")
    used |= {value} if isinstance(value, str) else set()
    if used != set(ladder):
        v.err("x.ladder", "every ladder name must be used, and every name used must have a ladder")
    op = v.choice(r.get("op"), "x.op", (">", "<"))
    for combo in itertools.product(*[[(k, x) for x in ladder[k]] for k in sorted(ladder)]) \
            if used == set(ladder) and op else ():
        pick = dict(combo)
        fill = lambda x: pick[x] if isinstance(x, str) else x
        made = G._transforms(v, [{"op": o, **{k: fill(x) for k, x in p.items()}} for o, p in steps],
                             "x.chain", G._ops(vocab))
        number = v.number(fill(value), "x.value")
        body, _ = G._lagless(G.simplify_chain(made)[0])
        if number is not None and G._constant(body[-1] if body else {}, op, number):
            v.err("x", "the state is always or never true")
    return {"type": "state", "id": _new(v, r.get("id"), vocab.states), "kinds": sorted(set(kinds)),
            "chain": steps, "op": op, "value": value, "ladder": {k: list(x) for k, x in sorted(ladder.items())},
            "signed_only": r.get("signed_only", False) is True,
            "meaning": v.text(r.get("meaning"), "x.meaning"),
            "rationale": v.text(r.get("rationale"), "x.rationale")}


def _mechanism(v, raw, vocab):
    r = v.obj(raw, "x", ("type", "rationale") + _M,
              ("id", "theme", "relations", "target", "horizons", "roles", "when", "narrative",
               "claim", "channel", "rivals", "refuted_by", "rationale"))
    roles, when, lags = r.get("roles"), r.get("when"), r.get("lags", [])
    pair = lambda o: isinstance(o, list) and len(o) == 2 and all(isinstance(x, str) for x in o)
    if not isinstance(roles, dict) or not 1 <= len(roles) <= LIMITS["roles"] or any(
            not PARAM.match(str(k)) or not isinstance(o, list) or not 1 <= len(o) <= LIMITS["options"]
            or not all(pair(x) for x in o) for k, o in roles.items()):
        v.err("x.roles", f"1..{LIMITS['roles']} roles, each with 1..{LIMITS['options']} "
                         "[concept, state] options required")
        roles = {}
    if not (isinstance(when, str) or (isinstance(when, list) and len(when) >= 3 and when[0] in (
            "all", "product") and all(isinstance(x, str) for x in when)
            and (when[0] == "all" or len(when) == 3))):
        v.err("x.when", "a role, [\"all\", role, role, ...] or [\"product\", role, role] required")
        when = ""
    if not isinstance(lags, list) or len(lags) > LIMITS["lags"] or any(
            isinstance(k, bool) or not isinstance(k, int) or not 1 <= k <= 365 for k in lags):
        v.err("x.lags", f"at most {LIMITS['lags']} lags of 1..365 bars required")
        lags = []
    rivals = []
    for i, x in enumerate(v.items(r.get("rivals"), "x.rivals", G.LIMITS["rivals"], 1)):
        x = v.obj(x, f"x.rivals[{i}]", ("statement", "control"), ("statement",))
        rivals.append({"statement": v.text(x.get("statement"), f"x.rivals[{i}].statement"),
                       "control": x.get("control") if isinstance(x.get("control"), str) else None})
    strs = lambda x: [y for y in x if isinstance(y, str)] if isinstance(x, list) else []
    m = {"id": _new(v, r.get("id"), vocab.by_id, MECHANISM), "theme": r.get("theme"),
         "relations": strs(r.get("relations")), "target": r.get("target"), "horizons": r.get("horizons"),
         "roles": {k: [list(o) for o in x] for k, x in sorted(roles.items())}, "when": when,
         "given": r.get("given") if isinstance(r.get("given"), str) else None,
         "versus": r.get("versus", "rest"), "narrative": r.get("narrative"),
         "claim": v.text(r.get("claim"), "x.claim"), "channel": v.text(r.get("channel"), "x.channel"),
         "rivals": rivals, "refuted_by": sorted(set(strs(r.get("refuted_by")))),
         "ceiling": v.choice(r.get("ceiling"), "x.ceiling", (None, "descriptive")), "lags": lags}
    if any(not isinstance(m[k], str) for k in ("theme", "target", "horizons", "versus")) \
            or not m["refuted_by"] or (m["narrative"] is not None and not isinstance(m["narrative"], str)):
        v.err("x", "theme, target, horizons, versus, narrative and refuted_by are required")
    if v.e:
        return {"type": "mechanism", **m, "rationale": None}
    v.e += [f"x: {p}" for p in T.problems(m, vocab)]
    if not v.e:
        trial = T.Vocab(vocab, vocab.states, vocab.mechanisms + [m], vocab.ops, "trial",
                        vocab.sha256, vocab.pending)
        made = list(itertools.islice(itertools.product(*S._axes(m, "ladder", trial)), LIMITS["members"] + 1))
        if len(made) > LIMITS["members"]:
            v.err("x", f"more than {LIMITS['members']} members: shorten the options or the ladders")
        for *picks, horizon, lag, off in made[:LIMITS["members"]]:
            doc = S.instantiate(m["id"], {k: (i, level) for k, i, level in picks}, horizon, lag, off,
                                None, trial)
            n, errors = G.validate(doc, trial)
            errors = errors or G.canonical(n, trial)["issues"] or [
                f"over the complexity budget in {x}" for x in G.complexity(n, trial)["over"]]
            if errors:
                v.err("x", f"member '{doc['title']}' is not a research question: {errors[0]}")
                break
    return {"type": "mechanism", **m, "rationale": v.text(r.get("rationale"), "x.rationale")}


_CHECK = {"operator": _operator, "concept": _concept, "state": _state, "mechanism": _mechanism}


def item_id(item):
    """Identity of a normalised item: what an approval refers to."""
    return digest(item)


def extend(vocab, items, pending=False):
    """A new taxonomy version: `vocab` plus normalised items. Nothing in `vocab` changes.

    The identity covers the parent, the items and whether they are approved, so a proposed
    version can never be mistaken for the approved version with the same content. Items are
    added in the order of their type and identifier, so one set of items gives one version
    whatever order it was written in.
    """
    concepts, states, ops = dict(vocab), dict(vocab.states), dict(vocab.ops)
    mechanisms = list(vocab.mechanisms)
    for x in sorted(items, key=lambda x: (TYPES.index(x["type"]), x["id"])):
        if x["type"] == "concept":
            concepts[x["id"]] = {**{k: x[k] for k in T.FIELDS if k != "group"},
                                 "group": T.DOMAINS[x["domain"]]}
        elif x["type"] == "state":
            states[x["id"]] = {"kinds": tuple(x["kinds"]), "chain": x["chain"], "op": x["op"],
                               "value": x["value"], "signed_only": x["signed_only"],
                               "ladder": {k: tuple(val) for k, val in x["ladder"].items()},
                               "meaning": x["meaning"]}
        elif x["type"] == "mechanism":
            mechanisms.append({k: x[k] for k in _M})
        else:
            ops[x["id"]] = tuple((k, int, lo, hi) for k, (lo, hi) in sorted(x["params"].items()))
    sha = digest({"parent": vocab.sha256, "items": sorted(item_id(x) for x in items),
                  "state": "proposed" if pending else "approved"})
    waiting = set(vocab.pending) | ({x["id"] for x in items} if pending else set())
    return T.Vocab(concepts, states, mechanisms, ops, sha, vocab.sha256, waiting)


def _uses(items, vocab):
    """(type, id) of the concepts, states and operators that the mechanisms among `items` rest
    on. GEN-01C (C38): typed, because a concept, a state and an operator may share a name, and
    a concept called like an operator in use is not thereby in use."""
    used = set()

    def walk(concept):
        used.add(("concept", concept))
        d = vocab[concept]["derive"] or {}
        for leaf in d.get("args", [d] if d else []):
            used.update(("operator", t["op"]) for t in leaf["transforms"])
            walk(leaf.get("concept", leaf.get("from")))
    for m in (x for x in items if x["type"] == "mechanism"):
        for concept, state in (o for options in m["roles"].values() for o in options):
            used.add(("state", state.lstrip("!")))
            used.update(("operator", step[0]) for step in vocab.states[state.lstrip("!")]["chain"])
            walk(concept)
    return used


def _order(items):
    """Sort key of the order of review: by type, then a concept after the concepts of the pack
    it is defined on, then by content. Position is the last resort, between identical items
    only, so the review of a pack does not depend on how it is ordered."""
    inputs = {}
    for x in items:
        d = x.get("derive") if isinstance(x, dict) and x.get("type") == "concept" else None
        d = d if isinstance(d, dict) else {}
        leaves = d.get("args") if isinstance(d.get("args"), list) else [{"concept": d.get("from")}]
        # GEN-01C (C33): only a name can be an input; a list or an object there is malformed
        # and is refused by the check of the item, not by an exception here.
        names = {c for c in (leaf.get("concept") for leaf in leaves if isinstance(leaf, dict))
                 if isinstance(c, str)}
        if isinstance(x, dict) and isinstance(x.get("id"), str):
            inputs.setdefault(x["id"], set()).update(names)

    def depth(name, seen=()):
        if name not in inputs or name in seen:       # not of this pack, or a cycle: no order helps
            return 0
        return 1 + max((depth(c, seen + (name,)) for c in inputs[name]), default=0)

    def content(x):
        try:
            return digest(x)
        except (TypeError, ValueError, RecursionError):
            return ""
    return lambda i: (TYPES.index(items[i]["type"]) if isinstance(items[i], dict)
                      and items[i].get("type") in TYPES else len(TYPES),
                      depth(items[i].get("id")) if isinstance(items[i], dict)
                      and isinstance(items[i].get("id"), str) else 0, content(items[i]), i)


def review(items, vocab=None, rejected=()):
    """Review proposed extension items against a taxonomy version. Nothing is approved here.

    Returns {"extension", "parent", "items", "vocab", "sha256"}. Each item record has "status"
    ("valid", "invalid", "duplicate" or "rejected_before"), "reasons", the normalised "item" and
    its "sha256" when it is well formed. `vocab` is the version the valid items would give,
    with every one of them pending: hypotheses can be written against it and none can be
    executed. Items are reviewed operators first, then concepts, states and mechanisms, so the
    order of a pack does not matter.
    """
    vocab = vocab or T.vocabulary()
    out = {"extension": EXTENSION, "parent": vocab.sha256, "items": [], "vocab": vocab, "sha256": None}
    if not isinstance(items, list) or len(items) > LIMITS["items"]:
        out["items"] = [{"index": None, "status": "invalid", "type": None, "id": None,
                         "reasons": [f"a list of at most {LIMITS['items']} items required"]}]
        return out
    records, working, order = [None] * len(items), vocab, []
    rank = _order(items)
    for i in sorted(range(len(items)), key=rank):
        raw, v = items[i], G._V()
        kind = raw.get("type") if isinstance(raw, dict) else None
        rec = {"index": i, "type": kind if kind in TYPES else None, "id": None, "status": "invalid",
               "reasons": [], "item": None, "sha256": None}
        records[i] = rec
        if kind not in TYPES:
            rec["reasons"] = [f"x.type: one of {list(TYPES)} required"]
            continue
        try:
            item = _CHECK[kind](v, raw, working)
        except (TypeError, KeyError, ValueError, AttributeError, RecursionError) as e:
            v.err("x", f"malformed item ({type(e).__name__})")
            item = None
        rec["id"] = item.get("id") if item else None
        if v.e:
            rec["reasons"] = v.e
            continue
        same = [k for k, c in working.items() if item.get("derive") and c["derive"] == item["derive"]] \
            if kind == "concept" else [k for k, s in working.states.items() if (
                s["chain"], s["op"], s["value"], {a: list(b) for a, b in s["ladder"].items()}) == (
                item["chain"], item["op"], item["value"], item["ladder"])] if kind == "state" else []
        rec.update(item=item, sha256=item_id(item))
        if same:
            rec.update(status="duplicate", reasons=[f"the definition of {same[0]}"])
        elif rec["sha256"] in rejected:
            rec.update(status="rejected_before", reasons=["this exact item was reviewed and rejected"])
        else:
            rec["status"] = "valid"
            order.append(i)
            working = extend(working, [item], True)
    used = _uses([records[i]["item"] for i in order], working)
    for i in list(order):
        if records[i]["type"] != "mechanism" and (records[i]["type"], records[i]["id"]) not in used:
            records[i].update(status="invalid", reasons=[
                "orphan: no mechanism in the pack uses it. A quantity enters with a falsifiable "
                "claim about it, or not at all"])
            order.remove(i)
    kept = [records[i]["item"] for i in order]
    out.update(items=records, vocab=extend(vocab, kept, True) if kept else vocab,
               sha256=digest([vocab.sha256, sorted(item_id(x) for x in kept)]))
    return out


def impact(before, after):
    """[before, after] sizes of three standard spaces: what an extension costs if approved."""
    mech = lambda **p: {"space": S.SPACE, "id": "impact", "generator": "mechanisms", "params": p}
    spaces = {"core": mech(), "ladder": mech(tier="ladder"),
              "conditional_core": {"space": S.SPACE, "id": "impact", "generator": "conditional",
                                   "params": {"base": mech()}}}
    out = {}
    for name, space in spaces.items():
        a, b = S.describe(space, None, before), S.describe(space, None, after)
        out[name] = {k: [a[k], b[k]] for k in ("size", "contrasts", "forms", "bets", "mechanism_keys")}
    return out


# -- approval and versions --------------------------------------------------------------------
def version(vocab, items, approvals):
    """A registry entry: `items` (as reviewed) added to `vocab`, each with one approval record.

    An approval is {"item": hash, "decision": "approved", "approver": {"role", "name"},
    "date": "YYYY-MM-DD", "note"}. It names the exact item it approves, so an item changed
    after review is not approved. This function checks records; it cannot make one.
    """
    rep = review(items, vocab)
    bad = [f"{r['id']}: {r['reasons'][0]}" for r in rep["items"] if r["status"] != "valid"]
    if bad or not items:
        raise RegistryError("; ".join(bad) or "a version needs at least one item")
    norms, v, seen = [r["item"] for r in rep["items"]], G._V(), {}
    for i, a in enumerate(approvals if isinstance(approvals, list) else []):
        p = f"approvals[{i}]"
        a = v.obj(a, p, ("item", "decision", "approver", "date", "note"),
                  ("item", "decision", "approver", "date"))
        who = v.obj(a.get("approver"), p + ".approver", ("role", "name"), ("role", "name"))
        v.choice(who.get("role"), p + ".approver.role", APPROVERS)
        v.text(who.get("name"), p + ".approver.name", 80)
        v.text(a.get("note"), p + ".note", required=False)
        if a.get("decision") != "approved" or not isinstance(a.get("date"), str) or not DATE.match(a["date"]):
            v.err(p, "decision 'approved' and an ISO date required")
        if not isinstance(a.get("item"), str) or a["item"] in seen:
            v.err(p + ".item", "one approval per item hash required")
        seen[str(a.get("item"))] = a
    if v.e or set(seen) != {item_id(x) for x in norms}:
        raise RegistryError("; ".join(v.e) or "every item needs exactly one approval of its exact hash")
    return {"parent": vocab.sha256, "items": norms, "sha256": extend(vocab, norms).sha256,
            "approvals": sorted(seen.values(), key=lambda a: a["item"])}


def load(registry, allow_synthetic=False):
    """The taxonomy version a registry defines, after checking every link of its chain.

    Each version must name its parent, hold only items that pass `review` against that parent,
    carry one approval per item hash, and hash to the recorded value. A registry flagged
    `synthetic` holds fixture approvals that are nobody's decision and is refused unless asked
    for. Internal consistency is what is checked here; that the approvals are genuine rests on
    the registry being a repository file that changes only through reviewed commits.
    """
    keys = {"registry", "base", "synthetic", "versions", "rejected"}
    if not isinstance(registry, dict) or set(registry) != keys or registry["registry"] != REGISTRY \
            or not isinstance(registry["versions"], list) or not isinstance(registry["rejected"], list):
        raise RegistryError(f"object with keys {sorted(keys)} and registry {REGISTRY!r} required")
    vocab = T.vocabulary()
    if registry["base"] != vocab.sha256:
        raise RegistryError("the registry was built on another base taxonomy")
    if registry["synthetic"] is not False and not allow_synthetic:
        raise RegistryError("a synthetic registry holds fixture approvals and defines no version")
    for k, ver in enumerate(registry["versions"]):
        if not isinstance(ver, dict) or set(ver) != {"parent", "items", "approvals", "sha256"} \
                or ver["parent"] != vocab.sha256:
            raise RegistryError(f"versions[{k}]: parent, items, approvals and sha256 of a version "
                                "that follows the previous one required")
        made = version(vocab, ver["items"], ver["approvals"])
        if made["items"] != ver["items"] or made["sha256"] != ver["sha256"]:
            raise RegistryError(f"versions[{k}]: items are not in reviewed form or the hash differs")
        vocab = extend(vocab, made["items"])
    return vocab


def official():
    """The approved taxonomy of this repository."""
    return load(json.loads(OFFICIAL.read_text(encoding="utf-8")))


# -- execution eligibility --------------------------------------------------------------------
def status(doc, vocab=None, binding=None, catalog=None):
    """Why a hypothesis can or cannot be executed now. Returns {"status", "reasons", "needs"}.

        invalid       not a research question: it fails validation, or its state or regime is
                      never or always true, or it is degenerate
        unapproved    it uses vocabulary that is proposed and not approved
        missing_data  a concept it needs has no column in the binding, or the catalog says the
                      data are too short, of too low a grade, stale or not permitted
        unsupported   the engine lacks a transform, combinator, target or boolean form it needs
        partial       its parts are executable; the claim itself is a contrast that is not
        executable    it lowers to contract-v1 experiment specs

    The first that applies is the status; `reasons` holds every problem of every kind, so a
    hypothesis that lacks both data and an operator says so. `binding` is {concept: column};
    without one every concept that is not derived is taken as bound, which answers "could this
    run if the data existed".
    """
    vocab = vocab or T.vocabulary()
    reasons = {k: [] for k in STATUS[:4]}
    n, errors = G.validate(doc, vocab)
    reasons["invalid"] = errors or G.canonical(n, vocab)["issues"]
    if reasons["invalid"]:
        return {"status": "invalid", "reasons": reasons, "needs": []}
    reasons["unapproved"] = G.pending(n, vocab)
    binding = {c: c for c in vocab if not vocab[c]["derive"]} if binding is None else dict(binding)
    for concept in sorted({f["concept"] for f in n["features"]} | {n["target"]["concept"]}):
        try:
            G.plan(concept, vocab, binding)
        except G.LowerError:
            missing = [c for c, _ in G.leaves(concept, vocab) if c not in binding]
            reasons["missing_data"] += [f"{c}: no column is bound to it" for c in missing]
            binding.update({c: c for c in missing})
    target = n["target"]["concept"]
    if target not in binding:
        # GEN-01C (C34): the target of a spec is a column. A derived concept can be a feature
        # without a column of its own, never a target: that is data that is missing, said here
        # instead of raised by `lower`.
        reasons["missing_data"].append(f"{target}: no column is bound to it, and a target is a column")
        binding[target] = target
    reasons["missing_data"] = sorted(set(reasons["missing_data"])) \
        + (G.eligible(n, catalog, vocab) if catalog is not None else [])
    approved = T.Vocab(vocab, vocab.states, vocab.mechanisms, vocab.ops, vocab.sha256, vocab.parent)
    low = G.lower(n, binding, "dataset", "family", approved)
    reasons["unsupported"] = low["needs"] if low["status"] == "needs_core02" else []
    first = next((k for k in STATUS[:4] if reasons[k]), None)
    return {"status": first or ("partial" if low["status"] == "partial" else "executable"),
            "reasons": reasons, "needs": low["needs"]}


def describe():
    """What a model is told about proposing an extension. Data only."""
    return {
        "extension": EXTENSION, "limits": LIMITS, "types": list(TYPES),
        "rules": [
            "An extension adds; it never changes or removes anything that exists.",
            "Every concept, state and operator must be used by a mechanism in the same proposal.",
            "A concept that is a column needs `data`: how it is measured, and when a value is "
            "knowable. A derived concept needs `derive` instead.",
            "`derive` is {from, transforms} on one concept, or {op, args} with op one of "
            f"{list(COMBINATORS)} and two {{concept, transforms}} inputs. Nothing else.",
            "An operator is a name, integer parameters and a definition in words. It is not "
            "code and approving it does not implement it.",
            "A proposal is reviewed by people. Nothing is computed with it until it is approved "
            "and bound to data."],
        "concept": ["id", "domain", "kind", "signed", "quantity", "cadence", "definition", "unit",
                    "derive", "data", "rationale"],
        "state": ["id", "kinds", "chain", "op", "value", "ladder", "signed_only", "meaning", "rationale"],
        "mechanism": list(_M) + ["rationale"],
        "operator": ["id", "params", "definition", "causal", "rationale"]}


# -- a proposed pack: examples beyond the base catalogue ---------------------------------------
def example_pack():
    """Extension items as a proposer would write them. Proposed, not approved: this pack was
    written by the GEN-01B worker (a model) and is in no registry. It shows what the mechanism
    can express, and where each kind of idea stops: at approval, at data, or at the engine."""
    z = lambda w: [{"op": "zscore", "w": w}]
    week = [{"op": "rmean", "w": 7}]
    leaf = lambda concept, transforms=(): {"concept": concept, "transforms": list(transforms)}
    base = ["opposite_sign", "no_effect_at_power"]
    drift = {"statement": "The state only records the price move that produced it",
             "control": "trailing_return"}

    def concept(name, domain, kind, signed, unit, definition, rationale, derive=None, data=None,
                quantity=None, cadence="1D"):
        out = {"type": "concept", "id": name, "domain": domain, "kind": kind, "signed": signed,
               "cadence": cadence, "unit": unit, "definition": definition, "rationale": rationale}
        out.update({"derive": derive} if derive else {"data": {
            "measurement": data[0], "availability": data[1]}})
        return {**out, "quantity": quantity} if quantity else out

    def mechanism(mid, theme, relations, target, horizons, roles, when, narrative, claim, channel,
                  rivals, refuted_by, rationale, given=None):
        out = {"type": "mechanism", "id": mid, "theme": theme, "relations": relations,
               "target": target, "horizons": horizons, "roles": roles, "when": when,
               "narrative": narrative, "claim": claim, "channel": channel, "rivals": rivals,
               "refuted_by": refuted_by, "rationale": rationale}
        return {**out, "given": given} if given else out

    return [
        {"type": "operator", "id": "rmax", "params": {"w": [2, 5000]}, "causal": True,
         "definition": "The largest value over the last w bars including the current one; "
                       "missing if any of them is missing.",
         "rationale": "A trailing high cannot be written with the registry transforms."},
        concept("macro_surprise", "macro", "flow", True, "standard deviations of past forecast errors",
                "Hawkish-signed standardised surprise of scheduled macro releases: the released "
                "value minus the consensus forecast published before the release, divided by the "
                "trailing standard deviation of that difference, signed so that positive means "
                "tighter conditions than expected; zero on bars without a release.",
                "event_macro marks that a release happened, not what it said against expectations.",
                data=("The consensus forecast as published before each release and the first-release "
                      "value, per indicator.",
                      "Knowable at the release time of each figure. Consensus histories are licensed "
                      "data; no eligible source is assumed to exist."), cadence="event"),
        concept("implied_rate_change", "macro", "rate", True, "percentage points",
                "Change over the bar in the policy rate that interest-rate futures imply for the "
                "meeting after next.",
                "No existing concept measures what the market expects of policy; real_yield is an outcome.",
                data=("Settlement prices of the relevant futures contracts and the meeting calendar.",
                      "Knowable at the settlement of each bar; contract rolls must be handled by "
                      "the data layer, not by a hypothesis.")),
        concept("trailing_high", "price", "price", False, "price",
                "The highest close of the last 90 bars.", "Needed to state a pullback from a recent high.",
                derive={"from": "close", "transforms": [{"op": "rmax", "w": 90}]}, quantity="close"),
        concept("pullback", "price", "level", False, "ratio",
                "Close divided by its 90-bar trailing high.",
                "A short-horizon drawdown; the base drawdown concept looks back a year.",
                derive={"op": "ratio", "args": [leaf("close"), leaf("trailing_high")]}, quantity="close"),
        concept("trend_spread", "price", "rate", True, "z-score difference",
                "The 50-bar z-score of close minus its 200-bar z-score.",
                "States on one window cannot say that the short trend has turned before the long one.",
                derive={"op": "sub", "args": [leaf("close", z(50)), leaf("close", z(200))]},
                quantity="close"),
        concept("flow_price_gap", "spot_flow", "rate", True, "z-score difference",
                "Standardised net taker flow of the last week minus the standardised return of the "
                "last week.",
                "A graded divergence: joint states say only whether flow and price disagree, not by how much.",
                derive={"op": "sub", "args": [leaf("taker_net_flow", week + z(180)),
                                              leaf("close", [{"op": "logret", "k": 7}] + z(180))]}),
        concept("depth_per_volume", "orderbook", "level", False, "ratio",
                "Average resting depth of the last week divided by average traded volume of the last week.",
                "Depth alone grows with the market; liquidity matters against what has to trade through it.",
                derive={"op": "ratio", "args": [leaf("book_depth", week), leaf("spot_volume", week)]}),
        concept("etf_share_of_volume", "etf", "rate", True, "ratio",
                "Net ETF creations of the last week divided by traded spot volume of the last week.",
                "The same creations are large in a quiet market and small in a busy one.",
                derive={"op": "ratio", "args": [leaf("etf_net_flow", week), leaf("spot_volume", week)]}),
        concept("vol_premium", "options", "rate", True, "z-score difference",
                "Standardised at-the-money implied volatility minus standardised realised volatility.",
                "What options expect beyond what has happened; both inputs are standardised because "
                "their units differ.",
                derive={"op": "sub", "args": [leaf("iv_atm", z(365)), leaf("realized_vol", z(365))]}),
        {"type": "state", "id": "extreme", "kinds": ["rate", "level"],
         "chain": [["zscore", {"w": "w"}], ["abs", {}]], "op": ">", "value": 2.0,
         "ladder": {"w": [90, 365]}, "meaning": "far from its own recent average on either side",
         "rationale": "The base states are one-sided; a response to both tails needs its own state."},
        {"type": "state", "id": "under", "kinds": ["level"], "chain": [], "op": "<", "value": "v",
         "ladder": {"v": [0.85, 0.75]}, "meaning": "below a stated level",
         "rationale": "A ratio has a natural scale; a z-score would hide it."},
        mechanism("ABS-1", "microtrend", ["divergence", "cross_domain", "interaction"],
                  "expected_return", "micro",
                  {"a": [["taker_net_flow", "drain"], ["etf_net_flow", "drain"]], "b": [["close", "rising"]]},
                  ["all", "a", "b"], "+",
                  "Heavy net selling during which price does not fall is followed by higher returns.",
                  "Resting buyers absorb aggressive selling; when the sellers are done, price is free to rise.",
                  [{"statement": "The joint state adds nothing beyond its two component states"}],
                  base + ["explained_by_components"], "Spot absorption of selling; DIP-3 is the buying side."),
        mechanism("DIV-1", "regime_transition", ["divergence", "cross_domain"], "reversal", "micro",
                  {"x": [["flow_price_gap", "low"]]}, "x", "-",
                  "When price has risen further than net spot flow accounts for, the forward return is lower.",
                  "A move without executed demand behind it is carried by thin liquidity and gives way.",
                  [drift], base + ["explained_by_controls"], "Divergence as a quantity instead of a joint state."),
        mechanism("DLV-1", "regime_transition", ["cross_domain", "conditional"], "reversal", "micro",
                  {"x": [["open_interest", "contraction"]], "g": [["liq_long", "burst"]]}, "x", "+",
                  "After a burst of long liquidations, a fast fall in open interest is followed by "
                  "higher returns than other periods after such a burst.",
                  "Forced selling ends when the leverage that fed it is gone.",
                  [drift], base + ["explained_by_controls"], "Deleveraging as a completed process.",
                  given="g"),
        mechanism("LIQ-1", "decline_risk", ["cross_domain", "single"], "downside_risk", "micro",
                  {"x": [["depth_per_volume", "low"]]}, "x", "-",
                  "When resting liquidity is thin against traded volume, the minimum forward return is lower.",
                  "A thin book turns a given sell order into a larger price move.",
                  [{"statement": "Depth is withdrawn after volatility rises and adds nothing to it",
                    "control": "realized_vol"}], base + ["explained_by_controls"],
                  "Order-book liquidity measured against the flow that tests it."),
        mechanism("ETF-1", "microtrend", ["cross_domain", "single"], "expected_return", "micro",
                  {"x": [["etf_share_of_volume", "high"], ["etf_share_of_volume", "positive"]]}, "x", "+",
                  "When net ETF creations are large against spot turnover, the forward return is higher.",
                  "Allocations through funds arrive in streaks and are large against a quiet market.",
                  [{"statement": "Creations follow the price with a settlement delay",
                    "control": "trailing_return"}], base + ["explained_by_controls"],
                  "ETF demand relative to the market it meets."),
        mechanism("MAC-1", "regime_transition", ["single"], "expected_return", "micro",
                  {"x": [["macro_surprise", "net_pos"]]}, "x", "-",
                  "After net hawkish macro surprises the forward return is lower than otherwise.",
                  "A surprise changes the expected path of policy and positions adjust over days.",
                  [{"statement": "The effect is the equity-market reaction to the same news"},
                   {"statement": "A few releases a month give few independent episodes"}], base,
                  "News relative to expectations."),
        mechanism("EXP-1", "decline_risk", ["single"], "expected_return", "swing",
                  {"x": [["implied_rate_change", "positive"], ["implied_rate_change", "high"]]}, "x", "-",
                  "While the market prices a higher policy rate, the forward return is lower.",
                  "A higher expected rate raises the return required to hold a non-yielding asset.",
                  [{"statement": "Expectations move with equities; the effect is the equity move"}], base,
                  "Market expectations of policy."),
        mechanism("EXP-2", "decline_risk", ["cross_domain", "single"], "downside_risk", "micro",
                  {"x": [["vol_premium", "high"]]}, "x", "-",
                  "When options price much more volatility than has been realised, the minimum "
                  "forward return is lower.",
                  "Option buyers pay for protection they expect to need.",
                  [{"statement": "The premium is compensation for risk and forecasts nothing"},
                   {"statement": "Implied volatility follows realised volatility", "control": "realized_vol"}],
                  base + ["explained_by_controls"], "Market expectations of risk."),
        mechanism("MTS-1", "regime_transition", ["conditional"], "expected_return", "swing",
                  {"x": [["trend_spread", "positive"]], "g": [["close", "!above_ma"]]}, "x", "+",
                  "Inside a long downtrend, a short-term trend stronger than the long-term one is "
                  "followed by higher returns than other downtrend periods.",
                  "A regime turns first at short horizons.",
                  [drift], base + ["explained_by_controls"], "A transition seen on two timescales.",
                  given="g"),
        mechanism("MTS-2", "dip_in_uptrend", ["conditional"], "expected_return", "swing",
                  {"x": [["pullback", "under"]], "g": [["close", "above_ma"]]}, "x", "+",
                  "Inside a long uptrend, a price well below its 90-bar high is followed by higher "
                  "returns than other uptrend periods.",
                  "A short-horizon decline inside a long advance meets persistent demand.",
                  [{"statement": "Pullbacks are followed by the same returns in any regime"},
                   {"statement": "The state coincides with a volatility regime", "control": "realized_vol"}],
                  base + ["explained_by_controls"], "Two timescales of one price.", given="g"),
        mechanism("TAIL-1", "overheating", ["single"], "volatility", "micro",
                  {"x": [["funding_rate", "extreme"], ["perp_basis", "extreme"]]}, "x", "+",
                  "When the price of leverage is far from its average on either side, the forward "
                  "realised volatility is higher.",
                  "Crowding on either side ends in forced position changes.",
                  [{"statement": "Extremes of funding follow volatility and add nothing to it",
                    "control": "realized_vol"}], base + ["explained_by_controls"],
                  "A response to both tails, which no one-sided state can state."),
    ]
