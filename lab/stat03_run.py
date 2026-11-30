"""Runs of STAT-03: baseline reproduction, tuning and reporting. Synthetic data only.

    python -m lab.stat03_run --baseline --out docs/lab/results/stat03/baseline.json

`--baseline` evaluates the sections of the STAT-02 tuning suite declared in
docs/lab/results/stat03/SEEDS.md with the frozen STAT-02 code and compares every cell with the
committed tuning file. It uses spent STAT-02 tuning seeds, decides nothing and draws no seed of
namespace 124.
"""
import argparse
import json
import multiprocessing
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import engine as G
from . import inference as I
from . import sizemap as SZ
from . import stat02 as S2
from . import stat02_run as R2
from . import stat03 as S3

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "docs" / "lab" / "results"
BASELINE_SECTIONS = ("map_market", "power", "flip_lab")       # SEEDS.md section 3
BASELINE_FILE = RESULTS / "stat02" / "tuning_v1.json"
REDEFINED = ("methods.flip.sum_q",)                            # see `baseline`
MIN_ROWS = SZ.MIN_ROWS            # fewer valid decisions than this: the trial is not eligible
NOMINAL = 0.05
COUNTS = ("seen", "eligible", "upper", "lower", "two_sided", "sum_t", "sum_t2", "sum_tau")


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


def column_truth(source, kind, truth=None):
    """column -> "exogenous" | "responsive" for a world, as far as its generator says."""
    if source == "stat03":
        return {k: v["class"] for k, v in (truth or {}).get("columns", {}).items()}
    if source == "stress":
        return _TRUTH["stress"]
    if source == "stat02":
        return _TRUTH[kind]
    if source == "market":
        return _TRUTH["market"]
    if source == "lab":                    # lab.worlds: features that share the return shock respond
        from . import worlds as W1
        hit = W1.KINDS[kind].get("feedback", ())
        return {f"f{i}": "responsive" if i < len(hit) and hit[i] else "exogenous" for i in range(5)}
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


def _resp_specs():
    """Rules of the worlds `resp` and `respa`: every column raw and as a 90-bar z-score, and one
    rule on an exogenous column that is evaluated only while the 0/1 column `gate` is on."""
    from . import stat03_worlds as W3
    from .spec import normalize
    _, truth = W3.make("resp", 0, 400)                      # column names only; nothing is measured
    cols = [c for c in truth["columns"] if c != "gate"]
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
    """Specs of a rule set: a name of `lab.stat02_run.specset`, "resp" for the response panel of
    `lab.stat03_worlds`, or (name, rules, horizons) for the rules and horizons of that set that
    are listed (None keeps all)."""
    if name == "resp":
        if name not in _SPECS:
            _SPECS[name] = _resp_specs()
        return _SPECS[name]
    if isinstance(name, str):
        return R2.specset(name)
    if name not in _SPECS:
        base, rules, horizons = name
        _SPECS[name] = [n for n in specs_of(base)
                        if (rules is None or n["extensions"]["rule"] in rules)
                        and (horizons is None or n["target"]["horizon"] in horizons)]
    return _SPECS[name]


# -- single tests -------------------------------------------------------------------------------------
def _from_t(t, q, eligible, reasons=()):
    up, lo = S2.one_sided(t, q) if q >= 2 else (1.0, 1.0)
    return {"t": t, "p_upper": up, "p_lower": lo, "p_two": min(1.0, 2.0 * min(up, lo)),
            "eligible": bool(eligible) and q >= 2, "reasons": list(reasons)}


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
    r = S2.block_test(c["tr"], c["cls"])
    return _from_t(r["t"], r["q"], r["eligible"], r["reasons"])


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


def _m_s2q(c):
    r = S2.block_test(c["tr"], c["cls"])
    return dict(_from_t(r["t"], r["q"], r["eligible"], r["reasons"]), q=r["q"])


