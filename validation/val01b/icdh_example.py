"""A minimal ICD-H module (COMMON.md section 5), used by the tests of the harness and as an example
of what `run.py --system <dotted module> --matrix <file>` expects from a later candidate.

It is the STAT-02 statistic behind the call shapes of the interface: it reports runtime eligibility
and the raw coordinates of a trial, never reads an admissibility matrix and never declares a trial
admitted. Validated admission is the lookup the harness applies. Nothing here is a method proposal.
"""
from lab import inference as I
from lab import stat02 as S
from lab import stat02_engine as S2

METHOD_ID = "val01b-icdh-example/1(lab.stat02_engine)"


def classify(n, series, raw=None):
    return S.classify(n, series, raw)


def single_test(n, ds, series, matrix=None):
    out = S2.single_test(n, ds, series, {})              # an empty matrix: the method admits nothing itself
    tr = I.Trial(n, series)
    return {"class": out["class"], "method": out["method"], "t": out["t"], "p_two": out["p_two"],
            "p_upper": out["p_upper"], "p_lower": out["p_lower"], "eligible": out["eligible"],
            "coords": {"horizon": n["target"]["horizon"], "bars": (tr.hi - tr.lo) if tr.rows else 0,
                       "tau": out["tau"]},
            "reasons": [r for r in out["reasons"]["one_sided"] if not r.startswith("admission:")]}


def family_evaluation(specs, series, ds, reps, seed, sides=None):
    return S2.family_evaluation(specs, series, ds, reps, seed, sides)
