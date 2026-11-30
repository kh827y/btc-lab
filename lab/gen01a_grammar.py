"""GEN-01A: a declarative grammar for research hypotheses. Preparatory and unprotected.

A hypothesis is data only. It names concepts from a closed vocabulary (lab.gen01a_taxonomy),
causal transforms from the registry of lab.features, a state (`when`), an optional regime
(`given`), what the state is compared with (`versus`), a target, an expected direction, a
falsifier, rival explanations, data requirements and provenance. It cannot name a column, a
file, a URL or code, and nothing in it is ever executed.

The grammar says what is claimed, not how it is tested. It carries no statistic, level,
resampling scheme or batch rule, so it does not depend on the inference method (STAT-02).
`lower` translates the part that contract v1 can express into experiment specs and names what
the core lacks for the rest; that translation is the only place that knows the contract.

    validate / normalize   strict checking, defaults, one error list
    canonical              exact rewrites that remove equivalent spellings; issues; notes
    structure_id, claim_id, hypothesis_id, form_id, bet_id, mechanism_key
    series, evaluate       the reference semantics of features and expressions
    complexity, relations, requirements, eligible
    components, ancestors  the simpler hypotheses a complex one is made of
    lower                  contract-v1 specs, or the missing capability

The format identifier ends in /0: a draft that GEN-01, CORE-02 and STAT-02 may still change.
"""
import math
import re
import unicodedata

import numpy as np

from . import CONTRACT
from . import features as F
from . import gen01a_taxonomy as T
from .canonical import digest
from .spec import ORIGINS, ZONES
from .spec import normalize as spec_normalize

GRAMMAR = "btc-lab/hypothesis/0"
TASK = "GEN-01A"
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,31}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
# Transforms proposed for CORE-02 (DEC-01 section 8.2). Valid in a hypothesis, absent from
# lab.features, so `lower` reports them as a missing capability instead of inventing them.
PROPOSED_TRANSFORMS = {"drawdown": (("w", int, 2, F.MAX_WINDOW),)}
TRANSFORMS = {**F.REGISTRY, **PROPOSED_TRANSFORMS}


def _ops(vocab):
    """Transforms a hypothesis may name under a taxonomy version: the registry of lab.features,
    the transforms proposed for CORE-02 and the operators the version declares. Only the first
    are executable."""
    return {**TRANSFORMS, **vocab.ops}


V1_TARGETS = ("forward_log_return", "forward_min_return")
VERSUS = ("rest", "outside", "controls")
LIMITS = {"features": 6, "transforms": 4, "atoms": 6, "depth": 3, "controls": 3, "rivals": 6,
          "assumptions": 8, "text": 600, "horizon": 365}
# Complexity budget. A judgement about interpretability, not a calibrated quantity.
BUDGET = {"quantities": 3, "atoms": 3, "ops": 3, "parameters": 8, "depth": 2, "controls": 2}
TOP = ("grammar", "title", "mechanism", "features", "when", "given", "versus", "controls",
       "target", "expected", "decision", "falsifier", "assumptions", "rivals", "data",
       "provenance")
REQUIRED = ("grammar", "title", "mechanism", "features", "when", "target", "expected",
            "falsifier", "provenance")
_FLIP = {">": "<", "<": ">"}
_NEG = {"+": "-", "-": "+"}
_VACUOUS, _UNSAT = "vacuous", "unsatisfiable"


class GrammarError(ValueError):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = list(errors)


class LowerError(ValueError):
    """The binding lacks a concept the hypothesis needs."""


class _V:
    def __init__(self):
        self.e = []

    def err(self, path, msg):
        self.e.append(f"{path}: {msg}")

    def obj(self, v, path, allowed, required=()):
        if not isinstance(v, dict):
            self.err(path, "object required")
            return {}
        for k in v:
            if k not in allowed:
                self.err(f"{path}.{k}", "unknown field")
        for k in required:
            if k not in v:
                self.err(f"{path}.{k}", "required")
        return v

    def text(self, v, path, limit=None, required=True):
        limit = limit or LIMITS["text"]
        if v is None and not required:
            return None
        # Control, format (bidirectional, zero-width), private and unassigned characters are
        # refused: text is inert, and it must also be what a reader sees.
        if not isinstance(v, str) or not v.strip() or len(v) > limit \
                or any(unicodedata.category(ch)[0] == "C" and ch not in "\n\t" for ch in v):
            self.err(path, f"plain text of 1..{limit} characters required")
            return None
        return v.strip()

    def integer(self, v, path, lo, hi):
        if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
            self.err(path, f"integer in [{lo}, {hi}] required")
            return None
        return v

    def number(self, v, path, lo=-1e12, hi=1e12):
        # Bounds alone exclude NaN and infinity, and an integer too large for a float.
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
            self.err(path, f"finite number in [{lo:g}, {hi:g}] required")
            return None
        return float(v)

    def choice(self, v, path, options):
        if not isinstance(v, (str, type(None))) or v not in options:
            self.err(path, f"one of {list(options)} required")
            return None
        return v

    def hexdigest(self, v, path):
        if v is None:
            return None
        if not isinstance(v, str) or not HEX64.match(v):
            self.err(path, "lower-case SHA-256 hex required")
            return None
        return v

    def items(self, v, path, limit, low=0):
        if not isinstance(v, list) or not low <= len(v) <= limit:
            self.err(path, f"list of {low}..{limit} items required")
            return []
        return v


# -- validation -------------------------------------------------------------------------------
def _transforms(v, raw, path, ops):
    out = []
    for j, t in enumerate(v.items(raw, path, LIMITS["transforms"])):
        q = f"{path}[{j}]"
        if not isinstance(t, dict) or not isinstance(t.get("op"), str) or t["op"] not in ops:
            v.err(q, f"lookahead/unknown: op must be one of {sorted(ops)}")
            continue
        params = ops[t["op"]]
        t = v.obj(t, q, ("op",) + tuple(x[0] for x in params), tuple(x[0] for x in params))
        item = {"op": t["op"]}
        for key, kind, lo, hi in params:
            if kind is int:
                if isinstance(t.get(key), int) and not isinstance(t.get(key), bool) and t[key] < 0:
                    v.err(f"{q}.{key}", "lookahead: negative offsets read the future")
                item[key] = v.integer(t.get(key), f"{q}.{key}", lo, hi)
            else:
                item[key] = v.number(t.get(key), f"{q}.{key}", lo, hi)
        if item["op"] == "clip" and None not in (item.get("lo"), item.get("hi")) \
                and item["lo"] >= item["hi"]:
            v.err(q, "clip requires lo < hi")
        out.append(item)
    # Keeps every merged lag inside the registry, and no history is that long.
    if sum((t.get("k") or (t.get("w") or 1) - 1) for t in out) > F.MAX_WINDOW:
        v.err(path, f"the chain looks back more than {F.MAX_WINDOW} bars")
    return out


def _expr(v, raw, path, names, depth, top):
    """Normalised boolean expression over declared features. Returns (expr, atoms, depth)."""
    def ref(x, p):
        if not isinstance(x, str) or x not in names:
            v.err(p, "must reference a declared feature")
        return str(x)

    if not isinstance(raw, dict) or depth > LIMITS["depth"]:
        v.err(path, f"expression object nested at most {LIMITS['depth']} deep required")
        return None, 0, depth
    keys = set(raw)
    if keys == {"score"}:
        if not top:
            v.err(path, "score is only allowed as the whole of `when`")
        return {"score": ref(raw["score"], path + ".score")}, 1, depth
    if keys in ({"all"}, {"any"}):
        kind = next(iter(keys))
        parts, atoms, deep = [], 0, depth
        for i, child in enumerate(v.items(raw[kind], f"{path}.{kind}", LIMITS["atoms"], 2)):
            e, a, d = _expr(v, child, f"{path}.{kind}[{i}]", names, depth + 1, False)
            parts.append(e)
            atoms, deep = atoms + a, max(deep, d)
        return {kind: parts}, atoms, deep
    if keys == {"not"}:
        e, a, d = _expr(v, raw["not"], path + ".not", names, depth + 1, False)
        return {"not": e}, a, d
    if keys == {"product", "op", "value"}:
        fs = raw["product"]
        if not isinstance(fs, list) or len(fs) != 2 or len(set(map(str, fs))) != 2:
            v.err(path + ".product", "exactly two distinct features required")
            fs = []
        return {"product": sorted(ref(x, path + ".product") for x in fs),
                "op": v.choice(raw["op"], path + ".op", (">", "<")),
                "value": v.number(raw["value"], path + ".value")}, 1, depth
    if keys == {"feature", "op", "value"}:
        return {"feature": ref(raw["feature"], path + ".feature"),
                "op": v.choice(raw["op"], path + ".op", (">", "<")),
                "value": v.number(raw["value"], path + ".value")}, 1, depth
    if keys == {"feature", "op", "than"}:
        a, b = ref(raw["feature"], path + ".feature"), ref(raw["than"], path + ".than")
        if a == b:
            v.err(path, "a feature cannot be compared with itself")
        return {"feature": a, "op": v.choice(raw["op"], path + ".op", (">", "<")), "than": b}, 1, depth
    v.err(path, "one of {feature, op, value}, {feature, op, than}, {product, op, value}, "
                "{score}, {all}, {any}, {not} required")
    return None, 0, depth


