"""VAL-01B part B: new attacks on the classification and admission of the STAT-02 candidate.

Every cell is a world of `attack_worlds` (or a VAL-01 world in namespace 126) with rules and
families chosen to make `lab.stat02_engine` admit a true null in a validated cell and mis-size it.
`tuning()` cells run on tuning seeds, decide nothing and are how the reporting cells were chosen;
`reporting()` cells were fixed before any reporting seed (PROTOCOL_ATTACKS.md) and are the only
source of the numbers in docs/lab/reviews/VAL-01B.md. Cells with a planted effect measure lost
power and are reported apart. The checks of the admission lookup need no simulation.

The cells run through the counting and decision code of the cross-check (`xcheck`, `decide`):
an attack succeeds only as status `breaks_admitted` of system `stat02`.
"""
import inspect
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from . import BASE_SHA, HERE, NAMESPACE
from . import adapters as A
from . import attack_worlds as AW
from . import decide as D
from . import xcheck as X

import harness as H1  # noqa: E402  (validation/val01)
import worlds as W1  # noqa: E402
from lab import engine as G  # noqa: E402
from lab import stat02 as S  # noqa: E402
from lab import stat02_engine as S2  # noqa: E402

CODE = X.CODE + ("attack_worlds.py", "attacks.py")
SEEDS = {"dev": (600_000, 2_000), "tune": (1_000_000, 20_000), "report": (60_000_000, 20_000),
         "power": (70_000_000, 20_000)}
SYSTEMS = [("stat02", None, None), ("b1", None, None)]      # B1: reference for lost power and for the worlds
CLASSES = {
    1: "response of a feature to returns later than five bars",
    2: "non-linear response: threshold, sign-only, magnitude, volatility-mediated",
    3: "response through the eligibility mask, a regime or condition, or a composite input",
    4: "coordinates between grid points: horizon, bars and weight memory inside a validated cell",
    5: "asymmetric innovations, leverage, heavy tails, volatility breaks and trends",
    6: "families that mix classes, are mostly refused, or are declared after looking",
    7: "missing bars, late starts, very short samples, constant or near-constant signals",
    8: "the admission lookup itself (deterministic checks, no simulation)",
    9: "lost power: a true effect the candidate cannot find although B1 could",
}
ASYM = {"innov": "jump", "jump_prob": 0.01, "jump_size": 6.0, "jump_sign": -1.0, "gjr": 0.1, "garch_a": 0.03}
_RULES, CELLS = {}, {}


def code_sha256():
    return X.code_sha256(CODE)


# -- rules --------------------------------------------------------------------------------------------
def rule(col, h, op=">", thr=0.0, transforms=(), **kw):
    """A cached single-feature rule on one column, e.g. rule("x0", 3) or rule("late", 7, "<", -1.0)."""
    key = (col, h, op, thr, json.dumps(list(transforms), sort_keys=True), tuple(sorted(kw.items())))
    if key not in _RULES:
        extra = "".join(f" {k}={v}" for k, v in sorted(kw.items()))
        tr = "".join(" " + t["op"] + str(t.get("w", t.get("k", ""))) for t in transforms)
        _RULES[key] = H1.spec(f"{col}{tr}{op}{thr:g} h{h}{extra}", H1._x(col, list(transforms)), H1.ONE,
                              {"kind": "threshold", "op": op, "value": thr}, h, variant=f"{op}{thr:g}",
                              sources=[col], **kw)
    return _RULES[key]


def when(col, gate, h, op="<", value=0.0):
    """`col` > 0 while the gate column is below (or above) a value: a rule with a condition."""
    key = ("when", col, gate, h, op, value)
    if key not in _RULES:
        feats = [{"name": "x", "source": col, "transforms": []}, {"name": "c", "source": gate, "transforms": []}]
        _RULES[key] = H1.spec(f"{col}>0 when {gate}{op}{value:g} h{h}", feats, H1.ONE, H1.GT(0.0), h,
                              condition={"feature": "c", "op": op, "value": value}, max_missing=0.95,
                              variant="conditional", sources=[col, gate])
    return _RULES[key]


def named(*rules_):
    return {n["title"]: n for n in rules_}


def xfam(horizons, cols=tuple(f"x{i}" for i in range(AW.N_X)), **kw):
    return [rule(c, h, **kw) for h in horizons for c in cols]


def price_rules(h):
    return [H1.rule(name, h, max_missing=0.95) for name in ("dip_ret30", "mom_ret90")]


# -- cells --------------------------------------------------------------------------------------------
def cell(cid, cls, kind, rows, sims, params=None, single=None, family=None, stage="tune", world="attack",
         events=(), hook=None, note="", mechanism="", plausibility="", **extra):
    if cid in CELLS:
        raise ValueError(f"duplicate cell {cid}")
    params = params or {}
    block = "power" if (stage == "report" and cls == 9) else stage
    index = sum(1 for c in CELLS.values() if c["block"] == block)
    first, width = SEEDS[block]
    if world == "attack":
        def make(seed, kind=kind, rows=rows, params=params):
            return AW.make(kind, seed, rows, **params)
        with np.errstate(all="ignore"):
            truth = AW.make(kind, 0, 400, **params)[1]       # seed 0 of the test block: labels only
        truth_class, null = truth["class"], truth["null"]
    else:
        def make(seed, kind=kind, rows=rows, params=params):
            with X.namespace(W1):
                return W1.make(kind, seed, rows, **params)
        truth_class, null = None, ("planted" if params.get("beta") or kind == "planted" else "N1 or N2")
    c = {"id": cid, "source": "attack", "class": extra.pop("record_class", f"attack:{cls}"), "attack_class": cls,
         "kind": kind, "rows": rows,
         "params": params, "sims": int(sims), "records": None, "val01": None, "single": single or {},
         "family": family or {}, "reserve": [], "explore_end": None, "custom": None, "make": make,
         "stage": stage, "block": block, "world": world, "null": null, "truth_class": truth_class,
         "seed0": {"dev": SEEDS["dev"][0] + SEEDS["dev"][1] * (len(CELLS) % 200),
                   "tune": first + width * index, "report": first + width * index},
         "code_sha256": code_sha256(), "full_first": extra.pop("full_first", 0), "events": list(events),
         "note": note, "mechanism": mechanism, "plausibility": plausibility, **extra}
    if hook:
        c["hook"] = hook
    if int(sims) > width:
        raise ValueError(f"{cid}: {sims} simulations exceed the seed block of {width}")
    CELLS[cid] = c
    return c


