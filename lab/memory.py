"""Research memory: a derived, rebuildable index over the ledger (MEM-01).

The ledger stays the only source of truth. This module answers questions about it: which
rules are the same bet whatever their text (behavioural fingerprints), what has been looked at
and how often (exposure), what was excluded as opposed to merely not detected (null records),
and what a generator may be shown without anything from a protected zone (context packs).
"""
from collections import Counter

import numpy as np

from . import campaign as C
from . import engine as G
from .access import AccessError, Dataset
from .canonical import canonical, digest
from .ledger import LedgerError
from .spec import _canonical_core, compute_id, normalize

FINGERPRINT = "held-exposure/1"
MIN_COMMON_ROWS = 250
PACK = "btc-lab/context-pack/1"
# A claim that a useful effect is excluded is not accepted on top of any of these.
QUALITY_BLOCKS = {"price_gaps", "unmeasured", "pit_unverified", "suspect_leak", "few_windows",
                  "few_episodes"}
CLOSURES = ("completed", "abandoned", "superseded")


# -- behavioural fingerprints -----------------------------------------------------------------
def fingerprint(n, panel, cache=None):
    """Exposure path of a rule on a reference panel, or None if it has no behaviour there.

    path[s] is the summed centred position of the tranches held over bar s, the weight the
    return of bar s receives in the rule's per-bar statistic. The evaluation window of the
    spec is ignored: the same rule on other dates is the same rule. Built from the frozen
    result keys of `engine.compute`, so it does not move with the inference functions.
    """
    m = {**n, "data": {**n["data"], "start": None, "end": None}}
    try:
        s = G.compute(m, panel, cache=cache)
    except (KeyError, ValueError, AccessError):       # column or plugin not available here
        return None
    v, p = s["valid"], s["p"]
    if int(v.sum()) < 2 or float(p[v].std()) == 0.0:
        return None
    x = np.where(v, p - p[v].mean(), 0.0)
    lag, h = m["target"]["execution_lag"], m["target"]["horizon"]
    cs, idx = np.concatenate([[0.0], np.cumsum(x)]), np.arange(len(x))
    rows = np.flatnonzero(v)
    return {"path": cs[np.clip(idx - lag, 0, None)] - cs[np.clip(idx - lag - h, 0, None)],
            "lo": int(rows[0]), "hi": int(min(len(x), rows[-1] + lag + h + 1))}


def similarity(a, b):
    """|correlation| of two exposure paths over the rows where both rules are active.

    With unpredictable returns this is the correlation of the two per-bar test statistics, so
    it measures how much a second look repeats the first. The sign is dropped: a rule and its
    mirror image are one bet. Warm-up rows of either rule are outside the common span, so a
    longer warm-up alone does not make a rule look different. None: too little common span.
    """
    lo, hi = max(a["lo"], b["lo"]), min(a["hi"], b["hi"])
    if hi - lo < MIN_COMMON_ROWS:
        return None
    x, y = a["path"][lo:hi], b["path"][lo:hi]
    x, y = x - x.mean(), y - y.mean()
    den = float(np.sqrt((x @ x) * (y @ y)))
    return abs(float(x @ y)) / den if den > 0 else None


def _signal_names(n):
    sig = n["signal"]
    names = {sig["feature"]} if sig["kind"] == "feature" else set(sig.get("features", []))
    for pair in sig.get("interactions", []):
        names.update(pair)
    return names


def _sources(n):
    names = _signal_names(n)
    return sorted({f["source"] for f in n["features"] if f["name"] in names})


def _rerouted(n, source, scratch):
    """Copy of a spec whose signal reads column `scratch` wherever it read `source`. Conditions
    and controls keep reading the original, so only the signal's use of the column is probed."""
    swap = {f["name"]: f"zz_sig_{i}" for i, f in enumerate(n["features"])
            if f["name"] in _signal_names(n) and f["source"] == source}
    sig = dict(n["signal"])
    if "feature" in sig:
        sig["feature"] = swap.get(sig["feature"], sig["feature"])
    if "features" in sig:
        sig["features"] = [swap.get(x, x) for x in sig["features"]]
    if "interactions" in sig:
        sig["interactions"] = [[swap.get(x, x) for x in pair] for pair in sig["interactions"]]
    clones = [{**f, "name": swap[f["name"]], "source": scratch}
              for f in n["features"] if f["name"] in swap]
    return {**n, "features": n["features"] + clones, "signal": sig}


