"""Declared rule families for tournament cells: complete, fixed lists of experiment specs.

A cell that names a family asks "what does this procedure do with these hypotheses on this
world", which is how a known defect is pinned to the rules that trigger it. Families are data:
contract-v1 specs that the unmodified engine validates and computes.
"""
from .. import CONTRACT, search
from ..spec import normalize

DATASET = "world"            # placeholder id: a family is the same computation on every world
_ONE = {"kind": "feature", "feature": "x"}


def _gt(v):
    return {"kind": "threshold", "op": ">", "value": float(v)}


def _lt(v):
    return {"kind": "threshold", "op": "<", "value": float(v)}


def rule(title, source, transforms, position, horizon, variant, group="rules"):
    """One single-feature rule on the `horizon`-bar forward log return, entered one bar later."""
    return normalize({
        "contract": CONTRACT, "title": title, "family": "BENCH01", "evidence_level": "exploratory",
        "question": "Does this state at the daily close predict the forward return relative to "
                    "an always-on position of the same average size?",
        "hypothesis": {"statement": f"{title} is related to the {horizon}-bar forward return.",
                       "expected_sign": "any"},
        "provenance": {"origin": "programmatic", "generator": "bench01-families-v1"},
        "data": {"dataset": DATASET, "zone": "explore"},
        "features": [{"name": "x", "source": source, "transforms": transforms}],
        "signal": _ONE, "position": position,
        "target": {"source": "close", "kind": "forward_log_return", "horizon": horizon,
                   "execution_lag": 1},
        "extensions": {"variant": variant, "sources": [source], "group": group}})


def price_rules(horizons=(7, 28, 90)):
    """Probe A: four rules computed from the price itself. `group` is the direction a trader
    would read into the rule: buy weakness (dip) or follow strength (trend)."""
    out = []
    for h in horizons:
        for name, tr, pos, group in (
                ("trend_z200", [{"op": "zscore", "w": 200}], _gt(0.0), "trend"),
                ("mom_ret90", [{"op": "logret", "k": 90}], _gt(0.0), "trend"),
                ("dip_rank365", [{"op": "rank", "w": 365}], _lt(0.25), "dip"),
                ("dip_ret30", [{"op": "logret", "k": 30}], _lt(-0.15), "dip")):
            out.append(rule(f"{name} h{h}", "close", tr, pos, h, name, group))
    return out


def level_rules(features=("f0", "f1", "f2", "f3", "f4", "f5"), horizons=(28, 90)):
    """Probe B: raw-level, 365-bar z-score and 730-bar rank rules, the forms a valuation
    hypothesis takes. 48 configurations for six features and two horizons."""
    out = []
    for h in horizons:
        for f in features:
            for name, tr, pos in (("raw>0", [], _gt(0.0)), ("raw>1", [], _gt(1.0)),
                                  ("z365>0", [{"op": "zscore", "w": 365}], _gt(0.0)),
                                  ("rank730>0.8", [{"op": "rank", "w": 730}], _gt(0.8))):
                out.append(rule(f"{f} {name} h{h}", f, tr, pos, h, name, "level"))
    return out


def grid(features=("f0", "f1", "f2", "f3", "f4", "f5"), horizons=(7, 28)):
    """The lab's fixed search family (lab.search.grid): 102 configurations for six features.
    Its regime-conditional variants read a column named `regime`."""
    return [normalize(s) for s in search.grid("BENCH01", DATASET, tuple(features), tuple(horizons))]


MARKET_GRID = ("flow", "lev", "val", "slow", "macro", "late")
MARKET_EXOGENOUS = ("flow", "slow", "macro", "late", "brk", "event")


def class_rules(horizon=28):
    """One or two plain rules per feature class of the market panel, for per-class tail rates."""
    out = []
    for f in ("flow", "lev", "val", "slow", "macro", "late", "brk", "rvol"):
        out.append(rule(f"{f} raw>0 h{horizon}", f, [], _gt(0.0), horizon, "raw>0", f))
        out.append(rule(f"{f} z90>0 h{horizon}", f, [{"op": "zscore", "w": 90}], _gt(0.0), horizon,
                        "z90>0", f))
    out.append(rule(f"event raw>0.5 h{horizon}", "event", [], _gt(0.5), horizon, "raw>0.5", "event"))
    return out + [s for s in price_rules((horizon,))]


FAMILIES = {
    "grid": grid,
    "price": price_rules,
    "level": level_rules,
    "market_grid": lambda: grid(MARKET_GRID),
    "market_grid_exogenous": lambda: grid(MARKET_EXOGENOUS),
    "market_level": lambda: level_rules(("slow", "val", "macro")),
    "market_level_exogenous": lambda: level_rules(("slow", "macro")),
    "market_class": class_rules,
}
_BUILT = {}


def family(name):
    """A registered family, or `module:attribute` for one defined elsewhere (a callable that
    returns normalised specs). Built once per process."""
    if name not in _BUILT:
        if name in FAMILIES:
            _BUILT[name] = FAMILIES[name]()
        else:
            import importlib
            module, _, attr = name.partition(":")
            _BUILT[name] = [normalize(s) for s in getattr(importlib.import_module(module), attr)()]
    return _BUILT[name]
