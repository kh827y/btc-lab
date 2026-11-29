"""GEN-01A entry point: representative research spaces, their size and cost, and the artifacts.

    python -m lab.gen01a --build docs/lab/results/gen01a     write every artifact
    python -m lab.gen01a --check docs/lab/results/gen01a     compare them with a fresh build
    python -m lab.gen01a --timing                            measured throughput on this machine

Preparatory work for GEN-01 (docs/lab/handoffs/GEN-01A.md). Synthetic only: no model is called,
no market data are read and no hypothesis is tested. The artifacts describe declarations; they
contain no error rate, no power and no discovery rate, because those belong to the inference
method that STAT-02 has not yet delivered.
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path
from statistics import NormalDist

from . import gen01a_generators as S
from . import gen01a_grammar as G
from . import gen01a_proposal as P
from . import gen01a_redundancy as R
from . import gen01a_taxonomy as T
from . import gen01a_worlds as W
from .canonical import canonical, digest

TASK = "GEN-01A"
# Compute cost per member as SEARCH-01 measured it on two cores with the present, unaccepted
# inference path (docs/lab/ADAPTIVE_SEARCH.md section 4.9 and 5.1). Used for arithmetic only.
SEARCH01 = {"members_per_second": 6000, "sign_patterns": 1999, "mb_per_member": 0.24,
            "members_per_8gb_process": 30000}
BATCHES = (10, 20, 40)


def _space(name, generator, closed=False, **params):
    return {"space": S.SPACE, "id": name, "generator": generator, "params": params, "closed": closed}


def spaces():
    """Representative research spaces, smallest first. Declarations only."""
    core, ladder = _space("core", "mechanisms"), _space("ladder", "mechanisms", tier="ladder")
    singles = [G.structure_id(n) for n in S.members(ladder) if S._single(n)]
    cond = _space("conditional_ladder", "conditional", base=ladder)
    resid = _space("residual_ladder", "residual", base=ladder)
    within = _space("pairs_within_linked", "pairs", base=ladder, form="within")
    agree = _space("pairs_agreement_all", "pairs", base=ladder, form="agreement", links="all")
    steps = [{"generator": "conditional"}, {"generator": "residual"},
             {"generator": "pairs", "params": {"form": "within", "links": "all"}}]
    return {
        "core": core, "core_closed": {**core, "closed": True}, "ladder": ladder,
        "conditional_core": _space("conditional_core", "conditional", base=core),
        "contrast_core": _space("contrast_core", "conditional", base=core, versus="outside"),
        "conditional_ladder": cond, "residual_ladder": resid,
        "pairs_joint_linked": _space("pairs_joint_linked", "pairs", base=ladder),
        "pairs_joint_all": _space("pairs_joint_all", "pairs", base=ladder, links="all"),
        "pairs_within_linked": within, "pairs_agreement_all": agree,
        "staged_5": _space("staged_5", "expand", base=ladder, admitted=singles[:5], steps=steps),
        "staged_20": _space("staged_20", "expand", base=ladder, admitted=singles[:20], steps=steps),
        "wide": _space("wide", "union", closed=True, spaces=[ladder, cond, resid, within, agree]),
    }


def v1_binding():
    """Every concept that is a column, none of the derived ones: what contract v1 can read."""
    return {c: c for c in T.CONCEPTS if not T.CONCEPTS[c]["derive"]}


def union_bound_z(m, alpha=0.10):
    """Two-sided normal critical value at level alpha shared equally by m tests.

    Arithmetic of the union bound, for scale only. It is not the lab's inference, assumes
    nothing about dependence, and says nothing about power. None when there is no test.
    """
    return round(NormalDist().inv_cdf(1 - alpha / (2 * m)), 3) if m else None


def cost(specs):
    return {"compute_seconds": round(specs / SEARCH01["members_per_second"], 2),
            "memory_gb": round(specs * SEARCH01["mb_per_member"] / 1024, 2),
            "processes_of_8gb": math.ceil(specs / SEARCH01["members_per_8gb_process"])}


def model_cost():
    """Token arithmetic per thousand proposed hypotheses. Prices are not assumed.

    Prompt tokens are those of `lab.gen01a_proposal.prompt()` without a context pack; a pack
    adds its own length. Output tokens are measured on the hand-written valid fixture. Tokens
    follow the four-characters convention of the proposal module, not a tokenizer.
    """
    items = json.loads(P.fixtures()["valid"]["text"])["hypotheses"]
    compact = sum(P.tokens(canonical(x).decode()) for x in items) / len(items)
    indented = P.tokens(P.fixtures()["valid"]["text"]) / len(items)
    prompt = P.prompt()["tokens"]
    return {"prompt_tokens": prompt, "output_tokens_per_hypothesis": {
                "compact": round(compact), "indented": round(indented)},
            "per_1000_hypotheses": {str(b): {
                "calls": math.ceil(1000 / b), "input_tokens": math.ceil(1000 / b) * prompt,
                "output_tokens": round(1000 * compact)} for b in BATCHES},
            "note": "cost = input_tokens x input price + output_tokens x output price, divided "
                    "by the accepted share that only a measured run can supply"}


def analysis():
    """Size and computational implications of the representative spaces."""
    binding, out = v1_binding(), {}
    for name, space in spaces().items():
        d = S.describe(space, binding)
        out[name] = {**d, "generator": space["generator"], "closed": space.get("closed", False),
                     "cost": cost(d["specs"]),
                     "union_bound_z": {"specs": union_bound_z(d["specs"]), "bets": union_bound_z(d["bets"])}}
    return {"task": TASK, "taxonomy_sha256": T.export()["sha256"], "search01": SEARCH01,
            "binding": "every non-derived concept as a column; derived concepts through contract-v1 "
                       "transforms",
            "spaces": out, "declarations": spaces(), "naive_product": S.naive_product(),
            "linked_quantity_pairs": len(S.linked()), "model_cost": model_cost()}


# -- validation and redundancy examples -------------------------------------------------------
def _norm(item):
    return G.normalize({**item, "grammar": G.GRAMMAR,
                        "provenance": {"origin": "human", "generator": "lab.gen01a examples"}})


def examples():
    """Worked examples: equivalent spellings, relations between hypotheses, unnecessary
    transformations, decomposition, lowering and eligibility. Deterministic."""
    z = lambda w: [{"op": "zscore", "w": w}]
    gt = lambda f, v=0.0: {"feature": f, "op": ">", "value": v}
    fund = _norm(P._funding())
    cases = {
        "renamed": P._funding(name="funding_z"),
        "negated": {**P._funding(), "features": [{"name": "x", "concept": "funding_rate",
                                                  "transforms": [{"op": "neg"}] + z(90)}],
                    "when": {"feature": "x", "op": "<", "value": -1.0}},
        "opposite": P._funding("+"),
        "other_window": {**P._funding(), "features": [{"name": "x", "concept": "funding_rate",
                                                       "transforms": z(365)}]},
        "other_leverage_price": P._h(
            "High basis precedes lower returns", [("x", "perp_basis", z(90))], gt("x", 1.0), "-",
            "When the basis is high the forward return is lower.", "Crowded longs pay to hold.",
            "The basis follows the trailing return."),
        "other_group": P._h(
            "ETF creations precede higher returns", [("x", "etf_net_flow", [{"op": "rmean", "w": 7}])],
            gt("x"), "+", "Net creations are followed by higher returns.",
            "Allocations arrive in streaks.", "Creations follow the price."),
    }
    related = {k: {"relation": R.relation(fund, _norm(v)),
                   "notes": G.canonical(_norm(v))["notes"]} for k, v in cases.items()}
    cvd = _norm(P._h("CVD rising", [("x", "cvd", [{"op": "diff", "k": 28}])], gt("x"), "+",
                     "Rising CVD precedes higher returns.", "Flow persists.", "Already in price."))
    flow = _norm(P._h("Net taker flow positive", [("x", "taker_net_flow", [{"op": "rmean", "w": 28}])],
                      gt("x"), "+", "Net buying precedes higher returns.", "Flow persists.",
                      "Already in price."))
    related["cvd_change_and_net_flow"] = {"relation": R.relation(cvd, flow), "notes": []}
    # What declarations cannot see and MEM-01 can: on a panel where CVD is the running sum of
    # net taker flow, the two rules hold the same positions.
    panel = W.make("null", 0)[0]
    trio = [G.lower(h, W.binding(panel), panel.id, "family")["specs"][0]["spec"]
            for h in (cvd, flow, fund)]
    behaviour = {"panel": panel.id, "rules": ["cvd diff 28 > 0", "taker_net_flow rmean 28 > 0",
                                              "funding_rate zscore 90 > 1"],
                 "clusters": R.behavioural(trio, panel)}
    chain = [{"op": "lag", "k": 3}, {"op": "neg"}, {"op": "neg"}, {"op": "abs"}, {"op": "abs"},
             {"op": "lag", "k": 4}]
    simple, notes = G.simplify_chain(chain)
    deep = next(n for n in S.members(spaces()["core"]) if n["mechanism"]["ref"] == "DDN-4")
    binding = v1_binding()
    tree = [{"title": a["title"], "level": G.complexity(a)["level"],
             "status": G.lower(a, binding, "dataset", "family")["status"],
             "needs": G.lower(a, binding, "dataset", "family")["needs"]} for a in G.ancestors(deep)]
    ovh = next(n for n in S.members(spaces()["core"]) if n["mechanism"]["ref"] == "OVH-1")
    low = G.lower(ovh, binding, "dataset", "family")
    catalog = {"close": {"history_bars": 4000, "grade": "verified", "uses": ["explore"]},
               "funding_rate": {"history_bars": 90, "grade": "assumed", "uses": ["measure"]}}
    return {
        "relations_to": {"hypothesis": fund["title"], "others": related},
        "behavioural": behaviour,
        "unnecessary_transforms": {"chain": chain, "canonical": simple, "notes": notes},
        "decomposition": {"hypothesis": deep["title"], "level": G.complexity(deep)["level"],
                          "status": G.lower(deep, binding, "dataset", "family"),
                          "components": [c["role"] for c in G.components(deep)],
                          "ancestors": tree},
        "lowering": {"hypothesis": ovh, "canonical": G.canonical(ovh),
                     "complexity": G.complexity(ovh), "relations": G.relations(ovh),
                     "requirements": G.requirements(ovh), "status": low["status"],
                     "spec": low["specs"][0]["spec"],
                     "rival_tests": [c["hypothesis"]["title"] for c in G.components(ovh)
                                     if c["role"].startswith("rival")]},
        "eligibility": {"catalog": catalog, "reasons": G.eligible(ovh, catalog)},
    }


# -- tables -----------------------------------------------------------------------------------
def _table(head, rows):
    line = lambda cells: "| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |"
    return "\n".join([line(head), line(["---"] * len(head))] + [line(r) for r in rows]) + "\n"


def tables(sizes, reviews, worlds):
    """Every table of the design document, as Markdown, from the committed JSON artifacts."""
    out = ["# GEN-01A tables\n\nGenerated by `python -m lab.gen01a --build`. Synthetic and "
           "declarative: no table contains an error rate, a power or a discovery rate.\n"]
    out.append("## 1. Taxonomy\n")
    by = lambda key: {k: sum(1 for m in T.MECHANISMS if m[key] == k) for k in sorted(
        {m[key] for m in T.MECHANISMS})}
    out.append(_table(["Theme", "Mechanisms", "Ids"], [
        [t, n, " ".join(m["id"] for m in T.MECHANISMS if m["theme"] == t)]
        for t, n in by("theme").items()]))
    out.append(_table(["Target class", "Mechanisms"], list(by("target").items())))
    out.append(_table(["Relation", "Mechanisms"], [
        [r, sum(r in m["relations"] for m in T.MECHANISMS)] for r in T.RELATIONS]))
    out.append(_table(["Mechanism group", "Domains", "Concepts"], [
        [g, " ".join(d for d, x in T.DOMAINS.items() if x == g),
         " ".join(c for c, v in T.CONCEPTS.items() if v["group"] == g)] for g in T.GROUPS]))
    out.append("## 2. Research spaces\n\nEmitted: documents the declaration produces. Distinct: "
               "structures after deduplication and closure. Specs: contract-v1 computations. "
               "Compute and memory are arithmetic from the SEARCH-01 measurements.\n")
    out.append(_table(
        ["Space", "Generator", "Emitted", "Distinct", "Bets", "Mechanism keys", "v1", "Partial",
         "Needs CORE-02", "Specs", "Compute, s", "Memory, GB", "Union-bound z"],
        [[k, v["generator"] + (" (closed)" if v["closed"] else ""), v["emitted"], v["size"],
          v["bets"], v["mechanism_keys"], v["status"].get("v1", 0), v["status"].get("partial", 0),
          v["status"].get("needs_core02", 0), v["specs"], v["cost"]["compute_seconds"],
          v["cost"]["memory_gb"], v["union_bound_z"]["specs"]] for k, v in sizes["spaces"].items()]))
    out.append("Missing capabilities, members per space:\n")
    needs = sorted({n for v in sizes["spaces"].values() for n in v["needs"]})
    out.append(_table(["Space"] + needs, [[k] + [v["needs"].get(n, 0) for n in needs]
                                          for k, v in sizes["spaces"].items()]))
    np_ = sizes["naive_product"]
    out.append("## 3. The unrestricted product that is not declared\n")
    out.append(_table(["Quantity", "Count"], [[k, f"{v:,}"] for k, v in np_.items()]))
    out.append("## 4. Proposal fixtures\n")
    out.append(_table(["Fixture", "Result", "Validity", "Redundancy", "Echo", "Tokens"], [
        [k, v["got"] if isinstance(v["got"], str) else " ".join(v["got"]),
         v["summary"]["validity_rate"], v["summary"]["redundancy_rate"],
         v["summary"]["echo_rate"], v["tokens"]] for k, v in reviews.items()]))
    out.append("## 5. Coverage of planted truths by reference proposers\n\nShare of worlds per "
               "kind (fixture seeds). right / two-sided / wrong / missed. No proposer sees data.\n")
    table = worlds["belief_table"]["table"]
    cell = lambda r: " / ".join(f"{r[k]:.2f}" for k in ("right", "two_sided", "wrong", "missed"))
    out.append(_table(["World kind"] + [f"{k} ({worlds['belief_table']['proposers'][k]})"
                                        for k in table],
                      [[kind] + [cell(table[p][kind]) for p in table] for kind in W.KINDS]))
    out.append("## 6. Fixture worlds, seed 0\n\nGaps are differences of the planted conditional "
               "mean (daily volatilities) and of the planted log volatility between rows where "
               "the believed state holds and the others. They are arithmetic on the truth.\n")
    out.append(_table(["Kind", "Belief", "Planted", "Direction", "Belief gap", "Vol gap"], [
        [w["kind"], f"{w['belief']['concept']}:{w['belief']['state']} {w['belief']['direction']}",
         w["planted"]["title"] if w["planted"] else "nothing",
         w["planted"]["direction"] if w["planted"] else "", w["oracle"]["belief_gap"],
         w["oracle"]["belief_vol_gap"]] for w in worlds["fixture"]["worlds"] if w["seed"] == 0]))
    mc = sizes["model_cost"]
    out.append("## 7. Tokens per thousand proposed hypotheses\n")
    out.append(_table(["Batch", "Calls", "Input tokens", "Output tokens"], [
        [b, v["calls"], f"{v['input_tokens']:,}", f"{v['output_tokens']:,}"]
        for b, v in mc["per_1000_hypotheses"].items()]))
    return "\n".join(out)


# -- artifacts --------------------------------------------------------------------------------
def _json(obj):
    return json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def artifacts():
    """{relative path: text} of everything committed under docs/lab/results/gen01a/."""
    sizes, reviews = analysis(), P.review_fixtures()
    worlds = {"fixture": W.fixture(), "belief_table": W.belief_table()}
    out = {"taxonomy.json": _json(T.export()), "grammar.json": _json(G.describe()),
           "spaces.json": _json(sizes), "examples.json": _json(examples()),
           "worlds.json": _json(worlds), "proposals/card.json": _json(P.card()),
           "proposals/expected.json": _json(reviews), "tables.md": tables(sizes, reviews, worlds)}
    for name, fx in P.fixtures().items():
        out[f"proposals/{name}.txt"] = fx["text"] + "\n"
    out["MANIFEST.json"] = _json({"task": TASK, "files": {k: digest(v) for k, v in sorted(out.items())}})
    return out


def build(folder):
    folder, made = Path(folder), artifacts()
    for name, text in made.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    return sorted(made)


def check(folder):
    """Names of artifacts that are missing or differ from a fresh build ([] when all match)."""
    folder = Path(folder)
    return [name for name, text in artifacts().items()
            if not (folder / name).is_file() or (folder / name).read_text(encoding="utf-8") != text]


def timing():
    """Measured throughput of declaring, enumerating and lowering. Machine dependent."""
    S._MEMO.clear()
    space, out = spaces()["conditional_ladder"], {}
    t = time.perf_counter()
    ms = S.members(space)
    out["members"], out["enumerate_validate_seconds"] = len(ms), round(time.perf_counter() - t, 3)
    t = time.perf_counter()
    low = S.lowered(space, v1_binding(), "dataset", "family")
    out["specs"], out["lower_validate_seconds"] = len(low["specs"]), round(time.perf_counter() - t, 3)
    t = time.perf_counter()
    R.screen(ms)
    out["screen_seconds"] = round(time.perf_counter() - t, 3)
    out["hypotheses_per_second"] = round(len(ms) / out["enumerate_validate_seconds"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.gen01a", description=__doc__.splitlines()[0])
    ap.add_argument("--build", metavar="DIR")
    ap.add_argument("--check", metavar="DIR")
    ap.add_argument("--timing", action="store_true")
    args = ap.parse_args(argv)
    if args.build:
        print("\n".join(build(args.build)))
    if args.check:
        bad = check(args.check)
        print("artifacts match" if not bad else "differ: " + ", ".join(bad))
        return 1 if bad else 0
    if args.timing:
        print(_json(timing()), end="")
    if not (args.build or args.check or args.timing):
        ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