def effective_sources(n, panel, threshold=C.DEFAULT_SIMILARITY, base=None):
    """Signal columns the rule's behaviour depends on, found by scrambling one at a time.

    A column the signal can read in a time-permuted copy without moving the exposure path
    (similarity stays at or above the threshold) is decoration: a factor of constant sign, an
    input a fitted model ignores. Dropping it stops a rule from posing as a new concept by
    naming one more column. The permutation is a fixed function of the column name.
    """
    names = _sources(n)
    base = base or fingerprint(n, panel)
    if base is None or len(names) < 2:
        return names
    keep = []
    for name in names:
        rng = np.random.default_rng([107, 1, int(digest(name)[:12], 16)])
        meta = {**panel.meta, "columns": {**panel.meta["columns"],
                                          "zz_scratch": panel.meta["columns"][name]}}
        cols = {**panel.columns, "zz_scratch": rng.permutation(panel.columns[name])}
        other = fingerprint(_rerouted(n, name, "zz_scratch"), Dataset(panel.id, panel.t, cols, meta))
        s = None if other is None else similarity(base, other)
        if s is None or s < threshold:
            keep.append(name)
    return keep or names


def behavioural_concept(n, panel, threshold=C.DEFAULT_SIMILARITY, base=None):
    """The concept key computed from the columns that matter on the panel."""
    return digest({"sources": effective_sources(n, panel, threshold, base),
                   "target": [n["target"]["source"], n["target"]["kind"]]})[:20]


