"""PLAN-01 review probes. Synthetic data only; reads the lab core, changes nothing in it.

Run from the repository root:  python docs/lab/plan01/probes.py [A B C D E] --out result.json
Each probe answers one question raised in docs/lab/MASTER_DEVELOPMENT_PLAN.md (section 2).
Seeds are fixed, so a rerun on the same library versions reproduces the committed result.
"""
import argparse
import copy
import json
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import stats
from scipy.signal import lfilter

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from lab import benchmark as B, engine as G, evaluate as E, search, worlds  # noqa: E402
from lab.access import Broker, Dataset, materialize, zone_manifest  # noqa: E402
from lab.engine import Engine  # noqa: E402
from lab.ledger import Ledger  # noqa: E402
from lab.spec import normalize  # noqa: E402


def _rate(k, n):
    lo, hi = E.wilson(int(k), int(n))
    return {"rate": round(k / n, 4), "ci95": [round(lo, 4), round(hi, 4)], "n": int(n)}


def _head(ds, rows):
    return Dataset(ds.id, ds.t[:rows], {k: v[:rows] for k, v in ds.columns.items()}, ds.meta)


def _t(n, s):
    if s["valid"].sum() < 100 or s["p"][s["valid"]].std() == 0:
        return None
    d, gap, _ = G.differential(n, s)
    bm = E.batch_means(d, E.batches(len(d), gap), gap)
    return bm["t"], bm["q"]


# -- A. Rules computed from the price itself, on worlds where returns are unpredictable ----------
def price_specs():
    one = {"kind": "feature", "feature": "x"}
    x = lambda t: [{"name": "x", "source": "close", "transforms": t}]
    gt = lambda v: {"kind": "threshold", "op": ">", "value": v}
    lt = lambda v: {"kind": "threshold", "op": "<", "value": v}
    out = {}
    for h in (7, 28, 90):
        for name, tr, pos in (("trend_z200", [{"op": "zscore", "w": 200}], gt(0.0)),
                              ("mom_ret90", [{"op": "logret", "k": 90}], gt(0.0)),
                              ("dip_rank365", [{"op": "rank", "w": 365}], lt(0.25)),
                              ("dip_ret30", [{"op": "logret", "k": 30}], lt(-0.15))):
            out[f"{name}_h{h}"] = normalize(search._spec("P", "w", f"{name} h{h}", x(tr), one, pos,
                                                         h, name, ["close"]))
    return out


def probe_a_world(task):
    kind, seed, rows = task
    ds = _head(worlds.make_world(kind, seed, 3200, 0.0)[0], rows)
    out = {}
    for name, n in price_specs().items():
        r = _t(n, G.compute(n, ds))
        out[name] = None if r is None else r
    return out


def probe_a(sims, workers):
    report = {}
    for kind in ("null_iid", "null_garch"):
        for rows in (700, 1200, 2500):
            tasks = [(kind, s, rows) for s in range(50000, 50000 + sims)]
            with ProcessPoolExecutor(workers) as pool:
                res = list(pool.map(probe_a_world, tasks, chunksize=16))
            cell = {}
            for name in res[0]:
                got = [r[name] for r in res if r[name] is not None]
                if len(got) < sims // 2:
                    cell[name] = {"usable": len(got)}
                    continue
                t = np.array([g[0] for g in got])
                q = np.array([g[1] for g in got])
                up, lo = stats.t.ppf(0.95, q - 1), stats.t.ppf(0.975, q - 1)
                cell[name] = {"usable": len(got), "mean_t": round(float(t.mean()), 3),
                              "se_mean_t": round(float(t.std(ddof=1) / np.sqrt(len(t))), 3),
                              "reject_upper_5": _rate((t > up).sum(), len(t)),
                              "reject_lower_5": _rate((t < -up).sum(), len(t)),
                              "reject_two_sided_5": _rate((np.abs(t) > lo).sum(), len(t))}
            report[f"{kind}@{rows}"] = cell
    return report


# -- B. Slow drift regimes and slow features: level rules a valuation hypothesis would use ---------
def slow_world(seed, n, regime_len, drift, rho):
    rng = np.random.default_rng([20261129, int(seed), int(regime_len), int(round(rho * 1e4)),
                                 int(round(drift * 1e6))])
    regime = np.where(np.cumsum(rng.random(n) < 1.0 / regime_len) % 2 == 0, 1.0, -1.0)
    regime = regime * (1.0 if rng.random() < 0.5 else -1.0)
    f = [lfilter([np.sqrt(1 - rho * rho)], [1.0, -rho], rng.standard_normal(n + 4000))[4000:]
         for _ in range(6)]
    eps = rng.standard_t(5, n) / np.sqrt(5.0 / 3.0)
    var = np.full(n, worlds.DAILY_VOL ** 2)
    a, b = 0.08, 0.90
    w = worlds.DAILY_VOL ** 2 * (1 - a - b)
    for t in range(1, n):
        var[t] = w + a * var[t - 1] * eps[t - 1] ** 2 + b * var[t - 1]
    r = worlds.DRIFT + drift * regime + np.sqrt(var) * eps
    cols = {"close": 100.0 * np.exp(np.cumsum(r)), "regime": regime}
    cols.update({f"f{i}": f[i] for i in range(6)})
    meta = {k: {"availability_lag": 0, "pit": "synthetic",
                "role": "price" if k == "close" else "feature"} for k in cols}
    return Dataset(f"slow-{seed}", np.arange(n, dtype=np.int64), cols,
                   {"columns": meta, "frequency": "1D", "source": "plan01-probe"})


