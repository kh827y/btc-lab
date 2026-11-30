"""STAT-04: validated admission in front of the engine (P8). A wrapper, and the functions an unapplied
core patch would call. Nothing in the core imports this module.

    python -m lab.stat04_enforce --demo guard            # prints words and counts, no numbers

What `lab.engine` does at BASE (each point is a test in tests/test_lab_stat04_enforce.py):

- `trial_statistics` writes `admitted = not reasons`, where the reasons come from the predicate of the
  inference registry (`lab.inference.REGISTRY["causal_block"].admissible`). That is run-time
  eligibility: the statistic can be computed with enough batches. No matrix is read anywhere.
- `lab.campaign.decide` (I1 commit 352506a) holds a candidate whose recorded result lacks
  `admitted: true`. So it holds what is not eligible, and promotes what is eligible and passes the
  family test, whether or not any cell was ever measured.
- `Engine.reserve_check` asks the same predicate and otherwise returns `replicated` or `contradicted`.

The wrapper leaves the engine untouched and makes it decide on validated admission:

- `Guard.decide` asks `lab.stat04` for the family and for every candidate, shows the engine a view of
  the trial results in which a refused trial is not admitted, and lets `Engine.decide` apply its own
  hold. The records on disk are not edited; the decision is appended by the engine as always.
- `Guard.reserve_check` and `Guard.run_all` add the lookup to the registry predicate for the duration
  of one engine call, so the engine itself records `inconclusive` / `not admitted`.

The use asked for is the one the hypothesis declares: a stated direction is `one_sided`, `any` is
`two_sided`; a reserve check is one-sided by construction. A candidate needs both its own single-test
admission and a validated family cell. Whether a member that follows returns may be promoted on a
two-sided family test is the owner's open question and is not decided here.
"""
import argparse
import copy
import dataclasses
import json
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

from . import engine as G
from . import evaluate as E
from . import inference as I
from . import policy as P
from . import stat02 as S
from . import stat04 as A

BASE_METHOD_ID = "lab.inference:causal_block"      # the statistic of lab.engine at BASE; it has no ICD-H adapter
STATISTIC = "causal_block"
_BASE = I.REGISTRY[STATISTIC]                      # the registry entry as imported, before any guard
USE_OF_SIGN = {"+": "one_sided", "-": "one_sided", "any": "two_sided"}


@dataclasses.dataclass(frozen=True)
class Binding:
    """Which matrix answers for which method. The default binds nothing and admits nothing.

    `describe(n, ds, series)` is the adapter's part for one trial: a dict with "class", "eligible" and
    raw "coords" (ICD-H `single_test`). `describe_family(specs, series, ds)` returns
    (horizons, bars, rows) for `lab.stat04.family_coords`. The defaults describe the engine's own
    statistic. For an ICD-H adapter: `describe = adapter.single_test`, `method_id = adapter.METHOD_ID`.
    """
    matrix: object = None
    method_id: str = BASE_METHOD_ID
    code_sha256: object = None                     # None: the compute fingerprint of the engine at BASE
    protocol_commit: object = None
    describe: object = None
    describe_family: object = None

    def code(self):
        if self.code_sha256 is None and self.method_id == BASE_METHOD_ID:
            return P.compute_fingerprint()
        return self.code_sha256


def use_of(n):
    """The use a hypothesis declares, or None (which every lookup refuses)."""
    try:
        return USE_OF_SIGN.get(n["hypothesis"]["expected_sign"])
    except (KeyError, TypeError):
        return None


def _described(tr, res, reasons, ds):
    """ICD-H shaped description of a trial of the engine's statistic, from what `lab.inference` computed."""
    cls = S.classify(tr.n, tr.series, S.sources(tr.n, ds) if ds is not None else None)["class"]
    return {"class": cls, "method": STATISTIC, "eligible": not reasons, "reasons": list(reasons),
            "coords": {"horizon": int(tr.h), "bars": int(tr.hi - tr.lo), "tau": res.get("tau")}}


def describe_trial(n, ds, series):
    """The engine's own statistic as an adapter would report it: class, eligibility, raw coordinates."""
    tr = I.Trial(n, series)
    if not tr.usable or not tr.additive:
        return {"class": None, "method": STATISTIC, "eligible": False, "coords": None,
                "reasons": ["no usable rows" if not tr.usable else "path: per-decision statistic, not admitted"]}
    res = _BASE.fn(tr)
    return _described(tr, res, _BASE.admissible(tr, res), ds)


