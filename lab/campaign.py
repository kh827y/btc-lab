"""Campaign accounting and the declaration guard for fixed families (MEM-01).

What a family may claim depends on when it was declared, not on what its declaration says.
`open_family` therefore records, from the ledger alone, whether any outcome on the family's
rows already existed, and `decide` promotes only from families that were declared first.

A campaign is the unit above families: a declared budget of families, trials and promotion
level. The levels of its families add, so the chance of any false promotion in a campaign of
valid, outcome-independent family tests is at most the declared total (union bound).

Everything here is derived from ledger records. Nothing reads outcomes from data.
"""
import weakref

import numpy as np

from . import policy as P
from .access import AccessError
from .canonical import plain
from .spec import ID, compute_id, concept_key, maturity_rows, normalize

# Ledger record kinds owned by MEM-01 (PLAN-01 ICD-D). Bodies are validated where they are written.
KINDS = ("campaign_opened", "family_closed", "shard_merged", "memory_note")
NOTES = ("code_superseded", "data_superseded", "reopen", "refusal", "annotation")
GUARD_RULE = "no-outcome-on-overlapping-rows/1"
REDUNDANT = "redundant: a stronger configuration of the same concept was promoted"
# Null correlation of two rules' test statistics above which they count as one bet. Chosen on
# tuning seeds only (docs/lab/RESEARCH_MEMORY.md, section 4); policy may override it.
DEFAULT_SIMILARITY = 0.9
concept_of = concept_key       # one definition, in the protected core (lab/spec.py)
_BLOCKING_FLAGS = {"suspect_leak", "few_episodes", "pit_unverified", "not_admitted"}


# -- derived view of the ledger ---------------------------------------------------------------
class View:
    """Rebuildable index of MEM-01 records and of trial outcomes. Never a source of truth."""

    def __init__(self):
        self.n = 0
        self.campaigns, self.closed, self.shards = {}, {}, {}
        self.notes, self.outcomes, self.reserved = [], [], {}
        self.measured, self.merge_conflicts, self.family_conflicts = {}, {}, {}
        self._memo = {}

    def memo(self, name, compute):
        """Cache a derived value until the ledger grows."""
        if self._memo.get(name, (None,))[0] != self.n:
            self._memo[name] = (self.n, compute())
        return self._memo[name][1]

    def add(self, rec):
        kind, b = rec["kind"], rec["body"]
        if kind == "trial_reserved":
            self.reserved[b["trial_key"]] = b
        elif kind == "trial_completed":
            scope, start = b.get("data_scope"), self.reserved.get(b.get("trial_key"))
            # Only a result that carries a statistic of the returns is an outcome.
            if scope and start and "timing_cov" in b.get("result", {}) \
                    and scope.get("first_decision_t") is not None:
                self.outcomes.append({
                    "seq": rec["seq"], "trial_key": b["trial_key"], "family": b.get("family"),
                    "compute_id": start.get("compute_id"), "dataset": scope["dataset"],
                    "content_sha256": scope["content_sha256"],
                    "first_t": scope["first_decision_t"], "last_t": scope["last_decision_t"],
                    "maturity": scope["label_maturity_rows"], "result": b["result"]})
        elif kind == "measurement" and "content_sha256" in b:
            self.measured[b["content_sha256"]] = b
        elif kind == "campaign_opened":
            self.campaigns[b["campaign"]] = {"seq": rec["seq"], "body": b}
        elif kind == "family_closed":
            self.closed[b["family"]] = {"seq": rec["seq"], "body": b}
        elif kind == "memory_note":
            self.notes.append(rec)
        elif kind == "shard_merged":
            self.shards[b["shard"]] = b
            for c in b.get("conflicts", []):
                if "trial_key" in c:
                    self.merge_conflicts.setdefault(c["trial_key"], set()).update(c["results"])
                else:
                    self.family_conflicts.setdefault(c["family"], set()).update(c["declarations"])


_VIEWS = weakref.WeakKeyDictionary()


def view(ledger):
    """Current view of a ledger, extended incrementally as the ledger grows."""
    records = ledger.records()
    v = _VIEWS.get(ledger)
    if v is None or v.n > len(records):
        v = _VIEWS[ledger] = View()
    for rec in records[v.n:]:
        v.add(rec)
    v.n = len(records)
    return v


