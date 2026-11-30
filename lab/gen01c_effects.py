"""GEN-01C M5: the detectable effect of the universes of each owner theme. Unprotected.

    python -m lab.gen01c_effects --build DIR     write DIR/effects.json and DIR/EFFECTS.md
    python -m lab.gen01c_effects --check DIR     the files in DIR are what this code computes

For each theme of PLAN-01 (trend confirmation, corrections within a trend, deep drawdowns,
overheating, regime transition, risk): the universes of the grammar that belong to it (the
`mechanisms` generator restricted to the theme, core and ladder tier), their sizes, and the
smallest effect a test would detect with 80% power in 700, 1 200, 2 500 and 4 000 daily bars,
for one prespecified member and for the searched universe.

EVERY NUMBER IS A PLANNING VALUE. It assumes a valid test of the stated kind, which does not
exist yet for price-derived and return-responsive rules. Nothing is simulated or measured
here, no data is read, and nothing says anything about any market. The arithmetic is
lab.conf01a's (imported, not copied); the number of effective tests of a searched universe is
read off SEARCH-01's size-effect table (docs/lab/results/search01/report.json).

THE STATED KIND OF TEST. One-sided, of the declared sign, at 5%, 80% power. One member: an
efficient z-test. A searched universe: the maximum over the universe at a family-wise 5%, with
as many independent statistics as SEARCH-01 measured effective tests for a universe of the
same shape (features x variants). Two-sided at 10% has the same critical values; how a
declared direction is treated by inference is STAT-03's decision and is not taken here.
"""
import argparse
import collections
import json
import math
import sys
from pathlib import Path

from . import conf01a as C
from . import gen01a_generators as S
from . import gen01a_grammar as G
from . import gen01a_taxonomy as T
from . import gen01a_worlds as W
from .canonical import digest, sha256_hex

SCHEMA, TASK = "btc-lab/gen01c-effects/1", "GEN-01C"
LABEL = ("planning value: assumes a valid test of the stated kind, which does not exist yet for "
         "price-derived and return-responsive rules")
KIND = ("one-sided test of the declared sign at 5%, 80% power; one member: an efficient z-test; searched "
        "universe: maximum over the universe at a family-wise 5% with SEARCH-01's effective number of tests")
ROOT = Path(__file__).resolve().parents[1]
SEARCH01 = ROOT / "docs" / "lab" / "results" / "search01" / "report.json"
CODE = ("lab/gen01c_effects.py", "lab/conf01a.py", "lab/gen01a_generators.py", "lab/gen01a_grammar.py",
        "lab/gen01a_taxonomy.py")
BARS = (700, 1200, 2500, 4000)
THEMES = {"trend confirmation": "trend_confirmation", "corrections within a trend": "dip_in_uptrend",
          "deep drawdowns": "deep_drawdown", "overheating": "overheating",
          "regime transition": "regime_transition", "risk": "decline_risk"}
TIERS = ("core", "ladder")
RETURN, RISK = ("expected_return", "trend_continuation", "reversal"), ("volatility", "downside_risk")
# Planning assumptions of this table, stated with every number that uses them. None is policy.
ON = (0.5, 0.1)                    # share of bars a state holds: half the time, a tenth of the time
KURTOSIS = (3.0, 9.0)              # Gaussian returns and heavy tails, the two values CONF-01A tabulates
VOL_RATIO = 1.5                    # a plausible volatility ratio between two states (CONF-01A: 1.25-2.0)
DECLINE = {"depth": 0.10, "on": (0.5, 0.2)}       # fall of 10% within the horizon; CONF-01A's shares
REGIME = {"rho": 0.98, "length": 400, "stress": 0.01}   # a persistent state in CONF-01A's regime world


def code_sha256():
    files = {f: sha256_hex((ROOT / f).read_bytes().replace(b"\r\n", b"\n")) for f in CODE}
    return {"files": files, "sha256": digest(files)}


def r4(x):
    """Four decimals, None for what does not exist (not detectable at any size, or undefined)."""
    return None if x is None or not math.isfinite(x) else round(float(x), 4)


