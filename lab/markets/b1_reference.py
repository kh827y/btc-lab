"""Frozen B1 numerical reference, synthetic benchmark only.

These functions are copied verbatim from the B1 engine, not an alternative
research engine. The original inference is known to be invalid in several
worlds. Never use it for real evidence or promotion.
"""
import numpy as np
from scipy import stats
from .. import evaluate as E
from ..spec import maturity_rows, overlap_rows, used_features

SOURCE_COMMIT = "a818d4bf8a99e5ffc3c3da8649e2413171f32c94"
SOURCE_ENGINE_BLOB = "1599d5b1ed7c44acfc081f68b1b05765666d70d3"
SOURCE_COMPUTE_FINGERPRINT = "113ad4f591ea46b1283f19cd9ce01da8d98d3568dcee47e30f9daf3d484464d0"


def decision_series(series):
    """Per-decision products of centred position and centred label; their mean is the timing
    covariance. Labels of neighbouring decisions overlap, so this series is autocorrelated."""
    p, y = series["p"][series["valid"]], series["y"][series["valid"]]
    return (p - p.mean()) * (y - y.mean())


def tranche_weights(n, series):
    """w[s]: summed centred positions of the tranches held over bar s.

    A decision at bar t is held over bars t+L+1 .. t+L+h, so bar s carries the decisions made
    at s-L-h .. s-L-1, all of them known before bar s opens.
    """
    lag, h, v = n["target"]["execution_lag"], n["target"]["horizon"], series["valid"]
    centred = np.where(v, series["p"] - series["p"][v].mean(), 0.0)
    cs = np.concatenate([[0.0], np.cumsum(centred)])
    idx = np.arange(len(centred))
    return cs[np.clip(idx - lag, 0, None)] - cs[np.clip(idx - lag - h, 0, None)]


def differential(n, series):
    """The series inference is run on: (values, purge gap, first row).

    For forward log returns the overlapping decisions are rewritten as one term per bar,
    e[s] = w[s] * (r[s] - mean r). The sum is unchanged, sum_s e[s] = sum_t (p[t] - mean p) *
    y[t], but when returns are unpredictable each term has mean zero given the past, so the
    terms are uncorrelated however long the horizon and however persistent the feature
    (the aggregation of Hodrick, 1992, and Britten-Jones, Neuberger and Nolte, 2011).
    Other targets keep the per-decision series and are purged by the label overlap.
    """
    if not series["additive"]:
        return decision_series(series), overlap_rows(n), None
    rows = np.flatnonzero(series["valid"])
    lo = rows[0] + n["target"]["execution_lag"] + 1
    hi = rows[-1] + maturity_rows(n) + 1
    r = series["r"][lo:hi]
    return tranche_weights(n, series)[lo:hi] * (r - r.mean()), 0, int(lo)


def trial_statistics(n, ds, series, policy):
    """Single-trial numbers. They are unadjusted for selection: grade E1 at best."""
    valid, rows = series["valid"], int(series["valid"].sum())
    coverage = rows / max(1, int(series["eligible"].sum()))
    used = used_features(n)
    pit = {ds.meta["columns"][f["source"]]["pit"] for f in n["features"] if f["name"] in used}
    flags = ["pit_unverified"] if pit - {"verified", "synthetic"} else []
    out = {"rows": rows, "coverage": coverage, "flags": flags}
    p = series["p"][valid]
    if rows < n["evaluation"]["min_obs"] or 1.0 - coverage > n["missing"]["max_fraction"] \
            or float(p.std()) == 0.0:
        return {**out, "verdict": "insufficient_data"}
    y = series["y"][valid]
    cov = float(((p - p.mean()) * (y - y.mean())).mean())
    d, gap, _ = differential(n, series)
    bm = E.batch_means(d, E.batches(len(d), gap), gap)
    se = abs(cov / bm["t"]) if bm["t"] else float("inf")
    crit = float(stats.t.ppf(0.975, bm["q"] - 1))
    lo, hi = cov - crit * se, cov + crit * se
    out.update(timing_cov=cov, exposure=float(p.mean()),
               correlation=cov / float(p.std() * y.std()) if float(y.std()) > 0 else 0.0,
               inference="per_bar_tranche_series" if series["additive"] else "per_decision_purged",
               nonoverlapping_windows=rows * n["data"]["step"] // n["target"]["horizon"],
               t=bm["t"], p_two=bm["p_two"], se=se, batches=bm["q"], purge_gap=gap,
               ci95=[lo, hi], mde80=float((crit + stats.t.ppf(0.8, bm["q"] - 1)) * se))
    if np.isin(p, (0.0, 1.0)).all():
        on = p == 1.0
        out.update(mean_on=float(y[on].mean()), mean_off=float(y[~on].mean()),
                   on_episodes=int((np.diff(np.concatenate([[0.0], p])) == 1.0).sum()))
        if out["on_episodes"] < policy["exploration"]["min_on_episodes"]:
            flags.append("few_episodes")
        fee = 2.0 * n["costs"]["fee_bps_per_side"] / 1e4
        out["excess_vs_always_long"] = float(((p - 1.0) * (y - fee)).mean())
    if out["nonoverlapping_windows"] < 20:
        flags.append("few_windows")
    if abs(out["correlation"]) >= policy["exploration"]["suspect_abs_correlation"]:
        flags.append("suspect_leak")           # too good to be true: check availability first
    sign = n["hypothesis"]["expected_sign"]
    out["sign_matches_hypothesis"] = None if sign == "any" else bool((cov > 0) == (sign == "+"))
    mue = n["evaluation"]["minimum_useful_effect"]
    if bm["p_two"] <= 0.05:
        out["verdict"] = "unadjusted_signal"
    elif mue is not None and max(abs(lo), abs(hi)) < mue:
        out["verdict"] = "bounded_null"        # a useful effect is excluded, not merely unseen
    else:
        out["verdict"] = "inconclusive"
    return out


def family_matrix(specs, series):
    """Inference series of a whole family on one contiguous calendar, and the purge gap.

    Rows where a configuration holds nothing contribute zero. If any member needs the
    per-decision form, every member uses it, so one set of batches serves the family.
    """
    additive = all(s["additive"] for s in series)
    cols = np.zeros((len(series[0]["valid"]), len(series)))
    for k, (n, s) in enumerate(zip(specs, series)):
        if additive:
            d, _, lo = differential(n, s)
            cols[lo:lo + len(d), k] = d
        else:
            cols[s["valid"], k] = decision_series(s)
    rows = np.flatnonzero(np.abs(cols).sum(axis=1) > 0)
    gap = 0 if additive else max(overlap_rows(n) for n in specs)
    return cols[rows[0]:rows[-1] + 1], gap


