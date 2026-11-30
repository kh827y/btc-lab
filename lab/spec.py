"""Experiment contract v1: strict validation, normalisation and identifiers. Protected core.

A spec is data only. It cannot name files, code or URLs; features come from a causal transform
registry and custom methods enter only through reviewed, hash-pinned plugins (docs/lab/
CONTRACT_AND_LEDGER.md). Unknown fields are rejected so that a typo cannot silently change an
experiment; forward-compatible additions go under `extensions`, which the engine ignores.
"""
import math
import re

from . import CONTRACT
from . import features as F
from .canonical import digest

LEVELS = ("exploratory", "descriptive", "confirmatory", "prospective")
ORIGINS = ("programmatic", "llm", "human", "literature", "residual")
ZONES = ("explore", "reserve", "prospective")
TARGETS = ("forward_log_return", "forward_min_return")
SIGNALS = ("feature", "product", "linear_wf", "plugin")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._\-]{0,63}\Z")      # no path separators, no spaces
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,31}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
MAX_FEATURES = 16
MAX_HORIZON = 2000

TOP = ("contract", "title", "question", "hypothesis", "family", "evidence_level", "provenance",
       "data", "features", "signal", "position", "condition", "target", "baseline", "evaluation",
       "missing", "costs", "seed", "preregistration", "extensions")
REQUIRED = ("contract", "title", "question", "hypothesis", "family", "evidence_level",
            "provenance", "data", "features", "signal", "target")
# Fields that determine the computation. Text, provenance and labels are excluded, so the same
# computation proposed twice (by a person and a model, say) is recognised as one trial.
CORE = ("features", "signal", "position", "condition", "target", "baseline", "evaluation",
        "missing", "costs", "seed")


class SpecError(ValueError):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = list(errors)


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

    def text(self, v, path, limit, required=True):
        if v is None and not required:
            return None
        if not isinstance(v, str) or not v.strip() or len(v) > limit:
            self.err(path, f"non-empty text up to {limit} characters required")
            return None
        return v.strip()

    def ident(self, v, path, pattern=ID):
        if not isinstance(v, str) or not pattern.match(v):
            self.err(path, "invalid identifier")
            return None
        return v

    def integer(self, v, path, lo, hi):
        if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
            self.err(path, f"integer in [{lo}, {hi}] required")
            return None
        return v

    def number(self, v, path, lo, hi):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) \
                or not lo <= v <= hi:
            self.err(path, f"finite number in [{lo}, {hi}] required")
            return None
        return float(v)

    def choice(self, v, path, options):
        if v not in options:
            self.err(path, f"one of {list(options)} required")
            return None
        return v

    def hexdigest(self, v, path, required=True):
        if v is None and not required:
            return None
        if not isinstance(v, str) or not HEX64.match(v):
            self.err(path, "lower-case SHA-256 hex required")
            return None
        return v


def _features(v, raw):
    out, names = [], set()
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_FEATURES:
        v.err("spec.features", f"list of 1..{MAX_FEATURES} features required")
        return out
    for i, f in enumerate(raw):
        p = f"spec.features[{i}]"
        f = v.obj(f, p, ("name", "source", "transforms"), ("name", "source"))
        name = v.ident(f.get("name"), p + ".name", NAME)
        source = v.ident(f.get("source"), p + ".source", NAME)
        if name in names:
            v.err(p + ".name", "duplicate feature name")
        names.add(name)
        chain = []
        transforms = f.get("transforms", [])
        if not isinstance(transforms, list) or len(transforms) > 8:
            v.err(p + ".transforms", "list of at most 8 transforms required")
            transforms = []
        for j, t in enumerate(transforms):
            q = f"{p}.transforms[{j}]"
            if not isinstance(t, dict) or not isinstance(t.get("op"), str) \
                    or t["op"] not in F.REGISTRY:
                # A negative lag or a "lead" is the classic lookahead; neither exists here.
                v.err(q, f"lookahead/unknown: op must be one of {sorted(F.REGISTRY)}")
                continue
            params = F.REGISTRY[t["op"]]
            t = v.obj(t, q, ("op",) + tuple(x[0] for x in params), tuple(x[0] for x in params))
            item = {"op": t["op"]}
            for key, kind, lo, hi in params:
                if kind is int:
                    item[key] = v.integer(t.get(key), f"{q}.{key}", lo, hi)
                    if isinstance(t.get(key), int) and not isinstance(t.get(key), bool) \
                            and t[key] < 0:
                        v.err(f"{q}.{key}", "lookahead: negative offsets read the future")
                else:
                    item[key] = v.number(t.get(key), f"{q}.{key}", lo, hi)
            if item["op"] == "clip" and None not in (item.get("lo"), item.get("hi")) \
                    and item["lo"] >= item["hi"]:
                v.err(q, "clip requires lo < hi")
            chain.append(item)
        out.append({"name": name, "source": source, "transforms": chain})
    return out