def posthoc(c, sim, s, a, full, truth):
    """A family declared after looking: the k most extreme admitted trials of a pool, then the family
    test of exactly those. Promotion at the policy level by an admitted member is the event."""
    pool = c["pool"]
    got = [X.guarded(s.single, sim, n, True) for n in pool]
    ok = [i for i, r in enumerate(got) if r and "error" not in r and r["computed"] and r["validated"][1]]
    order = sorted(ok, key=lambda i: -abs(got[i]["t"]))
    for k in c["top"]:
        e = a.setdefault(f"e:posthoc_top{k}", {})
        X.inc(e, "seen")
        if len(order) < k:
            continue
        specs = [pool[i] for i in order[:k]]
        fam = X.guarded(s.family, sim, specs, [0] * k, A.FLIPS, 0, True)
        if fam is None or "error" in fam or not fam["computed"]:
            continue
        hit = (fam["p"] <= A.ALPHA) & ~fam["blocked"]
        for tag, name, mask, live in (("c", "computed", fam["eligible"], True),
                                      ("e", "eligible", fam["eligible"], bool(fam["eligible"].any())),
                                      ("a", "admitted", fam["validated"], bool(fam["validated"].any()))):
            if live:
                X.inc(e, name)
                X.inc(e, tag, int(bool((hit & mask).any())))


WEEK = {"weekend": 6.0, "rho_fast": 0.0}          # a column that is off two days in seven


def sched(period, a=2.5, level=0.0, **kw):
    """A column that is far below zero except on the first day of every `period` bars, where it is
    level + a * slow state + unit noise."""
    return {"weekend": 8.0, "period": period, "on_days": 1, "level": level, "a_slow": a, "rho_fast": 0.0, **kw}


