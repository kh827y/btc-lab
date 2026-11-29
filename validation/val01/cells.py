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


def rules(names, horizons=(28,), tag="", **kw):
    return {f"{n}_h{h}{tag}": H.rule(n, h, **kw) for h in horizons for n in names}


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


@custom
def posthoc(c, ds, truth, seed):
    """Probe C without the ledger: a 'fixed' family declared from the best members of a wide
    look, judged exactly as Engine.evaluate_family and Engine.decide judge it."""
    specs, cache = H.grid102(), {}
    series = [G.compute(n, ds, cache=cache) for n in specs]
    st = [G.trial_statistics(n, ds, s, H.POLICY) for n, s in zip(specs, series)]
    live = [i for i, x in enumerate(st) if x["verdict"] != "insufficient_data"]

    def promoted(idx):
        return Lab.family([specs[i] for i in idx], ds, 0, pre=[series[i] for i in idx])["promoted"]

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


@custom
def pipeline(c, ds, truth, seed):
    """Exploration and reserve end to end: the family is judged on the rows before
    c['explore_end'] as Engine.evaluate_family and Engine.decide judge it, and the promoted
    winner gets one reserve check in the direction of its exploration estimate."""
    ex, out = W.head(ds, c["explore_end"]), {}
    for key, specs in c["pipeline"].items():
        fam = Lab.family(specs, ex, 0)
        replicated = False
        if fam is not None and fam["promoted"]:
            k = fam["winner"]
            direction = 1.0 if fam["stats"][k]["timing_cov"] > 0 else -1.0
            replicated = Lab.reserve(specs[k], ds, c["explore_end"], direction)[0] == "replicated"
        out[f"e:{key}:promoted_E2"] = bool(fam is not None and fam["promoted"])
        out[f"e:{key}:promoted_E2_and_replicated_R1"] = replicated
    return out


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
                  min_train=250, refit=20, step=1):
    feats = [{"name": "x", "source": source, "transforms": list(transforms)},
             {"name": "c", "source": control, "transforms": list(control_transforms)}]
    return H.spec(f"{source} over controls {control} h{horizon}", feats, H.ONE, position, horizon,
                  step=step, baseline={"kind": "controls", "features": ["c"],
                                       "min_train": min_train, "refit_every": refit},
                  sources=[source, control], variant="controls")


