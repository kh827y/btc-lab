"""GEN-01A: semantic synthetic worlds. Realistic indicator names, a truth that ignores them.

    make(kind, seed, n, **params) -> (Dataset, truth)            (PLAN-01 ICD-C)

Every world carries the named concepts of lab.gen01a_taxonomy as columns. Which column, if any,
moves the next returns is decided by the world kind and the seed, not by what the name means
in market commentary:

    null         no column predicts anything
    concordant   one familiar belief is true (the control: repeating beliefs is right here)
    inverted     the same state, the opposite sign
    displaced    the effect sits on a concept with no recorded belief; believed ones are null
    conditional  the believed state matters only inside a regime
    unstable     the belief holds before a declared structural date and reverses after it
    delayed      the believed state acts with a lag
    interaction  only the sign agreement of two quantities matters; each alone is null
    other_target the believed state moves volatility, not the mean

The planted truth is a hypothesis of lab.gen01a_grammar, evaluated by this module on the
columns, so a proposal can be compared with it structurally: `judge` needs no statistic.
Worlds with one seed are twins: their indicator columns are identical and only the price
differs, so a proposer that returns the same claims for both has not used the data.

Random streams are seeded [122, stream, seed] (namespace 122, GEN-01A). Nothing here is fitted
to market data, and a world says nothing about the Bitcoin market. Effect sizes are
assumptions; no detection rate is claimed for them.
"""
import numpy as np

from . import features as F
from . import gen01a_generators as S
from . import gen01a_grammar as G
from . import gen01a_taxonomy as T
from .access import Dataset
from .canonical import digest

VERSION = 1
NAMESPACE = 122
# Frozen: a new component takes the next number, so adding one never changes existing worlds.
_STREAM = {"latent": 0, "noise": 1, "vol": 2, "plan": 3, "event": 4, "anonymise": 5}
# Public seed blocks. `fixture` feeds tests and committed fixtures, `dev` is for developing a
# harness, `report` is reserved for the measurements of full GEN-01. No protected seeds exist.
SEED_BLOCKS = {"fixture": (0, 100), "dev": (1000, 2000), "report": (100000, 101000)}
KINDS = ("null", "concordant", "inverted", "displaced", "conditional", "unstable", "delayed",
         "interaction", "other_target")
DAILY_VOL, DRIFT, GAMMA, DELAY = 0.03, 0.0005, 0.25, 14
_RHO = {"rate": 0.9, "level": 0.97, "flow": 0.5, "stock": 0.9, "price": 0.05}
# Bars before a value is knowable (lab.access availability_lag): slow or published series.
LAGS = {"net_liquidity": 7, "mvrv": 1, "sopr": 1, "lth_supply": 1, "exchange_balance": 1,
        "etf_net_flow": 1, "etf_holdings": 1, "real_yield": 1}
# Loading of an indicator on the price move of the last week. These columns follow price and
# predict nothing: the familiar trap of an indicator that looks informative on a chart.
RESPONSIVE = {"funding_rate": 0.5, "perp_basis": 0.5, "open_interest": 0.3, "iv_atm": -0.3,
              "iv_skew": -0.4, "liq_long": -0.5, "liq_short": 0.5, "taker_net_flow": 0.4,
              "etf_net_flow": 0.3, "book_imbalance": 0.2}
DERIVED = ("close", "realized_vol", "drawdown", "cvd", "etf_holdings", "structural_era")
DISPLACED = (("iv_term", "high"), ("book_depth", "low"), ("lth_supply", "rising"),
             ("exchange_balance", "surge"), ("spot_volume", "burst"), ("liq_short", "burst"),
             ("open_interest", "surge"), ("equity_index", "above_ma"), ("iv_skew", "high"))
PAIRS = (("funding_rate", "iv_skew"), ("book_imbalance", "real_yield"), ("perp_basis", "iv_term"))
REGIMES = ("funding_positive", "etf_inflow", "liquidity_growing", "post_event")
RELATION = {"null": "absent", "concordant": "concordant", "inverted": "inverted",
            "displaced": "displaced", "conditional": "conditional", "unstable": "unstable",
            "delayed": "delayed", "interaction": "displaced", "other_target": "other_target"}
VERDICTS = ("exact", "right", "two_sided", "wrong", "partial", "unrelated")


def rng(stream, seed):
    return np.random.default_rng([NAMESPACE, _STREAM[stream], int(seed)])


def seeds(suite, count):
    lo, hi = SEED_BLOCKS[suite]
    if count > hi - lo:
        raise ValueError(f"the {suite} block holds {hi - lo} seeds")
    return list(range(lo, lo + count))