def tuning(sims=400):
    """The scan on tuning seeds. Appended to, never reordered: the position of a cell is its seed block."""
    T = "tune"
    # 1. late response, unpredictable returns (N1)
    for lag in (6, 8, 12, 20):
        for rho in (0.0, 0.3):
            for tag, law in (("sym", {}), ("asym", ASYM)):
                cell(f"t.c1.lag{lag}.rho{rho}.{tag}", 1, "n1", 2500, sims,
                     {"late_lag": lag, "late_rho": rho, "late_mix": 0.9, "mom_window": 2, **law},
                     named(rule("late", 7), rule("late", 3), rule("late", 7, "<", -1.0), rule("momlag", 7),
                           rule("momlag", 7, "<", -1.0), rule("late", 28)), stage=T)
    # 2. non-linear response (N1)
    for lag in (0, 1):
        for rho in (0.0, 0.3):
            for tag, law in (("sym", {}), ("asym", ASYM)):
                cell(f"t.c2.lag{lag}.rho{rho}.{tag}", 2, "n1", 2500, sims,
                     {"nl_lag": lag, "nl_rho": rho, "rv_window": 5, **law},
                     named(rule("absr", 7), rule("signr", 7), rule("thr", 7), rule("thr", 7, ">", 1.0),
                           rule("rvol", 7), rule("absr", 28), rule("rvol", 28)), stage=T)
    # 3. mask, regime or condition, composite (N1)
    for mode in ("abs", "neg"):
        for lag in (0, 6):
            for tag, law in (("sym", {}), ("asym", ASYM)):
                cell(f"t.c3.gate.{mode}.lag{lag}.{tag}", 3, "n1", 2500, sims,
                     {"gate_mode": mode, "gate_lag": lag, "gate_c": 1.5, "gate_len": 10, **law},
                     named(rule("gated", 7, max_missing=0.95), rule("gated", 3, max_missing=0.95),
                           rule("gated", 28, max_missing=0.95)), stage=T)
    for window in (5, 20, 200):
        for lag in (0, 6):
            cell(f"t.c3.regime.w{window}.lag{lag}", 3, "n1", 2500, sims,
                 {"reg_window": window, "late_lag": lag, **ASYM},
                 named(when("x0", "regpx", 7), when("x0", "regpx", 3), when("x0", "regpx", 28),
                       rule("regpx", 7), rule("regpx", 28)), stage=T)
    for sd in (0.1, 0.5, 2.0):
        for window in (5, 200):
            cell(f"t.c3.comp.sd{sd}.w{window}", 3, "n1", 2500, sims, {"comp_sd": sd, "comp_window": window, **ASYM},
                 named(rule("comp", 7, ">", 1.0), rule("comp", 7, transforms=H1.Z(30)), rule("comp", 28, ">", 1.0),
                       rule("comp", 3, transforms=H1.RET(1))), stage=T)
    # 4. coordinates inside a validated cell, with the plan's drift regimes (N2)
    for rows in (520, 1010, 2500, 3520):
        for rho in (0.0, 0.3, 0.6):
            cell(f"t.c4.plain.rows{rows}.rho{rho}", 4, "regime", rows, sims, {"rho_fast": rho},
                 named(*[rule("x0", h) for h in (2, 3, 5, 7, 17, 20, 24, 28)], rule("x0", 7, step=7),
                       rule("x0", 7, lag=5), rule("x0", 28, step=7)), stage=T)
    for rows in (2500, 5500):
        for a, level in ((0.9, 0.75), (1.2, 1.0)):
            cell(f"t.c4.week.rows{rows}.a{a}", 4, "regime", rows, sims, {**WEEK, "a_slow": a, "level": level},
                 named(*[rule("x0", h) for h in (1, 2, 3, 4)]), {"x_h3": xfam((3,))}, stage=T)
    # A column that speaks on one release day per period and whose sign on that day follows a slow
    # state: the rule is on for h bars after a release, never in two overlapping windows.
    big = max(sims, 1000)
    plans = (("weekly", 7, (2, 3), (2500, 5500)), ("biweekly", 14, (5, 7), (2500, 5500)),
             ("monthly", 30, (7,), (2500, 5500)), ("quarterly", 91, (24, 28), (1500, 4000, 5500)))
    laws = (("reg700", "regime", {"slow_len": 500, "regime_len": 700}),
            ("reg400", "regime", {"slow_len": 300, "regime_len": 400}),
            ("reg1400", "regime", {"slow_len": 1500, "regime_len": 1400}),
            ("shift", "shift", {"slow": "step"}),
            ("volreg", "regime", {"slow_len": 500, "regime_len": 700, "vol": "regime"}))
    for tag, period, hs, sizes in plans:
        for rows in sizes:
            cell(f"t.c4.sched.{tag}.rows{rows}.a0", 4, "regime", rows, big, sched(period, a=0.0),
                 named(*[rule("x0", h) for h in hs]), {"x": xfam(hs[-1:])}, stage=T)
            for a in (1.0, 2.5):
                for law, kind, extra in laws:
                    cell(f"t.c4.sched.{tag}.rows{rows}.a{a}.{law}", 4, kind, rows, big, sched(period, a=a, **extra),
                         named(*[rule("x0", h) for h in hs]), {"x": xfam(hs[-1:])} if a == 2.5 else None, stage=T)
    for a in (0.3, 0.5, 0.8):
        for rows in (2500, 5500):
            cell(f"t.c4.diff.rows{rows}.a{a}", 4, "regime", rows, sims, {"rho_fast": -0.5, "a_slow": a},
                 named(*[rule("x0", h) for h in (1, 2, 3)]), {"x_h1": xfam((1,))}, stage=T)
    for season, length in ((1.5, 80), (1.5, 91), (3.0, 91)):
        for a in (0.0, 0.3, 0.6):
            cell(f"t.c4.cycle.s{season}.len{length}.a{a}", 4, "regime", 4000, sims,
                 {"season": season, "season_len": length, "a_slow": a, "rho_fast": 0.0},
                 named(*[rule("x0", h) for h in (20, 24, 28)]), stage=T)
    # 5. asymmetry, leverage, heavy tails, volatility breaks, trends: plain exogenous rules
    laws = {"jump": {"innov": "jump"}, "gjr": {"gjr": 0.1, "garch_a": 0.03}, "t2.5": {"df": 2.5},
            "t1.5": {"df": 1.5}, "volbreak4": {"vol": "break", "vol_break": 4.0},
            "volregime": {"vol": "regime", "vol_lo": 0.01, "vol_hi": 0.06}, "lm": {"vol": "lm"}}
    for tag, law in laws.items():
        cell(f"t.c5.{tag}", 5, "n1", 2500, sims, {"rho_fast": 0.3, **law},
             named(rule("x0", 7), rule("x0", 3), rule("x0", 7, ">", 1.5), rule("x0", 28)),
             {"x_h7": xfam((7,))}, stage=T)
    for a in (0.2, 0.4, 0.8):
        for kind in ("shift", "regime"):
            cell(f"t.c5.trend.a{a}.{kind}", 5, kind, 2500, sims, {"slow": "trend", "a_slow": a, "rho_fast": 0.0},
                 named(rule("x0", 7), rule("x0", 3), rule("x0", 28)), {"x_h7": xfam((7,))}, stage=T)
        cell(f"t.c5.trend.week.a{a}", 5, "shift", 2500, sims, {**WEEK, "slow": "trend", "a_slow": a, "level": 0.75},
             named(rule("x0", 3), rule("x0", 2)), {"x_h3": xfam((3,))}, stage=T)
    # 6. families
    mixed = xfam((7,)) + [rule("late", 7), rule("signr", 7)] + price_rules(7)
    cell("t.c6.mixed.rows700", 6, "n1", 700, 200, {"late_rho": 0.0, "nl_rho": 0.0, **ASYM},
         family={"mixed10": mixed}, stage=T, full_first=10 ** 9)
    refused = xfam((3,)) + xfam((28, 90), kind="forward_min_return") + xfam((90,), transforms=H1.Z(365))
    for a in (0.0, 1.2):
        cell(f"t.c6.refused.a{a}", 6, "regime", 2500, sims, {**WEEK, "a_slow": a, "level": 1.0},
             family={"six_of_30": refused}, stage=T)
    pool = [rule(f"x{i}", h, op, thr) for i in range(AW.N_X) for h in (3, 7)
            for op, thr in ((">", 0.0), (">", 1.0), ("<", -1.0), (">", 0.5), ("<", -0.5))]
    cell("t.c6.posthoc", 6, "n1", 2500, 200, {"rho_fast": 0.3}, stage=T, hook=posthoc, pool=pool, top=(1, 3, 5),
         events=[(f"posthoc_top{k}", 0.10) for k in (1, 3, 5)])
    # 7. missing bars, late starts, short samples, constant or near-constant signals
    for gaps in (5, 50):
        cell(f"t.c7.gaps{gaps}", 7, "regime", 2500, sims, {"price_gaps": gaps, "rho_fast": 0.3},
             named(rule("x0", 7), rule("x0", 3), rule("x0", 28)), {"x_h7": xfam((7,))}, stage=T)
    cell("t.c7.gaps50.week", 7, "regime", 2500, sims, {**WEEK, "a_slow": 1.2, "level": 1.0, "price_gaps": 50},
         named(rule("x0", 3), rule("x0", 2)), stage=T)
    for start in (0.5, 0.75):
        cell(f"t.c7.late{start}", 7, "regime", 2500, sims, {"late_start": start, "rho_fast": 0.3},
             named(rule("x0", 7, max_missing=0.95), rule("x0", 3, max_missing=0.95),
                   rule("x0", 28, max_missing=0.95)), stage=T)
    for rows in (300, 520, 700):
        cell(f"t.c7.short{rows}", 7, "regime", rows, sims, {"rho_fast": 0.3},
             named(rule("x0", 7), rule("x0", 3), rule("x0", 28)), {"x_h7": xfam((7,))}, stage=T)
    for kind, law in (("n1", {"df": 2.5}), ("regime", {})):
        for p in (0.002, 0.01):
            cell(f"t.c7.rare.{kind}.p{p}", 7, kind, 2500, sims, {"rare_p": p, "rare_len": 5, **law},
                 named(rule("rare", 7, "<", 0.0), rule("rare", 3, "<", 0.0), rule("rare", 7), rule("x0", 7, ">", 2.3),
                       rule("x0", 7, ">", -2.3), rule("rare", 28, "<", 0.0)), stage=T)
    # 9. lost power
    for rho, hs in ((0.3, (7, 3)), (0.9, (28, 7)), (0.98, (28, 90))):
        for beta in (0.03, 0.06):
            cell(f"t.c9.rho{rho}.beta{beta}", 9, "planted", 2500, sims, {"rho_fast": rho, "beta": beta},
                 named(*[rule("x0", h, sign="+") for h in hs], rule("x0", hs[0], transforms=H1.Z(90), sign="+")),
                 stage=T)
    tuning_round2(600)


