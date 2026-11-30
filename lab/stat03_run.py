"""Runs of STAT-03: baseline reproduction, tuning, smoke and reporting suites, assessment.

    python -m lab.stat03_run --baseline --out docs/lab/results/stat03/baseline.json
    python -m lab.stat03_run --suite tune   --out docs/lab/results/stat03/tuning.json
    python -m lab.stat03_run --suite smoke  --out data/stat-03/work/smoke.json      # test seeds only
    python -m lab.stat03_run --suite report --out docs/lab/results/stat03/report.json
    python -m lab.stat03_run --assess docs/lab/results/stat03/report.json

A suite is the list of units of `plan(suite)`: one world of one section each. Every section has
its own block of seeds inside the range of the suite (docs/lab/results/stat03/SEEDS.md); the
units, their worlds, rules, methods and simulation counts are fixed in `SECTIONS`, `CELLS` and
`TOURNAMENT`. A finished unit is kept in `--work` and reused, and the result file is rewritten
after every unit, so an interrupted run leaves a usable partial file and resumes. `--assess`
rebuilds `measurements.json` (ICD-G) and the criterion table from a result file; nothing is
simulated there.

`--baseline` evaluates sections of the STAT-02 tuning suite with the frozen STAT-02 code and
compares every cell with the committed tuning file. It uses spent STAT-02 tuning seeds, decides
nothing and draws no seed of namespace 124.
"""
import argparse
import json
import multiprocessing
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import engine as G
from . import evaluate as E
from . import inference as I
from . import markets as M
from . import policy as P
from . import sizemap as SZ
from . import stat02 as S2
from . import stat02_run as R2
from . import stat03 as S3
from .canonical import sha256_hex

FORMAT = "btc-lab/stat03/1"
SCHEMA = "btc-lab/measurement/1"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = ROOT / "docs" / "lab" / "results"
CODE_PATH = ("stat03.py", "stat03_engine.py", "stat03_run.py", "stat03_worlds.py", "stat02.py", "stat02_run.py",
             "stat02_worlds.py", "stat02_engine.py", "inference.py", "evaluate.py", "engine.py", "features.py",
             "spec.py", "sizemap.py", "stress_worlds.py", "worlds.py", "tournament.py", "markets/b1_reference.py",
             "markets/process.py", "markets/traps.py", "markets/families.py", "markets/effects.py")
BASELINE_SECTIONS = ("map_market", "power", "flip_lab")       # SEEDS.md section 3
BASELINE_FILE = RESULTS / "stat02" / "tuning_v1.json"
REDEFINED = ("methods.flip.sum_q",)                            # see `baseline`
MIN_ROWS = S3.MIN_ROWS            # fewer valid decisions than this: the trial is not eligible
NOMINAL = 0.05
FLIPS = 999                       # sign patterns of a family test in a measurement, as in STAT-02
COUNTS = ("seen", "eligible", "upper", "lower", "two_sided", "sum_t", "sum_t2", "sum_tau", "seconds", "paths")
FAMILY_COUNTS = ("seen", "eligible", "any_false_05", "any_false_10", "any_true_05", "any_true_10",
                 "admitted_members", "true_members", "false_members", "seconds")


def code_sha256():
    return sha256_hex("".join(f"{p}:{P._file_hash(HERE / p)}\n" for p in CODE_PATH).encode())


def _pool(workers):
    if workers <= 1:
        return None
    return ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn"))


# -- worlds -------------------------------------------------------------------------------------------
def world(source, kind, seed, beta=0.0, n_total=4000):
    """(Dataset, truth) of in-namespace seed `seed`. Generators of other tasks get
    `lab.stat03.world_seed(seed)`; worlds of this task draw from [124, stream, seed]."""
    if source == "stat03":
        from . import stat03_worlds as W3
        return W3.make(kind, seed, n_total)
    return R2.world(source, kind, S3.world_seed(seed), beta, n_total)


# Columns whose truth is known from the generator: does the column follow returns? A column of
# the stress worlds, of the worlds of STAT-02 and of the BENCH-01 market either is built from the
# return shocks or the price (responsive) or is drawn independently of them (exogenous).
_TRUTH = {
    "stress": {**{k: "exogenous" for k in ("x50", "x90", "x98", "x995", "x999", "state")},
               **{k: "responsive" for k in ("fb90", "fb98", "fb995", "val", "vol")}},
    "weak": {f"w{d}_{r}": "responsive" for d in (5, 10, 20, 40) for r in ("90", "98", "995")},
    "endo": {"lag3": "responsive", "lag10": "responsive", "cum": "responsive", "absr": "responsive",
             "ma200": "responsive", "x90": "exogenous"},
    "market": {**{k: "exogenous" for k in ("slow", "macro", "macro_r1", "late", "brk", "event")},
               **{k: "responsive" for k in ("flow", "lev", "val", "rvol", "regime")}},
}


def column_truth(source, kind):
    """column -> "exogenous" | "responsive" for a world, as far as its generator says."""
    if source == "stat03":
        from . import stat03_worlds as W3
        return {k: v["class"] for k, v in W3.make(kind, 0, 400)[1]["columns"].items()}   # names and truth only
    if source == "stress":
        return _TRUTH["stress"]
    if source == "stat02":
        return _TRUTH[kind]
    if source == "market":
        return _TRUTH["market"]
    if source == "lab":                    # lab.worlds: a feature that shares the return shock responds;
        from . import worlds as W1         # f5 follows the conditional variance wherever there is one
        cfg = W1.KINDS[kind]
        hit = cfg.get("feedback", ())
        out = {f"f{i}": "responsive" if i < len(hit) and hit[i] else "exogenous" for i in range(5)}
        out["f5"] = "responsive" if cfg.get("garch", True) else "exogenous"
        return out
    return {}


def class_true(n, columns):
    """Class of a rule from the truth of the world, or None where a column's truth is unknown."""
    from .spec import used_features
    used = used_features(n)
    src = [f["source"] for f in n["features"] if f["name"] in used]
    target = n["target"]["source"]
    if src and all(s == target for s in src):
        return "price_path"
    kinds = ["responsive" if s == target else columns.get(s) for s in src]
    if any(k is None for k in kinds):
        return None
    return "responsive" if "responsive" in kinds else "exogenous"


# -- rules --------------------------------------------------------------------------------------------
_SPECS = {}
RESP_HORIZONS = (7, 28, 90)
BATCH_CLASSES = ("exogenous_level", "exogenous_z90", "feedback_level", "feedback_z90", "price_value_ratio",
                 "volatility_latent", "conditional")      # rule classes of the stress map that read a column


