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
    canonical              rewrites that remove equivalent spellings; issues; notes
    structure_id, claim_id, hypothesis_id, bet_id, mechanism_key
    complexity, relations, requirements, eligible
    components, ancestors  the simpler hypotheses a complex one is made of
    lower                  contract-v1 specs, or the missing capability

The format identifier ends in /0: a draft that GEN-01, CORE-02 and STAT-02 may still change.
"""
import math
import re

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
_DISCRETE = ("rank", "sign", "clip")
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
        if not isinstance(v, str) or not v.strip() or len(v) > limit \
                or any(ord(ch) < 32 and ch not in "\n\t" for ch in v):
            self.err(path, f"plain text of 1..{limit} characters required")
            return None
        return v.strip()

    def integer(self, v, path, lo, hi):
        if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
            self.err(path, f"integer in [{lo}, {hi}] required")
            return None
        return v

    def number(self, v, path, lo=-1e12, hi=1e12):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) \
                or not lo <= v <= hi:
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
def _transforms(v, raw, path):
    out = []
    for j, t in enumerate(v.items(raw, path, LIMITS["transforms"])):
        q = f"{path}[{j}]"
        if not isinstance(t, dict) or not isinstance(t.get("op"), str) or t["op"] not in TRANSFORMS:
            v.err(q, f"lookahead/unknown: op must be one of {sorted(TRANSFORMS)}")
            continue
        params = TRANSFORMS[t["op"]]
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
    v = _V()
    s = v.obj(doc, "h", TOP, REQUIRED)
    n = {"grammar": GRAMMAR}
    if s.get("grammar") != GRAMMAR:
        v.err("h.grammar", f"must be {GRAMMAR}")
    n["title"] = v.text(s.get("title"), "h.title", 200)
    m = v.obj(s.get("mechanism", {}), "h.mechanism", ("ref", "statement", "channel"),
              ("statement",))
    ref = m.get("ref")
    if ref is not None and (not isinstance(ref, str) or ref not in T.BY_ID):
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
                      "transforms": _transforms(v, f.get("transforms", []), p + ".transforms")})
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
def _lagless(chain):
    """(body, lag): canonical chains carry at most one lag, at the end."""
    if chain and chain[-1]["op"] == "lag":
        return chain[:-1], chain[-1]["k"]
    return chain, 0


def _relag(body, k):
    return body + ([{"op": "lag", "k": k}] if k else [])


def simplify_chain(transforms):
    """Canonical transform chain and the notes of what was removed.

    Every registry transform commutes with a shift, so lags are merged and moved to the end.
    `neg` moves to the end through odd transforms and disappears in front of even ones;
    idempotent pairs collapse. A note is written only when an operation was removed: those are
    the unnecessary transformations. Reordering alone is canonicalisation, not a finding.
    """
    out, notes = [dict(t) for t in transforms if not (t["op"] == "lag" and t["k"] == 0)], []
    if len(out) != len(transforms):
        notes.append("lag 0 does nothing")
    changed = True
    while changed:
        changed = False
        for i in range(len(out) - 1):
            a, b = out[i], out[i + 1]
            x, y, new, note = a["op"], b["op"], None, None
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
                new = [{"op": "clip", "lo": -b["hi"], "hi": -b["lo"]}, a]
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


def _continuous(concept, transforms, vocab):
    """True when ties at a threshold can be ignored, so `not (x > v)` may be read as `x < v`."""
    body, _ = _lagless(transforms)
    return vocab[concept]["kind"] != "event" and not (body and body[-1]["op"] in _DISCRETE)


def _constant(last, op, value):
    """A comparison that the range of the last transform decides without data, or None."""
    if last in ("abs", "sq"):
        return _VACUOUS if op == ">" and value < 0 else _UNSAT if op == "<" and value <= 0 else None
    if last == "rank":                                  # a trailing rank lies in (0, 1]
        if op == ">":
            return _VACUOUS if value <= 0 else _UNSAT if value >= 1 else None
        return _VACUOUS if value > 1 else _UNSAT if value <= 0 else None
    if last == "sign":
        if op == ">":
            return _VACUOUS if value < -1 else _UNSAT if value >= 1 else None
        return _VACUOUS if value > 1 else _UNSAT if value <= -1 else None
    return None


class _Canon:
    """Canonical expressions over content-named features. Collects notes and issues."""

    def __init__(self, n, vocab):
        self.vocab, self.notes, self.issues, self.table = vocab, [], [], {}
        self.feats = {}
        for f in n["features"]:
            chain, notes = simplify_chain(f["transforms"])
            self.notes += [f"{f['name']}: {x}" for x in notes]
            self.feats[f["name"]] = (f["concept"], chain)

    def alias(self, concept, chain):
        a = "f_" + digest([concept, chain])[:16]
        self.table[a] = {"concept": concept, "transforms": chain}
        return a

    def threshold(self, concept, chain, op, value):
        """One comparison of a transformed concept with a number, in canonical spelling."""
        while True:
            body, lag = _lagless(chain)
            last = body[-1]["op"] if body else None
            if last == "neg":
                chain, op, value = _relag(body[:-1], lag), _FLIP[op], -value
                self.notes.append("neg folded into the comparison")
            elif last == "sign" and ((op == ">" and 0 <= value < 1) or (op == "<" and -1 < value <= 0)):
                chain, value = _relag(body[:-1], lag), 0.0
                self.notes.append("sign before a comparison with zero is unnecessary")
            elif last == "sq" and value > 0:
                chain, value = _relag(body[:-1] + [{"op": "abs"}], lag), math.sqrt(value)
                self.notes.append("sq compared with a positive number is abs compared with its root")
            elif last == "diff" and value == 0 and len(body) == 1 \
                    and self.vocab[concept]["kind"] in T.POSITIVE and not self.vocab[concept]["derive"]:
                chain = _relag([{"op": "logret", "k": body[0]["k"]}], lag)   # same sign: one spelling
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
        if ca == cb and la == lb and bb[:-1] == ba and bb and bb[-1]["op"] == "rmean":
            self.notes.append("above its own trailing mean is a positive z-score")
            return self.threshold(ca, _relag(ba + [{"op": "zscore", "w": bb[-1]["w"]}], la), ">", 0.0)
        if ca == cb and la == lb and ba[:-1] == bb and ba and ba[-1]["op"] == "rmean":
            self.notes.append("its trailing mean above itself is a negative z-score")
            return self.threshold(ca, _relag(bb + [{"op": "zscore", "w": ba[-1]["w"]}], la), "<", 0.0)
        if ca == cb and ba == bb and la != lb:
            self.notes.append("above its own lagged value is a positive difference")
            k, op2 = abs(la - lb), ">" if lb > la else "<"
            return self.threshold(ca, _relag(ba + [{"op": "diff", "k": k}], min(la, lb)), op2, 0.0)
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
            c = self.expr(e["not"])
            if c in (_VACUOUS, _UNSAT):
                return _UNSAT if c == _VACUOUS else _VACUOUS
            if "not" in c:
                self.notes.append("double negation removed")
                return c["not"]
            if "feature" in c and "value" in c \
                    and _continuous(**self.table[c["feature"]], vocab=self.vocab):
                self.notes.append("negation folded into the comparison (ties ignored)")
                return {**c, "op": _FLIP[c["op"]]}
            return {"not": c}
        kind = "all" if "all" in e else "any"
        parts, dead, absorb = [], (_VACUOUS if kind == "all" else _UNSAT), \
            (_UNSAT if kind == "all" else _VACUOUS)
        for child in e[kind]:
            c = self.expr(child)
            if c == absorb:
                return absorb
            if c == dead:
                self.notes.append(f"a part of `{kind}` that is always "
                                  f"{'true' if kind == 'all' else 'false'} was dropped")
                continue
            parts += c[kind] if kind in c else [c]
        return self.join(kind, parts)

    def join(self, kind, parts):
        """Flattened, deduplicated, sorted `all`/`any`, with bounds on one feature merged."""
        bounds, rest = {}, {}
        for c in parts:
            if "value" in c and "feature" in c:
                bounds.setdefault((c["feature"], c["op"]), []).append(c["value"])
            else:
                rest[digest(c)] = c
        tight = (max, min) if kind == "all" else (min, max)
        kept = {}
        for (f, op), values in bounds.items():
            if len(values) > 1:
                self.notes.append("a bound implied by another bound on the same feature was dropped")
            kept[(f, op)] = tight[0 if op == ">" else 1](values)
        for f in {f for f, _ in kept}:
            lo, hi = kept.get((f, ">")), kept.get((f, "<"))
            if lo is not None and hi is not None:
                if kind == "all" and lo >= hi:
                    return _UNSAT
                if kind == "any" and lo < hi:
                    return _VACUOUS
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


def canonical(n, vocab=None):
    """Canonical computation-free core of a hypothesis, with its direction, notes and issues.

    `core` is equal for hypotheses that state the same thing in different spellings: renamed
    features, reordered commutative parts, merged lags, a `neg` or a negation folded into the
    comparison, "above its own average" written as a relative condition or as a z-score, and a
    state or its complement. `notes` name removed operations (unnecessary transformations).
    `issues` are reasons the hypothesis cannot be a research question: an unsatisfiable or
    always-true state, a regime that excludes the state, a control that is the signal.
    """
    vocab = vocab or T.vocabulary()
    c = _Canon(n, vocab)
    direction, outside = n["expected"]["direction"], n["expected"]["outside"]
    when = c.expr(n["when"])
    given = None if n["given"] is None else c.expr(n["given"])
    if when in (_VACUOUS, _UNSAT):
        c.issues.append(f"{when}: the state in `when` is {'always' if when == _VACUOUS else 'never'} true")
        when = None
    if given == _UNSAT:
        c.issues.append("unsatisfiable: the regime in `given` is never true")
        given = None
    elif given == _VACUOUS:
        c.notes.append("a regime that is always true was dropped")
        given = None
        if n["versus"] == "outside":
            c.issues.append("vacuous: the regime has no complement to compare with")
    if when is not None and given is not None \
            and not {"any", "not", "score"} & (set(when) | set(given)):
        kept = list(c.notes)                       # the joint check must not leave notes behind
        both = c.join("all", (when.get("all") or [when]) + (given.get("all") or [given]))
        c.notes = kept
        if both == _UNSAT:
            c.issues.append("unsatisfiable: the state cannot occur inside the regime")
        elif digest(both) == digest(given):
            c.issues.append("vacuous: the regime already implies the state")
    flipped = False
    if when is not None and "score" in when:
        concept, chain = c.table[when["score"]]["concept"], c.table[when["score"]]["transforms"]
        body, lag = _lagless(chain)
        if body and body[-1]["op"] == "neg":
            when, flipped = {"score": c.alias(concept, _relag(body[:-1], lag))}, True
            c.notes.append("neg folded into the direction")
    elif when is not None and when.get("op") == "<" and "feature" in when and "than" not in when \
            and _continuous(**c.table[when["feature"]], vocab=vocab):
        # A state and its complement are one comparison with the direction reversed.
        when, flipped = {**when, "op": ">"}, True
    if flipped:
        direction = _NEG.get(direction, direction)
        outside = _NEG.get(outside, outside)
    controls = sorted({c.alias(*c.feats[x]) for x in n["controls"]})
    used = _aliases(when, set()) | _aliases(given, set())
    if set(controls) & _aliases(when, set()):
        c.issues.append("degenerate: a control is also the signal")
    core = {"features": {a: c.table[a] for a in sorted(used | set(controls))},
            "when": when, "given": given, "versus": n["versus"], "controls": controls,
            "target": {k: n["target"][k] for k in ("kind", "horizon", "concept")},
            "decision": n["decision"]}
    return {"core": core, "direction": direction, "outside": outside,
            "notes": sorted(set(c.notes)), "issues": sorted(set(c.issues))}


def hypothesis_id(n):
    """Identity of the full document, text and provenance included."""
    return digest(n)


def structure_id(n, vocab=None):
    """Identity of what is compared with what. Text, labels, direction and provenance excluded."""
    return digest(canonical(n, vocab)["core"])


def claim_id(n, vocab=None):
    """Structure plus the expected direction: equal for duplicates, different for opposites."""
    c = canonical(n, vocab)
    return digest([c["core"], c["direction"], c["outside"]])


def _quantities(core, expr, vocab):
    return sorted({vocab[core["features"][a]["concept"]]["quantity"] for a in _aliases(expr, set())})


def bet_id(n, vocab=None):
    """Coarse economic identity: which quantities are set against which target, and how.

    Free of transforms, windows, thresholds and horizon, so every parameterisation of one idea
    shares it. The hypothesis-level counterpart of `lab.spec.concept_key`, on economic
    quantities instead of dataset columns: CVD and net taker flow are one quantity.
    """
    vocab = vocab or T.vocabulary()
    core = canonical(n, vocab)["core"]
    return digest({"signal": _quantities(core, core["when"], vocab),
                   "regime": _quantities(core, core["given"], vocab),
                   "controls": sorted({vocab[core["features"][a]["concept"]]["quantity"]
                                       for a in core["controls"]}),
                   "versus": core["versus"],
                   "target": [core["target"]["concept"], core["target"]["kind"]]})[:20]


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
    if set(ops) & {"abs", "sq", "rstd"}:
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


# -- data requirements ------------------------------------------------------------------------
def requirements(n, vocab=None):
    """What the hypothesis needs from data, derived from its content and its declarations."""
    vocab = vocab or T.vocabulary()
    concepts, look = set(), 0
    for f in n["features"]:
        derive = vocab[f["concept"]]["derive"]
        chain = (derive["transforms"] if derive else []) + f["transforms"]
        concepts.add(derive["from"] if derive else f["concept"])
        look = max(look, sum(t.get("k", t.get("w", 1) - 1) for t in chain))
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
    is absent is unavailable: nothing is assumed, substituted or interpolated.
    """
    need, out = requirements(n, vocab), []
    for concept in need["concepts"]:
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


