"""VAL-01 cells: what is simulated, on which seeds, and what counts as an event.

A cell is one world configuration and sample size with the rules and families judged on it.
Stage "tuning" cells run on tuning seeds and decide nothing; they are how the attack
parameters were chosen. Stage "report" cells run on disjoint reporting seeds, and only their
numbers appear in docs/lab/reviews/VAL-01.md.
"""
import numpy as np
from scipy import stats

import harness as H
import indep as I
import worlds as W

G, E, Lab = H.G, H.E, H.Lab
REG = {}
CUSTOM = {}
LEVEL_VARIANTS = {"z90", "z30", "tail", "lag10", "regime"}


def cell(cid, stage, cls, world, rows, sims, params=None, single=None, family=None, custom=None,
         indep=None, note="", **extra):
    if cid in REG:
        raise ValueError(f"duplicate cell {cid}")
    REG[cid] = {"id": cid, "stage": stage, "class": cls, "world": world, "rows": int(rows),
                "sims": int(sims), "params": params or {}, "single": single or {},
                "family": family or {}, "custom": custom, "indep": indep, "note": note, **extra}


def rules(names, horizons=(28,), **kw):
    return {f"{n}_h{h}": H.rule(n, h, **kw) for h in horizons for n in names}


def custom(fn):
    CUSTOM[fn.__name__] = fn
    return fn


# -- custom measurements --------------------------------------------------------------------------
@custom
def reserve(c, ds, truth, seed):
    """False 'replicated' verdicts of the reserve check for a rule whose discovery direction is
    given. The reserve is every row after c['explore_end'], as in Engine.reserve_check."""
    out = {}
    for key, n, direction in c["reserve"]:
        outcome, _ = Lab.reserve(n, ds, c["explore_end"], direction)
        out[f"e:{key}:replicated"] = outcome == "replicated"
        out[f"e:{key}:contradicted"] = outcome == "contradicted"
    return out


def _blocked(st):
    return bool({"suspect_leak", "few_episodes", "pit_unverified"} & set(st["flags"]))


@custom
def posthoc(c, ds, truth, seed):
    """Probe C without the ledger: a 'fixed' family declared from the best members of a wide
    look, judged exactly as Engine.evaluate_family and Engine.decide judge it."""
    specs, cache = H.grid102(), {}
    series = [G.compute(n, ds, cache=cache) for n in specs]
    st = [G.trial_statistics(n, ds, s, H.POLICY) for n, s in zip(specs, series)]
    live = [i for i, x in enumerate(st) if x["verdict"] != "insufficient_data"]
    alpha = H.POLICY["exploration"]["promotion_alpha"]

    def promoted(idx):
        fam = Lab.family([specs[i] for i in idx], ds, 0, pre=[series[i] for i in idx])
        return any(p <= alpha and not _blocked(st[i]) for p, i in zip(fam["p_adj"], idx))

    order = sorted(live, key=lambda i: -abs(st[i]["t"]))
    out = {f"e:posthoc_top{k}_promoted": promoted(order[:k]) for k in (1, 3, 5)}
    out["e:honest_full_family_promoted"] = promoted(live)
    return out


@custom
def power(c, ds, truth, seed):
    """Probe E: one prespecified one-sided test, and whether the search of 102 promotes a rule
    that really uses the planted feature."""
    specs = H.grid102()
    fam = Lab.family(specs, ds, 0)
    live = [specs[i] for i in fam["live"]]
    true = np.array([n["extensions"]["sources"] == truth["sources"]
                     and n["extensions"]["variant"] in LEVEL_VARIANTS for n in live])
    k = next(i for i, n in enumerate(live) if n["title"] == "f2 z90>0 h28")
    cols, lags = H.columns_of(ds)
    mine = I.single_test(live[k], cols, lags, ds.t)
    return {"e:lab_one_prespecified_one_sided_test":
            bool(stats.t.sf(fam["t"][k], fam["q"] - 1) <= 0.05),
            "e:independent_one_prespecified_one_sided_test":
            bool(stats.t.sf(mine["t"], mine["q"] - 1) <= 0.05),
            "e:search_of_102_promotes_a_true_rule": bool(((fam["p_adj"] <= 0.10) & true).any()),
            "e:search_of_102_promotes_a_false_rule": bool(((fam["p_adj"] <= 0.10) & ~true).any())}