def _names(e, out=None):
    """Feature names an expression reads."""
    out = set() if out is None else out
    if isinstance(e, dict):
        for k, x in e.items():
            if k in ("feature", "than", "score"):
                out.add(x)
            elif k == "product":
                out.update(x)
            elif k in ("all", "any"):
                for c in x:
                    _names(c, out)
            elif k == "not":
                _names(x, out)
    return out


def validate(doc, vocab=None):
    """Return (normalised hypothesis, errors). Never raises on content; nothing is executed."""
    vocab = vocab or T.vocabulary()
    ops = _ops(vocab)
    v = _V()
    s = v.obj(doc, "h", TOP, REQUIRED)
    n = {"grammar": GRAMMAR}
    if s.get("grammar") != GRAMMAR:
        v.err("h.grammar", f"must be {GRAMMAR}")
    n["title"] = v.text(s.get("title"), "h.title", 200)
    m = v.obj(s.get("mechanism", {}), "h.mechanism", ("ref", "statement", "channel"),
              ("statement",))
    ref = m.get("ref")
    if ref is not None and (not isinstance(ref, str) or ref not in vocab.by_id):
        v.err("h.mechanism.ref", "unknown mechanism id")
        ref = None
    n["mechanism"] = {"ref": ref, "statement": v.text(m.get("statement"), "h.mechanism.statement"),
                      "channel": v.text(m.get("channel"), "h.mechanism.channel", required=False)}

    feats, names = [], {}
    for i, f in enumerate(v.items(s.get("features"), "h.features", LIMITS["features"], 1)):
        p = f"h.features[{i}]"
        f = v.obj(f, p, ("name", "concept", "transforms"), ("name", "concept"))
        name, concept = f.get("name"), f.get("concept")
        if not isinstance(name, str) or not NAME.match(name) or name in names:
            v.err(p + ".name", "unique identifier required")
            name = f"_{i}"
        if not isinstance(concept, str) or concept not in vocab:
            v.err(p + ".concept", "unknown concept: the vocabulary is closed")
            concept = None
        names[name] = concept
        feats.append({"name": name, "concept": concept,
                      "transforms": _transforms(v, f.get("transforms", []), p + ".transforms", ops)})
    n["features"] = sorted(feats, key=lambda f: f["name"])

    n["when"], atoms, depth = _expr(v, s.get("when"), "h.when", names, 1, True)
    n["given"] = None
    if s.get("given") is not None:
        n["given"], a, d = _expr(v, s["given"], "h.given", names, 1, False)
        atoms, depth = atoms + a, max(depth, d)
    if atoms > LIMITS["atoms"]:
        v.err("h", f"at most {LIMITS['atoms']} atoms in when and given together")
    n["versus"] = v.choice(s.get("versus", "rest"), "h.versus", VERSUS)
    controls = v.items(s.get("controls", []), "h.controls", LIMITS["controls"])
    if any(not isinstance(c, str) or c not in names for c in controls) \
            or len(set(map(str, controls))) != len(controls):
        v.err("h.controls", "distinct declared features required")
        controls = []
    n["controls"] = sorted(controls)
    if (n["versus"] == "controls") != bool(controls):
        v.err("h.controls", "controls are given exactly when versus is 'controls'")
    if n["versus"] == "outside" and n["given"] is None:
        v.err("h.versus", "'outside' compares a regime with its complement and needs `given`")

    t = v.obj(s.get("target", {}), "h.target", ("class", "kind", "horizon", "concept"),
              ("class", "horizon"))
    cls = v.choice(t.get("class"), "h.target.class", tuple(T.TARGETS))
    kinds = T.TARGETS.get(cls, ("",))
    n["target"] = {"class": cls, "kind": v.choice(t.get("kind", kinds[0]), "h.target.kind", kinds),
                   "horizon": v.integer(t.get("horizon"), "h.target.horizon", 1, LIMITS["horizon"]),
                   "concept": t.get("concept", "close")}
    if not isinstance(n["target"]["concept"], str) or n["target"]["concept"] not in vocab:
        v.err("h.target.concept", "unknown concept")

    x = v.obj(s.get("expected", {}), "h.expected", ("direction", "outside", "minimum_effect"),
              ("direction",))
    n["expected"] = {
        "direction": v.choice(x.get("direction"), "h.expected.direction", ("+", "-", "any")),
        "outside": v.choice(x.get("outside", "any" if n["versus"] == "outside" else None),
                            "h.expected.outside",
                            ("+", "-", "0", "any") if n["versus"] == "outside" else (None,)),
        "minimum_effect": None if x.get("minimum_effect") is None else v.number(
            x.get("minimum_effect"), "h.expected.minimum_effect", 1e-12, 1e6)}

    n["decision"] = None
    if cls == "decision" or s.get("decision") is not None:
        d = v.obj(s.get("decision"), "h.decision", ("deadline", "off"), ("deadline", "off"))
        n["decision"] = {"deadline": v.integer(d.get("deadline"), "h.decision.deadline", 1, 365),
                         "off": v.choice(d.get("off"), "h.decision.off", ("wait", "split"))}
        if cls != "decision" or n["decision"]["deadline"] != n["target"]["horizon"]:
            v.err("h.decision", "needs target class 'decision' with horizon equal to the deadline")

    f = v.obj(s.get("falsifier", {}), "h.falsifier", ("statement", "refuted_by"),
              ("statement", "refuted_by"))
    codes = v.items(f.get("refuted_by"), "h.falsifier.refuted_by", len(T.REFUTERS), 1)
    if any(not isinstance(c, str) or c not in T.REFUTERS for c in codes):
        v.err("h.falsifier.refuted_by", f"codes from {sorted(T.REFUTERS)} required")
        codes = []
    n["falsifier"] = {"statement": v.text(f.get("statement"), "h.falsifier.statement"),
                      "refuted_by": sorted(set(codes))}
    n["assumptions"] = [v.text(a, f"h.assumptions[{i}]") for i, a in enumerate(
        v.items(s.get("assumptions", []), "h.assumptions", LIMITS["assumptions"]))]
    n["rivals"] = []
    for i, r in enumerate(v.items(s.get("rivals", []), "h.rivals", LIMITS["rivals"])):
        p = f"h.rivals[{i}]"
        r = v.obj(r, p, ("statement", "control", "predicts"), ("statement",))
        control = r.get("control")
        if control is not None and (not isinstance(control, str) or control not in names):
            v.err(p + ".control", "must reference a declared feature")
            control = None
        n["rivals"].append({"statement": v.text(r.get("statement"), p + ".statement"),
                            "control": control,
                            "predicts": v.choice(r.get("predicts"), p + ".predicts",
                                                 ("+", "-", "0", None))})
    if "same_outside_regime" in codes and n["given"] is None:
        v.err("h.falsifier", "'same_outside_regime' needs a regime in `given`")
    if "explained_by_controls" in codes and not controls \
            and not any(r["control"] for r in n["rivals"]):
        v.err("h.falsifier", "'explained_by_controls' needs controls or a rival naming a control")
    if "explained_by_components" in codes and isinstance(n["when"], dict) \
            and not set(n["when"]) & {"all", "any", "product"}:
        v.err("h.falsifier", "'explained_by_components' needs a joint state")

    used = _names(n["when"]) | _names(n["given"]) | set(n["controls"]) \
        | {r["control"] for r in n["rivals"]} - {None}
    for name in sorted(set(names) - used):
        v.err("h.features", f"feature {name} is declared but never used")

    d = v.obj(s.get("data", {}), "h.data", ("domains", "min_history_bars", "min_grade",
                                             "max_staleness_bars", "zone", "frequency"))
    derived = sorted({vocab[c]["domain"] for c in names.values() if c in vocab})
    domains = d.get("domains", derived)
    if not isinstance(domains, list) or sorted(map(str, domains)) != derived:
        v.err("h.data.domains", f"must equal the domains of the features used: {derived}")
    n["data"] = {
        "domains": derived,
        "min_history_bars": None if d.get("min_history_bars") is None else v.integer(
            d.get("min_history_bars"), "h.data.min_history_bars", 1, 10 ** 6),
        "min_grade": v.choice(d.get("min_grade"), "h.data.min_grade", (None, "assumed", "verified")),
        "max_staleness_bars": None if d.get("max_staleness_bars") is None else v.integer(
            d.get("max_staleness_bars"), "h.data.max_staleness_bars", 0, 10 ** 6),
        "zone": v.choice(d.get("zone", "explore"), "h.data.zone", ZONES),
        "frequency": v.choice(d.get("frequency", "1D"), "h.data.frequency", ("1D",))}

    keys = ("origin", "generator", "generator_version", "model", "prompt_sha256",
            "context_sha256", "knowledge_cutoff", "parents", "taxonomy_sha256", "space_sha256",
            "citation")
    pr = v.obj(s.get("provenance", {}), "h.provenance", keys, ("origin", "generator"))
    parents = pr.get("parents", [])
    if not isinstance(parents, list) or len(parents) > 32 \
            or any(not isinstance(x, str) or not HEX64.match(x) for x in parents):
        v.err("h.provenance.parents", "list of at most 32 hypothesis ids required")
        parents = []
    n["provenance"] = {
        "origin": v.choice(pr.get("origin"), "h.provenance.origin", ORIGINS),
        "generator": v.text(pr.get("generator"), "h.provenance.generator", 200),
        "generator_version": v.text(pr.get("generator_version"), "h.provenance.generator_version",
                                    200, False),
        "model": v.text(pr.get("model"), "h.provenance.model", 200, False),
        "knowledge_cutoff": v.text(pr.get("knowledge_cutoff"), "h.provenance.knowledge_cutoff",
                                   40, False),
        "citation": v.text(pr.get("citation"), "h.provenance.citation", required=False),
        "parents": sorted(parents)}
    for key in ("prompt_sha256", "context_sha256", "taxonomy_sha256", "space_sha256"):
        n["provenance"][key] = v.hexdigest(pr.get(key), f"h.provenance.{key}")
    if n["provenance"]["origin"] == "llm" and None in (n["provenance"]["model"],
                                                       n["provenance"]["prompt_sha256"]):
        v.err("h.provenance", "llm origin requires model and prompt_sha256")
    if n["provenance"]["origin"] == "literature" and n["provenance"]["citation"] is None:
        v.err("h.provenance", "literature origin requires a citation")
    return n, v.e


