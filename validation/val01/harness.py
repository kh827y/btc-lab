"""VAL-01 harness: rules, families, the adapter that calls the lab, and rate bookkeeping.

`lab.engine` and `lab.evaluate` are the system under test and are called only from this file
(class Lab). After integration I1 the coordinator can point these few calls at the corrected
core and rerun every failure world unchanged.
"""
import math
import sys
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import indep as I  # noqa: E402
import worlds as W  # noqa: E402
from lab import CONTRACT, search  # noqa: E402
from lab import engine as G  # noqa: E402
from lab import evaluate as E  # noqa: E402
from lab import policy as P  # noqa: E402
from lab.spec import maturity_rows, normalize  # noqa: E402

THRESHOLD = 1.5          # a failure is a rejection rate above 1.5 x nominal (plan, VAL-01)
POLICY = P.load()
FLIPS = POLICY["exploration"]["sign_flips"]


# -- specs --------------------------------------------------------------------------------------
def spec(title, features, signal, position=None, horizon=28, kind="forward_log_return", lag=1,
         step=1, sign="any", condition=None, baseline=None, start=None, max_missing=None,
         variant=None, sources=None):
    s = {"contract": CONTRACT, "title": title, "family": "VAL01", "evidence_level": "exploratory",
         "question": "VAL-01 synthetic attack on the inference layer.",
         "hypothesis": {"statement": title, "expected_sign": sign},
         "provenance": {"origin": "programmatic", "generator": "val01"},
         "data": {"dataset": "world", "zone": "explore", "step": step},
         "features": features, "signal": signal,
         "target": {"source": "close", "kind": kind, "horizon": horizon, "execution_lag": lag},
         "extensions": {"variant": variant, "sources": sources or []}}
    if position is not None:
        s["position"] = position
    if condition is not None:
        s["condition"] = condition
    if baseline is not None:
        s["baseline"] = baseline
    if start is not None:
        s["data"]["start"] = start
    if max_missing is not None:
        s["missing"] = {"policy": "skip", "max_fraction": max_missing}
    return normalize(s)


def _x(source, transforms):
    return [{"name": "x", "source": source, "transforms": transforms}]


ONE = {"kind": "feature", "feature": "x"}
GT = lambda v: {"kind": "threshold", "op": ">", "value": v}     # noqa: E731
LT = lambda v: {"kind": "threshold", "op": "<", "value": v}     # noqa: E731
Z = lambda w: [{"op": "zscore", "w": w}]                        # noqa: E731
RANK = lambda w: [{"op": "rank", "w": w}]                       # noqa: E731
RET = lambda k: [{"op": "logret", "k": k}]                      # noqa: E731

# name -> (source, transforms, position). Price rules are those of plan section 2.3, probe A.
BASE_RULES = {
    "dip_rank365": ("close", RANK(365), LT(0.25)),
    "dip_ret30": ("close", RET(30), LT(-0.15)),
    "trend_z200": ("close", Z(200), GT(0.0)),
    "mom_ret90": ("close", RET(90), GT(0.0)),
    "dip_rank180": ("close", RANK(180), LT(0.25)),
    "dip_ret60": ("close", RET(60), LT(-0.20)),
    "f3_z90": ("f3", Z(90), GT(0.0)),
    "f3_raw": ("f3", [], GT(0.0)),
    "f0_z90": ("f0", Z(90), GT(0.0)),
    "f0_raw": ("f0", [], GT(0.0)),
    "f1_raw": ("f1", [], GT(0.0)),
    "f1_low": ("f1", [], LT(0.0)),
    "f5_raw": ("f5", [], GT(0.0)),
    "f3_z365": ("f3", Z(365), GT(0.0)),
    "f3_rare": ("f3", RANK(365), GT(0.97)),
    "f0_rare": ("f0", RANK(365), GT(0.97)),
    "f3_score": ("f3", Z(90), {"kind": "score"}),
}
_RULES = {}


def rule(name, horizon=28, **kw):
    """A cached single-feature rule, e.g. rule("dip_rank365", 90, sign="+")."""
    key = (name, horizon, tuple(sorted(kw.items())))
    if key not in _RULES:
        source, transforms, position = BASE_RULES[name]
        _RULES[key] = spec(f"{name} h{horizon}", _x(source, transforms), ONE, position, horizon,
                           variant=name, sources=[source], **kw)
    return _RULES[key]