def select_then_trade(features, y, maturity, params):
    """Pick the feature most correlated with the label over the whole sample, then trade it.

    Selection on the full sample followed by a causal rule is the commonest backtest mistake.
    The signal values are a causal function of the chosen feature, so removing later rows
    changes nothing unless the choice itself changes."""
    ok = np.isfinite(y)
    best, score = None, 0.0
    for name in sorted(features)[:int(params.get("k", 6))]:
        x = features[name]
        use = ok & np.isfinite(x)
        c = float(np.corrcoef(x[use], y[use])[0, 1]) if use.sum() > 2 else 0.0
        if best is None or abs(c) > abs(score):
            best, score = name, c
    return np.sign(score) * features[best]


PLUGIN_SHA = G.register_plugin("val01_select_then_trade", select_then_trade)


def plugin_spec(k, horizon=28):
    feats = [{"name": f"x{i}", "source": f"f{i}", "transforms": []} for i in range(6)]
    return H.spec(f"select-then-trade k{k} h{horizon}", feats,
                  {"kind": "plugin", "plugin": "val01_select_then_trade", "sha256": PLUGIN_SHA,
                   "features": [f"x{i}" for i in range(6)], "params": {"k": k}},
                  H.GT(0.0), horizon)


@custom
def plugin(c, ds, truth, seed):
    """What Engine.run does with a fitted signal: the truncation test, then the trial."""
    out = {}
    for key, n in c["plugins"].items():
        leak = G.causality_violation(n, ds)
        res = None if leak else Lab.single(n, ds)
        out[f"e:{key}:passes_truncation_test"] = leak is None
        out[f"e:{key}:passes_and_unadjusted_signal"] = bool(res and res[2] == "unadjusted_signal")
        out[f"e:{key}:passes_and_favourable_5"] = bool(
            res and res[0] > stats.t.ppf(0.95, res[1] - 1))
    return out


def wf_spec(sources, horizon, position=None, min_train=250, refit=20, sign="any"):
    feats = [{"name": f"x{i}", "source": s, "transforms": []} for i, s in enumerate(sources)]
    return H.spec(f"linear_wf {'+'.join(sources)} h{horizon}", feats,
                  {"kind": "linear_wf", "features": [f["name"] for f in feats],
                   "min_train": min_train, "refit_every": refit},
                  position, horizon, sign=sign, sources=list(sources), variant="linear_wf")


def controls_spec(source, control, horizon, position=None, transforms=(), control_transforms=(),
                  min_train=250, refit=20):
    feats = [{"name": "x", "source": source, "transforms": list(transforms)},
             {"name": "c", "source": control, "transforms": list(control_transforms)}]
    return H.spec(f"{source} over controls {control} h{horizon}", feats, H.ONE, position, horizon,
                  baseline={"kind": "controls", "features": ["c"], "min_train": min_train,
                            "refit_every": refit}, sources=[source, control], variant="controls")


VOL_STATE = [{"op": "logret", "k": 1}, {"op": "rstd", "w": 30}, {"op": "rank", "w": 365}]


def vol_rule(horizon, kind):
    """On when trailing 30-bar volatility is in the upper half of its last 365 values."""
    return H.spec(f"high trailing volatility h{horizon} {kind}", H._x("close", VOL_STATE), H.ONE,
                  H.GT(0.5), horizon, kind=kind, variant="vol_state", sources=["close"])


