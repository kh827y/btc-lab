"""The decision rule of VAL-01B, and the script that applies it to a committed result file.

    python validation/val01b/decide.py validation/val01b/crosscheck.json
    python validation/val01b/decide.py validation/val01b/result.json

Every status is a function of counts that are in the file: the script recomputes each one and
fails if the file disagrees. Nothing here looks at a simulation; PROTOCOL.md quotes these rules.
"""
import json
import math
import sys

from scipy import stats

THRESHOLD = 1.5              # a failure is an error rate above 1.5 x nominal (PLAN-01, VAL-01)
MIN_SIMS = 2000              # usable simulations a decision needs
STATUSES = ("breaks_admitted", "refused", "holds", "inconclusive", "not_applicable")
# Failure classes that concern something outside the inference layer (assignment, Part A).
NOT_APPLICABLE = {
    "post_hoc_family": "the family is declared after looking: no test of a declared family can see it; "
                       "open for the ledger and family-guard tasks",
    "plugins": "selection on the full sample inside a fitted signal passes the engine's truncation test; "
               "open for the plugin and causality-check tasks",
    "pipeline": "exploration and reserve end to end (engine orchestration); its parts are judged by the "
                "family and reserve records; open for the engine and governance tasks",
}
SINGLE = {"favourable_5": ("up", "one_sided", 0.05), "unfavourable_5": ("lo", "one_sided", 0.05),
          "two_sided_5": ("two", "two_sided", 0.05)}
FAMILY = {"any_at_0_05": ("05", 0.05), "any_at_0_10": ("10", 0.10), "promoted_e2": ("pro", 0.10)}
TIERS = ("computed", "eligible", "admitted")


def wilson(k, n, alpha=0.05):
    """Two-sided Wilson interval of a binomial proportion at level 1 - alpha."""
    if n <= 0:
        return 0.0, 1.0
    z = float(stats.norm.ppf(1.0 - alpha / 2.0))
    p, den = k / n, 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def verdict(k, n, nominal, alpha=0.05):
    """FAIL: at least MIN_SIMS simulations and the interval lies above 1.5 x nominal. clear: at least
    MIN_SIMS and the upper bound is at or below it. Otherwise inconclusive."""
    lo, hi = wilson(k, n, alpha)
    limit = THRESHOLD * nominal
    if n >= MIN_SIMS and lo > limit:
        return "FAIL"
    if n >= MIN_SIMS and hi <= limit:
        return "clear"
    return "inconclusive"


def rate(k, n, nominal=None, alpha=0.05):
    """A rate with its count, simulation count, 95% Wilson interval and verdict against the bound."""
    k, n = int(k), int(n)
    lo, hi = wilson(k, n, alpha)
    out = {"k": k, "n": n, "rate": round(k / n, 5) if n else None, "ci95": [round(lo, 5), round(hi, 5)]}
    if nominal is not None:
        out["verdict"] = verdict(k, n, nominal, alpha)
    return out


def status(record_class, admission_mode, k, n, nominal):
    """Exactly one status of a (failure world, system) pair.

    `k` of `n`: events among the simulations in which the system admitted the trial. Admission is
    validated admission (the matrix lookup) for an ICD-H system. The reference core B1 has no
    admission at all, so every trial it judges counts as admitted: it is the positive control of
    the harness, not an input of gate G1. A system with runtime eligibility and no validated
    admission (I1) is `refused` whatever its eligible path does; that path is reported beside it.
    """
    if record_class in NOT_APPLICABLE:
        return "not_applicable"
    if admission_mode == "eligibility" or n == 0:
        return "refused"
    return {"FAIL": "breaks_admitted", "clear": "holds", "inconclusive": "inconclusive"}[verdict(k, n, nominal)]


def bonferroni(k, n, nominal, cells):
    """Lower Wilson bound at level 1 - 0.05 / cells and whether it still exceeds 1.5 x nominal."""
    lo, _ = wilson(k, n, 0.05 / max(1, cells))
    return round(lo, 5), bool(n >= MIN_SIMS and lo > THRESHOLD * nominal)


def two_proportions(k1, n1, k0, n0):
    """z of the difference of two independent rates (pooled variance); 0 when undefined."""
    if not n1 or not n0:
        return 0.0
    p = (k1 + k0) / (n1 + n0)
    var = p * (1.0 - p) * (1.0 / n1 + 1.0 / n0)
    return (k1 / n1 - k0 / n0) / math.sqrt(var) if var > 0 else 0.0


def check(doc):
    """Recompute every status and verdict of a result document. Returns the list of disagreements."""
    bad = []
    for r in doc.get("records", []):
        t = r["tiers"]["admitted"]
        want = status(r["class"], r["admission"]["mode"], t["k"], t["n"], r["nominal"])
        if r["status"] != want:
            bad.append(f"{r['id']} [{r['system']}]: file says {r['status']}, rule says {want}")
        for name in TIERS:
            t = r["tiers"][name]
            if t.get("verdict") != verdict(t["k"], t["n"], r["nominal"]):
                bad.append(f"{r['id']} [{r['system']}] tier {name}: verdict differs")
    return bad


def main(argv=None):
    path = (argv or sys.argv[1:])[0]
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    bad = check(doc)
    by = {}
    for r in doc.get("records", []):
        by.setdefault(r["system"], {}).setdefault(r["status"], 0)
        by[r["system"]][r["status"]] += 1
    for system, counts in sorted(by.items()):
        print(system, " ".join(f"{k}={counts.get(k, 0)}" for k in STATUSES))
    print(f"{len(doc.get('records', []))} records, {len(bad)} disagreements with the committed rule")
    for line in bad[:20]:
        print("  " + line)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