# -- SEARCH-01's size-effect table --------------------------------------------------------------
def search01(path=SEARCH01):
    """The table of ADAPTIVE_SEARCH.md 4.8 as SEARCH-01 committed it (two-sided 10%, 2 500 rows)."""
    raw = Path(path).read_bytes()
    report = json.loads(raw)
    mde = report["summary"]["mde"]
    cell = lambda u, key: u["alpha_0.10"][key]
    one = next(u for u in mde["universes"] if (u["features"], u["variants"]) == (1, 1))
    return {"file": "docs/lab/results/search01/report.json", "sha256": sha256_hex(raw.replace(b"\r\n", b"\n")),
            "result_sha256": report["result_sha256"], "rows": report["rows_explore"], "batches": mde["batches"],
            "level": "two-sided 10% (the critical values of one-sided 5%)",
            "sharpe_per_ratio": cell(one, "mde_sharpe_simulated") / cell(one, "mde_beta_simulated"),
            "effective_tests": {(u["features"], u["variants"]): cell(u, "effective_tests") for u in mde["universes"]},
            "ratio": {(u["features"], u["variants"]): cell(u, "mde_beta_simulated") for u in mde["universes"]}}


def interpolate(grid, features, variants):
    """A value of SEARCH-01's table at a universe of `features` x `variants`: bilinear in the
    logarithms of the three quantities. Outside the measured grid the nearest edge is used, so
    nothing is extrapolated."""
    def bracket(xs, x):
        x = min(max(float(x), xs[0]), xs[-1])
        hi = next(i for i, g in enumerate(xs) if g >= x)
        lo = hi if xs[hi] == x else hi - 1
        return xs[lo], xs[hi], 0.0 if lo == hi else math.log(x / xs[lo]) / math.log(xs[hi] / xs[lo])
    (f0, f1, wf), (v0, v1, wv) = (bracket(sorted({k[i] for k in grid}), x) for i, x in ((0, features), (1, variants)))
    at = lambda f, v: math.log(grid[(f, v)])
    return math.exp((1 - wf) * ((1 - wv) * at(f0, v0) + wv * at(f0, v1)) + wf * ((1 - wv) * at(f1, v0) + wv * at(f1, v1)))


# -- the universes of a theme -------------------------------------------------------------------
def declaration(theme, tier):
    return {"space": S.SPACE, "id": f"theme_{theme}_{tier}", "generator": "mechanisms",
            "params": {"themes": [theme], "tier": tier}, "closed": False}


def universe(theme, tier, table):
    """A universe of the grammar with its size, its shape and the member named as prespecified."""
    space = declaration(theme, tier)
    info, members = S.describe(space), S.members(space)
    concepts = lambda n: tuple(sorted({f["concept"] for f in n["features"]}))
    derived = {c for c, v in T.CONCEPTS.items() if v["kind"] == "price" or (v["derive"] or {}).get("from") == "close"}
    features = len({concepts(n) for n in members})
    variants = len(members) / features
    first = members[0]
    return {
        "id": space["id"], "declaration": space, "sha256": info["sha256"], "members_sha256": info["members_sha256"],
        "size": info["size"], "unit": "exact structures, not independent tests",
        "features": features, "variants_per_feature": r4(variants),
        "shape": "features: distinct sets of concepts; variants: members per set (thresholds, horizons)",
        "effective_tests": r4(min(len(members), max(1.0, interpolate(table["effective_tests"], features, variants)))),
        "classes": dict(sorted(collections.Counter(n["target"]["class"] for n in members).items())),
        "horizons": {str(h): k for h, k in sorted(collections.Counter(n["target"]["horizon"] for n in members).items())},
        "no_valid_test_yet": {
            "price_derived": sum(any(c in derived for c in concepts(n)) for n in members),
            "return_responsive": sum(any(c in W.RESPONSIVE for c in concepts(n)) for n in members),
            "either": sum(any(c in derived or c in W.RESPONSIVE for c in concepts(n)) for n in members),
            "of": len(members),
            "source": "price or derived from close in the taxonomy; RESPONSIVE in lab.gen01a_worlds"},
        "prespecified_member": {"title": first["title"], "claim_id": G.claim_id(first),
                                "class": first["target"]["class"], "horizon": first["target"]["horizon"]}}


# -- detectable effects -------------------------------------------------------------------------
def critical(k):
    """One-sided 5% for one test; the maximum of k independent ones at a family-wise 5%."""
    return C.max_critical(k, C.ALPHA) if k > 1 else C.zq(C.ALPHA)


