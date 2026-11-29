"""Trial execution: validate -> reserve -> compute -> judge -> record. Protected core.

The engine reads data only through a Broker and writes results only to the Ledger. A spec that
fails validation is still recorded, because rejected attempts are part of the search history.
"""
import inspect
import time
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy import stats

from . import ENGINE
from . import evaluate as E
from . import features as F
from . import inference as I
from . import policy as P
from .access import AccessError, Dataset
from .canonical import canonical, digest, plain, sha256_hex
from .spec import (compute_id, concept_key, maturity_rows, normalize, overlap_rows, spec_id,
                   used_features, validate)

# Reviewed extension point for methods a data-only spec cannot express. A plugin is
# fn(features: dict[str, ndarray], y: ndarray, maturity: int, params: dict) -> signal ndarray.
# y[t] becomes known `maturity` bars after t; the truncation check below enforces that.
PLUGINS = {}


def register_plugin(name, fn):
    PLUGINS[name] = fn
    return plugin_sha256(fn)


def plugin_sha256(fn):
    return sha256_hex(inspect.getsource(fn).replace("\r\n", "\n").encode("utf-8"))


def target(price, tgt):
    """Label of decision bar t: enter at close t+L, measure over the next h bars."""
    lag, h = tgt["execution_lag"], tgt["horizon"]
    price = np.asarray(price, dtype=float)
    n = price.shape[0]
    y = np.full(price.shape, np.nan)
    if n <= lag + h:
        return y
    with np.errstate(invalid="ignore", divide="ignore"):
        lp = np.log(np.where(price > 0, price, np.nan))
    if tgt["kind"] == "forward_log_return":
        y[:n - lag - h] = lp[lag + h:] - lp[lag:n - h]
    else:   # forward_min_return: worst close-to-close move from entry within the horizon
        y[:n - lag - h] = sliding_window_view(lp[lag + 1:], h, axis=0).min(axis=-1) - lp[lag:n - h]
    return y


def walk_forward(X, y, maturity, min_train, refit_every, ridge=0.0):
    """Expanding-window linear predictions that use only labels already matured at fit time."""
    n = len(y)
    pred = np.full(n, np.nan)
    okx = np.isfinite(X).all(axis=1)
    ok = okx & np.isfinite(y)
    first = int(np.searchsorted(np.cumsum(ok), min_train))
    A = np.column_stack([np.ones(n), X])
    tau = first + maturity
    while tau < n:
        last = tau - maturity + 1          # labels of rows < last are known at bar tau
        a, b = A[:last][ok[:last]], y[:last][ok[:last]]
        if ridge > 0:
            g = a.T @ a + ridge * np.eye(a.shape[1])
            g[0, 0] -= ridge               # the intercept is not penalised
            beta = np.linalg.solve(g, a.T @ b)
        else:
            beta = np.linalg.lstsq(a, b, rcond=None)[0]
        end = min(n, tau + refit_every)
        rows = np.arange(tau, end)[okx[tau:end]]
        pred[rows] = A[rows] @ beta
        tau = end
    return pred