def clusters(prints, threshold=C.DEFAULT_SIMILARITY):
    """Label each fingerprint with the smallest index of its cluster.

    Clusters are the connected components of "similarity >= threshold" (single linkage), so
    membership does not depend on the order of the input. Chains are possible: the ends of a
    cluster can be less similar than the threshold. A missing fingerprint is its own cluster.
    """
    parent = list(range(len(prints)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(len(prints)):
        for j in range(i):
            if prints[i] is None or prints[j] is None:
                continue
            s = similarity(prints[i], prints[j])
            if s is not None and s >= threshold:
                a, b = find(i), find(j)
                parent[max(a, b)] = min(a, b)
    return [find(i) for i in range(len(prints))]


def _prints(ledger, panel):
    """Fingerprints of every outcome's rule on one panel, cached per panel content."""
    state = C.view(ledger)
    store = state._memo.setdefault(("prints", panel.content_sha256), {})
    cache = state._memo.setdefault(("features", panel.content_sha256), {})
    for o in state.outcomes:
        if o["compute_id"] not in store:
            store[o["compute_id"]] = fingerprint(state.reserved[o["trial_key"]]["spec"], panel, cache)
    return store


# -- exposure ---------------------------------------------------------------------------------
def _looks(outcomes, reserved):
    table = {}
    for o in outcomes:
        n = reserved[o["trial_key"]]["spec"]
        key = (o["dataset"], C.concept_of(n), n["target"]["kind"], n["target"]["horizon"])
        e = table.setdefault(key, {"dataset": key[0], "concept": key[1], "sources": _sources(n),
                                   "target": key[2], "horizon": key[3], "trials": 0,
                                   "families": set(), "snapshots": set(), "first_t": o["first_t"],
                                   "last_t": o["last_t"], "verdicts": Counter(), "mde80": []})
        e["trials"] += 1
        e["families"].add(str(o["family"]))
        e["snapshots"].add(o["content_sha256"])
        e["first_t"], e["last_t"] = min(e["first_t"], o["first_t"]), max(e["last_t"], o["last_t"])
        e["verdicts"][o["result"]["verdict"]] += 1
        if o["result"].get("mde80") is not None:
            e["mde80"].append(o["result"]["mde80"])
    return [{**e, "families": sorted(e["families"]), "snapshots": sorted(e["snapshots"]),
             "verdicts": dict(sorted(e["verdicts"].items())),
             "mde80": float(np.median(e["mde80"])) if e["mde80"] else None}
            for _, e in sorted(table.items())]


def exposure(ledger):
    """Which concepts and periods have been looked at, how often, and at what power.

    `looks` has one row per dataset, concept, target and horizon: trials, families, snapshots,
    the envelope of decision times, verdicts and the median 80%-power detectable effect.
    `reserve` counts granted and denied reserve queries per generation and concept.
    """
    state = C.view(ledger)
    reserve = Counter((a["generation"], a["concept"], a["outcome"] != "denied")
                      for a in ledger.access)
    cells = sorted({k[:2] for k in reserve})
    return {"format": "btc-lab/exposure/1", "looks": _looks(state.outcomes, state.reserved),
            "reserve": [{"generation": g, "concept": c, "granted": reserve[(g, c, True)],
                         "denied": reserve[(g, c, False)]} for g, c in cells]}


# -- null records -----------------------------------------------------------------------------
def _matches(scope, null):
    return all(null.get(k) == v for k, v in scope.items())


def nulls(ledger):
    """Every result that did not show a signal, with what it does and does not establish.

    class "excluded": the trial's interval rules out the minimum useful effect its spec
    declared, the data were profiled, the price column had no gap and no quality flag is set.
    class "not_detected": everything else; `mde80` says what could have been seen. Only a
    standing "excluded" record discourages a retry. A record is "reopened" when the code or the
    data that produced it has been declared defective, or by an explicit reopening note.
    """
    state = C.view(ledger)

    def build():
        code, data, manual = {}, {}, []
        for rec in state.notes:
            b = rec["body"]
            if b["note"] == "code_superseded":
                code[b["compute_fingerprint"]] = rec
            elif b["note"] == "data_superseded":
                data[b["content_sha256"]] = rec
            elif b["note"] == "reopen":
                manual.append(rec)
        out = []
        for o in state.outcomes:
            res = o["result"]
            if res["verdict"] not in ("bounded_null", "inconclusive"):
                continue
            start = state.reserved[o["trial_key"]]
            n = start["spec"]
            quality = set(res.get("flags", []))
            measured = state.measured.get(o["content_sha256"])
            if measured is None:
                quality.add("unmeasured")
            elif measured["columns"].get(n["target"]["source"], {}).get("missing_fraction", 1) > 0:
                quality.add("price_gaps")
            null = {
                "trial_key": o["trial_key"], "family": o["family"], "compute_id": o["compute_id"],
                "concept": C.concept_of(n), "dataset": o["dataset"],
                "content_sha256": o["content_sha256"],
                "target": {k: n["target"][k] for k in ("kind", "horizon", "execution_lag")},
                "baseline": n["baseline"]["kind"], "conditioned": n["condition"] is not None,
                "sample": {"rows": res["rows"], "windows": res["nonoverlapping_windows"],
                           "coverage": res["coverage"], "step": n["data"]["step"],
                           "first_decision_t": o["first_t"], "last_decision_t": o["last_t"]},
                "estimate": res["timing_cov"], "ci95": res["ci95"], "mde80": res["mde80"],
                "minimum_useful_effect": n["evaluation"]["minimum_useful_effect"],
                "class": "excluded" if res["verdict"] == "bounded_null"
                and not quality & QUALITY_BLOCKS else "not_detected",
                "quality": sorted(quality),
                "code": {"compute_fingerprint": start.get("compute_fingerprint"),
                         "engine": start.get("engine")}}
            reopen = []
            for why, rec in (("code_superseded", code.get(null["code"]["compute_fingerprint"])),
                             ("data_superseded", data.get(o["content_sha256"]))):
                if rec:
                    reopen.append({"condition": 2, "why": why, "note_seq": rec["seq"],
                                   "cause": rec["body"]["cause"]})
            reopen += [{"condition": r["body"]["condition"], "why": "reopen", "note_seq": r["seq"],
                        "cause": r["body"]["statement"]} for r in manual
                       if _matches(r["body"]["scope"], null)]
            out.append({**null, "status": "reopened" if reopen else "standing", "reopen": reopen})
        return out
    return state.memo("nulls", build)


def more_information(null, rows):
    """Policy section 10, condition 1: would `rows` usable bars raise the number of
    non-overlapping windows of this null by half or more?"""
    now = rows * null["sample"]["step"] // null["target"]["horizon"]
    return now >= 1.5 * max(1, null["sample"]["windows"])


def close_family(ledger, family, reason, statement):
    """Record that a family is closed, with what it excluded and what it merely did not find.

    Closing is a statement, not a lock: the engine does not refuse later trials. A family is
    reopened as a new family that names this one (`open_family(..., reopens=...)`).
    """
    if family not in ledger.families:
        raise ValueError(f"family {family} is not open")
    if family in C.view(ledger).closed:
        raise ValueError(f"family {family} is already closed")
    if reason not in CLOSURES or not statement:
        raise ValueError(f"closing needs a statement and a reason in {list(CLOSURES)}")
    fam = ledger.families[family]
    members = set(fam["trials"])
    mine = [x for x in nulls(ledger) if x["trial_key"] in members]
    count = Counter("reopened" if x["status"] == "reopened" else x["class"] for x in mine)
    return ledger.append("family_closed", {
        "family": family, "reason": reason, "statement": statement,
        "counts": ledger.family_counts(family),
        "nulls": {k: count[k] for k in ("excluded", "not_detected", "reopened")},
        "promoted": list(fam["decision"]["promoted"]) if fam["decision"] else [],
        "code_fingerprints": sorted({x["code"]["compute_fingerprint"] for x in mine} - {None}),
        "ledger_head_before": ledger.head()})["body"]


def lookup(ledger, spec, panel=None, threshold=C.DEFAULT_SIMILARITY):
    """What the ledger already knows about a proposed spec, before it is run.

    advice: "duplicate" (the computation exists), "excluded" (a standing exclusion on the same
    dataset covers this rule at the same target, horizon, baseline and conditioning, for an
    effect no larger than the one the proposal calls useful, and the panel does not offer half
    as much information again), "near_duplicate" (the same bet was tried), "retry_allowed"
    (only non-detections or reopened records), "new". With a panel a null covers the rules that
    behave like the one it tested (`basis` "behaviour"); without one it can only be matched by
    the coarse concept key, which also catches different rules on the same columns.
    """
    n = normalize(spec)
    cid, concept, state = compute_id(n), C.concept_of(n), C.view(ledger)
    exact = sorted(k for k, b in state.reserved.items() if b.get("compute_id") == cid)
    near = {}
    if panel is not None:
        mine = fingerprint(n, panel, state._memo.setdefault(("features", panel.content_sha256), {}))
        for other, fp in sorted(_prints(ledger, panel).items()):
            s = None if mine is None or fp is None or other == cid else similarity(mine, fp)
            if s is not None and s >= threshold:
                near[other] = s
    shape = (n["target"]["kind"], n["target"]["horizon"], n["baseline"]["kind"],
             n["condition"] is not None)
    covers = (lambda x: x["compute_id"] == cid or x["compute_id"] in near) if panel is not None \
        else (lambda x: x["concept"] == concept)
    known = [x for x in nulls(ledger) if covers(x) and x["dataset"] == n["data"]["dataset"]
             and (x["target"]["kind"], x["target"]["horizon"], x["baseline"],
                  x["conditioned"]) == shape]
    rows = None if panel is None else len(panel.t)
    useful = n["evaluation"]["minimum_useful_effect"]
    # An exclusion speaks only for effects at least as large as the one it ruled out.
    standing = [x for x in known if x["class"] == "excluded" and x["status"] == "standing"
                and (useful is None or x["minimum_useful_effect"] <= useful)
                and not (rows is not None and more_information(x, rows))]
    advice = "duplicate" if exact else "excluded" if standing else "near_duplicate" if near \
        else "retry_allowed" if known else "new"
    return {"compute_id": cid, "concept": concept, "advice": advice, "exact": exact,
            "basis": "concept" if panel is None else "behaviour",
            "near": [{"compute_id": k, "similarity": s} for k, s in sorted(near.items())],
            "excluded": [{"trial_key": x["trial_key"], "effect": x["minimum_useful_effect"],
                          "mde80": x["mde80"]} for x in standing],
            "not_detected": sum(x["class"] == "not_detected" for x in known),
            "reopened": sum(x["status"] == "reopened" for x in known)}


# -- context packs ----------------------------------------------------------------------------
def _atoms(obj, out):
    """Strings and full-precision floats that are values somewhere in a JSON object."""
    if isinstance(obj, dict):
        for v in obj.values():
            _atoms(v, out)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _atoms(v, out)
    elif (isinstance(obj, str) and len(obj) >= 6) or (isinstance(obj, float) and len(repr(obj)) >= 8):
        out.add(obj)
    return out


def _rule(n):
    """Structure of a rule with every name its author chose replaced by a content hash."""
    core = _canonical_core(n)
    if "params" in core["signal"]:
        core["signal"] = {**core["signal"], "params": digest(core["signal"]["params"])}
    return {k: core[k] for k in ("features", "signal", "position", "condition", "target",
                                 "baseline")}


def _visible(rec, allowed, snapshots):
    """The fields of a record a context pack may draw on; everything else is off limits."""
    kind, b = rec["kind"], rec["body"]
    if kind == "trial_reserved" and b["trial_key"] in allowed:
        return [b["compute_id"], b.get("concept"), b["snapshot"]["dataset"],
                _canonical_core(b["spec"])]
    if kind == "trial_completed" and b.get("trial_key") in allowed:
        return [b["result"], b.get("data_scope")]
    if kind == "family_evaluated" and b["content_sha256"] in snapshots:
        return b["trials"]
    if kind == "family_opened":
        return [b.get("search_mode"), (b.get("guard") or {}).get("status")]
    return []


def context_pack(ledger, limit=500, boundaries=None):
    """What a generator may be shown: rule structure and exploration-zone outcomes only.

    Built from an allow-list: trials whose snapshot was an exploration view and whose spec
    names the exploration zone, and the evaluations and decisions of families made only of
    such trials. No reserve access, vault content, frozen candidate, note or closure statement
    enters, and no text or name an author chose: titles, hypotheses, provenance and extensions
    are dropped, feature labels and family names are replaced by hashes. `boundaries`
    ({dataset: explore_end}) additionally drops trials whose last decision is not before the
    boundary. Before returning, every string and full-precision number that occurs in the
    ledger only outside the allow-listed fields is searched for in the pack's values; a hit
    raises instead of returning. Deterministic; `sha256` identifies the content.
    """
    state, boundaries = C.view(ledger), boundaries or {}
    late = {o["trial_key"] for o in state.outcomes
            if o["last_t"] >= boundaries.get(o["dataset"], float("inf"))}
    allowed = {k for k, b in state.reserved.items()
               if (b.get("snapshot") or {}).get("view") == "explore"
               and b["spec"]["data"]["zone"] == "explore" and k not in late}
    rows = [o for o in state.outcomes if o["trial_key"] in allowed][-limit:]
    snapshots = {state.reserved[k]["snapshot"]["content_sha256"] for k in allowed}
    known, alias = {x["trial_key"]: x for x in nulls(ledger)}, lambda f: digest(str(f))[:12]
    trials = []
    for o in rows:
        n, res = state.reserved[o["trial_key"]]["spec"], o["result"]
        null = known.get(o["trial_key"])
        trials.append({
            "compute_id": o["compute_id"], "concept": C.concept_of(n), "family": alias(o["family"]),
            "dataset": o["dataset"], "step": n["data"]["step"], "rule": _rule(n),
            "outcome": {"verdict": res["verdict"], "t": round(res["t"], 2), "rows": res["rows"],
                        "windows": res["nonoverlapping_windows"], "mde80": res["mde80"],
                        "flags": res["flags"]},
            "null": null and {"class": null["class"], "status": null["status"]}})
    families = []
    for name, fam in sorted(ledger.families.items()):
        ev = fam["evaluation"]
        if not fam["trials"] or not set(fam["trials"]) <= allowed \
                or (ev and ev["content_sha256"] not in snapshots):
            continue
        b = fam["body"]
        families.append({
            "family": alias(name), "search_mode": b.get("search_mode"),
            "guard": (b.get("guard") or {}).get("status"), "trials": len(fam["trials"]),
            "best_p_sign_flip": min((r["p_sign_flip"] for r in ev["trials"]), default=None)
            if ev else None,
            "promoted": len(fam["decision"]["promoted"]) if fam["decision"] else None})
    pack = {"format": PACK, "trials": trials, "families": sorted(families, key=canonical),
            "looks": [{k: v for k, v in e.items() if k != "families"}
                      for e in _looks(rows, state.reserved)]}
    # Self-check: nothing that exists only outside the allow-listed fields may be in the pack.
    inside, outside = set(), set()
    for rec in ledger.records():
        _atoms(_visible(rec, allowed, snapshots), inside)
        _atoms(rec["body"], outside)
    values = _atoms(pack, set())
    texts = [v for v in values if isinstance(v, str)]
    for atom in outside - inside:
        if atom in values or (isinstance(atom, str) and any(atom in t for t in texts)):
            raise LedgerError("context pack refused: it would carry a value that exists only "
                              "outside the exploration allow-list")
    return {**pack, "sha256": digest(pack)}