# -- tuning cells: tuning seeds only ----------------------------------------------------------------
def tuning(sims=300):
    T, fam = "tuning", lambda **k: k            # noqa: E731
    price = ["dip_rank365", "dip_ret30", "trend_z200", "mom_ret90"]
    exo = ["f3_z90", "f3_raw", "f0_raw", "f3_score", "f3_rare"]
    fb = (0.9, -0.9, 0.9, 0.9, -0.9, 0.0)
    # T0 the lab's own setting, for reference
    cell("t.base.grid", T, "baseline", "mds", 2500, sims, family=fam(grid102=H.grid102()),
         single=rules(exo, (28,)))
    # T1 price-derived and return-responsive features
    for rows in (700, 2500):
        for rho in (0.98, 0.995, 0.999):
            cell(f"t.feedback.rho{rho}.rows{rows}", T, "price_derived", "mds", rows, sims,
                 params={"feedback": fb, "rho": rho},
                 single=rules(["f0_raw", "f1_raw", "f1_low"], (28, 90), max_missing=0.95))
    cell("t.reserve.price", T, "price_derived", "mds", 3200, sims, custom="reserve",
         explore_end=2500,
         reserve=[(f"{n}_h{h}", H.rule(n, h), d) for h in (28, 90)
                  for n, d in (("dip_rank365", 1.0), ("dip_ret30", 1.0), ("trend_z200", -1.0),
                               ("mom_ret90", -1.0), ("f3_z90", 1.0))])
    for rows in (1200, 2500):
        cell(f"t.sides.price.rows{rows}", T, "mixed_sides", "mds", rows, sims,
             family=fam(two_sided=H.price_family("any", "any"),
                        dips_plus=H.price_family("+", "any"),
                        dips_plus_trends_minus=H.price_family("+", "-")))
    cell("t.sides.exo", T, "mixed_sides", "mds", 2500, sims,
         family=fam(raw_plus=H.raw_family("forward_log_return", 1, (28, 90), "+"),
                    raw_any=H.raw_family("forward_log_return", 1, (28, 90), "any")))
    # T2 persistent expected returns with persistent or trending features
    for amp in (0.001, 0.002):
        for trend in (0.0, 3.0):
            cell(f"t.shift.break{amp}.trend{trend}", T, "trends", "drift_shift", 2500, sims,
                 params={"drift_break": amp, "trend": trend, "rho": 0.9},
                 single=rules(["f0_raw", "f3_raw"], (28, 90)),
                 family=fam(level48=H.level_family()))
    cell("t.shift.trendmean.trend3", T, "trends", "drift_shift", 2500, sims,
         params={"drift_break": 0.0, "drift_trend": 0.002, "trend": 3.0, "rho": 0.9},
         single=rules(["f0_raw", "f3_raw"], (28, 90)))
    cell("t.regime.cycle", T, "trends", "drift_regime", 2500, sims,
         params={"rho": 0.9, "cycle": 2.0}, single=rules(["f0_raw", "f3_raw"], (28, 90)))
    cell("t.regime.randomwalk", T, "trends", "drift_regime", 2500, sims, params={"rho": 1.0},
         single=rules(["f0_raw", "f3_raw"], (28, 90)))
    cell("t.mds.trend3", T, "trends", "mds", 2500, sims, params={"trend": 3.0},
         single=rules(["f0_raw", "f3_raw"], (28, 90)), family=fam(level48=H.level_family()))
    cell("t.mds.cycle2", T, "trends", "mds", 2500, sims, params={"cycle": 2.0},
         single=rules(["f0_raw", "f3_raw"], (28, 90)))
    # T3 skew and jumps, T4 heavy tails, T5 long memory in volatility
    for tag, p in (("jump6", {"innov": "jump", "vol": "const"}),
                   ("jump10rare", {"innov": "jump", "vol": "const", "jump_prob": 0.003,
                                   "jump_size": 10.0}),
                   ("jump6garch", {"innov": "jump"}),
                   ("t3", {"df": 3.0, "vol": "const"}), ("t2.5", {"df": 2.5, "vol": "const"}),
                   ("t1.5", {"df": 1.5, "vol": "const"}),
                   ("lm0.45", {"vol": "lm", "vol_link": True}),
                   ("lm0.8", {"vol": "lm", "lm_sd": 0.8, "vol_link": True}),
                   ("gjr", {"gjr": 0.1, "garch_a": 0.03}),
                   ("volregime", {"vol": "regime", "vol_link": True})):
        cell(f"t.dist.{tag}", T, "distribution", "mds", 2500, sims, params=p,
             single={**rules(exo + ["f5_raw", "f0_rare"], (7, 28)),
                     **rules(["dip_rank365", "mom_ret90"], (28,))},
             family=fam(grid102=H.grid102()) if tag in ("jump6", "t2.5", "lm0.8") else None)
    # T6 calendar, T7 decision steps
    for step in (1, 7):
        cell(f"t.calendar.step{step}", T, "calendar", "calendar", 2500, sims,
             single={**rules(["f3_z90", "f3_raw", "f0_raw"], (7, 28), step=step),
                     **rules(["f3_z90"], (3,), step=step)})
    for step in (5, 28):
        cell(f"t.step{step}", T, "steps", "mds", 2500, sims,
             single=rules(["f3_z90", "f3_raw", "f0_raw"], (7, 28, 90), step=step),
             family=fam(raw=H.raw_family("forward_log_return", step, (28, 90))))
    # T9 block missingness in features
    for miss, block in ((0.3, 20), (0.6, 100)):
        cell(f"t.missing{miss}.block{block}", T, "missing", "mds", 2500, sims,
             params={"missing": miss, "missing_block": block},
             single=rules(["f3_z90", "f3_raw", "f0_raw"], (28,), max_missing=0.95),
             family=fam(grid102=H.grid102()) if miss == 0.3 else None)
    # T11 volatility breaks
    for tag, p in (("break1.8", {"vol": "break"}), ("break4", {"vol": "break", "vol_break": 4.0}),
                   ("break4trend", {"vol": "break", "vol_break": 4.0, "trend": 3.0})):
        cell(f"t.vol.{tag}", T, "vol_breaks", "mds", 2500, sims, params=p,
             single=rules(["f0_raw", "f3_raw", "f3_z90"], (28, 90)),
             family=fam(level48=H.level_family()) if tag == "break4trend" else None)
    # T13 short samples
    for rows in (200, 300, 500):
        cell(f"t.short.rows{rows}", T, "short", "mds", rows, sims,
             single=rules(["f3_raw", "f0_raw", "f1_raw"], (7, 28), max_missing=0.95),
             family=fam(raw=H.raw_family("forward_log_return", 1, (7, 28))))
    # T14 forward_min_return
    mr = "forward_min_return"
    for tag, world, p in (("gauss", "mds", {"innov": "gauss", "vol": "const"}),
                          ("garch", "mds", {}),
                          ("garch.rho0.995", "mds", {"rho": 0.995}),
                          ("volregime.rho0.995", "vol_state", {}),
                          ("volregime.rho0.9", "vol_state", {"rho": 0.9}),
                          ("lm.rho0.995", "mds", {"vol": "lm", "lm_sd": 0.8, "rho": 0.995}),
                          ("break4.trend3", "mds", {"vol": "break", "vol_break": 4.0,
                                                    "trend": 3.0})):
        cell(f"t.minret.{tag}", T, "forward_min_return", world, 2500, sims, params=p,
             single={**rules(["f0_raw", "f3_raw"], (28, 90), kind=mr),
                     **rules(["f0_raw", "f3_raw"], (28,))},
             family=fam(raw_min=H.raw_family(mr, 1, (28, 90))))
    for step, hz in ((7, (28,)), (5, (90,)), (7, (28, 90))):
        cell(f"t.minret.step{step}.h{'-'.join(map(str, hz))}", T, "forward_min_return", "mds",
             2500, sims, params={"innov": "gauss", "vol": "const"},
             single=rules(["f0_raw", "f3_raw"], hz, kind=mr, step=step),
             family=fam(raw_min=H.raw_family(mr, step, hz)))
    cell("t.minret.volrule", T, "forward_min_return", "mds", 2500, sims,
         single={"vol_h28_min": vol_rule(28, mr), "vol_h28_ret": vol_rule(28, "forward_log_return")})
    # T15 linear_wf, T16 controls, T17 plugins
    for tag, world, p in (("mds", "mds", {}), ("nodrift", "mds", {"drift": 0.0}),
                          ("regime", "drift_regime", {"rho": 0.9})):
        cell(f"t.wf.{tag}", T, "linear_wf", world, 2500, sims, params=p,
             single={"wf1_h28": wf_spec(["f0"], 28), "wf3_h28": wf_spec(["f0", "f1", "f2"], 28),
                     "wf1_h7": wf_spec(["f0"], 7),
                     "wf1_h28_score": wf_spec(["f0"], 28, {"kind": "score"}),
                     "wf3_h28_score": wf_spec(["f0", "f1", "f2"], 28, {"kind": "score"})})
    for common in (0.0, 0.5, 0.9):
        cell(f"t.controls.common{common}", T, "controls", "mds", 2500, sims,
             params={"common": common, "rho": 0.9},
             single={"x_over_c_h28": controls_spec("f0", "f1", 28),
                     "x_over_c_h7": controls_spec("f0", "f1", 7),
                     "x_over_c_h28_score": controls_spec("f0", "f1", 28, {"kind": "score"})})
    cell("t.controls.same", T, "controls", "mds", 2500, sims,
         single={"z90_over_raw_h28": controls_spec("f3", "f3", 28, transforms=H.Z(90)),
                 "raw_over_lag5_h28": controls_spec("f3", "f3", 28,
                                                    control_transforms=[{"op": "lag", "k": 5}])})
    cell("t.plugin", T, "plugins", "mds", 2500, sims, custom="plugin",
         plugins={"select_1_of_1": plugin_spec(1), "select_1_of_6": plugin_spec(6)})