def _resp_specs():
    """Rules of the worlds `resp` and `respa`: every column raw and as a 90-bar z-score, and one
    rule on an exogenous column that is evaluated only while the 0/1 column `gate` is on."""
    from .spec import normalize
    cols = [c for c in column_truth("stat03", "resp") if c != "gate"]
    out = R2._column_specs(cols, RESP_HORIZONS)
    for h in RESP_HORIZONS:
        n = normalize(SZ._spec(f"e90_z90_in_gate h{h}",
                               [{"name": "x", "source": "e90", "transforms": [{"op": "zscore", "w": 90}]},
                                {"name": "c", "source": "gate", "transforms": []}],
                               {"kind": "feature", "feature": "x"}, SZ._threshold(">", 0.0), h, "stat03", ["e90"],
                               {"feature": "c", "op": ">", "value": 0.5}))
        n["extensions"] = {"rule": "e90_z90_in_gate", "class": "gate", "not_null": []}
        out.append(n)
    return out


def specs_of(name):
    """Specs of a rule set.

    A name of `lab.stat02_run.specset`; "resp", the response panel of `lab.stat03_worlds`;
    "columns", the rules of the stress map that read a column (the batch statistic);
    "market_columns" / "market_price", the rules of the BENCH-01 class family that read a column
    / the price; or (name, rules, horizons) for the listed rules and horizons of a set (None
    keeps all).
    """
    if name not in _SPECS:
        if name == "resp":
            _SPECS[name] = _resp_specs()
        elif name == "columns":
            _SPECS[name] = [n for n in R2.specset("stress") if n["extensions"]["class"] in BATCH_CLASSES]
        elif name in ("market_columns", "market_price"):
            price = name == "market_price"
            _SPECS[name] = [n for n in R2.specset("market") if (class_true(n, {}) == "price_path") == price]
        elif isinstance(name, str):
            return R2.specset(name)
        else:
            base, rules, horizons = name
            _SPECS[name] = [n for n in specs_of(base)
                            if (rules is None or n["extensions"]["rule"] in rules)
                            and (horizons is None or n["target"]["horizon"] in horizons)]
    return _SPECS[name]


# -- single tests -------------------------------------------------------------------------------------
def _from_t(t, q, eligible, reasons=()):
    up, lo = S2.one_sided(t, q) if q >= 2 else (1.0, 1.0)
    return {"t": t, "p_upper": up, "p_lower": lo, "p_two": min(1.0, 2.0 * min(up, lo)),
            "eligible": bool(eligible) and q >= 2, "reasons": list(reasons), "q": q}


def _m_b1(c):
    r = I.fullsample_batch_t(c["tr"])
    return _from_t(r["t"], r["q"], True)


def _m_cbt(c):
    r = I.causal_batch_t(c["tr"])
    return _from_t(r["t"], r["q"], True)


def _m_i1(c):
    r = I.causal_block(c["tr"])
    return _from_t(r["t"], r["q"], r["admitted"], r["reasons"])


def _m_s2(c):
    r = S2.block_test(c["tr"], c["cls2"])
    return _from_t(r["t"], r["q"], r["eligible"], r["reasons"])


def _m_s3(c):
    return S3.batch_test(c["tr"])


def _m_clock(**kw):
    def fn(c):
        return S3.clock_test(c["tr"], **kw)
    return fn


def _m_scaled(**kw):
    def fn(c):
        return S3.scaled_test(c["tr"], **kw)
    return fn


def _any(fn):
    """The statistic of `fn` counted as eligible whenever two batches exist."""
    def run(c):
        r = fn(c)
        return dict(r, eligible=r.get("q", 2) >= 2 and not S2.path_reasons(c["tr"]))
    return run


# label -> fn(context) -> {"t", "p_upper", "p_lower", "p_two", "eligible", "reasons"}. The context
# holds the spec `n`, the trial `tr`, its class by this task (`cls`) and by STAT-02 (`cls2`).
#   s3     the candidate (lab.stat03.batch_test)
#   b1     frozen B1 reference; i1 the STAT-01 statistic as integrated; s2 the frozen STAT-02 candidate
#   cbt    causal centring with the batches of B1 (diagnostic)
# Every other label is an alternative that was measured on tuning seeds and not adopted.
METHODS = {"s3": _m_s3, "b1": _m_b1, "cbt": _m_cbt, "i1": _m_i1, "s2": _m_s2,
           "vc": _m_clock(), "vcw": _m_clock(vol=False),
           "sgn": _m_scaled(mode="sign"), "sgnw": _m_scaled(mode="sign", vol=False),
           "nrm": _m_scaled(mode="norm"), "rawv": _m_scaled(mode="raw"),
           "nrm97": _m_scaled(mode="norm", lam_w=0.97), "nrm90": _m_scaled(mode="norm", lam_w=0.90),
           "nrmw": _m_scaled(mode="norm", vol=False),
           "sgnc": _m_scaled(mode="sign", centre=True), "nrmc": _m_scaled(mode="norm", centre=True),
           "nrm90c": _m_scaled(mode="norm", lam_w=0.90, centre=True),
           "nrm80c": _m_scaled(mode="norm", lam_w=0.80, centre=True),
           "nrm95c": _m_scaled(mode="norm", lam_w=0.95, centre=True),
           "nrm90wc": _m_scaled(mode="norm", lam_w=0.90, vol=False, centre=True),
           "rawc": _m_scaled(mode="raw", centre=True),
           # the candidate's weights with fewer batches required (two, three, four instead of six)
           "s3q2": _m_scaled(q_min=2, **S3.WEIGHTS), "s3q3": _m_scaled(q_min=3, **S3.WEIGHTS),
           "s3q4": _m_scaled(q_min=4, **S3.WEIGHTS),
           "sgnz": _m_scaled(mode="sign", alloc="zero_sum"), "rawz": _m_scaled(mode="raw", vol=False, alloc="zero_sum"),
           # the same statistics whatever the number of batches (two are enough): selection by eligibility
           "s2any": _any(_m_s2), "sgnany": _any(_m_scaled(mode="sign")), "nrmany": _any(_m_scaled(mode="norm"))}
OWN_CLASS = ("s2", "s2any", "s2flip")     # labels of the STAT-02 candidate: recorded under its own class


def _reason(text):
    """A dropped simulation is counted under the part of its reason before the first colon."""
    return text.split(":", 1)[0].strip() if text else "not eligible"


def _add(out, key, values=None, reason=None, seconds=0.0, paths=0.0):
    rec = out.setdefault(key, [0.0] * len(COUNTS) + [{}])
    rec[0] += 1
    rec[COUNTS.index("seconds")] += seconds
    rec[COUNTS.index("paths")] += paths
    if values is not None:
        for i, v in enumerate(values):
            rec[1 + i] += v
    else:
        rec[-1][reason] = rec[-1].get(reason, 0) + 1


def _score(r, tau):
    t = r["t"]
    return (1.0, r["p_upper"] <= NOMINAL, r["p_lower"] <= NOMINAL, r["p_two"] <= NOMINAL, t, t * t, tau)


def _unusable(tr):
    if not tr.additive:
        return "path"
    if not tr.usable:
        return "no usable rows"
    if tr.rows < MIN_ROWS:
        return f"fewer than {MIN_ROWS} valid decisions"
    return None