def timing(n, k, h, table, shape=(1, 1.0), design_effect=1.0):
    """Annualised timing Sharpe detected with 80% power in n bars, and what it means."""
    t = C.triage(n / C.DAYS, K=k, design_effect=design_effect, fwer=C.ALPHA)
    out = {"bars": n, "critical_z": r4(t["critical_z"]), "mde_timing_sharpe": r4(t["mde_sharpe"]),
           "class": t["class"], "power_at_timing_sharpe_1": r4(t["power_at_top_of_plausible_range"]),
           **{f"mde_gap_h{h}_on_{on}": r4(C.state_gap(t["mde_sharpe"], h, on)) for on in ON}}
    if design_effect != 1.0:                 # SEARCH-01 simulated its own worlds: no inflation to apply
        return out
    each = C.power(0.0, crit=t["critical_z"])                    # the level of one of the k tests
    batches = C.lab_batches(n)
    ratio = interpolate(table["ratio"], *shape) * math.sqrt(table["rows"] / n) \
        * C.ncp_needed(each, df=batches - 1) / C.ncp_needed(each, df=table["batches"] - 1)
    return {**out, "search01_daily_ratio": r4(ratio), "search01_batches": batches,
            "search01_sharpe_of_true_signal": r4(ratio * table["sharpe_per_ratio"])}


def volatility(n, k):
    """Ratio of volatilities between two states detected with 80% power from n daily returns."""
    need = C.ncp_needed(crit=critical(k))
    return {"bars": n, "critical_z": r4(critical(k)),
            **{f"mde_vol_ratio_on_{on}_kurtosis_{int(kurt)}": r4(math.exp(need / C.variance_ratio_ncp(math.e, n, on, kurt)))
               for on in ON for kurt in KURTOSIS}}