def lower(n, binding, dataset, family, vocab=None):
    """Contract-v1 experiment specs for a hypothesis, or what the core lacks.

    binding: {concept: dataset column}. A derived concept is computed from its base column
    unless the binding names a column for it. Returns {"status", "needs", "specs"} with status
    "v1" (one spec is the hypothesis), "partial" (specs exist, but the claim is a contrast the
    present contract cannot state) or "needs_core02" (no spec; `needs` names the capability).
    Nothing is approximated: a hypothesis that is not expressible yields no spec, and its
    `components` can be lowered instead.
    """
    vocab = vocab or T.vocabulary()
    c = canonical(n, vocab)
    core, needs = c["core"], []
    if c["issues"]:
        raise GrammarError(c["issues"])

    def feature(alias, name):
        f = core["features"][alias]
        derive = vocab[f["concept"]]["derive"]
        if f["concept"] in binding:
            source, chain = binding[f["concept"]], f["transforms"]
        elif derive and derive["from"] in binding:
            source, chain = binding[derive["from"]], derive["transforms"] + f["transforms"]
        else:
            raise LowerError(f"concept {f['concept']} is not bound to a column")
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
    needs = sorted(set(needs))
    if needs:
        return {"status": "needs_core02", "needs": needs, "specs": []}

    pr = {k: v for k, v in n["provenance"].items() if v is not None and k in (
        "origin", "generator", "generator_version", "model", "prompt_sha256", "knowledge_cutoff",
        "context_sha256")}
    read = [vocab[core["features"][a]["concept"]] for a in sorted(_aliases(when, set()))]
    here = {"hypothesis": hypothesis_id(n), "structure": digest(core), "bet": bet_id(n, vocab),
            "mechanism": n["mechanism"]["ref"], "class": n["target"]["class"],
            "level": complexity(n, vocab)["level"], "groups": requirements(n, vocab)["groups"],
            # What an admissibility matrix is indexed by: the kind of series the signal reads,
            # and whether it is computed from the price it is tested against.
            "kinds": sorted({c["kind"] for c in read}),
            "price_derived": any(c["domain"] == "price" for c in read),
            "refuted_by": n["falsifier"]["refuted_by"],
            "minimum_effect": n["expected"]["minimum_effect"]}

    def spec(role, cond, sign):
        doc = {
            "contract": CONTRACT, "title": f"{n['title'][:180]} [{role}]", "family": family,
            "evidence_level": "exploratory", "question": _QUESTION[kind],
            "hypothesis": {k: v for k, v in {
                "statement": n["mechanism"]["statement"], "mechanism": n["mechanism"]["channel"],
                "expected_sign": sign if sign in ("+", "-") else "any",
                "falsifier": n["falsifier"]["statement"]}.items() if v is not None},
            "provenance": pr, "data": {"dataset": dataset, "zone": n["data"]["zone"]},
            "features": [f for f in feats if f["name"] != "c" or cond is not None],
            "signal": signal, "position": position, "baseline": baseline,
            "target": {"source": binding[core["target"]["concept"]], "kind": kind,
                       "horizon": core["target"]["horizon"], "execution_lag": 1},
            "extensions": {**ext, TASK: {**here, "role": role}}}
        if cond is not None:
            doc["condition"] = cond
        return {"role": role, "spec": spec_normalize(doc)}

    if core["versus"] == "outside":
        other = {**condition, "op": _FLIP[condition["op"]]}
        return {"status": "partial", "needs": ["contrast_inference"],
                "specs": [spec("inside", condition, c["direction"]),
                          spec("outside", other, c["outside"])]}
    return {"status": "v1", "needs": [], "specs": [spec("claim", condition, c["direction"])]}


def describe():
    """A compact description of the grammar for documentation and prompts. Data only."""
    return {
        "grammar": GRAMMAR, "limits": LIMITS, "budget": BUDGET, "versus": list(VERSUS),
        "fields": {k: k in REQUIRED for k in TOP},
        "transforms": {op: [p[0] for p in params] for op, params in sorted(TRANSFORMS.items())},
        "proposed_transforms": sorted(PROPOSED_TRANSFORMS),
        "expressions": [
            {"feature": "<name>", "op": "> or <", "value": "<number>"},
            {"feature": "<name>", "op": "> or <", "than": "<name>"},
            {"product": ["<name>", "<name>"], "op": "> or <", "value": "<number>"},
            {"score": "<name>"}, {"all": ["<expression>", "..."]},
            {"any": ["<expression>", "..."]}, {"not": "<expression>"}],
        "targets": {k: list(v) for k, v in T.TARGETS.items()}, "v1_targets": list(V1_TARGETS),
        "directions": ["+", "-", "any"], "refuted_by": sorted(T.REFUTERS),
        "origins": list(ORIGINS)}
