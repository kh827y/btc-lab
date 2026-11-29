"""GEN-01A: redundancy between hypotheses, before anything is computed. Unprotected.

This module compares declarations. It keeps no record and adjusts no test: what was run and
what it showed is the ledger and lab.memory (MEM-01), and the number of tests a search is
charged for is lab.adaptive (SEARCH-01). The identifiers here feed those systems.

    relation(a, b)   the strongest sense in which two hypotheses are the same
    screen(hyps)     one pass over a list: duplicates, equivalents, opposites, crowded bets,
                     unnecessary transformations, members over the complexity budget
    reduce(hyps)     the list without repeats, optionally with a cap per bet
    behavioural      clusters of lowered specs by what they do on a panel (lab.memory)

Six senses, strongest first:

    identical        the same document
    duplicate        the same claim in the same spelling (text and labels aside)
    equivalent       the same claim after canonical rewriting: another parameterisation
    opposite         the same structure with the other direction: contradictory predictions
    same_structure   the same structure, one of them two-sided
    same_bet         the same economic quantities against the same target: other parameters
    related          the same mechanism groups against the same target class
"""
from . import gen01a_grammar as G
from .canonical import digest

SENSES = ("identical", "duplicate", "equivalent", "opposite", "same_structure", "same_bet",
          "related", "unrelated")


def literal_id(n):
    """Identity of a claim as written: labels and text removed, nothing rewritten."""
    alias = {f["name"]: "f_" + digest([f["concept"], f["transforms"]])[:16] for f in n["features"]}

    def walk(e):
        if isinstance(e, dict):
            return {k: (alias[v] if k in ("feature", "than", "score") else
                        sorted(alias[x] for x in v) if k == "product" else walk(v))
                    for k, v in e.items()}
        return [walk(x) for x in e] if isinstance(e, list) else e
    return digest([walk(n["when"]), walk(n["given"]), n["versus"],
                   sorted(alias[c] for c in n["controls"]),
                   {k: n["target"][k] for k in ("kind", "horizon", "concept")}, n["decision"],
                   n["expected"]["direction"], n["expected"]["outside"]])


def keys(n, vocab=None):
    """Every identifier of a hypothesis, with its canonical direction."""
    c = G.canonical(n, vocab)
    return {"hypothesis": G.hypothesis_id(n), "literal": literal_id(n),
            "structure": digest(c["core"]),
            "claim": digest([c["core"], c["direction"], c["outside"]]),
            "bet": G.bet_id(n, vocab), "mechanism": G.mechanism_key(n, vocab),
            "direction": c["direction"], "horizon": n["target"]["horizon"]}


def _sense(a, b):
    if a["hypothesis"] == b["hypothesis"]:
        return "identical"
    if a["claim"] == b["claim"]:
        return "duplicate" if a["literal"] == b["literal"] else "equivalent"
    if a["structure"] == b["structure"]:
        return "opposite" if {a["direction"], b["direction"]} == {"+", "-"} else "same_structure"
    return "same_bet" if a["bet"] == b["bet"] else "related" if a["mechanism"] == b["mechanism"] \
        else "unrelated"


def relation(a, b, vocab=None):
    """The strongest sense in which two normalised hypotheses are the same."""
    return _sense(keys(a, vocab), keys(b, vocab))


def screen(hyps, known=(), per_bet=None, vocab=None):
    """One pass over normalised hypotheses, in order, against `known` and against each other.

    Each record: {"index", "verdict", "of", "notes", "over", ...identifiers}. verdict is "new",
    or the sense in which an earlier hypothesis already covers this one ("identical",
    "duplicate", "equivalent", "same_structure"), or "opposite" (it contradicts an earlier
    one), or "crowded" (more than `per_bet` parameterisations of one bet at one horizon).
    `of` is the index of the earlier hypothesis, or "known:<i>". `notes` lists unnecessary
    transformations; `over` lists the dimensions of the complexity budget that are exceeded.
    """
    seen, bets, records = {}, {}, []
    for i, n in enumerate(known):
        seen.setdefault(keys(n, vocab)["structure"], (f"known:{i}", keys(n, vocab)))
    for i, n in enumerate(hyps):
        k = keys(n, vocab)
        rec = {"index": i, "verdict": "new", "of": None, **k,
               "notes": G.canonical(n, vocab)["notes"], "over": G.complexity(n, vocab)["over"]}
        if k["structure"] in seen:
            rec["of"], other = seen[k["structure"]]
            rec["verdict"] = _sense(k, other)
        else:
            seen[k["structure"]] = (i, k)
            slot = (k["bet"], k["horizon"])
            bets[slot] = bets.get(slot, 0) + 1
            if per_bet is not None and bets[slot] > per_bet:
                rec["verdict"] = "crowded"
        records.append(rec)
    return records


def summary(records):
    """Counts a report needs: verdicts, distinct structures, bets and mechanism keys."""
    count = lambda field: len({r[field] for r in records})
    verdicts = {}
    for r in records:
        verdicts[r["verdict"]] = verdicts.get(r["verdict"], 0) + 1
    return {"hypotheses": len(records), "verdicts": dict(sorted(verdicts.items())),
            "structures": count("structure"), "bets": count("bet"),
            "mechanism_keys": count("mechanism"),
            "with_unnecessary_transforms": sum(bool(r["notes"]) for r in records),
            "over_budget": sum(bool(r["over"]) for r in records)}


def reduce(hyps, known=(), per_bet=None, budget=True, vocab=None):
    """The hypotheses worth declaring: new ones only, inside the complexity budget."""
    return [hyps[r["index"]] for r in screen(hyps, known, per_bet, vocab)
            if r["verdict"] == "new" and not (budget and r["over"])]


def behavioural(specs, panel, threshold=None):
    """Cluster labels of contract-v1 specs by behaviour on a reference panel.

    A thin call into MEM-01 (`lab.memory.fingerprint` and `clusters`): two rules whose exposure
    paths correlate above the threshold are one bet whatever their declarations say. This sees
    what declarations cannot, for example two differently named columns that carry the same
    series. It computes positions, not outcomes, and records nothing.
    """
    from . import campaign, memory
    cache = {}
    prints = [memory.fingerprint(n, panel, cache) for n in specs]
    return memory.clusters(prints, campaign.DEFAULT_SIMILARITY if threshold is None else threshold)