def _classes(n, s, raw, basis):
    """(class by this task, class by STAT-02) of one rule on one dataset."""
    cls = S3.classify(n, s, raw, basis)
    seen_by_scan = cls["class"] == "responsive" and cls.get("stage") == "scan"
    return cls, ({"class": "exogenous", "quiet": False} if seen_by_scan else cls)


def single_chunk(task):
    """Single tests of one rule set on a chunk of worlds.

    Returns {(spec index, rows, method, assigned class): [COUNTS..., {reason: dropped}]}. Every
    simulation of a spec is `seen` under the class it was assigned in that simulation (the class
    of STAT-02 for the labels of that candidate); it is `eligible` if the method computed its
    statistic, and otherwise counted under one reason.
    """
    source, kind, seeds, beta, name, rows_list, n_total, methods = task
    specs = specs_of(name)
    out = {}
    for seed in seeds:
        ds, _ = world(source, kind, seed, beta, n_total)
        cache = {}
        full = [G.compute(n, ds, cache=cache) for n in specs]
        raw = [S2.sources(n, ds) for n in specs]
        for rows in rows_list:
            bases = {}
            for i, n in enumerate(specs):
                s = SZ.head_series(n, full[i], rows)
                tr = I.Trial(n, s)
                target = n["target"]["source"]
                if target not in bases:
                    bases[target] = S3.response_basis(s["r"])
                cls, cls2 = _classes(n, s, [x[:rows] for x in raw[i]], bases[target])
                why = _unusable(tr)
                ctx = {"n": n, "tr": tr, "cls": cls, "cls2": cls2}
                for label in methods:
                    key = (i, rows, label, (cls2 if label in OWN_CLASS else cls)["class"])
                    if why is not None:
                        _add(out, key, reason=why)
                        continue
                    t0 = time.perf_counter()
                    r = METHODS[label](ctx)
                    dt = time.perf_counter() - t0
                    if r["eligible"]:
                        _add(out, key, _score(r, tr.tau()), seconds=dt)
                    else:
                        _add(out, key, reason=_reason(r["reasons"][0] if r["reasons"] else ""), seconds=dt)
    return out


# -- recursive tests of price-path rules ----------------------------------------------------------------
# label -> (scheme of lab.stat03.random_steps, statistic). `s3` is the candidate; the others are
# alternatives measured on tuning seeds.
RECURSIVE = {"s3": (None, None),
             "rf": ("flip", S3.bar_stat), "rm": ("mammen", S3.bar_stat), "rp": ("perm", S3.bar_stat),
             "rb": ("block", S3.bar_stat), "rg": ("gjr", S3.bar_stat),
             "rfs": ("flip", S3.scaled_stat()), "rps": ("perm", S3.scaled_stat()),
             "rgs": ("gjr", S3.scaled_stat()), "rbs": ("block", S3.scaled_stat()),
             "rms": ("mammen", S3.scaled_stat()),
             "rss": ("sflip", S3.scaled_stat()), "rls": ("lflip", S3.scaled_stat())}


def recursive_chunk(task):
    """Tests of price-path rules on a chunk of worlds: the result of `single_chunk`.

    Labels of RECURSIVE are randomisation tests of this task (`lab.stat03.recursive_test`);
    `s2flip` is the recursive sign randomisation of the frozen STAT-02 candidate, which has no
    test when the rule cannot be recomputed on one of its paths; labels of METHODS are batch
    statistics on the observed path.
    """
    source, kind, seeds, beta, name, rows_list, n_total, labels, reps = task
    specs = specs_of(name)
    out = {}
    for seed in seeds:
        ds, _ = world(source, kind, seed, beta, n_total)
        for rows in rows_list:
            ex = SZ._head(ds, rows)
            cache = {}
            trials = [I.Trial(n, G.compute(n, ex, cache=cache)) for n in specs]
            taus = [tr.tau() if tr.usable and tr.additive else 0.0 for tr in trials]
            for label in labels:
                t0 = time.perf_counter()
                if label in RECURSIVE:
                    scheme, stat = RECURSIVE[label]
                    res = S3.recursive_test(specs, ex, seed, reps, scheme or S3.SCHEME, stat or S3.PATH_STAT)
                elif label == "s2flip":
                    T, usable = S2.recursive_flip(specs, ex, reps, S3.world_seed(seed))
                    got = S2.flip_summary(T)
                    res = []
                    for i, tr in enumerate(trials):
                        why = _unusable(tr)
                        if why is None and not usable[i]:
                            why = "price path: the rule could not be recomputed on every randomised path"
                        res.append({"eligible": why is None, "reasons": [why], "t": float(got["t"][i]),
                                    "p_upper": float(got["p_upper"][i]), "p_lower": float(got["p_lower"][i]),
                                    "p_two": float(got["p_two"][i])})
                else:
                    res = []
                    for i, tr in enumerate(trials):
                        why = _unusable(tr)
                        res.append({"eligible": False, "reasons": [why]} if why else
                                   METHODS[label]({"n": specs[i], "tr": tr, "cls": {"class": "price_path"},
                                                   "cls2": {"class": "price_path", "quiet": False}}))
                dt = (time.perf_counter() - t0) / len(specs)
                for i, r in enumerate(res):
                    key = (i, rows, label, "price_path")
                    drawn = r.get("drawn", reps if label == "s2flip" else 0)
                    if r["eligible"]:
                        _add(out, key, _score(r, taus[i]), seconds=dt, paths=drawn)
                    else:
                        _add(out, key, reason=_reason(r["reasons"][0] if r["reasons"] else ""), seconds=dt, paths=drawn)
    return out


def merge(parts):
    """Sum of the results of `single_chunk` or `recursive_chunk`."""
    out = {}
    for part in parts:
        for key, rec in part.items():
            got = out.setdefault(key, [0.0] * len(COUNTS) + [{}])
            for i in range(len(COUNTS)):
                got[i] += rec[i]
            for reason, k in rec[-1].items():
                got[-1][reason] = got[-1].get(reason, 0) + k
    return out


def single_records(name, tag, acc, source, kind, true_null=None):
    """ICD-G `single` records plus the method label and its cost, one per (rule, horizon, rows,
    method, assigned class). `tau` is the mean memory of the weights over eligible simulations."""
    specs = specs_of(name)
    columns = column_truth(source, kind)
    out = []
    for (i, rows, label, cls), rec in sorted(acc.items()):
        ext = specs[i]["extensions"]
        seen, eligible, upper, lower, two, sum_t, sum_t2, sum_tau, seconds, paths = rec[:len(COUNTS)]
        null = (tag.split("@")[0] not in ext["not_null"]) if true_null is None else true_null(specs[i])
        out.append({"world": tag, "true_null": bool(null), "rule": ext["rule"], "method": label,
                    "class_true": class_true(specs[i], columns), "class_assigned": cls,
                    "horizon": specs[i]["target"]["horizon"], "bars": rows,
                    "tau": round(sum_tau / eligible, 3) if eligible else None,
                    "seen": int(seen), "eligible": int(eligible), "dropped": dict(sorted(rec[-1].items())),
                    "upper": int(upper), "lower": int(lower), "two_sided": int(two),
                    "sum_t": float(sum_t), "sum_t2": float(sum_t2), "seconds": round(seconds, 3),
                    "paths": int(paths)})
    return out


