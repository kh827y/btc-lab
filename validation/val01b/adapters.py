"""ICD-H adapters: one call shape for the B1 reference, the I1 engine at BASE and any ICD-H module.

    load("b1")                    frozen B1 numerical reference (lab.markets.b1_reference); positive control
    load("i1")                    lab.engine and lab.inference as they are at BASE
    load("stat02")                lab.stat02_engine with docs/lab/results/stat02/admissibility.json
    load("pkg.module", matrix=f)  any module with the call shapes of lab.stat02_engine (ICD-H)

Every system answers three questions about one world (`Sim`): the single test of a trial, the
one-sided test of a reserve check (the same trial on a row mask) and the adjusted test of a family.
The answers keep three things apart that the candidates name differently:

    computed    a statistic exists;
    eligible    the system's own runtime check lets the statistic be used;
    validated   eligible and admitted by the lookup in a matrix of measured cells.

B1 has neither check and I1 has no matrix, so `validated` is all-true for B1 (it judges whatever it
computes: that is what VAL-01 attacked) and all-false for I1. Nothing here repairs or tunes a
method; the adapters only call it.
"""
import hashlib
import importlib
import json
from pathlib import Path

import numpy as np
from scipy import special

from . import ROOT
from lab import campaign  # noqa: E402
from lab import engine as G  # noqa: E402
from lab import evaluate as E  # noqa: E402
from lab import inference as I  # noqa: E402
from lab import policy as P  # noqa: E402
from lab import stat02 as S  # noqa: E402
from lab.markets import b1_reference as B1  # noqa: E402

POLICY = P.load()
FLIPS = POLICY["exploration"]["sign_flips"]
ALPHA = POLICY["exploration"]["promotion_alpha"]
USES = ("one_sided", "two_sided")
LEGACY_BLOCK = frozenset({"suspect_leak", "few_episodes", "pit_unverified"})   # Engine.decide at B1
I1_BLOCK = frozenset(campaign._BLOCKING_FLAGS)                                   # lab.campaign.decide at BASE


class Sim:
    """One world: the dataset, the computed series and the engine's own trial statistics, shared by
    every system so that all of them judge exactly the same numbers."""

    def __init__(self, ds):
        self.ds, self._features, self._series, self._g, self._b1 = ds, {}, {}, {}, {}

    def series(self, n):
        key = id(n)
        if key not in self._series:
            self._series[key] = G.compute(n, self.ds, cache=self._features)
        return self._series[key]

    def g(self, n):
        """lab.engine.trial_statistics at BASE: decides what is recorded, whatever the method."""
        key = id(n)
        if key not in self._g:
            self._g[key] = G.trial_statistics(n, self.ds, self.series(n), POLICY)
        return self._g[key]

    def b1(self, n):
        key = id(n)
        if key not in self._b1:
            self._b1[key] = B1.trial_statistics(n, self.ds, self.series(n), POLICY)
        return self._b1[key]


def result(t=0.0, q=None, p_two=1.0, p_upper=1.0, p_lower=1.0, cls=None, eligible=False,
           validated=(False, False), cell=None, reason=None, tau=None, bars=None, computed=True,
           flags=(), cov=None, disagree=False):
    """The answer of a system about one trial. `validated` is (one-sided use, two-sided use)."""
    return {"t": float(t), "q": q, "p_two": float(p_two), "p_upper": float(p_upper), "p_lower": float(p_lower),
            "cls": cls, "eligible": bool(eligible), "validated": tuple(bool(v) for v in validated), "cell": cell,
            "reason": reason, "tau": tau, "bars": bars, "computed": bool(computed), "flags": tuple(flags),
            "cov": cov, "disagree": bool(disagree)}


def _tails(t, q):
    """(upper, lower) one-sided p-values of a batch t-statistic with q batches."""
    return float(special.stdtr(q - 1, -t)), float(special.stdtr(q - 1, t))


def _family(k):
    return {"computed": True, "p": np.ones(k), "t": np.zeros(k), "eligible": np.zeros(k, dtype=bool),
            "validated": np.zeros(k, dtype=bool), "blocked": np.zeros(k, dtype=bool), "classes": [None] * k,
            "reasons": {}}


def _count(d, key):
    if key is not None:
        d[key] = d.get(key, 0) + 1


def _batch_family(st, specs, series, sides, reps, seed, matrix_fn):
    """The statistics of Engine.evaluate_family for the members the engine judged (VAL-01's Lab.family)."""
    live = [i for i, x in enumerate(st) if x["verdict"] != "insufficient_data"]
    if not live:
        return None, live
    D, gap = matrix_fn([specs[i] for i in live], [series[i] for i in live])
    q = E.batches(len(D), gap)
    return E.sign_flip_max_t(E.batch_matrix(D, q, gap), reps, seed, [sides[i] for i in live]), live