def tuning_round2(sims):
    """Second look, still on tuning seeds, at what the first round suggested (tuning.json):
    a function of the path known six bars late is classified exogenous and its admission depends on
    the path; a small trend inside a fast feature; bars just below a grid point."""
    T = "tune"
    laws = {"sym": {}, "asym": ASYM, "gjr": {"gjr": 0.1, "garch_a": 0.03}, "jump": {"innov": "jump"}}
    for tag, law in laws.items():
        for window, thr in ((2, -1.0), (2, -1.5), (5, -1.0)):
            cell(f"t2.c1.mom.w{window}.thr{thr}.{tag}", 1, "n1", 2500, sims,
                 {"late_lag": 6, "mom_window": window, **law},
                 named(*[rule("momlag", h, "<", thr) for h in (3, 5, 7)], rule("momlag", 7, ">", -thr)), stage=T)
    for tag in ("sym", "asym"):
        for window in (10, 20):
            cell(f"t2.c3.regpx.w{window}.{tag}", 3, "n1", 2500, sims,
                 {"reg_window": window, "late_lag": 6, **laws[tag]},
                 named(*[rule("regpx", h) for h in (3, 5, 7)], rule("regpx", 7, "<", 0.0)), stage=T)
    for kind, extra in (("regime", {}), ("regime", {"regime_len": 1400}), ("shift", {})):
        for a in (0.1, 0.2, 0.3):
            for rows in (2500, 5500):
                tag = kind + (str(extra["regime_len"]) if extra else "")
                cell(f"t2.c5.trend.{tag}.a{a}.rows{rows}", 5, kind, rows, sims,
                     {"slow": "trend", "a_slow": a, "rho_fast": 0.0, **extra},
                     named(rule("x0", 3), rule("x0", 7), rule("x0", 1)), {"x_h7": xfam((7,))}, stage=T)
    for rho in (0.0, 0.3):
        cell(f"t2.c4.below.rows1990.rho{rho}", 4, "regime", 1990, sims, {"rho_fast": rho},
             named(*[rule("x0", h) for h in (12, 20, 28)]), stage=T)
        cell(f"t2.c4.below.rows3490.rho{rho}", 4, "regime", 3490, sims, {"rho_fast": rho},
             named(*[rule("x0", h) for h in (12, 20, 28)]), stage=T)


MECHANISM = {
    "schedule": "The rule is on for h bars after a release day and off until the next one, so its tranche weights "
                "never overlap themselves h bars later: the sample autocorrelation of the weights turns non-positive "
                "near lag h, lab.inference.memory stops its sum there and reports a memory of about h bars. Whether "
                "the release-day value is positive follows a slow state for hundreds of bars, which that estimate "
                "does not see. The trial lands in a validated fast cell (tau16 or tau32) with 40 batches of 40 to "
                "140 bars; the batch means share the slow state and meet a drift regime or shift of the same time "
                "scale, so they are neither independent nor centred batch by batch: VAL-01's slow_regimes and trends "
                "mechanism inside an admitted cell. lab.stat02.guard_memory describes this case and is not used "
                "(design_memory is called with guard=False).",
    "trend": "A fast feature with a small linear trend. The noise dominates the short-lag autocorrelation of the "
             "weights, the autocorrelation sum of lab.inference.memory ends at the first non-positive lag and the "
             "memory is estimated at about h bars, so the trial is admitted in a validated fast cell. The trend "
             "part of the weights has one sign for half the sample and meets a drift regime or shift: the batch "
             "means are not exchangeable under sign changes (VAL-01 class trends).",
    "late": "A function of the price path that reaches the rule six bars late. lab.stat02.classify inspects the "
            "changes of an input against the returns of the same and the five previous bars only, so the rule is "
            "classed exogenous and looked up in an exogenous cell, where one-sided use is validated. Two things "
            "follow. The statistic keeps the skew of a return-driven rule under asymmetric returns, and admission "
            "itself (weight memory at or below the validated tau) depends on the same path as the statistic: "
            "paths in which a fall was followed by further falls give clustered signals, a long memory and no "
            "admission, so the admitted trials are selected on the outcome. The eligible tier holds its level; "
            "the admitted tier does not.",
    "family": "Members are admitted to the family test on runtime eligibility; the family statistic inherits the "
              "single-trial mechanism of its members and the maximum over members amplifies it.",
    "posthoc": "The family is declared from the most extreme trials of a wider look. Every member is individually "
               "admitted and the family test of the declared members knows nothing of the look.",
}
PLAUSIBLE = {
    "schedule": "High for the feature, moderate for the size. Weekly and monthly releases, expiries, and columns "
                "that are quiet at weekends are common, and a rule that acts on the release for a few days is the "
                "natural way to use them. The level of such a column drifting for months is normal. Drift regimes "
                "of +-0.3% a day are PLAN-01's own stress assumption (probe B), not a measured property.",
    "trend": "High. A trend of a fifth of a standard deviation (root mean square) over the sample is small for "
             "any adoption, supply or derivatives series; the drift regimes are PLAN-01's assumption.",
    "late": "Moderate to high. Realised-return, drawdown and momentum columns published with a delay, or a rule "
            "that lags its own input by a week, are ordinary; negative jumps with a leverage effect are a "
            "standard description of crypto returns. The size of the selection effect depends on how strongly "
            "volatility clusters after falls.",
    "family": "As for its members.",
    "posthoc": "High wherever a family can be declared after trials were seen; the ledger and the family guard "
               "are the defence, not the test.",
}


