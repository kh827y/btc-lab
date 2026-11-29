"""VAL-01 report tables, printed from a result file. Computes nothing.

    python validation/val01/tables.py validation/val01/result.json            # every table
    python validation/val01/tables.py validation/val01/result.json --check docs/lab/reviews/VAL-01.md

`--check` lists every percentage in the report that is not a rate or an interval end in the
result file (nominal levels, thresholds and figures quoted from the plan are expected there).
"""
import argparse
import json
import re
from pathlib import Path

import digest

# Plan section 2.3, probe A (null_garch): rule, rows, horizon -> mean t, favourable %, unfavourable %.
PLAN_A = {("dip_rank365", 2500, 28): (0.39, 11.0, 2.3), ("dip_rank365", 700, 28): (0.89, 11.7, 0.6),
          ("dip_rank365", 700, 90): (1.08, 18.7, 0.4), ("dip_ret30", 2500, 90): (0.27, 9.3, 2.9),
          ("trend_z200", 2500, 28): (-0.29, 2.3, 8.8), ("trend_z200", 700, 90): (-0.80, 0.8, 14.1),
          ("mom_ret90", 2500, 28): (-0.23, 2.9, 8.4), ("mom_ret90", 700, 90): (-0.60, 1.1, 11.4)}
# Probe B: cell -> plan's level family at 5% / 10%, one level test at 5%.
PLAN_B = {"B.len100.rho0.9": (7.0, 14.3, 4.7), "B.len400.rho0.995": (29.9, 41.8, 13.7),
          "B.len700.rho0.999": (40.3, 52.4, 16.4), "B.len700.rho0.999.nodrift": (5.3, 10.4, 4.0),
          "B.len700.rho0.995.rows4000": (26.4, 39.9, 16.8),
          "B.len700.rho0.995.rows5500": ("–", "–", "–")}
PLAN_E = {(2500, 0.02): (12.7, 2.8), (2500, 0.03): (17.8, 6.0), (2500, 0.06): (37.0, 23.3),
          (4000, 0.02): (15.2, 4.2), (4000, 0.03): (21.3, 9.2), (4000, 0.06): (49.0, 42.7)}


# Ranked failures: number, name, null, exact cell ids, cell-id prefixes, place in the plan.
SUMMARY = [
    ("1", "A \"fixed\" family declared after its members' outcomes are known", "N1",
     ["C.posthoc"], [], "Probe C"),
    ("2", "`forward_min_return` when volatility has levels and a feature is slow", "N1",
     [], ["M.vol", "M.lm"], "New"),
    ("3", "Trending, cycle or random-walk features when the expected return changes", "N2",
     [], ["T.break0.002.trend3", "T.break0.001.trend3", "T.trendmean", "T.regime"],
     "Extends probe B"),
    ("4", "Slow drift regimes with persistent features", "N2",
     ["B.len400.rho0.995", "B.len700.rho0.999"], ["B.len700.rho0.995.rows"], "Probe B"),
    ("5", "Price-derived rules: reserve check, signed families, return-responsive features",
     "N1", ["P.reserve", "Z.pipeline.price"], ["A.", "P.feedback", "P.sides"],
     "Extends probe A"),
    ("6", "A plugin that selects on the full sample passes the truncation test", "N1",
     [], ["Y.plugin"], "New"),
    ("7", "Per-decision families with a decision step above one: purge gap too short", "N1",
     [], ["M.step", "X.controls.family"], "New"),
    ("8", "`linear_wf`: the fitted intercept makes the signal price-derived", "N1",
     ["W.mds", "W.gauss.nodrift"], [], "New"),
]


def pc(r, mark=True):
    if not r or r.get("rate") is None:
        return "–"
    flag = {"FAIL": " **F**", "inconclusive": " ?"}.get(r.get("verdict"), "") if mark else ""
    return f"{100 * r['rate']:.1f}% [{100 * r['ci95'][0]:.1f}, {100 * r['ci95'][1]:.1f}]{flag}"


