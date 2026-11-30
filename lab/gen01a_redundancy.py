"""GEN-01A: how two hypotheses stand to each other, before anything is computed. Unprotected.

This module compares declarations. It keeps no record and adjusts no test: what was run and
what it showed is the ledger and lab.memory (MEM-01), and the number of tests a search is
charged for is lab.adaptive (SEARCH-01). The identifiers here feed those systems.

GEN-01B separates five things that GEN-01A ran together.

    Computational equivalence    the same rows for every input           -> merged (exact only)
    Statistical equivalence      the same rows except ties, or the        -> related, never merged:
                                 complementary rows                         decided on data or by
                                                                            the estimand
    Economic similarity          the same quantities against one target  -> counted and ordered
    Competing hypotheses         one computation, opposite predictions   -> both kept; data can
                                                                            decide between them
    Competing explanations       one computation and one prediction      -> both kept; this test
                                 under two declared mechanisms              cannot separate them

    relation(a, b)   the strongest sense in which two hypotheses are the same
    screen(hyps)     exact duplicates and every link, independent of the order of the input
    prioritise(hyps) an order of work inside one construction; nothing is dropped
    units(records)   the list counted in every unit a multiplicity account may use
    behavioural      clusters of lowered specs by what they do on a panel (lab.memory)

Senses, strongest first:

    identical          the same document
    duplicate          the same claim: one computation, the same prediction, useful effect,
                       falsifier, rival tests and declared mechanism (text and labels aside)
    restatement        one computation and compatible predictions; the claims differ in what
                       would refute them, or one of them is two-sided or names no mechanism
    rival_explanation  one computation and compatible predictions under two mechanisms of the
                       taxonomy: one test, counted once, that supports or refutes both alike
    competing          one computation, opposite predictions: competing hypotheses
    tie_equivalent     the same rows except where a value equals its threshold, a window is
                       constant, a positive series is not positive, a value is infinite, or a
                       threshold is rounded
    complement         a state and its complement with the prediction reversed. One two-group
                       contrast seen from both sides for a symmetric estimand; another rule
                       for a decision or a one-sided position
    same_form          the same construction with other numbers (window, threshold, lag, horizon)
    same_bet           the same quantities against the same target in another form (the other
                       tail, a change against a level, a two-sided against a one-sided state)
    related            the same mechanism groups against the same target class

A mechanism is compared by its taxonomy identifier only. The words of a statement are never
compared: two claims that differ in nothing but their wording are one claim, and which wording
is kept is decided by the document hash, not by position.
"""
from . import gen01a_generators as S
from . import gen01a_grammar as G
from .canonical import digest

SENSES = ("identical", "duplicate", "restatement", "rival_explanation", "competing",
          "tie_equivalent", "complement", "same_form", "same_bet", "related", "unrelated")
MERGED = ("identical", "duplicate")              # the only senses in which one of two is dropped
# Why the two middle senses are not merged, and who decides.
DEFERRED = {
    "tie_equivalent": "equal only if no value sits on a threshold: decided by behaviour on a "
                      "panel (lab.memory)",
    "complement": "equal only for an estimand that treats the two groups alike, and another "
                  "rule for a decision or a one-sided position: decided by the accepted "
                  "inference (STAT-02)"}


def keys(n, vocab=None):
    """Every identifier of a hypothesis, with its declared prediction.

    GEN-01C (C31): a loose form that has an issue is empty. That happens for a state that holds
    only on ties (`x` equal to a threshold): without the ties nothing is left of it. An empty
    form says nothing about which quantities a hypothesis reads, so its `ties` and `mirror`
    keys are made from its exact computation and relate it to its exact copies only."""
    exact, ties, mirror = (G.canonical(n, vocab, mode) for mode in G.MODES)
    structure = digest(exact["core"])
    loose = lambda c: digest(["only on ties", structure]) if c["issues"] else digest(c["core"])
    return {"hypothesis": G.hypothesis_id(n), "claim": G.claim_id(n, vocab),
            "structure": structure, "ties": loose(ties),
            "mirror": loose(mirror), "form": G.form_id(n, vocab),
            "bet": G.bet_id(n, vocab), "mechanism": G.mechanism_key(n, vocab),
            "explains": n["mechanism"]["ref"],
            "direction": exact["direction"], "outside": exact["outside"],
            "mirror_direction": mirror["direction"], "horizon": n["target"]["horizon"]}


def _predictions(a, b, mirrored=False):
    """"same", "opposite" or "open" (one side is two-sided) for two claims on one contrast."""
    x, y = (k["mirror_direction" if mirrored else "direction"] for k in (a, b))
    if "any" in (x, y):
        return "open"
    if x != y:
        return "opposite"
    both = {a["outside"], b["outside"]} - {None, "any"}
    return "opposite" if len(both) == 2 and not mirrored else "same"


def _sense(a, b):
    if a["hypothesis"] == b["hypothesis"]:
        return "identical"
    if a["claim"] == b["claim"]:
        return "duplicate"
    if a["structure"] == b["structure"]:
        if _predictions(a, b) == "opposite":
            return "competing"
        return "rival_explanation" if None not in (a["explains"], b["explains"]) \
            and a["explains"] != b["explains"] else "restatement"
    if a["ties"] == b["ties"]:
        return "tie_equivalent"
    if a["mirror"] == b["mirror"]:
        return "complement"
    return "same_form" if a["form"] == b["form"] else "same_bet" if a["bet"] == b["bet"] \
        else "related" if a["mechanism"] == b["mechanism"] else "unrelated"


def relation(a, b, vocab=None):
    """The strongest sense in which two normalised hypotheses are the same."""
    return _sense(keys(a, vocab), keys(b, vocab))


