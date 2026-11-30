"""Stylized facts of generated paths, measured and compared with the stated targets.

Every target is an assumption recorded in params_v1.json with its reasoning; none was measured
on market data. A statistic is computed from sums pooled over independent paths, so long-lag
autocorrelations are not biased by per-path centring, and its 95% interval comes from a
delete-one-path jackknife.

    python -m lab.markets.stylized --suite dev
"""
import argparse
import json

import numpy as np

from .. import worlds as W1
from . import make, seeds
from .process import PARAMS_FILE

LONG, SHORT = 20000, 3200          # rows of a path for dependence statistics / for drawdowns
PATHS = {"long": 60, "short": 400}
REGIME_DRIFT = 0.003               # PLAN-01 section 11.2


def _pair(out, name, x, y):
    out.update({f"{name}_n": len(x), f"{name}_x": x.sum(), f"{name}_y": y.sum(),
                f"{name}_xx": (x * x).sum(), f"{name}_yy": (y * y).sum(), f"{name}_xy": (x * y).sum()})


def _corr(s, name):
    n = s[f"{name}_n"]
    mx, my = s[f"{name}_x"] / n, s[f"{name}_y"] / n
    cov = s[f"{name}_xy"] / n - mx * my
    return cov / np.sqrt((s[f"{name}_xx"] / n - mx * mx) * (s[f"{name}_yy"] / n - my * my))


def _sd(s, name):
    return np.sqrt(s[f"{name}_xx"] / s[f"{name}_n"] - (s[f"{name}_x"] / s[f"{name}_n"]) ** 2)


def return_sums(close):
    """Sums behind the return statistics of one path."""
    lp = np.log(close)
    r = np.diff(lp)
    a, out = np.abs(r), {}
    _pair(out, "r", r, r)
    _pair(out, "r1", r[1:], r[:-1])
    for k in (1, 10, 100, 250):
        _pair(out, f"a{k}", a[k:], a[:-k])
    for k in range(1, 11):
        _pair(out, f"lev{k}", r[:-k], a[k:])
    out.update(tail9=(a > 0.09).sum(), tail15=(a > 0.15).sum())
    return out


def null_sums(seed):
    ds, truth = make("market", seed, LONG)
    c = ds.columns
    lp = np.log(c["close"])
    r, out = np.diff(lp), return_sums(c["close"])
    _pair(out, "flow0", c["flow"][1:], r)
    _pair(out, "flow1", c["flow"][:-1], r)
    _pair(out, "lev_next", c["lev"][:-1], r)
    _pair(out, "lev_past", c["lev"][30:], lp[30:] - lp[:-30])
    _pair(out, "val1", c["val"][1:], c["val"][:-1])
    _pair(out, "val_price", c["val"][365:], lp[365:] - lp[:-365])
    _pair(out, "slow1", c["slow"][1:], c["slow"][:-1])
    rev = c["macro_r1"] - c["macro"]
    _pair(out, "rev", rev, rev)
    _pair(out, "macro", c["macro"], c["macro"])
    at = truth["hidden"]["break_at"]
    _pair(out, "brk_before", c["brk"][:at], c["brk"][:at])
    _pair(out, "brk_after", c["brk"][at:], c["brk"][at:])
    out.update(rows=len(lp), steps=(np.diff(c["macro"]) != 0).sum(), events=c["event"].sum(),
               late_nan=np.isnan(c["late"]).sum())
    return out


def regime_sums(seed):
    ds, truth = make("market", seed, LONG, regime_drift=REGIME_DRIFT)
    regime = truth["hidden"]["regime"]
    r, up = np.diff(np.log(ds.columns["close"])), regime[1:] > 0
    return {"rows": len(regime), "flips": (np.diff(regime) != 0).sum(), "up_n": up.sum(),
            "up_r": r[up].sum(), "down_n": (~up).sum(), "down_r": r[~up].sum()}


def drawdown_sums(seed):
    lp = np.log(make("market", seed, SHORT, regime_drift=REGIME_DRIFT)[0].columns["close"])
    return {"paths": 1, "deep": float(np.exp((lp - np.maximum.accumulate(lp)).min()) < 0.30)}


def v1_sums(seed):
    return return_sums(W1.make_world("null_garch", seed, LONG)[0].columns["close"])