class Tables:
    def __init__(self, result):
        self.r, self.c = result, result["cells"]

    def single(self, cell, key, stat):
        return self.c[cell]["single"][key].get(stat)

    def family(self, cell, key, stat):
        return self.c[cell]["family"][key].get(stat)

    def event(self, cell, key):
        return self.c[cell]["events"][key]

    def agreement(self):
        out = ["| Fixed input | Batches | Sign patterns | Largest difference (series / t / p) | Agree |",
               "|---|---|---|---|---|"]
        for c in self.r["agreement"]["cases"]:
            d = c["max_abs_diff"]
            diff = f"{d.get('series', 0):.0e} / {d['t']:.0e} / {d.get('p_two', d.get('p_adj', 0)):.0e}"
            out.append(f"| {c['case']} | {c['lab']['q']} | {c.get('patterns', '–')} | {diff} | "
                       f"{'yes' if c['agree'] else 'NO'} |")
        return "\n".join(out)

    def probe_a(self):
        out = ["| Rule | Rows | Horizon | Mean t (plan) | Favourable at 5% (plan) | "
               "Unfavourable at 5% (plan) | Two-sided 5% | Independent code: favourable / "
               "unfavourable | n |", "|---|---|---|---|---|---|---|---|---|"]
        for rows in (2500, 700):
            cell = f"A.garch_t5.rows{rows}"
            for name in ("dip_rank365", "dip_ret30", "trend_z200", "mom_ret90"):
                for h in (28, 90):
                    s = self.c[cell]["single"][f"{name}_h{h}"]
                    i = self.c[cell]["independent"][f"{name}_h{h}"]
                    plan = PLAN_A.get((name, rows, h))
                    p = (lambda j, f: f" ({plan[j]:{f}})" if plan else "")
                    out.append(
                        f"| {name} | {rows} | {h} | {s['mean_t']:+.2f}{p(0, '+.2f')} | "
                        f"{pc(s['favourable_5'])}{p(1, '.1f')} | "
                        f"{pc(s['unfavourable_5'])}{p(2, '.1f')} | {pc(s['two_sided_5'])} | "
                        f"{100 * i['favourable_5']['rate']:.1f}% / "
                        f"{100 * i['unfavourable_5']['rate']:.1f}% | {s['usable']} |")
        return "\n".join(out)

    def probe_a_gauss(self):
        out = ["| Rule | Rows | Horizon | Mean t | Favourable at 5% | Unfavourable at 5% | "
               "Two-sided 5% | n |", "|---|---|---|---|---|---|---|---|"]
        for rows, name, h in ((2500, "dip_rank365", 28), (700, "dip_rank365", 90),
                              (2500, "trend_z200", 28), (700, "trend_z200", 90)):
            s = self.c[f"A.gauss.rows{rows}"]["single"][f"{name}_h{h}"]
            out.append(f"| {name} | {rows} | {h} | {s['mean_t']:+.2f} | {pc(s['favourable_5'])} | "
                       f"{pc(s['unfavourable_5'])} | {pc(s['two_sided_5'])} | {s['usable']} |")
        return "\n".join(out)

    def probe_b(self):
        out = ["| Cell | Level family, any at 5% (plan) | any at 10% (plan) | Promoted to E2 "
               "(flags applied) | One level test, two-sided 5% (plan) | n |", "|---|---|---|---|---|---|"]
        for cell, plan in PLAN_B.items():
            f, s = self.c[cell]["family"]["level48"], self.c[cell]["single"]["f3_raw_h28"]
            out.append(f"| `{cell}` | {pc(f['any_at_0_05'])} ({plan[0]}) | {pc(f['any_at_0_10'])} "
                       f"({plan[1]}) | {pc(f.get('promoted_e2'))} | {pc(s['two_sided_5'])} "
                       f"({plan[2]}) | {f['usable']} |")
        g = self.c["B.len700.rho0.999.grid"]["family"]["grid102"]
        out.append(f"| `B.len700.rho0.999.grid` (lab grid of 102) | {pc(g['any_at_0_05'])} (5.2) | "
                   f"{pc(g['any_at_0_10'])} | {pc(g.get('promoted_e2'))} | – | {g['usable']} |")
        return "\n".join(out)

    def events(self, cell, keys=None, header="Event"):
        out = [f"| {header} | Rate [95% interval] | n | Nominal |", "|---|---|---|---|"]
        for k, r in self.c[cell]["events"].items():
            if keys is None or any(x in k for x in keys):
                nom = f"{100 * r['nominal']:.1f}%" if "nominal" in r else "–"
                out.append(f"| `{cell}` {k} | {pc(r)} | {r['n']} | {nom} |")
        return "\n".join(out)

    def probe_e(self):
        out = ["| Rows | Daily signal-to-noise | One prespecified one-sided test, lab (plan) | same, "
               "independent code | Search of 102 promotes a true rule (plan) | promotes a false "
               "rule | n |", "|---|---|---|---|---|---|---|"]
        for (rows, beta), plan in PLAN_E.items():
            e = self.c[f"E.rows{rows}.beta{beta}"]["events"]
            out.append(f"| {rows} | {beta} | {pc(e['lab_one_prespecified_one_sided_test'])} "
                       f"({plan[0]}) | {pc(e['independent_one_prespecified_one_sided_test'])} | "
                       f"{pc(e['search_of_102_promotes_a_true_rule'])} ({plan[1]}) | "
                       f"{pc(e['search_of_102_promotes_a_false_rule'])} | "
                       f"{e['search_of_102_promotes_a_true_rule']['n']} |")
        return "\n".join(out)

    def rows(self, items, header=("Cell", "Target")):
        """items: (cell, kind, key) with kind 's' single, 'f' family, 'e' event."""
        out = []
        if any(k == "s" for _, k, _ in items):
            out += [f"| {header[0]} | {header[1]} | Mean t | Favourable 5% | Unfavourable 5% | "
                    "Two-sided 5% | n |", "|---|---|---|---|---|---|---|"]
            for cell, kind, key in items:
                if kind == "s":
                    s = self.c[cell]["single"][key]
                    out.append(f"| `{cell}` | {key} | {s['mean_t']:+.2f} | {pc(s['favourable_5'])} "
                               f"| {pc(s['unfavourable_5'])} | {pc(s['two_sided_5'])} | "
                               f"{s['usable']} |")
        if any(k == "f" for _, k, _ in items):
            out += ["", f"| {header[0]} | Family | Any at 5% | Any at 10% | Promoted to E2 | n |",
                    "|---|---|---|---|---|---|"]
            for cell, kind, key in items:
                if kind == "f":
                    f = self.c[cell]["family"][key]
                    out.append(f"| `{cell}` | {key} ({len_of(self.c[cell], key)}) | "
                               f"{pc(f['any_at_0_05'])} | {pc(f['any_at_0_10'])} | "
                               f"{pc(f.get('promoted_e2'))} | {f['usable']} |")
        return "\n".join(out)

    # -- one table per reported failure ----------------------------------------------------------
    def f_posthoc(self):
        return self.events("C.posthoc")

    def f_trends(self):
        return self.rows([("T.break0.002.trend3", "s", "f0_raw_h28"),
                          ("T.break0.002.trend3", "s", "f3_raw_h90"),
                          ("T.break0.001.trend3", "s", "f0_raw_h28"),
                          ("T.break0.002.trend3.gauss", "s", "f0_raw_h28"),
                          ("T.trendmean.trend3", "s", "f0_raw_h28"),
                          ("T.regime.cycle", "s", "f0_raw_h28"),
                          ("T.regime.randomwalk", "s", "f0_raw_h28"),
                          ("T.break0.002.notrend", "s", "f0_raw_h28"),
                          ("T.mds.trend3", "s", "f0_raw_h28"),
                          ("T.mds.cycle2", "s", "f0_raw_h28"),
                          ("T.break0.002.trend3", "f", "level48"),
                          ("T.mds.trend3", "f", "level48")])

    def f_minret(self):
        cells = ("M.volbreak4.trend1", "M.volbreak1.8.trend3", "M.volbreak4.rho0.999",
                 "M.volregime700.rho0.999", "M.lm.rho0.995", "M.garch")
        return self.rows([("M.volbreak1.8.trend3.gauss", "s", "f0_raw_h28_min")]
                         + [(c, "s", k) for c in cells for k in ("f0_raw_h28_min", "f0_raw_h90_min")]
                         + [(c, "f", "raw_min") for c in cells])

    def f_purge(self):
        cells = ("M.step1.h28", "M.step7.h28", "M.step1.h90", "M.step5.h90", "M.step14.h90")
        h = {c: c.split(".h")[1] for c in cells}
        return self.rows([(c, "s", f"f3_raw_h{h[c]}_min") for c in cells]
                         + [(c, "f", "raw_min") for c in cells]
                         + [(f"X.controls.family.step{k}.h90", "f", "controls") for k in (1, 14)])

    def f_plugin(self):
        return self.events("Y.plugin.garch_t5") + "\n" + "\n".join(
            self.events("Y.plugin.gauss").split("\n")[2:])

    def f_wf(self):
        keys = ("wf1_h28", "wf1_h7", "wf3_h28", "wf1_h28_score", "wf3_h28_score")
        return self.rows([(c, "s", k) for c in ("W.mds", "W.gauss.nodrift", "W.regime")
                          for k in keys])

    def f_feedback(self):
        return self.rows([(f"P.feedback.{t}", "s", k)
                          for t in ("rho0.995.rows2500", "rho0.995.rows700", "rho0.999.rows2500")
                          for k in ("f0_raw_h28", "f1_raw_h28", "f0_raw_h90", "f1_raw_h90")])

    def f_reserve(self):
        return self.events("P.reserve", (":replicated",), "Rule and direction")

    def f_sides(self):
        return self.rows([(f"P.sides.rows{r}", "f", k) for r in (2500, 1200, 700)
                          for k in ("two_sided", "dips_plus", "dips_plus_trends_minus")]
                         + [("K.sides.unrelated", "f", k) for k in ("raw_any", "raw_plus")])

    def f_semantics(self):
        return self.rows([("M.volrule", "s", "vol_h28_min"), ("M.volrule", "s", "vol_h28_ret")])

    def f_pipeline(self):
        out = self.events("Z.pipeline.price").split("\n")
        for c in ("Z.pipeline.regime.len700.rho0.999", "Z.pipeline.regime.len400.rho0.995",
                  "Z.pipeline.trend", "Z.pipeline.minret"):
            out += self.events(c).split("\n")[2:]
        return "\n".join(out)

    def f_controls(self):
        return self.rows([(c, "s", k) for c in ("X.controls.common0.9", "X.controls.hard.rows700")
                          for k in ("x_over_c_h28", "x_over_c_h7", "x_over_c_h28_score",
                                    "x_over_c_h28_train50")])

    def base(self):
        return self.rows([("D.base", "s", k) for k in ("f3_z90_h28", "f3_raw_h28", "f3_score_h28",
                                                       "f3_rare_h28")] + [("D.base", "f", "grid102")])

    def summary(self):
        """Worst reportable statistic of each ranked failure: the test itself and promotion."""
        rows = digest.metrics(self.r)

        def worst(sel):
            ok = [r for r in sel if r["reportable"]]
            if not sel:
                return "–"
            if not ok:
                r = max(sel, key=lambda r: r["ratio_to_nominal"])
                return f"no failure; largest {pc(r, False)} at {100 * r['nominal']:.0f}%"
            r = max(ok, key=lambda r: r["ratio_to_nominal"])
            return (f"{pc(r, False)} at {100 * r['nominal']:.0f}% "
                    f"(`{r['cell']}`, {r['target']})")

        out = ["| # | Failure | Null | Worst test statistic (single test, family test or reserve "
               "check) | Worst rate of E2 promotion by `Engine.decide` | In the plan |",
               "|---|---|---|---|---|---|"]
        for num, name, null, exact, prefixes, plan in SUMMARY:
            sel = [r for r in rows if r["cell"] in exact
                   or any(r["cell"].startswith(p) for p in prefixes)]
            promo = [r for r in sel if r["statistic"] == "promoted_e2"
                     or (r["kind"] == "event" and "promoted" in r["target"]
                         and "replicated" not in r["target"])]
            test = [r for r in sel if r not in promo and "replicated_R1" not in r["target"]]
            out.append(f"| {num} | {name} | {null} | {worst(test)} | {worst(promo)} | {plan} |")
        out.append("| 9 | One missing price bar: the trial is recorded as inconclusive and a "
                   "family cannot be evaluated | – | deterministic | – | Probe D; the crash is new |")
        v = self.c["M.volrule"]["single"]["vol_h28_min"]["two_sided_5"]
        out.append("| 10 | A volatility state \"predicts\" `forward_min_return` (true by "
                   f"construction, not timing) | N1 | {pc(v, False)} at 5% (`M.volrule`) | – | "
                   "New (interpretation) |")
        return "\n".join(out)

    def probe_d(self):
        d = self.r["checks"]["missing_price_bar"]
        a, b, m = d["complete_price"], d["one_missing_close"], d["same_gap_forward_min_return"]
        e = d["engine_family_on_gapped_price"]
        return "\n".join([
            "| Input | Decision rows | t | Two-sided p | Verdict |", "|---|---|---|---|---|",
            f"| Complete price, forward_log_return | {a['rows']} | {a['t']:.2f} | {a['p_two']:.4f} | "
            f"{a['verdict']} |",
            f"| One missing close of 3 200, forward_log_return | {b['rows']} | {b['t']:.2f} | "
            f"{b['p_two']:.4f} | {b['verdict']}; {b['nan_terms_in_inference_series']} of "
            f"{b['terms']} inference terms are NaN (independent code: "
            f"{b['independent_nan_terms']}); interval infinite |",
            f"| Same gap, forward_min_return (per-decision series) | {m['rows']} | {m['t']:.2f} | – | "
            f"{m['verdict']} |",
            f"| Same gap, `Engine.evaluate_family` on 12 grid rules | – | – | – | trial verdicts "
            f"{', '.join(e['trial_verdicts'])}; family evaluation raises `{e['evaluate_family']}` |"])

    def purge_gap(self):
        out = ["| Family (forward_min_return) | Purge gap recorded by the engine | Batches | Bars "
               "per batch | Bars needed for disjoint label windows |", "|---|---|---|---|---|"]
        for k, v in self.r["checks"]["family_purge_gap"].items():
            out.append(f"| {k.replace('_', ', ')} | {v['engine_purge_gap_rows']} | "
                       f"{v['engine_batches']} | {v['rows_per_batch']} | "
                       f"{v['bars_needed_for_disjoint_label_windows']} |")
        return "\n".join(out)

    def xcheck(self):
        worst = max(c.get("max_abs_diff_lab_vs_independent", 0.0) for c in self.c.values())
        return f"{worst:.1e}"

    def nothing(self):
        """Classes without a reportable failure: how much was tried and the largest rate seen."""
        tab = digest.tabulate(self.r)
        rows = digest.metrics(self.r)
        out = ["| Attack class | Cells | Statistics | Inconclusive | Largest rate / nominal | at | "
               "Largest upper interval end / nominal |", "|---|---|---|---|---|---|---|"]
        for k, c in sorted(tab["coverage"].items()):
            if c["FAIL"] or c["FAIL_below_2000_sims"]:
                continue
            worst = max(r["ci95"][1] / r["nominal"] for r in rows if r["class"] == k)
            out.append(f"| {c['title']} (`{k}`) | {len(c['cells'])} | {c['statistics']} | "
                       f"{c['inconclusive']} | {c['largest_ratio_to_nominal']} | "
                       f"`{c['largest_at']}` | {worst:.2f} |")
        return "\n".join(out)

    def coverage(self):
        tab = digest.tabulate(self.r)
        out = ["| Attack class | Cells | Statistics | FAIL | Inconclusive | Clear | Largest rate / "
               "nominal |", "|---|---|---|---|---|---|---|"]
        for k, c in sorted(tab["coverage"].items()):
            extra = f" (+{c['FAIL_below_2000_sims']} with fewer than 2 000 sims)" \
                if c["FAIL_below_2000_sims"] else ""
            out.append(f"| {c['title']} (`{k}`) | {len(c['cells'])} | {c['statistics']} | "
                       f"{c['FAIL']}{extra} | {c['inconclusive']} | {c['clear']} | "
                       f"{c['largest_ratio_to_nominal']} |")
        return "\n".join(out)


