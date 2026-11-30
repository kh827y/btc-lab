"""Size map of the lab's inference on synthetic worlds (STAT-01).

    python -m lab.sizemap --suite report --out docs/lab/results/stat01/report.json

Suites (each writes one JSON file with the code hash, the seeds and a 95% interval per rate):

  present  the statistic of lab.engine at B1 over feature class x horizon x rows x null;
  tune     every candidate statistic and batch design, on tuning seeds only;
  report   the adopted design next to the B1 statistic, on reporting seeds only;
  check    the report at small scale on TUNING seeds (a dry run that never touches reporting seeds);
  bound    worst-case size of the one-sided batch t-test under unequal variances (no simulation).

Tuning and reporting seeds are disjoint ranges (`SEEDS`). This is a size-map runner, not a
benchmark harness: it measures single tests and one family test per cell and nothing else.
Synthetic data only; a rate measured here is not a statement about a market.
"""
import argparse
import functools
import importlib.util
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import stats

from . import benchmark as B
from . import engine as G
from . import evaluate as E
from . import inference as I
from . import policy as P
from . import search, worlds
from . import stress_worlds as SW
from .access import Dataset
from .canonical import sha256_hex
from .spec import normalize

FORMAT = "btc-lab/stat01-sizemap/1"
HORIZONS = (7, 28, 56, 90)
ROWS = (700, 1200, 2500, 4000)
MIN_ROWS = 100            # fewer valid decisions than this: the cell is not usable
FLIPS = 999
NOMINAL = 0.05
# First seed of each disjoint range. Stress worlds use their own random namespace (101); the
# `lab.worlds` ranges avoid the development seeds (1000+) and the probe seeds (50000-83000).
SEEDS = {"stress": {"tune": 10_000, "report": 50_000},
         "lab": {"tune": 200_000, "report": 300_000}}
PREDICTABLE = ("ar", "drift100", "drift400", "drift700", "drift1400")
ROOT = Path(__file__).resolve().parents[1]
_CRIT = {p: np.concatenate([[np.nan, np.nan], stats.t.ppf(p, np.arange(1, 400))]) for p in (0.95, 0.975)}
_CACHE = {}


# -- rules ------------------------------------------------------------------------------------------
def _threshold(op, value):
    return {"kind": "threshold", "op": op, "value": value}


def rule_table():
    """(name, class, source, transforms, position, kinds in which the rule is NOT a true null).

    A price-derived rule has a real effect when returns are autocorrelated or follow a drift
    regime (trend following works there), and a feature that responds to today's return has a
    small real effect when returns are autocorrelated. Those cells are reported but are not
    cells of the size map.
    """
    z = lambda w: [{"op": "zscore", "w": w}]
    gt, lt = (lambda v: _threshold(">", v)), (lambda v: _threshold("<", v))
    rows = [(f"{x}_raw", "exogenous_level", x, [], gt(0.0), ()) for x in SW.EXOGENOUS]
    rows += [(f"{x}_z90", "exogenous_z90", x, z(90), gt(0.0), ()) for x in SW.EXOGENOUS]
    rows += [(f"{x}_raw", "feedback_level", x, [], gt(0.0), ("ar",)) for x in SW.FEEDBACK]
    rows += [
        ("fb98_z90", "feedback_z90", "fb98", z(90), gt(0.0), ("ar",)),
        ("trend_z200", "price_trend", "close", z(200), gt(0.0), PREDICTABLE),
        ("mom_ret90", "price_momentum", "close", [{"op": "logret", "k": 90}], gt(0.0), PREDICTABLE),
        ("dip_rank365", "price_dip", "close", [{"op": "rank", "w": 365}], lt(0.25), PREDICTABLE),
        ("dip_ret30", "price_dip", "close", [{"op": "logret", "k": 30}], lt(-0.15), PREDICTABLE),
        ("value_low", "price_value_ratio", "val", [], lt(-0.25), PREDICTABLE),
        ("vol_raw", "volatility_latent", "vol", [], gt(0.0), ()),
        ("rvol_rank365", "volatility_realised", "close",
         [{"op": "logret", "k": 1}, {"op": "rstd", "w": 30}, {"op": "rank", "w": 365}], gt(0.8), ()),
    ]
    return rows


def _spec(title, features, signal, position, horizon, variant, sources, condition=None, **patch):
    spec = search._spec("SIZEMAP", "world", title, features, signal, position, horizon, variant, sources,
                        condition)
    spec.update(patch)
    return spec


def stress_specs():
    """Normalised specs of the stress map with their cell coordinates in extensions."""
    if "stress" in _CACHE:
        return _CACHE["stress"]
    one = {"kind": "feature", "feature": "x"}
    feat = lambda src, tr: [{"name": "x", "source": src, "transforms": tr}]
    out = []

    def add(name, cls, h, spec, not_null):
        n = normalize(spec)
        n["extensions"] = {"rule": name, "class": cls, "not_null": list(not_null)}
        out.append(n)

    for h in HORIZONS:
        for name, cls, src, tr, pos, not_null in rule_table():
            add(name, cls, h, _spec(f"{name} h{h}", feat(src, tr), one, pos, h, cls, [src]), not_null)
        add("x90_z90_in_state", "conditional", h, _spec(
            f"x90_z90_in_state h{h}", feat("x90", [{"op": "zscore", "w": 90}])
            + [{"name": "c", "source": "state", "transforms": []}], one, _threshold(">", 0.0), h,
            "conditional", ["x90"], {"feature": "c", "op": ">", "value": 0.0}), ())
    z90 = [{"op": "zscore", "w": 90}]
    for h in (7, 28):                      # paths measured for exclusion, on a reduced grid
        for name, src, tr in (("x90_z90_minret", "x90", z90), ("x98_raw_minret", "x98", [])):
            s = _spec(f"{name} h{h}", feat(src, tr), one, _threshold(">", 0.0), h, "forward_min_return", [src])
            s["target"] = {**s["target"], "kind": "forward_min_return"}
            add(name, "forward_min_return", h, s, ())
        s = _spec(f"x90_z90_controls h{h}", feat("x90", z90) + [{"name": "k", "source": "x98", "transforms": []}],
                  one, _threshold(">", 0.0), h, "controls_baseline", ["x90"],
                  baseline={"kind": "controls", "features": ["k"], "min_train": 300, "refit_every": 100})
        add("x90_z90_controls", "controls_baseline", h, s, ())
        s = _spec(f"x90x98_linear_wf h{h}", [{"name": "a", "source": "x90", "transforms": z90},
                                             {"name": "b", "source": "x98", "transforms": z90}],
                  {"kind": "linear_wf", "features": ["a", "b"], "min_train": 300, "refit_every": 100},
                  {"kind": "score"}, h, "linear_wf", ["x90", "x98"])
        add("x90x98_linear_wf", "linear_wf", h, s, ())
    _CACHE["stress"] = out
    return out


