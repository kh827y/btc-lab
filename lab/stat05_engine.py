"""STAT-05 behind the method adapter of the P1 batch (ICD-H). Nothing imports this module yet.

Same call shapes as `lab.stat02_engine`:

    METHOD_ID
    classify(n, series, raw=None) -> {"class": one of lab.stat02.CLASSES, ...}
    single_test(n, ds, series, matrix=None) -> {"class", "method", "t", "p_two", "p_upper", "p_lower",
                                                "eligible", "coords", "reasons", ...}
    family_evaluation(specs, series, ds, reps, seed, sides=None) -> (rows, summary)

The method reports runtime eligibility only. It never reads an admissibility matrix and never
declares a trial admitted; `matrix` is accepted and ignored. Results are deterministic in the spec,
the data and the seed.

Domain (docs/lab/results/stat05/PROTOCOL.md). Validity is claimed for rules of class `exogenous`
only. A rule is eligible when `lab.stat02.classify` assigns it that class, at least one of its raw
input columns passes the column model of `lab.stat05` as a column that does not respond to returns,
and the rule is usable on the surrogate columns. Every `responsive` and every `price_path` rule is
refused with `eligible: False` and the reason.
"""
from pathlib import Path

import numpy as np

from . import inference as I
from . import policy as P
from . import stat02 as S
from . import stat05 as X
from .canonical import sha256_hex
from .spec import compute_id

HERE = Path(__file__).resolve().parent
CODE = ("stat05.py", "stat05_engine.py")
MODE = "own"                          # key of lab.stat05.MODES the adapter exposes
CLAIM = ("exogenous",)                # classes for which validity is claimed
# Changes with any change of the code path or of a constant: both live in the two files hashed here.
METHOD_ID = f"stat05.xrand.{MODE}/" + sha256_hex(
    "".join(f"{p}:{P._file_hash(HERE / p)}\n" for p in CODE).encode())[:12]
REPS = X.REPS                         # surrogate columns of a single test
FAMILY_REPS = X.FAMILY_REPS           # surrogate datasets of a family test when the caller names none


def seed_of(n, ds):
    """Seed of the randomisation of one trial: a function of the computation and the data, so a
    replay draws the same sign patterns."""
    return int(sha256_hex(f"{compute_id(n)}:{ds.content_sha256}".encode())[:12], 16)


def classify(n, series, raw=None):
    """Class of a rule: `lab.stat02.classify`, from the spec and the inputs, never a later return."""
    return S.classify(n, series, raw)


def coords(n, series):
    """Raw trial coordinates of ICD-G: horizon, bars of the series the test runs on, weight memory.

    The memory of the weights does not enter the test (nothing is batched); it is reported because
    the admission lookup of STAT-04 is keyed by it.
    """
    tr = I.Trial(n, series)
    usable = bool(tr.usable and tr.additive)
    return {"horizon": int(tr.h), "bars": int(tr.hi - tr.lo) if tr.rows else 0,
            "tau": float(tr.tau()) if usable else None}


def single_test(n, ds, series, matrix=None, reps=REPS, seed=None):
    """Conditional randomisation test of one rule: statistic, p-value of each tail, class, eligibility.

    `t` is the observed timing statistic standardised by its surrogate law. A rule that is not
    eligible has p = 1 in both tails and the reasons; it cannot be promoted by this method.
    """
    seed = seed_of(n, ds) if seed is None else seed
    cls = classify(n, series, S.sources(n, ds))
    res = X.test(n, ds, series, X.signs(reps, len(ds.t), seed, "engine"), None, X.MODES[MODE], cls["class"])
    return {"class": cls["class"], "method": "xrand" if res["eligible"] else None, "t": res["t"],
            "p_two": res["p_two"], "p_upper": res["p_upper"], "p_lower": res["p_lower"],
            "eligible": res["eligible"], "coords": coords(n, series), "reasons": list(res["reasons"]),
            "reps": res["reps"], "randomised": res["random"], "fixed": res["fixed"], "share": res["share"],
            "method_id": METHOD_ID}


def family_evaluation(specs, series, ds, reps=FAMILY_REPS, seed=0, sides=None):
    """Joint conditional randomisation of a declared family: per-member rows and a summary.

    One-sided members are named by `sides` (+1 / -1; 0 or None is two-sided). Members that are not
    eligible take no part, get p = 1 and carry the reason.
    """
    classes = [classify(n, s, S.sources(n, ds))["class"] for n, s in zip(specs, series)]
    res = X.family(specs, series, ds, reps, seed, sides, options=X.MODES[MODE], classes=classes)
    rows = [{"t": float(res["t"][k]), "p_adj": float(res["p_adj"][k]), "eligible": bool(res["eligible"][k]),
             "rule_class": classes[k], "reason": res["reasons"][k]} for k in range(len(specs))]
    return rows, {"members": res["members"], "draws": res["draws"], "method_id": METHOD_ID,
                  "p_global": float(min([r["p_adj"] for r in rows], default=1.0))}


# -- tournament interface (ICD-F) ---------------------------------------------------------------------
def own_seed(seed):
    """Seed of namespace 129 for a world seed the tournament passes on (`lab.stat05.world_seed`)."""
    return int(seed) - X.WORLD_BASE if int(seed) >= X.WORLD_BASE else int(seed)


def _classes(specs, series, ds):
    return [classify(n, s, S.sources(n, ds))["class"] for n, s in zip(specs, series)]


def procedure(alpha=0.10, reps=FAMILY_REPS, side=0.0, **options):
    """`lab.stat05.family` as a tournament procedure: promoted means eligible and adjusted p <= alpha.

    side 0 tests every member two-sided, +1 claims only that a rule times returns better than
    chance. Drawing stops once no member can reach `alpha`."""
    def run(specs, series, ds, seed):
        res = X.family(specs, series, ds, reps, own_seed(seed), np.full(len(specs), float(side)),
                       options=options, stop=alpha, classes=_classes(specs, series, ds))
        return {"promoted": res["eligible"] & (res["p_adj"] <= alpha), "p_adj": res["p_adj"], "stat": res["t"]}
    return run


def single(alpha=0.10, reps=REPS, **options):
    """One prespecified hypothesis, two-sided at `alpha` as the tournament asks; a rule that is not
    eligible gets p = 1 and cannot be claimed."""
    def run(specs, series, ds, seed):
        got = X.test_many(specs, ds, series, X.signs(reps, len(ds.t), own_seed(seed), "single"),
                          None, options, _classes(specs, series, ds))
        p = np.array([g["p_two"] for g in got])
        return {"promoted": p <= alpha, "p_adj": p, "stat": np.array([g["t"] for g in got])}
    return run


# Pipelines for `python -m lab.tournament --pipeline lab.stat05_engine:<name>`: for every mode of
# lab.stat05.MODES the two-sided family and the family with upper claims only. `pipeline` is the method.
PIPELINES = {f"pipeline_{mode}{tail}": (side, options) for mode, options in X.MODES.items()
             for tail, side in (("", 0.0), ("_upper", 1.0))}
PIPELINES["pipeline"] = PIPELINES[f"pipeline_{MODE}"]
_BUILT = {}


def __getattr__(name):
    if name in PIPELINES:
        if name not in _BUILT:
            from . import tournament as T
            side, options = PIPELINES[name]
            _BUILT[name] = T.family_pipeline(f"stat05_{name}", "stat05-candidate",
                                             procedure(0.10, side=side, **options), single(0.10, **options))
        return _BUILT[name]
    raise AttributeError(name)