def note(ledger, kind, **fields):
    """Append a `memory_note`: a structured annotation that never changes an earlier record."""
    if kind not in NOTES:
        raise ValueError(f"note must be one of {list(NOTES)}")
    need = {"code_superseded": ("compute_fingerprint", "cause"),
            "data_superseded": ("content_sha256", "cause"),
            "reopen": ("scope", "condition", "statement"),
            "refusal": ("reason",), "annotation": ("text",)}[kind]
    missing = [k for k in need if not fields.get(k)]
    if missing:
        raise ValueError(f"memory_note {kind} requires {missing}")
    if kind == "reopen" and fields["condition"] not in range(1, 7):
        raise ValueError("reopen condition is a number 1..6 of policy section 10")
    return ledger.append("memory_note", {"note": kind, **fields})["body"]


# -- declaration guard ------------------------------------------------------------------------
def _row_time(t, row):
    return None if row >= len(t) else int(t[row])        # None: later than this snapshot holds


def spec_window(n, ds):
    """(first decision time, last label time) a spec can touch on a dataset, or None."""
    t, d = ds.t, n["data"]
    lo = 0 if d["start"] is None else int(np.searchsorted(t, d["start"]))
    hi = len(t) if d["end"] is None else int(np.searchsorted(t, d["end"]))
    if hi <= lo:
        return None
    return int(t[lo]), int(t[min(len(t) - 1, hi - 1 + maturity_rows(n))])


def outcome_window(o, ds):
    """Rows whose prices a recorded outcome used, mapped onto the time axis of `ds`.

    Assumes one dataset identifier keeps one time axis across snapshots. A label that matured
    after the last row of `ds` has an open end (None).
    """
    return o["first_t"], _row_time(ds.t, int(np.searchsorted(ds.t, o["last_t"])) + o["maturity"])


def _overlap(new, old):
    # Execution lags are at least one bar on both sides, so touching ends share no return.
    return not ((old[1] is not None and new[0] >= old[1]) or new[1] <= old[0])


def family_guard(ledger, members, broker):
    """Evidence that a fixed family was declared before any outcome on its rows existed.

    An outcome is a completed trial with a return statistic, of any family and any concept,
    whose decision-to-label rows on the same dataset overlap the rows the family can use.
    Relatives of an examined rule are as informed as the rule itself, so the count is not
    limited to exact repeats; `prior_exact` reports those separately (PLAN-01 probe C).
    """
    v, body = view(ledger), {"rule": GUARD_RULE}
    ids = {compute_id(n) for n in members}
    overlap = exact = 0
    families, windows = set(), {}
    try:
        for name in sorted({n["data"]["dataset"] for n in members}):
            ds, manifest = broker.dataset(name)
            spans = [w for w in (spec_window(n, ds) for n in members
                                 if n["data"]["dataset"] == name) if w]
            if not spans:
                continue
            span = (min(w[0] for w in spans), max(w[1] for w in spans))
            windows[name] = {"content_sha256": manifest["content_sha256"],
                             "first_t": span[0], "last_t": span[1]}
            for o in v.outcomes:
                if o["dataset"] == name and _overlap(span, outcome_window(o, ds)):
                    overlap += 1
                    families.add(str(o["family"]))
                    exact += o["compute_id"] in ids \
                        and o["content_sha256"] == manifest["content_sha256"]
    except AccessError as e:
        return {**body, "status": "unverified", "reason": f"access: {e}"}
    return {**body, "status": "exposed" if overlap else "clean", "prior_outcomes": overlap,
            "prior_exact": exact, "prior_families": sorted(families)[:20], "windows": windows}


def first_clean_time(ledger, ds):
    """Earliest `data.start` on this dataset that no recorded outcome reaches, or None if an
    outcome's labels run past the snapshot. Zero-outcome datasets return the first timestamp."""
    ends = [outcome_window(o, ds)[1] for o in view(ledger).outcomes if o["dataset"] == ds.id]
    if None in ends:
        return None
    return max(ends, default=int(ds.t[0]))


