"""What `lab.engine` would call if STAT-02 were integrated. Nothing imports this module yet.

The engine keeps deciding what is recorded; this module only answers three questions for it, with
`lab.stat02`: the single test of one trial, the adjusted test of a family, and the one-sided test
of a reserve check. The unapplied patch docs/lab/results/stat02/core.patch replaces three blocks
of `lab/engine.py` by calls to these functions (docs/lab/results/stat02/INTEGRATION.md).

Admission is reported for two uses and never merged into one flag: `one_sided` is criterion (b)
of STAT-01, `two_sided` is the two-sided use of STAT-02. Both come from the matrix lookup of
`lab.stat02.admission` and fail closed.
"""
import numpy as np
from scipy import stats

from . import inference as I
from . import stat02 as S
from .access import Dataset
from .canonical import sha256_hex
from .spec import compute_id

RECURSIVE_PATHS = 999       # randomised paths for the single test of a price-path rule
FAMILY_PATHS = 499          # randomised paths for the price-path tier of a family


def seed_of(n, ds):
    """Seed of the randomisation of one trial: a function of the computation and the data, so a
    replay draws the same paths."""
    return int(sha256_hex(f"{compute_id(n)}:{ds.content_sha256}".encode())[:12], 16)


def flip_rows(n, ds, valid, reps, seed, stat=S.bar_t):
    """`lab.stat02.recursive_flip` for one rule on the decisions marked `valid` (a reserve check
    judges only the rows after the exploration zone). Returns T[reps + 1] or None."""
    from . import engine as G
    target = n["target"]["source"]
    paths = S.flip_paths(ds.columns[target], reps, seed)
    if paths is None:
        return None
    out = np.full(reps + 1, np.nan)
    for j, path in enumerate(paths):
        series = G.compute(n, Dataset(ds.id, ds.t, {**ds.columns, target: path}, ds.meta))
        tr = I.Trial(n, dict(series, valid=series["valid"] & valid))
        if tr.usable:
            out[j] = stat(tr)
    return out if np.isfinite(out).all() else None


def single_test(n, ds, series, matrix=None, reps=RECURSIVE_PATHS):
    """Single test of a per-bar trial: statistic, p-values of both tails, class and admission.

    A price-path rule is judged by recursive sign randomisation; its `t` is the observed statistic
    standardised by the simulated null law and `q` is None. Every other rule is judged by the
    batch test. `admitted` holds one flag per use; `reasons` explains each use that is refused.
    """
    tr = I.Trial(n, series)
    cls = S.classify(n, series, S.sources(n, ds))
    out = {"class": cls["class"], "method": None, "t": 0.0, "q": None, "p_two": 1.0, "p_upper": 1.0,
           "p_lower": 1.0, "sum": 0.0, "tau": None, "batch_bars": None, "eligible": False, "cell": None,
           "admitted": {use: False for use in S.USES}, "reasons": {use: [] for use in S.USES},
           "crit": float(stats.norm.ppf(0.975)), "crit80": float(stats.norm.ppf(0.8))}
    if not tr.usable:
        out["reasons"] = {use: ["no usable rows"] for use in S.USES}
        return out
    test, extra = None, []
    if cls["class"] == "price_path" and not S.path_reasons(tr):
        out.update(method="recursive_flip", sum=float(I.causal_bars(tr).sum()), tau=tr.tau())
        T = flip_rows(n, ds, tr.valid, reps, seed_of(n, ds))
        if T is None:
            extra = ["price path: the rule could not be recomputed on randomised paths"]
        else:
            got = S.flip_summary(T[:, None])
            out.update(t=float(got["t"][0]), p_two=float(got["p_two"][0]), p_upper=float(got["p_upper"][0]),
                       p_lower=float(got["p_lower"][0]), paths=int(got["reps"]))
    else:
        test = S.block_test(tr, cls)
        up, lo = S.one_sided(test["t"], test["q"]) if test["q"] >= 2 else (1.0, 1.0)
        out.update(method="block_test", t=test["t"], q=test["q"], p_two=test["p_two"], p_upper=up, p_lower=lo,
                   sum=test["sum"], tau=test["tau"], batch_bars=test["batch_bars"])
        if test["q"] >= 2:
            out.update(crit=float(stats.t.ppf(0.975, test["q"] - 1)), crit80=float(stats.t.ppf(0.8, test["q"] - 1)))
    for use in S.USES:
        adm = S.admission(tr, cls, use, matrix, test)
        out["eligible"] = adm["eligible"] and not extra
        out["cell"] = adm["cell"]
        out["admitted"][use] = adm["validated"] and not extra
        out["reasons"][use] = extra + adm["reasons"]
    return out


def family_evaluation(specs, series, ds, reps, seed, sides=None):
    """`lab.stat02.family_test` with a recursive tier for price-path members, and the per-member
    record the engine writes: statistic, adjusted p-value, admission, tier and reason."""
    res = S.family_test(specs, series, ds, reps, seed, sides, recursive=FAMILY_PATHS)
    rows = [{"t_batch": float(res["t"][k]), "p_sign_flip": float(res["p_adj"][k]),
             "admitted": bool(res["admitted"][k]), "rule_class": res["classes"][k],
             "tier_bars": int(res["length"][k]), "reason": res["reasons"][k]} for k in range(len(specs))]
    return rows, {"tiers": res["tiers"], "members": res["members"],
                  "p_global": float(min([r["p_sign_flip"] for r in rows], default=1.0))}