def level_specs():
    one = {"kind": "feature", "feature": "x"}
    gt = lambda v: {"kind": "threshold", "op": ">", "value": v}
    out = []
    for h in (28, 90):
        for i in range(6):
            x = lambda t: [{"name": "x", "source": f"f{i}", "transforms": t}]
            for name, tr, pos in (("raw>0", [], gt(0.0)), ("raw>1", [], gt(1.0)),
                                  ("z365>0", [{"op": "zscore", "w": 365}], gt(0.0)),
                                  ("rank730>0.8", [{"op": "rank", "w": 730}], gt(0.8))):
                out.append(normalize(search._spec("L", "w", f"f{i} {name} h{h}", x(tr), one, pos, h,
                                                  name, [f"f{i}"])))
    return out


_LEVEL = {}


def probe_b_world(task):
    seed, rows, regime_len, drift, rho = task
    ds = slow_world(seed, rows, regime_len, drift, rho)
    res = {}
    for label, specs in (("grid", B.grid_specs()), ("level", _LEVEL.setdefault("s", level_specs()))):
        cache = {}
        series = [G.compute(n, ds, cache=cache) for n in specs]
        live = [i for i, s in enumerate(series) if s["valid"].sum() >= 100 and s["p"][s["valid"]].std() > 0]
        sp, se = [specs[i] for i in live], [series[i] for i in live]
        bars, gap = G.family_matrix(sp, se)
        nb = E.batches(len(bars), gap)
        sf = E.sign_flip_max_t(E.batch_matrix(bars, nb, gap), 999, seed)
        single = "f3 z90>0 h28" if label == "grid" else "f3 raw>0 h28"
        # A very slow feature can stay on one side of its threshold for the whole sample.
        k = next((i for i, n in enumerate(sp) if n["title"] == single), None)
        p1 = None if k is None else float(2 * stats.t.sf(abs(sf["t"][k]), nb - 1))
        res[label] = (float(sf["p_global"]), p1)
    return res


def probe_b(sims, workers):
    report = {}
    cells = [(2500, 100, 0.003, 0.9), (2500, 400, 0.003, 0.98), (2500, 400, 0.003, 0.995),
             (2500, 700, 0.003, 0.995), (2500, 700, 0.003, 0.999), (2500, 700, 0.0, 0.999),
             (4000, 700, 0.003, 0.995)]
    for rows, regime_len, drift, rho in cells:
        tasks = [(s, rows, regime_len, drift, rho) for s in range(60000, 60000 + sims)]
        with ProcessPoolExecutor(workers) as pool:
            res = list(pool.map(probe_b_world, tasks, chunksize=8))
        cell = {}
        for label in ("grid", "level"):
            pg = np.array([r[label][0] for r in res])
            p1 = np.array([r[label][1] for r in res if r[label][1] is not None])
            cell[label] = {"family_any_at_0.05": _rate((pg <= 0.05).sum(), sims),
                           "family_any_at_0.10": _rate((pg <= 0.10).sum(), sims),
                           "single_test_at_0.05": _rate((p1 <= 0.05).sum(), len(p1))}
        report[f"rows{rows}_regime{regime_len}_drift{drift}_rho{rho}"] = cell
    return report


# -- C. Can a "fixed" family be declared after its members' outcomes are known? --------------------
def probe_c_world(seed):
    ds, _ = worlds.make_world("null_garch", seed, 3200, 0.0)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        materialize(ds, zone_manifest(ds.id, 2500, 3200), "explore", tmp / "explore")
        with Ledger(tmp / "ledger.jsonl", fsync=False) as ledger:
            eng = Engine(ledger, Broker(tmp / "explore", "explore"))
            specs = search.grid("A", ds.id)
            eng.open_family("A", "wide look", "q", {"kind": "human", "id": "probe"}, "adaptive")
            done = [(s, eng.run(s)) for s in specs]
            scored = [(abs(r["result"]["result"]["t"]), s) for s, r in done
                      if r["status"] == "completed" and "t" in r["result"]["result"]]
            scored.sort(key=lambda x: -x[0])
            out = {}
            for k in (1, 3, 5):
                fam = f"B{k}"
                picked = []
                for _, s in scored[:k]:
                    s = copy.deepcopy(s)
                    s["family"] = fam
                    picked.append(s)
                eng.open_family(fam, "declared after the fact", "q", search.generator_descriptor(
                    ("f0",), (7,)), "fixed", picked)
                status = [eng.run(s)["status"] for s in picked]
                eng.evaluate_family(fam)
                dec = eng.decide(fam)
                out[k] = (int(bool(dec["promoted"])), status.count("duplicate"))
            eng.open_family("FULL", "honest", "q", search.generator_descriptor(("f0",), (7,)), "fixed",
                            [dict(copy.deepcopy(s), family="FULL") for s in specs])
            for s in specs:
                eng.run(dict(copy.deepcopy(s), family="FULL"))
            eng.evaluate_family("FULL")
            out["full"] = (int(bool(eng.decide("FULL")["promoted"])), 0)
    return out


