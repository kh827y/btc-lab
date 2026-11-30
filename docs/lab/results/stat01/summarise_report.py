"""Tables of docs/lab/INFERENCE_VALIDITY.md section 5 from a `report` (or `check`) suite of lab.sizemap.

    python docs/lab/results/stat01/summarise_report.py docs/lab/results/stat01/report.json

Prints markdown. Reads the saved file only; nothing is simulated. Criterion (b) is
lab.sizemap.meets / cell_status; a family rate passes when the 95% Wilson upper bound of the
any-false rate is at most 7.5% at a nominal 5% and at most 15% at 10%.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from lab import evaluate as E          # noqa: E402
from lab import sizemap as S           # noqa: E402

GROUPS = (("unpredictable", ("indep", "garch", "null_iid", "null_garch")), ("autocorrelated", ("ar",)),
          ("drift 100–400", ("drift100", "drift400")), ("drift 700–1 400", ("drift700", "drift1400")))
STATUSES = ("admitted", "failed", "incomplete", "not_admitted")


def pct(k, n):
    return f"{100 * k / n:.1f}" if n else "—"


def upper(k, n):
    return E.wilson(int(k), int(n))[1]


def classes(cells):
    out = []
    for c in cells.values():
        if c["class"] not in out:
            out.append(c["class"])
    return out


def status_of(c, method, min_sims):
    """lab.sizemap.cell_status; a per-decision cell is not admitted under the adopted method."""
    if "per_decision" not in c["methods"]:
        return S.cell_status(c, method, min_sims)
    st = S.cell_status(c, "per_decision", min_sims)
    return "not_admitted" if method == "causal_block" and st in ("admitted", "failed", "incomplete") else st


def status_table(cells, method, min_sims):
    """Per class and group of worlds: true-null cells by status, worst tail and mean t of the judged ones."""
    lines = ["| Feature class | " + " | ".join(g for g, _ in GROUPS) + " |", "|---|" + "---|" * len(GROUPS)]
    total = {s: 0 for s in STATUSES}
    for cls in classes(cells):
        cols = []
        for _, kinds in GROUPS:
            sel = [c for k, c in cells.items() if c["class"] == cls and k.split("|")[0] in kinds]
            st = [status_of(c, method, min_sims) for c in sel]
            if not sel or all(s == "not_applicable" for s in st):
                cols.append("—")
                continue
            if all(s in ("not_a_null", "not_applicable") for s in st):
                cols.append("not a null")
                continue
            n = {s: st.count(s) for s in STATUSES}
            for s in STATUSES:
                total[s] += n[s]
            judged = [c["methods"].get(method) or c["methods"]["per_decision"] for c, s in zip(sel, st)
                      if s in ("admitted", "failed")]
            text = " / ".join(str(n[s]) for s in STATUSES)
            if judged:
                worst = max(max(m[5], m[6]) / m[1] for m in judged)
                text += f"; {100 * worst:.1f}%, {max(abs(m[2]) for m in judged):.2f}"
            cols.append(text)
        lines.append(f"| {cls} | " + " | ".join(cols) + " |")
    lines.append("| **all classes** | " + " / ".join(f"{total[s]} {s.replace('_', ' ')}" for s in STATUSES)
                 + " |" + " |" * (len(GROUPS) - 1))
    return lines


def cell_line(key, c, cell=None):
    extra = f" | {cell['weight_memory_median']} | {c[4]}" if cell is not None and "weight_memory_median" in cell else ""
    return (f"| `{key}` | {c[1]} of {c[0]} | {pct(c[5], c[1])} (≤ {100 * upper(c[5], c[1]):.1f}) | "
            f"{pct(c[6], c[1])} (≤ {100 * upper(c[6], c[1]):.1f}) | {c[2]:+.3f}{extra} |")


def stress_map(rep, min_sims):
    sec = rep["stress_map"]
    cells, seeds = sec["cells"], sec["seeds"]
    out = [f"### Stress map ({seeds['sims']} simulations per world, seeds {seeds['first_seed']}–{seeds['last_seed']})", ""]
    for method, title in (("causal_block", "Adopted statistic `causal_block`"), ("fullsample_batch_t", "B1 statistic")):
        out += [f"**{title}.** True-null cells as admitted / failed / incomplete / not admitted; then the worst "
                "one-sided rate and the largest abs mean t among the admitted and failed cells.", ""]
        out += status_table(cells, method, min_sims) + [""]
    failed = [(k, c) for k, c in cells.items() if S.cell_status(c, "causal_block", min_sims) == "failed"]
    out += [f"**Cells of `causal_block` that the predicate admits and that fail criterion (b): {len(failed)}.**", ""]
    if failed:
        out += ["| Cell | Admitted simulations | Favourable % (95% upper) | Unfavourable % (95% upper) | Mean t | "
                "Weight memory | Batches |", "|---|---|---|---|---|---|---|"]
        out += [cell_line(k, c["methods"]["causal_block"], c) for k, c in failed] + [""]
    inc = [(k, c) for k, c in cells.items() if S.cell_status(c, "causal_block", min_sims) == "incomplete"]
    by = {}
    for k, c in inc:
        m = c["methods"]["causal_block"]
        a = by.setdefault(c["class"], [0, 0, 0, 0, 1.0, 0.0])
        a[0] += 1
        a[1] += int(upper(m[5], m[1]) > S.BOUND or upper(m[6], m[1]) > S.BOUND)
        a[2] += int(m[2] is not None and abs(m[2]) > 0.1)
        a[3] += int(m[5] / m[1] > S.BOUND or m[6] / m[1] > S.BOUND)
        a[4], a[5] = min(a[4], m[1] / m[0]), max(a[5], max(m[5], m[6]) / m[1])
    out += [f"**Incomplete cells of `causal_block` (admitted in 5% or more of the simulations, fewer than {min_sims} "
            f"admitted): {len(inc)}.**", ""]
    if inc:
        out += ["| Feature class | Cells | Upper bound above 7.5% | Abs mean t above 0.1 | Point estimate above 7.5% | "
                "Smallest admitted share | Worst one-sided rate |", "|---|---|---|---|---|---|---|"]
        out += [f"| {cls} | {a[0]} | {a[1]} | {a[2]} | {a[3]} | {100 * a[4]:.0f}% | {100 * a[5]:.1f}% |"
                for cls, a in by.items()] + [""]
    out += ["**Family of the map** (the true-null rules of a world as one family; any false rejection, % with "
            "95% upper bound).", "", "| World, rows | B1 at 0.05 | B1 at 0.10 | `causal_block` at 0.05 | at 0.10 | "
            "Members taking part | Batches |", "|---|---|---|---|---|---|---|"]
    bad = 0
    for key, f in sec["families"].items():
        cols = []
        for d in ("present", "causal_block"):
            for a in ("0.05", "0.10"):
                x = f[d][f"any_false_at_{a}"]
                cols.append(f"{100 * x['rate']:.1f} (≤ {100 * x['ci95'][1]:.1f})")
        x = f["causal_block"]
        bad += int(x["any_false_at_0.05"]["ci95"][1] > 0.075 or x["any_false_at_0.10"]["ci95"][1] > 0.15)
        out.append(f"| {key.replace('|', ', ')} | " + " | ".join(cols) + f" | {x['mean_members']} | {x['median_batches']} |")
    out += ["", f"Families of `causal_block` above a bound: {bad} of {len(sec['families'])}.", ""]
    return out


def across_worlds(rep, min_sims):
    """The engine cannot observe which null holds: a rule x horizon x rows is judged over all worlds."""
    cells = rep["stress_map"]["cells"]
    combos = {}
    for key, c in cells.items():
        world, rule, h, rows = key.split("|")
        st = status_of(c, "causal_block", min_sims)
        if st not in ("not_a_null", "not_applicable"):
            combos.setdefault((c["class"], rule, h, rows), {})[world] = st
    kinds = ("admitted in every null world", "failed in at least one", "incomplete in at least one, none failed",
             "not admitted in any", "admitted in some, not admitted in the others")
    by, bad = {}, []
    for (cls, rule, h, rows), st in combos.items():
        v = set(st.values())
        kind = (1 if "failed" in v else 2 if "incomplete" in v else 0 if v == {"admitted"} else
                3 if v == {"not_admitted"} else 4)
        by.setdefault(cls, [0] * 5)[kind] += 1
        if kind == 1:
            bad.append((rule, h, rows, [w for w, x in st.items() if x == "failed"], len(st)))
    out = ["### Rule × horizon × rows over all null worlds (`causal_block`)", "",
           "The engine cannot observe which null world holds, so a combination is validated only if it is admitted "
           "in every world in which it is a true null.", "",
           "| Feature class | " + " | ".join(kinds) + " |", "|---|" + "---|" * 5]
    tot = [0] * 5
    for cls, n in by.items():
        out.append(f"| {cls} | " + " | ".join(map(str, n)) + " |")
        tot = [a + b for a, b in zip(tot, n)]
    out += ["| **all** | " + " | ".join(map(str, tot)) + " |", ""]
    if bad:
        out += ["Combinations with a failed world:", "", "| Rule | Horizon | Rows | Worlds that fail | Null worlds |",
                "|---|---|---|---|---|"]
        out += [f"| {rule} | {h[1:]} | {rows[4:]} | {', '.join(w)} | {n} |" for rule, h, rows, w, n in bad] + [""]
    return out


def probe_a(rep, min_sims):
    sec = rep["probe_a"]
    cells, seeds = sec["cells"], sec["seeds"]
    out = [f"### Probe A cells ({seeds['sims']} simulations per world, seeds {seeds['first_seed']}–{seeds['last_seed']})", "",
           "| World | Rule | Cells | B1 mean t | B1 worst tail % | Unbiased terms mean t | Worst tail % | "
           "Cells meeting (b) numerically | Status of `causal_block` |", "|---|---|---|---|---|---|---|---|---|"]
    groups = {}
    for k, c in cells.items():
        world, rule = k.split("|")[:2]
        groups.setdefault((world, rule.rsplit("_h", 1)[0]), []).append(c)
    for (world, rule), sel in groups.items():
        sel = [c for c in sel if c["methods"]["fullsample_batch_t"][0]]
        b1 = [c["methods"]["fullsample_batch_t"] for c in sel]
        cb = [c["methods"]["causal_batch_t"] for c in sel]
        st = sorted({S.cell_status(c, "causal_block", min_sims) for c in sel})
        rng = lambda ms: f"{min(m[2] for m in ms):+.2f} … {max(m[2] for m in ms):+.2f}"
        worst = lambda ms: f"{100 * max(max(m[5], m[6]) / m[1] for m in ms):.1f}"
        out.append(f"| {world} | {rule} | {len(sel)} | {rng(b1)} | {worst(b1)} | {rng(cb)} | {worst(cb)} | "
                   f"{sum(S.meets(m, min_sims) for m in cb)} of {len(cb)} | {', '.join(st)} |")
    every = [c["methods"]["causal_block"] for c in cells.values() if c["methods"]["causal_block"][0]]
    out += ["", f"Probe-A cells: {len(every)}; simulations admitted by the predicate in any of them: "
            f"{sum(m[1] for m in every)}.", ""]
    return out


def fam_rate(x, key):
    r = x[key]
    return f"{100 * r['rate']:.1f} (≤ {100 * r['ci95'][1]:.1f})"


def probe_b(rep, min_sims):
    out = ["### Probe B cells (slow feature, drift regimes)", "",
           "| World | Family | B1 any false at 0.05 | at 0.10 | `causal_block` at 0.05 | at 0.10 | Members taking part | "
           "Named single test: admitted | Favourable % | Unfavourable % | Mean t | Status |", "|---|" + "---|" * 11]
    for world, fams in rep["probe_b"].items():
        for fam, v in fams.items():
            d, b1 = v["designs"]["causal_block"], v["designs"]["present"]
            own = d["named_test_alone"]
            ok = d["any_false_at_0.05"]["ci95"][1] <= 0.075 and d["any_false_at_0.10"]["ci95"][1] <= 0.15
            if own.get("admitted", 0) < 0.05 * own.get("usable", 0) or "reject_upper_5" not in own:
                single, cols = "single test not admitted", ["—", "—", "—"]
            else:
                c = [own["usable"], own["admitted"], own["mean_t"], own["se_mean_t"], own["median_batches"],
                     own["reject_upper_5"]["k"], own["reject_lower_5"]["k"], own["reject_two_sided_5"]["k"]]
                single = ("single test " + ("incomplete" if c[1] < min_sims else "admitted" if S.meets(c, min_sims)
                                           else "FAILED"))
                cols = [f"{pct(c[5], c[1])} (≤ {100 * upper(c[5], c[1]):.1f})",
                        f"{pct(c[6], c[1])} (≤ {100 * upper(c[6], c[1]):.1f})", f"{c[2]:+.3f}"]
            out.append(f"| {world.replace('_', ' ')} | {fam} | {fam_rate(b1, 'any_false_at_0.05')} | "
                       f"{fam_rate(b1, 'any_false_at_0.10')} | {fam_rate(d, 'any_false_at_0.05')} | "
                       f"{fam_rate(d, 'any_false_at_0.10')} | {d['mean_members']} | "
                       f"{own.get('admitted', 0)} of {own.get('usable', 0)} | " + " | ".join(cols)
                       + f" | family {'within bounds' if ok else 'FAILED'}; {single} |")
    first = next(iter(next(iter(rep["probe_b"].values())).values()))
    out += ["", f"{first['sims']} simulations per cell, seeds {first['first_seed']}–{first['last_seed']}.", ""]
    return out


def family_null(rep):
    sec = rep["family_null"]
    designs = list(next(iter(sec.values()))["designs"])
    out = ["### Family test on the null worlds of `lab.worlds` (grid of 102, 2 500 rows)", "",
           "| World | " + " | ".join(f"{d} at 0.05 | at 0.10" for d in designs) + " | Members (`causal_block`) |",
           "|---|" + "---|---|" * len(designs) + "---|"]
    tot = {d: [0, 0, 0] for d in designs}
    for world, v in sec.items():
        cols = []
        for d in designs:
            x = v["designs"][d]
            cols += [fam_rate(x, "any_false_at_0.05"), fam_rate(x, "any_false_at_0.10")]
            tot[d][0] += x["any_false_at_0.05"]["k"]
            tot[d][1] += x["any_false_at_0.10"]["k"]
            tot[d][2] += x["any_false_at_0.05"]["n"]
        out.append(f"| {world} | " + " | ".join(cols) + f" | {v['designs']['causal_block']['mean_members']} |")
    cols = []
    for d in designs:
        k5, k10, n = tot[d]
        lo5, hi5 = E.wilson(k5, n)
        lo10, hi10 = E.wilson(k10, n)
        cols += [f"{pct(k5, n)} [{100 * lo5:.1f}, {100 * hi5:.1f}]", f"{pct(k10, n)} [{100 * lo10:.1f}, {100 * hi10:.1f}]"]
    first = next(iter(sec.values()))
    out += [f"| **pooled, {tot[designs[0]][2]} searches** | " + " | ".join(cols) + " | |", "",
            f"{first['sims']} simulations per world, seeds {first['first_seed']}–{first['last_seed']}. `true_drift` is "
            "the B1 family with the true mean return in place of the sample mean (simulation only).", ""]
    return out


def family_power(rep):
    out = []
    for name, title in (("family_power", "Family search with a planted effect (grid of 102, 2 500 rows)"),
                        ("dense", "Dense weak effect (five features)")):
        sec = rep.get(name)
        if not sec:
            continue
        first = next(iter(sec.values()))
        out += [f"### {title}", "",
                "| World @ signal-to-noise | B1: a true member promoted at 0.10 | `causal_block` | Ratio | "
                "`causal_block`: any false member at 0.05 | at 0.10 | Pooled statistic rejects at 0.10 (B1 matrix) | "
                "(`causal_block` matrix) |", "|---|---|---|---|---|---|---|---|"]
        for key, v in sec.items():
            b1, cb = v["designs"]["present"], v["designs"]["causal_block"]
            a, b = b1["any_true_at_0.10"]["rate"], cb["any_true_at_0.10"]["rate"]
            out.append(f"| {key} | {100 * a:.1f} | {100 * b:.1f} | {b / a:.2f} | {fam_rate(cb, 'any_false_at_0.05')} | "
                       f"{fam_rate(cb, 'any_false_at_0.10')} | {100 * b1['pooled_at_0.10']['rate']:.1f} | "
                       f"{100 * cb['pooled_at_0.10']['rate']:.1f} |" if a else f"| {key} | 0 | {100 * b:.1f} | — | | | | |")
        out += ["", f"{first['sims']} simulations per world, seeds {first['first_seed']}–{first['last_seed']}.", ""]
    return out


def single_power(rep):
    sec = rep["single_power"]
    cells, seeds = sec["cells"], sec["seeds"]
    out = [f"### Single-test power, planted linear effect ({seeds['sims']} simulations, seeds "
           f"{seeds['first_seed']}–{seeds['last_seed']})", "",
           "One-sided 5% in the direction of the effect; a trial that is not admitted counts as a miss. "
           "Entry: B1 % / `causal_block` % (ratio).", ""]
    rules, hs, rows_, betas = [], [], [], []
    for k in cells:
        _, rule, h, rows, beta = k.split("|")
        for lst, v in ((rules, rule), (hs, h), (rows_, rows), (betas, beta)):
            if v not in lst:
                lst.append(v)
    hs.sort(key=lambda h: int(h[1:]))
    rows_.sort(key=lambda r: int(r[4:]))
    worst = (9.9, None)
    for beta in betas:
        for rule in rules:
            out += [f"**{rule}, signal-to-noise {beta[4:]}**", "", "| Horizon | " + " | ".join(r[4:] + " rows" for r in rows_) + " |",
                    "|---|" + "---|" * len(rows_)]
            for h in hs:
                cols = []
                for rows in rows_:
                    c = cells.get(f"linear|{rule}|{h}|{rows}|{beta}")
                    if c is None or not c["methods"]["fullsample_batch_t"][0]:
                        cols.append("—")
                        continue
                    b1, cb = c["methods"]["fullsample_batch_t"], c["methods"]["causal_block"]
                    a, b = b1[5] / b1[0], cb[5] / cb[0]
                    cols.append(f"{100 * a:.1f} / {100 * b:.1f} ({b / a:.2f})" if a else f"0 / {100 * b:.1f}")
                    if a and b / a < worst[0]:
                        worst = (b / a, f"{rule} {h} {rows} {beta}")
                out.append(f"| {h[1:]} | " + " | ".join(cols) + " |")
            out.append("")
    below = total = 0
    for c in cells.values():
        b1, cb = c["methods"]["fullsample_batch_t"], c["methods"]["causal_block"]
        if b1[0] and b1[5]:
            total += 1
            below += int((cb[5] / cb[0]) / (b1[5] / b1[0]) < 0.9)
    out += [f"Cells with `causal_block` power below 90% of B1: {below} of {total}; lowest ratio {worst[0]:.2f} "
            f"({worst[1]}).", ""]
    return out


def incomplete_cells(rep, min_sims):
    """Every incomplete cell of the adopted statistic, one line each (long; last section)."""
    cells = rep["stress_map"]["cells"]
    inc = [(k, c) for k, c in cells.items() if S.cell_status(c, "causal_block", min_sims) == "incomplete"]
    out = [f"### Every incomplete cell of `causal_block` ({len(inc)})", "",
           f"The predicate admits the trial in 5% or more of the simulations, but in fewer than {min_sims}: criterion "
           "(b) is not established. Rates are over the admitted simulations.", ""]
    if inc:
        out += ["| Cell | Admitted simulations | Favourable % (95% upper) | Unfavourable % (95% upper) | Mean t | "
                "Weight memory | Batches |", "|---|---|---|---|---|---|---|"]
        out += [cell_line(k, c["methods"]["causal_block"], c) for k, c in inc] + [""]
    return out


def main(path):
    rep = json.loads(Path(path).read_text(encoding="utf-8"))
    min_sims = S.MIN_REPORT_SIMS if rep["suite"] == "report" else 0
    out = [f"<!-- {Path(path).name}: suite {rep['suite']}, seed set {rep['seed_set']}, code_sha256 {rep['code_sha256']} -->", ""]
    for name, fn in (("stress_map", stress_map), ("stress_map", across_worlds), ("probe_a", probe_a),
                     ("probe_b", probe_b)):
        if name in rep:
            out += fn(rep, min_sims)
    if "family_null" in rep:
        out += family_null(rep)
    out += family_power(rep)
    if "single_power" in rep:
        out += single_power(rep)
    if "stress_map" in rep and rep["suite"] == "report":
        out += incomplete_cells(rep, min_sims)
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1])