def normalize(doc, vocab=None):
    n, errors = validate(doc, vocab)
    if errors:
        raise GrammarError(errors)
    return n


# -- canonical form ---------------------------------------------------------------------------
# Three strengths of rewriting (GEN-01B). A rule is "exact" only if it selects the same rows,
# missing rows included, for every input; that is computational equivalence, and nothing is
# ever merged on a weaker basis. "ties" adds rules that hold except where a compared value
# equals its threshold, a window is constant, a positive series is not positive, a value is
# infinite, or a threshold is rounded. "mirror" adds the complement of a state with the
# direction reversed, which is the same question only for an estimand that treats the two
# groups symmetrically, and is another rule for a decision. The two weaker forms relate
# hypotheses (lab.gen01a_redundancy); they do not identify them.
MODES = ("exact", "ties", "mirror")
COMBINE = {"sub": lambda a, b: a - b, "mul": lambda a, b: a * b,
           "ratio": lambda a, b: np.where(b != 0, a / np.where(b != 0, b, 1.0), np.nan)}


def _lagless(chain):
    """(body, lag): canonical chains carry at most one lag, at the end."""
    if chain and chain[-1]["op"] == "lag":
        return chain[:-1], chain[-1]["k"]
    return chain, 0


def _relag(body, k):
    return body + ([{"op": "lag", "k": k}] if k else [])


def simplify_chain(transforms):
    """Canonical transform chain and the notes of what was removed. Every rule is exact.

    Every registry transform commutes with a shift, so lags are merged and moved to the end.
    `neg` moves to the end through odd transforms and disappears in front of even ones;
    idempotent pairs collapse. A declared operator that lab.features does not implement is
    opaque: its behaviour is known only as prose, so no rule crosses it. A note is written only
    when an operation was removed: those are the unnecessary transformations.
    """
    out, notes = [dict(t) for t in transforms if not (t["op"] == "lag" and t["k"] == 0)], []
    if len(out) != len(transforms):
        notes.append("lag 0 does nothing")
    for t in out:
        if t["op"] == "clip":                      # GEN-01C (C29): minus zero is zero
            t["lo"], t["hi"] = t["lo"] + 0.0, t["hi"] + 0.0
    changed = True
    while changed:
        changed = False
        for i in range(len(out) - 1):
            a, b = out[i], out[i + 1]
            x, y, new, note = a["op"], b["op"], None, None
            if x not in F.REGISTRY or y not in F.REGISTRY:
                continue
            if x == "lag" and y == "lag":
                new, note = [{"op": "lag", "k": a["k"] + b["k"]}], "two lags are one lag"
            elif x == "lag":
                new = [b, a]
            elif x == "neg" and y == "neg":
                new, note = [], "neg applied twice cancels"
            elif x == "neg" and y in ("abs", "sq", "rstd"):
                new, note = [b], f"neg before {y} has no effect"
            elif x == "neg" and y in ("diff", "rmean", "zscore", "sign"):
                new = [b, a]
            elif x == "neg" and y == "clip":
                new = [{"op": "clip", "lo": -b["hi"] + 0.0, "hi": -b["lo"] + 0.0}, a]
            elif (x, y) in (("abs", "abs"), ("sign", "sign")):
                new, note = [a], f"{x} applied twice is {x}"
            elif (x, y) == ("abs", "sq"):
                new, note = [b], "abs before sq has no effect"
            elif (x, y) == ("sq", "abs"):
                new, note = [a], "abs after sq has no effect"
            elif x == "clip" and y == "clip" and max(a["lo"], b["lo"]) < min(a["hi"], b["hi"]):
                new = [{"op": "clip", "lo": max(a["lo"], b["lo"]), "hi": min(a["hi"], b["hi"])}]
                note = "two clips are one clip"
            if new is not None:
                out[i:i + 2] = new
                notes += [note] if note else []
                changed = True
                break
    return out, notes


def _constant(last, op, value):
    """A comparison that the range of the last transform decides without data, or None."""
    name, gt = last.get("op"), op == ">"
    # GEN-01C (C37): only a trailing rank has a window here. A declared operator may have a
    # parameter of the same name, and it may be zero.
    lo, hi = (1.0 / last["w"], 1.0) if name == "rank" else {          # a trailing rank counts itself
        "abs": (0.0, None), "sq": (0.0, None), "rstd": (0.0, None), "sign": (-1.0, 1.0),
        "clip": (last.get("lo"), last.get("hi"))}.get(name, (None, None))
    if gt:
        return _VACUOUS if lo is not None and value < lo else \
            _UNSAT if hi is not None and value >= hi else None
    return _VACUOUS if hi is not None and value > hi else \
        _UNSAT if lo is not None and value <= lo else None