def _guard_block(guard):
    if guard is None:
        return "selection not quantified: the family was declared without a declaration guard"
    if guard["status"] == "exposed":
        return (f"selection not quantified: {guard['prior_outcomes']} outcome(s) on overlapping "
                "data were recorded before this family was declared")
    if guard["status"] != "clean":
        return f"selection not quantified: declaration not verified ({guard.get('reason')})"
    return None


# -- campaigns --------------------------------------------------------------------------------
def open_campaign(ledger, campaign, title, question, budget, policy=None):
    """Declare a campaign and its budget before any of its families is opened.

    budget = {"families": int, "trials": int, "promotion_alpha": float}. The promotion level is
    the total the campaign's fixed families may share.
    """
    policy = policy or P.load()
    if not isinstance(campaign, str) or not ID.match(campaign):
        raise ValueError("invalid campaign identifier")
    b = budget if isinstance(budget, dict) else {}
    if set(b) != {"families", "trials", "promotion_alpha"}:
        raise ValueError("budget needs exactly: families, trials, promotion_alpha")
    for key in ("families", "trials"):
        if isinstance(b[key], bool) or not isinstance(b[key], int) or b[key] < 1:
            raise ValueError(f"budget.{key} must be a positive integer")
    a = b["promotion_alpha"]
    if isinstance(a, bool) or not isinstance(a, (int, float)) or not 0 < a <= 1:
        raise ValueError("budget.promotion_alpha must be in (0, 1]")
    body = {"campaign": campaign, "title": title, "question": question,
            "budget": {"families": b["families"], "trials": b["trials"],
                       "promotion_alpha": float(a)}, "policy": P.policy_id(policy)}
    known = view(ledger).campaigns.get(campaign)
    if known:
        if known["body"] != plain(body):
            raise ValueError(f"campaign {campaign} is already open with a different declaration")
        return known["body"]
    return ledger.append("campaign_opened", body)["body"]


def campaign_state(ledger, campaign):
    """What a campaign has declared and used, derived from the ledger."""
    c = view(ledger).campaigns.get(campaign)
    if c is None:
        raise ValueError(f"campaign {campaign} is not open")
    families = {f: v for f, v in ledger.families.items() if v["body"].get("campaign") == campaign}
    keys, invalid, declared, alpha = set(), 0, 0, 0.0
    promoted = decided = quantified = 0
    for f, fam in families.items():
        keys.update(fam["trials"])
        invalid += fam["invalid"]
        fixed = fam["body"].get("search_mode") == "fixed"
        declared += len(fam["body"]["universe"]) if fixed else len(fam["trials"]) + fam["invalid"]
        alpha += fam["body"].get("alpha") or 0.0
        quantified += fixed and (fam["body"].get("guard") or {}).get("status") == "clean"
        if fam["decision"]:
            decided += 1
            promoted += len(fam["decision"]["promoted"])
    cpu = wall = 0.0
    for k in keys:
        res = (ledger.trials[k].get("result") or {}).get("resources") or {}
        wall, cpu = wall + (res.get("wall_s") or 0.0), cpu + (res.get("cpu_s") or 0.0)
    ours = {b["body"]["candidate"] for b in ledger.candidates.values()
            if b["body"]["family"] in families}
    budget = c["body"]["budget"]
    return {"campaign": campaign, "budget": budget, "families": sorted(families),
            "quantified_families": int(quantified), "decided": decided, "promoted": promoted,
            "trials_declared": declared, "trials_attempted": len(keys) + invalid,
            "alpha_allocated": alpha,
            "reserve_queries": sum(1 for a in ledger.access if a.get("candidate") in ours
                                   and a["outcome"] != "denied"),
            "resources": {"wall_s": wall, "cpu_s": cpu},
            "over_budget": len(keys) + invalid > budget["trials"]
            or len(families) > budget["families"] or alpha > budget["promotion_alpha"] + 1e-12,
            # Valid if every family test is valid at its level and was declared before outcomes.
            "false_promotion_bound": min(1.0, alpha)}


def _refuse(ledger, family, campaign, reason):
    note(ledger, "refusal", family=family, campaign=campaign, reason=reason)
    raise ValueError(reason)


