"""Markdown tables for a saved tournament report. Presentation only: no number is computed here
that is not in the report, apart from worst cases and averages over cells that are labelled so.

    python -m lab.tournament --tables docs/lab/results/bench01/dev_baseline.json
"""


def _pct(r, digits=1):
    if not r or r.get("rate") is None:
        return "–"
    return f"{100 * r['rate']:.{digits}f}% [{100 * r['ci95'][0]:.{digits}f}, {100 * r['ci95'][1]:.{digits}f}]"


def _kn(r):
    return f"{r['k']} / {r['n']}"


def _table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(out + ["| " + " | ".join(str(x) for x in row) + " |" for row in rows])


def _group(report, *groups):
    return [(cid, e) for cid, e in report["cells"].items() if e["cell"]["group"] in groups]


def _checks(report):
    kinds = {}
    for c in report["checks"]:
        kinds.setdefault(c["kind"], []).append(c)
    rows = [(k, len(v), sum(c["pass"] for c in v), ", ".join(c["id"] for c in v if not c["pass"]) or "–")
            for k, v in sorted(kinds.items())]
    return _table(("Check", "Number", "Passed", "Failed"), rows)


def _equiv(report):
    rows = []
    for cid, e in _group(report, "equiv"):
        lv = e["scores"]["levels"]
        ok = all(c["pass"] for c in report["checks"] if c["id"].startswith(cid + ":"))
        rows.append((cid.split("/", 1)[1], e["scores"]["sims"], _kn(lv["0.05"]["any_false"]),
                     _kn(lv["0.05"]["any_true"]), _kn(lv["0.1"]["any_false"]),
                     _kn(lv["0.1"]["any_true"]), "equal" if ok else "DIFFERENT"))
    return _table(("v1 cell", "Worlds", "Any false at 0.05", "Any true at 0.05", "Any false at 0.10",
                   "Any true at 0.10", "Committed counts"), rows)


def _single(report, cells, only=None):
    rows = []
    for cid, e in cells:
        for title, r in e["scores"]["rules"].items():
            if only and not only(title):
                continue
            rows.append((cid, title, r["usable"], _pct(r["favourable"]), _pct(r["unfavourable"]),
                         _pct(r["two_sided_0.05"])))
    return _table(("Cell", "Rule", "Usable worlds", "Rejected as favourable (nominal 5%)",
                   "Rejected as unfavourable (nominal 5%)", "Two-sided at 5%"), rows)


def _family(report, cells):
    rows = []
    for cid, e in cells:
        lv = e["scores"]["levels"]
        rows.append((cid, e["scores"]["sims"], f"{e['scores']['tested_mean']:.0f}",
                     _pct(lv["0.05"]["any_false"]), _pct(lv["0.1"]["any_false"]),
                     _pct(lv["0.1"]["any_true"]), e["cell"]["expect"] or "–"))
    return _table(("Cell", "Worlds", "Hypotheses", "Any false at 0.05", "Any false at 0.10",
                   "Any true at 0.10", "Expected of B1"), rows)


def _effects(report):
    rows = []
    for cid, e in _group(report, "effect", "positive_control", "open"):
        s = e["scores"]
        own, cal = s["levels"]["own"], s.get("calibration", {}).get("true")
        ratio = cal and cal["claimed_over_true"]
        rows.append((cid, s["sims"], s.get("true_hypotheses", "–"),
                     f"{s['best_capture']:.2f}" if "best_capture" in s else "–",
                     _pct(own["any_true"]), _pct(own["any_false"]),
                     _pct(s.get("top_claim", {}).get("true")),
                     f"{ratio['ratio']:.2f} [{ratio['ci95'][0]:.2f}, {ratio['ci95'][1]:.2f}]"
                     if ratio else "–", _pct(cal["ci95_covers_truth"]) if cal else "–"))
    return _table(("Cell (effect @ ideal Sharpe)", "Worlds", "True hypotheses in family",
                   "Best capture", "Found a true rule", "Claimed a false rule",
                   "Strongest claim is true", "Claimed / true effect of true claims",
                   "Reported 95% interval covers truth"), rows)