class _Canon:
    """Canonical expressions over content-named features. Collects notes and issues."""

    def __init__(self, n, vocab, mode):
        self.vocab, self.loose, self.notes, self.issues, self.table = vocab, mode != "exact", [], [], {}
        self.feats = {}
        for f in n["features"]:
            chain, notes = simplify_chain(f["transforms"])
            self.notes += [f"{f['name']}: {x}" for x in notes]
            self.feats[f["name"]] = (f["concept"], chain)
            # GEN-01C (C28): two clips that survive side by side do not overlap, so the second
            # returns one of its ends for every input and everything after it is constant.
            if any(a["op"] == b["op"] == "clip" for a, b in zip(chain, chain[1:])):
                self.issues.append("degenerate: a feature is constant, two clips that do not overlap")

    def alias(self, concept, chain):
        a = "f_" + digest([concept, chain])[:16]
        self.table[a] = {"concept": concept, "transforms": chain}
        return a

    def threshold(self, concept, chain, op, value):
        """One comparison of a transformed concept with a number, in canonical spelling."""
        while True:
            body, lag = _lagless(chain)
            last = body[-1] if body else {}
            if last.get("op") == "neg":
                chain, op, value = _relag(body[:-1], lag), _FLIP[op], -value
                self.notes.append("neg folded into the comparison")
            elif last.get("op") == "sign" and ((op == ">" and 0 <= value < 1)
                                               or (op == "<" and -1 < value <= 0)):
                # Exact: a sign takes three values, so every threshold in the range is zero.
                self.notes.append("sign before a comparison with zero is unnecessary")
                value = 0.0
                if not self.loose:
                    break
                # Not exact: the sign of an infinite value is finite, so that row is not missing.
                chain = _relag(body[:-1], lag)
            elif last.get("op") == "sign" and ((op == ">" and -1 <= value < 0)
                                               or (op == "<" and 0 < value <= 1)):
                # Exact (GEN-01C, C30): the other step of a sign. Every threshold in the range
                # selects the same rows, so the end of the range stands for all of them.
                value = -1.0 if op == ">" else 1.0
                if not self.loose:
                    break
                # Not exact: without the sign this is a comparison with zero, which parts at zero.
                chain, value = _relag(body[:-1], lag), 0.0
            elif self.loose and last.get("op") == "sq" and value > 0:
                # Not exact: x*x > v and |x| > sqrt(v) differ where rounding moves the threshold.
                chain, value = _relag(body[:-1] + [{"op": "abs"}], lag), math.sqrt(value)
            elif self.loose and last.get("op") == "diff" and value == 0 and len(body) == 1 \
                    and self.vocab[concept]["kind"] in T.POSITIVE and not self.vocab[concept]["derive"]:
                # Not exact: a log return is missing where the series is not positive, and the
                # logarithm can round two different values to one.
                chain = _relag([{"op": "logret", "k": last["k"]}], lag)
            else:
                break
        return _constant(last, op, value) or {"feature": self.alias(concept, chain), "op": op,
                                              "value": float(value) + 0.0}

    def relative(self, a, op, b):
        if op == "<":
            a, b = b, a
        (ca, cha), (cb, chb) = self.feats[a], self.feats[b]
        (ba, la), (bb, lb) = _lagless(cha), _lagless(chb)
        if ca == cb and cha == chb:
            return _UNSAT
        if ca == cb and ba == bb and la != lb:
            # Exact: a relative atom is the sign of a difference, and this is that difference.
            self.notes.append("above its own lagged value is a positive difference")
            k, op2 = abs(la - lb), ">" if lb > la else "<"
            chain = simplify_chain(_relag(ba + [{"op": "diff", "k": k}], min(la, lb)))[0]
            return self.threshold(ca, chain, op2, 0.0)
        if self.loose and ca == cb and la == lb:
            # Not exact: a z-score is missing on a constant window, where the comparison is false.
            if bb[:-1] == ba and bb and bb[-1]["op"] == "rmean" and bb[-1]["w"] >= 5:
                return self.threshold(ca, _relag(ba + [{"op": "zscore", "w": bb[-1]["w"]}], la), ">", 0.0)
            if ba[:-1] == bb and ba and ba[-1]["op"] == "rmean" and ba[-1]["w"] >= 5:
                return self.threshold(ca, _relag(bb + [{"op": "zscore", "w": ba[-1]["w"]}], la), "<", 0.0)
        return {"feature": self.alias(ca, cha), "op": ">", "than": self.alias(cb, chb)}

    def product(self, names, op, value):
        parts = []
        for name in names:
            concept, chain = self.feats[name]
            body, lag = _lagless(chain)
            if body and body[-1]["op"] == "neg":
                chain, op, value = _relag(body[:-1], lag), _FLIP[op], -value
                self.notes.append("neg folded into the comparison")
            parts.append(self.alias(concept, chain))
        if parts[0] == parts[1]:
            self.issues.append("degenerate: a product of a feature with itself is its square")
        return {"product": sorted(parts), "op": op, "value": float(value) + 0.0}

    def negate(self, c):
        """Canonical negation. De Morgan is exact because a row is missing as soon as one part is."""
        if c in (_VACUOUS, _UNSAT):
            return _UNSAT if c == _VACUOUS else _VACUOUS
        if "not" in c:
            self.notes.append("double negation removed")
            return c["not"]
        for kind, dual in (("all", "any"), ("any", "all")):
            if kind in c:
                return self.join(dual, [self.negate(p) for p in c[kind]])
        if self.loose and "feature" in c and "value" in c:
            return {**c, "op": _FLIP[c["op"]]}      # not exact: `not (x > v)` holds at x == v
        if "feature" in c and "value" in c:
            # Exact (GEN-01C, C30): a sign takes three values, so the negation of a comparison
            # on it is the comparison with its other step and needs no `not`.
            body, _ = _lagless(self.table[c["feature"]]["transforms"])
            step = {(">", 0.0): ("<", 1.0), ("<", 1.0): (">", 0.0),
                    ("<", 0.0): (">", -1.0), (">", -1.0): ("<", 0.0)}.get((c["op"], c["value"]))
            if body and body[-1]["op"] == "sign" and step:
                return {**c, "op": step[0], "value": step[1]}
        return {"not": c}

    def expr(self, e):
        """Canonical expression, or one of the two constants."""
        if "score" in e:
            return {"score": self.alias(*self.feats[e["score"]])}
        if "product" in e:
            return self.product(e["product"], e["op"], e["value"])
        if "than" in e:
            return self.relative(e["feature"], e["op"], e["than"])
        if "feature" in e:
            return self.threshold(*self.feats[e["feature"]], e["op"], e["value"])
        if "not" in e:
            return self.negate(self.expr(e["not"]))
        kind = "all" if "all" in e else "any"
        parts = []
        for child in e[kind]:
            c = self.expr(child)
            if c in (_VACUOUS, _UNSAT):
                if (c == _UNSAT) == (kind == "all"):
                    return c
                # Dropping it would change which rows are missing, so it is a defect instead.
                self.issues.append(f"degenerate: a part of `{kind}` is "
                                   f"{'always' if c == _VACUOUS else 'never'} true")
                continue
            parts += c[kind] if kind in c else [c]
        return self.join(kind, parts)

    @staticmethod
    def _decided(kind, kept, rest):
        """True if the parts contradict (`all`) or exhaust (`any`) each other on every row.

        Bounds on one feature are intervals. A negated bound is the closed opposite bound:
        `not (x > v)` is x <= v wherever x is known. A part together with its own negation
        decides any other kind of comparison. Sound and not complete: a state that is never
        true for a reason that needs two features is not found here.
        """
        lows, highs = {}, {}                       # feature -> [(value, strict)]
        for (f, op), x in kept.items():
            (lows if op == ">" else highs).setdefault(f, []).append((x, True))
        for c in rest.values():
            inner = c.get("not")
            if not isinstance(inner, dict):
                continue
            if "value" in inner and "feature" in inner:
                (highs if inner["op"] == ">" else lows).setdefault(inner["feature"], []).append(
                    (inner["value"], False))
            elif digest(inner) in rest:
                return True
        for f in set(lows) & set(highs):
            if kind == "all":                      # the tightest bounds leave nothing between them
                (lo, ls), (hi, hs) = max(lows[f]), min(highs[f], key=lambda b: (b[0], not b[1]))
                if lo > hi or (lo == hi and (ls or hs)):
                    return True
            else:                                  # the loosest bounds leave nothing outside them
                lo, ls = min(lows[f])
                hi, hs = max(highs[f], key=lambda b: (b[0], not b[1]))
                if lo < hi or (lo == hi and not (ls and hs)):
                    return True
        return False

    def join(self, kind, parts):
        """Flattened, deduplicated, sorted `all`/`any`, with bounds on one feature merged.

        GEN-01C (C27): a negated bound is the closed bound on the other side (`not (x > v)` is
        x <= v wherever x is known), so it is merged like any other: on each side of a feature
        one bound is kept, the tightest in `all` and the loosest in `any`, and at one value the
        strict bound is the tighter of the two. Exact: all the bounds read one feature, so the
        missing rows are the same."""
        sides, rest, flat = {}, {}, []
        for c in parts:
            if c in (_VACUOUS, _UNSAT):
                if (c == _UNSAT) == (kind == "all"):
                    return c
                continue
            flat += c[kind] if kind in c else [c]
        for c in flat:
            inner = c.get("not") if isinstance(c.get("not"), dict) else {}
            if "value" in c and "feature" in c:
                sides.setdefault((c["feature"], c["op"] == ">"), []).append((c["value"], True))
            elif "value" in inner and "feature" in inner:
                sides.setdefault((inner["feature"], inner["op"] == "<"), []).append((inner["value"], False))
            else:
                rest[digest(c)] = c
        kept = {}
        for (f, low), found in sides.items():
            if len(set(found)) > 1:
                self.notes.append("a bound implied by another bound on the same feature was dropped")
            # (value, strict) of the bound that stays; `low` bounds are x > v and x >= v.
            value, strict = (max(found) if low else min(found, key=lambda b: (b[0], not b[1]))) \
                if kind == "all" else (min(found) if low else max(found, key=lambda b: (b[0], not b[1])))
            if strict:
                kept[(f, ">" if low else "<")] = value
            else:
                c = {"not": {"feature": f, "op": "<" if low else ">", "value": value}}
                rest[digest(c)] = c
        if self._decided(kind, kept, rest):
            return _UNSAT if kind == "all" else _VACUOUS
        out = [{"feature": f, "op": op, "value": x} for (f, op), x in kept.items()] + list(rest.values())
        if not out:
            return _VACUOUS if kind == "all" else _UNSAT
        return out[0] if len(out) == 1 else {kind: sorted(out, key=digest)}