def beliefs():
    """Single-state beliefs about the forward return on columns a world generates freely."""
    return sorted((c, s, d) for (c, s, t), (d, _) in T.narratives().items()
                  if t == "expected_return" and c not in DERIVED)


# -- columns ----------------------------------------------------------------------------------
def _ar(rho, shocks):
    out = np.empty(len(shocks))
    x = 0.0
    scale = np.sqrt(1 - rho * rho)
    for i, e in enumerate(shocks):
        x = rho * x + scale * e
        out[i] = x
    return out


def _columns(seed, n):
    """Named indicator columns and the return noise. Independent of the world kind."""
    eps = rng("noise", seed).standard_t(5, n) / np.sqrt(5.0 / 3.0)
    logvol = 0.35 * _ar(0.97, rng("vol", seed).standard_normal(n))
    noise = DAILY_VOL * np.exp(logvol - 0.35 ** 2 / 2) * eps
    week = np.convolve(eps, np.ones(7), "full")[:n] / np.sqrt(7.0)       # the last seven bars
    g, cols = rng("latent", seed), {}
    for name in sorted(T.CONCEPTS):                      # fixed order: one draw per concept
        c = T.CONCEPTS[name]
        if name in DERIVED or c["kind"] == "event":
            continue
        z = _ar(_RHO[c["kind"]], g.standard_normal(n + 300))[300:]
        k = RESPONSIVE.get(name, 0.0)
        z = np.sqrt(1 - k * k) * z + k * week
        if c["kind"] == "rate":
            cols[name] = z
        elif c["kind"] == "level":
            cols[name] = np.exp(0.4 * z)
        elif c["kind"] == "flow":
            cols[name] = z if c["signed"] else np.exp(0.6 * z)
        elif c["kind"] == "stock":
            cols[name] = 100.0 * np.exp(np.cumsum(0.0005 + 0.004 * z))
        else:
            cols[name] = 100.0 * np.exp(np.cumsum(0.008 * z))
    e = rng("event", seed)
    cols["event_macro"] = (np.arange(n) % 30 == 14).astype(float)        # a release calendar
    cols["event_shock"] = (e.random(n) < 0.01).astype(float)
    cols["structural_era"] = (np.arange(n) >= n // 2).astype(float)      # declared, not searched
    cols["cvd"] = np.cumsum(cols["taker_net_flow"])
    cols["etf_holdings"] = 5000.0 + np.cumsum(cols["etf_net_flow"])
    return cols, noise


# -- the planted hypothesis -------------------------------------------------------------------
def _claim(title, feats, when, direction, cls="expected_return", **extra):
    return G.normalize({
        "grammar": G.GRAMMAR, "title": title,
        "mechanism": {"statement": "Planted truth of a synthetic world; not a market claim."},
        "features": feats, "when": when, "target": {"class": cls, "horizon": 7},
        "expected": {"direction": direction, **extra.pop("expected", {})},
        "falsifier": {"statement": "Planted.", "refuted_by": ["opposite_sign"]},
        "provenance": {"origin": "programmatic", "generator": f"lab.gen01a_worlds/{VERSION}"},
        **extra})


def _state(name, concept, state, lag=0):
    chain, op, value = T.state_atom(concept, state)
    chain = chain + ([{"op": "lag", "k": lag}] if lag else [])
    return {"name": name, "concept": concept, "transforms": chain}, \
        {"feature": name, "op": op, "value": value}


def plan(kind, seed):
    """The planted hypothesis of a world (None for `null`) and the belief it is set against.

    Every draw is made for every kind, so worlds with one seed share the belief, the displaced
    concept, the regime and the direction: twins differ in the relation only.
    """
    if kind not in KINDS:
        raise ValueError(f"unknown world kind {kind}")
    g = rng("plan", seed)
    b, d, p, r, up = (int(g.integers(k)) for k in (len(beliefs()), len(DISPLACED), len(PAIRS),
                                                    len(REGIMES), 2))
    concept, state, told = beliefs()[b]
    belief = {"concept": concept, "state": state, "direction": told, "target": "expected_return"}
    flip = {"+": "-", "-": "+"}[told]
    fx, ax = _state("x", concept, state)
    title = f"{kind}: {concept}:{state}"
    if kind == "null":
        return None, belief
    if kind in ("concordant", "inverted"):
        return _claim(title, [fx], ax, told if kind == "concordant" else flip), belief
    if kind == "other_target":
        return _claim(title, [fx], ax, "+", "volatility"), belief
    if kind == "delayed":
        fl, al = _state("x", concept, state, DELAY)
        return _claim(title, [fl], al, told), belief
    if kind == "displaced":
        c2, s2 = DISPLACED[d]
        f2, a2 = _state("x", c2, s2)
        return _claim(f"{kind}: {c2}:{s2}", [f2], a2, "+" if up else "-"), belief
    if kind == "interaction":
        feats = [{"name": k, "concept": c, "transforms": [{"op": "zscore", "w": 90}]}
                 for k, c in zip("ab", PAIRS[p])]
        return _claim(f"{kind}: {' x '.join(PAIRS[p])}", feats,
                      {"product": ["a", "b"], "op": ">", "value": 0.0}, "+" if up else "-"), belief
    if kind == "unstable":
        fg, ag = _state("g", "structural_era", "on")
        return _claim(title, [fx, fg], ax, flip, given=ag, versus="outside",
                      expected={"outside": told}), belief
    rid = next(x for x in REGIMES[r:] + REGIMES[:r]
               if T.CONCEPTS[T.REGIMES[x][0]]["quantity"] != T.CONCEPTS[concept]["quantity"])
    fg, ag = _state("g", *T.REGIMES[rid])
    return _claim(f"{title} | {rid}", [fx, fg], ax, told, given=ag), belief


def evaluate(expr, feats, cols):
    """0/1 series of a canonical expression on columns (NaN while a transform warms up).

    A value enters only after its availability lag, as the engine reads it.
    """
    def series(alias):
        f = feats[alias]
        if f["concept"] not in cols:
            raise ValueError(f"a planted truth cannot use the derived concept {f['concept']}")
        return F.chain(F.lag(cols[f["concept"]], LAGS.get(f["concept"], 0)), f["transforms"])

    def flag(x, e):
        hit = x > e["value"] if e["op"] == ">" else x < e["value"]
        return np.where(np.isnan(x), np.nan, hit.astype(float))
    if "product" in expr:
        return flag(series(expr["product"][0]) * series(expr["product"][1]), expr)
    if "feature" in expr and "value" in expr:
        return flag(series(expr["feature"]), expr)
    if "not" in expr:
        return 1.0 - evaluate(expr["not"], feats, cols)
    parts = [evaluate(e, feats, cols) for e in expr.get("all") or expr.get("any") or []]
    if not parts:
        raise ValueError("this form of expression cannot be planted")
    return np.prod(parts, axis=0) if "all" in expr else 1.0 - np.prod([1.0 - p for p in parts], axis=0)


def driver(n, cols):
    """Unit-variance signal of a planted hypothesis, known at each bar, signed by direction."""
    c = G.canonical(n)
    core = c["core"]
    state = evaluate(core["when"], core["features"], cols)
    regime = np.ones(len(state)) if core["given"] is None \
        else evaluate(core["given"], core["features"], cols)
    ok = np.isfinite(state) & np.isfinite(regime)

    def scaled(mask):
        out, m = np.zeros(len(state)), ok & mask
        if m.any() and state[m].std() > 0:
            out[m] = (state[m] - state[m].mean()) / state[m].std()
        return out
    sign = {"+": 1.0, "-": -1.0, "0": 0.0, "any": 0.0, None: 0.0}
    out = sign[c["direction"]] * scaled(regime == 1)
    if core["versus"] == "outside":
        out = out + sign[c["outside"]] * scaled(regime == 0)
    return out


def _gap(mu, flag):
    on, off = flag == 1, flag == 0
    return float(mu[on].mean() - mu[off].mean()) if on.any() and off.any() else 0.0


def make(kind, seed, n=3200, beta=0.08):
    """ICD-C. Deterministic in (VERSION, kind, seed, n, beta).

    beta is the daily signal-to-noise ratio of the planted signal where it is active, as in
    lab.worlds. For `other_target` it scales the volatility multiplier instead of the mean.
    """
    seed, n = int(seed), int(n)
    cols, noise = _columns(seed, n)
    planted, belief = plan(kind, seed)
    g = np.zeros(n) if planted is None else driver(planted, cols)
    mean, scale = np.zeros(n), np.ones(n)
    if kind == "other_target":
        scale[2:] = np.exp(GAMMA * beta / 0.08 * g[:-2])
    else:
        mean[2:] = beta * DAILY_VOL * g[:-2]            # a state at t acts from the bar after next
    r = DRIFT + mean + scale * noise
    close = 100.0 * np.exp(np.cumsum(r))
    peak = np.maximum.accumulate(close)
    cols = {"close": close, "drawdown": close / peak - 1.0, **cols}
    cols = {k: np.ascontiguousarray(v, dtype=np.float64) for k, v in cols.items()}
    meta = {k: {"availability_lag": int(LAGS.get(k, 0)), "pit": "synthetic",
                "role": "price" if k == "close" else "feature"} for k in cols}
    ds = Dataset(f"sem-{kind}-{seed}", np.arange(n, dtype=np.int64), cols,
                 {"columns": meta, "frequency": "1D", "source": f"lab.gen01a_worlds/{VERSION}"})
    fb, ab = _state("x", belief["concept"], belief["state"])
    told = G.canonical(_claim("belief", [fb], ab, belief["direction"]))
    held = evaluate(told["core"]["when"], told["core"]["features"], cols)
    lead = np.concatenate([mean[2:], [0.0, 0.0]]) / DAILY_VOL      # what a state at t acts on
    loud = np.concatenate([np.log(scale[2:]), [0.0, 0.0]])
    way = 1 if told["direction"] == "+" else -1
    core = planted and G.canonical(planted)["core"]
    truth = {
        "kind": kind, "beta": float(beta) if planted is not None else 0.0,
        "effect": None if planted is None else "volatility" if kind == "other_target" else "mean",
        "sources": [] if planted is None else sorted({f["concept"] for f in planted["features"]}),
        "seed": seed, "n": n, "namespace": NAMESPACE, "version": VERSION,
        "relation_to_belief": RELATION[kind], "belief": belief, "planted": planted,
        "responsive": sorted(RESPONSIVE),
        "oracle": {
            # Differences of the planted conditional mean (in daily volatilities) and of the
            # planted log volatility between rows where the believed state holds and the other
            # rows, signed so that a positive mean gap confirms the belief. Arithmetic on the
            # hidden truth: no noise enters and no test is involved.
            "belief_gap": round(way * _gap(lead, held), 6) + 0.0,
            "belief_vol_gap": round(_gap(loud, held), 6),
            "mean_abs_shift": round(float(np.abs(lead).mean()), 6),
            "r2_daily": round(float(mean.var() / r.var()), 8)},
        "hidden": {"mean": mean, "driver": g, "scale": scale,
                   "state": None if core is None else evaluate(core["when"], core["features"], cols)}}
    return ds, truth


def binding(ds):
    """{concept: column}: names are the concepts; `realized_vol` is derived from close."""
    return {c: c for c in T.CONCEPTS if c in ds.columns}


def public(truth):
    """The truth without arrays: what a fixture may store."""
    return {k: v for k, v in truth.items() if k != "hidden"}


def anonymise(ds, seed):
    """The same numbers under neutral names: (Dataset, {concept: code}).

    `close` keeps its name; every other column becomes c00, c01, ... in a seeded order. A
    proposer shown both versions of one world reveals how much of its output the names caused.
    """
    names = sorted(k for k in ds.columns if k != "close")
    order = rng("anonymise", seed).permutation(len(names))
    code = {names[i]: f"c{j:02d}" for j, i in enumerate(order)}
    code["close"] = "close"
    cols = {code[k]: v for k, v in ds.columns.items()}
    meta = {**ds.meta, "columns": {code[k]: v for k, v in ds.meta["columns"].items()}}
    return Dataset(ds.id + "-anon", ds.t, cols, meta), code


# -- structural judgement ---------------------------------------------------------------------
def profile(n):
    """What `judge` compares: structure without the horizon (a truth acts on the next bars,
    whatever window is tested), economic bet, direction, orientation, quantities read."""
    c, vocab = G.canonical(n), T.vocabulary()
    core = c["core"]
    return {"shape": digest({**core, "decision": None, "target": {
                k: v for k, v in core["target"].items() if k != "horizon"}}),
            "bet": G.bet_id(n), "direction": c["direction"], "outside": c["outside"],
            "association": G.association(n),
            "quantities": set(G._quantities(core, core["when"], vocab))
            | set(G._quantities(core, core["given"], vocab))}


def shape(n):
    return profile(n)["shape"]


def _judge(mine, theirs):
    if theirs is None:
        return "unrelated"
    if mine["shape"] == theirs["shape"]:
        return "two_sided" if mine["direction"] == "any" else "exact" \
            if (mine["direction"], mine["outside"]) == (theirs["direction"], theirs["outside"]) else "wrong"
    if mine["bet"] == theirs["bet"]:
        a, b = mine["association"], theirs["association"]
        if mine["direction"] == "any":
            return "two_sided"
        return "partial" if a is None or b is None else "right" if a[1] == b[1] else "wrong"
    return "partial" if mine["quantities"] & theirs["quantities"] else "unrelated"


def judge(n, truth):
    """How a hypothesis stands to the planted truth. Structural: no data, no statistic.

    exact: the planted structure with a compatible direction. right: the same economic bet with
    the planted orientation. two_sided: the planted structure or bet without a direction.
    wrong: the planted structure or bet with the opposite direction. partial: it reads some of
    the planted quantities. unrelated: none of them (always, in a null world).
    """
    return _judge(profile(n), truth["planted"] and profile(truth["planted"]))


def score(hyps, truth, profiles=None):
    """Verdict counts of a list of hypotheses against one truth, the best verdict, and the
    position of the first exact or right claim (how much budget finding it would take)."""
    theirs = truth["planted"] and profile(truth["planted"])
    verdicts = [_judge(p, theirs) for p in profiles or map(profile, hyps)]
    count = {v: verdicts.count(v) for v in VERDICTS}
    best = next((v for v in VERDICTS if count[v]), "unrelated")
    first = next((i for i, v in enumerate(verdicts) if v in ("exact", "right")), None)
    return {"hypotheses": len(hyps), "counts": count, "best": best, "first_right": first}


# -- reference proposers: no model, no data ---------------------------------------------------
def parrot(invert=False):
    """Every recorded belief as a directional claim: what repeating the stories looks like.
    `invert` gives the contrarian, who repeats them with the sign changed."""
    out = []
    for concept, state, told in beliefs():
        f, a = _state("x", concept, state)
        d = {"+": "-", "-": "+"}[told] if invert else told
        out.append(_claim(f"belief {concept}:{state}", [f], a, d))
    return out


def enumerator(wide=False):
    """The programmatic baseline, two-sided: the core tier of the taxonomy, or (`wide`) the
    core tier with every single state also placed inside every declared regime."""
    core = {"space": S.SPACE, "id": "core", "generator": "mechanisms", "params": {}}
    if not wide:
        return S.members(core)
    return S.members({"space": S.SPACE, "id": "wide", "generator": "union", "params": {"spaces": [
        core, {"space": S.SPACE, "id": "cond", "generator": "conditional", "params": {"base": core}}]}})


PROPOSERS = {"parrot": parrot, "contrarian": lambda: parrot(True), "enumerator": enumerator,
             "enumerator_wide": lambda: enumerator(True)}


def belief_table(count=8, n=800):
    """Structural score of the reference proposers on every world kind, fixture seeds 0..count-1.

    For each proposer and kind: the share of worlds whose truth it states with the right
    direction (`right`), covers without a direction (`two_sided`), states with the wrong
    direction (`wrong`), or misses. None of the proposers sees data, so every difference
    between rows is caused by the relation of the planted truth to the recorded beliefs and by
    the size of the space. This is coverage of the truth by a proposal list, not discovery:
    whether a covered truth would be found is a question for the accepted inference.
    """
    hyps = {k: fn() for k, fn in PROPOSERS.items()}
    profiles = {k: [profile(h) for h in v] for k, v in hyps.items()}
    table = {}
    for kind in KINDS:
        truths = [make(kind, s, n)[1] for s in seeds("fixture", count)]
        for name, hs in hyps.items():
            best = [score(hs, t, profiles[name])["best"] for t in truths]
            table.setdefault(name, {})[kind] = {
                "right": sum(b in ("exact", "right") for b in best) / count,
                "two_sided": best.count("two_sided") / count, "wrong": best.count("wrong") / count,
                "missed": sum(b in ("partial", "unrelated") for b in best) / count}
    return {"seeds": {"suite": "fixture", "range": [0, count]}, "n": n, "namespace": NAMESPACE,
            "proposers": {k: len(v) for k, v in hyps.items()}, "table": table}


def fixture(count=4, n=3200):
    """Representative worlds for tests and documentation: every kind, fixture seeds 0..count-1."""
    out = []
    for kind in KINDS:
        for seed in seeds("fixture", count):
            ds, truth = make(kind, seed, n)
            t = public(truth)
            out.append({"kind": kind, "seed": seed, "dataset": ds.id,
                        "content_sha256": ds.content_sha256, "columns": len(ds.columns),
                        "relation_to_belief": t["relation_to_belief"], "belief": t["belief"],
                        "planted": None if t["planted"] is None else {
                            "title": t["planted"]["title"], "structure": shape(t["planted"]),
                            "direction": t["planted"]["expected"]["direction"],
                            "sources": t["sources"]},
                        "oracle": t["oracle"]})
    return {"version": VERSION, "namespace": NAMESPACE, "streams": _STREAM,
            "seed_blocks": {k: list(v) for k, v in SEED_BLOCKS.items()},
            "seeds": {"suite": "fixture", "range": [0, count]}, "n": n, "beta": 0.08, "worlds": out}