def compute(n, ds, price=None, cache=None):
    """Positions, labels and the evaluation mask for a normalised spec on one dataset."""
    info, feats = ds.meta["columns"], {}
    for f in n["features"]:
        key = (f["source"], canonical(f["transforms"]))
        if cache is not None and key in cache:
            feats[f["name"]] = cache[key]
            continue
        # Point-in-time: a value is usable only availability_lag bars after its timestamp.
        x = F.lag(ds.columns[f["source"]], info[f["source"]]["availability_lag"])
        feats[f["name"]] = F.chain(x, f["transforms"])
        if cache is not None:
            cache[key] = feats[f["name"]]
    price = ds.columns[n["target"]["source"]] if price is None else price
    y = target(price, n["target"])
    mature, sig = maturity_rows(n), n["signal"]
    if sig["kind"] == "feature":
        s = feats[sig["feature"]]
    elif sig["kind"] == "product":
        s = feats[sig["features"][0]] * feats[sig["features"][1]]
    elif sig["kind"] == "linear_wf":
        cols = [feats[k] for k in sig["features"]] + [feats[a] * feats[b]
                                                      for a, b in sig["interactions"]]
        s = walk_forward(np.column_stack(cols), y, mature, sig["min_train"], sig["refit_every"],
                         sig["ridge"])
    else:
        fn = PLUGINS.get(sig["plugin"])
        if fn is None or plugin_sha256(fn) != sig["sha256"]:
            raise AccessError("plugin is not registered or its reviewed hash does not match")
        s = np.asarray(fn({k: feats[k] for k in sig["features"]}, y, mature, sig["params"]),
                       dtype=float)
        if s.shape != y.shape:
            raise ValueError("plugin must return one value per row")
    pos = n["position"]
    if pos["kind"] == "threshold":
        hit = s > pos["value"] if pos["op"] == ">" else s < pos["value"]
        p = np.where(np.isfinite(s), hit.astype(float), np.nan)
    else:
        p = s
    y_eval = y
    if n["baseline"]["kind"] == "controls":
        base = n["baseline"]
        y_eval = y - walk_forward(np.column_stack([feats[k] for k in base["features"]]), y, mature,
                                  base["min_train"], base["refit_every"])
    eligible = np.isfinite(y)
    data = n["data"]
    if data["start"] is not None:
        eligible &= ds.t >= data["start"]
    if data["end"] is not None:
        eligible &= ds.t < data["end"]
    if data["step"] > 1:
        eligible &= np.arange(len(ds.t)) % data["step"] == 0
    if n["condition"]:
        c, cond = feats[n["condition"]["feature"]], n["condition"]
        with np.errstate(invalid="ignore"):
            eligible &= (c > cond["value"]) if cond["op"] == ">" else (c < cond["value"])
    valid = eligible & np.isfinite(p) & np.isfinite(y_eval)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.concatenate([[0.0], np.diff(np.log(np.where(price > 0, price, np.nan)))])
    additive = n["target"]["kind"] == "forward_log_return" \
        and n["baseline"]["kind"] == "exposure_matched"
    return {"p": p, "y": y_eval, "valid": valid, "eligible": eligible, "signal": s, "r": r,
            "additive": additive}


def decision_series(series):
    """Per-decision products of centred position and centred label; their mean is the timing
    covariance. Labels of neighbouring decisions overlap, so this series is autocorrelated."""
    p, y = series["p"][series["valid"]], series["y"][series["valid"]]
    return (p - p.mean()) * (y - y.mean())


def tranche_weights(n, series):
    """w[s]: summed centred positions of the tranches held over bar s.

    A decision at bar t is held over bars t+L+1 .. t+L+h, so bar s carries the decisions made
    at s-L-h .. s-L-1, all of them known before bar s opens. Each position is centred by the
    mean of the positions decided up to its own bar, never by a mean that includes later bars
    (STAT-01: the full-sample mean made the statistic biased for rules driven by past returns).
    """
    tr = I.Trial(n, series)
    w = np.zeros(len(series["valid"]))
    if tr.rows:
        w[tr.lo:tr.hi] = tr.weights()
    return w


def differential(n, series):
    """The series inference is run on: (values, purge gap, first row).

    For forward log returns the overlapping decisions are rewritten as one term per bar,
    e[s] = w[s] * (r[s] - mean of the returns after s), with w[s] known before bar s. When
    returns are unpredictable each term has mean zero given the past, whatever the horizon,
    the persistence of the feature and the way positions depend on earlier prices (the
    aggregation of Hodrick, 1992, and Britten-Jones, Neuberger and Nolte, 2011, with causal
    centring). The terms are then summed in blocks, so that the batch rule of
    lab.evaluate.batches yields batches as long as the memory of the weights requires
    (lab.inference.batch_need); with fast weights the block is one bar. A bar without a return
    drops the decisions that hold it and nothing else.
    Other targets keep the per-decision series and are purged by the label overlap; that path
    is not admitted for promotion (docs/lab/INFERENCE_VALIDITY.md).
    """
    if not series["additive"]:
        return decision_series(series), overlap_rows(n), None
    tr = I.Trial(n, series)
    if not tr.rows:
        raise ValueError("no valid decision rows")
    return I.corrected_series(tr)[0], 0, tr.lo


