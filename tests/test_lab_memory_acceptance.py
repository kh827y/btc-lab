"""MEM-01 scientific acceptance: measured rates on synthetic worlds, with small permanent tests.

Synthetic worlds only. World seeds are disjoint by purpose (tuning, report, tests) and from
the seeds of lab/benchmark.py and docs/lab/plan01/probes.py. Own random choices use the
MEM-01 namespace: numpy.random.default_rng([107, stream, seed]).

    python tests/test_lab_memory_acceptance.py --tune --out docs/lab/results/mem01/tuning.json
    python tests/test_lab_memory_acceptance.py --report --out docs/lab/results/mem01/acceptance.json
"""
import argparse
import copy
import importlib.util
import itertools
import json
import platform
import sys
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    import numpy as np

    from lab import campaign as C
    from lab import memory as M
    from lab import policy as P
    from lab import search, worlds
    from lab import engine as G, evaluate as E
    from lab.markets import b1_reference as B1
    from lab.access import Broker, materialize, zone_manifest
    from lab.canonical import canonical, digest, sha256_hex
    from lab.engine import Engine
    from lab.evaluate import wilson
    from lab.ledger import Ledger
    from lab.ledger_merge import merge, state_digest
    from lab.access import Dataset
    from lab.spec import compute_id, concept_key, normalize, used_features

NAMESPACE = 107
TUNING, REPORT, TEST = 107_000_000, 107_500_000, 107_900_000   # world seeds; streams add 10 000
ROWS, EXPLORE = 3200, 2500
ALPHA = 0.10                                   # policy promotion level
BLOCK = {"suspect_leak", "few_episodes", "pit_unverified"}
WHO = {"kind": "human", "id": "acceptance"}
THRESHOLDS = (0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 0.99)
CODE = ("lab/campaign.py", "lab/memory.py", "lab/ledger_merge.py", "lab/engine.py", "lab/spec.py",
        "lab/evaluate.py", "lab/ledger.py", "lab/search.py", "lab/worlds.py",
        "lab/inference.py", "lab/markets/b1_reference.py", "lab/policy.py",
        "tests/test_lab_memory_acceptance.py")


def _lab(tmp, ds, explore=EXPLORE):
    zones = zone_manifest(ds.id, explore, len(ds.t))
    materialize(ds, zones, "explore", tmp / "explore")
    materialize(ds, zones, "evaluate", tmp / "protected")


def _engine(ledger, tmp, role="explore"):
    return Engine(ledger, Broker(tmp / ("explore" if role == "explore" else "protected"), role))


def _passes(ledger, ev, alpha=ALPHA):
    """Current numerical family screen at alpha, before campaign/redundancy rules."""
    return [r for r in ev["trials"] if r["p_sign_flip"] <= alpha
            and ledger.trials[r["trial_key"]]["result"]["result"].get("admitted") is True
            and not (BLOCK | {"not_admitted"}) &
            set(ledger.trials[r["trial_key"]]["result"]["result"]["flags"])]


def _b1_passes(engine, family, alpha=ALPHA):
    """Historical B1 numerical counterfactual on this exact declared synthetic family.

    Recompute the old statistic and old eligibility, not current ledger p-values.
    This is conditional on the supplied universe, not a replay of B1's search or
    ledger. It must never authorize promotion or consume protected data.
    """
    ledger = engine.ledger
    keys = sorted(k for k in ledger.families[family]["trials"]
                  if ledger.trials[k]["state"] == "completed")
    specs = [ledger.trials[k]["spec"] for k in keys]
    if not specs or len({n["data"]["dataset"] for n in specs}) != 1:
        raise ValueError("Expected one completed synthetic family")
    ds, _ = engine.broker.dataset(specs[0]["data"]["dataset"])
    if any(info.get("pit") != "synthetic" for info in ds.meta["columns"].values()):
        raise ValueError("B1 reference requires synthetic columns")
    keep, live, series, results = [], [], [], []
    cache = {}
    for k, n in zip(keys, specs):
        s = G.compute(n, ds, cache=cache)
        result = B1.trial_statistics(n, ds, s, engine.policy)
        if result["verdict"] != "insufficient_data":
            keep.append(k)
            live.append(n)
            series.append(s)
            results.append(result)
    if not keep:
        return []
    D, gap = B1.family_matrix(live, series)
    sides = [{"+": 1, "-": -1, "any": 0}[n["hypothesis"]["expected_sign"]] for n in live]
    sf = E.sign_flip_max_t(E.batch_matrix(D, E.batches(len(D), gap), gap),
                           engine.policy["exploration"]["sign_flips"], 0, sides)
    return [{"trial_key": k, "p_sign_flip": float(sf["p_adj"][i]),
             "t_batch": float(sf["t"][i])} for i, k in enumerate(keep)
            if sf["p_adj"][i] <= alpha and not BLOCK & set(results[i]["flags"])]