def decline(n, k, h):
    """Increase in P(a fall of DECLINE['depth'] within h bars) between flagged and other windows."""
    base, each = C.drawdown_probability(DECLINE["depth"], h), C.power(0.0, crit=critical(k))
    return {"bars": n, "horizon": h, "windows": n // h, "base_probability": r4(base),
            **{f"mde_probability_increase_on_{on}": r4(C.proportion_mde(n // h, on, base, alpha=each))
               for on in DECLINE["on"]}}


def episodes(n, h):
    """Independent episodes of a deep drawdown expected in n bars (driftless Gaussian walk at
    lab.conf01a.DAILY_VOL), per threshold of the taxonomy, and what they can show."""
    window = T.CONCEPTS["drawdown"]["derive"]["transforms"][0]["w"]
    rows = []
    for value in T.STATES["deep"]["ladder"]["v"]:
        expected = n / window * C.drawdown_probability(-math.log(1.0 + value), window)
        t = C.triage(n / C.DAYS, episodes=expected, fwer=C.ALPHA)
        rows.append({"bars": n, "threshold": value, "window": window, "expected_episodes": r4(expected),
                     "class": t["class"],
                     f"mde_excess_return_h{h}": r4(C.episode_mde(int(expected), h)) if expected >= 3 else None})
    return rows


def theme(name, table):
    """Everything about one theme: its universes, the tables that apply to it, and a verdict."""
    key = THEMES[name]
    us = [universe(key, tier, table) for tier in TIERS]
    core = us[0]
    h = core["prespecified_member"]["horizon"]
    classes = set().union(*(u["classes"] for u in us))
    de = C.regime_design_effect(h, REGIME["rho"], REGIME["length"], REGIME["stress"])
    cells = [("one prespecified member", 1, (1, 1.0))] + [
        (f"searched universe {u['id']}", u["effective_tests"], (u["features"], u["variants_per_feature"])) for u in us]
    out = {"theme": name, "taxonomy_theme": key, "label": LABEL, "universes": us, "tables": {}}
    if classes & set(RETURN):
        out["tables"]["timing_sharpe"] = {
            "label": LABEL, "kind": KIND, "horizon": h, "applies_to": sorted(classes & set(RETURN)),
            "rows": {what: [timing(n, k, h, table, shape) for n in BARS] for what, k, shape in cells}}
        out["tables"]["timing_sharpe_persistent_state"] = {
            "label": LABEL, "kind": KIND, "horizon": h, "assumption": {**REGIME, "design_effect": r4(de)},
            "rows": {what: [timing(n, k, h, table, shape, de) for n in BARS] for what, k, shape in cells}}
    if classes & set(RISK):
        out["tables"]["volatility_ratio"] = {
            "label": LABEL, "kind": KIND, "applies_to": sorted(classes & set(RISK)),
            "rows": {what: [volatility(n, k) for n in BARS] for what, k, _ in cells}}
        out["tables"]["decline_probability"] = {
            "label": LABEL, "kind": KIND, "assumption": DECLINE,
            "rows": {what: [decline(n, k, h) for n in BARS] for what, k, _ in cells}}
    if key == "deep_drawdown":
        out["tables"]["episodes"] = {"label": LABEL, "horizon": h, "min_episodes": C.TRIAGE["min_episodes"],
                                     "perfect_record_needs": C.binomial_min_episodes(),
                                     "rows": [row for n in BARS for row in episodes(n, h)]}
    out["verdict"] = verdict(out)
    return out


def verdict(t):
    """Whether a theme can be tested at a plausible effect, by one rule for every theme.

    Not testable: fewer independent episodes than lab.conf01a.TRIAGE['min_episodes'] at every
    length, or no cell that passes. A cell passes where lab.conf01a.triage calls it
    `confirmable` (80% power at a timing Sharpe of 1, the top of PLAN-01's planning range) or,
    for a risk target, where the detectable volatility ratio under heavy tails is at most
    VOL_RATIO. Best case only: nothing passes once the variance of a persistent state is
    allowed for and the theme has no risk target. The first length that passes is named.
    """
    tables, found = t["tables"], {}
    first = lambda rows, ok: next((r["bars"] for r in rows if ok(r)), None)
    if "episodes" in tables:
        most = max(r["expected_episodes"] for r in tables["episodes"]["rows"])
        if most < tables["episodes"]["min_episodes"]:
            return {"testable_at_a_plausible_effect": False, "best_case_only": False,
                    "return_targets_best_case_only": False, "label": LABEL,
                    "reason": f"at most {most:.1f} independent episodes are expected in {BARS[-1]} bars and "
                              f"{tables['episodes']['min_episodes']} are the least a test is run on; the timing "
                              "tables of the theme do not apply to a state this rare"}
    heavy = f"mde_vol_ratio_on_{ON[0]}_kurtosis_{int(KURTOSIS[1])}"
    for name, ok, said in (
            ("timing_sharpe", lambda r: r["class"] == "confirmable",
             "80% power at a timing Sharpe of 1, the top of the planning range"),
            ("timing_sharpe_persistent_state", lambda r: r["class"] == "confirmable",
             "the same with the variance of a persistent state"),
            ("volatility_ratio", lambda r: r[heavy] <= VOL_RATIO,
             f"a volatility ratio of {VOL_RATIO} under heavy tails, for the risk targets")):
        if name in tables:
            found[name] = {"criterion": said,
                           "first_bars": {what: first(rows, ok) for what, rows in tables[name]["rows"].items()}}
    passes = lambda name: name in found and any(v is not None for v in found[name]["first_bars"].values())
    able = passes("timing_sharpe") or passes("volatility_ratio")
    said = "; ".join(f"{x['criterion']}: " + ", ".join(
        f"{what} " + ("at no length" if n is None else f"from {n} bars") for what, n in x["first_bars"].items())
        for x in found.values())
    fragile = "timing_sharpe" in found and not passes("timing_sharpe_persistent_state")
    return {"testable_at_a_plausible_effect": able, "label": LABEL, "first_length": found, "reason": said,
            "best_case_only": able and fragile and not passes("volatility_ratio"),
            "return_targets_best_case_only": able and fragile}


def build():
    table = search01()
    plain = {**table, "effective_tests": {f"{f}x{v}": x for (f, v), x in sorted(table["effective_tests"].items())},
             "ratio": {f"{f}x{v}": x for (f, v), x in sorted(table["ratio"].items())}}
    return {"schema": SCHEMA, "task": TASK, "label": LABEL, "kind": KIND,
            "not": "not a measurement, not a simulation, not a statement about any market; no random draw",
            "code": code_sha256(), "taxonomy_sha256": T.vocabulary().sha256, "search01": plain,
            "bars": list(BARS), "power": C.POWER, "alpha": C.ALPHA, "daily_vol": C.DAILY_VOL,
            "plausible_timing_sharpe": list(C.TRIAGE["plausible_sharpe"]),
            "assumptions": {"on": list(ON), "kurtosis": list(KURTOSIS), "plausible_vol_ratio": VOL_RATIO,
                            "decline": DECLINE, "persistent_state": REGIME},
            "themes": [theme(name, table) for name in THEMES]}


# -- the document -------------------------------------------------------------------------------
def _row(cells):
    return "| " + " | ".join("n/a" if c is None else str(c) for c in cells) + " |"


def document(result):
    head = lambda *cols: [_row(cols), "|" + "---|" * len(cols)]
    s = result["search01"]
    out = ["# GEN-01C: detectable effect per owner theme (planning values)", "",
           f"**Every number in this file is a {LABEL}.** Nothing here is measured or simulated, no data is "
           "read, and nothing says anything about any market.", "",
           f"Kind of test assumed: {result['kind']}. Two-sided at 10% has the same critical values; how a "
           "declared direction is treated is STAT-03's decision.", "",
           f"Sources: `lab/conf01a.py` (imported) and SEARCH-01's size-effect table (`{s['file']}`, result "
           f"`{s['result_sha256'][:12]}`, {s['rows']} rows, {s['level']}). Daily volatility {result['daily_vol']}; "
           f"365 bars a year. Code `{result['code']['sha256'][:16]}`.", "",
           "Reading the tables:", "",
           "- *Timing Sharpe*: the annualised Sharpe ratio of the rule's own timing that an efficient test detects "
           f"with 80% power. PLAN-01's planning range is {result['plausible_timing_sharpe'][0]}-"
           f"{result['plausible_timing_sharpe'][1]}; `C` confirmable (80% power at 1.0), `P` pooled (20-80%), `D` "
           "descriptive (below 20%), the classes of `lab.conf01a.triage`.",
           "- *Gap*: the same effect as the difference in expected log return over the horizon between bars where the "
           f"state holds and the others, for a state that holds {ON[0]:.0%} / {ON[1]:.0%} of the time.",
           "- *SEARCH-01*: the annual Sharpe of the true signal that the lab's own reference rule needed in "
           "SEARCH-01's simulation, moved to the sample length by the square root of the rows and the degrees of "
           "freedom of the lab's batch rule. It is larger than the timing Sharpe because that rule is not an "
           "efficient test.",
           "- *Searched universe*: the critical value of the maximum of as many independent tests as SEARCH-01 "
           "measured effective tests for a universe of the same shape. The correlation between members of the "
           "grammar was not measured: an assumption.", ""]
    for t in result["themes"]:
        v = t["verdict"]
        out += [f"## {t['theme'].capitalize()} (`{t['taxonomy_theme']}`)", ""]
        out += head("Universe", "Size", "Features x variants", "Effective tests", "Targets", "Horizons",
                    "No valid test yet (price-derived or return-responsive)", "Hash")
        for u in t["universes"]:
            out.append(_row([f"`{u['id']}`", u["size"], f"{u['features']} x {u['variants_per_feature']:.1f}",
                             f"{u['effective_tests']:.1f}", ", ".join(f"{k} {n}" for k, n in u["classes"].items()),
                             ", ".join(f"{h}: {n}" for h, n in u["horizons"].items()),
                             f"{u['no_valid_test_yet']['either']} of {u['no_valid_test_yet']['of']}", f"`{u['sha256'][:12]}`"]))
        m = t["universes"][0]["prespecified_member"]
        out += ["", f"Prespecified member taken as the example: \"{m['title']}\" (`{m['claim_id'][:12]}`, {m['class']}, "
                f"{m['horizon']} bars).", ""]
        mark = ("NOT TESTABLE at a plausible effect size" if not v["testable_at_a_plausible_effect"] else
                "Testable at a plausible effect size in the best case only (no variance inflation, the top of the "
                "planning range)" if v["best_case_only"] else
                "Testable at a plausible effect size for its risk targets; its return targets in the best case only"
                if v["return_targets_best_case_only"] else "Testable at a plausible effect size")
        out += [f"**{mark}.** {v['reason'][0].upper()}{v['reason'][1:]}.", ""]
        for name in ("timing_sharpe", "timing_sharpe_persistent_state"):
            if name not in t["tables"]:
                continue
            tab = t["tables"][name]
            extra = "" if name == "timing_sharpe" else (
                f", persistent state (variance inflated {tab['assumption']['design_effect']} times: autocorrelation "
                f"{REGIME['rho']}, drift regimes of {REGIME['length']} bars, as in CONF-01A)")
            out += [f"Detectable timing Sharpe / gap over {tab['horizon']} bars at {ON[0]:.0%} and {ON[1]:.0%}"
                    + (" / SEARCH-01 Sharpe of the true signal" if name == "timing_sharpe" else "")
                    + f"{extra}. A {LABEL}.", ""]
            out += head("", *(f"{n} bars" for n in result["bars"]))
            gap = lambda r, on: r[f"mde_gap_h{tab['horizon']}_on_{on}"]
            for what, rows in tab["rows"].items():
                out.append(_row([what] + [
                    f"{r['mde_timing_sharpe']:.2f} {r['class'][0].upper()} / {gap(r, ON[0]):.3f}, {gap(r, ON[1]):.3f}"
                    + (f" / {r['search01_sharpe_of_true_signal']:.2f}" if "search01_sharpe_of_true_signal" in r else "")
                    for r in rows]))
            out.append("")
        if "volatility_ratio" in t["tables"]:
            out += [f"Detectable ratio of volatilities between two states, state on {ON[0]:.0%} of the time: Gaussian "
                    f"returns / kurtosis {int(KURTOSIS[1])}. Applies to the targets "
                    f"{', '.join(t['tables']['volatility_ratio']['applies_to'])}. A {LABEL}.", ""]
            out += head("", *(f"{n} bars" for n in result["bars"]))
            for what, rows in t["tables"]["volatility_ratio"]["rows"].items():
                out.append(_row([what] + [f"{r[f'mde_vol_ratio_on_{ON[0]}_kurtosis_3']:.2f} / "
                                          f"{r[f'mde_vol_ratio_on_{ON[0]}_kurtosis_9']:.2f}" for r in rows]))
            tab = t["tables"]["decline_probability"]
            one = next(iter(tab["rows"].values()))[0]
            out += ["", f"Detectable increase in the probability of a fall of {DECLINE['depth']:.0%} within "
                    f"{one['horizon']} bars (base {one['base_probability']:.2f}, non-overlapping windows), state on "
                    f"{DECLINE['on'][0]:.0%} / {DECLINE['on'][1]:.0%} of the windows; n/a: not detectable even at "
                    f"probability 1. A {LABEL}.", ""]
            out += head("", *(f"{n} bars" for n in result["bars"]))
            for what, rows in tab["rows"].items():
                out.append(_row([what] + [" / ".join("n/a" if r[f"mde_probability_increase_on_{on}"] is None
                                                     else f"{r[f'mde_probability_increase_on_{on}']:.2f}"
                                                     for on in DECLINE["on"]) for r in rows]))
            out.append("")
        if "episodes" in t["tables"]:
            tab = t["tables"]["episodes"]
            out += [f"Independent episodes expected (a driftless Gaussian walk; one window of the drawdown, "
                    f"{tab['rows'][0]['window']} bars, is one episode) / detectable mean excess return over "
                    f"{tab['horizon']} bars. A test is run on {tab['min_episodes']} episodes or more; a perfect record "
                    f"is significant from {tab['perfect_record_needs']}. A {LABEL}.", ""]
            out += head("Threshold", *(f"{n} bars" for n in result["bars"]))
            mde = f"mde_excess_return_h{tab['horizon']}"
            for value in sorted({r["threshold"] for r in tab["rows"]}):
                rows = [r for r in tab["rows"] if r["threshold"] == value]
                out.append(_row([f"drawdown < {value}"] + [
                    f"{r['expected_episodes']:.1f} / " + ("n/a" if r[mde] is None else f"{r[mde]:.2f}") for r in rows]))
            out.append("")
    return "\n".join(out) + "\n"


def files(result):
    return {"effects.json": json.dumps(result, indent=1, sort_keys=True, ensure_ascii=False) + "\n",
            "EFFECTS.md": document(result)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.gen01c_effects", description=__doc__.splitlines()[0])
    ap.add_argument("--build", metavar="DIR")
    ap.add_argument("--check", metavar="DIR")
    args = ap.parse_args(argv)
    if not (args.build or args.check):
        ap.print_help()
        return 0
    made = files(build())
    if args.build:
        Path(args.build).mkdir(parents=True, exist_ok=True)
        for name, text in made.items():
            (Path(args.build) / name).write_text(text, encoding="utf-8", newline="\n")
            print(Path(args.build) / name)
        return 0
    bad = [name for name, text in made.items()
           if not (Path(args.check) / name).is_file()
           or (Path(args.check) / name).read_text(encoding="utf-8").replace("\r\n", "\n") != text]
    print("effects match" if not bad else "effects differ: " + ", ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