# -- running one world ------------------------------------------------------------------------------
def run_world(task):
    cid, seed, index = task
    c = REG[cid]
    ds, truth = W.make(c["world"], seed, c["rows"], **c["params"])
    out, cache, worst = {}, {}, 0.0
    check = c["indep"] == "all" or index < 20
    cols, lags = H.columns_of(ds)
    for key, n in c["single"].items():
        try:
            r = Lab.single(n, ds, cache)
        except Exception as e:                      # a crash is a result, not a missing value
            out["s:" + key] = ("error", type(e).__name__)
            continue
        out["s:" + key] = r
        simple = n["signal"]["kind"] in ("feature", "product") \
            and n["baseline"]["kind"] == "exposure_matched"
        if check and simple and r is not None:
            mine = I.single_test(n, cols, lags, ds.t)
            if mine is None or mine["q"] != r[1]:
                worst = float("inf")
            else:
                worst = max(worst, abs(mine["t"] - r[0]))
                if c["indep"] == "all":
                    out["i:" + key] = (mine["t"], mine["q"],
                                       "unadjusted_signal" if mine["p_two"] <= 0.05 else "")
    for key, specs in c["family"].items():
        try:
            fam = Lab.family(specs, ds, 0)
        except Exception as e:
            out["f:" + key] = ("error", type(e).__name__)
            continue
        out["f:" + key] = None if fam is None else fam["p_global"]
        if fam is not None and index < c.get("family_checks", 2) and fam["gap"] == 0:
            live = [specs[i] for i in fam["live"]]
            M, _ = I.family_matrix(live, cols, lags, ds.t)
            sides = [{"+": 1, "-": -1, "any": 0}[n["hypothesis"]["expected_sign"]] for n in live]
            from agree import lab_signs
            mine = I.flip_max_t(I.batch_means(M, fam["q"], 0), lab_signs(fam["q"], H.FLIPS, 0),
                                sides)
            worst = max(worst, float(np.max(np.abs(mine["p_adj"] - fam["p_adj"]))))
    if c["custom"]:
        out.update(CUSTOM[c["custom"]](c, ds, truth, seed))
    out["x"] = worst
    return out