# label -> fn(context) -> {"t", "p_upper", "p_lower", "p_two", "eligible", "reasons"}; the context
# holds the spec `n`, the trial `tr`, its STAT-02 class `cls`, the dataset head `ex` and the seed.
METHODS = {"b1": _m_b1, "cbt": _m_cbt, "i1": _m_i1, "s2": _m_s2,
           "vc": _m_clock(), "vcw": _m_clock(vol=False),
           "sgn": _m_scaled(mode="sign"), "sgnw": _m_scaled(mode="sign", vol=False),
           "nrm": _m_scaled(mode="norm"), "rawv": _m_scaled(mode="raw"),
           "nrm97": _m_scaled(mode="norm", lam_w=0.97), "nrm90": _m_scaled(mode="norm", lam_w=0.90),
           "nrmw": _m_scaled(mode="norm", vol=False),
           "sgnc": _m_scaled(mode="sign", centre=True), "nrmc": _m_scaled(mode="norm", centre=True),
           "nrm90c": _m_scaled(mode="norm", lam_w=0.90, centre=True),
           "rawc": _m_scaled(mode="raw", centre=True),
           "sgnz": _m_scaled(mode="sign", alloc="zero_sum"), "rawz": _m_scaled(mode="raw", vol=False, alloc="zero_sum"),
           # the same statistics whatever the number of batches (two are enough): selection by eligibility
           "s2any": _any(_m_s2q), "sgnany": _any(_m_scaled(mode="sign")), "nrmany": _any(_m_scaled(mode="norm"))}


def _reason(text):
    """A dropped simulation is counted under the part of its reason before the first colon."""
    return text.split(":", 1)[0].strip() if text else "not eligible"


def single_chunk(task):
    """Single tests of one rule set on a chunk of worlds.

    Returns {(spec index, rows, method, assigned class): [COUNTS..., {reason: dropped}]}. Every
    simulation of a spec is `seen` under the class it was assigned in that simulation; it is
    `eligible` if the method computed its statistic, and otherwise counted under one reason.
    """
    source, kind, seeds, beta, name, rows_list, n_total, methods = task
    specs = specs_of(name)
    out = {}

    def add(key, values=None, reason=None):
        rec = out.setdefault(key, [0.0] * len(COUNTS) + [{}])
        rec[0] += 1
        if values is not None:
            for i, v in enumerate(values):
                rec[1 + i] += v
        else:
            rec[-1][reason] = rec[-1].get(reason, 0) + 1

    for seed in seeds:
        ds, _ = world(source, kind, seed, beta, n_total)
        cache = {}
        full = [G.compute(n, ds, cache=cache) for n in specs]
        raw = [S2.sources(n, ds) for n in specs]
        for rows in rows_list:
            ex = None
            for i, n in enumerate(specs):
                s = SZ.head_series(n, full[i], rows)
                tr = I.Trial(n, s)
                cls = S2.classify(n, s, [x[:rows] for x in raw[i]])
                why = None
                if not tr.additive:
                    why = "path"
                elif not tr.usable:
                    why = "no usable rows"
                elif tr.rows < MIN_ROWS:
                    why = f"fewer than {MIN_ROWS} valid decisions"
                if why is None and ex is None:
                    ex = SZ._head(ds, rows)
                ctx = {"n": n, "tr": tr, "cls": cls, "ex": ex, "seed": seed, "rows": rows}
                for label in methods:
                    key = (i, rows, label, cls["class"])
                    if why is not None:
                        add(key, reason=why)
                        continue
                    r = METHODS[label](ctx)
                    if not r["eligible"]:
                        add(key, reason=_reason(r["reasons"][0] if r["reasons"] else ""))
                        continue
                    t = r["t"]
                    add(key, (1.0, r["p_upper"] <= NOMINAL, r["p_lower"] <= NOMINAL, r["p_two"] <= NOMINAL, t, t * t))
    return out


def merge(parts):
    """Sum of the results of `single_chunk`."""
    out = {}
    for part in parts:
        for key, rec in part.items():
            got = out.setdefault(key, [0.0] * len(COUNTS) + [{}])
            for i in range(len(COUNTS)):
                got[i] += rec[i]
            for reason, k in rec[-1].items():
                got[-1][reason] = got[-1].get(reason, 0) + k
    return out


def single_records(name, tag, acc, true_null=None, class_true=None):
    """ICD-G `single` records plus the method label, one per (rule, horizon, rows, method, class)."""
    specs = specs_of(name)
    out = []
    for (i, rows, label, cls), rec in sorted(acc.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2], kv[0][3])):
        ext = specs[i]["extensions"]
        seen, eligible, upper, lower, two, sum_t, sum_t2 = rec[:len(COUNTS)]
        out.append({"world": tag, "true_null": (tag not in ext["not_null"]) if true_null is None else true_null,
                    "rule": ext["rule"], "method": label,
                    "class_true": class_true(specs[i]) if class_true else None, "class_assigned": cls,
                    "horizon": specs[i]["target"]["horizon"], "bars": rows, "tau": None,
                    "seen": int(seen), "eligible": int(eligible), "dropped": dict(sorted(rec[-1].items())),
                    "upper": int(upper), "lower": int(lower), "two_sided": int(two),
                    "sum_t": float(sum_t), "sum_t2": float(sum_t2)})
    return out