def grid102():
    """The lab's own fixed 102-configuration search family (lab.search.grid)."""
    if "grid" not in _RULES:
        _RULES["grid"] = [normalize(s) for s in search.grid("VAL01", "world")]
    return _RULES["grid"]


def level_family(kind="forward_log_return", step=1, horizons=(28, 90), sign="any"):
    """48 level rules (plan section 2.3, probe B): raw level, 365-bar z-score, 730-bar rank on
    six features and two horizons."""
    key = ("level", kind, step, horizons, sign)
    if key not in _RULES:
        out = []
        for h in horizons:
            for i in range(6):
                for name, tr, pos in (("raw>0", [], GT(0.0)), ("raw>1", [], GT(1.0)),
                                      ("z365>0", Z(365), GT(0.0)),
                                      ("rank730>0.8", RANK(730), GT(0.8))):
                    out.append(spec(f"f{i} {name} h{h}", _x(f"f{i}", tr), ONE, pos, h, kind=kind,
                                    step=step, sign=sign, variant=name, sources=[f"f{i}"]))
        _RULES[key] = out
    return _RULES[key]


def raw_family(kind, step, horizons, sign="any"):
    """12 or 6 raw-level rules on the six features: the smallest family that shows a path."""
    key = ("raw", kind, step, horizons, sign)
    if key not in _RULES:
        _RULES[key] = [spec(f"f{i} raw>0 h{h}", _x(f"f{i}", []), ONE, GT(0.0), h, kind=kind,
                            step=step, sign=sign, variant="raw>0", sources=[f"f{i}"])
                       for h in horizons for i in range(6)]
    return _RULES[key]


def price_family(sign_dips="any", sign_trends="any"):
    """12 rules computed from the price: six dip rules and six trend or momentum rules."""
    key = ("price", sign_dips, sign_trends)
    if key not in _RULES:
        out = []
        for h in (28, 90):
            for name in ("dip_rank365", "dip_rank180", "dip_ret30"):
                out.append(rule(name, h, sign=sign_dips))
            for name in ("trend_z200", "mom_ret90"):
                out.append(rule(name, h, sign=sign_trends))
            out.append(spec(f"mom_ret30 h{h}", _x("close", RET(30)), ONE, GT(0.0), h,
                            sign=sign_trends, variant="mom_ret30", sources=["close"]))
        _RULES[key] = out
    return _RULES[key]


def blocked(st):
    """Flags for which Engine.decide holds a candidate instead of promoting it."""
    return bool({"suspect_leak", "few_episodes", "pit_unverified"} & set(st["flags"]))