def _world_tag(source, kind, beta=0.0):
    tag = R2.kind_name(source, kind)
    return tag if beta == 0.0 else f"{tag}@{beta:g}"


def measure_single(source, kind, first, sims, name, rows_list, methods, beta=0.0, n_total=None, pool=None,
                   chunk=25, true_null=None):
    """ICD-G single records of one world on seeds first .. first + sims - 1. `true_null` is None
    (the rule set says in which worlds a rule is not a null), True / False, or a predicate on a spec."""
    n_total = n_total or max(rows_list)
    tasks = [(source, kind, c, beta, name, tuple(rows_list), n_total, tuple(methods))
             for c in R2._chunks(first, sims, chunk)]
    parts = list(pool.map(single_chunk, tasks)) if pool else [single_chunk(t) for t in tasks]
    null = (lambda n: true_null) if isinstance(true_null, bool) else true_null
    return single_records(name, _world_tag(source, kind, beta), merge(parts), source, kind, null)


def measure_recursive(source, kind, first, sims, name, rows_list, labels, reps=None, beta=0.0, n_total=None,
                      pool=None, chunk=5, true_null=None):
    """ICD-G single records of tests of price-path rules on seeds first .. first + sims - 1."""
    n_total = n_total or max(rows_list)
    reps = S3.SINGLE_PATHS if reps is None else reps
    tasks = [(source, kind, c, beta, name, tuple(rows_list), n_total, tuple(labels), reps)
             for c in R2._chunks(first, sims, chunk)]
    parts = list(pool.map(recursive_chunk, tasks)) if pool else [recursive_chunk(t) for t in tasks]
    null = (lambda n: true_null) if isinstance(true_null, bool) else true_null
    return single_records(name, _world_tag(source, kind, beta), merge(parts), source, kind, null)


# -- families -----------------------------------------------------------------------------------------
# design -> how the family is judged. `s3` is the candidate with responsive and price-path members
# two-sided (an undirected family is two-sided for every member anyway); `s3_refuse` leaves
# responsive members out; `s3_batch` / `s3_rec` keep price-path members in the batch tiers / put
# them in a tier of randomised paths whatever the default is; `b1`, `i1` and `tier` are the
# references of STAT-02's own measurement.
S3_FAMILY = {"s3": {}, "s3_refuse": {"exclude": ("responsive",)}, "s3_batch": {"paths": 0}, "s3_rec": {"paths": 99}}
FAMILY_DESIGNS = ("b1", "i1", "tier") + tuple(S3_FAMILY)


def family_specs(family, kind=None):
    if family == "panel":                 # every rule of the response panel at horizons 7 and 28
        return specs_of(("resp", None, (7, 28)))
    return R2._family_specs(family, kind)


def _family_labels(specs, truth, source, kind, family):
    if family == "panel":
        return np.array(["false"] * len(specs))
    return R2._labels(specs, truth, source, kind, family)


def judge(design, sp, se, ex, seed, trials=None):
    """(adjusted p, members that took part, class of every member) of one family under a design."""
    if design in S3_FAMILY:
        res = S3.family_test(sp, se, ex, FLIPS, seed, **S3_FAMILY[design])
        return res["p_adj"], res["admitted"], res["classes"]
    trials = trials or [I.Trial(n, s) for n, s in zip(sp, se)]
    classes = [S2.classify(n, s, S2.sources(n, ex)) for n, s in zip(sp, se)]
    names = [c["class"] for c in classes]
    flips = S3.world_seed(seed)           # the references draw their sign patterns from this integer
    if design == "b1":
        D = I.legacy_family(sp, se, trials)
        return E.sign_flip_max_t(E.batch_matrix(D, E.batches(len(D))), FLIPS, flips)["p_adj"], \
            np.ones(len(sp), dtype=bool), names
    if design == "i1":
        D, info = I.family_blocks(sp, se, trials=trials)
        return E.sign_flip_max_t(E.batch_matrix(D, E.batches(len(D))), FLIPS, flips)["p_adj"], info["admitted"], names
    res = S2.family_test(sp, se, ex, FLIPS, flips, trials=trials, classes=classes)
    return res["p_adj"], res["admitted"], names


def _family_add(acc, mix, d, p, used, classes, false, true, seconds):
    pf = p[false & used].min() if (false & used).any() else 1.0
    pt = p[true & used].min() if (true & used).any() else 1.0
    acc[d] += (1.0, used.any(), pf <= 0.05, pf <= 0.10, pt <= 0.05, pt <= 0.10, used.sum(), (used & true).sum(),
               (used & false).sum(), seconds)
    for c, u in zip(classes, used):
        if u:
            mix[d][c] = mix[d].get(c, 0) + 1


def family_chunk(task):
    """One declared family on a chunk of worlds: (acc[design, FAMILY_COUNTS], class mix per design).

    any_false / any_true: searches in which some true-null / some true member is rejected at the
    level; a search is eligible if at least one member took part.
    """
    source, kind, seeds, beta, family, rows, n_total, designs = task
    specs = family_specs(family, kind)
    acc = np.zeros((len(designs), len(FAMILY_COUNTS)))
    mix = [{} for _ in designs]
    for seed in seeds:
        ds, truth = world(source, kind, seed, beta, n_total)
        ex = SZ._head(ds, rows)
        cache = {}
        series = [G.compute(n, ex, cache=cache) for n in specs]
        live = [i for i, s in enumerate(series) if s["valid"].sum() >= MIN_ROWS and s["p"][s["valid"]].std() > 0]
        sp, se = [specs[i] for i in live], [series[i] for i in live]
        if not sp:
            acc[:, 0] += 1
            continue
        trials = [I.Trial(n, s) for n, s in zip(sp, se)]
        labels = _family_labels(sp, truth, source, kind, family)
        false, true = labels == "false", labels == "true"
        for d, design in enumerate(designs):
            t0 = time.perf_counter()
            p, used, classes = judge(design, sp, se, ex, seed, trials)
            _family_add(acc, mix, d, p, used, classes, false, true, time.perf_counter() - t0)
    return acc, mix


def cell_chunk(task):
    """One family cell of the tournament (null, trap, control or boundary: every member is a true
    null) on a chunk of worlds, judged as the tournament's family pipeline judges it: the declared
    family on the exploration rows, live members only. The result of `family_chunk`."""
    from . import tournament as T
    cell, seeds, designs = task
    specs = T._specs(cell)
    acc = np.zeros((len(designs), len(FAMILY_COUNTS)))
    mix = [{} for _ in designs]
    for seed in seeds:
        ds, _ = T.build_world(cell["world"], S3.world_seed(seed))
        ex = M.head(ds, cell["explore"])
        cache = {}
        series = [G.compute(n, ex, cache=cache) for n in specs]
        keep = T.live(series)
        sp, se = [specs[i] for i in keep], [series[i] for i in keep]
        if not sp:
            acc[:, 0] += 1
            continue
        false, true = np.ones(len(sp), dtype=bool), np.zeros(len(sp), dtype=bool)
        for d, design in enumerate(designs):
            t0 = time.perf_counter()
            p, used, classes = judge(design, sp, se, ex, seed)
            _family_add(acc, mix, d, p, used, classes, false, true, time.perf_counter() - t0)
    return acc, mix