def _signal(v, raw, names):
    p = "spec.signal"
    kind = raw.get("kind") if isinstance(raw, dict) else None
    if kind not in SIGNALS:
        v.err(p + ".kind", f"one of {list(SIGNALS)} required")
        return {"kind": None}

    def ref(name, path):
        if not isinstance(name, str) or name not in names:
            v.err(path, "must reference a declared feature")
        return str(name)

    if kind == "feature":
        s = v.obj(raw, p, ("kind", "feature"), ("feature",))
        return {"kind": kind, "feature": ref(s.get("feature"), p + ".feature")}
    if kind == "product":
        s = v.obj(raw, p, ("kind", "features"), ("features",))
        fs = s.get("features")
        if not isinstance(fs, list) or len(fs) != 2 or len(set(map(str, fs))) != 2:
            v.err(p + ".features", "exactly two distinct features required")
            fs = []
        return {"kind": kind, "features": sorted(ref(x, p + ".features") for x in fs)}
    if kind == "linear_wf":
        s = v.obj(raw, p, ("kind", "features", "interactions", "min_train", "refit_every", "ridge"),
                  ("features", "min_train"))
        fs = s.get("features")
        if not isinstance(fs, list) or not 1 <= len(fs) <= MAX_FEATURES \
                or len(set(map(str, fs))) != len(fs):
            v.err(p + ".features", "list of distinct features required")
            fs = []
        pairs, raw_pairs = [], s.get("interactions", [])
        if not isinstance(raw_pairs, list) or len(raw_pairs) > 64:
            v.err(p + ".interactions", "list of at most 64 pairs required")
            raw_pairs = []
        for k, pair in enumerate(raw_pairs):
            if not isinstance(pair, list) or len(pair) != 2 or pair[0] == pair[1]:
                v.err(f"{p}.interactions[{k}]", "pair of two distinct features required")
                continue
            pairs.append(sorted(ref(x, f"{p}.interactions[{k}]") for x in pair))
        return {"kind": kind, "features": sorted(ref(x, p + ".features") for x in fs),
                "interactions": sorted(pairs),
                "min_train": v.integer(s.get("min_train"), p + ".min_train", 50, 10 ** 7),
                "refit_every": v.integer(s.get("refit_every", 20), p + ".refit_every", 1, 10 ** 6),
                "ridge": v.number(s.get("ridge", 0.0), p + ".ridge", 0.0, 1e9)}
    s = v.obj(raw, p, ("kind", "plugin", "sha256", "features", "params"), ("plugin", "sha256"))
    fs = s.get("features", sorted(names))
    if not isinstance(fs, list):
        v.err(p + ".features", "list required")
        fs = []
    params = s.get("params", {})
    if not isinstance(params, dict):
        v.err(p + ".params", "object required")
        params = {}
    return {"kind": kind, "plugin": v.ident(s.get("plugin"), p + ".plugin"),
            "sha256": v.hexdigest(s.get("sha256"), p + ".sha256"),
            "features": sorted(ref(x, p + ".features") for x in fs), "params": params}