def describe_family(specs, series, ds):
    """(horizons, bars, rows) of a family under the engine's own family statistic
    (`lab.inference.family_blocks`: one calendar, one batch length for every admitted member)."""
    D, info = I.family_blocks(specs, series)
    q = E.batches(len(D), 0)
    length = int(info["block"]) * (len(D) // q) if q else 0
    rows = [{"admitted": bool(info["admitted"][k]), "tier_bars": length if info["admitted"][k] else 0,
             "rule_class": S.classify(n, s, S.sources(n, ds))["class"]}
            for k, (n, s) in enumerate(zip(specs, series))]
    return [n["target"]["horizon"] for n in specs], int(info["rows"]), rows


def _refused(kind, reason, binding):
    out = A._result(kind, kind if kind == "family" else None, binding.method_id, binding.code(),
                    binding.protocol_commit)
    out["reasons"] = [reason]
    return out


def trial_admission(binding, n, ds, series, use=None, described=None):
    """The answer of `lab.stat04` for one trial as the bound method describes it. Never raises."""
    binding = binding if isinstance(binding, Binding) else Binding()
    try:
        if described is None:
            described = (binding.describe or describe_trial)(n, ds, series)
        return A.admit_trial(described, use_of(n) if use is None else use, binding.matrix, binding.method_id,
                             binding.code(), binding.protocol_commit)
    except Exception as e:                             # an adapter that fails is a refusal
        return _refused("single", f"not_described: {type(e).__name__} while describing the trial", binding)


def family_admission(binding, specs, series, ds):
    """The answer of `lab.stat04` for a family as the bound method ran it. Never raises."""
    binding = binding if isinstance(binding, Binding) else Binding()
    try:
        horizons, bars, rows = (binding.describe_family or describe_family)(specs, series, ds)
        return A.admit_family(horizons, bars, rows, binding.matrix, binding.method_id, binding.code(),
                              binding.protocol_commit)
    except Exception as e:
        return _refused("family", f"not_described: {type(e).__name__} while describing the family", binding)


def decision_admission(engine, family, binding=None):
    """{"family": answer, "trials": {trial_key: answer}} for the evaluated trials of a family: what a
    decision may promote on. The binding is the argument, or `engine.admission` (set by the patch), or
    nothing. Never raises: what cannot be established is refused."""
    if binding is None:
        binding = getattr(engine, "admission", None)
    binding = binding if isinstance(binding, Binding) else Binding()
    out = {"family": _refused("family", "not_evaluated: the family has no evaluation", binding), "trials": {}}
    try:
        ledger = engine.ledger
        keys = [row["trial_key"] for row in ledger.families[family]["evaluation"]["trials"]]
        specs = [ledger.trials[k]["spec"] for k in keys]
        ds, _ = engine.broker.dataset(specs[0]["data"]["dataset"])
        cache = {}
        series = [G.compute(n, ds, cache=cache) for n in specs]
        out["family"] = family_admission(binding, specs, series, ds)
        out["trials"] = {k: trial_admission(binding, n, ds, s) for k, n, s in zip(keys, specs, series)}
    except Exception as e:
        out["family"] = _refused("family", f"not_evaluated: {type(e).__name__} while reading the family", binding)
    return out


def _short(answer):
    return "+".join(sorted({r.split(":")[0] for r in answer["reasons"]})) or "no reason recorded"


def refusal(admission, trial_key):
    """None if a decision may promote this trial, else the reason it is held. Anything missing refuses."""
    if type(admission) is not dict or type(admission.get("family")) is not dict:
        return "admission refused: no validated admission was established"
    family, trial = admission["family"], (admission.get("trials") or {}).get(trial_key)
    if family.get("admitted") is not True:
        return f"admission refused: family is {family.get('status')} ({_short(family)})"
    if type(trial) is not dict:
        return "admission refused: the trial has no admission answer"
    if trial.get("admitted") is not True:
        return f"admission refused: single test for {trial.get('use')} use is {trial.get('status')} ({_short(trial)})"
    return None


def reserve_gate(engine, n, ds, series, check, binding=None):
    """`check` (the result of `lab.inference.run`) with validated one-sided admission added to it.
    The patch calls this in `Engine.reserve_check`; a refusal makes the outcome `inconclusive`."""
    if binding is None:
        binding = getattr(engine, "admission", None)
    binding = binding if isinstance(binding, Binding) else Binding()
    answer = trial_admission(binding, n, ds, series, use="one_sided")
    reasons = [] if answer["admitted"] else [f"admission refused: single test for one_sided use is "
                                             f"{answer['status']} ({_short(answer)})"]
    return dict(check, admitted=bool(check.get("admitted") is True and answer["admitted"]),
                reasons=list(check.get("reasons") or []) + reasons)


# -- the wrapper around an unmodified engine ----------------------------------------------------------
@contextmanager
def _swapped(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


@contextmanager
def _predicate(extra):
    """Add `extra(tr, res) -> reasons` to the admissibility predicate of the engine's statistic for the
    duration of one engine call. The registry entry is restored afterwards; not for concurrent use."""
    base = I.REGISTRY[STATISTIC]
    I.REGISTRY[STATISTIC] = dataclasses.replace(
        base, admissible=lambda tr, res: list(base.admissible(tr, res)) + list(extra(tr, res)))
    try:
        yield
    finally:
        I.REGISTRY[STATISTIC] = base


class Guard:
    """Validated admission in front of an unmodified `lab.engine.Engine`."""

    def __init__(self, engine, binding=None):
        self.engine = engine
        self.binding = binding if isinstance(binding, Binding) else Binding()

    def _lookup(self, use, log):
        def extra(tr, res):
            try:
                ds = self.engine.broker.dataset(tr.n["data"]["dataset"])[0]
                answer = trial_admission(self.binding, tr.n, ds, tr.series, use or use_of(tr.n),
                                         _described(tr, res, _BASE.admissible(tr, res), ds))
            except Exception as e:
                answer = _refused("single", f"not_described: {type(e).__name__}", self.binding)
            log.append(answer)
            if answer["admitted"]:
                return []
            return [f"admission refused: single test for {answer['use']} use is {answer['status']} ({_short(answer)})"]
        return extra

    def run_all(self, specs):
        """`Engine.run_all` with the lookup in the predicate: a refused trial is recorded as not admitted."""
        log = []
        with _predicate(self._lookup(None, log)):
            return self.engine.run_all(specs), log

    def decide(self, family):
        """(decision, admission): `Engine.decide` on a view in which refused trials are not admitted."""
        ledger = self.engine.ledger
        admission = decision_admission(self.engine, family, self.binding)
        evaluation = ledger.families[family]["evaluation"]
        view = dict(ledger.trials)
        for row in (evaluation or {}).get("trials", []):
            why = refusal(admission, row["trial_key"])
            if why:
                trial = copy.deepcopy(ledger.trials[row["trial_key"]])     # the stored record is not edited
                result = trial["result"]["result"]
                result["admitted"] = False
                result["admission"] = list(result.get("admission") or []) + [why]
                result["flags"] = sorted(set(result.get("flags") or []) | {"not_admitted"})
                view[row["trial_key"]] = trial
        with _swapped(ledger, "trials", view):
            return self.engine.decide(family), admission

    def reserve_check(self, candidate, vault):
        """(public record, admission): `Engine.reserve_check` with the one-sided lookup in the predicate."""
        log = []
        with _predicate(self._lookup("one_sided", log)):
            public = self.engine.reserve_check(candidate, vault)
        return public, (log[-1] if log else None)


# -- demonstration ------------------------------------------------------------------------------------
N, EXPLORE, FEATURES, HORIZONS = 2000, 1500, ("f1", "f2", "f5"), (7,)
FABRICATED = "fabricated positive control (STAT-04 P8 demonstration, not a method, not evidence)"
FABRICATED_WORLDS = ("fab_w1", "fab_w2", "fab_w3", "fab_w4")


def fabricated_binding(family_coords=None, one_sided=True, two_sided=True, classes=A.CLASSES, horizon=7):
    """A binding whose matrix is invented so that it validates every trial at `horizon` and, if given,
    one family cell. It exists to show that the guard refuses because of the matrix and not by
    construction. It is bound to a method id that says what it is, lives in memory only and must never
    be read as evidence."""
    from . import stat04_fixtures as F
    fields = {"upper": 0.05 if one_sided else 0.2, "two": 0.05 if two_sided else 0.2}
    bars = [64 * 2 ** k for k in range(8)]
    taus = [0.5 * 2 ** k for k in range(13)]
    records = [F.single(w, f"{cls}_fab{i}", cls, horizon, b, t, **fields)
               for cls in classes for w in FABRICATED_WORLDS for i, t in enumerate(taus) for b in bars]
    families = []
    if family_coords is not None:
        c = family_coords
        families = [F.family(w, "fab_family", c["size"], c["horizon"], c["bars"], class_mix=c["class_mix"],
                             tier_mix=c["tier_mix"], admitted=c["admitted"] / c["size"])
                    for w in FABRICATED_WORLDS]
    matrix = A.load_matrix(A.build([F.dump(F.measurement(records, families, method=FABRICATED))]))
    return Binding(matrix, FABRICATED, F.CODE, F.PROTOCOL)


def _laboratory(root, admission="unpatched", sign=None):
    """A temporary synthetic laboratory: the fixture of the engine's own tests (world `linear`, seed 7).
    `sign` declares a direction for every hypothesis of the family (the grid declares none)."""
    from . import search, worlds
    from .access import Broker, materialize, zone_manifest
    from .ledger import Ledger
    ds, _ = worlds.make_world("linear", 7, N, 0.2)
    zones = zone_manifest(ds.id, EXPLORE, N)
    materialize(ds, zones, "explore", root / "explore")
    materialize(ds, zones, "evaluate", root / "protected")
    ledger = Ledger(root / "ledger.jsonl", fsync=False)
    extra = {} if admission == "unpatched" else {"admission": admission}
    explorer = G.Engine(ledger, Broker(root / "explore", "explore"), **extra)
    evaluator = G.Engine(ledger, Broker(root / "protected", "evaluate"), **extra)
    specs = search.grid("FAM", ds.id, FEATURES, HORIZONS)
    for spec in specs if sign else ():
        spec["hypothesis"]["expected_sign"] = sign
    explorer.open_family("FAM", "STAT-04 enforcement demonstration", "q?",
                         search.generator_descriptor(FEATURES, HORIZONS), "fixed", specs)
    return ledger, explorer, evaluator, specs


def _words(decision):
    reasons = {}
    for row in decision["held"]:
        key = row["reason"].split("(")[0].strip()
        reasons[key] = reasons.get(key, 0) + 1
    return {"promoted": len(decision["promoted"]), "held": len(decision["held"]), "held_reasons": reasons,
            "grade": decision["grade"]}


def demonstrate(mode, root=None):
    """Run the demonstration in a temporary laboratory and return words and counts (no statistics).

    base               the engine at BASE, no wrapper: what it promotes and confirms without a matrix
    guard              the wrapper with no matrix; then the reserve check of a candidate BASE promoted
    guard_fabricated   the wrapper with an invented matrix that validates everything needed
    patched            the patched engine with no binding (only in a copy with enforcement.patch applied)
    patched_fabricated the patched engine with the invented matrix
    patched_reserve_refused  the patched engine: promoted under the invented matrix, checked with none
    """
    if root is None:
        with tempfile.TemporaryDirectory() as tmp:
            return demonstrate(mode, Path(tmp))
    root = Path(root)
    patched = mode.startswith("patched")
    ledger, explorer, evaluator, specs = _laboratory(root, None if patched else "unpatched")
    out = {"mode": mode, "engine_file": Path(G.__file__).name, "patched_engine": "stat04" in Path(G.__file__).read_text("utf-8")}
    try:
        out["run"] = explorer.run_all(specs)
        explorer.evaluate_family("FAM")
        coords = decision_admission(explorer, "FAM", Binding())["family"].get("coords")
        binding = fabricated_binding(coords) if mode.endswith(("fabricated", "reserve_refused")) else Binding()
        if mode == "base":
            decision = explorer.decide("FAM")
        elif patched:
            explorer.admission = binding
            evaluator.admission = Binding() if mode == "patched_reserve_refused" else binding
            decision = explorer.decide("FAM")
        else:
            decision = Guard(explorer, binding).decide("FAM")[0]
        out["decision"] = _words(decision)
        if not decision["promoted"]:
            out["reserve"] = "no candidate: nothing was promoted, so nothing can be frozen"
            if mode == "guard":                        # a candidate promoted by the unguarded engine
                decision = explorer.decide("FAM")
                out["unguarded_decision"] = _words(decision)
        if decision["promoted"]:
            candidate = explorer.freeze(decision["promoted"][0])["body"]["candidate"]
            vault = root / "vault"
            if mode == "base" or patched:
                out["reserve"] = evaluator.reserve_check(candidate, vault)["outcome"]
            else:
                out["reserve"] = Guard(evaluator, binding).reserve_check(candidate, vault)[0]["outcome"]
            if mode == "guard":
                out["unguarded_reserve"] = evaluator.reserve_check(candidate, vault)["outcome"]
    finally:
        ledger.close()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.stat04_enforce", description=__doc__.split("\n")[0])
    ap.add_argument("--demo", required=True,
                    choices=("base", "guard", "guard_fabricated", "patched", "patched_fabricated",
                             "patched_reserve_refused"))
    a = ap.parse_args(argv)
    # Run the importable module, not `__main__`: a patched core imports `lab.stat04_enforce` and accepts
    # only its `Binding`; an object of any other class admits nothing.
    from . import stat04_enforce as module
    print(json.dumps(module.demonstrate(a.demo), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