def _b1_concept(n):
    """The concept key of baseline B1: every used column, including conditions and controls."""
    used = used_features(n)
    return digest({"sources": sorted({f["source"] for f in n["features"] if f["name"] in used}),
                   "target": [n["target"]["source"], n["target"]["kind"]]})[:20]


# -- edits of a rule ----------------------------------------------------------------------------
def edit(base, kind, value=None):
    s = copy.deepcopy(base)
    first = s["features"][0]
    if kind == "relabel":
        s.update(title="another title", question="Asked differently?")
        first["name"] = s["signal"]["feature"] = "renamed"
    elif kind == "condition":                  # regime is +1 or -1: true on every row
        s["features"].append({"name": "always", "source": "regime", "transforms": []})
        s["condition"] = {"feature": "always", "op": ">", "value": -2.0}
    elif kind == "mirror":
        s["position"]["op"] = "<" if s["position"]["op"] == ">" else ">"
    elif kind == "factor":                     # the signal times |regime| = 1
        s["features"].append({"name": "one", "source": "regime", "transforms": [{"op": "abs"}]})
        s["signal"] = {"kind": "product", "features": [first["name"], "one"]}
    elif kind == "window":
        s["data"]["start"] = value
    elif kind == "source":
        first["source"] = value
    elif kind == "identity":
        first["transforms"].append({"op": "lag", "k": 0})
    elif kind == "unused":
        s["features"].append({"name": "spare", "source": "regime", "transforms": []})
    elif kind == "control":
        s["features"].append({"name": "ctl", "source": value[0], "transforms": []})
        s["baseline"] = {"kind": "controls", "features": ["ctl"], "min_train": value[1]}
    elif kind in ("jitter_window", "half_window"):
        t = next(t for t in first["transforms"] if "w" in t)
        t["w"] = max(5, t["w"] // 2 if kind == "half_window" else value)
    elif kind == "jitter_threshold":
        s["position"]["value"] += value
    elif kind == "halved":                     # every window and lag at half its length
        for f in s["features"]:
            for t in f["transforms"]:
                if "w" in t:
                    t["w"] = max(5, t["w"] // 2)
                if t["op"] == "lag":
                    t["k"] = max(1, t["k"] // 2)
    elif kind == "horizon28":
        s["target"]["horizon"] = 28
    elif kind == "step7":
        s["data"]["step"] = 7
    elif kind == "lag10":
        first["transforms"].append({"op": "lag", "k": 10})
    elif kind == "regime":
        s["features"].append({"name": "state", "source": "regime", "transforms": []})
        s["condition"] = {"feature": "state", "op": ">", "value": 0.0}
    elif kind != "same":
        raise ValueError(kind)
    return s


# -- (a) declaration guard: PLAN-01 probe C and two ways around an exact-match rule ---------------
REDECLARED = (("exact", "same", None), ("nudged", "jitter_threshold", 1e-6), ("halved", "halved", None))


def guard_world(seed, threshold=C.DEFAULT_SIMILARITY):
    """A wide adaptive look, then `fixed` families declared from its best 1, 3, 5 members:
    unchanged, with a threshold moved by 1e-6, and with every window halved. For each, would
    baseline B1 promote, would a guard on exact repeats, would a guard on behavioural twins,
    and does the implemented guard. Plus the honest family of 102 in a ledger of its own."""
    ds, _ = worlds.make_world("null_garch", seed, ROWS, 0.0)
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _lab(tmp, ds)
        with Ledger(tmp / "look.jsonl", fsync=False) as ledger:
            eng = _engine(ledger, tmp)
            specs = search.grid("A", ds.id)
            eng.open_family("A", "wide look", "q", WHO, "adaptive")
            t = [eng.run(s)["result"]["result"].get("t", 0.0) for s in specs]
            ranked = sorted(range(len(specs)), key=lambda i: (-abs(t[i]), i))
            panel, cache = eng.broker.dataset(ds.id)[0], {}
            seen = [M.fingerprint(normalize(s), panel, cache) for s in specs]
            looked = {compute_id(normalize(s)) for s in specs}
            for mode, kind, value in REDECLARED:
                for k in (1, 3, 5):
                    fam = f"{mode}{k}"
                    picked = [dict(edit(specs[i], kind, value), family=fam) for i in ranked[:k]]
                    body = eng.open_family(fam, "declared after the fact", "q",
                                           search.generator_descriptor(("f0",), (7,)), "fixed", picked)
                    for s in picked:
                        eng.run(s)
                    eng.evaluate_family(fam)
                    b1 = bool(_b1_passes(eng, fam))
                    mine = [M.fingerprint(normalize(s), panel, cache) for s in picked]
                    twin = max((M.similarity(a, b) or 0.0) for a in mine if a for b in seen if b)
                    repeat = any(compute_id(normalize(s)) in looked for s in picked)
                    assert body["guard"]["status"] == "exposed" and (
                        body["guard"]["prior_exact"] > 0 or not repeat)
                    out[fam] = {"b1": b1, "exact_only": b1 and not repeat,
                                "behaviour": b1 and twin < threshold,
                                "implemented": bool(eng.decide(fam)["promoted"]),
                                "closest": round(twin, 3)}
        with Ledger(tmp / "honest.jsonl", fsync=False) as ledger:
            eng = _engine(ledger, tmp)
            full = search.grid("FULL", ds.id)
            guard = eng.open_family("FULL", "declared first", "q", search.generator_descriptor(
                ("f0", "f1", "f2", "f3", "f4", "f5"), (7, 28)), "fixed", full)["guard"]
            for s in full:
                eng.run(s)
            eng.evaluate_family("FULL")
            out["honest"] = {"implemented": bool(eng.decide("FULL")["promoted"]),
                             "clean": guard["status"] == "clean"}
    return out


# -- campaign level: three universes declared together, with and without a split level ----------
PAIRS = (("f0", "f1"), ("f2", "f3"), ("f4", "f5"))


def campaign_world(seed):
    ds, _ = worlds.make_world("null_garch", seed, ROWS, 0.0)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _lab(tmp, ds)
        with Ledger(tmp / "ledger.jsonl", fsync=False) as ledger:
            eng = _engine(ledger, tmp)
            C.open_campaign(ledger, "CAMP", "three universes", "q",
                            {"families": 3, "trials": 78, "promotion_alpha": ALPHA})
            families = [search.grid(f"U{i}", ds.id, pair, (7, 28)) for i, pair in enumerate(PAIRS)]
            for i, specs in enumerate(families):
                eng.open_family(f"U{i}", "universe", "q", WHO, "fixed", specs, campaign="CAMP",
                                alpha=ALPHA / 3)
            split = whole = whole_b1 = False
            for i, specs in enumerate(families):
                for s in specs:
                    eng.run(s)
                whole |= bool(_passes(ledger, eng.evaluate_family(f"U{i}")))
                whole_b1 |= bool(_b1_passes(eng, f"U{i}"))
                split |= bool(eng.decide(f"U{i}")["promoted"])
            state = C.campaign_state(ledger, "CAMP")
    return {"split": split, "each_at_policy_level": whole, "b1_each_at_policy_level": whole_b1,
            "bound": round(state["false_promotion_bound"], 6), "quantified": state["quantified_families"]}


# -- (e) clusters on spec sets with known duplicates ----------------------------------------------
EXACT = ("relabel", "condition", "mirror", "factor", "window", "identity", "unused")
AMBIGUOUS = ("horizon28", "step7", "half_window", "lag10", "regime")
TIERS = ("exact", "wrapped", "near")
MIXES = (0.5, 0.8, 0.9, 0.95, 0.99)             # correlation of a mixed column with column f0


def spec_set(seed, dataset):
    """18 ideas (six columns, three rule shapes), each with duplicates of three tiers that are
    duplicates by construction, and five edits that are deliberately left unlabelled.

    exact: the position on every row is provably unchanged. wrapped: a control with a random
    warm-up. near: a window moved by 2-10% or a threshold moved slightly. Returns
    [(idea, column, tier, kind, spec)].
    """
    rng = np.random.default_rng([NAMESPACE, 3, seed])
    by = {(s["extensions"]["sources"][0], s["extensions"]["variant"]): s
          for s in search.grid("K", dataset, horizons=(7,)) if s["extensions"]["variant"] != "pair"}
    out = []
    for idea, (col, shape) in enumerate(itertools.product(range(6), ("z90", "tail", "absz"))):
        base = by[(f"f{col}", shape)]
        out.append((idea, col, "base", "base", base))
        for kind in rng.choice(EXACT, 3, replace=False):
            out.append((idea, col, "exact", str(kind),
                        edit(base, str(kind), int(rng.integers(100, 1000)))))
        other = f"f{(col + 1 + int(rng.integers(0, 5))) % 6}"
        out.append((idea, col, "wrapped", "control",
                    edit(base, "control", (other, int(rng.choice([100, 300, 900]))))))
        w = int(round(90 * (1 + rng.uniform(0.02, 0.10) * rng.choice([-1, 1]))))
        out.append((idea, col, "near", "jitter_window", edit(base, "jitter_window", w)))
        step = {"z90": 0.05, "tail": 0.01, "absz": 0.05}[shape]
        out.append((idea, col, "near", "jitter_threshold", edit(
            base, "jitter_threshold", float(rng.uniform(0.2, 1.0) * step * rng.choice([-1, 1])))))
        out += [(idea, col, "ambiguous", kind, edit(base, kind)) for kind in AMBIGUOUS]
    return out


def cluster_world(task):
    seed, thresholds = task
    ds, _ = worlds.make_world("null_garch", seed, 2500, 0.0)
    members, cache = spec_set(seed, ds.id), {}
    prints = [M.fingerprint(normalize(m[4]), ds, cache) for m in members]
    known = [i for i, m in enumerate(members) if m[2] != "ambiguous"]
    rank = {"base": 0, "exact": 1, "wrapped": 2, "near": 3}
    out = {"missing": sum(prints[i] is None for i in known), "members": len(known), "by": {}}
    for th in thresholds:
        labels = M.clusters([prints[i] for i in known], th)
        c = {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "related_merged": 0, "related": 0,
             **{f"{t}_{x}": 0 for t in TIERS for x in ("tp", "fn")}}
        for a, b in itertools.combinations(range(len(known)), 2):
            ma, mb, same = members[known[a]], members[known[b]], labels[a] == labels[b]
            if ma[0] == mb[0]:                 # one idea: duplicates by construction
                tier = max(ma[2], mb[2], key=rank.get)
                c["tp" if same else "fn"] += 1
                c[f"{tier}_{'tp' if same else 'fn'}"] += 1
            elif ma[1] != mb[1]:               # independent columns: distinct by construction
                c["fp" if same else "tn"] += 1
            else:                              # one column, another rule shape: not labelled
                c["related"] += 1
                c["related_merged"] += same
        c["perfect"] = c["fp"] == 0 and c["fn"] == 0
        out["by"][str(th)] = c
    # Not labelled either: the same rule on a column correlated with f0 (f0 mixed with f1).
    f0, f1 = (ds.columns[k] / ds.columns[k].std() for k in ("f0", "f1"))
    cols = {**ds.columns, **{f"m{int(100 * r)}": r * f0 + np.sqrt(1 - r * r) * f1 for r in MIXES}}
    meta = {**ds.meta, "columns": {k: ds.meta["columns"].get(k, ds.meta["columns"]["f0"])
                                   for k in cols}}
    mixed, rule = Dataset(ds.id, ds.t, cols, meta), normalize(members[0][4])
    own = M.fingerprint(rule, mixed)
    out["mixed"] = {str(r): round(M.similarity(own, M.fingerprint(normalize(edit(
        members[0][4], "source", f"m{int(100 * r)}")), mixed)), 4) for r in MIXES}
    base = {m[0]: prints[i] for i, m in enumerate(members) if m[2] == "base"}
    out["ambiguous"] = {}
    for i, m in enumerate(members):
        if m[2] == "ambiguous":
            s = None if prints[i] is None or base[m[0]] is None else M.similarity(prints[i], base[m[0]])
            out["ambiguous"].setdefault(m[3], []).append(None if s is None else round(s, 4))
    return out


# -- (b) wrapping a rule in a condition or a constant factor ---------------------------------------
def wrap_world(seed, threshold=C.DEFAULT_SIMILARITY):
    """A planted world and two families declared first in ledgers of their own: six rules on
    the planted column, and the same six plus vacuous wrappers. Counts candidates, reserve
    budgets (concept keys among the promoted) and behavioural clusters among the promoted."""
    ds, _ = worlds.make_world("linear", seed, ROWS, 0.2)
    plain = search.grid("P", ds.id, ("f2",), (7,))
    wrapped = [dict(s, family="W") for s in copy.deepcopy(plain)]
    wrapped += [dict(edit(s, "condition"), family="W") for s in plain if "condition" not in s]
    wrapped += [dict(edit(s, "factor"), family="W") for s in plain]
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _lab(tmp, ds)
        for name, specs in (("P", plain), ("W", wrapped)):
            with Ledger(tmp / f"{name}.jsonl", fsync=False) as ledger:
                eng = _engine(ledger, tmp)
                eng.open_family(name, "declared first", "q", WHO, "fixed", specs)
                for s in specs:
                    eng.run(s)
                ev = eng.evaluate_family(name)
                keys = eng.decide(name)["promoted"]
                promoted = [ledger.trials[k]["spec"] for k in keys]
                panel, cache = eng.broker.dataset(ds.id)[0], {}
                prints = [M.fingerprint(n, panel, cache) for n in promoted]
                b1, old = 0, set()             # baseline B1: one candidate per B1 concept key
                for r in sorted(_b1_passes(eng, name), key=lambda r: (r["p_sign_flip"], -abs(r["t_batch"]))):
                    key = _b1_concept(ledger.trials[r["trial_key"]]["spec"])
                    b1 += key not in old
                    old.add(key)
                out[name] = {"candidates": len(keys), "budgets": len({concept_key(n) for n in promoted}),
                             "clusters": len(set(M.clusters(prints, threshold))),
                             "b1_candidates": b1, "b1_budgets": len(old)}
    return out


# -- (c), (d) merge: random shards, every arrival order -------------------------------------------
def merge_world(seed):
    rng = np.random.default_rng([NAMESPACE, 4, seed])
    ds, _ = worlds.make_world("linear", seed, 1600, 0.2)
    specs = search.grid("F", ds.id, ("f1", "f2", "f5"), (7,))
    parts = [[] for _ in range(3)]
    for s in specs:                            # every spec in one to three shards
        for j in rng.choice(3, int(rng.integers(1, 4)), replace=False):
            parts[int(j)].append(s)
    conflict = bool(rng.random() < 0.5)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _lab(tmp, ds, 1200)

        def declare(engine):
            return engine.open_family("F", "one universe", "q", WHO, "fixed", specs)
        paths = []
        for j, part in enumerate(parts):
            paths.append(tmp / f"shard{j}.jsonl")
            with Ledger(paths[-1], fsync=False) as ledger:
                eng = _engine(ledger, tmp)
                declare(eng)
                eng.run_all(part)
        clash = None
        if conflict:                           # a shard that reports another result for one trial
            src = Ledger(next(p for p, part in zip(paths, parts) if part), writer=False).records()
            start = next(r["body"] for r in src if r["kind"] == "trial_reserved")
            done = next(r["body"] for r in src if r["kind"] == "trial_completed")
            clash, forged = start["trial_key"], sha256_hex(f"forged-{seed}".encode())
            paths.append(tmp / "forged.jsonl")
            with Ledger(paths[-1], fsync=False) as ledger:
                ledger.append("family_opened", src[1]["body"])
                ledger.append("trial_reserved", start)
                ledger.append("trial_completed", {**done, "result_sha256": forged})
        digests, idempotent, reported, granted = set(), True, True, None
        for n, order in enumerate(itertools.permutations(paths)):
            with Ledger(tmp / f"target{n}.jsonl", fsync=False) as ledger:
                eng = _engine(ledger, tmp)
                declare(eng)
                reports = [merge(ledger, p) for p in order]
                head = ledger.head()
                idempotent &= all(merge(ledger, p)["appended"] == 0 for p in order) \
                    and ledger.head() == head
                found = {c["trial_key"] for r in reports for c in r["conflicts"]}
                reported &= found == ({clash} if conflict else set())
                digests.add(state_digest(ledger))
                complete = ledger.family_counts("F")["completed"] == len(specs) - conflict
                if n == 0 and not conflict:    # one ledger holds the reserve budget
                    eng.evaluate_family("F")
                    keys = eng.decide("F")["promoted"]
                    if keys:
                        candidate = eng.freeze(keys[0])["body"]["candidate"]
                        judge = _engine(ledger, tmp, "evaluate")
                        for _ in range(5):
                            judge.reserve_check(candidate, tmp / "vault")
                        granted = ledger.reserve_queries(1)
    return {"order_independent": len(digests) == 1, "idempotent": idempotent,
            "conflict_reported": reported, "complete": complete, "conflict": conflict,
            "orders": n + 1, "reserve_granted": granted}


# -- (f) canaries in protected records --------------------------------------------------------------
def canary_world(seed):
    rng = np.random.default_rng([NAMESPACE, 5, seed])
    word = lambda: "CANARY" + "".join(rng.choice(list("0123456789abcdef"), 16))
    number = lambda: float(rng.uniform(0.1, 0.9))
    ds, _ = worlds.make_world("linear", seed, 2000, 0.2)
    planted = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _lab(tmp, ds, 1500)
        with Ledger(tmp / "ledger.jsonl", fsync=False) as ledger:
            eng, judge = _engine(ledger, tmp), _engine(ledger, tmp, "evaluate")
            eng.measure(ds.id)
            specs = search.grid("F", ds.id, ("f1", "f2"), (7,))
            eng.open_family("F", "t", "q", WHO, "fixed", specs)
            eng.run_all(specs)
            eng.evaluate_family("F")
            keys = eng.decide("F")["promoted"]
            add = lambda x: planted.append(x) or x
            if keys:
                candidate = eng.freeze(keys[0], {"plan": add(word())})["body"]["candidate"]
                look = judge.reserve_check(candidate, tmp / "vault")
                planted.extend(v for k, v in look.items() if k in ("detail_sha256", "content_sha256", "zones"))
            ledger.append("access", {"generation": 1, "concept": add(word()), "candidate": add(word()),
                                     "outcome": add(word()), "p_one_sided": add(number())})
            judge.open_family("EVAL", add(word()), "q", WHO, "adaptive")
            seen = judge.run(dict(search.grid("EVAL", ds.id, ("f5",), (7,))[0], family="EVAL"))
            planted += [seen["trial_key"], seen["result"]["result"]["timing_cov"]]
            C.note(ledger, "annotation", text=add(word()))
            told = dict(edit(specs[0], "jitter_window", 77), family="LATE", title=add(word()),
                        extensions={"hint": add(word()), "p": add(number())})
            eng.open_family("LATE", add(word()), add(word()), WHO, "adaptive")
            eng.run(told)
            M.close_family(ledger, "F", "completed", add(word()))
            pack = M.context_pack(ledger)
            text = canonical(pack).decode()
    leaked = [x for x in planted if (x if isinstance(x, str) else repr(x)) in text]
    return {"planted": len(planted), "leaked": len(leaked), "trials_in_pack": len(pack["trials"])}


# -- report -------------------------------------------------------------------------------------------
def _rate(k, n):
    lo, hi = wilson(int(k), int(n))
    return {"k": int(k), "n": int(n), "rate": round(k / n, 4) if n else None,
            "ci95": [round(float(lo), 4), round(float(hi), 4)]}


def _map(fn, tasks, workers):
    with ProcessPoolExecutor(workers) as pool:
        return list(pool.map(fn, tasks, chunksize=4))


def _code():
    files = {f: sha256_hex((ROOT / f).read_bytes().replace(b"\r\n", b"\n")) for f in CODE}
    return {"files": files, "sha256": digest(files), "compute_fingerprint": P.compute_fingerprint()}


def _clusters(res, thresholds):
    out = {}
    for th in map(str, thresholds):
        c = {k: sum(r["by"][th][k] for r in res) for k in res[0]["by"][th] if k != "perfect"}
        out[th] = {"pairs": c,
                   "precision": round(c["tp"] / max(1, c["tp"] + c["fp"]), 6),
                   "recall": round(c["tp"] / max(1, c["tp"] + c["fn"]), 6),
                   "recall_by_tier": {t: round(c[f"{t}_tp"] / max(1, c[f"{t}_tp"] + c[f"{t}_fn"]), 6)
                                      for t in TIERS},
                   "related_pairs_merged": round(c["related_merged"] / max(1, c["related"]), 6),
                   "spec_sets_recovered_exactly": _rate(sum(r["by"][th]["perfect"] for r in res),
                                                        len(res))}
    amb = {}
    for kind in AMBIGUOUS:
        s = np.array([x for r in res for x in r["ambiguous"][kind] if x is not None])
        amb[kind] = {"pairs": int(len(s)), "median_similarity": round(float(np.median(s)), 3),
                     "share_at_or_above": {str(th): round(float((s >= th).mean()), 4)
                                           for th in thresholds}}
    mixes = {}
    for r in map(str, MIXES):
        s = np.array([x["mixed"][r] for x in res])
        mixes[r] = {"pairs": int(len(s)), "median_similarity": round(float(np.median(s)), 3),
                    "share_at_or_above": {str(th): round(float((s >= th).mean()), 4)
                                          for th in thresholds}}
    return {"spec_sets": len(res), "members_per_set": res[0]["members"],
            "missing_fingerprints": sum(r["missing"] for r in res),
            "thresholds": out, "unlabelled_edits_vs_their_base": amb,
            "unlabelled_same_rule_on_a_column_correlated_with_its_own": mixes}


def tune(sims, workers):
    """Threshold of "same bet", on tuning seeds only.

    Two criteria are evaluated and both are written out. The first was fixed before the tuning
    run. The second replaced it after the tuning table was seen and before any report seed was
    run: a missed duplicate lets a re-parameterised rule count as a new bet, which is the
    failure this task exists to prevent, while a false merge only holds a candidate back, so no
    missed duplicate is tolerated on the tuning sets.
    """
    seeds = range(TUNING + 20_000, TUNING + 20_000 + sims)
    table = _clusters(_map(cluster_world, [(s, THRESHOLDS) for s in seeds], workers), THRESHOLDS)
    rows = {th: table["thresholds"][str(th)] for th in THRESHOLDS}
    first = [th for th in THRESHOLDS if rows[th]["precision"] >= 0.99
             and min(rows[th]["recall_by_tier"].values()) >= 0.99]
    second = [th for th in THRESHOLDS if rows[th]["spec_sets_recovered_exactly"]["k"] == sims]
    return {"format": "btc-lab/mem01-tuning/1", "seeds": [seeds[0], seeds[-1]],
            "declared_before_the_run": {
                "criterion": "largest threshold on the grid with pair recall >= 0.99 in every "
                             "tier and precision >= 0.99",
                "chosen": max(first) if first else None},
            "adopted": {
                "criterion": "largest threshold on the grid at which every tuning spec set is "
                             "recovered exactly: no missed duplicate and no false merge",
                "chosen": max(second) if second else None},
            "in_code": C.DEFAULT_SIMILARITY, "clusters": table, "code": _code()}


def report(scale, workers):
    n = lambda x: max(4, int(x * scale))
    seeds = lambda stream, count: range(REPORT + stream * 10_000, REPORT + stream * 10_000 + count)
    out = {"format": "btc-lab/mem01-integrated-diagnostic/2",
           "reference": "B1 numerical counterfactual conditional on current declared families",
           "scientific_acceptance": False, "code": _code(), "threshold": C.DEFAULT_SIMILARITY,
           "environment": {"python": platform.python_version(), "numpy": np.__version__},
           "seeds": {"report_base": REPORT, "tuning_base": TUNING, "namespace": NAMESPACE}}
    res = _map(guard_world, seeds(0, n(1000)), workers)
    guard = {"worlds": len(res), "honest_family_declared_first": _rate(
        sum(r["honest"]["implemented"] for r in res), len(res)),
        "honest_family_guard_clean": all(r["honest"]["clean"] for r in res), "redeclared": {}}
    for mode, _, _ in REDECLARED:
        for k in (1, 3, 5):
            fam = f"{mode}{k}"
            guard["redeclared"][fam] = {
                **{rule: _rate(sum(r[fam][rule] for r in res), len(res))
                   for rule in ("b1", "exact_only", "behaviour", "implemented")},
                "median_similarity_to_closest_examined_rule":
                    round(float(np.median([r[fam]["closest"] for r in res])), 3)}
    out["a_declaration_guard"] = guard
    res = _map(campaign_world, seeds(1, n(1000)), workers)
    out["campaign_level"] = {
        "worlds": len(res), "declared_total": ALPHA, "families": 3,
        "any_promotion_with_declared_split": _rate(sum(r["split"] for r in res), len(res)),
        "any_promotion_each_family_at_policy_level": _rate(
            sum(r["each_at_policy_level"] for r in res), len(res)),
        "any_b1_numerical_hit_each_family_at_policy_level": _rate(
            sum(r["b1_each_at_policy_level"] for r in res), len(res)),
        "bound_recorded": sorted({r["bound"] for r in res})}
    res = _map(wrap_world, seeds(3, n(500)), workers)
    more = lambda key, ref="candidates": sum(r["W"][key] > r["P"][ref] for r in res)
    out["b_vacuous_wrappers"] = {
        "worlds": len(res), "worlds_with_a_promotion": sum(r["P"]["candidates"] > 0 for r in res),
        "more_candidates_than_unwrapped": _rate(more("candidates"), len(res)),
        "more_reserve_budgets_than_unwrapped": _rate(more("budgets", "budgets"), len(res)),
        "more_clusters_than_unwrapped": _rate(more("clusters", "clusters"), len(res)),
        "unwrapped_family_promotes_the_planted_column_more_than_once": {
            "implemented": _rate(sum(r["P"]["candidates"] > 1 for r in res), len(res)),
            "b1_rule": _rate(sum(r["P"]["b1_candidates"] > 1 for r in res), len(res))},
        "wrapped_family_opens_more_than_one_reserve_budget": {
            "implemented": _rate(sum(r["W"]["budgets"] > 1 for r in res), len(res)),
            "b1_rule": _rate(sum(r["W"]["b1_budgets"] > 1 for r in res), len(res))}}
    res = _map(merge_world, seeds(4, n(200)), workers)
    looked = [r["reserve_granted"] for r in res if r["reserve_granted"] is not None]
    out["c_d_merge"] = {
        "configurations": len(res), "with_a_conflicting_shard": sum(r["conflict"] for r in res),
        "arrival_orders_each": sorted({r["orders"] for r in res}),
        **{k: _rate(sum(r[k] for r in res), len(res))
           for k in ("order_independent", "idempotent", "conflict_reported", "complete")},
        "reserve_queries_granted_after_five_requests": {
            "ledgers": len(looked), "values": sorted(set(looked)),
            "policy_limit": P.load()["reserve"]["queries_per_concept"]}}
    res = _map(cluster_world, [(s, (C.DEFAULT_SIMILARITY,)) for s in seeds(2, n(200))], workers)
    out["e_clusters"] = _clusters(res, (C.DEFAULT_SIMILARITY,))
    res = _map(canary_world, seeds(5, n(200)), workers)
    out["f_context_packs"] = {
        "ledgers": len(res), "canaries_planted": sum(r["planted"] for r in res),
        "canaries_found_in_a_pack": sum(r["leaked"] for r in res),
        "packs_with_a_leak": _rate(sum(r["leaked"] > 0 for r in res), len(res)),
        "trials_per_pack": sorted({r["trials_in_pack"] for r in res})}
    return out


# -- permanent tests: one world per measurement, expected values --------------------------------------
@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class AcceptanceWorldsTest(unittest.TestCase):
    def test_probe_c_and_two_ways_around_an_exact_match_guard(self):
        got = guard_world(TEST + 1)
        self.assertEqual(got["honest"], {"implemented": False, "clean": True})
        self.assertEqual({k: v["implemented"] for k, v in got.items() if k != "honest"},
                         dict.fromkeys([f"{m}{k}" for m, _, _ in REDECLARED for k in (1, 3, 5)], False))
        # Baseline B1 promotes the best of 102 declared alone; nudging one threshold or halving
        # the windows gets past a guard that only knows exact repeats.
        self.assertEqual({k: (v["b1"], v["exact_only"], v["behaviour"]) for k, v in got.items()
                          if k.endswith("1")},
                         {"exact1": (True, False, False), "nudged1": (True, True, False),
                          "halved1": (True, True, True)})

    def test_campaign_split_on_one_world(self):
        got = campaign_world(TEST + 2)
        # Historical B1 had no hit. Preserve that check on the historical statistic.
        self.assertFalse(got["b1_each_at_policy_level"])
        # Current numerical hits may change. The campaign's declared level and actual
        # split decision must not be confused with that unsplit counterfactual.
        self.assertFalse(got["split"])
        self.assertEqual((got["bound"], got["quantified"]), (0.1, 3))
        self.assertFalse(got["split"] and not got["each_at_policy_level"])

    def test_wrappers_on_one_world(self):
        wrap = wrap_world(TEST + 3)
        self.assertEqual((wrap["P"]["candidates"], wrap["W"]["candidates"], wrap["W"]["budgets"],
                          wrap["W"]["clusters"]), (1, 1, 1, 1))
        self.assertEqual(wrap["P"]["b1_candidates"], 2)     # baseline B1 promoted f2 twice

    def test_merge_on_two_worlds(self):
        self.assertEqual(merge_world(TEST + 4), {
            "order_independent": True, "idempotent": True, "conflict_reported": True,
            "complete": True, "conflict": True, "orders": 24, "reserve_granted": None})
        self.assertEqual(merge_world(TEST + 8), {
            "order_independent": True, "idempotent": True, "conflict_reported": True,
            "complete": True, "conflict": False, "orders": 6, "reserve_granted": 2})

    def test_canaries_on_one_world(self):
        self.assertEqual(canary_world(TEST + 6), {"planted": 18, "leaked": 0, "trials_in_pack": 14})

    def test_known_duplicates_are_clustered_and_independent_columns_are_not(self):
        got = cluster_world((TEST + 7, (C.DEFAULT_SIMILARITY,)))
        c = got["by"][str(C.DEFAULT_SIMILARITY)]
        self.assertEqual((got["members"], got["missing"], c["fp"], c["fn"], c["perfect"]),
                         (126, 0, 0, 0, True))
        self.assertEqual(c["tp"] + c["tn"] + c["related"], 126 * 125 // 2)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--tune", action="store_true")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    result = tune(max(4, int(30 * a.scale)), a.workers) if a.tune else report(a.scale, a.workers)
    text = json.dumps(result, indent=1, sort_keys=True)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8", newline="\n")
    else:
        print(text)


if __name__ == "__main__":
    if {"--report", "--tune"} & set(sys.argv[1:]):
        main(sys.argv[1:])
    else:
        unittest.main()
