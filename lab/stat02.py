"""STAT-02: candidate inference that keeps return-driven rules in the lab. Synthetic study only.

Nothing here is used by `lab.engine`. The module holds the alternatives measured in
docs/lab/results/stat02/ and the design recommended in docs/lab/handoffs/STAT-02.md; the changes
the engine would need are an unapplied patch in the results directory. Measured rates are
properties of synthetic worlds, not guarantees on market data.

STAT-01 (`lab.inference`) does not admit a rule whose signal follows returns. That one screen
removes three different things: rules computed from the price itself, features that respond to
the same day's return, and anything whose changes happen to correlate with returns. This module
keeps the three apart and gives each a statistic instead of an exclusion.

1. Class. `classify` names a rule `price_path` (every input is computed from the target price),
   `responsive` (an input follows recent returns, or only part of the inputs is the price) or
   `exogenous`. The class is computed from the spec and the inputs, never from later returns.
2. Batch test. `block_test` is the causal statistic of STAT-01 (expanding-mean positions,
   forward-demeaned returns) for every class, with batches as long as the weights remember.
   The batch length is taken directly (`design="direct"`) instead of through whole blocks of
   bars, which wasted up to half of the batches.
3. Price-path rules. Under the null of unpredictable returns with a symmetric conditional law,
   the signs of the demeaned returns are exchangeable given the past, so the null law of any
   statistic of a rule that is a function of the price can be simulated: flip signs, rebuild
   the price, recompute the rule (`recursive_flip`). The skew that excluded these rules is in
   the simulated law as well. The idea is the exact sign test under feedback of Campbell and
   Dufour (1995, 1997) with the recursive design of Goncalves and Kilian (2004).
4. Family. `family_test` puts each member in the tier of its own batch length and runs the
   joint sign-flip test inside every tier; tiers share the level by their size. A fast rule
   no longer inherits the few batches of the slowest member, and a member takes part only if
   it has Q_FAMILY live batches of its own, the same batches a single test would use.
5. Admission. `eligible` is what can be computed at run time. `admission` adds the lookup in a
   matrix of measured cells and fails closed: a cell that is absent, failed or incomplete is
   not admitted (docs/lab/results/stat02/admissibility.json).
"""
import json
import math
from pathlib import Path

import numpy as np
from scipy import special

from . import engine as G
from . import evaluate as E
from . import inference as I
from .access import Dataset
from .spec import used_features

NAMESPACE = 121                       # random streams of this module: [121, stream, seed]
SEEDS = {"tune": 121_000_000, "report": 121_600_000}   # 121_500_000-121_599_999 is spent (PROTOCOL.md)
_STREAM = {"flip": 0, "family": 1, "worlds": 2}
Q_MIN, Q_FAMILY = I.Q_MIN, I.Q_FAMILY
CAP = 40                              # most batches of a test, as in lab.evaluate.batches
LADDER = 2.0                          # tiers of a family: batch lengths 40, 80, 160, ... bars
# Family design, chosen on tuning seeds (docs/lab/results/stat02/experiments/famdesign.out.txt).
FAMILY_CORR = 0.05                    # neighbour correlation the batches of a family tolerate (single test: 0.10)
ENERGY = True                         # family members must spread their weights over Q_FAMILY batches
MARGIN = 1.0                          # measured and left at 1: a margin on the estimated memory changed nothing
QUIET = 2.5                           # |response| below QUIET / sqrt(rows) on every input: no response seen
CLASSES = ("exogenous", "responsive", "price_path")


# -- class of a rule ----------------------------------------------------------------------------------
def response(x, r, lags=I.RESPONSE_LAGS):
    """(correlation, lag, rows): the largest correlation of the changes of `x` with the return of
    the same or one of the `lags - 1` previous bars. The arithmetic of lab.inference.return_driven,
    for any series; it uses inputs only, never a return that follows a decision."""
    x, n_rows = np.asarray(x, dtype=float), len(r)
    if n_rows <= lags + 30:
        return 0.0, 0, 0
    change = np.concatenate([[np.nan], np.diff(x)])[lags:]
    ok = np.isfinite(change)
    back = [r[lags - lag:n_rows - lag] for lag in range(lags)]
    for b in back:
        ok = ok & np.isfinite(b)
    count = int(ok.sum())
    if count < 30:
        return 0.0, 0, count
    c = np.where(ok, change, 0.0)
    c = (c - c.sum() / count) * ok
    best, at = 0.0, 0
    for lag, b in enumerate(back):
        b = np.where(ok, b, 0.0)
        var = (b @ b - b.sum() ** 2 / count) * (c @ c)
        corr = float(c @ b / math.sqrt(var)) if var > 0 else 0.0
        if abs(corr) > abs(best):
            best, at = corr, lag
    return best, at, count


