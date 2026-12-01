"""ICD-H adapter of the STAT-03 candidate: what a caller (VAL-01B, the coordinator, an engine
integration) uses. Nothing imports this module yet; `lab/engine.py` is unchanged.

    METHOD_ID
    classify(n, series, raw=None)                               -> {"class": ..., ...}
    single_test(n, ds, series, matrix=None)                     -> {...}
    family_evaluation(specs, series, ds, reps, seed, sides=None) -> (rows, summary)

The method reports runtime eligibility only: whether its statistic could be computed for this
trial. It never reads an admissibility matrix and never says that a trial is admitted; validated
admission is the lookup of STAT-04, applied by the caller. `matrix` is accepted for the call
shape of `lab.stat02_engine.single_test` and is not read. Results are deterministic in the spec,
the data and the seed.
"""
import numpy as np

from . import inference as I
from . import stat02 as S2
from . import stat03 as S3
from .canonical import sha256_hex
from .stat02_engine import seed_of

# Every constant that decides a number of the method. A change of any of them, or of the code
# path they select, changes METHOD_ID.
CONSTANTS = {
    "weights": S3.WEIGHTS, "scheme": S3.SCHEME, "single_paths": S3.SINGLE_PATHS,
    "family_paths": S3.FAMILY_PATHS, "min_rows": S3.MIN_ROWS, "q_min": S2.Q_MIN, "q_family": S2.Q_FAMILY,
    "batch_rule": list(I.RULE), "family_corr": S2.FAMILY_CORR, "ladder": S2.LADDER, "energy": S2.ENERGY,
    "response": {"corr": I.RESPONSE_CORR, "first_lags": I.RESPONSE_LAGS, "lags": S3.RESPONSE_LAGS,
                 "windows": list(S3.RESPONSE_WINDOWS), "z": S3.RESPONSE_Z},
    # 2: results of the classifier are remembered per dataset (no number changes; the tuning suite
    # was run as version 1, method stat03/621c705ebba9)
    "version": 2,
}
METHOD_ID = "stat03/" + sha256_hex(repr(sorted(CONSTANTS.items())).encode())[:12]
# Classes whose members a family test judges two-sided whatever direction was declared. This is
# the behaviour of the STAT-02 candidate and reading R2 of the open owner decision; () tests every
# member in its declared direction (reading R1). The caller chooses; this module does not.
TWO_SIDED = ("responsive", "price_path")


def classify(n, series, raw=None):
    """Class of a rule from its spec and inputs: `lab.stat03.classify`."""
    return S3.classify(n, series, raw)


def single_test(n, ds, series, matrix=None, reps=None):
    """Single test of a per-bar trial.

    {"class", "method", "t", "p_two", "p_upper", "p_lower", "eligible", "coords", "reasons", ...}.
    A price-path rule is judged by randomised price paths (`t` is the observed statistic
    standardised by its reference law); every other rule by the batch test of the candidate.
    `coords` are the raw coordinates of the trial: horizon, bars of its series and the memory of
    its weights. `eligible` says only that the statistic was computed.
    """
    tr = I.Trial(n, series)
    cls = S3.classify(n, series, S2.sources(n, ds))
    out = {"class": cls["class"], "method": None, "t": 0.0, "p_two": 1.0, "p_upper": 1.0, "p_lower": 1.0,
           "eligible": False, "coords": {"horizon": tr.h, "bars": None, "tau": None}, "reasons": [],
           "q": None, "sum": 0.0, "gap_rows": tr.gap_rows, "response": cls.get("reason")}
    if not tr.usable:
        out["reasons"] = ["no usable rows"]
        return out
    out["coords"] = {"horizon": tr.h, "bars": tr.hi - tr.lo, "tau": float(tr.tau()) if tr.additive else None}
    why = S2.path_reasons(tr)
    if not why and tr.rows < S3.MIN_ROWS:
        why = [f"fewer than {S3.MIN_ROWS} valid decisions"]
    if why:
        out["reasons"] = why
        return out
    if cls["class"] == "price_path":
        res = S3.recursive_test([n], ds, seed_of(n, ds), S3.SINGLE_PATHS if reps is None else reps, S3.SCHEME,
                                S3.PATH_STAT)[0]
        out.update(method="recursive_" + S3.SCHEME, paths=res["paths"], sum=float(I.causal_bars(tr).sum()))
    else:
        res = S3.batch_test(tr)
        out.update(method="scaled_batch", q=res["q"], sum=res.get("sum", 0.0), batch_bars=res.get("batch_bars"))
    out.update({k: res[k] for k in ("t", "p_two", "p_upper", "p_lower", "eligible", "reasons")})
    return out


def family_evaluation(specs, series, ds, reps, seed, sides=None, two_sided=TWO_SIDED):
    """`lab.stat03.family_test` and one row per member: statistic, adjusted p-value, whether the
    member took part (`eligible`), class, tier and reason. `eligible` is not an admission."""
    res = S3.family_test(specs, series, ds, reps, seed, sides, two_sided=two_sided)
    rows = [{"t_batch": float(res["t"][k]), "p_sign_flip": float(res["p_adj"][k]),
             "eligible": bool(res["admitted"][k]), "rule_class": res["classes"][k],
             "tier_bars": int(res["length"][k]), "reason": res["reasons"][k]} for k in range(len(specs))]
    return rows, {"tiers": res["tiers"], "members": res["members"],
                  "p_global": float(min([r["p_sign_flip"] for r in rows], default=1.0))}