def _aliases(e, out):
    if isinstance(e, dict):
        for k, x in e.items():
            if k in ("feature", "than", "score"):
                out.add(x)
            elif k == "product":
                out.update(x)
            elif k in ("all", "any"):
                for c in x:
                    _aliases(c, out)
            elif k == "not":
                _aliases(x, out)
    return out


def _mirror(c, when, direction, outside):
    """One orientation for a state and its complement (single comparisons only)."""
    flip = False
    if "score" in when:
        f = c.table[when["score"]]
        body, lag = _lagless(f["transforms"])
        if body and body[-1]["op"] == "neg":
            when, flip = {"score": c.alias(f["concept"], _relag(body[:-1], lag))}, True
    elif "than" in when and when["feature"] > when["than"]:
        when, flip = {"feature": when["than"], "op": ">", "than": when["feature"]}, True
    elif "value" in when and when["op"] == "<":
        when, flip = {**when, "op": ">"}, True
    if flip:
        direction, outside = _NEG.get(direction, direction), _NEG.get(outside, outside)
    return when, direction, outside


def canonical(n, vocab=None, mode="exact"):
    """Canonical computation-free core of a hypothesis, with its direction, notes and issues.

    In mode "exact" `core` is equal only for hypotheses that select the same rows for every
    input: renamed features, reordered commutative parts, merged lags, a `neg` folded into a
    comparison, "above its own value k bars ago" written as a difference, De Morgan. The modes
    "ties" and "mirror" (see MODES) rewrite further and are for relating hypotheses, never for
    merging them. `notes` name removed operations (unnecessary transformations). `issues` are
    reasons the hypothesis cannot be a research question: a state or regime that is never or
    always true, a part of a joint state that is, a regime that excludes or implies the state,
    a control that is the signal.
    """
    vocab = vocab or T.vocabulary()
    c = _Canon(n, vocab, mode)
    direction, outside = n["expected"]["direction"], n["expected"]["outside"]
    when = c.expr(n["when"])
    given = None if n["given"] is None else c.expr(n["given"])
    if when in (_VACUOUS, _UNSAT):
        c.issues.append(f"{when}: the state in `when` is {'always' if when == _VACUOUS else 'never'} true")
        when = None
    if given in (_VACUOUS, _UNSAT):
        c.issues.append(f"{given}: the regime in `given` is {'always' if given == _VACUOUS else 'never'} true")
        given = None
    if when is not None and given is not None \
            and not {"any", "not", "score"} & (set(when) | set(given)):
        kept = list(c.notes)                       # the joint check must not leave notes behind
        both = c.join("all", (when.get("all") or [when]) + (given.get("all") or [given]))
        c.notes = kept
        if both == _UNSAT:
            c.issues.append("unsatisfiable: the state cannot occur inside the regime")
        elif digest(both) == digest(given):
            c.issues.append("vacuous: the regime already implies the state")
    if mode == "mirror" and when is not None:
        when, direction, outside = _mirror(c, when, direction, outside)
    controls = sorted({c.alias(*c.feats[x]) for x in n["controls"]})
    rivals = [[c.alias(*c.feats[r["control"]]) if r["control"] else None, r["predicts"]]
              for r in n["rivals"] if r["control"] or r["predicts"]]
    used = _aliases(when, set()) | _aliases(given, set())
    if set(controls) & _aliases(when, set()):
        c.issues.append("degenerate: a control is also the signal")
    core = {"features": {a: c.table[a] for a in sorted(used | set(controls))},
            "when": when, "given": given, "versus": n["versus"], "controls": controls,
            "target": {k: n["target"][k] for k in ("kind", "horizon", "concept")},
            "decision": n["decision"],
            # Rows a study may use are part of what is computed; the zone is an access level.
            "data": {k: n["data"][k] for k in ("frequency", "min_grade", "max_staleness_bars")}}
    return {"core": core, "direction": direction, "outside": outside,
            "rivals": sorted(rivals, key=digest), "notes": sorted(set(c.notes)),
            "issues": sorted(set(c.issues))}


def hypothesis_id(n):
    """Identity of the full document, text and provenance included."""
    return digest(n)


def structure_id(n, vocab=None, mode="exact"):
    """Identity of what is compared with what: the computation. Text, labels, direction,
    falsifier and provenance are excluded. Modes other than "exact" give relation keys."""
    return digest(canonical(n, vocab, mode)["core"])


def claim_id(n, vocab=None, mode="exact"):
    """The computation plus everything a claim stakes on it: the predicted direction, the
    useful effect, what would refute it, the rival tests it names and the taxonomy mechanism
    it is made under. Equal only for exact duplicates: another prediction on one computation
    is a competing claim, and another mechanism is another explanation of it."""
    c = canonical(n, vocab, mode)
    return digest([c["core"], c["direction"], c["outside"], n["expected"]["minimum_effect"],
                   n["falsifier"]["refuted_by"], c["rivals"], n["mechanism"]["ref"]])


def _quantities(core, expr, vocab):
    return sorted({vocab[core["features"][a]["concept"]]["quantity"] for a in _aliases(expr, set())})


def bet_id(n, vocab=None):
    """Coarse economic identity: which quantities are set against which target, and how.

    Free of transforms, windows, thresholds, sides and horizon. Deliberately coarse: momentum
    and reversal, the upper and the lower tail, a level and its change are one bet. It is a
    bookkeeping unit for dependence (the counterpart of `lab.spec.concept_key` on economic
    quantities) and must not be used to discard anything; `form_id` is the finer unit.
    """
    vocab = vocab or T.vocabulary()
    core = canonical(n, vocab)["core"]
    return digest({"signal": _quantities(core, core["when"], vocab),
                   "regime": _quantities(core, core["given"], vocab),
                   "controls": sorted({vocab[core["features"][a]["concept"]]["quantity"]
                                       for a in core["controls"]}),
                   "versus": core["versus"],
                   "target": [core["target"]["concept"], core["target"]["kind"]]})[:20]


def _shape(core, e, role, vocab, out):
    """Parameter-free description of every comparison in an expression."""
    def view(alias):
        f = core["features"][alias]
        body, lag = _lagless(f["transforms"])
        return [vocab[f["concept"]]["quantity"], [t["op"] for t in body], bool(lag)]
    if not isinstance(e, dict):
        return out
    if "score" in e:
        out.append([role, "score", view(e["score"])])
    elif "product" in e:
        out.append([role, "product", sorted(view(a) for a in e["product"]), e["op"], e["value"] == 0])
    elif "than" in e:
        out.append([role, "relative", view(e["feature"]), view(e["than"])])
    elif "feature" in e:
        out.append([role, "level", view(e["feature"]), e["op"], e["value"] == 0])
    elif "not" in e:
        _shape(core, e["not"], role + ":not", vocab, out)
    else:
        kind = "all" if "all" in e else "any"
        for part in e[kind]:
            _shape(core, part, f"{role}:{kind}", vocab, out)
    return out