# -- the lab, as the engine would call it ---------------------------------------------------------
class Lab:
    """The lab's own code path for one trial and for one family."""

    @staticmethod
    def single(n, ds, cache=None, valid_mask=None):
        """(t, batches, verdict) from Engine's trial statistics, or None for insufficient data."""
        s = G.compute(n, ds, cache=cache)
        if valid_mask is not None:
            s["valid"] = s["valid"] & valid_mask
        st = G.trial_statistics(n, ds, s, POLICY)
        if st["verdict"] == "insufficient_data":
            return None
        return float(st["t"]), int(st["batches"]), st["verdict"]

    @staticmethod
    def series(n, ds):
        s = G.compute(n, ds)
        return G.differential(n, s), s

    @staticmethod
    def family(specs, ds, seed=0, reps=FLIPS, pre=None):
        """Engine.evaluate_family's statistics: adjusted p-values over the judged members."""
        cache = {}
        series = pre or [G.compute(n, ds, cache=cache) for n in specs]
        st = [G.trial_statistics(n, ds, s, POLICY) for n, s in zip(specs, series)]
        live = [i for i, x in enumerate(st) if x["verdict"] != "insufficient_data"]
        if not live:
            return None
        sp, se = [specs[i] for i in live], [series[i] for i in live]
        D, gap = G.family_matrix(sp, se)
        q = E.batches(len(D), gap)
        sides = [{"+": 1, "-": -1, "any": 0}[n["hypothesis"]["expected_sign"]] for n in sp]
        sf = E.sign_flip_max_t(E.batch_matrix(D, q, gap), reps, seed, sides)
        # Engine.decide: adjusted p at or below the promotion threshold and no blocking flag.
        winners = [(p, -abs(t), i) for p, t, i in zip(sf["p_adj"], sf["t"], live)
                   if p <= POLICY["exploration"]["promotion_alpha"] and not blocked(st[i])]
        return {"p_global": float(sf["p_global"]), "q": int(q), "live": live, "gap": int(gap),
                "p_adj": sf["p_adj"], "t": sf["t"], "rows": len(D), "promoted": bool(winners),
                "winner": min(winners)[2] if winners else None, "stats": st}

    @staticmethod
    def reserve(n, ds, explore_end, direction, alpha=POLICY["reserve"]["one_sided_alpha"]):
        """The statistical lines of Engine.reserve_check: replicated / contradicted / inconclusive."""
        s = G.compute(n, ds)
        s["valid"] = s["valid"] & (np.arange(len(ds.t)) >= explore_end + maturity_rows(n))
        rows = int(s["valid"].sum())
        windows = rows * n["data"]["step"] // n["target"]["horizon"]
        if windows < POLICY["reserve"]["min_nonoverlapping_windows"] \
                or float(s["p"][s["valid"]].std()) == 0.0:
            return "inconclusive", None
        d, gap, _ = G.differential(n, s)
        bm = E.batch_means(d, E.batches(len(d), gap), gap)
        p_one = float(stats.t.sf(direction * bm["t"], bm["q"] - 1))
        return ("replicated" if p_one <= alpha else "contradicted" if p_one >= 1 - alpha
                else "inconclusive"), (bm["t"], bm["q"])


def columns_of(ds):
    return ds.columns, {k: v["availability_lag"] for k, v in ds.meta["columns"].items()}


# -- rates --------------------------------------------------------------------------------------
def rate(k, n, nominal=None):
    """A rate with its simulation count, 95% Wilson interval and verdict against 1.5 x nominal."""
    k, n = int(k), int(n)
    lo, hi = I.wilson(k, n)
    out = {"k": k, "n": n, "rate": round(k / n, 4) if n else None,
           "ci95": [round(lo, 4), round(hi, 4)]}
    if nominal is not None:
        limit = THRESHOLD * nominal
        out["nominal"] = nominal
        out["verdict"] = "FAIL" if lo > limit else "clear" if hi < limit else "inconclusive"
    return out


def single_summary(results):
    """results: list of (t, q, verdict) or None. One-sided rates use the engine's own batches."""
    got = [r for r in results if r is not None]
    out = {"sims": len(results), "usable": len(got)}
    if not got:
        return out
    t = np.array([g[0] for g in got])
    q = np.array([g[1] for g in got])
    up = stats.t.ppf(0.95, q - 1)
    out.update(
        mean_t=round(float(t.mean()), 3),
        se_mean_t=round(float(t.std(ddof=1) / math.sqrt(len(t))), 3) if len(t) > 1 else None,
        batches=[int(q.min()), int(q.max())],
        favourable_5=rate((t > up).sum(), len(t), 0.05),
        unfavourable_5=rate((t < -up).sum(), len(t), 0.05),
        two_sided_5=rate(sum(g[2] == "unadjusted_signal" for g in got), len(t), 0.05))
    return out


def family_summary(results):
    """results: list of (p_global, promoted) or None. `promoted_e2` applies Engine.decide's
    flags; the two `any_at` rates are the bare family test."""
    ok = [r for r in results if r is not None]
    got = np.array([r[0] for r in ok], dtype=float)
    out = {"sims": len(results), "usable": int(len(got))}
    if len(got):
        out.update(any_at_0_05=rate((got <= 0.05).sum(), len(got), 0.05),
                   any_at_0_10=rate((got <= 0.10).sum(), len(got), 0.10),
                   promoted_e2=rate(sum(r[1] for r in ok), len(got),
                                    POLICY["exploration"]["promotion_alpha"]))
    return out