def validate(spec):
    """Return (normalised_spec, errors). Never raises on content; every problem is listed."""
    v = _V()
    s = v.obj(spec, "spec", TOP, REQUIRED)
    n = {"contract": CONTRACT}
    if s.get("contract") != CONTRACT:
        v.err("spec.contract", f"must be {CONTRACT}")
    n["title"] = v.text(s.get("title"), "spec.title", 200)
    n["question"] = v.text(s.get("question"), "spec.question", 2000)
    h = v.obj(s.get("hypothesis", {}), "spec.hypothesis",
              ("statement", "mechanism", "expected_sign", "falsifier"),
              ("statement", "expected_sign"))
    n["hypothesis"] = {
        "statement": v.text(h.get("statement"), "spec.hypothesis.statement", 2000),
        "mechanism": v.text(h.get("mechanism"), "spec.hypothesis.mechanism", 2000, False),
        "expected_sign": v.choice(h.get("expected_sign"), "spec.hypothesis.expected_sign",
                                  ("+", "-", "any")),
        "falsifier": v.text(h.get("falsifier"), "spec.hypothesis.falsifier", 2000, False)}
    n["family"] = v.ident(s.get("family"), "spec.family")
    n["evidence_level"] = v.choice(s.get("evidence_level"), "spec.evidence_level", LEVELS)

    pr = v.obj(s.get("provenance", {}), "spec.provenance",
               ("origin", "generator", "generator_version", "run", "model", "prompt_sha256",
                "knowledge_cutoff", "parents", "context_sha256"), ("origin", "generator"))
    origin = v.choice(pr.get("origin"), "spec.provenance.origin", ORIGINS)
    parents = pr.get("parents", [])
    if not isinstance(parents, list) or len(parents) > 32 \
            or any(not isinstance(x, str) or not HEX64.match(x) for x in parents):
        v.err("spec.provenance.parents", "list of at most 32 spec ids required")
        parents = []
    n["provenance"] = {
        "origin": origin,
        "generator": v.text(pr.get("generator"), "spec.provenance.generator", 200),
        "generator_version": v.text(pr.get("generator_version"),
                                    "spec.provenance.generator_version", 200, False),
        "run": v.text(pr.get("run"), "spec.provenance.run", 200, False),
        "model": v.text(pr.get("model"), "spec.provenance.model", 200, False),
        "prompt_sha256": v.hexdigest(pr.get("prompt_sha256"), "spec.provenance.prompt_sha256",
                                     False),
        "knowledge_cutoff": v.text(pr.get("knowledge_cutoff"), "spec.provenance.knowledge_cutoff",
                                   40, False),
        "parents": sorted(parents),
        "context_sha256": v.hexdigest(pr.get("context_sha256"), "spec.provenance.context_sha256",
                                      False)}
    if origin == "llm" and (n["provenance"]["model"] is None
                            or n["provenance"]["prompt_sha256"] is None):
        v.err("spec.provenance", "llm origin requires model and prompt_sha256")

    d = v.obj(s.get("data", {}), "spec.data", ("dataset", "zone", "start", "end", "step"),
              ("dataset",))
    n["data"] = {"dataset": v.ident(d.get("dataset"), "spec.data.dataset"),
                 "zone": v.choice(d.get("zone", "explore"), "spec.data.zone", ZONES),
                 "start": None if d.get("start") is None else v.integer(
                     d.get("start"), "spec.data.start", -2 ** 62, 2 ** 62),
                 "end": None if d.get("end") is None else v.integer(
                     d.get("end"), "spec.data.end", -2 ** 62, 2 ** 62),
                 "step": v.integer(d.get("step", 1), "spec.data.step", 1, 10 ** 6)}
    if None not in (n["data"]["start"], n["data"]["end"]) and n["data"]["start"] >= n["data"]["end"]:
        v.err("spec.data", "start must precede end")

    n["features"] = sorted(_features(v, s.get("features")), key=lambda f: str(f["name"]))
    names = {f["name"] for f in n["features"]}
    n["signal"] = _signal(v, s.get("signal"), names)

    pos = s.get("position", {"kind": "threshold", "op": ">", "value": 0.0})
    kind = pos.get("kind") if isinstance(pos, dict) else None
    if kind == "threshold":
        pos = v.obj(pos, "spec.position", ("kind", "op", "value"), ("op", "value"))
        n["position"] = {"kind": kind, "op": v.choice(pos.get("op"), "spec.position.op", (">", "<")),
                         "value": v.number(pos.get("value"), "spec.position.value", -1e12, 1e12)}
    elif kind == "score":
        v.obj(pos, "spec.position", ("kind",))
        n["position"] = {"kind": kind}
    else:
        v.err("spec.position.kind", "threshold or score required")
        n["position"] = {"kind": None}

    cond = s.get("condition")
    if cond is None:
        n["condition"] = None
    else:
        cond = v.obj(cond, "spec.condition", ("feature", "op", "value"), ("feature", "op", "value"))
        if not isinstance(cond.get("feature"), str) or cond["feature"] not in names:
            v.err("spec.condition.feature", "must reference a declared feature")
        n["condition"] = {"feature": str(cond.get("feature")),
                          "op": v.choice(cond.get("op"), "spec.condition.op", (">", "<")),
                          "value": v.number(cond.get("value"), "spec.condition.value", -1e12, 1e12)}

    t = v.obj(s.get("target", {}), "spec.target", ("source", "kind", "horizon", "execution_lag"),
              ("source", "kind", "horizon", "execution_lag"))
    n["target"] = {"source": v.ident(t.get("source"), "spec.target.source", NAME),
                   "kind": v.choice(t.get("kind"), "spec.target.kind", TARGETS),
                   "horizon": v.integer(t.get("horizon"), "spec.target.horizon", 1, MAX_HORIZON),
                   "execution_lag": v.integer(t.get("execution_lag"), "spec.target.execution_lag",
                                              0, MAX_HORIZON)}
    if n["target"]["execution_lag"] == 0:
        v.err("spec.target.execution_lag",
              "lookahead: execution on the decision bar is not allowed (minimum 1)")

    b = s.get("baseline", {"kind": "exposure_matched"})
    kind = b.get("kind") if isinstance(b, dict) else None
    if kind == "exposure_matched":
        v.obj(b, "spec.baseline", ("kind",))
        n["baseline"] = {"kind": kind}
    elif kind == "controls":
        b = v.obj(b, "spec.baseline", ("kind", "features", "min_train", "refit_every"),
                  ("features", "min_train"))
        fs = b.get("features")
        if not isinstance(fs, list) or not fs \
                or any(not isinstance(x, str) or x not in names for x in fs):
            v.err("spec.baseline.features", "non-empty list of declared features required")
            fs = []
        n["baseline"] = {"kind": kind, "features": sorted(fs),
                         "min_train": v.integer(b.get("min_train"), "spec.baseline.min_train", 50,
                                                10 ** 7),
                         "refit_every": v.integer(b.get("refit_every", 20),
                                                  "spec.baseline.refit_every", 1, 10 ** 6)}
    else:
        v.err("spec.baseline.kind", "exposure_matched or controls required")
        n["baseline"] = {"kind": None}

    ev = v.obj(s.get("evaluation", {}), "spec.evaluation",
               ("primary_metric", "min_obs", "minimum_useful_effect"))
    n["evaluation"] = {
        "primary_metric": v.choice(ev.get("primary_metric", "timing_cov"),
                                   "spec.evaluation.primary_metric", ("timing_cov",)),
        "min_obs": v.integer(ev.get("min_obs", 100), "spec.evaluation.min_obs", 30, 10 ** 9),
        "minimum_useful_effect": None if ev.get("minimum_useful_effect") is None else v.number(
            ev.get("minimum_useful_effect"), "spec.evaluation.minimum_useful_effect", 1e-12, 1e6)}

    m = v.obj(s.get("missing", {}), "spec.missing", ("policy", "max_fraction"))
    n["missing"] = {"policy": v.choice(m.get("policy", "skip"), "spec.missing.policy", ("skip",)),
                    "max_fraction": v.number(m.get("max_fraction", 0.5),
                                             "spec.missing.max_fraction", 0.0, 0.95)}
    c = v.obj(s.get("costs", {}), "spec.costs", ("fee_bps_per_side",))
    n["costs"] = {"fee_bps_per_side": v.number(c.get("fee_bps_per_side", 0.0),
                                               "spec.costs.fee_bps_per_side", 0.0, 1000.0)}
    n["seed"] = v.integer(s.get("seed", 0), "spec.seed", 0, 2 ** 32 - 1)

    pre = s.get("preregistration")
    if pre is None:
        n["preregistration"] = None
    else:
        pre = v.obj(pre, "spec.preregistration", ("candidate", "alpha", "readout"),
                    ("candidate", "alpha", "readout"))
        n["preregistration"] = {
            "candidate": v.hexdigest(pre.get("candidate"), "spec.preregistration.candidate"),
            "alpha": v.number(pre.get("alpha"), "spec.preregistration.alpha", 1e-6, 0.5),
            "readout": v.text(pre.get("readout"), "spec.preregistration.readout", 500)}
    ext = s.get("extensions", {})
    if not isinstance(ext, dict):
        v.err("spec.extensions", "object required")
        ext = {}
    n["extensions"] = ext

    return n, v.e