def sources(n, ds):
    """The raw columns a rule reads, before any transform: what `classify` tests for a response.

    The untransformed column is tested because a transform can hide the response from a test on
    the signal: a lag moves it beyond the lags inspected and an absolute value removes its sign.
    """
    used = used_features(n)
    return [ds.columns[f["source"]] for f in n["features"] if f["name"] in used]


def classify(n, series, raw=None):
    """{"class", "response", "lag", "quiet", "reason"} of a rule on one dataset.

    price_path   every input is computed from the target price: the rule is a function of the path.
    responsive   the signal, a raw input (`raw`, from `sources`) or the eligibility mask follows
                 recent returns by at least max(RESPONSE_CORR, 4 / sqrt(rows)), or only some of
                 the inputs are the price.
    exogenous    neither. `quiet` adds that nothing tested reaches QUIET / sqrt(rows).
    Only inputs are used, never a return that follows a decision. A response that is too weak,
    too late or not linear stays unseen; the statistic does not rely on the class for its
    centring, only for the admission cell.
    """
    used = used_features(n)
    src = [f["source"] for f in n["features"] if f["name"] in used]
    target = n["target"]["source"]
    if src and all(s == target for s in src):
        return {"class": "price_path", "response": 1.0, "lag": 0, "quiet": False,
                "reason": "every input is computed from the target price"}
    r = series["r"]
    tested = [series["signal"], series["eligible"].astype(float)] + [x[:len(r)] for x in (raw or [])]
    best, at, soft = 0.0, 0, 0.0
    for x in tested:
        corr, lag, count = response(x, r)
        if not count:
            continue
        if abs(corr) > abs(best):
            best, at = corr, lag
        soft = max(soft, abs(corr) * math.sqrt(count))
        if abs(corr) >= max(I.RESPONSE_CORR, 4.0 / math.sqrt(count)):
            return {"class": "responsive", "response": corr, "lag": lag, "quiet": False,
                    "reason": f"an input follows the return {lag} bars earlier (correlation {corr:+.2f})"}
    if any(s == target for s in src):
        return {"class": "responsive", "response": best, "lag": at, "quiet": False,
                "reason": "one input is computed from the target price"}
    return {"class": "exogenous", "response": best, "lag": at, "quiet": soft < QUIET, "reason": None}