def form_id(n, vocab=None):
    """The bet and the shape of the response it claims, free of numbers.

    Equal for parameterisations of one construction (another window, threshold or lag length);
    different for the other tail, a split at zero against a tail, a change against a level, a
    two-sided (`abs`) against a one-sided state, a lagged against an unlagged state, and the
    two deferral schedules. The unit inside which variants are ordered, never discarded.
    """
    vocab = vocab or T.vocabulary()
    core = canonical(n, vocab)["core"]
    shape = _shape(core, core["when"], "when", vocab, []) + _shape(core, core["given"], "given", vocab, [])
    return digest({"bet": bet_id(n, vocab), "shape": sorted(shape, key=digest),
                   "off": core["decision"] and core["decision"]["off"]})[:20]


def mechanism_key(n, vocab=None):
    """Mechanism groups of signal and regime, and the target class: closely related ideas."""
    vocab = vocab or T.vocabulary()
    core = canonical(n, vocab)["core"]
    group = lambda e: sorted({vocab[core["features"][a]["concept"]]["group"]
                              for a in _aliases(e, set())})
    return digest([group(core["when"]), group(core["given"]), n["target"]["class"]])[:20]


def association(n, vocab=None):
    """(concept, +1 or -1) for a claim with one orientation: a directional claim about a single
    state of one concept says the target rises (+1) or falls (-1) with that concept. None for
    two-sided claims, joint states and transforms that discard the sign of the concept."""
    c = canonical(n, vocab)
    when, feats = c["core"]["when"] or {}, c["core"]["features"]
    if c["direction"] not in ("+", "-") or "feature" not in when or "value" not in when:
        return None
    f = feats[when["feature"]]
    ops = [t["op"] for t in f["transforms"]]
    if set(ops) & {"abs", "sq", "rstd"} or not set(ops) <= set(F.REGISTRY):
        return None
    side = (1 if when["op"] == ">" else -1) * (-1) ** ops.count("neg")
    return f["concept"], side * (1 if c["direction"] == "+" else -1)


def _depth(e):
    if not isinstance(e, dict) or not {"all", "any", "not"} & set(e):
        return 1 if e else 0
    kids = e.get("all") or e.get("any") or [e["not"]]
    return 1 + max(_depth(k) for k in kids)


def _atoms(e):
    if not isinstance(e, dict):
        return 0
    if {"all", "any"} & set(e):
        return sum(_atoms(k) for k in (e.get("all") or e.get("any")))
    return _atoms(e["not"]) if "not" in e else 2 if "product" in e else 1


def _values(e, out):
    if isinstance(e, dict):
        if "value" in e:
            out.append(e["value"])
        for k in ("all", "any"):
            for c in e.get(k, []):
                _values(c, out)
        if "not" in e:
            _values(e["not"], out)
    return out


def complexity(n, vocab=None):
    """How much a hypothesis asks of a reader and of the data, counted on the canonical core.

    quantities: distinct economic quantities; atoms: comparisons, a product counting as two;
    ops: the longest transform chain; parameters: free numbers (transform parameters, non-zero
    thresholds, horizon); depth: nesting of boolean operators; level: elements above nothing,
    so a bare single state is level 1 and every component of a hypothesis is at a lower level.
    """
    vocab = vocab or T.vocabulary()
    core = canonical(n, vocab)["core"]
    feats = core["features"].values()
    values = _values(core["when"], []) + _values(core["given"], [])
    out = {
        "quantities": len({vocab[f["concept"]]["quantity"] for f in feats}),
        "atoms": _atoms(core["when"]) + _atoms(core["given"]),
        "ops": max((len(f["transforms"]) for f in feats), default=0),
        "parameters": sum(len(t) - 1 for f in feats for t in f["transforms"])
        + sum(v != 0 for v in values) + 1,
        "depth": max(_depth(core["when"]), _depth(core["given"])),
        "controls": len(core["controls"])}
    out["level"] = out["atoms"] + out["controls"] + (core["versus"] == "outside")
    out["over"] = sorted(k for k, cap in BUDGET.items() if out[k] > cap)
    return out


def relations(n, vocab=None):
    """Relation types of the taxonomy that the structure of a hypothesis shows."""
    vocab = vocab or T.vocabulary()
    core = canonical(n, vocab)["core"]
    when, given, feats = core["when"] or {}, core["given"], core["features"]
    signal = _aliases(when, set())
    groups = {vocab[f["concept"]]["group"] for f in feats.values()}
    out = set()
    if len({vocab[f["concept"]]["quantity"] for f in feats.values()}) == 1 and given is None:
        out.add("single")
    if len(groups) > 1:
        out.add("cross_domain")
    if given is not None:
        out.add("conditional")
    if {"all", "any", "product"} & set(when):
        out.add("interaction")
    ops = {c["op"] for c in when.get("all", []) if "value" in c and "feature" in c}
    if "product" in when or "than" in when or (ops == {">", "<"} and len(signal) > 1):
        out.add("divergence")
    if any(_lagless(feats[a]["transforms"])[1] for a in signal):
        out.add("lead_lag")
    if core["versus"] == "outside":
        out.add("regime_dependent")
        if all(vocab[feats[a]["concept"]]["kind"] == "event" for a in _aliases(given, set())):
            out.add("behaviour_change")
    return sorted(out)


# -- reference semantics ----------------------------------------------------------------------
class Unsupported(ValueError):
    """The reference evaluator has no implementation of a declared operator."""


def series(concept, transforms, cols, vocab=None, lags=None):
    """Reference values of a feature. `cols` maps concepts to arrays; a derived concept that
    has no column is computed from its definition. A value is used `lags[concept]` bars late."""
    vocab, lags = vocab or T.vocabulary(), lags or {}

    def chain(x, steps):
        for t in steps:
            if t["op"] not in F.REGISTRY:
                raise Unsupported(f"transform:{t['op']}")
            x = F.apply(x, t)
        return x

    def base(c):
        if c in cols:
            return F.lag(np.asarray(cols[c], dtype=float), lags.get(c, 0))
        d = vocab[c]["derive"]
        if not d:
            raise KeyError(c)
        if "from" in d:
            return chain(base(d["from"]), d["transforms"])
        with np.errstate(all="ignore"):
            return COMBINE[d["op"]](*[chain(base(x["concept"]), x["transforms"]) for x in d["args"]])
    return chain(base(concept), transforms)


def evaluate(expr, feats, cols, vocab=None, lags=None):
    """Reference semantics of an expression: 1.0, 0.0 or NaN (missing) for every row.

    `feats` maps the names an expression uses to {"concept", "transforms"}.

    - A feature is missing where lab.features leaves it missing or it is not finite.
    - `{feature, op, value}` is missing where the feature is; comparisons are strict, so a
      value equal to its threshold satisfies neither `>` nor `<`.
    - `{feature, op, than}` is the sign of the difference of the two features, and
      `{product, op, value}` compares their product; both are missing where the result is.
    - `not` is missing where its operand is, and otherwise true exactly where it is false:
      `not (x > v)` holds at x == v.
    - `all` and `any` are missing as soon as one part is missing (no row is used on partial
      information), and otherwise conjunction and disjunction.
    - `{score}` is the feature value itself.
    """
    def val(name):
        return series(feats[name]["concept"], feats[name]["transforms"], cols, vocab, lags)

    def flag(x, op, v):
        with np.errstate(invalid="ignore"):
            hit = x > v if op == ">" else x < v
        return np.where(np.isfinite(x), hit.astype(float), np.nan)
    with np.errstate(all="ignore"):
        if "score" in expr:
            x = val(expr["score"])
            return np.where(np.isfinite(x), x, np.nan)
        if "product" in expr:
            return flag(val(expr["product"][0]) * val(expr["product"][1]), expr["op"], expr["value"])
        if "than" in expr:
            return flag(val(expr["feature"]) - val(expr["than"]), expr["op"], 0.0)
        if "feature" in expr:
            return flag(val(expr["feature"]), expr["op"], expr["value"])
        if "not" in expr:
            return 1.0 - evaluate(expr["not"], feats, cols, vocab, lags)
        parts = [evaluate(e, feats, cols, vocab, lags) for e in expr.get("all") or expr["any"]]
        return np.prod(parts, axis=0) if "all" in expr else 1.0 - np.prod([1.0 - p for p in parts], axis=0)