# -- families ---------------------------------------------------------------------------------
def open_family(engine, family, title, question, generator, search_mode, specs=None,
                campaign=None, alpha=None, reopens=None):
    """Declare a unit of multiplicity and record whether it precedes the outcomes on its rows.

    campaign: an open campaign whose budget this family draws on. alpha: this family's share
    of the promotion level (default: the policy level). reopens: {"family", "condition",
    "statement"} linking a closed family under the conditions of proposed policy section 10.
    """
    if search_mode not in ("fixed", "adaptive"):
        raise ValueError("search_mode must be fixed or adaptive")
    ledger, cfg = engine.ledger, engine.policy["exploration"]
    fixed = search_mode == "fixed"
    if fixed and specs is None:
        raise ValueError("a fixed family lists its complete universe at opening")
    members = [normalize(s) for s in specs] if fixed else []
    body = {"family": family, "title": title, "question": question, "generator": generator,
            "search_mode": search_mode,
            "universe": sorted({compute_id(n) for n in members}) if fixed else None,
            "policy": P.policy_id(engine.policy)}
    if alpha is not None:
        if not fixed or isinstance(alpha, bool) or not isinstance(alpha, (int, float)) \
                or not 0 < alpha <= cfg["promotion_alpha"]:
            raise ValueError("alpha: a fixed family may take a level up to the policy level")
        body["alpha"] = float(alpha)
    elif fixed and campaign is not None:
        body["alpha"] = float(cfg["promotion_alpha"])
    if campaign is not None:
        body["campaign"] = campaign
    if reopens is not None:
        if set(reopens) != {"family", "condition", "statement"} \
                or reopens["condition"] not in range(1, 7) or not reopens["statement"]:
            raise ValueError("reopens needs family, condition 1..6 and a statement")
        body["reopens"] = dict(reopens)
    known = ledger.families.get(family)
    if known:
        if {k: v for k, v in known["body"].items() if k != "guard"} != plain(body):
            raise ValueError(f"family {family} is already open with a different declaration")
        return known["body"]
    if reopens is not None and reopens["family"] not in view(ledger).closed:
        raise ValueError("reopens: the earlier family is not closed in this ledger")
    if campaign is not None:
        if campaign not in view(ledger).campaigns:
            raise ValueError(f"campaign {campaign} is not open")
        state = campaign_state(ledger, campaign)
        budget = state["budget"]
        if len(state["families"]) >= budget["families"]:
            _refuse(ledger, family, campaign, "campaign: family budget exhausted")
        if state["trials_declared"] + len(body["universe"] or [None]) > budget["trials"]:
            _refuse(ledger, family, campaign, "campaign: trial budget exhausted")
        if state["alpha_allocated"] + body.get("alpha", 0.0) > budget["promotion_alpha"] + 1e-12:
            _refuse(ledger, family, campaign, "campaign: promotion level exhausted")
    if fixed:
        body["guard"] = family_guard(ledger, members, engine.broker)
    return ledger.append("family_opened", body)["body"]


def _behaviour(engine, specs, threshold):
    """Fingerprints and behavioural concepts of specs on the snapshot they ran on. Where a
    fingerprint cannot be computed the fingerprint is None and the concept is the coarse key."""
    from . import memory                       # memory imports the engine; resolve it late
    try:
        ds = engine.broker.dataset(specs[0]["data"]["dataset"])[0]
    except (AccessError, IndexError):
        return memory, [None] * len(specs), [concept_of(n) for n in specs]
    cache = {}
    prints = [memory.fingerprint(n, ds, cache) for n in specs]
    return memory, prints, [concept_of(n) if fp is None else
                            memory.behavioural_concept(n, ds, threshold, fp)
                            for n, fp in zip(specs, prints)]


