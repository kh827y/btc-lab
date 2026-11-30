"""STAT-04: admission layer. ICD-G validator, admissibility matrix, fail-closed lookups.

    python -m lab.stat04 --build <measurement files> --out <matrix> --assess <table>

The rules are declared in docs/lab/results/stat04/DESIGN.md (rules id below) and were committed
before any measurement was processed. This module implements them and decides nothing else: it
contains no test statistic, no classifier and no simulation. Synthetic study only; a matrix built
here is not evidence about a market, and no method is admitted by this task.

Section letters in comments (V, C, S, D, F, M, L) refer to DESIGN.md.
"""
import json
import math

from . import stat02 as _S02

RULES_ID = "btc-lab/stat04-rules/1"
SCHEMA = "btc-lab/measurement/1"
CLASSES = tuple(_S02.CLASSES)             # ICD-H: the classes a method may assign
USES = ("one_sided", "two_sided")

NOMINAL = 0.05                            # C: fixed by the assignment, never tuned here
BOUND = 0.075                             # limit of the Wilson upper bound of a 5% rate
BOUND_10 = 0.15                           # the same for the family rate at 10%
MEAN_T = 0.1
MIN_ELIGIBLE = 2000
REPORT_SEED_MIN = 50_000_000              # V9: seeds below are test and tuning seeds
OCTAVE = 2                                # D2 and the bands of F
MIN_WORLDS = 4                            # D6, F
QUARTERS = 4                              # F: share quantum

_TOP = ("schema", "method", "code_sha256", "protocol_commit", "namespace", "seed_block", "nominal",
        "single", "family")
_SINGLE = ("world", "true_null", "rule", "class_true", "class_assigned", "horizon", "bars", "tau", "seen",
           "eligible", "dropped", "upper", "lower", "two_sided", "sum_t", "sum_t2")
_FAMILY = ("world", "true_null", "family", "size", "horizon", "bars", "seen", "eligible", "any_false_05",
           "any_false_10", "any_true_05", "any_true_10", "admitted_members", "class_mix")
_FAMILY_OPTIONAL = ("tier_mix",)          # F / DESIGN 14.1: proposed, not part of ICD-G/1
_HEX = set("0123456789abcdef")
MAX_ERRORS = 50


# -- V: validation of ICD-G measurement files ---------------------------------------------------------
def strict_loads(raw):
    """One JSON value from UTF-8 bytes. Raises ValueError on a repeated key, a non-finite literal,
    bytes that are not UTF-8 or anything else that is not strict JSON (V1)."""
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError(f"repeated key {key!r}")
            out[key] = value
        return out

    def constant(name):
        raise ValueError(f"non-finite literal {name}")

    try:
        return json.loads(bytes(raw).decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)
    except RecursionError as e:                       # absurd nesting is malformed input, not a crash
        raise ValueError("nesting too deep") from e


def _int(x):
    return type(x) is int                             # V4: a boolean is not an integer


def _num(x):
    return type(x) in (int, float) and math.isfinite(x)


def _text(x):
    return type(x) is str and x != "" and x == x.strip()


def _hex(x, length):
    return type(x) is str and len(x) == length and set(x) <= _HEX


def _keys(obj, required, optional=()):
    """Errors for an object that must hold exactly `required` (and may hold `optional`)."""
    if type(obj) is not dict:
        return ["is not an object"]
    out = [f"missing key {k!r}" for k in required if k not in obj]
    return out + [f"unknown key {k!r}" for k in sorted(obj) if k not in required and k not in optional]


def _counts(obj, name, key_ok):
    """Errors for an object of label -> integer >= 0."""
    if type(obj) is not dict:
        return [f"{name} is not an object"]
    out = []
    for k in sorted(obj):
        if not key_ok(k):
            out.append(f"{name} has an invalid key {k!r}")
        if not _int(obj[k]) or obj[k] < 0:
            out.append(f"{name}[{k!r}] is not an integer >= 0")
    return out


def tier_label(x):
    """A tier label: a decimal integer string other than "0" (batch bars, or "-1" for no batches)."""
    if type(x) is not str or x in ("", "0", "-0"):
        return False
    body = x[1:] if x.startswith("-") else x
    return body.isascii() and body.isdigit() and not (len(body) > 1 and body.startswith("0"))


def _single_errors(r):
    errors = _keys(r, _SINGLE)
    if errors:
        return errors
    for k in ("world", "rule"):
        if not _text(r[k]):
            errors.append(f"{k} is not a non-empty string")
    if type(r["true_null"]) is not bool:
        errors.append("true_null is not a boolean")
    if r["class_assigned"] not in CLASSES or type(r["class_assigned"]) is not str:
        errors.append(f"class_assigned {r['class_assigned']!r} is not one of {list(CLASSES)}")
    if r["class_true"] is not None and (type(r["class_true"]) is not str or r["class_true"] not in CLASSES):
        errors.append(f"class_true {r['class_true']!r} is not null or one of {list(CLASSES)}")
    for k in ("horizon", "bars"):
        if not _int(r[k]) or r[k] < 1:
            errors.append(f"{k} is not an integer >= 1")
    if r["tau"] is not None and (not _num(r["tau"]) or r["tau"] <= 0):
        errors.append("tau is not null or a finite number > 0")
    for k in ("seen", "eligible", "upper", "lower", "two_sided"):
        if not _int(r[k]) or r[k] < 0:
            errors.append(f"{k} is not an integer >= 0")
    errors += _counts(r["dropped"], "dropped", _text)
    if not _num(r["sum_t"]):
        errors.append("sum_t is not a finite number")
    if not _num(r["sum_t2"]) or r["sum_t2"] < 0:
        errors.append("sum_t2 is not a finite number >= 0")
    if errors:
        return errors
    n = r["eligible"]
    if r["seen"] != n + sum(r["dropped"].values()):
        errors.append("seen is not eligible plus the sum of dropped")
    for k in ("upper", "lower", "two_sided"):
        if r[k] > n:
            errors.append(f"{k} exceeds eligible")
    if n == 0 and (r["sum_t"] != 0 or r["sum_t2"] != 0):
        errors.append("sum_t and sum_t2 must be 0 without eligible simulations")
    if float(r["sum_t"]) ** 2 > n * float(r["sum_t2"]) * (1 + 1e-9) + 1e-9:
        errors.append("sum_t squared exceeds eligible times sum_t2")
    return errors


