"""STAT-04: fabricated ICD-G measurement files for tests and for the builder's fixtures.

    python -m lab.stat04_fixtures docs/lab/results/stat04/fixtures

Every number here is invented to exercise `lab.stat04`. Nothing is simulated, no method is
measured, and a matrix built from these files says nothing about any statistic. The method id of
every fabricated file says so. Random choices use `numpy.random.default_rng([125, stream, seed])`
with seeds below 1 000 000 (DESIGN.md section 13).
"""
import json
import sys
from pathlib import Path

import numpy as np

NAMESPACE = 125
STREAM = {"validator": 0, "builder": 1, "monotone": 2, "family": 3, "fixtures": 4, "enforcement": 5}
METHOD = "fabricated-fixture (STAT-04 test input, not a method, not evidence)"
CODE = "0" * 63 + "1"
PROTOCOL = "a" * 40
FOREIGN = "b" * 40
WORLDS = ("w_indep", "w_garch", "w_regime", "w_ar", "w_heavy")


def rng(stream, seed):
    return np.random.default_rng([NAMESPACE, STREAM[stream], int(seed)])


def single(world="w_indep", rule="r1", cls="exogenous", horizon=7, bars=1000, tau=32.0, eligible=3000,
           upper=0.05, lower=0.05, two=0.05, mean_t=0.0, dropped=None, true_null=True, class_true=None):
    """One single record. `upper`, `lower`, `two` are rates (float) or counts (int)."""
    def count(x):
        return x if type(x) is int else int(round(x * eligible))
    dropped = dict(dropped or {})
    return {"world": world, "true_null": true_null, "rule": rule, "class_true": class_true,
            "class_assigned": cls, "horizon": horizon, "bars": bars, "tau": tau,
            "seen": eligible + sum(dropped.values()), "eligible": eligible, "dropped": dropped,
            "upper": count(upper), "lower": count(lower), "two_sided": count(two),
            "sum_t": float(mean_t * eligible), "sum_t2": float(eligible * (1.0 + mean_t * mean_t))}


def family(world="w_indep", name="grid", size=48, horizon=7, bars=2400, eligible=2500, seen=None,
           false05=0.04, false10=0.08, true05=0, true10=0, admitted=1.0, class_mix=None, tier_mix="default",
           true_null=True):
    """One family record. `admitted` is the mean share of members that take part."""
    def count(x):
        return x if type(x) is int else int(round(x * eligible))
    out = {"world": world, "true_null": true_null, "family": name, "size": size, "horizon": horizon,
           "bars": bars, "seen": eligible if seen is None else seen, "eligible": eligible,
           "any_false_05": count(false05), "any_false_10": count(false10), "any_true_05": count(true05),
           "any_true_10": count(true10), "admitted_members": int(round(admitted * size * eligible)),
           "class_mix": dict(class_mix or {"exogenous": size})}
    if tier_mix == "default":
        tier_mix = {"40": size}
    if tier_mix is not None:
        out["tier_mix"] = dict(tier_mix)
    return out


def measurement(single_records=(), family_records=(), method=METHOD, code=CODE, protocol=PROTOCOL,
                namespace=NAMESPACE, seed_block=(50_000_000, 50_099_999)):
    return {"schema": "btc-lab/measurement/1", "method": method, "code_sha256": code,
            "protocol_commit": protocol, "namespace": namespace, "seed_block": list(seed_block),
            "nominal": 0.05, "single": list(single_records), "family": list(family_records)}


def dump(doc):
    """The bytes of a measurement file: sorted keys, LF line ends."""
    return (json.dumps(doc, indent=1, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def product(cls="exogenous", horizon=7, bars=(600, 1100, 2100, 3900), taus=(12.0, 22.0, 41.0, 78.0),
            worlds=WORLDS, jitter=None, **fields):
    """A product design: rules of graded memory x sample sizes in every world, all passing unless
    `fields` say otherwise. `jitter` (a Generator) scatters the realised memory by a few percent."""
    out = []
    for world in worlds:
        for i, tau in enumerate(taus):
            for b in bars:
                t = None if tau is None else float(tau * (1.0 + (0.04 * (jitter.random() - 0.5) if jitter else 0.0)))
                out.append(single(world, f"{cls}_rule{i}", cls, horizon, b, t, **fields))
    return out


def fixture_files():
    """{name: document} of the committed fixtures: one reporting file of a passing product design
    with a failing corner, a short design and a family block; one foreign file that only refuses."""
    g = rng("fixtures", 1)
    records = product("exogenous", 7, jitter=g) + product("exogenous", 28, taus=(22.0, 41.0, 78.0), jitter=g)
    records += product("price_path", 7, taus=(None,), jitter=g)
    # a failing corner: slow weights on the shortest sample, in one world only
    records.append(single("w_regime", "exogenous_slow", "exogenous", 7, 600, 150.0, upper=0.09, mean_t=0.05))
    # a responsive block that passes two-sided and fails one tail
    records += product("responsive", 7, taus=(22.0, 41.0), lower=0.075, mean_t=-0.15, two=0.05, jitter=g)
    # a design in which a few simulations were given another class, and one that is short
    records.append(single("w_indep", "exogenous_rule1", "responsive", 7, 1100, 23.0, eligible=9, upper=1, lower=0,
                          two=1))
    records.append(single("w_ar", "price_short", "price_path", 28, 1100, None, eligible=1700,
                          dropped={"no variation on a randomised path": 300}))
    records.append(single("w_indep", "exogenous_rule0", "exogenous", 7, 1100, 12.5, true_null=False, upper=0.4,
                          two=0.3, mean_t=1.2, eligible=2000) | {"world": "w_effect"})
    families = [family(w, "grid48", 48, 7, 2400, tier_mix={"40": 30, "80": 18}) for w in WORLDS]
    families += [family(w, "grid48", 48, 28, 2400) for w in WORLDS[:3]]                       # too few worlds
    families += [family(w, "level12", 12, 7, 2400, admitted=0.0, false05=0, false10=0, tier_mix={})
                 for w in WORLDS]
    families.append(family("w_garch", "grid48_notier", 48, 7, 2400, tier_mix=None))
    main = measurement(records, families, seed_block=(50_000_000, 50_099_999))
    probe = single("w_attack", "exogenous_probe", "exogenous", 28, 2100, 60.0, lower=0.09, mean_t=-0.2)
    foreign = measurement([probe], [family("w_attack", "grid48", 48, 7, 2400, false05=0.09, false10=0.16,
                                            tier_mix={"40": 30, "80": 18})],
                          protocol=FOREIGN, namespace=126, seed_block=(50_000_000, 50_009_999))
    return {"fabricated_main.json": main, "fabricated_foreign.json": foreign}


def main(argv=None):
    target = Path((argv if argv is not None else sys.argv[1:])[0])
    target.mkdir(parents=True, exist_ok=True)
    for name, doc in fixture_files().items():
        (target / name).write_bytes(dump(doc))
        print(target / name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