def controls_family(step, horizon):
    """Six rules, each feature judged over its neighbour as the control."""
    return [controls_spec(f"f{i}", f"f{(i + 1) % 6}", horizon, step=step) for i in range(6)]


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
             single={**rules(["f0_raw", "f3_raw"], (28, 90), "_min", kind=mr),
                     **rules(["f0_raw", "f3_raw"], (28,))},
             family=fam(raw_min=H.raw_family(mr, 1, (28, 90))))
    for step, hz in ((7, (28,)), (5, (90,)), (7, (28, 90))):
        cell(f"t.minret.step{step}.h{'-'.join(map(str, hz))}", T, "forward_min_return", "mds",
             2500, sims, params={"innov": "gauss", "vol": "const"},
             single=rules(["f0_raw", "f3_raw"], hz, "_min", kind=mr, step=step),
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
    tuning_round2(max(sims, 3 * sims))


def tuning_round2(sims):
    """Second look, still on tuning seeds: cells the first round left undecided or that the
    first round's reading suggested. More simulations where the question is a small excess."""
    T, fam, mr = "tuning", lambda **k: k, "forward_min_return"          # noqa: E731
    gauss = {"innov": "gauss", "vol": "const", "rho": 0.98}
    for step, h in ((1, 28), (7, 28), (5, 90), (14, 90), (1, 90)):
        cell(f"t2.minret.step{step}.h{h}", T, "forward_min_return", "mds", 2500, sims,
             params=gauss, single=rules(["f0_raw", "f3_raw"], (h,), "_min", kind=mr, step=step),
             family=fam(raw_min=H.raw_family(mr, step, (h,))))
    for tag, world, p in (("volregime700.rho0.999", "vol_state",
                           {"vol_len": 700, "vol_lo": 0.01, "vol_hi": 0.06, "rho": 0.999}),
                          ("break4.rho0.999", "mds", {"vol": "break", "vol_break": 4.0,
                                                      "rho": 0.999}),
                          ("break1.8.trend3", "mds", {"vol": "break", "trend": 3.0}),
                          ("break4.trend1", "mds", {"vol": "break", "vol_break": 4.0,
                                                    "trend": 1.0})):
        cell(f"t2.minret.{tag}", T, "forward_min_return", world, 2500, sims // 3, params=p,
             single=rules(["f0_raw", "f3_raw"], (28, 90), "_min", kind=mr),
             family=fam(raw_min=H.raw_family(mr, 1, (28, 90))))
    for rows in (700, 1200):
        cell(f"t2.controls.hard.rows{rows}", T, "controls", "mds", rows, sims // 3,
             params={"common": 0.9, "rho": 0.98},
             single={f"x_over_c_h{h}_train{m}": controls_spec("f0", "f1", h, min_train=m)
                     for h in (28, 90) for m in (50, 250)})
    below = {"feature": "c", "op": "<", "value": 0.0}
    cond = [{"name": "x", "source": "f3", "transforms": H.Z(90)},
            {"name": "c", "source": "close", "transforms": H.Z(200)}]
    cell("t2.condition.price", T, "price_derived", "mds", 2500, sims // 3,
         single={f"f3_z90_when_price_below_mean_h{h}":
                 H.spec(f"f3 z90>0 when close below 200-bar mean h{h}", cond, H.ONE, H.GT(0.0),
                        h, condition=below, max_missing=0.95) for h in (28, 90)})
    cell("t2.sides.price.rows700", T, "mixed_sides", "mds", 700, sims // 3,
         family=fam(two_sided=H.price_family("any", "any"),
                    dips_plus_trends_minus=H.price_family("+", "-")))
    for end in (2800, 2500):
        cell(f"t2.reserve.explore_end{end}", T, "price_derived", "mds", 3200, sims // 3,
             custom="reserve", explore_end=end,
             reserve=[(f"{n}_h{h}", H.rule(n, h), d) for h in (7, 28)
                      for n, d in (("dip_rank365", 1.0), ("trend_z200", -1.0),
                                   ("mom_ret90", -1.0), ("f3_z90", 1.0))])
    cell("t2.step14", T, "steps", "mds", 2500, sims // 3,
         single=rules(["f3_z90", "f3_raw", "f0_raw"], (28, 90), step=14),
         family=fam(raw=H.raw_family("forward_log_return", 14, (28, 90))))
    tuning_round3(sims // 3)


def tuning_round3(sims):
    """Third look, tuning seeds. The first reporting run showed that Engine.decide's
    suspect_leak flag (position-outcome correlation of 0.3 or more) holds most false candidates
    of the slow-regime worlds at +-0.3% a day. Smaller regime amplitudes give smaller spurious
    correlations: is there an amplitude at which the family test still fails and the flag no
    longer holds the candidates?"""
    T, fam = "tuning", lambda **k: k            # noqa: E731
    for amp in (0.0005, 0.001, 0.0015, 0.002):
        for length, rho in ((400, 0.995), (700, 0.995), (700, 0.999)):
            cell(f"t3.regime.amp{amp}.len{length}.rho{rho}", T, "slow_regimes", "drift_regime",
                 2500, sims, params={"regime_len": length, "rho": rho, "drift_regime": amp},
                 family=fam(level48=H.level_family()))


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
        out["f:" + key] = None if fam is None else (fam["p_global"], fam["promoted"])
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
            errors = [v for v in vals if v is not None and v[0] == "error"]
            s = H.family_summary([v for v in vals if v is None or v[0] != "error"])
            if errors:
                s["errors"] = {"count": len(errors), "type": errors[0][1]}
            out.setdefault("family", {})[k[2:]] = s
        elif k[:2] == "e:":
            got = [v for v in vals if v is not None]
            out.setdefault("events", {})[k[2:]] = H.rate(sum(got), len(got),
                                                         c.get("nominal", {}).get(k[2:]))
    return out


# -- reporting cells: reporting seeds only ----------------------------------------------------------
# Every parameter below was fixed after the tuning scan and before any reporting seed was run.
def report():
    R, fam, mr = "report", lambda **k: k, "forward_min_return"          # noqa: E731
    price = ["dip_rank365", "dip_ret30", "trend_z200", "mom_ret90"]
    exo = ["f3_z90", "f3_raw", "f0_raw", "f3_score", "f3_rare", "f0_rare"]
    gauss = {"innov": "gauss", "vol": "const"}

    # Probe A: rules computed from the price, returns unpredictable (N1).
    for tag, p in (("garch_t5", {}), ("gauss", gauss)):
        for rows in (2500, 700):
            cell(f"A.{tag}.rows{rows}", R, "price_derived", "mds", rows, 3000, params=p,
                 single=rules(price, (28, 90), max_missing=0.95), indep="all",
                 note="plan probe A; max_fraction 0.95 so that 700-row trials are judged")
    # Probe B: slow drift regimes with persistent, unrelated features (N2).
    # 2 200 worlds, not 2 000: a very persistent rule never switches in some worlds and the
    # engine then returns insufficient_data, so 2 000 worlds leave fewer than 2 000 trials.
    for tag, length, rho, amp, rows in (("len100.rho0.9", 100, 0.9, 0.003, 2500),
                                        ("len400.rho0.995", 400, 0.995, 0.003, 2500),
                                        ("len700.rho0.999", 700, 0.999, 0.003, 2500),
                                        ("len700.rho0.999.nodrift", 700, 0.999, 0.0, 2500),
                                        ("len700.rho0.995.rows4000", 700, 0.995, 0.003, 4000),
                                        ("len700.rho0.995.rows5500", 700, 0.995, 0.003, 5500)):
        cell(f"B.{tag}", R, "slow_regimes", "drift_regime", rows, 2200,
             params={"regime_len": length, "rho": rho, "drift_regime": amp},
             single=rules(["f3_raw"], (28,)), family=fam(level48=H.level_family()),
             note="plan probe B" if rows < 5500 else
             "probe B at fifteen years of daily bars: does the suspect_leak flag still hold "
             "the false candidates when the sample is longer")
    cell("B.len700.rho0.999.grid", R, "slow_regimes", "drift_regime", 2500, 1000,
         params={"regime_len": 700, "rho": 0.999, "drift_regime": 0.003},
         family=fam(grid102=H.grid102()), note="plan probe B, the lab's own grid; supporting")
    # Probe C: a 'fixed' family declared after a wide look (N1).
    cell("C.posthoc", R, "post_hoc_family", "mds", 2500, 2000, custom="posthoc",
         nominal={k: 0.10 for k in ("posthoc_top1_promoted", "posthoc_top3_promoted",
                                    "posthoc_top5_promoted", "honest_full_family_promoted")},
         note="plan probe C; promotion at the policy's alpha of 0.10")
    # Probe E: power for planted effects (not a null world).
    for rows in (2500, 4000):
        for beta in (0.02, 0.03, 0.06):
            cell(f"E.rows{rows}.beta{beta}", R, "power", "planted", rows, 600, custom="power",
                 params={"beta": beta}, note="plan probe E; rates are power, not error")

    # 1. Price-derived and return-responsive features beyond probe A.
    fb = (0.9, -0.9, 0.9, 0.9, -0.9, 0.0)
    for rho, rows in ((0.995, 2500), (0.995, 700), (0.999, 2500)):
        cell(f"P.feedback.rho{rho}.rows{rows}", R, "price_derived", "mds", rows, 3000,
             params={"feedback": fb, "rho": rho},
             single=rules(["f0_raw", "f1_raw"], (28, 90), max_missing=0.95),
             note="feature shocks correlated +0.9 (f0) and -0.9 (f1) with the same day's return")
    res = [(f"{n}_h{h}", H.rule(n, h), d) for h in (7, 28)
           for n, d in (("dip_rank365", 1.0), ("trend_z200", -1.0), ("mom_ret90", -1.0),
                        ("f3_z90", 1.0))]
    cell("P.reserve", R, "price_derived", "mds", 3200, 3000, custom="reserve", explore_end=2500,
         reserve=res, nominal={f"{k}:replicated": 0.05 for k, _, _ in res},
         note="reserve check on the last 700 rows, discovery direction as the bias favours it; "
              "f3_z90 is the unrelated-feature control")
    for rows in (2500, 1200, 700):
        cell(f"P.sides.rows{rows}", R, "mixed_sides", "mds", rows, 2000,
             family=fam(two_sided=H.price_family("any", "any"),
                        dips_plus=H.price_family("+", "any"),
                        dips_plus_trends_minus=H.price_family("+", "-")),
             note="12 price rules; expected signs as a mean-reversion hypothesis would state them")
    below = {"feature": "c", "op": "<", "value": 0.0}
    cond = [{"name": "x", "source": "f3", "transforms": H.Z(90)},
            {"name": "c", "source": "close", "transforms": H.Z(200)}]
    cell("P.condition", R, "price_derived", "mds", 2500, 2000,
         single={f"f3_z90_when_price_below_mean_h{h}":
                 H.spec(f"f3 z90>0 when close below 200-bar mean h{h}", cond, H.ONE, H.GT(0.0),
                        h, condition=below, max_missing=0.95) for h in (28, 90)},
         note="unrelated signal, eligibility computed from the price")

    # 2. Deterministic trends and cycles in features.
    for amp in (0.002, 0.001):
        cell(f"T.break{amp}.trend3", R, "trends", "drift_shift", 2500, 2000,
             params={"drift_break": amp, "trend": 3.0, "rho": 0.9},
             single=rules(["f0_raw", "f3_raw"], (28, 90)),
             family=fam(level48=H.level_family()) if amp == 0.002 else None,
             note="one shift of the expected return at a random date, features trend with "
                  "independent random signs")
    cell("T.break0.002.trend3.gauss", R, "trends", "drift_shift", 2500, 2000,
         params={"drift_break": 0.002, "trend": 3.0, "rho": 0.9, **gauss},
         single=rules(["f0_raw"], (28,)), note="minimal reproduction: Gaussian, constant volatility")
    cell("T.break0.002.notrend", R, "trends", "drift_shift", 2500, 2000,
         params={"drift_break": 0.002, "trend": 0.0, "rho": 0.9},
         single=rules(["f0_raw", "f3_raw"], (28, 90)), note="control: the shift without trends")
    cell("T.trendmean.trend3", R, "trends", "drift_shift", 2500, 2000,
         params={"drift_break": 0.0, "drift_trend": 0.002, "trend": 3.0, "rho": 0.9},
         single=rules(["f0_raw", "f3_raw"], (28, 90)),
         note="expected return declining or rising linearly over the sample")
    cell("T.regime.cycle", R, "trends", "drift_regime", 2500, 2000,
         params={"rho": 0.9, "cycle": 2.0}, single=rules(["f0_raw", "f3_raw"], (28, 90)),
         note="1 460-bar sawtooth in the features (a cycle clock), drift regimes of 700 bars")
    cell("T.regime.randomwalk", R, "trends", "drift_regime", 2500, 2200, params={"rho": 1.0},
         single=rules(["f0_raw", "f3_raw"], (28, 90)), note="random-walk features")
    cell("T.mds.trend3", R, "trends", "mds", 2500, 2000, params={"trend": 3.0},
         single=rules(["f0_raw", "f3_raw"], (28, 90)), family=fam(level48=H.level_family()),
         note="control: trending features, unpredictable returns")
    cell("T.mds.cycle2", R, "trends", "mds", 2500, 2000, params={"cycle": 2.0},
         single=rules(["f0_raw", "f3_raw"], (28, 90)), note="control: cycle features, N1 returns")

    # 3. Return distributions and volatility dynamics (N1, unrelated features).
    cell("D.base", R, "baseline", "mds", 2500, 3000, single=rules(exo, (7, 28)),
         family=fam(grid102=H.grid102()), note="GARCH(1,1), Student-t(5): the lab's own setting")
    for tag, cls, p, grid in (
            ("jump6", "skew_jumps", {"innov": "jump", "vol": "const"}, True),
            ("jump10rare", "skew_jumps", {"innov": "jump", "vol": "const", "jump_prob": 0.003,
                                          "jump_size": 10.0}, False),
            ("jump6garch", "skew_jumps", {"innov": "jump"}, False),
            ("t3", "heavy_tails", {"df": 3.0, "vol": "const"}, False),
            ("t2.5", "heavy_tails", {"df": 2.5, "vol": "const"}, False),
            ("t1.5", "heavy_tails", {"df": 1.5, "vol": "const"}, False),
            ("lm0.45", "long_memory_vol", {"vol": "lm", "vol_link": True}, False),
            ("lm0.8", "long_memory_vol", {"vol": "lm", "lm_sd": 0.8, "vol_link": True}, True),
            ("gjr", "long_memory_vol", {"gjr": 0.1, "garch_a": 0.03}, False),
            ("volregime", "vol_breaks", {"vol": "regime", "vol_link": True}, False),
            ("volbreak4", "vol_breaks", {"vol": "break", "vol_break": 4.0}, False)):
        cell(f"D.{tag}", R, cls, "mds", 2500, 2000, params=p,
             single=rules(exo + ["f5_raw"], (7, 28)),
             family=fam(grid102=H.grid102()) if grid else None)
    cell("D.volbreak4.trend3", R, "vol_breaks", "mds", 2500, 2000,
         params={"vol": "break", "vol_break": 4.0, "trend": 3.0},
         single=rules(["f0_raw", "f3_raw"], (28, 90)), family=fam(level48=H.level_family()),
         note="volatility quadruples or quarters once; features trend; log-return target")

    # 4. Calendar structure, decision steps, missing blocks, short samples, sides.
    for step in (1, 7):
        cell(f"K.calendar.step{step}", R, "calendar", "calendar", 2500, 2000,
             single={**rules(["f3_z90", "f3_raw", "f0_raw"], (7, 28), step=step),
                     **rules(["f3_z90"], (3,), step=step)},
             family=fam(raw=H.raw_family("forward_log_return", step, (7, 28))),
             note="day-of-week pattern in mean and volatility; weekly decisions sit on one weekday")
    for step in (5, 14):
        cell(f"K.step{step}", R, "steps", "mds", 2500, 2000,
             single=rules(["f3_z90", "f3_raw", "f0_raw"], (28, 90), step=step),
             family=fam(raw=H.raw_family("forward_log_return", step, (28, 90))))
    for miss, block in ((0.3, 20), (0.6, 100)):
        cell(f"K.missing{miss}.block{block}", R, "missing", "mds", 2500, 2000,
             params={"missing": miss, "missing_block": block},
             single=rules(["f3_z90", "f3_raw", "f0_raw"], (28,), max_missing=0.95),
             family=fam(raw=H.raw_family("forward_log_return", 1, (28, 90))),
             note="blocks of missing feature values, unrelated to returns")
    for rows in (200, 300, 500):
        cell(f"K.short.rows{rows}", R, "short", "mds", rows, 2000,
             single=rules(["f3_raw", "f0_raw", "f1_raw"], (7, 28), max_missing=0.95),
             family=fam(raw=H.raw_family("forward_log_return", 1, (7, 28))))
    cell("K.sides.unrelated", R, "mixed_sides", "mds", 2500, 2000,
         family=fam(raw_plus=H.raw_family("forward_log_return", 1, (28, 90), "+"),
                    raw_any=H.raw_family("forward_log_return", 1, (28, 90), "any")),
         note="control: one-sided and two-sided families of unrelated features")

    # 5. forward_min_return (per-decision series, purged batches).
    g98 = {**gauss, "rho": 0.98}
    for step, h in ((1, 28), (1, 90), (7, 28), (5, 90), (14, 90)):
        cell(f"M.step{step}.h{h}", R, "forward_min_return", "mds", 2500, 4000, params=g98,
             single=rules(["f0_raw", "f3_raw"], (h,), "_min", kind=mr, step=step),
             family=fam(raw_min=H.raw_family(mr, step, (h,))),
             note="Gaussian returns, constant volatility: nothing but the decision step differs")
    for tag, world, p in (("garch", "mds", {}),
                          ("lm.rho0.995", "mds", {"vol": "lm", "lm_sd": 0.8, "rho": 0.995}),
                          ("volregime700.rho0.999", "vol_state",
                           {"vol_len": 700, "vol_lo": 0.01, "vol_hi": 0.06, "rho": 0.999}),
                          ("volbreak4.rho0.999", "mds", {"vol": "break", "vol_break": 4.0,
                                                         "rho": 0.999}),
                          ("volbreak1.8.trend3", "mds", {"vol": "break", "trend": 3.0}),
                          ("volbreak4.trend1", "mds", {"vol": "break", "vol_break": 4.0,
                                                       "trend": 1.0})):
        cell(f"M.{tag}", R, "forward_min_return", world, 2500, 2200, params=p,
             single=rules(["f0_raw", "f3_raw"], (28, 90), "_min", kind=mr),
             family=fam(raw_min=H.raw_family(mr, 1, (28, 90))))
    cell("M.volbreak1.8.trend3.gauss", R, "forward_min_return", "mds", 2500, 2000,
         params={"vol": "break", "trend": 3.0, "innov": "gauss"},
         single=rules(["f0_raw"], (28,), "_min", kind=mr),
         note="minimal reproduction: Gaussian shocks, one volatility change of 1.8x")
    cell("M.volrule", R, "label_semantics", "mds", 2500, 2000,
         single={"vol_h28_min": vol_rule(28, mr), "vol_h28_ret": vol_rule(28, "forward_log_return")},
         note="a volatility state predicts the worst-move label by construction; the same rule "
              "on the log-return label is the control")

    # 6. linear_wf, controls baseline, plugins.
    wf = {"wf1_h28": wf_spec(["f0"], 28), "wf3_h28": wf_spec(["f0", "f1", "f2"], 28),
          "wf1_h7": wf_spec(["f0"], 7),
          "wf1_h28_score": wf_spec(["f0"], 28, {"kind": "score"}),
          "wf3_h28_score": wf_spec(["f0", "f1", "f2"], 28, {"kind": "score"})}
    cell("W.mds", R, "linear_wf", "mds", 2500, 2500, single=wf)
    cell("W.gauss.nodrift", R, "linear_wf", "mds", 2500, 2500, params={**gauss, "drift": 0.0},
         single=wf, note="minimal reproduction: Gaussian, constant volatility, zero drift")
    cell("W.regime", R, "linear_wf_attribution", "drift_regime", 2500, 2500, params={"rho": 0.9},
         single=wf, note="N2: the fitted intercept follows the drift regime; features are noise")
    for tag, rows, p in (("common0.9", 2500, {"common": 0.9, "rho": 0.9}),
                         ("hard.rows700", 700, {"common": 0.9, "rho": 0.98})):
        cell(f"X.controls.{tag}", R, "controls", "mds", rows, 2000, params=p,
             single={"x_over_c_h28": controls_spec("f0", "f1", 28),
                     "x_over_c_h7": controls_spec("f0", "f1", 7),
                     "x_over_c_h28_score": controls_spec("f0", "f1", 28, {"kind": "score"}),
                     "x_over_c_h28_train50": controls_spec("f0", "f1", 28, min_train=50)},
             note="tested feature and control share a factor (squared loading 0.9)")
    for step in (1, 14):
        cell(f"X.controls.family.step{step}.h90", R, "controls", "mds", 2500, 4000, params=g98,
             family=fam(controls=controls_family(step, 90)),
             note="the other per-decision path: same purge rule as forward_min_return families")
    # 7. Exploration and reserve end to end: promotion to E2, then one reserve check.
    joint = H.POLICY["exploration"]["promotion_alpha"] * H.POLICY["reserve"]["one_sided_alpha"]

    def stages(keys):
        return {**{f"{k}:promoted_E2": 0.10 for k in keys},
                **{f"{k}:promoted_E2_and_replicated_R1": joint for k in keys}}

    pipes = {"price_signed": H.price_family("+", "-"),
             "price_two_sided": H.price_family("any", "any"),
             "unrelated": H.raw_family("forward_log_return", 1, (28, 90))}
    cell("Z.pipeline.price", R, "pipeline", "mds", 3200, 6000, custom="pipeline",
         explore_end=2500, pipeline=pipes, nominal=stages(pipes),
         note="2 500 exploration rows, 700 reserve rows; the joint nominal is the product of the "
              "two stage levels, 0.10 x 0.05")
    for tag, length, rho in (("len700.rho0.999", 700, 0.999), ("len400.rho0.995", 400, 0.995)):
        cell(f"Z.pipeline.regime.{tag}", R, "pipeline", "drift_regime", 3200, 4000,
             custom="pipeline", explore_end=2500,
             params={"regime_len": length, "rho": rho, "drift_regime": 0.003},
             pipeline={"level48": H.level_family()}, nominal=stages(["level48"]),
             note="slow drift regimes; the reserve is the last 700 rows of the same world")
    cell("Z.pipeline.trend", R, "pipeline", "drift_shift", 3200, 3000, custom="pipeline",
         explore_end=2500, params={"drift_break": 0.002, "trend": 3.0, "rho": 0.9},
         pipeline={"level48": H.level_family()}, nominal=stages(["level48"]),
         note="failure 2 end to end; the shift of the mean always falls in the exploration rows")
    cell("Z.pipeline.minret", R, "pipeline", "mds", 3200, 3000, custom="pipeline",
         explore_end=2500, params={"vol": "break", "vol_break": 4.0, "trend": 1.0},
         pipeline={"raw_min": H.raw_family(mr, 1, (28, 90))}, nominal=stages(["raw_min"]),
         note="failure 3 end to end; the volatility change always falls in the exploration "
              "rows, and 90-bar rules have too few reserve windows to be checked")
    plug = {"select_1_of_1": plugin_spec(1), "select_1_of_6": plugin_spec(6)}
    for tag, p in (("garch_t5", {}), ("gauss", gauss)):
        cell(f"Y.plugin.{tag}", R, "plugins", "mds", 2500, 2000, params=p, custom="plugin",
             plugins=plug,
             nominal={f"{k}:{m}": 0.05 for k in plug
                      for m in ("passes_and_unadjusted_signal", "passes_and_favourable_5")},
             note="full-sample feature selection inside a hash-pinned plugin; rates are over all "
                  "null worlds, so a leak the truncation test catches counts as no rejection")