# -- single test --------------------------------------------------------------------------------------
def batch_design(n_bars, need, kind="direct"):
    """(batches, bars per batch) for a series of `n_bars` whose weights need `need` bars a batch.

    "direct": batches of at least max(40, need) bars, at most CAP of them.
    "i1":     lab.inference.block_design, the design of STAT-01: whole blocks of ceil(need / 40)
              bars and at least 40 blocks a batch, so a batch is up to twice as long as needed.
    """
    if kind == "i1":
        _, q, length = I.block_design(n_bars, need)
        return q, length
    length = max(E.MIN_BATCH_ROWS, int(math.ceil(need)))
    q = int(min(CAP, n_bars // length))
    return q, (n_bars // q if q else 0)


def guard_memory(w, blocks=8):
    """Half the variance ratio of the weights at the longest scale the sample resolves.

    `lab.inference.memory` sums autocorrelations up to the first non-positive one. A weight with a
    fast flicker inside a slow envelope (a level rule on a very persistent feature that hovers at
    its threshold) ends that sum early and looks fast, although its long swings are what meets a
    drift regime. The variance of the sums of `blocks` equal blocks, over block length times the
    variance of one weight, estimates the same memory at the scale of an eighth of the sample
    without that truncation; it is noisy, so only half of it is used, which leaves a weight with
    one time scale to the autocorrelation sum and catches the slow envelope.
    """
    x = np.asarray(w, dtype=float)
    size = len(x) // blocks
    if size < 2:
        return 1.0
    x = x[:size * blocks] - x[:size * blocks].mean()
    var = float(x @ x) / len(x)
    if var <= 0:
        return 1.0
    sums = x.reshape(blocks, size).sum(axis=1)
    return float(0.5 * (sums @ sums) / blocks / (size * var))


def design_memory(tr, guard=False):
    """Bars the weights of a trial remember: the autocorrelation sum, or the long-scale guard if larger."""
    return max(tr.tau(), guard_memory(tr.weights())) if guard else tr.tau()


def path_reasons(tr):
    """Why a trial cannot use the per-bar statistic at all (the reasons of lab.inference, minus the
    return-driven screen)."""
    out = []
    if not tr.additive:
        out.append("path: forward_min_return and the controls baseline use the per-decision path")
    if tr.n["signal"]["kind"] in ("linear_wf", "plugin"):
        out.append(f"signal: {tr.n['signal']['kind']} signals are not admitted (size not established)")
    return out


def bars(tr, centring="causal"):
    """Per-bar terms: causal (expanding-mean positions, forward-demeaned returns) or the full-sample
    centring of B1, which is unbiased only when the positions do not depend on earlier returns."""
    return I.causal_bars(tr) if centring == "causal" else I.legacy_bars(tr)


def block_test(tr, cls=None, centring="causal", design="direct", rule=None, q_min=None, guard=False):
    """Batch-means t-test with batches as long as the weights remember.

    centring "dual" uses the full-sample centring when `cls` says no input responds to returns
    (class exogenous and quiet) and the causal one otherwise. Returns the statistic for whatever
    number of batches fits; `eligible` says whether q_min batches of the needed length do.
    """
    q_min = Q_MIN if q_min is None else q_min
    if centring == "dual":
        centring = "full" if cls and cls["class"] == "exogenous" and cls["quiet"] else "causal"
    e, tau = bars(tr, centring), design_memory(tr, guard)
    need = I.batch_need(tau, rule)
    q, length = batch_design(len(e), need, design)
    reasons = path_reasons(tr)
    if q < 2:
        return {"t": 0.0, "q": q, "p_two": 1.0, "tau": tau, "need": need, "batch_bars": 0,
                "sum": float(e.sum()), "centring": centring, "eligible": False,
                "reasons": reasons + ["effective sample: not even two batches of the needed length fit"]}
    d = I.aggregate(e, I.block_design(len(e), need)[0]) if design == "i1" else e
    bm = I._test(d, q)
    if q < q_min or length < need:
        reasons.append(f"effective sample: the weights remember about {tau:.0f} bars, so a batch needs "
                       f"{need:.0f} bars; {q} batches of {length} bars fit, {q_min} are required")
    return {"t": bm["t"], "q": q, "p_two": bm["p_two"], "tau": tau, "need": need, "batch_bars": length,
            "sum": float(e.sum()), "centring": centring, "eligible": not reasons, "reasons": reasons}


def one_sided(t, q):
    """(upper, lower) one-sided p-values of a batch t-statistic with q batches."""
    return float(special.stdtr(q - 1, -t)), float(special.stdtr(q - 1, t))


# -- price-path rules: recursive sign randomisation -------------------------------------------------
def bar_t(tr):
    """Causal sum over the square root of its realised quadratic variation: no batches."""
    e = I.causal_bars(tr)
    v = float(e @ e)
    return float(e.sum() / math.sqrt(v)) if v > 0 else 0.0


def flip_paths(price, reps, seed):
    """`reps` price paths with the signs of the demeaned returns changed at random; row 0 is the
    observed path. Returns None when the price has a gap (nothing is interpolated)."""
    price = np.asarray(price, dtype=float)
    if len(price) < 3 or not np.isfinite(price).all() or (price <= 0).any():
        return None
    r = np.diff(np.log(price))
    mean = r.mean()
    eta = np.where(np.random.default_rng([NAMESPACE, _STREAM["flip"], int(seed)]).random((reps, len(r))) < 0.5,
                   -1.0, 1.0)
    eta = np.vstack([np.ones(len(r)), eta])
    steps = mean + eta * (r - mean)
    return price[0] * np.exp(np.concatenate([np.zeros((reps + 1, 1)), np.cumsum(steps, axis=1)], axis=1))


def recursive_flip(specs, ds, reps=199, seed=0, stat=bar_t):
    """Null law of `stat` for rules that are functions of the target price: (T, usable).

    T[0] is the observed statistic of every spec and T[1:] its value on `reps` paths whose
    demeaned returns had their signs changed, with the rule recomputed on each path. Under
    unpredictable returns with a conditional law symmetric about a constant mean the rows are
    exchangeable, whatever the rule does with the path (heteroskedasticity included). All specs
    must share one target price and read nothing else; `usable` marks the specs that do.
    """
    target = specs[0]["target"]["source"]
    ok = np.array([n["target"]["source"] == target and n["target"]["kind"] == "forward_log_return"
                   and n["baseline"]["kind"] == "exposure_matched"
                   and n["signal"]["kind"] in ("feature", "product")
                   and all(f["source"] == target for f in n["features"] if f["name"] in used_features(n))
                   for n in specs])
    paths = flip_paths(ds.columns[target], reps, seed)
    T = np.full((reps + 1, len(specs)), np.nan)
    if paths is None or not ok.any():
        return T, np.zeros(len(specs), dtype=bool)
    for j, path in enumerate(paths):
        one = Dataset(ds.id, ds.t, {**ds.columns, target: path}, ds.meta)
        cache = {}
        for k, n in enumerate(specs):
            if ok[k]:
                tr = I.Trial(n, G.compute(n, one, cache=cache))
                T[j, k] = stat(tr) if tr.usable else np.nan
    usable = ok & np.isfinite(T).all(axis=0)
    return T, usable


def flip_summary(T):
    """Per spec: p-values of each tail, and the observed statistic standardised by its simulated
    null law (the `t` reported for a recursive test; mean zero under the null by construction)."""
    obs, null = T[0], T[1:]
    reps = len(null)
    p_up = (1.0 + (null >= obs).sum(axis=0)) / (reps + 1.0)
    p_lo = (1.0 + (null <= obs).sum(axis=0)) / (reps + 1.0)
    sd = null.std(axis=0, ddof=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        z = np.where(sd > 0, (obs - null.mean(axis=0)) / sd, 0.0)
    return {"t": z, "raw": obs, "p_upper": p_up, "p_lower": p_lo,
            "p_two": np.minimum(1.0, 2.0 * np.minimum(p_up, p_lo)), "reps": reps}


def flip_max(T, sides=None):
    """Selection-adjusted p-values over the specs of one recursive tier (single-step max-T)."""
    k = T.shape[1]
    sides = np.zeros(k) if sides is None else np.asarray(sides, dtype=float)
    mean, sd = T[1:].mean(axis=0), T[1:].std(axis=0, ddof=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        z = np.where(sd > 0, (T - mean) / sd, 0.0)
    stat = np.where(sides == 0, np.abs(z), z * sides)
    return (stat.max(axis=1)[:, None] >= stat[0][None, :]).mean(axis=0), z[0]


# -- family -------------------------------------------------------------------------------------------
def effective_batches(w, start, q, m):
    """Number of batches that carry the weights: (sum of batch energies)^2 / sum of their squares.

    `w` are the weights of a member from row `start` of a calendar of q batches of m rows. A rule
    that is on in one short episode has q batches on paper and two or three in fact; the rest
    hold only the small, slowly decaying remainder of the expanding centre, which has one sign
    for hundreds of bars and follows a drift regime. Only weights are used, never returns.
    """
    full = np.zeros(q * m)
    w = np.asarray(w, dtype=float)[:max(q * m - start, 0)]
    full[start:start + len(w)] = w
    e = (full ** 2).reshape(q, m).sum(axis=1)
    return float(e.sum() ** 2 / (e @ e)) if e.sum() > 0 else 0.0


def tier_length(need, ladder=LADDER):
    """Smallest batch length of the ladder 40 * ladder**j that covers `need` bars."""
    if need <= E.MIN_BATCH_ROWS:
        return E.MIN_BATCH_ROWS
    return int(math.ceil(E.MIN_BATCH_ROWS * ladder ** math.ceil(math.log(need / E.MIN_BATCH_ROWS, ladder) - 1e-9)))


def family_test(specs, series, ds=None, reps=1999, seed=0, sides=None, centring="causal", ladder=LADDER,
                q_family=None, rule=None, trials=None, classes=None, recursive=0, common=False,
                exclude=(), guard=False, two_sided=("responsive", "price_path"), margin=None,
                energy=None):
    """Selection-adjusted p-values of a declared family: {"p_adj", "t", "admitted", "length", ...}.

    Every member gets the batch length of its own weights, rounded up to a tier of the ladder.
    The batches of a family are twice as long as those of a single test (FAMILY_CORR): a family
    test reads the far tail, where the leftover dependence between batches counts for more.
    Inside a tier the batch means of all members sit on one calendar (the rows any member of the
    family uses) and the joint sign-flip max-statistic gives p-values adjusted within the tier;
    they are then multiplied by (admitted members / members of the tier), a Bonferroni split of
    the level by tier size, so the family-wise error is controlled across tiers.

    A member is admitted only if its tier has q_family batches, the member itself is live in
    q_family of them (which implies that its single test is eligible with those batches) and,
    with `energy`, its weights are spread over the equivalent of q_family batches
    (`effective_batches`). `margin` asks that q_family batches still fit if the weights
    remembered that many times as long; it is kept for the record and has no effect at 1.
    `common=True` puts all members in the tier of the slowest one (the STAT-01 calendar).
    `exclude` lists classes that take no part (("responsive", "price_path") is the STAT-01 screen).
    Members of the classes in `two_sided` are tested two-sided whatever `sides` says: the batch
    statistic of a rule that follows returns is skewed, so its tails are not valid one at a time.
    With `recursive` > 0 and `ds`, price-path members form a tier of their own that is judged by
    recursive sign randomisation with that many paths.
    """
    q_family = Q_FAMILY if q_family is None else q_family
    margin = MARGIN if margin is None else margin
    energy = ENERGY if energy is None else energy
    rule = ("stress", I.STRESS, FAMILY_CORR) if rule is None else rule
    k_all = len(specs)
    trials = trials or [I.Trial(n, s) for n, s in zip(specs, series)]
    classes = classes or [classify(n, s, sources(n, ds) if ds is not None else None)
                          for n, s in zip(specs, series)]
    sides = np.zeros(k_all) if sides is None else np.array(sides, dtype=float)
    p_adj, t = np.ones(k_all), np.zeros(k_all)
    admitted, length = np.zeros(k_all, dtype=bool), np.zeros(k_all, dtype=int)
    reasons = [None] * k_all
    cols, need = {}, {}
    flip = []
    for k, tr in enumerate(trials):
        why = path_reasons(tr) if tr.usable else ["no usable rows"]
        if not why and classes[k]["class"] in exclude:
            why = [f"class {classes[k]['class']} takes no part"]
        if why:
            reasons[k] = why[0]
        elif recursive and ds is not None and classes[k]["class"] == "price_path":
            flip.append(k)
        else:
            mode = centring
            if mode == "dual":
                mode = "full" if classes[k]["class"] == "exogenous" and classes[k]["quiet"] else "causal"
            cols[k], need[k] = bars(tr, mode), I.batch_need(design_memory(tr, guard), rule)
            if classes[k]["class"] in two_sided:
                sides[k] = 0.0
    T, good, sel = None, [], []
    if flip:
        T, usable = recursive_flip([specs[k] for k in flip], ds, recursive, seed)
        for i, (k, u) in enumerate(zip(flip, usable)):
            if u:
                good.append(k)
                sel.append(i)
            else:
                reasons[k] = "price path: the rule could not be recomputed on randomised paths"
    tiers, ready = {}, {}
    if cols:
        lo, hi = min(trials[k].lo for k in cols), max(trials[k].hi for k in cols)
        rows = hi - lo
        slowest = max(tier_length(need[k], ladder) for k in cols)
        for k in cols:
            want = slowest if common else tier_length(need[k], ladder)
            tiers.setdefault(want, []).append(k)
            length[k] = want
        for want, members in sorted(tiers.items()):
            q = int(min(CAP, rows // want))
            if q < q_family:
                for k in members:
                    reasons[k] = (f"family: {q} batches of {want} bars fit the family's {rows} rows, "
                                  f"{q_family} are required")
                continue
            m = rows // q
            D = np.zeros((q * m, len(members)))
            keep = []
            for j, k in enumerate(members):
                a, b = trials[k].lo - lo, min(trials[k].hi - lo, q * m)
                if b > a:
                    D[a:b, j] = cols[k][:b - a]
                live = int(((D[:, j] != 0).reshape(q, m).sum(axis=1) * 2 >= m).sum())
                spare = rows // max(E.MIN_BATCH_ROWS, int(math.ceil(margin * need[k])))
                spread = effective_batches(trials[k].weights()[:max(b - a, 0)], a, q, m) if energy else q
                if live < q_family:
                    reasons[k] = (f"family: live in {live} of the {q} batches of its tier, "
                                  f"{q_family} are required")
                elif spread < q_family:
                    reasons[k] = (f"family: its weights are concentrated in about {spread:.0f} of the {q} "
                                  f"batches of its tier, {q_family} are required")
                elif spare < q_family:
                    reasons[k] = (f"family: {q_family} batches do not fit if the weights remember {margin:g} times "
                                  f"the estimated {need[k]:.0f} bars a batch needs")
                else:
                    keep.append(j)
            if keep:
                ready[want] = ([members[j] for j in keep], D[:, keep], q)
    total = sum(len(v[0]) for v in ready.values()) + len(good)
    for want, (members, D, q) in ready.items():
        sf = E.sign_flip_max_t(E.batch_matrix(D, q), reps, seed, sides[members])
        p_adj[members] = np.minimum(1.0, sf["p_adj"] * total / len(members))
        t[members], admitted[members] = sf["t"], True
    if good:
        p, z = flip_max(T[:, sel], sides[good])
        p_adj[good] = np.minimum(1.0, p * total / len(good))
        t[good], admitted[good], length[good] = z, True, -1
    return {"p_adj": p_adj, "t": t, "admitted": admitted, "length": length, "reasons": reasons,
            "classes": [c["class"] for c in classes], "tiers": {int(k): len(v) for k, v in tiers.items()},
            "members": int(admitted.sum())}


# -- admission ----------------------------------------------------------------------------------------
H_GRID = (7, 28, 56, 90)                       # horizons of the measured map
BARS_GRID = (250, 500, 1000, 2000, 3500)       # bars of the series a test runs on
TAU_GRID = (16, 32, 64, 128, 256, 512)         # weight memory in bars
USES = ("one_sided", "two_sided")
MATRIX_FILE = Path(__file__).resolve().parents[1] / "docs" / "lab" / "results" / "stat02" / "admissibility.json"
_MATRIX = {}


def cell_key(cls, horizon, bars, tau=None):
    """Matrix cell of a trial, or None when it lies outside the measured grid.

    Horizon and memory are rounded up to the next grid value and the bars down: a trial is
    judged by a cell that was measured with a horizon and a memory at least as long and a
    sample at most as long. A price-path rule has no memory coordinate, because its test does
    not use batches. Outside the grid there is no cell, and no admission.
    """
    h = next((g for g in H_GRID if horizon <= g), None)
    rows = max((g for g in BARS_GRID if bars >= g), default=None)
    if h is None or rows is None:
        return None
    if cls == "price_path":
        return f"price_path|h{h}|bars{rows}"
    mem = next((g for g in TAU_GRID if tau is not None and tau <= g), None)
    return None if mem is None else f"{cls}|h{h}|bars{rows}|tau{mem}"


def load_matrix(path=None):
    """Cells of the admissibility matrix; an absent or unreadable file admits nothing."""
    path = Path(path or MATRIX_FILE)
    if path not in _MATRIX:
        try:
            _MATRIX[path] = json.loads(path.read_text("utf-8"))["cells"]
        except (OSError, ValueError, KeyError):
            _MATRIX[path] = {}
    return _MATRIX[path]


def admission(tr, cls, use="one_sided", matrix=None, test=None):
    """Runtime eligibility and validated admission of one trial, kept apart. Fails closed.

    eligible    the statistic of the class can be computed with enough batches: something the
                engine can check on any dataset. It is not evidence that the test holds its level.
    validated   eligible, and the trial's cell of the matrix was measured on reporting seeds in
                every null world and met the criterion of `use` in all of them. A cell that is
                absent, incomplete or failed is not validated, whatever the reason.
    `use` is "one_sided" (each tail on its own: criterion (b) of STAT-01) or "two_sided".
    """
    matrix = load_matrix() if matrix is None else matrix
    reasons = path_reasons(tr) if tr.usable else ["no usable rows"]
    key = None
    if not reasons:
        if cls["class"] == "price_path":
            if not np.isfinite(tr.series["r"][1:]).all():
                reasons.append("price path: a bar without a return; the rule cannot be recomputed on "
                               "randomised paths")
            key = cell_key("price_path", tr.h, tr.hi - tr.lo)
        else:
            test = test or block_test(tr, cls)
            reasons += test["reasons"]
            key = cell_key(cls["class"], tr.h, tr.hi - tr.lo, test["tau"])
    eligible = not reasons
    status = "not_eligible"
    if eligible:
        status = "unmapped" if key is None else matrix.get(key, {}).get(use, "unmapped")
        if status != "validated":
            reasons.append(f"admission: cell {key} is {status} for {use.replace('_', '-')} use "
                           "(docs/lab/results/stat02/admissibility.json)")
    return {"eligible": eligible, "validated": eligible and status == "validated", "cell": key, "status": status,
            "use": use, "class": cls["class"], "reasons": reasons}


# -- tournament interface (ICD-F) ---------------------------------------------------------------------
def procedure(alpha=0.10, reps=1999, **options):
    """`family_test` as a tournament procedure: promoted means admitted and adjusted p <= alpha."""
    def run(specs, series, ds, seed):
        res = family_test(specs, series, ds, reps, seed, **options)
        return {"promoted": res["admitted"] & (res["p_adj"] <= alpha), "p_adj": res["p_adj"], "stat": res["t"]}
    return run


def single(alpha=0.10, reps=199, centring="causal", design="direct"):
    """One prespecified hypothesis: recursive sign randomisation for a price-path rule, the batch
    test for every other rule. A trial that is not eligible gets p = 1 and cannot be claimed."""
    def run(specs, series, ds, seed):
        t, p = np.zeros(len(specs)), np.ones(len(specs))
        for k, (n, s) in enumerate(zip(specs, series)):
            tr = I.Trial(n, s)
            if not tr.usable or path_reasons(tr):
                continue
            cls = classify(n, s, sources(n, ds))
            if cls["class"] == "price_path":
                T, usable = recursive_flip([n], ds, reps, seed)
                if usable[0]:
                    out = flip_summary(T)
                    t[k], p[k] = out["t"][0], out["p_two"][0]
                continue
            res = block_test(tr, cls, centring, design)
            if res["eligible"]:
                t[k], p[k] = res["t"], res["p_two"]
        return {"promoted": p <= alpha, "p_adj": p, "stat": t}
    return run


# Pipelines for `python -m lab.tournament --pipeline lab.stat02:<name>`. `pipeline` is the
# recommended design; the others isolate one cause each for the decomposition of the power loss.
VARIANTS = {
    "pipeline": {},
    "pipeline_dual": {"centring": "dual"},
    "pipeline_common": {"common": True},
    "pipeline_screen": {"exclude": ("responsive", "price_path")},
    "pipeline_common_screen": {"common": True, "exclude": ("responsive", "price_path")},
    "pipeline_b1batch": {"rule": ("kappa", 0.0), "energy": False},
    "pipeline_c10": {"rule": I.RULE, "energy": False},
    "pipeline_energy_c10": {"rule": I.RULE},
}
_BUILT = {}


def __getattr__(name):
    if name in VARIANTS:
        if name not in _BUILT:
            from . import tournament as T
            _BUILT[name] = T.family_pipeline(f"stat02_{name}", "stat02-candidate",
                                             procedure(0.10, **VARIANTS[name]), single(0.10))
        return _BUILT[name]
    raise AttributeError(name)