class B1Reference:
    """Frozen B1 core. No eligibility and no admission: every judged trial counts as admitted."""
    name, admission, fast = "b1", "none", False
    method_id = "lab.markets.b1_reference@" + B1.SOURCE_COMMIT[:12]

    def describe(self):
        return {"name": self.name, "method_id": self.method_id, "admission": self.admission,
                "note": "positive control of the harness; every judged trial counts as admitted",
                "source_commit": B1.SOURCE_COMMIT, "matrix": None}

    def single(self, sim, n, full=True):
        st = sim.b1(n)
        if st["verdict"] == "insufficient_data":
            return None
        up, lo = _tails(st["t"], st["batches"])
        return result(st["t"], st["batches"], st["p_two"], up, lo, eligible=True, validated=(True, True),
                      flags=st["flags"], cov=st["timing_cov"])

    def one_sided(self, sim, n, series, full=True):
        d, gap, _ = B1.differential(n, series)
        bm = E.batch_means(d, E.batches(len(d), gap), gap)
        up, lo = _tails(bm["t"], bm["q"])
        return result(bm["t"], bm["q"], bm["p_two"], up, lo, eligible=True, validated=(True, True))

    def family(self, sim, specs, sides, reps=FLIPS, seed=0, full=True):
        st = [sim.b1(n) for n in specs]
        sf, live = _batch_family(st, specs, [sim.series(n) for n in specs], sides, reps, seed, B1.family_matrix)
        if sf is None:
            return None
        out = _family(len(specs))
        out["p"][live], out["t"][live], out["eligible"][live] = sf["p_adj"], sf["t"], True
        out["validated"] = out["eligible"].copy()
        for i in live:
            out["blocked"][i] = bool(LEGACY_BLOCK & set(st[i]["flags"]))
        return out


class I1Engine:
    """lab.engine with lab.inference at BASE. Runtime eligibility (`admitted` of the engine) and no
    validated admission: nothing it judges is admitted in the sense of gate G1."""
    name, admission, fast = "i1", "eligibility", False
    method_id = "lab.engine+lab.inference@BASE"

    def describe(self):
        return {"name": self.name, "method_id": self.method_id, "admission": self.admission,
                "note": "runtime eligibility only; there is no matrix of validated cells for this system",
                "compute_fingerprint": P.compute_fingerprint(), "matrix": None}

    def single(self, sim, n, full=True):
        st = sim.g(n)
        if st["verdict"] == "insufficient_data":
            return None
        up, lo = _tails(st["t"], st["batches"])
        why = st.get("admission") or []
        return result(st["t"], st["batches"], st["p_two"], up, lo, eligible=st.get("admitted") is True,
                      reason=why[0] if why else None, tau=st.get("weight_memory"), flags=st["flags"],
                      cov=st["timing_cov"])

    def one_sided(self, sim, n, series, full=True):
        """Engine.reserve_check: the causal-block admission, then the batch test of the differential."""
        check = I.run("causal_block", n, series)
        d, gap, _ = G.differential(n, series)
        bm = E.batch_means(d, E.batches(len(d), gap), gap)
        up, lo = _tails(bm["t"], bm["q"])
        why = check.get("reasons") or []
        return result(bm["t"], bm["q"], bm["p_two"], up, lo, eligible=check.get("admitted") is True,
                      reason=why[0] if why else None)

    def family(self, sim, specs, sides, reps=FLIPS, seed=0, full=True):
        st = [sim.g(n) for n in specs]
        sf, live = _batch_family(st, specs, [sim.series(n) for n in specs], sides, reps, seed, G.family_matrix)
        if sf is None:
            return None
        out = _family(len(specs))
        out["p"][live], out["t"][live] = sf["p_adj"], sf["t"]
        for i in live:
            ok = st[i].get("admitted") is True
            out["eligible"][i] = ok
            out["blocked"][i] = bool(I1_BLOCK & set(st[i]["flags"])) or not ok
            if not ok:
                _count(out["reasons"], (st[i].get("admission") or ["not admitted"])[0])
        return out


def grid_lookup(cells, cls, horizon, bars, tau, use):
    """(validated, cell): the lookup of lab.stat02 by observable coordinates. Horizon and memory are
    rounded up to the grid, bars down; a cell that is absent or not `validated` admits nothing."""
    try:
        key = S.cell_key(cls, horizon, bars, tau)
    except TypeError:
        key = None
    return bool(key is not None and cells.get(key, {}).get(use) == "validated"), key


