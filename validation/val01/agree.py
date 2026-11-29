"""VAL-01 stage `agree`: independent implementation against the lab on fixed inputs.

Acceptance: statistics agree to 1e-9 on at least three fixed inputs, or the discrepancy is
explained. Each input is a (world, seed, rows, spec or family) with a fixed seed, so the
comparison is reproducible. The lab is called through harness.Lab; the independent side sees
only numpy columns.
"""
import numpy as np

import harness as H
import indep as I
import worlds as W

TOL = 1e-9
SEED = W.FIXED_SEED0


def _diff(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.shape != b.shape:
        return float("inf")
    if a.size == 0:
        return 0.0
    both_nan = np.isnan(a) & np.isnan(b)
    return float(np.max(np.where(both_nan, 0.0, np.abs(a - b))))


def lab_signs(q, reps, seed):
    """The lab's drawing convention for sign patterns (evaluate.sign_flip_t), reproduced so the
    random-pattern branch can be compared exactly. This is the one convention taken from the
    code rather than from a written definition."""
    if 2 ** q <= 2 * (reps + 1):
        return I.exhaustive_signs(q)
    flips = np.random.default_rng(seed).random((reps, q)) < 0.5
    return np.vstack([np.ones(q), np.where(flips, -1.0, 1.0)])


def single_case(name, world, seed, rows, n, params=None):
    ds, _ = W.make(world, seed, rows, **(params or {}))
    (d, gap, lo), s = H.Lab.series(n, ds)
    q = H.E.batches(len(d), gap)
    lab = H.E.batch_means(d, q, gap)
    cols, lags = H.columns_of(ds)
    mine = I.series(n, cols, lags, ds.t)
    mq = I.n_batches(len(mine["values"]), mine["gap"])
    mt = I.t_test(I.batch_means(mine["values"], mq, mine["gap"])[:, 0])
    out = {"case": name, "kind": "single", "world": world, "seed": seed, "rows": rows,
           "title": n["title"], "target": n["target"]["kind"], "step": n["data"]["step"],
           "terms": int(len(d)), "lab": {"q": int(q), "gap": int(gap), "t": lab["t"],
                                          "p_two": lab["p_two"]},
           "independent": {"q": int(mq), "gap": int(mine["gap"]), "t": mt["t"],
                           "p_two": mt["p_two"]},
           "max_abs_diff": {"series": _diff(d, mine["values"]), "t": abs(lab["t"] - mt["t"]),
                            "p_two": abs(lab["p_two"] - mt["p_two"]),
                            "valid_rows": int((s["valid"] != mine["valid"]).sum()),
                            "first_bar": 0 if lo is None else abs(int(lo) - mine["first"])}}
    worst = max(out["max_abs_diff"].values())
    out["agree"] = bool(q == mq and gap == mine["gap"] and worst <= TOL)
    return out


def family_case(name, world, seed, rows, specs, reps=H.FLIPS, flip_seed=0, params=None):
    ds, _ = W.make(world, seed, rows, **(params or {}))
    fam = H.Lab.family(specs, ds, flip_seed, reps)
    live = [specs[i] for i in fam["live"]]
    cols, lags = H.columns_of(ds)
    M, gap = I.family_matrix(live, cols, lags, ds.t)
    sides = [{"+": 1, "-": -1, "any": 0}[n["hypothesis"]["expected_sign"]] for n in live]
    out = {"case": name, "kind": "family", "world": world, "seed": seed, "rows": rows,
           "members": len(live), "sides": sorted(set(sides)),
           "lab": {"q": fam["q"], "gap": fam["gap"], "rows": fam["rows"],
                   "p_global": fam["p_global"]}}
    # Same gap as the lab first, so a difference in the purge rule cannot hide other differences.
    q = I.n_batches(len(M), fam["gap"])
    signs = lab_signs(q, reps, flip_seed)
    mine = I.flip_max_t(I.batch_means(M, q, fam["gap"]), signs, sides)
    out["patterns"] = "exhaustive" if len(signs) == 2 ** q else f"{reps} random + observed"
    out["independent_with_lab_gap"] = {"q": int(q), "rows": int(len(M)),
                                       "p_global": mine["p_global"]}
    out["max_abs_diff"] = {"t": _diff(fam["t"], mine["t"]), "p_adj": _diff(fam["p_adj"], mine["p_adj"]),
                           "rows": abs(fam["rows"] - len(M))}
    out["agree"] = bool(q == fam["q"] and max(out["max_abs_diff"].values()) <= TOL)
    out["purge_gap"] = {"lab": fam["gap"], "written_definition": int(gap),
                        "same": bool(gap == fam["gap"])}
    if len(signs) != 2 ** q:
        # The drawing convention is the lab's. With patterns from an unrelated generator the
        # p-values must agree within Monte Carlo error of the pattern draw.
        other = np.random.default_rng([W.NAMESPACE, 99, seed]).choice((-1.0, 1.0), (reps, q))
        alt = I.flip_max_t(I.batch_means(M, q, fam["gap"]), np.vstack([np.ones(q), other]), sides)
        se = np.sqrt(np.maximum(fam["p_adj"] * (1 - fam["p_adj"]), 1.0 / (reps + 1))
                     * 2 / (reps + 1))
        out["own_random_patterns"] = {
            "p_global": alt["p_global"],
            "max_abs_diff_p_adj": _diff(fam["p_adj"], alt["p_adj"]),
            "max_diff_in_standard_errors": float(np.max(np.abs(fam["p_adj"] - alt["p_adj"]) / se))}
    return out


def cases():
    rule, spec = H.rule, H.spec
    stepped = spec("f1 z30 score, weekly, in regime, h7",
                   [{"name": "x", "source": "f1", "transforms": H.Z(30)},
                    {"name": "r", "source": "regime", "transforms": []}], H.ONE,
                   {"kind": "score"}, 7, step=7, lag=2,
                   condition={"feature": "r", "op": ">", "value": 0.0})
    product = spec("f2*f4 z90 product>0 h28",
                   [{"name": "a", "source": "f2", "transforms": H.Z(90)},
                    {"name": "b", "source": "f4", "transforms": H.Z(90)}],
                   {"kind": "product", "features": ["a", "b"]}, H.GT(0.0), 28)
    out = [
        single_case("S1 exogenous level rule, per-bar series", "mds", SEED + 1, 2500,
                    rule("f3_z90", 28)),
        single_case("S2 price-derived dip rule, 90-bar horizon", "mds", SEED + 2, 1500,
                    rule("dip_rank365", 90)),
        single_case("S3 score position, weekly step, lag 2, regime condition", "mds", SEED + 3,
                    2500, stepped),
        single_case("S4 product signal with 20% of feature values missing in blocks", "mds",
                    SEED + 4, 2500, product, {"missing": 0.2}),
        single_case("S5 rare on-state, jumpy returns", "mds", SEED + 5, 3000, rule("f3_rare", 28),
                    {"innov": "jump", "vol": "const"}),
        single_case("S6 forward_min_return, per-decision series, step 1", "mds", SEED + 6, 2500,
                    rule("f3_raw", 28, kind="forward_min_return")),
        single_case("S7 forward_min_return, per-decision series, step 7", "mds", SEED + 7, 2500,
                    rule("f3_raw", 28, kind="forward_min_return", step=7)),
        single_case("S8 short sample, four batches", "mds", SEED + 8, 260, rule("f0_raw", 7)),
        family_case("F1 lab grid of 102, random sign patterns", "mds", SEED + 11, 2500,
                    H.grid102()),
        family_case("F2 lab grid of 102, 520 rows, exhaustive patterns", "mds", SEED + 12, 520,
                    H.grid102()),
        family_case("F3 price rules with mixed one- and two-sided hypotheses", "mds", SEED + 13,
                    2500, H.price_family("+", "any")),
        family_case("F4 forward_min_return family, step 1", "mds", SEED + 14, 2500,
                    H.raw_family("forward_min_return", 1, (28,))),
        family_case("F5 forward_min_return family, step 7", "mds", SEED + 15, 2500,
                    H.raw_family("forward_min_return", 7, (28,))),
    ]
    return out


def run():
    done = cases()
    explained = []
    for c in done:
        if c["kind"] == "family" and not c["purge_gap"]["same"]:
            explained.append(
                f"{c['case']}: the lab purges {c['purge_gap']['lab']} rows of a calendar-row "
                f"matrix where the written rule (no shared prices between batches) needs "
                f"{c['purge_gap']['written_definition']}; with the lab's gap imposed the "
                "statistics agree")
    return {"tolerance": TOL, "cases": done,
            "agreeing": sum(c["agree"] for c in done), "of": len(done),
            "explained_discrepancies": explained,
            "accepted": bool(sum(c["agree"] for c in done) >= 3
                             and all(c["agree"] for c in done))}


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=1, default=float))