def probe_c(sims, workers):
    with ProcessPoolExecutor(workers) as pool:
        res = list(pool.map(probe_c_world, range(70000, 70000 + sims), chunksize=4))
    rep = {f"post_hoc_fixed_family_of_top_{k}": {
        "promoted_E2_on_a_null_world": _rate(sum(r[k][0] for r in res), sims),
        "members_answered_as_duplicates": int(np.mean([r[k][1] for r in res]))} for k in (1, 3, 5)}
    rep["honest_full_fixed_family_of_102"] = {
        "promoted_E2_on_a_null_world": _rate(sum(r["full"][0] for r in res), sims)}
    return rep


# -- D. A gap in the price column and the additive inference path ---------------------------------
def probe_d():
    ds, _ = worlds.make_world("linear", 1000, 3200, 0.15)
    n = next(s for s in B.grid_specs() if s["title"] == "f2 z90>0 h28")
    base = G.trial_statistics(n, ds, G.compute(n, ds), __import__("lab.policy", fromlist=["load"]).load())
    cols = {k: v.copy() for k, v in ds.columns.items()}
    cols["close"][1500] = np.nan                       # one missing daily close out of 3 200
    gap = Dataset(ds.id, ds.t, cols, ds.meta)
    s = G.compute(n, gap)
    d, _, _ = G.differential(n, s)
    hit = G.trial_statistics(n, gap, s, __import__("lab.policy", fromlist=["load"]).load())
    return {"complete_price": {k: base.get(k) for k in ("rows", "t", "p_two", "verdict")},
            "one_missing_close": {"rows": hit.get("rows"), "t": hit.get("t"),
                                  "p_two": None if hit.get("p_two") is None or np.isnan(hit["p_two"]) else hit["p_two"],
                                  "verdict": hit.get("verdict"),
                                  "nan_terms_in_inference_series": int(np.isnan(d).sum()),
                                  "terms": int(len(d))}}


# -- E. Power for effects of plausible size --------------------------------------------------------
def probe_e_world(task):
    seed, beta, rows = task
    ds, truth = worlds.make_world("linear", seed, rows + 700, beta)
    ex = _head(ds, rows)
    specs = B.grid_specs()
    cache = {}
    series = [G.compute(n, ex, cache=cache) for n in specs]
    live = [i for i, s in enumerate(series) if s["valid"].sum() >= 100 and s["p"][s["valid"]].std() > 0]
    sp, se = [specs[i] for i in live], [series[i] for i in live]
    bars, gap = G.family_matrix(sp, se)
    nb = E.batches(len(bars), gap)
    sf = E.sign_flip_max_t(E.batch_matrix(bars, nb, gap), 999, seed)
    labels = np.array([B.label(n, truth) for n in sp])
    k = next(i for i, n in enumerate(sp) if n["title"] == "f2 z90>0 h28")
    p_one = float(stats.t.sf(sf["t"][k], nb - 1))
    return (int(p_one <= 0.05), int(((sf["p_adj"] <= 0.10) & (labels == "true")).any()))


def probe_e(sims, workers):
    report = {}
    for rows in (2500, 4000):
        for beta in (0.02, 0.03, 0.06):
            tasks = [(s, beta, rows) for s in range(80000, 80000 + sims)]
            with ProcessPoolExecutor(workers) as pool:
                res = np.array(list(pool.map(probe_e_world, tasks, chunksize=8)))
            report[f"rows{rows}_beta{beta}"] = {
                "ideal_timing_sharpe_per_year": round(beta * np.sqrt(365), 2),
                "one_prespecified_one_sided_test_power": _rate(res[:, 0].sum(), sims),
                "family_of_102_promotes_a_true_rule_at_0.10": _rate(res[:, 1].sum(), sims)}
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("probes", nargs="*", default=list("ABCDE"))
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--out")
    a = ap.parse_args()
    n = lambda x: max(20, int(x * a.scale))
    out = {"probes": "btc-lab/plan01-probes/1"}
    for p in a.probes:
        t0 = time.time()
        if p == "A":
            out["A_price_derived_rules_on_null_worlds"] = probe_a(n(2000), a.workers)
        elif p == "B":
            out["B_slow_regimes_and_level_rules"] = probe_b(n(600), a.workers)
        elif p == "C":
            out["C_post_hoc_fixed_family"] = probe_c(n(200), a.workers)
        elif p == "D":
            out["D_missing_price_bar"] = probe_d()
        elif p == "E":
            out["E_power_at_plausible_effect_sizes"] = probe_e(n(400), a.workers)
        print(p, "done in", round(time.time() - t0, 1), "s", file=sys.stderr)
    text = json.dumps(out, indent=1, sort_keys=True)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8", newline="\n")
    else:
        print(text)


if __name__ == "__main__":
    main()
