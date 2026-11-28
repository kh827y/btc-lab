"""Markdown tables for a benchmark report: `python -m lab tables docs/lab/benchmark_dev.json`.

Presentation only. The numbers come from lab.benchmark; nothing here decides anything.
Rates are percentages with 95% Wilson intervals for the Monte Carlo error.
"""
from . import evaluate as E

SHOWN = ("naive_hac", "holm_hac", "bootstrap_max_t", "shift_null", "sign_flip_per_decision",
         "wild_per_bar", "holm_batch", "sign_flip", "sign_flip_at_0.10")


def _pct(k, n):
    if not n:
        return "–"
    lo, hi = E.wilson(k, n)
    return f"{100 * k / n:.1f} [{100 * lo:.1f}, {100 * hi:.1f}]"


def _cell(rate):
    return _pct(rate["k"], rate["n"])


def _table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def tables(report):
    cells = report["cells"]
    nulls = [c for c in cells if c.endswith("@0")]
    effects = [c for c in cells if c not in nulls]
    out = []
    if nulls:
        rows = []
        # Pooled over the worlds in which returns are unpredictable, the null the method assumes.
        core = [c for c in nulls if not c.startswith("null_drift")]
        for name in ("naive_iid",) + SHOWN:
            rates = {c: cells[c]["procedures"][name]["any_false"] for c in nulls}
            rows.append([name] + [_cell(rates[c]) for c in nulls]
                        + [_pct(sum(rates[c]["k"] for c in core), sum(rates[c]["n"] for c in core))])
        out += ["**Table 1. Null worlds: share of searches that promote at least one configuration "
                f"(nominal {100 * report['alpha']:g}%; last row {report['alpha'] * 200:g}%).** "
                + ", ".join(f"{c.split('@')[0]} n={cells[c]['sims']}" for c in nulls), "",
                _table(["procedure"] + [c.split("@")[0] for c in nulls]
                       + ["pooled" if core == nulls else "pooled without null_drift"], rows), ""]
        rows = [[c.split("@")[0]] + [_cell(cells[c]["single_test_size"][k])
                                     for k in ("iid", "hac_normal", "batch_means_t")] for c in nulls]
        out += ["**Table 2. One prespecified test (persistent feature, 28-bar labels): rejection "
                "rate of a true null at nominal 5%.**", "",
                _table(["world", "i.i.d. t-test on decisions", "Newey–West, normal",
                        "batch-means t on per-bar series"], rows), ""]
    if effects:
        rows = []
        for c in effects:
            p = cells[c]["procedures"]
            rows.append([c, cells[c]["sims"]] + [
                f"{_cell(p[name]['any_true'])} / {100 * p[name]['any_false']['rate']:.1f}"
                for name in ("holm_hac", "bootstrap_max_t", "wild_per_bar", "sign_flip_per_decision",
                             "sign_flip", "sign_flip_at_0.10")])
        out += ["**Table 3. Planted worlds: share of searches that promote at least one true "
                "configuration / at least one false one.** `world@beta`, beta = daily "
                "signal-to-noise ratio.", "",
                _table(["world", "n", "holm_hac", "bootstrap_max_t", "wild_per_bar",
                        "sign_flip_per_decision", "sign_flip", "sign_flip_at_0.10"], rows), ""]
    rows = []
    for c in nulls + effects:
        for group in ("promoted_false", "promoted_true"):
            g = cells[c]["reserve"].get(group)
            if g:
                rows.append([c, group.split("_")[1], g["n"], _cell(g["replicated"]),
                             _cell(g["contradicted"]),
                             f"{1e4 * g['median_explore_estimate']:.1f}",
                             f"{1e4 * g['median_reserve_estimate']:.1f}"])
    out += ["**Table 4. Reserve check of the in-sample winner when it was promoted at adjusted "
            f"p ≤ 0.10 ({report['rows_reserve']} reserve bars, one-sided 5%).** Estimates are "
            "median timing covariances in basis points per decision, signed by the "
            "exploration estimate.", "",
            _table(["world", "winner is", "n", "replicated", "contradicted", "explore estimate",
                    "reserve estimate"], rows), ""]
    return "\n".join(out)


def centring_table(report):
    rows = [[alpha.split("_")[1]] + [_cell(by[k]) for k in ("sample_mean", "true_drift")]
            for alpha, by in sorted(report["false_rejection"].items())]
    return "\n".join([
        f"**Table 6. Family sign-flip test on {report['sims']} further `{report['world']}` worlds "
        f"(seeds {report['first_seed']}–{report['last_seed']}): rejection of a true global null, "
        "by how returns are centred.**", "",
        _table(["nominal", "sample mean (the engine)", "true drift (simulation only)"], rows), ""])


def adaptive_table(report):
    rows = []
    for alpha, by in sorted(report["false_rejection"].items()):
        rows.append([alpha.split("_")[1]] + [_cell(by[k]) for k in (
            "enumerated_visited_only", "procedure_level", "full_space")])
    return "\n".join([
        f"**Table 5. Two-stage adaptive search on `{report['world']}` ({report['sims']} searches, "
        f"{report['visited']} of {report['space']} configurations visited): rejection of a true "
        "global null.**", "",
        _table(["nominal", "adjust over visited only", "re-run the procedure under the null",
                "adjust over the full space"], rows), ""])