def len_of(cell, key):
    return {"level48": "48 rules", "grid102": "102 rules", "raw_min": "6 or 12 rules",
            "raw": "12 rules", "controls": "6 rules", "two_sided": "12 price rules",
            "dips_plus": "12 price rules", "dips_plus_trends_minus": "12 price rules",
            "raw_any": "12 rules", "raw_plus": "12 rules"}.get(key, "family")


def build(result, template):
    """Fill {{table_name}} and {{meta:key}} tokens of a template from the result file."""
    t = Tables(result)

    def fill(m):
        name = m.group(1)
        if name.startswith("meta:"):
            return str(result[name[5:]])
        return getattr(t, name)()
    return re.sub(r"\{\{([a-z_:0-9A-Z]+)\}\}", fill, Path(template).read_text(encoding="utf-8"))


def check(result, report):
    """Percentages in the report that are not rates or interval ends of the result file."""
    known = set()

    def walk(x):
        if isinstance(x, dict):
            if "rate" in x and "ci95" in x and x["rate"] is not None:
                known.update(f"{100 * v:.1f}" for v in (x["rate"], *x["ci95"]))
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(result)
    text = Path(report).read_text(encoding="utf-8")
    quoted = re.findall(r"(\d+\.\d)%", text) + re.findall(r"\[(\d+\.\d), (\d+\.\d)\]", text)
    flat = [q for item in quoted for q in (item if isinstance(item, tuple) else (item,))]
    return sorted({q for q in flat if q not in known}, key=float), len(flat)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("result")
    ap.add_argument("--check", help="report file to check against the result file")
    ap.add_argument("--only", help="name of one table")
    ap.add_argument("--build", nargs=2, metavar=("TEMPLATE", "OUT"),
                    help="render the report: fill the tables of TEMPLATE and write OUT")
    a = ap.parse_args()
    result = json.loads(Path(a.result).read_text(encoding="utf-8"))
    if a.build:
        Path(a.build[1]).write_text(build(result, a.build[0]), encoding="utf-8", newline="\n")
        return
    if a.check:
        missing, total = check(result, a.check)
        print(f"{total} percentages in the report; {len(missing)} distinct values are not rates or "
              f"interval ends of {a.result}:")
        print(" ".join(missing))
        return
    t = Tables(result)
    names = [n for n in dir(Tables) if not n.startswith("_")
             and n not in ("single", "family", "event", "events", "rows")]
    for name in names:
        if not a.only or a.only == name:
            print(f"\n### {name}\n\n{getattr(t, name)()}")


if __name__ == "__main__":
    main()