def read_matrix(path):
    """(cells, description) of an admissibility file. Unreadable or absent: no cells, so no admission."""
    if path is None:
        return {}, {"path": None, "note": "no matrix given: nothing can be validated"}
    path = Path(path)
    info = {"path": str(path.relative_to(ROOT)) if path.is_absolute() and ROOT in path.parents else str(path)}
    try:
        raw = path.read_bytes()
        doc = json.loads(raw.decode("utf-8"))
        cells = doc["cells"]
        if not isinstance(cells, dict):
            raise ValueError("cells is not an object")
    except (OSError, ValueError, KeyError, TypeError) as e:
        info["error"] = f"{type(e).__name__}: nothing is admitted"
        return {}, info
    info.update(sha256=hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest(), format=doc.get("format"),
                method=doc.get("method"), source=doc.get("source"), cells=len(cells),
                validated={use: sum(1 for c in cells.values() if isinstance(c, dict) and c.get(use) == "validated")
                           for use in USES})
    return cells, info


def file_sha256(paths):
    h = hashlib.sha256()
    for p in sorted(str(x) for x in paths):
        h.update(Path(p).name.encode() + b"\0" + Path(p).read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()


class IcdH:
    """A module with the call shapes of lab.stat02_engine: single_test and family_evaluation.

    The module reports runtime eligibility; validated admission is the matrix lookup, applied here
    (COMMON.md section 5). Where the module returns its own `admitted` flags, as lab.stat02_engine
    does, those decide, and every disagreement with the harness lookup is counted.

    fast=True is used for the built-in "stat02" only. A price-path trial whose cell is not validated
    cannot be admitted whatever its statistic is, and that statistic costs 999 recomputations of the
    rule; unless `full` is asked for, the adapter then returns the refusal from lab.stat02.classify
    and lab.stat02.admission (the two calls single_test itself makes) without the statistic.
    """
    admission = "validated"

    def __init__(self, module, name=None, matrix=None, lookup=None, fast=False):
        self.mod = importlib.import_module(module) if isinstance(module, str) else module
        self.name, self.fast = name or self.mod.__name__, fast
        self.matrix_path = Path(matrix) if matrix else (S.MATRIX_FILE if fast else None)
        self.cells, self.matrix = read_matrix(self.matrix_path)
        self.lookup = lookup or grid_lookup
        declared = getattr(self.mod, "METHOD_ID", None)
        files = [self.mod.__file__] + ([S.__file__, I.__file__] if fast else [])
        self.method_id = declared or f"{self.mod.__name__}@sha256:{file_sha256(files)[:16]}"
        self.declared = declared is not None

    def describe(self):
        return {"name": self.name, "module": self.mod.__name__, "method_id": self.method_id,
                "method_id_declared_by_module": self.declared, "admission": self.admission,
                "icd_h": {k: callable(getattr(self.mod, k, None))
                          for k in ("classify", "single_test", "family_evaluation")},
                "lookup": f"{self.lookup.__module__}.{self.lookup.__name__}", "matrix": self.matrix,
                "fast_refusal_of_unvalidated_price_path": self.fast}

    # -- one trial ------------------------------------------------------------------------------------
    def _refusal(self, n, series, ds):
        tr = I.Trial(n, series)
        if not tr.usable:
            return None
        cls = S.classify(n, series, S.sources(n, ds))
        if cls["class"] != "price_path" or S.path_reasons(tr):
            return None
        adm = {use: S.admission(tr, cls, use, self.cells) for use in USES}
        if any(a["validated"] for a in adm.values()):
            return None
        a = adm["one_sided"]
        return result(cls="price_path", eligible=a["eligible"], cell=a["cell"], bars=tr.hi - tr.lo,
                      reason=a["reasons"][0] if a["reasons"] else None, computed=False)

    def _parse(self, n, series, out):
        cls, eligible = out.get("class"), bool(out.get("eligible"))
        coords = out.get("coords")
        if coords:
            horizon, bars, tau = coords.get("horizon"), coords.get("bars"), coords.get("tau")
        else:
            tr = I.Trial(n, series)
            horizon, bars, tau = n["target"]["horizon"], (tr.hi - tr.lo) if tr.rows else 0, out.get("tau")
        looked = {use: self.lookup(self.cells, cls, horizon, bars, tau, use) for use in USES}
        mine = tuple(eligible and looked[use][0] for use in USES)
        own = out.get("admitted")
        validated = tuple(bool(own.get(use)) for use in USES) if isinstance(own, dict) else mine
        why = out.get("reasons") or []
        if isinstance(why, dict):
            why = why.get("one_sided") or why.get("two_sided") or []
        reason = why[0] if why else None
        if reason is None and not all(validated):
            reason = f"admission: cell {looked['one_sided'][1]} is not validated"
        return result(out.get("t", 0.0), out.get("q"), out.get("p_two", 1.0), out.get("p_upper", 1.0),
                      out.get("p_lower", 1.0), cls, eligible, validated, out.get("cell") or looked["one_sided"][1],
                      reason, tau, bars, disagree=validated != mine)

    def _test(self, sim, n, series, full):
        if self.fast and not full:
            quick = self._refusal(n, series, sim.ds)
            if quick is not None:
                return quick
        matrix = self.cells if (self.fast or self.matrix_path is not None) else None
        return self._parse(n, series, self.mod.single_test(n, sim.ds, series, matrix))

    def single(self, sim, n, full=True):
        if sim.g(n)["verdict"] == "insufficient_data":      # the engine records no statistic at all
            return None
        return self._test(sim, n, sim.series(n), full)

    def one_sided(self, sim, n, series, full=True):
        return self._test(sim, n, series, full)

    # -- a family -------------------------------------------------------------------------------------
    def _member(self, n, series, ds, use):
        """(class, validated, reason) of a family member, without its statistic (fast systems only)."""
        tr = I.Trial(n, series)
        cls = S.classify(n, series, S.sources(n, ds))
        a = S.admission(tr, cls, use, self.cells)
        return cls["class"], bool(a["validated"]), a["reasons"][0] if a["reasons"] else None

    def family(self, sim, specs, sides, reps=FLIPS, seed=0, full=True):
        live = [i for i, n in enumerate(specs) if sim.g(n)["verdict"] != "insufficient_data"]
        if not live:
            return None
        out = _family(len(specs))
        use = ["one_sided" if sides[i] else "two_sided" for i in range(len(specs))]
        info = {}
        if self.fast:
            for i in live:
                info[i] = self._member(specs[i], sim.series(specs[i]), sim.ds, use[i])
                out["classes"][i] = info[i][0]
            costly = any(v[0] == "price_path" for v in info.values())
            if costly and not full and not any(v[1] for v in info.values()):
                for v in info.values():
                    _count(out["reasons"], v[2])
                out["computed"] = False
                return out
        rows, _ = self.mod.family_evaluation([specs[i] for i in live], [sim.series(specs[i]) for i in live],
                                             sim.ds, reps, seed, [sides[i] for i in live])
        for j, i in enumerate(live):
            r = rows[j]
            out["p"][i], out["t"][i] = float(r["p_sign_flip"]), float(r.get("t_batch", 0.0))
            out["eligible"][i] = bool(r["admitted"])
            out["classes"][i] = r.get("rule_class", out["classes"][i])
            if not r["admitted"]:
                _count(out["reasons"], r.get("reason"))
                continue
            if self.fast:
                out["validated"][i] = info[i][1]
                if not info[i][1]:
                    _count(out["reasons"], info[i][2])
            else:
                one = self._test(sim, specs[i], sim.series(specs[i]), True)
                out["validated"][i] = one["validated"][USES.index(use[i])]
                if not out["validated"][i]:
                    _count(out["reasons"], one["reason"])
            if out["p"][i] <= ALPHA:        # flags of the engine, as Engine.decide would read them
                out["blocked"][i] = bool(LEGACY_BLOCK & set(sim.g(specs[i])["flags"]))
        return out


def _callable(spec):
    module, _, attr = spec.partition(":")
    return getattr(importlib.import_module(module), attr)


def load(name, matrix=None, lookup=None):
    """A system by short name ("b1", "i1", "stat02") or any ICD-H module by dotted name.

    `matrix` is an admissibility file for an ICD-H system (default for "stat02": the declared one).
    `lookup` is "module:function" with the signature of `grid_lookup`, for a matrix with other
    coordinates (STAT-04's lookup, once it exists).
    """
    if name == "b1":
        return B1Reference()
    if name == "i1":
        return I1Engine()
    fn = _callable(lookup) if isinstance(lookup, str) else lookup
    if name == "stat02":
        return IcdH("lab.stat02_engine", "stat02", matrix, fn, fast=True)
    return IcdH(name, None, matrix, fn, fast=False)


BUILTIN = ("b1", "i1", "stat02")