def family_records(world_tag, true_null, family, size, horizon, rows, designs, parts):
    """ICD-G `family` records plus the design label and its cost, one per design."""
    acc = sum(p[0] for p in parts)
    out = []
    for d, design in enumerate(designs):
        mix = {}
        for p in parts:
            for c, k in p[1][d].items():
                mix[c] = mix.get(c, 0) + k
        v = dict(zip(FAMILY_COUNTS, acc[d]))
        out.append({"world": world_tag, "true_null": bool(true_null), "family": family, "method": design,
                    "size": int(size), "horizon": int(horizon), "bars": int(rows),
                    "seen": int(v["seen"]), "eligible": int(v["eligible"]),
                    "any_false_05": int(v["any_false_05"]), "any_false_10": int(v["any_false_10"]),
                    "any_true_05": int(v["any_true_05"]), "any_true_10": int(v["any_true_10"]),
                    "admitted_members": int(v["admitted_members"]), "true_members": int(v["true_members"]),
                    "false_members": int(v["false_members"]), "class_mix": dict(sorted(mix.items())),
                    "seconds": round(float(v["seconds"]), 3)})
    return out


def measure_family(source, kind, first, sims, family, rows, designs, beta=0.0, n_total=None, pool=None, chunk=10):
    """ICD-G family records of one world on seeds first .. first + sims - 1."""
    tasks = [(source, kind, c, beta, family, rows, n_total or rows, tuple(designs))
             for c in R2._chunks(first, sims, chunk)]
    parts = list(pool.map(family_chunk, tasks)) if pool else [family_chunk(t) for t in tasks]
    specs = family_specs(family, kind)
    return family_records(_world_tag(source, kind, beta), beta == 0.0, family, len(specs),
                          max(n["target"]["horizon"] for n in specs), rows, designs, parts)


def measure_cell(cell, first, sims, designs, pool=None, chunk=10):
    """ICD-G family records of one tournament cell on seeds first .. first + sims - 1."""
    from . import tournament as T
    tasks = [(cell, c, tuple(designs)) for c in R2._chunks(first, sims, chunk)]
    parts = list(pool.map(cell_chunk, tasks)) if pool else [cell_chunk(t) for t in tasks]
    specs = T._specs(cell)
    return family_records(cell["id"], True, cell["family"], len(specs), max(n["target"]["horizon"] for n in specs),
                          cell["explore"], designs, parts)


# -- plan ---------------------------------------------------------------------------------------------
ROWS4 = SZ.ROWS                                   # 700, 1 200, 2 500, 4 000
SINGLE_METHODS = ("s3", "b1", "i1", "s2")         # the candidate and the three comparators
PATH_LABELS = ("s3", "b1", "i1", "s2")
FAMILY_REPORT = ("b1", "i1", "tier", "s3")
SECTION_SEEDS, CELL_SEEDS = 20_000, 10_000        # seeds reserved for one section / one tournament cell
# suite -> (first seed of sections, step, first seed of tournament cells, step). `smoke` is the
# whole plan at a small scale on the test block: it never touches a tuning or reporting seed.
SUITES = {"tune": (S3.BLOCKS["tune_suite"][0], SECTION_SEEDS, S3.BLOCKS["tune_tournament"][0], CELL_SEEDS),
          "report": (S3.BLOCKS["report_suite"][0], SECTION_SEEDS, S3.BLOCKS["report_tournament"][0], CELL_SEEDS),
          "smoke": (200_000, 5_000, 600_000, 2_000)}
# (section, type, settings, simulations in tune, simulations in report). The position of a
# section in this list fixes its seed block; a new section is appended, never inserted.
MORE = {"specs": ("price", ("dip_rank365",), None), "rows": (700,), "n_total": 2500, "labels": ("s3",)}
TUNE_PATHS = ("rgs",)      # tuning suite only: the alternative randomisation measured beside the candidate
# Outside the tuning suite the family sections marked `lean` are judged by the candidate and by
# the frozen STAT-02 test only, and so are the tournament cells; B1 and I1 stay in the sections
# of the committed worlds (`family_null`, `family_power`).
FAMILY_LEAN = ("tier", "s3")
# Order in which the units of a suite are run (seeds do not depend on it): the cheap sections
# that decide most first, so that an interrupted run already holds them.
RUN_ORDER = ("tournament", "power", "map_market", "map_resp", "map_weak", "family_power", "cells", "family_null",
             "family_resp", "family_panel", "family_flip", "path_lab", "path_more_lab", "path_endo", "path_more_endo",
             "path_market", "path_more_market", "map", "path_asym", "path_more_asym", "path_stress",
             "path_more_stress", "family_slow_level", "family_slow_grid", "family_map", "path_power")