def causality_violation(n, ds, fractions=(0.6, 0.85)):
    """Truncation test: signals before a cut must not change when later rows are removed.

    Catches lookahead in any signal code, including labels used before they matured. The raw
    signal is compared, not the thresholded position, so small leaks cannot hide behind a sign.
    """
    full = compute(n, ds)["signal"]
    for frac in fractions:
        cut = int(len(ds.t) * frac)
        part = Dataset(ds.id, ds.t[:cut], {k: v[:cut] for k, v in ds.columns.items()}, ds.meta)
        same = np.isclose(full[:cut], compute(n, part)["signal"], rtol=1e-9, atol=1e-12,
                          equal_nan=True)
        if not same.all():
            return (f"lookahead: {int((~same).sum())} signal values before bar {cut} change when "
                    "later data are removed")
    return None


def trial_statistics(n, ds, series, policy):
    """Single-trial numbers. They are unadjusted for selection: grade E1 at best."""
    tr = I.Trial(n, series)        # drops decisions that hold a bar without a return
    valid, rows = tr.valid, tr.rows
    coverage = rows / max(1, int(series["eligible"].sum()))
    used = used_features(n)
    pit = {ds.meta["columns"][f["source"]]["pit"] for f in n["features"] if f["name"] in used}
    flags = ["pit_unverified"] if pit - {"verified", "synthetic"} else []
    out = {"rows": rows, "coverage": coverage, "flags": flags}
    if tr.gap_rows:
        out["price_gap_rows"] = tr.gap_rows
        flags.append("price_gaps")
    p = series["p"][valid]
    if rows < n["evaluation"]["min_obs"] or 1.0 - coverage > n["missing"]["max_fraction"] \
            or float(p.std()) == 0.0:
        return {**out, "verdict": "insufficient_data"}
    y = series["y"][valid]
    sample_cov = float(((p - p.mean()) * (y - y.mean())).mean())
    d, gap, _ = differential(n, dict(series, valid=valid))
    if len(d) < 4:
        return {**out, "verdict": "insufficient_data"}
    bm = E.batch_means(d, E.batches(len(d), gap), gap)
    if series["additive"]:
        # The estimate the test is about: causal weights times forward-demeaned returns, per
        # decision. It has mean zero when returns are unpredictable; the sample covariance,
        # kept below for description, does not for rules driven by past returns.
        res = I.causal_block(tr)
        cov, reasons = res["sum"] / rows, I.REGISTRY["causal_block"].admissible(tr, res)
        out.update(weight_memory=res["tau"], block_bars=res["block"], batch_bars=res["batch_bars"])
    else:
        cov, reasons = sample_cov, I.REGISTRY["per_decision"].admissible(tr, None)
    se = abs(cov / bm["t"]) if bm["t"] else float("inf")
    crit = float(stats.t.ppf(0.975, bm["q"] - 1))
    lo, hi = cov - crit * se, cov + crit * se
    out.update(timing_cov=cov, timing_cov_sample=sample_cov, exposure=float(p.mean()),
               correlation=sample_cov / float(p.std() * y.std()) if float(y.std()) > 0 else 0.0,
               inference="per_bar_tranche_series" if series["additive"] else "per_decision_purged",
               inference_method="causal_block" if series["additive"] else "per_decision",
               admitted=not reasons, admission=reasons,
               nonoverlapping_windows=rows * n["data"]["step"] // n["target"]["horizon"],
               t=bm["t"], p_two=bm["p_two"], se=se, batches=bm["q"], purge_gap=gap,
               ci95=[lo, hi], mde80=float((crit + stats.t.ppf(0.8, bm["q"] - 1)) * se))
    if reasons:
        flags.append("not_admitted")
    if np.isin(p, (0.0, 1.0)).all():
        on = p == 1.0
        out.update(mean_on=float(y[on].mean()), mean_off=float(y[~on].mean()),
                   on_episodes=int((np.diff(np.concatenate([[0.0], p])) == 1.0).sum()))
        if out["on_episodes"] < policy["exploration"]["min_on_episodes"]:
            flags.append("few_episodes")
        fee = 2.0 * n["costs"]["fee_bps_per_side"] / 1e4
        out["excess_vs_always_long"] = float(((p - 1.0) * (y - fee)).mean())
    if out["nonoverlapping_windows"] < 20:
        flags.append("few_windows")
    if abs(out["correlation"]) >= policy["exploration"]["suspect_abs_correlation"]:
        flags.append("suspect_leak")           # too good to be true: check availability first
    sign = n["hypothesis"]["expected_sign"]
    out["sign_matches_hypothesis"] = None if sign == "any" else bool((cov > 0) == (sign == "+"))
    mue = n["evaluation"]["minimum_useful_effect"]
    if reasons:
        out["verdict"] = "inconclusive"        # computed and recorded, but the test is not admitted
    elif bm["p_two"] <= 0.05:
        out["verdict"] = "unadjusted_signal"
    elif mue is not None and max(abs(lo), abs(hi)) < mue:
        out["verdict"] = "bounded_null"        # a useful effect is excluded, not merely unseen
    else:
        out["verdict"] = "inconclusive"
    return out