def _instrument(report):
    inst = report.get("instrument") or {}
    facts = [(r["id"], f"[{r['low']:g}, {r['high']:g}]" if "low" in r else "–",
              f"{r['estimate']:.4g}", f"[{r['ci95'][0]:.4g}, {r['ci95'][1]:.4g}]", r["paths"],
              r["state"]) for r in inst.get("stylized_facts", ())]
    planted = [(r["effect"], f"{r['sharpe']:g}", f"{r['beta']:.4f}", f"{r['realised_sharpe']:.3f}",
                f"[{r['ci95'][0]:.3f}, {r['ci95'][1]:.3f}]", r["bars"], r["state"])
               for r in inst.get("planted_effects", ())]
    return (_table(("Target", "Band (assumed)", "Estimate", "95% interval", "Paths", "State"), facts),
            _table(("Effect", "Specified ideal Sharpe", "Daily signal-to-noise", "Realised by the oracle",
                    "95% interval", "Bars", "State"), planted))


def _summary(report):
    rows = []
    for name, groups in (("Trap cells", ("trap",)), ("Controls", ("control", "boundary")),
                         ("v1 null worlds", ("equiv",)), ("Market nulls, unpredictable returns",
                                                           ("market_null",)),
                         ("Market nulls, drift regimes", ("market_regime",)), ("Decoys", ("decoy",))):
        worst = None
        for cid, e in _group(report, *groups):
            if e["cell"]["mode"] == "single" or e["cell"]["sharpe"] \
                    or e["cell"]["world"].get("params", {}).get("beta"):
                continue
            r = e["scores"]["levels"]["0.05"]["any_false"]
            if worst is None or r["rate"] > worst[1]["rate"]:
                worst = (cid, r)
        if worst:
            rows.append((name, worst[0], _pct(worst[1])))
    fam = _table(("Family cells", "Worst cell", "Any false at nominal 0.05"), rows)
    by = {}
    for cid, e in _group(report, "effect"):
        by.setdefault(e["cell"]["sharpe"], []).append(e["scores"]["levels"]["own"]["any_true"]["rate"])
    tdr = _table(("Ideal Sharpe", "Mean over effect types", "Lowest", "Highest"),
                 [(f"{k:g}", f"{100 * sum(v) / len(v):.1f}%", f"{100 * min(v):.1f}%",
                   f"{100 * max(v):.1f}%") for k, v in sorted(by.items())])
    return fam, tdr


def tables(report):
    cost = report["cost"]
    facts, planted = _instrument(report)
    fam, tdr = _summary(report)
    price = lambda t: True
    parts = [
        f"Suite `{report['suite']}`, pipeline `{report['pipeline']['name']}` "
        f"({report['pipeline']['version']}), code `{report['code_sha256'][:16]}…`, engine "
        f"fingerprint `{report['compute_fingerprint'][:16]}…`, scores `{report['scores_sha256'][:16]}…`.",
        f"Cost: {cost['worlds']} worlds, {cost['hypotheses']} hypotheses, {cost['cpu_s']:.0f} "
        f"CPU-seconds in workers, {cost['elapsed_s']:.0f} s elapsed on {cost['workers']} workers "
        f"(Python {cost['python']}, numpy {cost['numpy']}, {cost['machine']}).",
        "**Checks**", _checks(report),
        "**Summary: worst false-candidate rate by group**", fam,
        "**Summary: true-discovery rate at the pipeline's threshold by effect size**", tdr,
        "**T1. Cells of the committed v1 benchmark**", _equiv(report),
        "**T2. Price-derived rules on worlds with unpredictable returns (probe A)**",
        _single(report, _group(report, "probe") + [x for x in _group(report, "trap")
                                                   if x[1]["cell"]["mode"] == "single"], price),
        "**T3. Slow regimes and level rules (probe B)**",
        _family(report, [x for x in _group(report, "trap", "control", "boundary")
                         if x[1]["cell"]["mode"] == "family"]),
        "**T4. Market-like null worlds, family cells**",
        _family(report, [x for x in _group(report, "market_null", "market_regime", "decoy", "open")
                         if x[1]["cell"]["mode"] == "family" and not x[1]["cell"]["sharpe"]]),
        "**T5. Market-like null world, one prespecified test per feature class**",
        _single(report, [x for x in _group(report, "market_null") if x[1]["cell"]["mode"] == "single"]),
        "**T6. Planted effects**", _effects(report),
        "**T7. Stylized facts of the generator**", facts,
        "**T8. Realised strength of planted effects (oracle rule)**", planted]
    return "\n\n".join(parts)