SECTIONS = [
    ("map", "single", {"source": "stress", "kinds": R2.STRESS_NULLS, "specs": "columns", "rows": ROWS4}, 500, 2600),
    ("map_weak", "single", {"source": "stat02", "kinds": ("weak", "endo"), "specs": None, "rows": ROWS4}, 500, 2600),
    ("map_market", "single", {"source": "market", "kinds": R2.MARKET, "specs": "market_columns",
                              "rows": (700, 2500), "n_total": 2500}, 500, 2600),
    ("map_resp", "single", {"source": "stat03", "kinds": ("resp", "respa"), "specs": "resp",
                            "rows": (700, 2500)}, 300, 2200),
    ("power", "single", {"source": "lab", "kinds": ("linear",), "betas": (0.0, 0.06, 0.12), "specs": "power",
                         "rows": ROWS4}, 600, 2000),
    ("path_stress", "path", {"source": "stress", "kinds": ("garch",), "specs": "price", "rows": (700, 2500),
                             "labels": PATH_LABELS, "tune_more": ("s2flip",)}, 300, 2200),
    ("path_lab", "path", {"source": "lab", "kinds": ("null_garch",), "specs": "price", "rows": (700, 2500),
                          "labels": PATH_LABELS}, 300, 2200),
    ("path_endo", "path", {"source": "stat02", "kinds": ("endo",), "specs": "price", "rows": (700, 2500),
                           "labels": PATH_LABELS + ("s2flip",)}, 300, 2200),
    ("path_market", "path", {"source": "market", "kinds": R2.MARKET[:1], "specs": "price", "rows": (700, 2500),
                             "labels": PATH_LABELS + ("s2flip",), "n_total": 2500}, 300, 2200),
    ("path_asym", "path", {"source": "stat03", "kinds": ("skew", "lev", "svjump"), "specs": "price",
                           "rows": (700, 2500), "labels": PATH_LABELS}, 300, 2200),
    ("path_power", "path", {"source": "stress", "kinds": ("ar", "drift400"), "specs": "price", "rows": (700, 2500),
                            "labels": PATH_LABELS}, 150, 300),
    ("family_null", "family", {"source": "lab", "kinds": tuple(SZ.B.NULLS), "family": "grid", "rows": (2500,),
                               "n_total": 2500}, 300, 2000),
    ("family_power", "family", {"source": "lab", "kinds": tuple(SZ.B.EFFECTS), "betas": (0.06, 0.12),
                                "family": "grid", "rows": (2500,), "n_total": 2500,
                                "designs": FAMILY_REPORT + ("s3_refuse",)}, 150, 500),
    ("family_slow_level", "family", {"source": "slow", "kinds": tuple(x[1:] for x in SZ.PROBE_B), "family": "level",
                                     "rows_of": tuple(x[0] for x in SZ.PROBE_B), "lean": True}, 300, 2000),
    ("family_slow_grid", "family", {"source": "slow", "kinds": tuple(x[1:] for x in SZ.PROBE_B), "family": "grid",
                                    "rows_of": tuple(x[0] for x in SZ.PROBE_B), "lean": True}, 300, 2000),
    ("family_map", "family", {"source": "stress", "kinds": R2.STRESS_NULLS, "family": "stressmap",
                              "rows": (700, 2500), "lean": True}, 200, 2000),
    ("family_flip", "family", {"source": "stress", "kinds": ("indep", "garch"), "family": "pricemix",
                               "rows": (2500,), "designs": FAMILY_REPORT + ("s3_rec",), "lean": True}, 200, 2000),
    ("family_resp", "family", {"source": "stat02", "kinds": ("weak", "endo"), "family": "columns",
                               "rows": (700, 2500), "lean": True}, 200, 2000),
    ("family_panel", "family", {"source": "stat03", "kinds": ("resp", "respa"), "family": "panel",
                                "rows": (700, 2500), "lean": True}, 200, 2000),
    # Supplements of the price-path sections (not in the tuning suite): the rule that has no test on
    # about a third of the observed 700-row paths (`dip_rank365`) gets further simulations on seeds
    # of its own, so that its measurements reach 2 000 eligible simulations. The assessment adds a
    # supplement to the record of the same world, rule, horizon and rows
    # (`lab.stat03_assess.SUPPLEMENT`).
    ("path_more_stress", "path", dict(source="stress", kinds=("garch",), **MORE), 0, 1200),
    ("path_more_lab", "path", dict(source="lab", kinds=("null_garch",), **MORE), 0, 1200),
    ("path_more_endo", "path", dict(source="stat02", kinds=("endo",), **MORE), 0, 1200),
    ("path_more_market", "path", dict(source="market", kinds=R2.MARKET[:1], **MORE), 0, 1200),
    ("path_more_asym", "path", dict(source="stat03", kinds=("skew", "lev", "svjump"), **MORE), 0, 1200),
]
# Family cells of the BENCH-01 tournament in which every member is a true null (prefix of the cell
# id, simulations in tune, in report). Judged by `cell_chunk` with the designs of FAMILY_REPORT.
CELLS = [("market/null/grid", 300, 2000), ("market/null/level", 300, 2000),
         ("market/regime/level_exogenous", 300, 2000), ("market/regime/grid_exogenous", 300, 2000),
         ("boundary/B/", 200, 2000), ("trap/B/", 200, 2000), ("control/B/", 200, 2000)]
# Cells scored by the tournament harness itself, where truth is the planted effect (prefix,
# simulations in tune, in report, pipelines).
PIPELINES = ("baseline", "i1_candidate", "lab.stat02:pipeline", "lab.stat03:pipeline", "lab.stat03:pipeline_refuse")
TOURNAMENT = [("effect/linear@3", 200, 500, PIPELINES), ("effect/linear@1", 100, 500, PIPELINES),
              ("effect/linear@0.5", 0, 500, PIPELINES), ("effect/linear@0.2", 0, 500, PIPELINES),
              ("effect/threshold@1", 0, 500, PIPELINES), ("effect/single_regime@1", 0, 500, PIPELINES),
              ("effect/conditional@1", 0, 500, PIPELINES),
              ("decoy/", 100, 2000, ("baseline", "lab.stat02:pipeline", "lab.stat03:pipeline"))]


def _market_null(kind):
    """With drift regimes only the exogenous columns of the BENCH-01 market are certified null."""
    if not dict(kind).get("regime_drift"):
        return True
    from .markets import process
    from .spec import used_features

    def null(n):
        used = used_features(n)
        return all(f["source"] in process.EXOGENOUS for f in n["features"] if f["name"] in used)
    return null


def plan(suite, scale=1.0):
    """Units of a suite in order: one world of one section, one tournament cell, or one pipeline
    on one tournament cell. Every unit carries its seeds and its simulation count."""
    from . import tournament as T
    first, step, cell_first, cell_step = SUITES[suite]
    # `smoke` is the reporting plan at a small scale, so that it exercises every reporting unit
    count = lambda tune, report: 0 if not (tune if suite == "tune" else report) else \
        max(20, int((tune if suite == "tune" else report) * scale))
    units = []
    for index, (name, kind, cfg, tune, report) in enumerate(SECTIONS):
        sims, seed0 = count(tune, report), first + step * index
        if not sims:
            continue
        if sims > step:
            raise ValueError(f"section {name}: {sims} simulations do not fit its block of {step} seeds")
        for k, world_kind in enumerate(cfg["kinds"]):
            for beta in cfg.get("betas", (0.0,)):
                tag = _world_tag(cfg["source"], world_kind, beta)
                base = {"section": name, "type": kind, "source": cfg["source"], "kind": world_kind, "beta": beta,
                        "world": tag, "first": seed0, "sims": sims}
                if kind == "family":
                    designs = cfg.get("designs", FAMILY_REPORT)
                    if cfg.get("lean") and suite != "tune":
                        designs = FAMILY_LEAN
                    for rows in ((cfg["rows_of"][k],) if "rows_of" in cfg else cfg["rows"]):
                        units.append(dict(base, id=f"{name}|{tag}|rows{rows}", family=cfg["family"], rows=rows,
                                          n_total=cfg.get("n_total", rows), designs=designs))
                else:
                    more = TUNE_PATHS + tuple(cfg.get("tune_more", ())) if kind == "path" and suite == "tune" else ()
                    units.append(dict(base, id=f"{name}|{tag}", specs=cfg["specs"] or world_kind, rows=cfg["rows"],
                                      n_total=cfg.get("n_total", max(cfg["rows"])),
                                      methods=tuple(cfg.get("labels", SINGLE_METHODS)) + more))
    cells = [c for c in T.dev_cells() if c["mode"] == "family"]
    index = 0
    for prefix, tune, report in CELLS:
        for c in [c for c in cells if c["id"].startswith(prefix)]:
            sims, seed0 = count(tune, report), cell_first + cell_step * index
            index += 1
            if sims:
                units.append({"id": f"cell|{c['id']}", "section": "cells", "type": "cell", "cell": c, "world": c["id"],
                              "first": seed0, "sims": sims,
                              "designs": FAMILY_REPORT if suite == "tune" else FAMILY_LEAN})
    for prefix, tune, report, pipelines in TOURNAMENT:
        for c in [c for c in cells if c["id"].startswith(prefix)]:
            sims, seed0 = count(tune, report), cell_first + cell_step * index
            index += 1
            for name in pipelines if sims else ():
                units.append({"id": f"tour|{c['id']}|{name}", "section": "tournament", "type": "tournament",
                              "cell": c, "world": c["id"], "pipeline": name, "first": seed0, "sims": sims})
    return units


