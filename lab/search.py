"""Programmatic hypothesis generators. May be changed and optimised; nothing here is trusted.

A generator returns complete experiment specs. Whatever it produces is validated, recorded and
judged by the protected core, so a generator can be replaced by a better one, or by a language
model that emits the same contract, without touching how evidence is graded.
"""
from . import CONTRACT

GRID_VERSION = "grid-v1"
VARIANTS = ("z90", "z30", "tail", "absz", "lag10", "regime", "pair")


def _spec(family, dataset, title, features, signal, position, horizon, variant, sources,
          condition=None):
    spec = {
        "contract": CONTRACT, "title": title, "family": family, "evidence_level": "exploratory",
        "question": "Does this state at the daily close predict the forward return relative to "
                    "an always-on position of the same average size?",
        "hypothesis": {"statement": f"{title} is related to the {horizon}-bar forward return.",
                       "expected_sign": "any"},
        "provenance": {"origin": "programmatic", "generator": GRID_VERSION},
        "data": {"dataset": dataset, "zone": "explore"},
        "features": features, "signal": signal, "position": position,
        "target": {"source": "close", "kind": "forward_log_return", "horizon": horizon,
                   "execution_lag": 1},
        "extensions": {"variant": variant, "sources": sources},
    }
    if condition:
        spec["condition"] = condition
    return spec


def grid(family, dataset, features=("f0", "f1", "f2", "f3", "f4", "f5"), horizons=(7, 28)):
    """A fixed family: every single-feature variant and every pairwise sign interaction.

    Covers level, tail, U-shaped, delayed, regime-conditional and interaction relationships
    with 102 configurations for six features and two horizons.
    """
    z = lambda w: [{"op": "zscore", "w": w}]
    gt = lambda v: {"kind": "threshold", "op": ">", "value": v}
    one = {"kind": "feature", "feature": "x"}
    out = []
    for h in horizons:
        for f in features:
            x = lambda t: [{"name": "x", "source": f, "transforms": t}]
            out += [
                _spec(family, dataset, f"{f} z90>0 h{h}", x(z(90)), one, gt(0.0), h, "z90", [f]),
                _spec(family, dataset, f"{f} z30>0 h{h}", x(z(30)), one, gt(0.0), h, "z30", [f]),
                _spec(family, dataset, f"{f} rank90>0.8 h{h}", x([{"op": "rank", "w": 90}]), one,
                      gt(0.8), h, "tail", [f]),
                _spec(family, dataset, f"{f} |z90|>1 h{h}", x(z(90) + [{"op": "abs"}]), one,
                      gt(1.0), h, "absz", [f]),
                _spec(family, dataset, f"{f} z90 lag10>0 h{h}", x(z(90) + [{"op": "lag", "k": 10}]),
                      one, gt(0.0), h, "lag10", [f]),
                _spec(family, dataset, f"{f} z90>0 in regime h{h}",
                      x(z(90)) + [{"name": "r", "source": "regime", "transforms": []}], one,
                      gt(0.0), h, "regime", [f],
                      {"feature": "r", "op": ">", "value": 0.0}),
            ]
        for i, a in enumerate(features):
            for b in features[i + 1:]:
                out.append(_spec(
                    family, dataset, f"{a}*{b} z90 product>0 h{h}",
                    [{"name": "a", "source": a, "transforms": z(90)},
                     {"name": "b", "source": b, "transforms": z(90)}],
                    {"kind": "product", "features": ["a", "b"]}, gt(0.0), h, "pair", [a, b]))
    return out


def generator_descriptor(features, horizons):
    return {"kind": "programmatic", "id": GRID_VERSION,
            "params": {"features": list(features), "horizons": list(horizons)}}