def measure_single(source, kind, first, sims, name, rows_list, methods, beta=0.0, n_total=None, pool=None,
                   chunk=25, true_null=None, class_true=None):
    """ICD-G single records of one world on seeds first .. first + sims - 1."""
    n_total = n_total or max(rows_list)
    tasks = [(source, kind, c, beta, name, tuple(rows_list), n_total, tuple(methods))
             for c in R2._chunks(first, sims, chunk)]
    parts = list(pool.map(single_chunk, tasks)) if pool else [single_chunk(t) for t in tasks]
    tag = R2.kind_name(source, kind)
    return single_records(name, tag if beta == 0.0 else f"{tag}@{beta:g}", merge(parts), true_null, class_true)


# -- recursive tests of price-path rules ----------------------------------------------------------------
# label -> (scheme of lab.stat03.random_steps, statistic)
RECURSIVE = {"rf": ("flip", S3.bar_stat), "rm": ("mammen", S3.bar_stat), "rp": ("perm", S3.bar_stat),
             "rb": ("block", S3.bar_stat), "rg": ("gjr", S3.bar_stat),
             "rfs": ("flip", S3.scaled_stat()), "rps": ("perm", S3.scaled_stat()),
             "rgs": ("gjr", S3.scaled_stat()), "rbs": ("block", S3.scaled_stat()),
             "rms": ("mammen", S3.scaled_stat())}


def recursive_chunk(task):
    """Recursive randomisation tests of one rule set on a chunk of worlds: the result of
    `single_chunk`, with one label per (scheme, statistic) of RECURSIVE."""
    source, kind, seeds, beta, name, rows_list, n_total, labels, reps = task
    specs = specs_of(name)
    out = {}
    for seed in seeds:
        ds, _ = world(source, kind, seed, beta, n_total)
        for rows in rows_list:
            ex = SZ._head(ds, rows)
            for label in labels:
                scheme, stat = RECURSIVE[label]
                for i, r in enumerate(S3.recursive_test(specs, ex, seed, reps, scheme, stat)):
                    rec = out.setdefault((i, rows, label, "price_path"), [0.0] * len(COUNTS) + [{}])
                    rec[0] += 1
                    if r["eligible"]:
                        t = r["t"]
                        for j, v in enumerate((1.0, r["p_upper"] <= NOMINAL, r["p_lower"] <= NOMINAL,
                                               r["p_two"] <= NOMINAL, t, t * t)):
                            rec[1 + j] += v
                    else:
                        why = _reason(r["reasons"][0])
                        rec[-1][why] = rec[-1].get(why, 0) + 1
    return out


def measure_recursive(source, kind, first, sims, name, rows_list, labels, reps=99, beta=0.0, n_total=None,
                      pool=None, chunk=5, true_null=None):
    """ICD-G single records of recursive tests on seeds first .. first + sims - 1."""
    n_total = n_total or max(rows_list)
    tasks = [(source, kind, c, beta, name, tuple(rows_list), n_total, tuple(labels), reps)
             for c in R2._chunks(first, sims, chunk)]
    parts = list(pool.map(recursive_chunk, tasks)) if pool else [recursive_chunk(t) for t in tasks]
    tag = R2.kind_name(source, kind)
    return single_records(name, tag if beta == 0.0 else f"{tag}@{beta:g}", merge(parts), true_null,
                          lambda n: "price_path")


def summarise(records, pooled=("class_assigned",)):
    """Rows for a table: per record the rates with Wilson intervals and the mean t."""
    out = []
    for r in records:
        n = r["eligible"]
        row = {k: r[k] for k in ("world", "rule", "method", "class_assigned", "horizon", "bars", "seen", "eligible")}
        if n:
            row.update(upper=R2.rate(r["upper"], n), lower=R2.rate(r["lower"], n),
                       two_sided=R2.rate(r["two_sided"], n), mean_t=round(r["sum_t"] / n, 4))
        out.append(row)
    return out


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
    ap.add_argument("--out")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args(argv)
    log = lambda m: print(m, file=sys.stderr, flush=True)
    if not a.baseline:
        ap.error("nothing to do: give --baseline")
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