def run_unit(u, pool):
    """Result of one unit: ICD-G records with their method labels, or tournament scores."""
    t0 = time.time()
    out = {"section": u["section"], "type": u["type"], "world": u["world"], "seeds": [u["first"], u["first"] + u["sims"] - 1],
           "sims": u["sims"]}
    if u["type"] == "single":
        null = _market_null(u["kind"]) if u["source"] == "market" else (False if u["beta"] else None)
        out["single"] = measure_single(u["source"], u["kind"], u["first"], u["sims"], u["specs"], u["rows"],
                                       u["methods"], u["beta"], u["n_total"], pool, true_null=null)
    elif u["type"] == "path":
        null = None if u["source"] == "stress" else True
        out["single"] = measure_recursive(u["source"], u["kind"], u["first"], u["sims"], u["specs"], u["rows"],
                                          u["methods"], None, u["beta"], u["n_total"], pool, true_null=null)
    elif u["type"] == "family":
        out["family"] = measure_family(u["source"], u["kind"], u["first"], u["sims"], u["family"], u["rows"],
                                       u["designs"], u["beta"], u["n_total"], pool)
    elif u["type"] == "cell":
        out["family"] = measure_cell(u["cell"], u["first"], u["sims"], u["designs"], pool)
    else:
        from . import tournament as T
        cell = dict(u["cell"], sims=u["sims"], seed0=S3.world_seed(u["first"]), reference=None)
        scores, cost = T.run_cell(cell, u["pipeline"], "dev", None, pool)
        own = scores["levels"].get("own", {})
        out.update(pipeline=u["pipeline"], group=u["cell"]["group"], scores=R2._compact(scores),
                   own={k: [own[k]["k"], own[k]["n"]] for k in ("any_false", "any_true", "any_claim") if k in own},
                   pipeline_cpu_s=round(cost["pipeline_cpu_s"], 1))
    out["elapsed_s"] = round(time.time() - t0, 1)
    return out