def state(n, cols, vocab=None, lags=None, canon=None):
    """(when, given) of a normalised hypothesis on columns, exactly as written, or (`canon` one
    of MODES) from its canonical core. `given` is None when there is no regime."""
    if canon:
        core = canonical(n, vocab, canon)["core"]
        feats, when, given = core["features"], core["when"], core["given"]
    else:
        feats, when, given = {f["name"]: f for f in n["features"]}, n["when"], n["given"]
    return (evaluate(when, feats, cols, vocab, lags),
            None if given is None else evaluate(given, feats, cols, vocab, lags))


# -- data requirements ------------------------------------------------------------------------
def leaves(concept, vocab):
    """[(column concept, transform chain)] a concept is computed from; itself if it has no
    definition."""
    d = vocab[concept]["derive"]
    if not d:
        return [(concept, [])]
    if "from" in d:
        return [(c, chain + d["transforms"]) for c, chain in leaves(d["from"], vocab)]
    return [(c, chain + x["transforms"]) for x in d["args"] for c, chain in leaves(x["concept"], vocab)]


def requirements(n, vocab=None):
    """What the hypothesis needs from data, derived from its content and its declarations."""
    vocab = vocab or T.vocabulary()
    look_of = lambda chain: sum(t.get("k", t.get("w", 1) - 1) for t in chain)
    concepts, look = set(), 0
    for f in n["features"]:
        for c, chain in leaves(f["concept"], vocab):
            concepts.add(c)
            look = max(look, look_of(chain + f["transforms"]))
    concepts.add(n["target"]["concept"])
    return {"concepts": sorted(concepts), "domains": n["data"]["domains"],
            "groups": sorted({vocab[f["concept"]]["group"] for f in n["features"]}),
            "lookback_bars": look, "maturity_bars": n["target"]["horizon"] + 1,
            "min_history_bars": max(n["data"]["min_history_bars"] or 0,
                                    look + n["target"]["horizon"] + 1),
            "min_grade": n["data"]["min_grade"], "max_staleness_bars": n["data"]["max_staleness_bars"],
            "zone": n["data"]["zone"], "frequency": n["data"]["frequency"]}


_GRADES = ("unknown", "assumed", "verified", "synthetic")      # lab.pit.store.GRADES
_USE = {"explore": "explore", "reserve": "evaluate", "prospective": "evaluate"}   # lab.pit USES


def eligible(n, catalog, vocab=None):
    """Reasons a hypothesis cannot be studied on the data a catalog describes ([] if it can).

    `catalog[concept]` = {"history_bars", "grade", "uses", "staleness_bars"}: plain data that a
    snapshot manifest and the source permission registry (lab.pit) can supply. A concept that
    is absent is unavailable: nothing is assumed, substituted or interpolated. A derived
    concept is available if the catalog lists it (a builder supplies the column) or lists
    everything it is computed from.
    """
    vocab = vocab or T.vocabulary()
    need, out = requirements(n, vocab), []
    wanted = {n["target"]["concept"]}
    for f in n["features"]:
        wanted |= {f["concept"]} if f["concept"] in catalog else {c for c, _ in leaves(f["concept"], vocab)}
    for concept in sorted(wanted):
        c = catalog.get(concept)
        if c is None:
            out.append(f"{concept}: not available")
            continue
        if c.get("history_bars", 0) < need["min_history_bars"]:
            out.append(f"{concept}: {c.get('history_bars', 0)} bars of history, "
                       f"{need['min_history_bars']} needed")
        if need["min_grade"] and _GRADES.index(c.get("grade", "unknown")) < _GRADES.index(need["min_grade"]):
            out.append(f"{concept}: knowledge-time grade {c.get('grade', 'unknown')} below "
                       f"{need['min_grade']}")
        if _USE[need["zone"]] not in c.get("uses", ()):
            out.append(f"{concept}: not permitted for use '{_USE[need['zone']]}'")
        if need["max_staleness_bars"] is not None \
                and c.get("staleness_bars", 0) > need["max_staleness_bars"]:
            out.append(f"{concept}: stale by {c['staleness_bars']} bars")
    return out


# -- decomposition ----------------------------------------------------------------------------
def _derive(n, role, **changes):
    """A simpler hypothesis cut from `n`: unused features dropped, text and lineage rewritten."""
    h = {**n, **changes}
    h["controls"] = h["controls"] if h["versus"] == "controls" else []
    used = _names(h["when"]) | _names(h["given"]) | set(h["controls"])
    h["features"] = [f for f in n["features"] if f["name"] in used]
    keep = role in ("inside", "uncontrolled")
    h["title"] = f"[{role}] {n['title']}"[:200]
    h["mechanism"] = {**n["mechanism"], "statement": f"Component ({role}) of: "
                      f"{n['mechanism']['statement']}"[:LIMITS["text"]]}
    h["expected"] = {"direction": n["expected"]["direction"] if keep else "any",
                     "outside": "any" if h["versus"] == "outside" else None,
                     "minimum_effect": n["expected"]["minimum_effect"] if keep else None}
    h["falsifier"] = {"statement": "The component shows no relation to the target.",
                      "refuted_by": ["no_effect_at_power"]}
    h["rivals"], h["assumptions"] = [], []
    h["data"] = {k: v for k, v in n["data"].items() if k != "domains"}
    h["provenance"] = {**n["provenance"], "parents": [hypothesis_id(n)]}
    return h


def components(n, vocab=None):
    """The simpler hypotheses a hypothesis is made of: [{"role", "hypothesis"}], normalised.

    One element is removed at a time, so the result is the set of parents in a lattice whose
    bottom is the single state. `rival:<i>` is the opposite kind of member: the hypothesis
    tested after removing what a rival explanation names, which is how a competing explanation
    becomes a computation.
    """
    out = []
    add = lambda role, **changes: out.append((role, _derive(n, role, **changes)))
    when, given = n["when"], n["given"]
    if n["versus"] == "controls":
        add("uncontrolled", versus="rest")
    if n["versus"] == "outside":
        add("inside", versus="rest")
        add("outside", versus="rest", given={"not": given})
    elif given is not None:
        add("unconditional", given=None)
    if given is not None:
        add("regime", when=given, given=None, versus="rest")
    for kind in ("all", "any"):
        parts = when.get(kind, [])
        for i in range(len(parts)):
            rest = parts[:i] + parts[i + 1:]
            add(f"without:{i}", when=rest[0] if len(rest) == 1 else {kind: rest})
    if "product" in when:
        for i, name in enumerate(when["product"]):
            add(f"factor:{i}", when={"feature": name, "op": ">", "value": 0.0})
    if n["versus"] == "rest":
        for i, r in enumerate(n["rivals"]):
            if r["control"] and r["control"] not in _names(when):
                add(f"rival:{i}", versus="controls", controls=[r["control"]])
    done = []
    for role, h in out:
        m, errors = validate(h, vocab)
        if not errors and not canonical(m, vocab)["issues"]:
            done.append({"role": role, "hypothesis": m})
    return done


def ancestors(n, vocab=None):
    """Every simpler hypothesis below `n`, each once (by structure), nearest first."""
    seen, out, queue = {structure_id(n, vocab)}, [], [n]
    while queue:
        for c in components(queue.pop(0), vocab):
            sid = structure_id(c["hypothesis"], vocab)
            if not c["role"].startswith("rival") and sid not in seen:
                seen.add(sid)
                out.append(c["hypothesis"])
                queue.append(c["hypothesis"])
    return out


# -- lowering to contract v1 ------------------------------------------------------------------
_QUESTION = {
    "forward_log_return": "Does this state at the close predict the forward return relative to "
                          "an always-on position of the same average size?",
    "forward_min_return": "Does this state at the close predict the minimum forward return "
                          "relative to an always-on position of the same average size?",
}


def plan(concept, vocab, binding):
    """How a concept is obtained from bound columns: (column, chain, None), or (None, [], need)
    when its definition uses something the engine lacks. LowerError if a column is unbound."""
    if concept in binding:
        return binding[concept], [], None
    d = vocab[concept]["derive"]
    if not d:
        raise LowerError(f"concept {concept} is not bound to a column")
    if "from" in d:
        source, chain, need = plan(d["from"], vocab, binding)
        return source, chain + d["transforms"], need
    for x in d["args"]:
        plan(x["concept"], vocab, binding)
    return None, [], f"combinator:{d['op']}"