def _probes():
    """docs/lab/plan01/probes.py: the shared reference for the probe worlds and rule sets."""
    if "probes" not in _CACHE:
        spec = importlib.util.spec_from_file_location("plan01_probes", ROOT / "docs/lab/plan01/probes.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _CACHE["probes"] = mod
    return _CACHE["probes"]


def price_specs():
    """The twelve price-derived rules of probe A."""
    if "price" not in _CACHE:
        out = []
        for title, n in _probes().price_specs().items():
            n = dict(n)
            n["extensions"] = {"rule": title.rsplit("_h", 1)[0], "class": "probe_a", "not_null": []}
            out.append(n)
        _CACHE["price"] = out
    return _CACHE["price"]


def power_specs():
    """True configurations of the committed `linear` world (f2) at every horizon of the map."""
    if "power" not in _CACHE:
        out = []
        for h in HORIZONS:
            for name, tr in (("f2_z90", [{"op": "zscore", "w": 90}]), ("f2_raw", [])):
                n = normalize(_spec(f"{name} h{h}", [{"name": "x", "source": "f2", "transforms": tr}],
                                    {"kind": "feature", "feature": "x"}, _threshold(">", 0.0), h, "power", ["f2"]))
                n["extensions"] = {"rule": name, "class": "planted_linear", "not_null": []}
                out.append(n)
        _CACHE["power"] = out
    return _CACHE["power"]


def grid_specs():
    return B.grid_specs()


def level_specs():
    if "level" not in _CACHE:
        _CACHE["level"] = _probes().level_specs()
    return _CACHE["level"]


SPECSETS = {"stress": stress_specs, "price": price_specs, "power": power_specs}
FAMILIES = {"grid": grid_specs, "level": level_specs}
# The one test named in advance for each family and world (worst case for dependence on null
# worlds, the planted configuration on effect worlds).
SINGLE = {"grid": {None: "f3 z90>0 h28", "linear": "f2 z90>0 h28", "break": "f2 z90>0 h28",
                   "missing": "f2 z90>0 h28", "regime": "f2 z90>0 in regime h28",
                   "delayed": "f2 z90 lag10>0 h28", "threshold": "f1 rank90>0.8 h28",
                   "ushape": "f0 |z90|>1 h28", "interaction": "f2*f4 z90 product>0 h28",
                   "dense": "f2 z90>0 h28"},
          "level": {None: "f3 raw>0 h28"}}


# -- worlds -----------------------------------------------------------------------------------------
def _head(ds, rows):
    return Dataset(ds.id, ds.t[:rows], {k: v[:rows] for k, v in ds.columns.items()}, ds.meta)


def dataset(source, kind, seed, beta, n_total):
    """(Dataset, truth) of one simulated world. `source` names the generator."""
    if source == "stress":
        return SW.make(kind, seed, n_total, beta)
    if source == "lab":
        return worlds.make_world(kind, seed, n_total, beta)
    if source == "slow":                   # probe B: kind = (regime length, drift, feature persistence)
        regime, drift, rho = kind
        ds = _probes().slow_world(seed, n_total, regime, drift, rho)
        return ds, {"kind": "slow", "beta": 0.0, "effect": None, "sources": []}
    raise ValueError(source)


def head_series(n, s, rows):
    """The result of engine.compute on the first `rows` rows, cut from the result on all rows.

    Every transform and every fit is causal, so positions on a prefix do not change; only the
    labels that mature after the cut are lost. tests/test_lab_inference.py checks the equality.
    """
    keep = np.arange(rows) < rows - n["target"]["execution_lag"] - n["target"]["horizon"]
    return {"p": s["p"][:rows], "y": np.where(keep, s["y"][:rows], np.nan), "valid": s["valid"][:rows] & keep,
            "eligible": s["eligible"][:rows] & keep, "signal": s["signal"][:rows], "r": s["r"][:rows],
            "additive": s["additive"]}


# -- methods ----------------------------------------------------------------------------------------
BLOCK_MAX = 24            # tuning stores the causal statistic at every block length up to this
# Batch-length rules compared on tuning seeds (lab.inference.batch_need), by label.
RULES = {"kappa1": ("kappa", 1.0), "kappa2": ("kappa", 2.0), "kappa4": ("kappa", 4.0),
         "stress0.05": ("stress", I.STRESS, 0.05), "stress0.10": ("stress", I.STRESS, 0.10),
         "stress0.20": ("stress", I.STRESS, 0.20)}


def methods(mode):
    """(label, function) evaluated on every per-bar trial of a suite."""
    if mode == "present":
        return [("fullsample_batch_t", I.fullsample_batch_t)]
    if mode == "report":
        return [("fullsample_batch_t", I.fullsample_batch_t), ("causal_block", I.causal_block),
                ("causal_batch_t", I.causal_batch_t), ("within_block", I.within_block)]
    return [("fullsample_batch_t", I.fullsample_batch_t), ("causal_batch_t", I.causal_batch_t),
            ("causal_purged", I.causal_purged), ("causal_ladder", I.causal_ladder),
            ("within_block", I.within_block),
            ("within_block@2x", lambda tr: I.within_block(tr, max(4, E.batches(tr.hi - tr.lo) // 2))),
            ("expanding_back", I.expanding_back),
            ("fixed_exposure", functools.partial(I.causal_batch_t, centre=0.5)),
            ("bias_corrected", I.bias_corrected),
            ("trend_residual", functools.partial(I.trend_residual, rule=RULES["kappa1"]))]


FAMILY_DESIGNS = {"present": ("present",), "report": ("present", "true_drift", "causal_block"),
                  "tune": ("present", "true_drift", "kappa1/12", "kappa2/12", "stress0.05/12",
                           "stress0.10/12", "stress0.20/12", "stress0.10/8", "stress0.10/20")}
# The family of the stress map mixes fast and slow rules; fewer designs are tuned on it.
MAP_DESIGNS = {**FAMILY_DESIGNS, "report": ("present", "causal_block"), "tune": ("present", "kappa1/12", "stress0.05/12", "stress0.10/12",
                                          "stress0.10/20")}


def family_matrix(design, specs, series, trials):
    """Batch means (q, K) of one family design, and the number of members that take part."""
    if design == "present":
        D = I.legacy_family(specs, series, trials)
    elif design == "true_drift":
        D = I.legacy_family(specs, series, trials, mean=worlds.DRIFT)
    elif design == "causal_block":
        D, _ = I.family_blocks(specs, series, trials=trials)
    else:
        rule, q_min = design.split("/")
        D, _ = I.family_blocks(specs, series, RULES[rule], int(q_min), trials)
    Bm = E.batch_matrix(D, E.batches(len(D)))
    return Bm, int(((Bm ** 2).sum(axis=0) > 0).sum())


def block_scan(tr):
    """t of the causal statistic at every block length 1..BLOCK_MAX (NaN where under 4 blocks)."""
    e = I.causal_bars(tr)
    out = np.full(BLOCK_MAX, np.nan, dtype=np.float32)
    for s in range(1, BLOCK_MAX + 1):
        if len(e) // s < 4:
            break
        out[s - 1] = I._test(I.aggregate(e, s))["t"]
    return out


# -- workers ----------------------------------------------------------------------------------------
def single_chunk(task):
    """Single tests of one spec set on a chunk of worlds.

    Returns stats[sim, spec, rows, method, (t, batches, admitted)], tau[sim, spec, rows, (weight
    memory, bars of the series)], fam[sim, rows, design, (min adjusted p over true nulls,
    members, batches)] if asked, and in tuning scan[sim, spec, rows, block length - 1].
    """
    source, kind, seeds, beta, mode, specset, rows_list, n_total, with_family = task
    specs, meth = SPECSETS[specset](), methods(mode)
    designs = MAP_DESIGNS[mode] if with_family else ()
    out = np.full((len(seeds), len(specs), len(rows_list), len(meth), 3), np.nan, dtype=np.float32)
    tau = np.full((len(seeds), len(specs), len(rows_list), 2), np.nan, dtype=np.float32)
    fam = np.full((len(seeds), len(rows_list), len(designs), 3), np.nan, dtype=np.float32)
    scan = np.full((len(seeds), len(specs), len(rows_list), BLOCK_MAX if mode == "tune" else 0), np.nan,
                   dtype=np.float32)
    kind_name = kind if isinstance(kind, str) else "slow"
    null = np.array([kind_name not in n["extensions"]["not_null"] for n in specs])
    for a, seed in enumerate(seeds):
        ds, _ = dataset(source, kind, seed, beta, n_total)
        cache = {}
        full = [G.compute(n, ds, cache=cache) for n in specs]
        for j, rows in enumerate(rows_list):
            members = []
            for i, n in enumerate(specs):
                s = head_series(n, full[i], rows)
                if s["valid"].sum() < MIN_ROWS:
                    continue
                tr = I.Trial(n, s)
                if not tr.usable or tr.rows < MIN_ROWS:
                    continue
                if not tr.additive:
                    res = I.per_decision(tr)
                    out[a, i, j, 0] = (res["t"], res["q"], 1.0)
                    continue
                tau[a, i, j] = (tr.tau(), tr.hi - tr.lo)
                for m, (label, fn) in enumerate(meth):
                    res = fn(tr)
                    # Only the adopted method carries its admission; the others are diagnostics
                    # and comparators, whose rates are wanted for every trial they can compute.
                    out[a, i, j, m] = (res["t"], res["q"], float(res["admitted"] or label != "causal_block"))
                if mode == "tune":
                    scan[a, i, j] = block_scan(tr)
                if n["signal"]["kind"] == "feature":
                    members.append((i, n, s, tr))
            if designs and members:
                idx = np.array([m[0] for m in members])
                sp, se, trs = [m[1] for m in members], [m[2] for m in members], [m[3] for m in members]
                for d, design in enumerate(designs):
                    Bm, count = family_matrix(design, sp, se, trs)
                    p = E.sign_flip_max_t(Bm, FLIPS, seed)["p_adj"]
                    live = null[idx] & ((Bm ** 2).sum(axis=0) > 0)
                    fam[a, j, d] = (p[live].min() if live.any() else 1.0, count, Bm.shape[0])
    return out, tau, fam, scan


def _label(n, truth):
    if truth.get("effect") == "dense":
        ext = n["extensions"]
        level = ext["variant"] in ("z90", "z30", "tail", "lag10", "regime")
        return "true" if level and ext["sources"][0] in truth["sources"] else "ambiguous"
    if truth["kind"] == "slow":
        return "false"
    return B.label(n, truth)


def family_chunk(task):
    """One declared family on a chunk of worlds, under every family design of the suite.

    Returns fam[sim, design, (min p over false members, min p over true members, pooled p,
    t of the named test inside the family, family batches, members taking part, and the named
    test on its own: t, batches, admitted)]. `true_drift` centres returns by the drift of
    `lab.worlds`, so it means something only in the null worlds that have exactly that drift.
    """
    source, kind, seeds, beta, mode, family, rows, n_total = task
    specs, designs = FAMILIES[family](), FAMILY_DESIGNS[mode]
    out = np.full((len(seeds), len(designs), 9), np.nan, dtype=np.float32)
    for a, seed in enumerate(seeds):
        ds, truth = dataset(source, kind, seed, beta, n_total)
        ex = _head(ds, rows)
        cache = {}
        series = [G.compute(n, ex, cache=cache) for n in specs]
        live = [i for i, s in enumerate(series) if s["valid"].sum() >= MIN_ROWS and s["p"][s["valid"]].std() > 0]
        sp, se = [specs[i] for i in live], [series[i] for i in live]
        trials = [I.Trial(n, s) for n, s in zip(sp, se)]
        labels = np.array([_label(n, truth) for n in sp])
        named = SINGLE[family].get(truth.get("effect"), SINGLE[family][None])
        k = next((i for i, n in enumerate(sp) if n["title"] == named), None)
        for d, design in enumerate(designs):
            Bm, count = family_matrix(design, sp, se, trials)
            sf = E.sign_flip_max_t(Bm, FLIPS, seed)
            p = sf["p_adj"]
            pooled = I.sign_flip_pooled(Bm, FLIPS, seed)["p_global"]
            used = (Bm ** 2).sum(axis=0) > 0
            t1 = np.nan if k is None or not used[k] else float(sf["t"][k])
            own = (np.nan, np.nan, np.nan)
            if k is not None:
                if design in ("present", "true_drift"):
                    res = I.fullsample_batch_t(trials[k])
                else:
                    res = I.causal_block(trials[k], None if design == "causal_block" else RULES[design.split("/")[0]])
                own = (res["t"], res["q"], float(res["admitted"]))
            out[a, d] = (p[labels == "false"].min() if (labels == "false").any() else 1.0,
                         p[labels == "true"].min() if (labels == "true").any() else 1.0,
                         pooled, t1, Bm.shape[0], count) + own
    return out


# -- aggregation ------------------------------------------------------------------------------------
def rate(k, n):
    if n <= 0:
        return {"rate": None, "ci95": None, "k": 0, "n": 0}
    lo, hi = E.wilson(int(k), int(n))
    return {"rate": round(k / n, 5), "ci95": [round(lo, 5), round(hi, 5)], "k": int(k), "n": int(n)}


COMPACT = ("usable", "admitted", "mean_t", "se_mean_t", "median_batches", "upper_k", "lower_k", "two_sided_k")


def test_counts(t, q, admitted):
    """One method in one cell as the list `COMPACT`: counts over the admitted simulations.

    usable: simulations in which the trial could be computed; admitted: those the method's
    predicate admits; the three rejection counts are one-sided 5% in each tail and two-sided 5%,
    each against Student's t with (batches - 1) degrees of freedom.
    """
    usable = np.isfinite(t)
    take = usable & (admitted > 0)
    if take.sum() < 2:
        return [int(usable.sum()), int(take.sum()), None, None, None, 0, 0, 0]
    tt, qq = t[take].astype(float), q[take].astype(int)
    one, two = _CRIT[0.95][qq], _CRIT[0.975][qq]
    return [int(usable.sum()), len(tt), round(float(tt.mean()), 4),
            round(float(tt.std(ddof=1) / math.sqrt(len(tt))), 4), int(np.median(qq)),
            int((tt > one).sum()), int((tt < -one).sum()), int((np.abs(tt) > two).sum())]


def expand(c):
    """`COMPACT` list -> dict with rates and 95% Wilson intervals."""
    out = dict(zip(COMPACT[:5], c[:5]))
    if c[2] is not None:
        out.update(reject_upper_5=rate(c[5], c[1]), reject_lower_5=rate(c[6], c[1]),
                   reject_two_sided_5=rate(c[7], c[1]))
    return {k: v for k, v in out.items() if v is not None}


def test_stats(t, q, admitted):
    return expand(test_counts(t, q, admitted))


def block_design_array(n_rows, need):
    """lab.inference.block_design for arrays of series lengths and required batch lengths."""
    batches = lambda rows: np.minimum(40, np.maximum(4, rows // E.MIN_BATCH_ROWS))
    n_rows = np.asarray(n_rows, dtype=np.int64)
    block = np.where(n_rows // batches(n_rows) >= need, 1, np.ceil(need / E.MIN_BATCH_ROWS)).astype(np.int64)
    rows = n_rows // block
    q = np.where(rows >= 4, batches(rows), 0)
    return block, q, block * (rows // np.maximum(q, 1)) * (q > 0)


def scan_stats(scan, tau, rule, q_min):
    """Per-simulation (t, batches, admitted) of the causal statistic under one batch-length rule,
    read from the tuning scan. Simulations that need a block beyond BLOCK_MAX are not admitted."""
    have = np.isfinite(tau[:, 0])
    mem, bars = np.where(have, tau[:, 0], 1.0).astype(float), np.where(have, tau[:, 1], 160).astype(np.int64)
    need = I.batch_need(mem, rule)
    block, q, length = block_design_array(bars, need)
    ok = have & (block <= BLOCK_MAX) & (q >= 2)
    t = np.where(ok, scan[np.arange(len(scan)), np.minimum(block, BLOCK_MAX) - 1], 0.0)
    return (np.where(have, t, np.nan), np.maximum(q, 2).astype(float),
            (ok & (q >= q_min) & (length >= need)).astype(float))


SWEEP_Q = {"kappa1": (4, 6, 8), "stress0.10": (4, 6, 8, 10)}


def summarise_single(specs, rows_list, labels, kind, arrays, designs):
    """Cells of one world kind: rule x horizon x rows -> method -> rates; families per rows.

    Every method is a `COMPACT` list (see `expand`). In tuning every batch-length rule of
    `RULES` is read from the block scan as "causal_block:<rule>/<minimum batches>".
    """
    kind_name = kind if isinstance(kind, str) else "slow"
    stats_, fam, tau, scan = arrays["stats"], arrays["fam"], arrays["tau"], arrays["scan"]
    tuning = bool(scan.shape[-1])
    count = test_counts
    cells = {}
    for i, n in enumerate(specs):
        ext = n["extensions"]
        for j, rows in enumerate(rows_list):
            per_bar = n["target"]["kind"] == "forward_log_return" and n["baseline"]["kind"] == "exposure_matched"
            m = {}
            for k, name in enumerate(labels if per_bar else ["per_decision"]):
                m[name] = count(stats_[:, i, j, k, 0], stats_[:, i, j, k, 1], stats_[:, i, j, k, 2])
            if per_bar and tuning:
                for name, rule in RULES.items():
                    for q_min in SWEEP_Q.get(name, (6,)):
                        m[f"causal_block:{name}/{q_min}"] = count(*scan_stats(scan[:, i, j], tau[:, i, j],
                                                                            rule, q_min))
            cell = {"class": ext["class"], "true_null": kind_name not in ext["not_null"], "methods": m}
            if np.isfinite(tau[:, i, j, 0]).any():
                cell["weight_memory_median"] = round(float(np.nanmedian(tau[:, i, j, 0])), 1)
                cell["series_bars_median"] = int(np.nanmedian(tau[:, i, j, 1]))
            cells[f"{kind_name}|{ext['rule']}|h{n['target']['horizon']}|rows{rows}"] = cell
    families = {}
    for j, rows in enumerate(rows_list):
        for d, design in enumerate(designs):
            p = fam[:, j, d, 0]
            ok = np.isfinite(p)
            families.setdefault(f"{kind_name}|rows{rows}", {})[design] = {
                "any_false_at_0.05": rate((p[ok] <= 0.05).sum(), ok.sum()),
                "any_false_at_0.10": rate((p[ok] <= 0.10).sum(), ok.sum()),
                "mean_members": round(float(np.nanmean(fam[:, j, d, 1])), 2) if ok.any() else None,
                "median_batches": int(np.nanmedian(fam[:, j, d, 2])) if ok.any() else None}
    return cells, families


def summarise_family(out, designs):
    res = {}
    for d, design in enumerate(designs):
        x = out[:, d]
        n = len(x)
        t, q = x[:, 3].astype(float), x[:, 4].astype(int)
        has = np.isfinite(t)
        one, two = _CRIT[0.95][q], _CRIT[0.975][q]
        res[design] = {
            "any_false_at_0.05": rate((x[:, 0] <= 0.05).sum(), n), "any_false_at_0.10": rate((x[:, 0] <= 0.10).sum(), n),
            "any_true_at_0.05": rate((x[:, 1] <= 0.05).sum(), n), "any_true_at_0.10": rate((x[:, 1] <= 0.10).sum(), n),
            "pooled_at_0.05": rate((x[:, 2] <= 0.05).sum(), n), "pooled_at_0.10": rate((x[:, 2] <= 0.10).sum(), n),
            "named_test_takes_part": rate(has.sum(), n),
            "named_test_upper_5": rate((t[has] > one[has]).sum(), n),
            "named_test_two_sided_5": rate((np.abs(t[has]) > two[has]).sum(), n),
            "named_test_mean_t": round(float(t[has].mean()), 4) if has.any() else None,
            "named_test_alone": expand(test_counts(x[:, 6], np.nan_to_num(x[:, 7], nan=2.0), np.nan_to_num(x[:, 8]))),
            "median_batches": int(np.median(q)), "mean_members": round(float(x[:, 5].mean()), 2)}
    return res


def design_sweep(cells, power=None, floor=200):
    """Tuning summary per method: how many true-null cells it admits and how it behaves there.

    A cell counts when at least `floor` simulations were admitted. Worst rates are point
    estimates over those cells; `over_1.5x` counts cells whose one-sided rejection rate in
    either tail exceeds 1.5 times nominal. `power` are the cells of the planted linear effect.
    """
    groups = {"unpredictable": ("indep", "garch"), "autocorrelated": ("ar",),
              "drift": ("drift100", "drift400", "drift700", "drift1400")}
    out = {}
    names = sorted({m for c in cells.values() for m in c["methods"]} - {"per_decision"})
    for name in names:
        row = {}
        for group, kinds in groups.items():
            sel = [c["methods"][name] for key, c in cells.items()
                   if c["true_null"] and key.split("|")[0] in kinds and name in c["methods"]
                   and c["class"] not in ("linear_wf",)]
            ok = [c for c in sel if c[1] >= floor]
            if not ok:
                row[group] = {"cells": len(sel), "cells_admitted": 0}
                continue
            up, lo = np.array([c[5] / c[1] for c in ok]), np.array([c[6] / c[1] for c in ok])
            row[group] = {
                "cells": len(sel), "cells_admitted": len(ok),
                "admitted_share_of_simulations": round(sum(c[1] for c in sel) / max(1, sum(c[0] for c in sel)), 4),
                "pooled_upper_5": round(sum(c[5] for c in ok) / sum(c[1] for c in ok), 5),
                "pooled_lower_5": round(sum(c[6] for c in ok) / sum(c[1] for c in ok), 5),
                "worst_upper_5": round(float(up.max()), 4), "worst_lower_5": round(float(lo.max()), 4),
                "over_1.5x": int(((up > 1.5 * NOMINAL) | (lo > 1.5 * NOMINAL)).sum()),
                "over_1.3x": int(((up > 1.3 * NOMINAL) | (lo > 1.3 * NOMINAL)).sum()),
                "max_abs_mean_t": round(max(abs(c[2]) for c in ok), 4)}
        if power:
            sel = [(c["methods"][name], c["methods"]["fullsample_batch_t"]) for c in power.values()
                   if name in c["methods"]]
            row["power_planted_linear"] = {
                "cells": len(sel), "admitted_share_of_simulations": round(
                    sum(a[1] for a, _ in sel) / max(1, sum(a[0] for a, _ in sel)), 4),
                # unconditional: a trial that is not admitted cannot be promoted, so it counts as a miss
                "upper_5_of_usable": round(sum(a[5] for a, _ in sel) / max(1, sum(a[0] for a, _ in sel)), 4),
                "b1_upper_5_of_usable": round(sum(b[5] for _, b in sel) / max(1, sum(b[0] for _, b in sel)), 4)}
        out[name] = row
    return out


# -- acceptance criterion, admissibility matrix and tables --------------------------------------
MIN_REPORT_SIMS = 2000
BOUND = 1.5 * NOMINAL


def meets(c, min_sims=MIN_REPORT_SIMS):
    """Criterion (b) of the STAT-01 assignment for one `COMPACT` list.

    Both one-sided rejection rates have a 95% upper bound at or below 1.5 x nominal on at least
    `min_sims` admitted simulations, and the mean null t-statistic is within +-0.1.
    """
    if c[1] < min_sims or c[2] is None:
        return False
    return (E.wilson(c[5], c[1])[1] <= BOUND and E.wilson(c[6], c[1])[1] <= BOUND and abs(c[2]) <= 0.1)


def cell_status(cell, method, min_sims=MIN_REPORT_SIMS):
    """Status of one method in one cell of a size map.

    not_applicable  the rule cannot be computed in this cell (too few rows or no such feature);
    not_a_null      the rule has a real effect in this world, so the rates are not error rates;
    not_admitted    the method's predicate rejects the trial in at least 95% of simulations;
    admitted        at least `min_sims` admitted simulations and criterion (b) holds;
    failed          at least `min_sims` admitted simulations and criterion (b) does not hold;
    incomplete      the predicate admits some trials but fewer than `min_sims` simulations.
    """
    c = cell["methods"].get(method)
    if c is None or c[0] == 0:
        return "not_applicable"
    if not cell["true_null"]:
        return "not_a_null"
    if c[1] < 0.05 * c[0]:
        return "not_admitted"
    if c[1] < min_sims:
        return "incomplete"
    return "admitted" if meets(c, min_sims) else "failed"


def _family_ok(d):
    return d["any_false_at_0.05"]["ci95"][1] <= 0.075 and d["any_false_at_0.10"]["ci95"][1] <= 0.15


def family_cells(report):
    """Family cells of a report: section | world | family -> design -> status and rates.

    A family test is `admitted` if both any-false rates are within their bounds on at least
    MIN_REPORT_SIMS simulations (`incomplete` below that number, `failed` otherwise). Members
    whose own statistic is not admitted are zero columns in the adopted design, so the rate is
    over every simulation. `named_single_test` is the one member named in advance, judged on its
    own like a cell of the map.
    """
    out = {}
    for section in ("probe_b", "family_null"):
        sec = report.get(section) or {}
        items = [(f"{w}|{fam}", v) for w, fams in sec.items() for fam, v in fams.items()] if section == "probe_b" \
            else [(f"{w}|grid", v) for w, v in sec.items()]
        for key, v in items:
            entry = {"seeds": [v["first_seed"], v["last_seed"]], "simulations": v["sims"], "designs": {}}
            for design, d in v["designs"].items():
                status = "incomplete" if v["sims"] < MIN_REPORT_SIMS else "admitted" if _family_ok(d) else "failed"
                if design != "causal_block" and status == "admitted":
                    status = "meets_criterion_not_adopted"
                own = d["named_test_alone"]
                if "reject_upper_5" not in own or own["admitted"] < 0.05 * own["usable"]:
                    single = "not_admitted"
                else:
                    c = [own[k] for k in COMPACT[:5]] + [own[k]["k"] for k in ("reject_upper_5", "reject_lower_5",
                                                                              "reject_two_sided_5")]
                    single = "incomplete" if c[1] < MIN_REPORT_SIMS else "admitted" if meets(c) else "failed"
                    if design != "causal_block" and single == "admitted":
                        single = "meets_criterion_not_adopted"
                entry["designs"][design] = {
                    "status": status, "any_false_at_0.05": d["any_false_at_0.05"],
                    "any_false_at_0.10": d["any_false_at_0.10"], "mean_members": d["mean_members"],
                    "median_batches": d["median_batches"], "named_single_test": {"status": single, **own}}
            out[f"{section}|{key}"] = entry
    return out


def admissibility(report):
    """The matrix cell -> method -> status, rates, simulations, seeds, from a `report` suite.

    A cell is world | rule | horizon | rows. `family_any_false` is the family test of the same
    world and rows over the rules of the map that are true nulls there. A cell of the adopted
    method is admitted only if its own rates and that family rate meet the criterion. A cell on
    the per-decision path has no adopted statistic: `causal_block` is `not_admitted` there by
    the first two predicates. `families` holds the family cells (probe B, null worlds).
    """
    out = {"format": "btc-lab/stat01-admissibility/1", "source_suite": report["suite"],
           "code_sha256": report["code_sha256"], "design": report["design"], "nominal": NOMINAL,
           "criterion": {"upper_bound_95_at_most": BOUND, "abs_mean_t_at_most": 0.1,
                         "min_admitted_simulations": MIN_REPORT_SIMS,
                         "family_any_false_upper_bound_at_most": {"0.05": 0.075, "0.10": 0.15}},
           "predicate": {"adopted_method": "causal_block",
                         "engine_evaluable": ["target.kind == forward_log_return", "baseline.kind == exposure_matched",
                                              "signal.kind in (feature, product)",
                                              "batches of lab.inference.batch_need(weight memory) bars: "
                                              f"at least {report['design']['Q_MIN']} (single test), "
                                              f"{report['design']['Q_FAMILY']} (family member)"]},
           "cells": {}}
    counts = {}
    for section in ("stress_map", "probe_a"):
        sec = report.get(section)
        if not sec:
            continue
        fams = sec.get("families", {})
        for key, cell in sec["cells"].items():
            world, _, _, rows = key.split("|")
            fam = fams.get(f"{world}|{rows}", {})
            entry = {"class": cell["class"], "true_null": cell["true_null"], "section": section,
                     "seeds": [sec["seeds"]["first_seed"], sec["seeds"]["last_seed"]], "methods": {}}
            for method, c in cell["methods"].items():
                status = cell_status(cell, method)
                f = fam.get({"fullsample_batch_t": "present", "causal_block": "causal_block"}.get(method))
                if status == "admitted" and f is not None:
                    ok = (f["any_false_at_0.05"]["ci95"][1] <= 0.075 and f["any_false_at_0.10"]["ci95"][1] <= 0.15)
                    status = status if ok else "failed"
                if method != "causal_block" and status == "admitted":
                    status = "meets_criterion_not_adopted"
                entry["methods"][method] = {"status": status, **expand(c)}
                if f is not None:
                    entry["methods"][method]["family_any_false"] = {k: f[k] for k in ("any_false_at_0.05",
                                                                                     "any_false_at_0.10")}
                counts.setdefault(method, {}).setdefault(status, 0)
                counts[method][status] += 1
            if "per_decision" in entry["methods"] and entry["methods"]["per_decision"]["status"] != "not_applicable":
                status = "not_admitted" if cell["true_null"] else "not_a_null"
                entry["methods"]["causal_block"] = {"status": status, "predicate": "per-decision path"}
                counts.setdefault("causal_block", {}).setdefault(status, 0)
                counts["causal_block"][status] += 1
            out["cells"][key] = entry
    out["status_counts"] = counts
    out["families"] = family_cells(report)
    out["family_status_counts"] = {}
    for entry in out["families"].values():
        for design, d in entry["designs"].items():
            c = out["family_status_counts"].setdefault(design, {})
            c[d["status"]] = c.get(d["status"], 0) + 1
    return out


def _fmt(c):
    if c is None or c[0] == 0:
        return "—"
    if c[2] is None:
        return f"0/{c[0]}"
    share = "" if c[1] == c[0] else f" [{100 * c[1] / c[0]:.0f}%]"
    return f"{100 * c[5] / c[1]:.1f} / {100 * c[6] / c[1]:.1f} ({c[2]:+.2f}){share}"


def tables(report, method, section="stress_map"):
    """Markdown tables of one method: per world, rule x horizon against rows.

    Entry: rejected as favourable % / as unfavourable % (mean t) at a one-sided nominal 5%, over
    the admitted simulations; [x%] is the share admitted when it is not all; `*` marks a cell in
    which the rule is not a true null; `—` a cell that cannot be computed.
    """
    sec = report[section]
    lines = []
    worlds_ = sorted({k.split("|")[0] for k in sec["cells"]}, key=lambda w: (SW.NULLS + ("null_iid", "null_garch", "linear")).index(w))
    rows_ = sorted({int(k.split("|")[3].split("rows")[1].split("|")[0]) for k in sec["cells"]})
    suffix = sorted({k.split("|", 4)[4] if k.count("|") > 3 else "" for k in sec["cells"]})
    for world in worlds_:
        for suf in suffix:
            lines += ["", f"**{world}{' ' + suf if suf else ''}** — `{method}`, {sec['seeds']['sims']} simulations "
                          f"per cell, seeds {sec['seeds']['first_seed']}–{sec['seeds']['last_seed']}", "",
                      "| Rule | Horizon | " + " | ".join(f"{r} rows" for r in rows_) + " |",
                      "|---|---|" + "---|" * len(rows_)]
            seen = []
            for key in sec["cells"]:
                w, rule, h = key.split("|")[:3]
                if w == world and (rule, h) not in seen:
                    seen.append((rule, h))
            for rule, h in seen:
                cols = []
                for r in rows_:
                    key = f"{world}|{rule}|{h}|rows{r}" + (f"|{suf}" if suf else "")
                    cell = sec["cells"].get(key)
                    c = cell and cell["methods"].get(method if "per_decision" not in cell["methods"] else "per_decision")
                    cols.append(_fmt(c) + ("" if cell is None or cell["true_null"] else " *"))
                lines.append(f"| {rule} | {h[1:]} | " + " | ".join(cols) + " |")
    return "\n".join(lines) + "\n"


def summary(report, method, section="stress_map", min_sims=MIN_REPORT_SIMS):
    """Markdown: per feature class and kind of world, how many true-null cells meet criterion (b)."""
    groups = (("unpredictable returns", ("indep", "garch", "null_iid", "null_garch")), ("autocorrelated", ("ar",)),
              ("drift regimes 100–400", ("drift100", "drift400")), ("drift regimes 700–1400", ("drift700", "drift1400")))
    cells = report[section]["cells"]
    classes = []
    for c in cells.values():
        if c["class"] not in classes:
            classes.append(c["class"])
    lines = ["| Feature class | " + " | ".join(g for g, _ in groups) + " |", "|---|" + "---|" * len(groups)]
    for cls in classes:
        cols = []
        for _, kinds in groups:
            sel = [c for k, c in cells.items() if c["class"] == cls and k.split("|")[0] in kinds]
            sel = [(c, c["methods"].get(method) or c["methods"].get("per_decision")) for c in sel]
            null = [(c, m) for c, m in sel if c["true_null"] and m and m[0]]
            if not null:
                cols.append("not a null" if sel and any(m and m[0] for _, m in sel) else "—")
                continue
            judged = [m for _, m in null if m[1] >= min_sims]
            good = sum(meets(m, min_sims) for m in judged)
            worst = max((max(m[5], m[6]) / m[1] for m in judged), default=float("nan"))
            cols.append(f"{good}/{len(judged)} of {len(null)}; worst tail {100 * worst:.1f}%" if judged
                        else f"0/0 of {len(null)}")
        lines.append(f"| {cls} | " + " | ".join(cols) + " |")
    return "\n".join(lines) + "\n"


# -- analytic bound for the batch t-test ------------------------------------------------------------
def t_test_worst_case(alpha=NOMINAL, qs=range(4, 41)):
    """Largest one-sided size of the t-test on q independent Gaussian batch means of unequal variance.

    Over configurations with k batches of equal variance and q - k of zero variance the size is
    P(t_{k-1} > sqrt(c^2 q (k-1) / (k (q-1+c^2) - c^2 q))), with c the nominal critical value.
    These are the extremal configurations of Bakirov and Szekely (2005) as used by Ibragimov and
    Mueller (2010); that they are extremal is taken from the literature, not proved here, and is
    checked below against random variance profiles.
    """
    table = {}
    for q in qs:
        c = float(stats.t.ppf(1 - alpha, q - 1))
        best, arg = 0.0, None
        for k in range(2, q + 1):
            den = k * (q - 1 + c * c) - c * c * q
            size = float(stats.t.sf(math.sqrt(c * c * q * (k - 1) / den), k - 1)) if den > 0 else 0.0
            if size > best:
                best, arg = size, k
        table[str(q)] = {"critical": round(c, 4), "worst_size": round(best, 5), "worst_k": arg}
    return table


def t_test_random_check(alpha=NOMINAL, qs=(4, 8, 16, 40), profiles=40, draws=100_000, seed=0):
    """Monte Carlo size under random variance profiles; none should exceed the analytic worst case."""
    rng = np.random.default_rng([SW.NAMESPACE, 99, seed])
    out = {}
    for q in qs:
        c = stats.t.ppf(1 - alpha, q - 1)
        worst = 0.0
        for _ in range(profiles):
            scale = np.exp(rng.uniform(0.5, 6.0) * rng.standard_normal(q))
            x = rng.standard_normal((draws, q)) * scale
            t = x.mean(axis=1) / (x.std(axis=1, ddof=1) / math.sqrt(q))
            worst = max(worst, float((t > c).mean()))
        out[str(q)] = {"largest_simulated_size": round(worst, 5), "profiles": profiles, "draws": draws,
                       "mc_se": round(math.sqrt(alpha * (1 - alpha) / draws), 5)}
    return out



# -- suites -----------------------------------------------------------------------------------------
def code_sha256():
    """Hash of the files that produce these numbers (CRLF-insensitive)."""
    here = Path(__file__).resolve().parent
    names = ("inference.py", "stress_worlds.py", "sizemap.py", "evaluate.py", "engine.py", "worlds.py",
             "features.py", "spec.py")
    return sha256_hex("".join(f"{n}:{P._file_hash(here / n)}\n" for n in names).encode())


def _chunks(first, count, size):
    return [list(range(a, min(first + count, a + size))) for a in range(first, first + count, size)]


class Runner:
    def __init__(self, suite, workers, scale, work):
        self.suite, self.workers, self.scale = suite, workers, scale
        self.mode = "report" if suite == "check" else suite
        self.seed_set = "report" if suite == "report" else "tune"
        self.work = Path(work) / suite
        self.work.mkdir(parents=True, exist_ok=True)
        self.pool = ProcessPoolExecutor(workers) if workers > 1 else None
        self.log = []

    def sims(self, n):
        return max(20, int(round(n * self.scale)))

    def map(self, fn, tasks):
        if self.pool is None:
            return [fn(t) for t in tasks]
        return list(self.pool.map(fn, tasks))

    def cached(self, name, build):
        """Finished cells are kept on disk so an interrupted suite resumes where it stopped."""
        path = self.work / f"{name}.npz"
        if path.exists():
            with np.load(path) as z:
                return {k: z[k] for k in z.files}
        t0 = time.time()
        arrays = build()
        np.savez_compressed(path, **arrays)
        self.log.append((name, round(time.time() - t0, 1)))
        print(f"  {name}: {time.time() - t0:.0f} s", flush=True)
        return arrays

    def single(self, section, source, kind, beta, specset, rows_list, n_total, sims, with_family, chunk=20):
        first = SEEDS["stress" if source == "stress" else "lab"][self.seed_set]
        name = f"{section}__{kind if isinstance(kind, str) else '_'.join(map(str, kind))}__b{beta:g}"

        def build():
            tasks = [(source, kind, seeds, beta, self.mode, specset, rows_list, n_total, with_family)
                     for seeds in _chunks(first, sims, chunk)]
            parts = self.map(single_chunk, tasks)
            return {k: np.concatenate([p[i] for p in parts]) for i, k in enumerate(("stats", "tau", "fam", "scan"))}
        arrays = self.cached(name, build)
        labels = [m[0] for m in methods(self.mode)]
        designs = MAP_DESIGNS[self.mode] if with_family else ()
        cells, families = summarise_single(SPECSETS[specset](), rows_list, labels, kind, arrays, designs)
        return cells, families, {"first_seed": first, "last_seed": first + sims - 1, "sims": sims}

    def family(self, section, source, kind, beta, family, rows, n_total, sims, chunk=10):
        first = SEEDS["lab"][self.seed_set]
        name = f"{section}__{family}__{kind if isinstance(kind, str) else '_'.join(map(str, kind))}__b{beta:g}__r{rows}"

        def build():
            tasks = [(source, kind, seeds, beta, self.mode, family, rows, n_total)
                     for seeds in _chunks(first, sims, chunk)]
            return {"fam": np.concatenate(self.map(family_chunk, tasks))}
        out = summarise_family(self.cached(name, build)["fam"], FAMILY_DESIGNS[self.mode])
        return {"designs": out, "first_seed": first, "last_seed": first + sims - 1, "sims": sims}


PROBE_B = ((2500, 100, 0.003, 0.9), (2500, 400, 0.003, 0.98), (2500, 400, 0.003, 0.995),
           (2500, 700, 0.003, 0.995), (2500, 700, 0.003, 0.999), (2500, 700, 0.0, 0.999),
           (4000, 700, 0.003, 0.995))
# Simulations per cell at scale 1: (stress map, probe A cells, single-test power, probe B
# families, family on null worlds, family power, dense effects).
PLAN = {"present": (1000, 0, 500, 0, 0, 0, 0),
        "tune": (600, 600, 300, 300, 600, 300, 300),
        "report": (3000, 2000, 1000, 2000, 3000, 600, 600),
        "check": (300, 300, 200, 100, 300, 100, 100)}
# The order of the report sections puts the acceptance cells first (stress map, probes A and B).


def run(suite, workers=2, scale=1.0, work="data/stat01/work", sections=None, partial=None):
    """Run a suite. `partial`: path rewritten after every section, so that a long run leaves a
    usable file behind if it is interrupted."""
    started = time.time()

    def save():
        if partial:
            Path(partial).write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n",
                                     encoding="utf-8", newline="\n")
    report = {"sizemap": FORMAT, "suite": suite, "code_sha256": code_sha256(),
              "compute_fingerprint": P.compute_fingerprint(), "nominal": NOMINAL, "sign_flips": FLIPS,
              "seed_ranges": SEEDS, "seed_set": "report" if suite == "report" else "tune",
              "design": {"RULE": list(I.RULE), "Q_MIN": I.Q_MIN, "Q_FAMILY": I.Q_FAMILY,
                         "RESPONSE_LAGS": I.RESPONSE_LAGS, "RESPONSE_CORR": I.RESPONSE_CORR},
              "worlds": {"stress": f"lab.stress_worlds/{SW.VERSION}", "lab": f"lab.worlds/{worlds.VERSION}"}}
    report["t_test_one_sided_bound"] = {"analytic": t_test_worst_case(), "random_profiles": t_test_random_check()}
    if suite == "bound":
        return report
    report["compact_fields"] = list(COMPACT)
    r = Runner(suite, workers, scale, work)
    n_map, n_a, n_pow, n_b, n_fam, n_fpow, n_dense = (r.sims(x) if x else 0 for x in PLAN[suite])
    want = lambda s: sections is None or s in sections
    if want("stress_map"):
        sec = {"cells": {}, "families": {}, "seeds": None, "methods": [m[0] for m in methods(r.mode)]}
        for kind in SW.NULLS:
            cells, fams, seeds = r.single("stress_map", "stress", kind, 0.0, "stress", ROWS, max(ROWS), n_map, True)
            sec["cells"].update(cells)
            sec["families"].update(fams)
            sec["seeds"] = seeds
        report["stress_map"] = sec
        save()
    if want("probe_a") and n_a:
        sec = {"cells": {}, "seeds": None}
        for kind in ("null_iid", "null_garch"):
            cells, _, seeds = r.single("probe_a", "lab", kind, 0.0, "price", (700, 1200, 2500), 3200, n_a, False)
            sec["cells"].update(cells)
            sec["seeds"] = seeds
        report["probe_a"] = sec
        save()
    if want("single_power") and n_pow:
        sec = {"cells": {}, "seeds": None}
        for beta in (0.06, 0.12):
            cells, _, seeds = r.single("single_power", "lab", "linear", beta, "power", ROWS, max(ROWS), n_pow, False)
            sec["cells"].update({f"{k}|beta{beta:g}": v for k, v in cells.items()})
            sec["seeds"] = seeds
        report["single_power"] = sec
    if want("probe_b") and n_b:
        sec = {}
        for rows, regime, drift, rho in PROBE_B:
            key = f"rows{rows}_regime{regime}_drift{drift}_rho{rho}"
            sec[key] = {fam: r.family("probe_b", "slow", (regime, drift, rho), 0.0, fam, rows, rows, n_b)
                        for fam in ("grid", "level")}
        report["probe_b"] = sec
        save()
    if want("family_null") and n_fam:
        report["family_null"] = {kind: r.family("family_null", "lab", kind, 0.0, "grid", B.N_EXPLORE, B.N_TOTAL, n_fam)
                                 for kind in B.NULLS}
    if want("family_power") and n_fpow:
        kinds = B.EFFECTS if r.mode == "report" else ("linear", "threshold", "regime")
        save()
        report["family_power"] = {f"{kind}@{beta:g}": r.family("family_power", "lab", kind, beta, "grid", B.N_EXPLORE,
                                                             B.N_TOTAL, n_fpow)
                                  for kind in kinds for beta in (0.06, 0.12)}
        save()
    if want("dense") and n_dense:
        report["dense"] = {f"dense@{beta:g}": r.family("dense", "stress", "dense", beta, "grid", B.N_EXPLORE,
                                                      B.N_TOTAL, n_dense) for beta in (0.06, 0.12)}
    if suite == "tune" and "stress_map" in report:
        report["design_sweep"] = design_sweep(report["stress_map"]["cells"],
                                              report.get("single_power", {}).get("cells"))
    if r.pool is not None:
        r.pool.shutdown()
    report["elapsed_s"] = round(time.time() - started, 1)
    report["timing"] = r.log
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.sizemap", description=__doc__.split("\n")[0])
    ap.add_argument("--suite", choices=("present", "tune", "report", "check", "bound"))
    ap.add_argument("--out", help="write the JSON report here")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--scale", type=float, default=1.0, help="multiplies every simulation count (min 20)")
    ap.add_argument("--work", default="data/stat01/work", help="local directory for resumable cell results")
    ap.add_argument("--sections", nargs="*", help="run only these sections")
    ap.add_argument("--admissibility", metavar="REPORT", help="write the admissibility matrix of a saved report")
    ap.add_argument("--tables", metavar="REPORT", help="print markdown tables of a saved report")
    ap.add_argument("--method", default="causal_block", help="method shown by --tables")
    ap.add_argument("--section", default="stress_map", help="section shown by --tables")
    a = ap.parse_args(argv)
    if a.tables:
        saved = json.loads(Path(a.tables).read_text(encoding="utf-8"))
        min_sims = MIN_REPORT_SIMS if saved["suite"] == "report" else saved[a.section]["seeds"]["sims"]
        text = summary(saved, a.method, a.section, min_sims) + tables(saved, a.method, a.section)
    elif a.admissibility:
        text = json.dumps(admissibility(json.loads(Path(a.admissibility).read_text(encoding="utf-8"))),
                          sort_keys=True, separators=(",", ":")) + "\n"
    elif a.suite:
        text = json.dumps(run(a.suite, a.workers, a.scale, a.work, a.sections,
                              a.out and a.out + ".partial"), sort_keys=True, separators=(",", ":")) + "\n"
    else:
        ap.error("one of --suite, --admissibility, --tables is required")
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text, encoding="utf-8", newline="\n")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