def normalize(spec):
    n, errors = validate(spec)
    if errors:
        raise SpecError(errors)
    return n


def overlap_rows(n):
    """Number of later decision rows whose label window overlaps a given row's window."""
    return max(0, math.ceil(n["target"]["horizon"] / n["data"]["step"]) - 1)


def lookback_rows(n):
    return max((sum(F.lookback(t) for t in f["transforms"]) for f in n["features"]), default=0)


def maturity_rows(n):
    """Bars after the decision bar at which the label becomes known."""
    return n["target"]["execution_lag"] + n["target"]["horizon"]


def _canonical_core(n):
    """Computation core: used features only, labels replaced by content-derived names."""
    used = used_features(n)
    alias = {f["name"]: "f_" + digest([f["source"], f["transforms"]])[:16]
             for f in n["features"] if f["name"] in used}
    sig = dict(n["signal"])
    if "feature" in sig:
        sig["feature"] = alias[sig["feature"]]
    if "features" in sig:
        sig["features"] = sorted(alias[x] for x in sig["features"])
    if "interactions" in sig:
        sig["interactions"] = sorted(sorted(alias[x] for x in pair) for pair in sig["interactions"])
    cond = n["condition"] and {**n["condition"], "feature": alias[n["condition"]["feature"]]}
    base = dict(n["baseline"])
    if "features" in base:
        base["features"] = sorted(alias[x] for x in base["features"])
    feats = {alias[f["name"]]: {"source": f["source"], "transforms": f["transforms"]}
             for f in n["features"] if f["name"] in used}
    core = {key: n[key] for key in CORE}
    core.update(data={k: n["data"][k] for k in ("dataset", "start", "end", "step")},
                features=feats, signal=sig, condition=cond, baseline=base)
    return core