def _git(*args):
    try:
        return subprocess.run(("git",) + args, cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def frozen_state():
    """(HEAD, files of the code path and the protocol that differ from HEAD). A reporting run is
    refused unless the second is empty: the code and the protocol it runs are those of a commit."""
    paths = ["lab/" + p for p in CODE_PATH] + ["lab/stat03_assess.py", "docs/lab/results/stat03/PROTOCOL.md",
                                               "docs/lab/results/stat03/SEEDS.md"]
    dirty = _git("status", "--porcelain", "--", *paths)
    return _git("rev-parse", "HEAD"), sorted(line[3:] for line in (dirty or "").splitlines())


def run(suite, workers=2, scale=1.0, work="data/stat-03/work", out=None, only=None, log=None):
    """Run a suite, unit by unit. A finished unit is kept in `work` and reused; `out` is rewritten
    after every unit, so an interrupted run leaves a usable file and resumes where it stopped.
    Every invocation is recorded in the result (`invocations`), so a restart is disclosed."""
    from . import stat03_engine as A
    head, dirty = frozen_state()
    if suite == "report" and (dirty or not (ROOT / "docs/lab/results/stat03/PROTOCOL.md").is_file()):
        raise SystemExit("reporting run refused: code or protocol differ from the commit, or the protocol is "
                         f"missing ({dirty})")
    code = code_sha256()
    work = Path(work) / suite
    work.mkdir(parents=True, exist_ok=True)
    journal = work / f"invocations-{code[:12]}-{scale:g}.json"
    units = [u for u in plan(suite, scale) if not only or any(u["id"].startswith(x) for x in only)]
    units.sort(key=lambda u: RUN_ORDER.index(u["section"]))          # stable: the plan order inside a section
    result = {"format": FORMAT, "suite": suite, "scale": scale, "method": A.METHOD_ID, "constants": A.CONSTANTS,
              "code_sha256": code, "namespace": S3.NAMESPACE,
              "nominal": NOMINAL, "sign_flips": FLIPS, "planned_units": len(units), "units": {}}
    earlier, before = previous_units(out, result)
    # The invocations so far: those of the work directory, or, if it is gone, those of the partial
    # result file. The first of them names the commit the run was started from.
    invocations = json.loads(journal.read_text("utf-8")) if journal.is_file() else list(before)
    invocations.append({"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "git_head": head,
                        "units_run": 0, "seconds": 0.0})
    result["protocol_commit"] = invocations[0]["git_head"]
    pool = _pool(workers)
    started = time.time()
    try:
        for u in units:
            saved = work / (sha256_hex(json.dumps([u["id"], u["sims"], u["first"], code]).encode())[:24] + ".json")
            kept = earlier.get(u["id"])
            if saved.is_file():
                result["units"][u["id"]] = json.loads(saved.read_text("utf-8"))
            elif kept and kept["sims"] == u["sims"] and kept["seeds"][0] == u["first"]:
                result["units"][u["id"]] = kept          # finished by an earlier invocation, work directory lost
            else:
                got = run_unit(u, pool)
                saved.write_text(json.dumps(got), "utf-8")
                result["units"][u["id"]] = json.loads(saved.read_text("utf-8"))
                invocations[-1]["units_run"] += 1
                if log:
                    log(f"{u['id']}: {u['sims']} simulations, {got['elapsed_s']} s")
            invocations[-1]["seconds"] = round(time.time() - started, 1)
            journal.write_text(json.dumps(invocations), "utf-8")
            if out:
                write_result(dict(result, invocations=invocations, complete=len(result["units"]) == len(units)), out)
    finally:
        if pool:
            pool.shutdown()
    return dict(result, invocations=invocations, complete=len(result["units"]) == len(units))


def previous_units(path, result):
    """(units, invocations) of an earlier, interrupted run as far as the result file at `path` holds
    them: only if that file was written by the same code, method, suite and scale. With them a
    run resumes from the committed partial file alone, without the work directory, and no
    finished unit is computed twice."""
    if not path or not Path(path).is_file():
        return {}, []
    try:
        old = json.loads(Path(path).read_text("utf-8"))
    except ValueError:
        return {}, []
    same = all(old.get(k) == result[k] for k in ("format", "suite", "scale", "method", "code_sha256", "namespace"))
    return (dict(old.get("units", {})), list(old.get("invocations", []))) if same else ({}, [])


def write_result(result, path):
    seeds = [u["seeds"] for u in result["units"].values()]
    result = dict(result, seed_block=[min(s[0] for s in seeds), max(s[1] for s in seeds)] if seeds else None,
                  elapsed_s=round(sum(u["elapsed_s"] for u in result["units"].values()), 1))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(dumps_result(result), encoding="utf-8", newline="\n")


def dumps_result(result):
    """The result file: one line per unit, keys sorted, so that the file stays small and a partial
    file differs from the next one only by added lines."""
    head = {k: v for k, v in result.items() if k != "units"}
    lines = [json.dumps(k) + ":" + json.dumps(v, sort_keys=True, separators=(",", ":"))
             for k, v in sorted(result["units"].items())]
    body = json.dumps(head, sort_keys=True, indent=1)
    return body[:body.rstrip().rstrip("}").rstrip().__len__()] + ',\n "units":{\n' + ",\n".join(lines) + "\n }\n}\n"


# -- comparison of two result sets (M1) ---------------------------------------------------------------
def compare_cells(want, got):
    """Field-by-field comparison of two section results (cell -> record).

    Every number both sides hold is compared exactly. A field or method that only one side holds
    is listed and not counted: the committed tuning file predates additions of the frozen code.
    Returns {"compared", "equal", "different": {field: [count, example]}, "only_run", "only_file"}.
    """
    compared = equal = 0
    different, only_run, only_file = {}, set(), set()

    def check(field, a, b, key):
        nonlocal compared, equal
        compared += 1
        if a == b:
            equal += 1
        else:
            entry = different.setdefault(field, [0, [key, a, b]])
            entry[0] += 1

    for key in sorted(set(want) | set(got)):
        a, b = want.get(key), got.get(key)
        if a is None or b is None:
            (only_file if b is None else only_run).add("cell " + key)
            continue
        for field in sorted((set(a) | set(b)) - {"methods"}):
            if field not in a or field not in b:
                (only_run if field not in a else only_file).add(field)
            else:
                check(field, a[field], b[field], key)
        for m in sorted(set(a["methods"]) | set(b["methods"])):
            if m not in a["methods"] or m not in b["methods"]:
                (only_run if m not in a["methods"] else only_file).add("methods." + m)
                continue
            for name, x, y in zip(R2.FIELDS, a["methods"][m], b["methods"][m]):
                check(f"methods.{m}.{name}", x, y, key)
    return {"compared": compared, "equal": equal, "different": different,
            "only_run": sorted(only_run), "only_file": sorted(only_file)}


def baseline(workers=2, log=None, work="data/stat-03/work"):
    """Reproduce the declared STAT-02 tuning sections and compare them with the committed file.

    A finished section is kept in `work` and reused, so the comparison can be repeated without
    simulating again.
    """
    committed = json.loads(BASELINE_FILE.read_text("utf-8"))["sections"]
    out = {"format": "btc-lab/stat03-baseline/2", "compared_with": "docs/lab/results/stat02/tuning_v1.json",
           "stat02_code_sha256": R2.code_sha256(), "sections": {}}
    work = Path(work) / "baseline"
    work.mkdir(parents=True, exist_ok=True)
    pool = None
    try:
        for index, (name, kind, cfg, tune, _) in enumerate(R2.PLAN):
            if name not in BASELINE_SECTIONS:
                continue
            saved = work / f"{name}-{tune}-{out['stat02_code_sha256'][:12]}.json"
            if saved.is_file():
                got = json.loads(saved.read_text("utf-8"))
            else:
                pool = pool or _pool(workers)
                t0 = time.time()
                got = R2.run_section(index, name, kind, cfg, tune, "tune", pool, R2.DESIGNS["tune"])
                got["elapsed_s"] = round(time.time() - t0, 1)
                saved.write_text(json.dumps(got), "utf-8")
                got = json.loads(saved.read_text("utf-8"))      # as the committed file: through JSON
            want = committed[name]
            cmp = compare_cells(want["cells"], got["cells"])
            out["sections"][name] = dict(cmp, seeds=got["seeds"], seeds_committed=want["seeds"], sims=got["sims"],
                                         cells=len(got["cells"]), cells_committed=len(want["cells"]),
                                         elapsed_s=got["elapsed_s"])
            if log:
                log(f"{name}: {cmp['equal']} of {cmp['compared']} shared numbers equal, {got['elapsed_s']} s")
    finally:
        if pool:
            pool.shutdown()
    out["reproduced"] = all(s["equal"] == s["compared"] and s["seeds"] == s["seeds_committed"]
                            and s["cells"] == s["cells_committed"] for s in out["sections"].values())
    # Added after the first comparison had been seen: the one field STAT-02 itself redefined
    # between the commit that wrote the tuning file (d7c3007, the slot holds 0.0) and its freeze
    # (b56df2a, the slot holds the bars of the series). Every other shared number must be equal.
    out["redefined_by_stat02"] = sorted(REDEFINED)
    out["reproduced_except_redefined"] = all(
        set(s["different"]) <= set(REDEFINED) and s["seeds"] == s["seeds_committed"]
        and s["cells"] == s["cells_committed"] for s in out["sections"].values())
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.stat03_run", description=__doc__.split("\n")[0])
    ap.add_argument("--baseline", action="store_true", help="reproduce the declared STAT-02 tuning cells")
    ap.add_argument("--suite", choices=tuple(SUITES))
    ap.add_argument("--assess", metavar="RESULT", help="rebuild measurements.json and the criterion table")
    ap.add_argument("--out")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--work", default="data/stat-03/work")
    ap.add_argument("--only", nargs="*", help="units whose id starts with one of these")
    ap.add_argument("--list", action="store_true", help="print the units of the suite and stop")
    a = ap.parse_args(argv)
    log = lambda m: print(m, file=sys.stderr, flush=True)
    if a.assess:
        from . import stat03_assess
        return stat03_assess.main([a.assess] + (["--out", a.out] if a.out else []))
    if a.suite:
        if a.list:
            for u in plan(a.suite, a.scale):
                print(u["id"], u["first"], u["sims"])
            return 0
        result = run(a.suite, a.workers, a.scale, a.work, a.out, a.only, log)
        print(json.dumps({"suite": a.suite, "units": len(result["units"]), "complete": result["complete"],
                          "invocations": len(result["invocations"])}))
        return 0
    if not a.baseline:
        ap.error("nothing to do: give --baseline, --suite or --assess")
    result = baseline(a.workers, log)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"reproduced": result["reproduced"],
                      "reproduced_except_redefined": result["reproduced_except_redefined"],
                      "sections": {k: [v["equal"], v["compared"], sorted(v["different"])]
                                   for k, v in result["sections"].items()}}))
    return 0 if result["reproduced_except_redefined"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