# id -> (group, statistic of pooled sums)
STATISTICS = {
    "daily_vol": ("null", lambda s: _sd(s, "r")),
    "tail_9pct": ("null", lambda s: s["tail9"] / s["r_n"]),
    "extreme_15pct": ("null", lambda s: s["tail15"] / s["r_n"]),
    "return_acf1": ("null", lambda s: _corr(s, "r1")),
    "abs_acf1": ("null", lambda s: _corr(s, "a1")),
    "abs_acf250": ("null", lambda s: _corr(s, "a250")),
    "abs_acf_decay": ("null", lambda s: _corr(s, "a100") / _corr(s, "a10")),
    "leverage": ("null", lambda s: sum(_corr(s, f"lev{k}") for k in range(1, 11)) / 10),
    "regime_length": ("regime", lambda s: s["rows"] / s["flips"]),
    "regime_drift_gap": ("regime", lambda s: s["up_r"] / s["up_n"] - s["down_r"] / s["down_n"]),
    "deep_drawdown": ("drawdown", lambda s: s["deep"] / s["paths"]),
    "flow_feedback": ("null", lambda s: _corr(s, "flow0")),
    "flow_no_prediction": ("null", lambda s: _corr(s, "flow1")),
    "lev_response": ("null", lambda s: _corr(s, "lev_past")),
    "lev_no_prediction": ("null", lambda s: _corr(s, "lev_next")),
    "val_persistence": ("null", lambda s: _corr(s, "val1")),
    "val_price_link": ("null", lambda s: _corr(s, "val_price")),
    "slow_persistence": ("null", lambda s: _corr(s, "slow1")),
    "macro_step_rate": ("null", lambda s: s["steps"] / s["r_n"]),
    "macro_revision": ("null", lambda s: _sd(s, "rev") / _sd(s, "macro")),
    "event_rate": ("null", lambda s: s["events"] / s["rows"]),
    "late_missing": ("null", lambda s: s["late_nan"] / s["rows"]),
    "break_scale": ("null", lambda s: _sd(s, "brk_after") / _sd(s, "brk_before")),
}
GROUPS = {"null": (null_sums, "long"), "regime": (regime_sums, "long"),
          "drawdown": (drawdown_sums, "short"), "v1": (v1_sums, "long")}
# Not targets: the same statistics on the v1 null world, for contrast.
REFERENCE = {"v1_abs_acf250": ("v1", STATISTICS["abs_acf250"][1]),
             "v1_abs_acf_decay": ("v1", STATISTICS["abs_acf_decay"][1])}


def jackknife(rows, stat):
    """Estimate and 95% interval of a statistic of sums pooled over independent paths."""
    keys = sorted(rows[0])
    table = np.array([[float(r[k]) for k in keys] for r in rows])
    total = table.sum(axis=0)
    est = float(stat(dict(zip(keys, total))))
    loo = stat({k: total[i] - table[:, i] for i, k in enumerate(keys)})
    m = len(rows)
    se = float(np.sqrt((m - 1) / m * ((loo - loo.mean()) ** 2).sum()))
    return est, [est - 1.96 * se, est + 1.96 * se]


def targets():
    return json.loads(PARAMS_FILE.read_text("utf-8"))["targets"]


def check(suite="dev", scale=1.0, mapper=map):
    """Every target with its estimate, interval and state: pass, marginal (the estimate is in
    the band and the interval crosses a bound) or fail. `mapper` may be a pool's map."""
    sums = {}
    for name, (fn, length) in GROUPS.items():
        sums[name] = list(mapper(fn, seeds(suite, max(8, int(PATHS[length] * scale)))))
    out = []
    for t in targets():
        group, stat = STATISTICS[t["id"]]
        est, ci = jackknife(sums[group], stat)
        inside = t["low"] <= est <= t["high"]
        state = "fail" if not inside else "pass" if t["low"] <= ci[0] and ci[1] <= t["high"] \
            else "marginal"
        out.append({"id": t["id"], "statistic": t["statistic"], "low": t["low"], "high": t["high"],
                    "basis": t["basis"], "estimate": est, "ci95": ci, "paths": len(sums[group]),
                    "rows_per_path": LONG if GROUPS[group][1] == "long" else SHORT, "state": state})
    for name, (group, stat) in REFERENCE.items():
        est, ci = jackknife(sums[group], stat)
        out.append({"id": name, "statistic": "the same statistic on lab.worlds null_garch",
                    "basis": "reference", "estimate": est, "ci95": ci, "paths": len(sums[group]),
                    "rows_per_path": LONG, "state": "reference"})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.markets.stylized")
    ap.add_argument("--suite", choices=("tune", "dev"), default="dev")
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args(argv)
    for row in check(a.suite, a.scale):
        band = f"[{row['low']:g}, {row['high']:g}]" if "low" in row else "-"
        print(f"{row['id']:20s} {row['estimate']:9.4f}  [{row['ci95'][0]:.4f}, {row['ci95'][1]:.4f}]"
              f"  band {band:18s} {row['state']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