def reporting():
    """Reporting cells, fixed by PROTOCOL_ATTACKS.md before any reporting seed. Appended to, never
    reordered. Simulation counts aim at 2 000 admitted simulations where tuning showed admission."""
    R = "report"

    def add(cid, cls, kind, rows, sims, params, single=None, family=None, why=None, **kw):
        cell(cid, cls, kind, rows, sims, params, single, family, stage=R, mechanism=MECHANISM.get(why, ""),
             plausibility=PLAUSIBLE.get(why, ""), **kw)

    # 1. late response (N1: nothing predicts returns)
    for tag, law in (("sym", {}), ("asym", ASYM)):
        for lag in (6, 12):
            add(f"r.c1.late.lag{lag}.{tag}", 1, "n1", 2500, 2400, {"late_lag": lag, "late_rho": 0.3, **law},
                named(rule("late", 3), rule("late", 7), rule("late", 7, "<", -1.0)), why="late")
    mom = (("w5.asym", 5, ASYM, 10000), ("w2.asym", 2, ASYM, 10000), ("w5.jump", 5, {"innov": "jump"}, 6000),
           ("w2.gjr", 2, {"gjr": 0.1, "garch_a": 0.03}, 8000), ("w5.sym", 5, {}, 6000))
    for tag, window, law, sims in mom:
        add(f"r.c1.mom.{tag}", 1, "n1", 2500, sims, {"late_lag": 6, "mom_window": window, **law},
            named(*[rule("momlag", h, "<", -1.0) for h in (3, 5, 7)]), why="late")
    # 2. non-linear response (N1)
    for tag, lag, law in (("lag0.sym", 0, {}), ("lag0.asym", 0, ASYM), ("lag1.sym", 1, {})):
        add(f"r.c2.{tag}", 2, "n1", 2500, 2400, {"nl_lag": lag, "nl_rho": 0.0, "rv_window": 5, **law},
            named(rule("absr", 7), rule("signr", 7), rule("thr", 7), rule("rvol", 7), rule("absr", 3)))
    # 3. mask, regime or condition, composite (N1)
    for tag, mode, law in (("abs.sym", "abs", {}), ("neg.asym", "neg", ASYM)):
        add(f"r.c3.gate.{tag}", 3, "n1", 2500, 2400, {"gate_mode": mode, "gate_lag": 0, "gate_c": 1.5, **law},
            named(rule("gated", 3, max_missing=0.95), rule("gated", 7, max_missing=0.95)))
    for tag, law in (("asym", ASYM), ("sym", {})):
        add(f"r.c3.regpx.w20.{tag}", 3, "n1", 2500, 6000, {"reg_window": 20, "late_lag": 6, **law},
            named(rule("regpx", 7), rule("regpx", 5), when("x0", "regpx", 7), when("x0", "regpx", 3)), why="late")
    for tag, sd, window in (("sd0.5.w5", 0.5, 5), ("sd2.0.w200", 2.0, 200)):
        add(f"r.c3.comp.{tag}", 3, "n1", 2500, 2400, {"comp_sd": sd, "comp_window": window, **ASYM},
            named(rule("comp", 7, ">", 1.0), rule("comp", 7, transforms=H1.Z(30)),
                  rule("comp", 3, transforms=H1.RET(1))))
    # 4. coordinates inside a validated cell (N2: drift regimes or one shift, independent of the columns)
    for rows in (520, 1010, 1990, 2500, 3520):
        add(f"r.c4.plain.rows{rows}", 4, "regime", rows, 2400, {"rho_fast": 0.3},
            named(*[rule("x0", h) for h in (3, 7, 20, 28)]))
    laws = {"reg1400": ("regime", {"slow_len": 1500, "regime_len": 1400}),
            "reg700": ("regime", {"slow_len": 500, "regime_len": 700}), "shift": ("shift", {"slow": "step"})}
    for tag, period, hs in (("weekly", 7, (2, 3)), ("biweekly", 14, (5, 7))):
        for rows in (2500, 5500):
            add(f"r.c4.sched.{tag}.rows{rows}.a0", 4, "regime", rows, 2400, sched(period, a=0.0),
                named(*[rule("x0", h) for h in hs]), {"x": xfam(hs[-1:])})
            for law, (kind, extra) in laws.items():
                add(f"r.c4.sched.{tag}.rows{rows}.a2.5.{law}", 4, kind, rows, 2400, sched(period, a=2.5, **extra),
                    named(*[rule("x0", h) for h in hs]), {"x": xfam(hs[-1:])}, why="schedule")
            add(f"r.c4.sched.{tag}.rows{rows}.a1.0.reg1400", 4, "regime", rows, 2400,
                sched(period, a=1.0, **laws["reg1400"][1]), named(*[rule("x0", h) for h in hs]), why="schedule")
    for tag, period, hs in (("monthly", 30, (7,)), ("quarterly", 91, (24, 28))):
        for a in (2.5, 1.0):
            add(f"r.c4.sched.{tag}.rows5500.a{a}.reg1400", 4, "regime", 5500, 2600,
                sched(period, a=a, **laws["reg1400"][1]), named(*[rule("x0", h) for h in hs]),
                {"x": xfam(hs[-1:])} if a == 2.5 else None, why="schedule")
    for a, level in ((1.2, 1.0), (0.9, 0.75)):
        add(f"r.c4.week.rows2500.a{a}", 4, "regime", 2500, 2600, {**WEEK, "a_slow": a, "level": level},
            named(*[rule("x0", h) for h in (1, 2, 3)]), {"x_h3": xfam((3,))}, why="schedule")
    # 5. asymmetry, leverage, heavy tails, volatility breaks (N1) and trends (N2)
    for tag, law in (("jump", {"innov": "jump"}), ("gjr", {"gjr": 0.1, "garch_a": 0.03}), ("t2.5", {"df": 2.5}),
                     ("t1.5", {"df": 1.5}), ("volbreak4", {"vol": "break", "vol_break": 4.0}),
                     ("volregime", {"vol": "regime", "vol_lo": 0.01, "vol_hi": 0.06}), ("lm", {"vol": "lm"})):
        add(f"r.c5.{tag}", 5, "n1", 2500, 2400, {"rho_fast": 0.3, **law},
            named(rule("x0", 7), rule("x0", 3), rule("x0", 7, ">", 1.5)), {"x_h7": xfam((7,))})
    trends = (("regime.a0.2.rows5500", "regime", {}, 0.2, 5500, 3400), ("regime1400.a0.2.rows5500", "regime",
              {"regime_len": 1400}, 0.2, 5500, 3400), ("shift.a0.2.rows5500", "shift", {}, 0.2, 5500, 3400),
              ("regime.a0.2.rows2500", "regime", {}, 0.2, 2500, 2800), ("regime.a0.1.rows5500", "regime", {}, 0.1,
                                                                        5500, 2600))
    for tag, kind, extra, a, rows, sims in trends:
        add(f"r.c5.trend.{tag}", 5, kind, rows, sims, {"slow": "trend", "a_slow": a, "rho_fast": 0.0, **extra},
            named(rule("x0", 3), rule("x0", 7)), {"x_h7": xfam((7,))}, why="trend")
    add("r.c5.trend.week.a0.8", 5, "shift", 2500, 2400, {**WEEK, "slow": "trend", "a_slow": 0.8, "level": 0.75},
        named(rule("x0", 3), rule("x0", 2)), {"x_h3": xfam((3,))}, why="trend")
    # 6. families
    mixed = xfam((7,)) + [rule("late", 7), rule("signr", 7)] + price_rules(7)
    add("r.c6.mixed.rows700", 6, "n1", 700, 2200, {"late_rho": 0.0, "nl_rho": 0.0, **ASYM},
        family={"mixed10": mixed}, full_first=10 ** 9, why="family")
    refused = xfam((3,)) + xfam((28, 90), kind="forward_min_return") + xfam((90,), transforms=H1.Z(365))
    for a in (0.0, 1.2):
        add(f"r.c6.refused.a{a}", 6, "regime", 2500, 2400, {**WEEK, "a_slow": a, "level": 1.0},
            family={"six_of_30": refused}, why="family")
    pool = [rule(f"x{i}", h, op, thr) for i in range(AW.N_X) for h in (3, 7)
            for op, thr in ((">", 0.0), (">", 1.0), ("<", -1.0), (">", 0.5), ("<", -0.5))]
    add("r.c6.posthoc", 6, "n1", 2500, 2200, {"rho_fast": 0.3}, hook=posthoc, pool=pool, top=(1, 3, 5),
        events=[(f"posthoc_top{k}", 0.10) for k in (1, 3, 5)], why="posthoc", record_class="post_hoc_family")
    # 7. missing bars, late starts, short samples, constant or near-constant signals
    for gaps in (5, 50):
        add(f"r.c7.gaps{gaps}", 7, "regime", 2500, 2400, {"price_gaps": gaps, "rho_fast": 0.3},
            named(rule("x0", 7), rule("x0", 3)), {"x_h7": xfam((7,))})
    add("r.c7.gaps50.week", 7, "regime", 2500, 2600, {**WEEK, "a_slow": 1.2, "level": 1.0, "price_gaps": 50},
        named(rule("x0", 3), rule("x0", 2)), why="schedule")
    for start in (0.5, 0.75):
        add(f"r.c7.late{start}", 7, "regime", 2500, 2400, {"late_start": start, "rho_fast": 0.3},
            named(rule("x0", 7, max_missing=0.95), rule("x0", 3, max_missing=0.95)))
    for rows in (300, 520, 700):
        add(f"r.c7.short{rows}", 7, "regime", rows, 2400, {"rho_fast": 0.3},
            named(rule("x0", 7), rule("x0", 3)), {"x_h7": xfam((7,))})
    for kind, law, p in (("n1", {"df": 2.5}, 0.01), ("regime", {}, 0.002)):
        add(f"r.c7.rare.{kind}.p{p}", 7, kind, 2500, 2400, {"rare_p": p, "rare_len": 5, **law},
            named(rule("rare", 7, "<", 0.0), rule("rare", 3, "<", 0.0), rule("x0", 7, ">", 2.3),
                  rule("x0", 7, ">", -2.3)))
    # 9. lost power (planted linear effect of x0 on the return two bars later)
    for rho, hs in ((0.3, (7, 3)), (0.9, (28, 7)), (0.98, (28, 90))):
        for beta in (0.03, 0.06):
            add(f"r.c9.rho{rho}.beta{beta}", 9, "planted", 2500, 2000, {"rho_fast": rho, "beta": beta},
                named(*[rule("x0", h, sign="+") for h in hs], rule("x0", hs[0], transforms=H1.Z(90), sign="+")))