def decide(engine, family):
    """Apply the promotion rule and record why each candidate was promoted or held.

    Promotion needs: a fixed family, complete, declared before any outcome on its rows, not in
    conflict after a merge, inside its campaign budget; an adjusted p-value at or below the
    family's level; no blocking flag; and no stronger or earlier promoted configuration of the
    same concept or of the same behaviour. The concept is taken from the signal columns the
    rule's behaviour depends on, so a decorative extra column does not make a new one.
    """
    ledger, cfg = engine.ledger, engine.policy["exploration"]
    fam = ledger.families[family]
    ev, declared = fam["evaluation"], fam["body"]
    if ev is None:
        raise ValueError("evaluate the family first")
    alpha = min(cfg["promotion_alpha"], declared.get("alpha") or cfg["promotion_alpha"])
    block = None
    if not (ev["search_mode"] == "fixed" and ev["universe_complete"]):
        block = "selection not quantified: family is adaptive or its universe is incomplete"
    elif family in view(ledger).family_conflicts:
        block = "selection not quantified: merged shards declared this family differently"
    else:
        block = _guard_block(declared.get("guard"))
    campaign = declared.get("campaign")
    if block is None and campaign is not None and campaign_state(ledger, campaign)["over_budget"]:
        block = "campaign: budget exceeded"
    rows = [r for r in sorted(ev["trials"], key=lambda r: (r["p_sign_flip"], -abs(r["t_batch"])))
            if r["p_sign_flip"] <= alpha]
    # Configurations other families already promoted on this dataset: one bet, one candidate.
    dataset = ledger.trials[rows[0]["trial_key"]]["spec"]["data"]["dataset"] if rows else None
    earlier = [(k, f) for f, v in sorted(ledger.families.items()) if f != family and v["decision"]
               for k in v["decision"]["promoted"]
               if ledger.trials[k]["spec"]["data"]["dataset"] == dataset]
    specs = [ledger.trials[k]["spec"] for k in [r["trial_key"] for r in rows]
             + [k for k, _ in earlier]]
    threshold = cfg.get("behaviour_similarity", DEFAULT_SIMILARITY)
    memory, prints, concepts = _behaviour(engine, specs, threshold) if rows and block is None \
        else (None, [], [])
    taken = {concepts[len(rows) + j]: f for j, (_, f) in enumerate(earlier) if concepts}

    def same_bet(i, others):
        if prints[i] is None:
            return None
        for j in others:
            s = None if prints[j] is None else memory.similarity(prints[i], prints[j])
            if s is not None and s >= threshold:
                return j, s
        return None

    promoted, held, seen, kept, lineage = [], [], set(), [], {}
    for i, row in enumerate(rows):
        trial = ledger.trials[row["trial_key"]]
        result = trial["result"]["result"]
        flags, concept = result["flags"], concepts[i] if concepts else None
        reason = block
        # This is the runtime predicate, not scientific acceptance of the method.
        # In particular, old results without an explicit admission must fail closed.
        if reason is None and result.get("admitted") is not True:
            reason = "inference not admitted or admission missing"
        if reason is None and _BLOCKING_FLAGS & set(flags):
            reason = "flags: " + ", ".join(sorted(flags))
        if reason is None and cfg["one_candidate_per_concept"]:
            if concept in seen:
                reason = REDUNDANT
            elif concept in taken:
                reason = f"redundant: family {taken[concept]} promoted a configuration of the same concept"
        if reason is None:
            twin = same_bet(i, kept) or same_bet(i, range(len(rows), len(specs)))
            if twin:
                where = "a stronger configuration" if twin[0] < len(rows) else \
                    "a configuration promoted by family " + earlier[twin[0] - len(rows)][1]
                reason = f"redundant: behaves like {where} (similarity {twin[1]:.2f})"
                seen.add(concept)              # its columns carry a concept already promoted
        if reason:
            held.append({"trial_key": row["trial_key"], "reason": reason})
        else:
            seen.add(concept)
            kept.append(i)
            promoted.append(row["trial_key"])
            lineage[row["trial_key"]] = concept
    body = {"family": family, "rule": {"method": cfg["promotion_method"], "alpha": alpha},
            "promoted": promoted, "held": held, "grade": "E2" if promoted else None,
            "not_promoted": ev["evaluated"] - len(promoted) - len(held),
            "decided_by": "policy:auto", "policy": P.policy_id(engine.policy)}
    if promoted:                               # concept by the columns that matter, per candidate
        body["concepts"] = lineage
    if campaign is not None:
        body["campaign"] = campaign
    return ledger.append("decision", body)["body"]