def pending(n, vocab=None):
    """Proposed, unapproved vocabulary a hypothesis uses (sorted ids): never executable."""
    vocab = vocab or T.vocabulary()
    used = {f["concept"] for f in n["features"]} | {n["target"]["concept"]} \
        | {t["op"] for f in n["features"] for t in f["transforms"]}
    used |= {c for f in n["features"] for c, _ in leaves(f["concept"], vocab)}
    if n["mechanism"]["ref"]:
        used.add(n["mechanism"]["ref"])
    return sorted(used & vocab.pending)


def lower(n, binding, dataset, family, vocab=None):
    """Contract-v1 experiment specs for a hypothesis, or what is missing.

    binding: {concept: dataset column}. A derived concept is computed from its base column
    unless the binding names a column for it. Returns {"status", "needs", "specs"} with status
    "v1" (one spec is the hypothesis), "partial" (specs exist, but the claim is a contrast the
    present contract cannot state), "needs_core02" (no spec; `needs` names the capability) or
    "unapproved" (no spec; it uses vocabulary that is proposed and not approved). LowerError
    when the binding lacks a column. Nothing is approximated: a hypothesis that is not
    expressible yields no spec, and its `components` can be lowered instead.

    The declared direction is recorded and not acted on: `expected_sign` is "any", because in
    the present engine a sign selects a one-sided family test, and how a declared direction is
    treated is for the accepted inference to decide.
    """
    vocab = vocab or T.vocabulary()
    waiting = pending(n, vocab)
    if waiting:
        return {"status": "unapproved", "needs": [f"approval:{x}" for x in waiting], "specs": []}
    c = canonical(n, vocab)
    core, needs = c["core"], []
    if c["issues"]:
        raise GrammarError(c["issues"])

    def feature(alias, name):
        f = core["features"][alias]
        source, chain, need = plan(f["concept"], vocab, binding)
        chain = chain + f["transforms"]
        needs.extend([need] if need else [])
        needs.extend(f"transform:{t['op']}" for t in chain if t["op"] not in F.REGISTRY)
        if len(chain) > 8:
            needs.append("transform_chain_length")
        return {"name": name, "source": source, "transforms": chain}

    feats, when, given = [], core["when"], core["given"]
    if "score" in when:
        feats.append(feature(when["score"], "x0"))
        signal, position = {"kind": "feature", "feature": "x0"}, {"kind": "score"}
    elif "product" in when:
        feats += [feature(a, f"x{i}") for i, a in enumerate(when["product"])]
        signal = {"kind": "product", "features": ["x0", "x1"]}
        position = {"kind": "threshold", "op": when["op"], "value": when["value"]}
    elif "feature" in when and "than" not in when:
        feats.append(feature(when["feature"], "x0"))
        signal = {"kind": "feature", "feature": "x0"}
        position = {"kind": "threshold", "op": when["op"], "value": when["value"]}
    else:
        needs.append("feature_arithmetic" if "than" in when else "boolean_state")
        signal = position = None
        for a in sorted(_aliases(when, set())):
            feature(a, "x")
    condition = None
    if given is not None:
        if "feature" in given and "than" not in given:
            feats.append(feature(given["feature"], "c"))
            condition = {"feature": "c", "op": given["op"], "value": given["value"]}
        else:
            needs.append("boolean_condition")
            for a in sorted(_aliases(given, set())):
                feature(a, "c")
    baseline = {"kind": "exposure_matched"}
    if core["controls"]:
        feats += [feature(a, f"k{i}") for i, a in enumerate(core["controls"])]
        baseline = {"kind": "controls", "features": [f"k{i}" for i in range(len(core["controls"]))],
                    "min_train": 250}
    kind, ext = core["target"]["kind"], {}
    if core["decision"]:
        from . import decision as D
        kind = "forward_log_return"
        ext[D.TASK] = {"decision": D.deferral_problem(core["decision"]["deadline"]),
                       "policy": {"on": "now", "off": core["decision"]["off"]}}
    elif kind not in V1_TARGETS:
        needs.append(f"target:{kind}")
    if core["target"]["concept"] not in binding:
        raise LowerError(f"concept {core['target']['concept']} is not bound to a column")
    if n["data"]["min_grade"]:
        ext["DATA-01"] = {"min_grade": n["data"]["min_grade"]}
    if n["data"]["max_staleness_bars"] is not None:
        needs.append("staleness_filter")
    needs = sorted(set(needs))
    if needs:
        return {"status": "needs_core02", "needs": needs, "specs": []}

    pr = {k: v for k, v in n["provenance"].items() if v is not None and k in (
        "origin", "generator", "generator_version", "model", "prompt_sha256", "knowledge_cutoff",
        "context_sha256")}
    read = [vocab[core["features"][a]["concept"]] for a in sorted(_aliases(when, set()))]
    here = {"hypothesis": hypothesis_id(n), "structure": digest(core), "claim": claim_id(n, vocab),
            "form": form_id(n, vocab), "bet": bet_id(n, vocab),
            "mechanism": n["mechanism"]["ref"], "class": n["target"]["class"],
            "level": complexity(n, vocab)["level"], "groups": requirements(n, vocab)["groups"],
            # What an admissibility matrix is indexed by: the kind of series the signal reads,
            # and whether it is computed from the price it is tested against.
            "kinds": sorted({c["kind"] for c in read}),
            "price_derived": any(c["domain"] == "price" for c in read),
            "refuted_by": n["falsifier"]["refuted_by"],
            "minimum_effect": n["expected"]["minimum_effect"],
            "taxonomy": vocab.sha256}

    def spec(role, cond, declared):
        doc = {
            "contract": CONTRACT, "title": f"{n['title'][:180]} [{role}]", "family": family,
            "evidence_level": "exploratory", "question": _QUESTION[kind],
            "hypothesis": {k: v for k, v in {
                "statement": n["mechanism"]["statement"], "mechanism": n["mechanism"]["channel"],
                "expected_sign": "any", "falsifier": n["falsifier"]["statement"]}.items()
                if v is not None},
            "provenance": pr, "data": {"dataset": dataset, "zone": n["data"]["zone"]},
            "features": [f for f in feats if f["name"] != "c" or cond is not None],
            "signal": signal, "position": position, "baseline": baseline,
            "target": {"source": binding[core["target"]["concept"]], "kind": kind,
                       "horizon": core["target"]["horizon"], "execution_lag": 1},
            "extensions": {**ext, TASK: {**here, "role": role, "declared_direction": declared}}}
        if cond is not None:
            doc["condition"] = cond
        return {"role": role, "spec": spec_normalize(doc)}

    if core["versus"] == "outside":
        # Contract v1 has no `<=`: the outside spec leaves out rows exactly at the threshold.
        other = {**condition, "op": _FLIP[condition["op"]]}
        return {"status": "partial", "needs": ["complement_condition", "contrast_inference"],
                "specs": [spec("inside", condition, c["direction"]),
                          spec("outside", other, c["outside"])]}
    return {"status": "v1", "needs": [], "specs": [spec("claim", condition, c["direction"])]}


def describe(vocab=None):
    """A compact description of the grammar for documentation and prompts. Data only."""
    ops = _ops(vocab or T.vocabulary())
    return {
        "grammar": GRAMMAR, "limits": LIMITS, "budget": BUDGET, "versus": list(VERSUS),
        "fields": {k: k in REQUIRED for k in TOP},
        "transforms": {op: [p[0] for p in params] for op, params in sorted(ops.items())},
        "declared_not_implemented": sorted(set(ops) - set(F.REGISTRY)),
        "expressions": [
            {"feature": "<name>", "op": "> or <", "value": "<number>"},
            {"feature": "<name>", "op": "> or <", "than": "<name>"},
            {"product": ["<name>", "<name>"], "op": "> or <", "value": "<number>"},
            {"score": "<name>"}, {"all": ["<expression>", "..."]},
            {"any": ["<expression>", "..."]}, {"not": "<expression>"}],
        "semantics": "comparisons are strict; a row is missing as soon as one input is missing; "
                     "`not (x > v)` holds at x == v",
        "targets": {k: list(v) for k, v in T.TARGETS.items()}, "v1_targets": list(V1_TARGETS),
        "directions": ["+", "-", "any"], "refuted_by": sorted(T.REFUTERS),
        "origins": list(ORIGINS)}