def screen(hyps, known=(), vocab=None):
    """One record per normalised hypothesis, against `known` and against each other.

    Each record: {"index", "disposition", "of", "links", "same_form", "same_bet", "notes",
    "over", ...identifiers}. disposition is "duplicate" when the claim is already held by
    `of` (a known hypothesis as "known:<i>", or the copy with the smallest hypothesis id), and
    otherwise "new". Nothing else removes a hypothesis: `links` lists every other held claim
    that shares its computation (restatement, competing), its rows up to ties, or its contrast
    (complement), with whether the two predictions agree; `same_form` and `same_bet` count the
    others. `notes` lists unnecessary transformations and `over` the exceeded dimensions of
    the complexity budget.

    The result does not depend on the order of `hyps`: a record is a function of its
    hypothesis and of the set of the others.
    """
    ks = [keys(n, vocab) for n in hyps]
    held = {}                                      # claim id -> (label, keys) of its holder
    for i, n in enumerate(known):
        held.setdefault(G.claim_id(n, vocab), (f"known:{i}", keys(n, vocab)))
    for i in sorted(range(len(hyps)), key=lambda i: (ks[i]["hypothesis"], i)):
        held.setdefault(ks[i]["claim"], (i, ks[i]))
    by = {field: {} for field in ("structure", "ties", "mirror", "form", "bet")}
    for label, k in held.values():
        for field, index in by.items():
            index.setdefault(k[field], []).append((label, k))
    records = []
    for i, (n, k) in enumerate(zip(hyps, ks)):
        holder = held[k["claim"]][0]
        links, seen = [], {holder}
        for field in ("structure", "ties", "mirror"):
            for label, other in by[field].get(k[field], []):
                if label not in seen:
                    seen.add(label)
                    rel = _sense(k, other)
                    links.append({"to": label, "relation": rel,
                                  "predictions": _predictions(k, other, rel == "complement")})
        count = lambda field: len({label for label, _ in by[field].get(k[field], [])} - {holder})
        records.append({
            "index": i, "disposition": "new" if holder == i else "duplicate",
            "of": None if holder == i else holder, **k,
            "links": sorted(links, key=lambda x: (SENSES.index(x["relation"]), str(x["to"]))),
            "same_form": count("form"), "same_bet": count("bet"),
            "notes": G.canonical(n, vocab)["notes"], "over": G.complexity(n, vocab)["over"]})
    return records


def prioritise(hyps, quota=3, known=(), vocab=None):
    """Tier (1 or 2) of every hypothesis: an order of work, independent of the input order.

    Inside one construction at one horizon (`form_id`: the same quantities, transforms and
    sides with other numbers) the `quota` simplest computations are tier 1 and the others
    tier 2; computations already `known` hold their places first. Different constructions
    never compete for a place, so the other tail, a change against a level, or momentum
    against reversal cannot crowd each other out, and every claim on one computation shares
    its tier. Tier 2 is postponed, not refused, and is charged like any other test if it is
    run: an order of work is not evidence.
    """
    slot = lambda n: (G.form_id(n, vocab), n["target"]["horizon"])
    taken, groups = {}, {}
    for n in known:
        taken.setdefault(slot(n), set()).add(G.structure_id(n, vocab))
    for n in hyps:
        c, sid = G.complexity(n, vocab), G.structure_id(n, vocab)
        if sid not in taken.get(slot(n), ()):
            groups.setdefault(slot(n), {})[sid] = (c["parameters"], c["level"], sid)
    tier = {sid: 1 for sids in taken.values() for sid in sids}
    for key, rows in groups.items():
        for rank, (_, _, sid) in enumerate(sorted(rows.values())):
            tier[sid] = 1 if len(taken.get(key, ())) + rank < quota else 2
    return [tier[G.structure_id(n, vocab)] for n in hyps]


def reduce(hyps, known=(), vocab=None):
    """The hypotheses without exact duplicates: the only reduction that loses nothing."""
    return [hyps[r["index"]] for r in screen(hyps, known, vocab) if r["disposition"] == "new"]


def summary(records):
    """A screened list in every unit, and how its members are linked. None of the counts is a
    number of independent tests (see lab.gen01a_generators.units)."""
    count = lambda field: len({r[field] for r in records})
    links = {}
    for r in records:
        for x in r["links"]:
            links[x["relation"]] = links.get(x["relation"], 0) + 1
    return {"declarations": len(records),
            "duplicates": sum(r["disposition"] == "duplicate" for r in records),
            "claims": count("claim"), "computations": count("structure"),
            "tie_classes": count("ties"), "contrasts": count("mirror"),
            "forms": len({(r["form"], r["horizon"]) for r in records}), "bets": count("bet"),
            "mechanism_keys": count("mechanism"), "links": dict(sorted(links.items())),
            "competing_pairs": sum(x["predictions"] == "opposite" for r in records
                                   for x in r["links"] if isinstance(x["to"], int)) // 2,
            "with_unnecessary_transforms": sum(bool(r["notes"]) for r in records),
            "over_budget": sum(bool(r["over"]) for r in records)}


units = S.units


def behavioural(specs, panel, threshold=None):
    """Cluster labels of contract-v1 specs by behaviour on a reference panel.

    A thin call into MEM-01 (`lab.memory.fingerprint` and `clusters`): two rules whose exposure
    paths correlate above the threshold are one bet whatever their declarations say. This is
    where `tie_equivalent` is decided, and it sees what declarations cannot, for example two
    differently named columns that carry the same series. It computes positions, not outcomes,
    and records nothing.
    """
    from . import campaign, memory
    cache = {}
    prints = [memory.fingerprint(n, panel, cache) for n in specs]
    return memory.clusters(prints, campaign.DEFAULT_SIMILARITY if threshold is None else threshold)