def family_matrix(specs, series):
    """Inference series of a whole family on one contiguous calendar, and the purge gap.

    Rows where a configuration holds nothing contribute zero. The members share the longest
    block any admitted member needs, so one set of batches serves the family. A member whose
    statistic is not admitted (per-decision path, fitted signal, or weights too slow for
    lab.inference.Q_FAMILY batches) gets a column of zeros: it stays in the record, the sign-flip
    test gives it p = 1, and it cannot be promoted.
    """
    return I.family_blocks(specs, series)[0], 0


class Engine:
    def __init__(self, ledger, broker, policy=None):
        self.ledger, self.broker = ledger, broker
        self.policy = policy or P.load()
        self._cache = {}

    def _features(self, ds):
        return self._cache.setdefault(ds.content_sha256, {})

    # -- level 0: measurement, no outcomes ------------------------------------------------------
    def measure(self, dataset_id):
        ds, manifest = self.broker.dataset(dataset_id)
        cols = {k: {"missing_fraction": float(np.isnan(v).mean()),
                    **ds.meta["columns"][k]} for k, v in sorted(ds.columns.items())}
        return self.ledger.append("measurement", {
            "dataset": dataset_id, "content_sha256": manifest["content_sha256"],
            "view": manifest["view"], "rows": manifest["n_rows"], "t_min": manifest["t_min"],
            "t_max": manifest["t_max"], "columns": cols})

    # -- families -------------------------------------------------------------------------------
    def open_family(self, family, title, question, generator, search_mode, specs=None):
        """Declare a unit of multiplicity before any of its outcomes exist.

        search_mode "fixed": the complete set of computations is listed now, so selection inside
        the family can be quantified. "adaptive": later trials may depend on earlier results;
        enumerated adjustment is then only a lower bound on the selection effect.
        """
        if search_mode not in ("fixed", "adaptive"):
            raise ValueError("search_mode must be fixed or adaptive")
        universe = sorted({compute_id(normalize(s)) for s in specs}) if search_mode == "fixed" else None
        body = {"family": family, "title": title, "question": question, "generator": generator,
                "search_mode": search_mode, "universe": universe,
                "policy": P.policy_id(self.policy)}
        known = self.ledger.families.get(family)
        if known:
            if known["body"] != plain(body):
                raise ValueError(f"family {family} is already open with a different declaration")
            return known["body"]
        return self.ledger.append("family_opened", body)["body"]

    # -- trials ---------------------------------------------------------------------------------
    def run(self, spec):
        """Execute one spec. Returns {"status": completed|duplicate|invalid|failed, ...}."""
        n, errors = validate(spec)
        family = n.get("family") if isinstance(n.get("family"), str) else None
        fam = self.ledger.families.get(family)
        ds = manifest = None
        if not errors:
            errors = P.check(n, self.policy, self.broker.role)
            if fam is None:
                errors.append("family: not opened")
        if not errors:
            try:
                ds, manifest = self.broker.dataset(n["data"]["dataset"])
            except AccessError as e:
                errors.append(f"access: {e}")
        if not errors:
            missing = sorted(({f["source"] for f in n["features"]} | {n["target"]["source"]})
                             - set(ds.columns))
            if missing:
                errors.append(f"data: unknown columns {missing}")
            cid = compute_id(n)
            if fam["body"]["search_mode"] == "fixed" and cid not in fam["body"]["universe"]:
                errors.append("family: computation is not in the universe declared at opening")
            if len(fam["trials"]) >= self.policy["admin_limits"]["trials_per_family"]:
                errors.append("admin: family trial limit reached")
        if errors:
            try:
                raw = digest(spec)
            except (TypeError, ValueError):
                raw = None
            self.ledger.append("trial_invalid", {"family": family if fam else None,
                                                 "spec_sha256": raw, "errors": errors[:20]})
            return {"status": "invalid", "errors": errors}

        key = digest([cid, manifest["content_sha256"], P.compute_fingerprint()])
        prior = self.ledger.trial(key)
        if prior and prior["state"] != "reserved":
            # Same computation on the same data and code: never executed or counted twice.
            self.ledger.append("trial_duplicate", {
                "trial_key": key, "family": family, "spec_id": spec_id(n),
                "provenance": n["provenance"], "first_family": prior["family"]})
            return {"status": "duplicate", "trial_key": key, "result": prior["result"]}
        if prior:
            self.ledger.append("trial_resumed", {"trial_key": key})
        else:
            zones = manifest["zones"]
            self.ledger.append("trial_reserved", {
                "trial_key": key, "family": family, "compute_id": cid, "spec_id": spec_id(n),
                "concept": concept_key(n), "spec": n, "engine": ENGINE,
                "compute_fingerprint": P.compute_fingerprint(), "policy": P.policy_id(self.policy),
                "snapshot": {"dataset": ds.id, "content_sha256": manifest["content_sha256"],
                             "view": manifest["view"], "zones": zones and zones["id"]}})
        wall, cpu = time.perf_counter(), time.process_time()
        try:
            fitted = n["signal"]["kind"] in ("linear_wf", "plugin") \
                or n["baseline"]["kind"] == "controls"
            leak = causality_violation(n, ds) if fitted else None
            if leak:
                self.ledger.append("trial_invalid", {"trial_key": key, "family": family,
                                                     "errors": [leak]})
                return {"status": "invalid", "trial_key": key, "errors": [leak]}
            series = compute(n, ds, cache=self._features(ds))
            result = plain(trial_statistics(n, ds, series, self.policy))
        except Exception as e:           # recorded; an interrupt leaves the reservation open
            self.ledger.append("trial_failed", {"trial_key": key, "family": family,
                                                "error": type(e).__name__, "message": str(e)[:300]})
            return {"status": "failed", "trial_key": key, "error": type(e).__name__}
        rows = np.flatnonzero(series["valid"])
        body = {"trial_key": key, "family": family, "result": result,
                "result_sha256": digest(result),
                "data_scope": {"dataset": ds.id, "content_sha256": manifest["content_sha256"],
                               "first_decision_t": int(ds.t[rows[0]]) if len(rows) else None,
                               "last_decision_t": int(ds.t[rows[-1]]) if len(rows) else None,
                               "label_maturity_rows": maturity_rows(n)},
                "evidence": {"level": n["evidence_level"],
                             "grade": "E1" if n["evidence_level"] == "exploratory" else "D1",
                             "independent_of_discovery": False},
                "resources": {"wall_s": time.perf_counter() - wall,
                              "cpu_s": time.process_time() - cpu}}
        self.ledger.append("trial_completed", body)
        return {"status": "completed", "trial_key": key, "result": body}

    def run_all(self, specs):
        """Run a batch, skipping work this family already finished. Safe to call after a crash:
        finished trials are not re-executed or re-logged, an interrupted one is resumed."""
        counts = {}
        for spec in specs:
            n, errors = validate(spec)
            status = None
            if not errors and n["family"] in self.ledger.families:
                try:
                    manifest = self.broker.dataset(n["data"]["dataset"])[1]
                    key = digest([compute_id(n), manifest["content_sha256"], P.compute_fingerprint()])
                    prior = self.ledger.trial(key)
                    if prior and prior["state"] != "reserved" \
                            and key in self.ledger.families[n["family"]]["trials"]:
                        status = "already_done"
                except AccessError:
                    pass
            status = status or self.run(spec)["status"]
            counts[status] = counts.get(status, 0) + 1
        return counts

    def replay(self, trial_key):
        """Recompute a completed trial from its recorded spec and compare result hashes."""
        trial = self.ledger.trial(trial_key)
        n = trial["spec"]
        ds, _ = self.broker.dataset(n["data"]["dataset"])
        result = plain(trial_statistics(n, ds, compute(n, ds), self.policy))
        match = digest(result) == trial["result"]["result_sha256"]
        self.ledger.append("replay", {"trial_key": trial_key, "match": match,
                                      "result_sha256": digest(result)})
        return match

    # -- selection inside a family --------------------------------------------------------------
    def evaluate_family(self, family, seed=0):
        """Selection-adjusted screening statistics over every completed trial of a family."""
        fam, cfg = self.ledger.families[family], self.policy["exploration"]
        # Sorted, so the evaluation does not depend on the order in which trials were run.
        keys = sorted(k for k in fam["trials"] if self.ledger.trials[k]["state"] == "completed"
                      and self.ledger.trials[k]["result"]["result"]["verdict"] != "insufficient_data")
        specs = [self.ledger.trials[k]["spec"] for k in keys]
        if not keys or len({n["data"]["dataset"] for n in specs}) != 1:
            raise ValueError("a family needs completed trials on exactly one dataset")
        ds, manifest = self.broker.dataset(specs[0]["data"]["dataset"])
        series = [compute(n, ds, cache=self._features(ds)) for n in specs]
        D, gap = family_matrix(specs, series)
        sides = [{"+": 1, "-": -1, "any": 0}[n["hypothesis"]["expected_sign"]] for n in specs]
        q = E.batches(len(D), gap)
        sf = E.sign_flip_max_t(E.batch_matrix(D, q, gap), cfg["sign_flips"], seed, sides)
        done = {self.ledger.trials[k]["compute_id"] for k in fam["trials"]
                if self.ledger.trials[k]["state"] == "completed"}
        universe = fam["body"]["universe"]
        body = {"family": family, "search_mode": fam["body"]["search_mode"],
                "counts": self.ledger.family_counts(family), "evaluated": len(keys),
                "universe_complete": universe is not None and set(universe) <= done,
                "content_sha256": manifest["content_sha256"], "rows": len(D), "seed": seed,
                "sign_flip": {"batches": q, "purge_gap": gap, "patterns": sf["patterns"],
                              "p_global": sf["p_global"],
                              "null_max_quantiles": sf["null_max_quantiles"]},
                "trials": [{"trial_key": k, "concept": concept_key(specs[i]),
                            "t_batch": float(sf["t"][i]), "p_sign_flip": float(sf["p_adj"][i])}
                           for i, k in enumerate(keys)]}
        return self.ledger.append("family_evaluated", body)["body"]

    def decide(self, family):
        """Apply the promotion rule and record why each candidate was promoted or held."""
        fam, cfg = self.ledger.families[family], self.policy["exploration"]
        ev = fam["evaluation"]
        if ev is None:
            raise ValueError("evaluate the family first")
        quantified = ev["search_mode"] == "fixed" and ev["universe_complete"]
        promoted, held, seen = [], [], set()
        for row in sorted(ev["trials"], key=lambda r: (r["p_sign_flip"], -abs(r["t_batch"]))):
            if row["p_sign_flip"] > cfg["promotion_alpha"]:
                continue
            flags = self.ledger.trials[row["trial_key"]]["result"]["result"]["flags"]
            reason = None
            if not quantified:
                reason = "selection not quantified: family is adaptive or its universe is incomplete"
            elif {"suspect_leak", "few_episodes", "pit_unverified"} & set(flags):
                reason = "flags: " + ", ".join(sorted(flags))
            elif cfg["one_candidate_per_concept"] and row["concept"] in seen:
                reason = "redundant: a stronger configuration of the same concept was promoted"
            if reason:
                held.append({"trial_key": row["trial_key"], "reason": reason})
            else:
                seen.add(row["concept"])
                promoted.append(row["trial_key"])
        body = {"family": family, "rule": {"method": cfg["promotion_method"],
                                           "alpha": cfg["promotion_alpha"]},
                "promoted": promoted, "held": held, "grade": "E2" if promoted else None,
                "not_promoted": ev["evaluated"] - len(promoted) - len(held),
                "decided_by": "policy:auto", "policy": P.policy_id(self.policy)}
        return self.ledger.append("decision", body)["body"]

    def freeze(self, trial_key, plan=None):
        """Freeze a promoted candidate. Publish the returned record hash as an external anchor."""
        trial = self.ledger.trial(trial_key)
        fam = self.ledger.families[trial["family"]]
        if not fam["decision"] or trial_key not in fam["decision"]["promoted"]:
            raise ValueError("only candidates promoted by a recorded decision can be frozen")
        row = next(r for r in fam["evaluation"]["trials"] if r["trial_key"] == trial_key)
        start = next(r for r in self.ledger.records("trial_reserved")
                     if r["body"]["trial_key"] == trial_key)["body"]
        body = {"candidate": trial["compute_id"], "trial_key": trial_key, "family": trial["family"],
                "spec": trial["spec"], "concept": row["concept"], "grade": "E2",
                "origin": trial["spec"]["provenance"]["origin"],
                "search_mode": fam["body"]["search_mode"],
                "discovery": {"timing_cov": trial["result"]["result"]["timing_cov"],
                              "p_sign_flip": row["p_sign_flip"], "t_batch": row["t_batch"],
                              "family_counts": fam["evaluation"]["counts"],
                              "snapshot": start["snapshot"],
                              "data_scope": trial["result"]["data_scope"]},
                "ledger_head_before": self.ledger.head(), "plan": plan or {}}
        return self.ledger.append("candidate_frozen", body)

    # -- protected evidence ---------------------------------------------------------------------
    def reserve_check(self, candidate, vault):
        """One budgeted look at the restricted reserve for a frozen candidate.

        Runs only in the evaluator role. The numbers go to `vault`, outside any exploration
        environment; the ledger and the caller receive one of three words.
        """
        if self.broker.role != "evaluate":
            raise AccessError("reserve checks run in the evaluator role only")
        cand = self.ledger.candidates[candidate]["body"]
        n, lim = cand["spec"], self.policy["reserve"]
        ds, manifest = self.broker.dataset(n["data"]["dataset"])
        zones = manifest["zones"]
        if manifest["view"] != "evaluate" or zones is None:
            raise AccessError("reserve checks need an evaluate-view snapshot with a zone manifest")
        public = {"candidate": candidate, "concept": cand["concept"], "zones": zones["id"],
                  "generation": zones["generation"], "content_sha256": manifest["content_sha256"],
                  "grade": P.reserve_grade(cand["origin"], cand["search_mode"])}
        if self.ledger.reserve_queries(zones["generation"], cand["concept"]) >= lim["queries_per_concept"] \
                or self.ledger.reserve_queries(zones["generation"]) >= lim["queries_per_generation"]:
            return self.ledger.append("access", {**public, "outcome": "denied",
                                                 "reason": "reserve query budget exhausted"})["body"]
        series = compute(n, ds)
        first = int(np.searchsorted(ds.t, zones["explore_end"])) + maturity_rows(n)
        series["valid"] = series["valid"] & (np.arange(len(ds.t)) >= first)
        rows = int(series["valid"].sum())
        windows = rows * n["data"]["step"] // n["target"]["horizon"]
        detail = {"candidate": candidate, "rows": rows, "nonoverlapping_windows": windows}
        check = I.run("causal_block", n, series)
        detail.update(admitted=check["admitted"], admission=check["reasons"])
        if windows < lim["min_nonoverlapping_windows"] or float(series["p"][series["valid"]].std()) == 0.0 \
                or not check["admitted"]:
            outcome = "inconclusive"           # includes a statistic that is not admitted on these rows
        else:
            d, gap, _ = differential(n, series)
            bm = E.batch_means(d, E.batches(len(d), gap), gap)
            direction = 1.0 if cand["discovery"]["timing_cov"] > 0 else -1.0
            p_one = float(stats.t.sf(direction * bm["t"], bm["q"] - 1))
            outcome = "replicated" if p_one <= lim["one_sided_alpha"] else \
                "contradicted" if p_one >= 1.0 - lim["one_sided_alpha"] else "inconclusive"
            detail.update(batch_means=bm, p_one_sided=p_one,
                          discovery_timing_cov=cand["discovery"]["timing_cov"])
        detail = plain(detail)
        vault = Path(vault)
        vault.mkdir(parents=True, exist_ok=True)
        (vault / f"reserve-{candidate[:16]}-{len(self.ledger.access)}.json").write_bytes(
            canonical(detail))
        return self.ledger.append("access", {**public, "outcome": outcome,
                                             "detail_sha256": digest(detail)})["body"]