def spec_id(n):
    """Identity of the full document, including text and provenance."""
    return digest(n)


def compute_id(n):
    """Identity of the computation alone; equal for re-labelled or re-proposed duplicates."""
    return digest(_canonical_core(n))


def used_features(n):
    """Feature names that actually enter the signal, condition or baseline."""
    sig = n["signal"]
    used = {sig["feature"]} if sig["kind"] == "feature" else set(sig.get("features", []))
    for pair in sig.get("interactions", []):
        used.update(pair)
    if n["condition"]:
        used.add(n["condition"]["feature"])
    used.update(n["baseline"].get("features", []))
    return used


def concept_key(n):
    """Coarse lineage key: which raw columns the signal reads and which target a spec is about.

    Reserve-query budgets attach to this key, not to the free-text family label, so that
    re-parameterising a tested idea cannot buy fresh looks at protected data. Columns that only
    condition or control a rule are left out: wrapping a tested idea in a condition or a
    control is not a new concept. Rules that evade the key by other means are caught by
    behaviour (lab/memory.py).
    """
    sig = n["signal"]
    used = {sig["feature"]} if sig["kind"] == "feature" else set(sig.get("features", []))
    for pair in sig.get("interactions", []):
        used.update(pair)
    sources = sorted({f["source"] for f in n["features"] if f["name"] in used})
    return digest({"sources": sources, "target": [n["target"]["source"], n["target"]["kind"]]})[:20]