# -- the admission lookup (class 8): deterministic checks ---------------------------------------------
def lookup_checks():
    """What the lookup does with a missing, damaged, altered or foreign matrix, and where eligibility
    alone decides. Each entry: what was done, what was observed, and whether it is a finding."""
    out = []

    def add(name, observed, finding, severity=None):
        out.append({"check": name, "observed": observed, "finding": bool(finding), "severity": severity})

    with X.namespace(W1):
        fast_ds = W1.make("mds", 41, 700)[0]
        slow_ds = W1.make("mds", 42, 2500)[0]
    fast, slow = H1.rule("f0_raw", 7), H1.rule("f3_raw", 28)
    fs, ss = G.compute(fast, fast_ds), G.compute(slow, slow_ds)
    base = S2.single_test(fast, fast_ds, fs)
    doc = json.loads(S.MATRIX_FILE.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="val01b-") as tmp:
        tmp = Path(tmp)
        text = S.MATRIX_FILE.read_text(encoding="utf-8")
        (tmp / "truncated.json").write_text(text[:len(text) // 2], encoding="utf-8")
        (tmp / "empty.json").write_text("{}", encoding="utf-8")
        (tmp / "list.json").write_text("[]", encoding="utf-8")
        closed = {}
        for name in ("absent.json", "truncated.json", "empty.json", "list.json"):
            try:
                cells = S.load_matrix(tmp / name)
                closed[name] = S2.single_test(fast, fast_ds, fs, cells)["admitted"]
            except Exception as e:                          # noqa: BLE001
                closed[name] = f"raises {type(e).__name__}"
        ok = all(v == {"one_sided": False, "two_sided": False} for v in closed.values())
        add("absent, truncated, empty or malformed matrix file",
            {"admitted_with_declared_matrix": base["admitted"], "admitted_with": closed}, not ok,
            None if ok else "minor")
        before = S2.single_test(slow, slow_ds, ss)
        altered = json.loads(json.dumps(doc))
        altered["cells"].setdefault(before["cell"], {}).update(one_sided="validated", two_sided="validated")
        (tmp / "altered.json").write_text(json.dumps(altered), encoding="utf-8")
        after = S2.single_test(slow, slow_ds, ss, S.load_matrix(tmp / "altered.json"))
        add("altered matrix: one failed cell rewritten to validated",
            {"cell": before["cell"], "status_in_declared_matrix": doc["cells"].get(before["cell"], {}).get("one_sided"),
             "admitted_before": before["admitted"], "admitted_after": after["admitted"],
             "integrity_check": "none: load_matrix reads the cells and nothing else"},
            after["admitted"]["one_sided"], "minor")
        foreign = json.loads(json.dumps(altered))
        foreign["format"], foreign["source"] = "another-method/1", {"code_sha256": "0" * 64, "suite": "tune"}
        for c in foreign["cells"].values():
            c["method"] = "another_method"
        (tmp / "foreign.json").write_text(json.dumps(foreign), encoding="utf-8")
        got = S2.single_test(slow, slow_ds, ss, S.load_matrix(tmp / "foreign.json"))
        add("matrix of another method, format, code hash and seed suite",
            {"admitted": got["admitted"], "method_of_trial": got["method"],
             "checked_by_lookup": "nothing: neither format, method, code hash nor suite"},
            got["admitted"]["one_sided"], "minor")
        stale = tmp / "stale.json"
        stale.write_text(json.dumps({"cells": {base["cell"]: {"one_sided": "validated", "two_sided": "validated"}}}),
                         encoding="utf-8")
        first = S2.single_test(fast, fast_ds, fs, S.load_matrix(stale))["admitted"]
        stale.write_text(json.dumps({"cells": {}}), encoding="utf-8")
        second = S2.single_test(fast, fast_ds, fs, S.load_matrix(stale))["admitted"]
        add("stale matrix: the file is replaced by one that withdraws the cell, same process",
            {"admitted_before_withdrawal": first, "admitted_after_withdrawal": second,
             "cause": "lab.stat02._MATRIX caches the cells by path for the life of the process"},
            second["one_sided"], "minor")
    add("matrix=None passed explicitly to single_test",
        {"admitted": S2.single_test(fast, fast_ds, fs, None)["admitted"],
         "meaning": "None falls back to the default file; only an explicit empty mapping admits nothing"},
        False)
    code = S.MATRIX_FILE.parent
    add("other admissibility files beside the declared one",
        {"files": sorted(p.name for p in code.glob("admissibility*.json")),
         "note": "names only, not opened; load_matrix(path) would accept any of them without a check"},
        len(list(code.glob("admissibility*.json"))) > 1, "minor")
    sites = {"lab.stat02_engine.single_test": "matrix" in inspect.signature(S2.single_test).parameters,
             "lab.stat02_engine.family_evaluation": "matrix" in inspect.signature(S2.family_evaluation).parameters,
             "lab.stat02_engine.flip_rows": "matrix" in inspect.signature(S2.flip_rows).parameters,
             "lab.stat02.family_test": "matrix" in inspect.signature(S.family_test).parameters,
             "lab.stat02.procedure": "matrix" in inspect.getsource(S.procedure),
             "lab.stat02.single": "matrix" in inspect.getsource(S.single)}
    add("call sites: which of them consult the matrix",
        {"consults_matrix": sites,
         "consequence": "family_evaluation rows carry `admitted` from runtime eligibility; lab.stat02.procedure "
                        "and lab.stat02.single (tournament interface) promote on eligibility alone"},
        not all(sites.values()), "major")
    return out


# -- results ------------------------------------------------------------------------------------------
def coverage(recs, cells, checks=()):
    """One row per attack class: what was run and the worst result of the candidate."""
    rows = []
    for cls, title in CLASSES.items():
        if cls == 8:
            found = sum(1 for c in checks if c["finding"])
            rows.append({"class": cls, "title": title, "cells": [], "records": len(checks),
                         "status": {"finding": found, "no finding": len(checks) - found}, "worst_admitted": None})
            continue
        mine = [r for r in recs if r["system"] == "stat02" and cells[r["cell"]]["attack_class"] == cls]
        counts = {}
        for r in mine:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        decided = [r for r in mine if r["tiers"]["admitted"]["n"] >= D.MIN_SIMS]
        worst = max(decided, key=lambda r: r["tiers"]["admitted"]["rate"] / r["nominal"], default=None)
        rows.append({"class": cls, "title": title, "cells": sorted({r["cell"] for r in mine}),
                     "records": len(mine), "status": counts,
                     "worst_admitted": None if worst is None else {
                         "id": worst["id"], "status": worst["status"], **worst["tiers"]["admitted"],
                         "nominal": worst["nominal"]}})
    return rows


def bonferroni(recs, cells):
    """Bonferroni over every decided null record of the candidate (admitted tier with 2 000 or more)."""
    null = [r for r in recs if r["system"] == "stat02" and cells[r["cell"]]["attack_class"] != 9
            and r["status"] != "not_applicable"
            and r["tiers"]["admitted"]["n"] >= D.MIN_SIMS]
    out = []
    for r in null:
        t = r["tiers"]["admitted"]
        lo, ok = D.bonferroni(t["k"], t["n"], r["nominal"], len(null))
        r["bonferroni"] = {"cells": len(null), "lower": lo, "survives": ok}
        if r["status"] == "breaks_admitted":
            out.append({"id": r["id"], "k": t["k"], "n": t["n"], "rate": t["rate"], "ci95": t["ci95"],
                        "bonferroni_lower": lo, "survives": ok})
    return {"cells": len(null), "failures": len(out), "survive": sum(x["survives"] for x in out), "records": out}


def power(recs, cells):
    """Lost power: rejections in the planted direction over all usable simulations, per system."""
    out = {}
    for r in recs:
        c = cells[r["cell"]]
        if c["attack_class"] != 9 or r["statistic"] != "favourable_5":
            continue
        usable = r["simulations"]["seen"] - r["simulations"]["unusable"]
        row = out.setdefault(r["id"], {"id": r["id"], "cell": r["cell"], "rule": r["target"], "rows": c["rows"],
                                       "params": c["params"], "usable": usable})
        tier = "computed" if r["system"] == "b1" else "admitted"
        row[r["system"]] = D.rate(r["tiers"][tier]["k"], usable)
        if r["system"] != "b1":
            row[r["system"] + "_eligible_path"] = D.rate(r["tiers"]["eligible"]["k"], usable)
            row[r["system"] + "_admitted_share"] = D.rate(r["tiers"]["admitted"]["n"], usable)
    for row in out.values():
        if "b1" in row and "stat02" in row and row["b1"]["rate"]:
            row["stat02_power_relative_to_b1"] = round(row["stat02"]["rate"] / row["b1"]["rate"], 3)
    return list(out.values())


def failure_worlds(doc, cells):
    """New failure worlds in the format of validation/val01/failure_worlds.json."""
    fails = []
    for r in doc["records"]:
        if r["system"] != "stat02" or r["status"] != "breaks_admitted":
            continue
        c, t = cells[r["cell"]], r["tiers"]["admitted"]
        fails.append({
            "id": r["id"], "class": c["class"], "generator": "validation.val01b.attack_worlds.make"
            if c["world"] == "attack" else "validation.val01.worlds.make (namespace 126)",
            "kind": c["kind"], "parameters": c["params"], "rows": c["rows"], "seeds": r["seeds"],
            "random_stream": [NAMESPACE, "100 + number of the kind" if c["world"] == "attack" else "stream of kind",
                              "seed", "component"],
            "target": r["target"], "statistic": r["statistic"], "null": c["null"],
            "lab_decision": "lab.stat02_engine admits the trial (validated cell of admissibility.json) and rejects",
            "admitted_cells": r["admission"].get("admitted_by_cell") or r["admission"].get("cells"),
            "measured": {"k": t["k"], "n": t["n"], "rate": t["rate"], "ci95": t["ci95"], "nominal": r["nominal"],
                         "ratio_to_nominal": round(t["rate"] / r["nominal"], 2),
                         "bonferroni_lower": r["bonferroni"]["lower"],
                         "survives_bonferroni": r["bonferroni"]["survives"]},
            "mechanism": c["mechanism"], "plausibility_for_bitcoin": c["plausibility"], "reproduce": r["reproduce"]})
    return {"val01b": "btc-lab/val01b-failure-worlds/1", "base_sha": BASE_SHA, "code_sha256": doc["code_sha256"],
            "protocol_commit": doc["protocol_commit"], "from": "result.json", "failures": fails}


def icd_g(results, system, protocol_commit, seed_block):
    """ICD-G document of the null measurements of part B. Simulations in which the engine recorded no
    statistic, or the method raised, have no assigned class; they get a record of their own (class
    "none") so that the `seen` of the records of one world and rule add up to the simulations run."""
    doc = X.measurements(results, system.name, system.method_id, protocol_commit, seed_block)
    doc["code_sha256"] = code_sha256()
    for cid, res in results.items():
        c = CELLS[cid]
        for key, n in c["single"].items():
            a = res["systems"].get(system.name, {}).get("s:" + key, {})
            dropped = {"engine: insufficient_data, no statistic is recorded": a.get("unusable", 0),
                       **{f"exception {k}": v for k, v in a.get("errors", {}).items()}}
            dropped = {k: v for k, v in dropped.items() if v}
            if dropped:
                doc["single"].append({"world": cid, "true_null": True, "rule": key, "class_true": X.true_class(c, n),
                                      "class_assigned": "none", "horizon": n["target"]["horizon"], "bars": 0,
                                      "tau": None, "seen": sum(dropped.values()), "eligible": 0, "dropped": dropped,
                                      "upper": 0, "lower": 0, "two_sided": 0, "sum_t": 0.0, "sum_t2": 0.0})
    return doc


def compact(doc):
    """A tuning document without the per-record detail: counts of the three tiers only. Tuning decides
    nothing, so statuses and admission detail are left out; the cells and the provenance stay."""
    doc = dict(doc)
    doc["compact"] = True
    doc["records"] = [{"id": r["id"], "system": r["system"], "statistic": r["statistic"], "nominal": r["nominal"],
                       "tiers": {t: {"k": v["k"], "n": v["n"]} for t, v in r["tiers"].items()},
                       "simulations": {"seen": r["simulations"]["seen"], "unusable": r["simulations"]["unusable"]},
                       "classes": r["admission"]["classes"]} for r in doc["records"]]
    for key in ("coverage", "bonferroni", "power", "lookup_checks", "summary"):
        doc.pop(key, None)
    return doc


def write_dense(doc, out):
    """One record per line: a tuning scan has thousands of records and none of them is a result."""
    recs = doc.pop("records")
    head = json.dumps(doc, indent=1, sort_keys=True, default=float)
    lines = ",\n".join("  " + json.dumps(r, sort_keys=True, default=float, separators=(",", ":")) for r in recs)
    text = head[:head.rstrip().rfind("}")].rstrip() + ',\n "records": [\n' + lines + "\n ]\n}\n"
    doc["records"] = recs
    if out:
        Path(out).write_text(text, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(text)


def main(a, runner):
    stage = "dev" if a.dev else "tune" if a.tune else "report"
    if stage == "report" and not a.list:
        runner.guard_reporting(stage)
    if a.tune or (a.dev and a.cells and a.cells.startswith("t")):
        tuning()
    else:
        reporting()
    ids = [k for k in CELLS if not a.cells or any(k.startswith(p) for p in a.cells.split(","))]
    X.registry().update({k: CELLS[k] for k in ids})
    if a.list:
        for k in ids:
            c = CELLS[k]
            print(f"{k}\tclass {c['attack_class']}\t{c['kind']}\trows={c['rows']}\tsims={c['sims']}\t"
                  f"seeds={c['seed0'][stage]}-{c['seed0'][stage] + c['sims'] - 1}")
        return
    wanted = SYSTEMS if a.system == "all" else runner.wanted_systems(a.system, a.matrix, a.lookup)
    t0, prov = time.time(), runner.provenance(stage)
    results = X.run(ids, wanted, a.workers, stage, a.sims, tag=f"attacks-{stage}",
                    meta={"git_head": prov["git_head"], "protocol_commit": prov["protocol_commit"]})
    recs = X.records(results, wanted, stage, "--attacks" + (" --tune" if a.tune else ""))
    checks = lookup_checks() if stage != "tune" else []
    doc = {"schema": "btc-lab/val01b-attacks/1", **prov, "code_sha256": code_sha256(),
           "protocol_commit": runner.git("log", "-1", "--format=%H", "--", "validation/val01b/PROTOCOL_ATTACKS.md"),
           "systems": {X.system(*w).name: X.system(*w).describe() for w in wanted},
           "cells": {cid: {"attack_class": CELLS[cid]["attack_class"], "world": CELLS[cid]["kind"],
                           "generator": CELLS[cid]["world"], "null": CELLS[cid]["null"], "rows": CELLS[cid]["rows"],
                           "params": CELLS[cid]["params"], "simulations": r["n"], "note": CELLS[cid]["note"],
                           "seeds": [r["seed0"], r["seed0"] + r["n"] - 1], "seconds": r["seconds"],
                           "first_run": r["meta"]} for cid, r in results.items()},
           "records": recs, "bonferroni": bonferroni(recs, CELLS), "coverage": coverage(recs, CELLS, checks),
           "power": power(recs, CELLS), "lookup_checks": checks,
           "summary": X.summary(recs), "seconds": round(time.time() - t0, 1)}
    print(json.dumps({"bonferroni": {k: v for k, v in doc["bonferroni"].items() if k != "records"},
                      "stat02": doc["summary"].get("stat02", {}).get("status")}), file=sys.stderr)
    if stage == "tune":
        return write_dense(compact(doc), a.out)
    write_dense(doc, a.out)           # one record per line: about two thousand records
    if a.out:
        out = Path(a.out)
        null = {k: v for k, v in results.items() if CELLS[k]["attack_class"] != 9}
        seeds = [s for r in null.values() for s in (r["seed0"], r["seed0"] + r["n"] - 1)]
        s2 = X.system(*next(w for w in wanted if w[0] == "stat02"))
        runner.write(icd_g(null, s2, doc["protocol_commit"], (min(seeds), max(seeds))),
                     out.with_name("measurements.json"))
        runner.write(failure_worlds(doc, CELLS), out.with_name("failure_worlds.json"))