def _family_errors(r):
    errors = _keys(r, _FAMILY, _FAMILY_OPTIONAL)
    if errors:
        return errors
    for k in ("world", "family"):
        if not _text(r[k]):
            errors.append(f"{k} is not a non-empty string")
    if type(r["true_null"]) is not bool:
        errors.append("true_null is not a boolean")
    for k in ("size", "horizon", "bars"):
        if not _int(r[k]) or r[k] < 1:
            errors.append(f"{k} is not an integer >= 1")
    for k in ("seen", "eligible", "any_false_05", "any_false_10", "any_true_05", "any_true_10",
              "admitted_members"):
        if not _int(r[k]) or r[k] < 0:
            errors.append(f"{k} is not an integer >= 0")
    errors += _counts(r["class_mix"], "class_mix", lambda k: k in CLASSES)
    if "tier_mix" in r:
        errors += _counts(r["tier_mix"], "tier_mix", tier_label)
    if errors:
        return errors
    n = r["eligible"]
    if n > r["seen"]:
        errors.append("eligible exceeds seen")
    for lo, hi in (("any_false_05", "any_false_10"), ("any_true_05", "any_true_10")):
        if not r[lo] <= r[hi] <= n:
            errors.append(f"{lo} <= {hi} <= eligible does not hold")
    if r["admitted_members"] > n * r["size"]:
        errors.append("admitted_members exceeds eligible times size")
    if sum(r["class_mix"].values()) != r["size"]:
        errors.append("class_mix does not sum to size")
    if "tier_mix" in r and sum(r["tier_mix"].values()) > r["size"]:
        errors.append("tier_mix sums to more than size")
    if r["true_null"] and (r["any_true_05"] or r["any_true_10"]):
        errors.append("a true-null family cannot promote a true member")
    return errors


def _mix_key(mix):
    return None if mix is None else tuple(sorted(mix.items()))


def validate_measurement(doc):
    """Errors of one parsed ICD-G document under V2-V7; an empty list means valid."""
    errors = _keys(doc, _TOP)
    if errors:
        return [f"file: {e}" for e in errors]
    if doc["schema"] != SCHEMA or type(doc["schema"]) is not str:
        errors.append(f"file: schema is not {SCHEMA!r}")
    if not _text(doc["method"]) or len(doc["method"]) > 200:
        errors.append("file: method is not a non-empty trimmed string of at most 200 characters")
    if not _hex(doc["code_sha256"], 64):
        errors.append("file: code_sha256 is not 64 lower-case hexadecimal characters")
    if not _hex(doc["protocol_commit"], 40):
        errors.append("file: protocol_commit is not a full 40-character lower-case commit id")
    if not _int(doc["namespace"]) or doc["namespace"] < 0:
        errors.append("file: namespace is not an integer >= 0")
    block = doc["seed_block"]
    if type(block) is not list or len(block) != 2 or not all(_int(x) for x in block) \
            or not 0 <= block[0] <= block[1]:
        errors.append("file: seed_block is not [first, last] with 0 <= first <= last")
    if type(doc["nominal"]) is not float or doc["nominal"] != NOMINAL:
        errors.append(f"file: nominal is not {NOMINAL}")
    for name, check in (("single", _single_errors), ("family", _family_errors)):
        if type(doc[name]) is not list:
            errors.append(f"file: {name} is not a list")
            continue
        seen = {}
        for i, r in enumerate(doc[name]):
            found = check(r)
            errors += [f"{name}[{i}]: {e}" for e in found]
            if found:
                continue
            key = (r["world"], r["rule"], r["horizon"], r["bars"], r["class_assigned"]) if name == "single" \
                else (r["world"], r["family"], r["size"], r["horizon"], r["bars"], _mix_key(r["class_mix"]),
                      _mix_key(r.get("tier_mix")))
            if key in seen:
                errors.append(f"{name}[{i}]: repeats the key of {name}[{seen[key]}]")      # V7
            seen.setdefault(key, i)
    return errors


def parse_measurement(raw):
    """(document, errors) for the bytes of one file. The document is None unless the file is valid."""
    try:
        doc = strict_loads(raw)
    except (ValueError, TypeError) as e:              # UnicodeDecodeError and JSONDecodeError are ValueErrors
        return None, [f"file: not strict UTF-8 JSON ({type(e).__name__}: {str(e)[:120]})"]
    errors = validate_measurement(doc)
    if len(errors) > MAX_ERRORS:
        errors = errors[:MAX_ERRORS] + [f"file: {len(errors) - MAX_ERRORS} further errors"]
    return (None, errors) if errors else (doc, [])
