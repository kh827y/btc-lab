import sys, time, json, numpy as np
from concurrent.futures import ProcessPoolExecutor
from lab import stat05 as X, stat02_run as R2, engine as G

KEEP = ("x90_raw", "x98_raw", "x98_z90", "x995_raw", "x999_raw", "fb90_raw", "fb98_raw", "fb98_z90", "fb995_raw",
        "vol_raw", "value_low", "x90_z90_in_state")


def specs_of(src, kind):
    name = {"stress": "stress", "stat02": kind, "market": "market", "lab": "power"}[src]
    specs = R2.specset(name)
    if src == "stress":
        specs = [n for n in specs if n["extensions"]["rule"] in KEEP]
    only = __import__("os").environ.get("ONLY")
    if only:
        specs = [n for n in specs if any(n["extensions"]["rule"].startswith(x) for x in only.split(","))]
    return specs


def wkind(src, kind):
    if src == "market":
        return () if kind == "null" else (("regime_drift", 0.003),)
    return kind


def chunk(task):
    src, kind, rows, seeds, reps, opts, seed0 = task
    specs = specs_of(src, kind)
    acc = {}
    for s in seeds:
        ds, _ = R2.world(src, wkind(src, kind), X.world_seed(seed0 + s), 0.0, rows)
        eta = X.signs(reps, rows, seed0 + s)
        cache = {}
        series = [G.compute(n, ds, cache=cache) for n in specs]
        res = X.test_many(specs, ds, series, eta, {}, opts)
        for n, r in zip(specs, res):
            key = f'{n["extensions"]["rule"]}|h{n["target"]["horizon"]}'
            a = acc.setdefault(key, [0, 0, 0, 0, 0.0, 0.0, 0.0, {}])
            a[0] += 1
            if r["eligible"]:
                a[1] += 1
                a[2] += r["p_upper"] <= 0.05
                a[3] += r["p_lower"] <= 0.05
                a[4] += r["t"]
                a[5] += r["t"] ** 2
                a[6] += r["share"]
            else:
                w = r["reasons"][-1][:40]
                a[7][w] = a[7].get(w, 0) + 1
    return acc


def run(src, kind, rows, sims, reps, opts, seed0):
    t0 = time.time()
    tasks = [(src, kind, rows, list(range(a, min(a + 10, sims))), reps, opts, seed0) for a in range(0, sims, 10)]
    with ProcessPoolExecutor(2) as pool:
        got = list(pool.map(chunk, tasks))
    acc = {}
    for g in got:
        for k, a in g.items():
            b = acc.setdefault(k, [0, 0, 0, 0, 0.0, 0.0, 0.0, {}])
            for i in range(7):
                b[i] += a[i]
            for w, c in a[7].items():
                b[7][w] = b[7].get(w, 0) + c
    print(f"# {src}/{kind} rows={rows} sims={sims} reps={reps} opts={opts} seed0={seed0} elapsed={time.time()-t0:.0f}s")
    rules = {}
    for key, a in acc.items():
        rule, h = key.split("|h")
        rules.setdefault(rule, {})[int(h)] = a
    for rule, by in sorted(rules.items()):
        hs = sorted(by)
        e = [max(by[h][1], 1) for h in hs]
        f = lambda i, s=100: "/".join(f"{s*by[h][i]/x:.1f}" for h, x in zip(hs, e))
        why = {}
        for h in hs:
            for w, c in by[h][7].items():
                why[w[:22]] = why.get(w[:22], 0) + c
        print(f"{rule:17s} el {by[hs[0]][1]:4d} up {f(2)} lo {f(3)} mt " + "/".join(f"{by[h][4]/x:+.2f}" for h, x in zip(hs, e))
              + f" sd {(by[hs[0]][5]/e[0])**.5:.2f} sh {by[hs[0]][6]/e[0]:.2f} {why if why else ''}")


if __name__ == "__main__":
    a = sys.argv
    run(a[1], a[2], int(a[3]), int(a[4]), int(a[5]), json.loads(a[6]) if len(a) > 6 else {},
        int(a[7]) if len(a) > 7 else 0)