def summarise(c, results):
    out = {"class": c["class"], "stage": c["stage"], "world": c["world"], "rows": c["rows"],
           "params": c["params"], "sims": len(results), "note": c["note"],
           "seeds": [c["seed0"], c["seed0"] + len(results) - 1]}
    keys = sorted({k for r in results for k in r})
    for k in keys:
        vals = [r.get(k) for r in results]
        if k == "x":
            out["max_abs_diff_lab_vs_independent"] = float(max(vals))
        elif k[:2] in ("s:", "i:"):
            errors = [v for v in vals if v is not None and v[0] == "error"]
            ok = [v for v in vals if v is None or v[0] != "error"]
            s = H.single_summary(ok)
            if errors:
                s["errors"] = {"count": len(errors), "type": errors[0][1]}
            out.setdefault("independent" if k[0] == "i" else "single", {})[k[2:]] = s
        elif k[:2] == "f:":
            errors = [v for v in vals if isinstance(v, tuple)]
            s = H.family_summary([v for v in vals if not isinstance(v, tuple)])
            if errors:
                s["errors"] = {"count": len(errors), "type": errors[0][1]}
            out.setdefault("family", {})[k[2:]] = s
        elif k[:2] == "e:":
            got = [v for v in vals if v is not None]
            out.setdefault("events", {})[k[2:]] = H.rate(sum(got), len(got),
                                                         c.get("nominal", {}).get(k[2:]))
    return out
