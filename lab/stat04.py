"""STAT-04: admission layer. ICD-G validator, admissibility matrix, fail-closed lookups.

    python -m lab.stat04 --build <measurement files> --out <matrix> --assess <table>

The rules are declared in docs/lab/results/stat04/DESIGN.md (rules id below) and were committed
before any measurement was processed. This module implements them and decides nothing else: it
contains no test statistic, no classifier and no simulation. Synthetic study only; a matrix built
here is not evidence about a market, and no method is admitted by this task.

Section letters in comments (V, C, S, D, F, M, L) refer to DESIGN.md.
"""
import argparse
import copy
import functools
import glob
import json
import math
import numbers
import sys
from pathlib import Path

from . import evaluate as E
from . import stat02 as _S02
from .canonical import digest, sha256_hex

RULES_ID = "btc-lab/stat04-rules/1"
FORMAT = "btc-lab/stat04-admissibility/1"
SCHEMA = "btc-lab/measurement/1"
LEVEL = 0.95                              # two-sided Wilson interval of every rate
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
MAX_REASONS = 20                          # blockers named in one refusal; the rest are counted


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


# -- C: criteria (the numbers of the assignment) ------------------------------------------------------
@functools.lru_cache(maxsize=None)
def wilson(k, n):
    """Two-sided 95% Wilson interval of k in n (lab.evaluate.wilson)."""
    return E.wilson(int(k), int(n), LEVEL)


def _passes(k, n, bound):
    return wilson(k, n)[1] <= bound


def _refutes(k, n, bound):
    """C4: a failure is demonstrated when even the lower bound exceeds the limit."""
    return n > 0 and wilson(k, n)[0] > bound


# -- S: treatment of the simulations of a single-test design -----------------------------------------
def _own_single(p):
    """S2: own verdict of a null record per use: validated | failed | short."""
    n = p["eligible"]
    if n >= MIN_ELIGIBLE:
        one = _passes(p["upper"], n, BOUND) and _passes(p["lower"], n, BOUND) and abs(p["sum_t"] / n) <= MEAN_T
        two = _passes(p["two_sided"], n, BOUND)
        return {"one_sided": "validated" if one else "failed", "two_sided": "validated" if two else "failed"}
    one = _refutes(p["upper"], n, BOUND) or _refutes(p["lower"], n, BOUND)
    return {"one_sided": "failed" if one else "short",
            "two_sided": "failed" if _refutes(p["two_sided"], n, BOUND) else "short"}


def _pool(members):
    """S3: pooled verdict of a design per use: validated | failed | incomplete. The pool counts every
    eligible simulation of the design once and the rejections of the records that did not fail alone."""
    n = sum(p["eligible"] for p in members)
    out = {"eligible": n}
    for use, counts in (("one_sided", ("upper", "lower")), ("two_sided", ("two_sided",))):
        if n < MIN_ELIGIBLE:
            out[use] = "incomplete"
            continue
        live = [p for p in members if p["own"][use] != "failed"]
        out[use] = "validated" if all(_passes(sum(p[k] for p in live), n, BOUND) for k in counts) else "failed"
    return out


def _contribution(own, pool):
    """S4."""
    if own == "failed" or pool == "failed":
        return "failed"
    if pool == "incomplete":
        return "incomplete"
    return "validated" if own == "validated" else "minority"


def _judge_points(points):
    """Fill `own`, `pool` and `contribution` of every point from its counts (S1-S4). A record that is
    not a null measures power and gets none of them."""
    designs = {}
    for p in points:
        p["own"] = p["pool"] = p["contribution"] = None
        if p["true_null"]:
            p["own"] = _own_single(p)
            designs.setdefault((p["input"], p["world"], p["rule"], p["horizon"], p["bars"]), []).append(p)
    for members in designs.values():
        pool = _pool(members)
        for p in members:
            p["pool"] = dict(pool)
            p["contribution"] = {use: _contribution(p["own"][use], pool[use]) for use in USES}
    return points


# -- D: single-test domain ----------------------------------------------------------------------------
def _within(a, b):
    """D2: within one octave, bounds included."""
    return a <= OCTAVE * b and b <= OCTAVE * a


def _single_index(points):
    index = {}
    for p in points:
        if p["contribution"] is not None:
            index.setdefault((p["class"], p["horizon"], p["tau"] is not None), []).append(p)
    return index


def _decide_single(index, protocol, cls, use, horizon, bars, tau):
    """D1-D6 for one trial: (admitted, cell, relied_on, reasons)."""
    near = [p for p in index.get((cls, horizon, tau is not None), ())
            if _within(p["bars"], bars) and (tau is None or _within(p["tau"], tau))]
    blockers = [p for p in near if p["contribution"][use] in ("failed", "incomplete")]
    supporters = [p for p in near if p["contribution"][use] == "validated" and p["protocol"] == protocol
                  and p["reporting"]]
    reasons = [f"blocked: {p['id']} ({p['world']}/{p['rule']}, bars {p['bars']}, tau {p['tau']}) is "
               f"{p['contribution'][use]} for {use}" for p in blockers[:MAX_REASONS]]
    if len(blockers) > MAX_REASONS:
        reasons.append(f"blocked: {len(blockers) - MAX_REASONS} further measurements within one octave")
    if not supporters:
        reasons.append(f"no_support: no validated measurement of class {cls}, horizon {horizon} and use {use} "
                       "within one octave")
    else:
        for b_low in (True, False):                     # D5: every combination of sides
            for t_low in ((True, False) if tau is not None else (None,)):
                if not any((p["bars"] <= bars if b_low else p["bars"] >= bars)
                           and (t_low is None or (p["tau"] <= tau if t_low else p["tau"] >= tau))
                           for p in supporters):
                    side = f"bars {'<=' if b_low else '>='} {bars}"
                    if t_low is not None:
                        side += f" and tau {'<=' if t_low else '>='} {tau}"
                    reasons.append(f"not_bracketed: no validated measurement with {side} within one octave")
        worlds = len({p["world"] for p in supporters})
        if worlds < MIN_WORLDS:
            reasons.append(f"too_few_worlds: validated measurements from {worlds} worlds, {MIN_WORLDS} are required")
    cell = {"class": cls, "horizon": horizon, "bars": [-(-bars // OCTAVE), bars * OCTAVE],
            "tau": None if tau is None else [tau / OCTAVE, tau * OCTAVE]}
    return not reasons, cell, ([] if reasons else sorted(p["id"] for p in supporters)), reasons


def _codes(reasons):
    return "+".join(sorted({r.split(":")[0] for r in reasons}))


def _single_cells(points, protocols):
    """M2: the lookup evaluated at every measured coordinate, per protocol commit."""
    index = _single_index(points)
    coords = sorted({(CLASSES.index(p["class"]), p["horizon"], p["bars"], -1.0 if p["tau"] is None else p["tau"])
                     for p in points if p["contribution"] is not None})
    out = {}
    for protocol in protocols:
        rows = []
        for ci, horizon, bars, t in coords:
            tau = None if t < 0 else t
            row = {"class": CLASSES[ci], "horizon": horizon, "bars": bars, "tau": tau}
            for use in USES:
                ok, _, _, reasons = _decide_single(index, protocol, CLASSES[ci], use, horizon, bars, tau)
                row[use] = "validated" if ok else "refused:" + _codes(reasons)
            rows.append(row)
        out[protocol] = rows
    return out


# -- F: family domain ---------------------------------------------------------------------------------
def _band(x):
    """Octave band of a positive integer: [2^k, 2^(k+1))."""
    return x.bit_length() - 1


def _quarter(part, whole):
    """0 for nothing, else the quarter of the share part / whole, 1 to 4, in integer arithmetic."""
    return 0 if part <= 0 else min(QUARTERS, -(-QUARTERS * part // whole))


def family_pattern(size, horizon, bars, class_mix, tier_mix, admitted, admitted_of):
    """F 6.1: the cell coordinates of a family. None marks a coordinate that is unknown."""
    tiers = None
    if tier_mix is not None:
        named = sorted(((k, v) for k, v in tier_mix.items() if v > 0), key=lambda kv: int(kv[0]))
        parts = [(k, _quarter(v, size)) for k, v in named]
        rest = size - sum(v for _, v in named)
        if rest > 0:
            parts.append(("none", _quarter(rest, size)))
        tiers = ",".join(f"{k}:{q}" for k, q in parts)
    return {"horizon": horizon, "bars": _band(bars), "size": _band(size),
            "classes": ".".join(str(_quarter(class_mix.get(c, 0), size)) for c in CLASSES),
            "tiers": tiers, "admitted": None if admitted_of <= 0 else _quarter(admitted, admitted_of)}


def family_key(pattern):
    def show(x):
        return "?" if x is None else x
    return (f"h{pattern['horizon']}|b{pattern['bars']}|n{pattern['size']}|c{pattern['classes']}"
            f"|t{show(pattern['tiers'])}|a{show(pattern['admitted'])}")


def _family_verdict(r):
    """F 6.2: validated | failed | incomplete, or `none` for a record that has no effect."""
    n = r["eligible"]
    if n >= MIN_ELIGIBLE:
        verdict = "validated" if _passes(r["any_false_05"], n, BOUND) and _passes(r["any_false_10"], n, BOUND_10) \
            else "failed"
    else:
        verdict = "failed" if _refutes(r["any_false_05"], n, BOUND) or _refutes(r["any_false_10"], n, BOUND_10) \
            else "incomplete"
    return verdict if r["true_null"] or verdict == "failed" else "none"


def _judge_family(records):
    for r in records:
        r["pattern"] = family_pattern(r["size"], r["horizon"], r["bars"], r["class_mix"], r["tier_mix"],
                                      r["admitted_members"], r["eligible"] * r["size"])
        r["cell"] = family_key(r["pattern"])
        r["verdict"] = _family_verdict(r)
    return records


def _decide_family(records, protocol, pattern):
    """F 6.3 for one family cell: (admitted, relied_on, reasons). An unknown coordinate of a record
    matches every cell when the record blocks, and no cell when it would support."""
    near = [r for r in records if all(r["pattern"][k] is None or r["pattern"][k] == pattern[k] for k in pattern)]
    blockers = [r for r in near if r["verdict"] in ("failed", "incomplete")]
    known = [r for r in near if r["verdict"] == "validated" and None not in r["pattern"].values()]
    supporters = [r for r in known if r["protocol"] == protocol and r["reporting"]]
    reasons = [f"blocked: {r['id']} ({r['world']}/{r['family']}) is {r['verdict']} for the family criterion"
               for r in blockers[:MAX_REASONS]]
    if len(blockers) > MAX_REASONS:
        reasons.append(f"blocked: {len(blockers) - MAX_REASONS} further family measurements in this cell")
    if not supporters:
        reasons.append("no_support: no validated family measurement in this cell")
        untiered = sum(1 for r in near if r["verdict"] == "validated" and r["pattern"]["tiers"] is None)
        if untiered:
            reasons.append(f"family_tier_not_measured: {untiered} passing family measurements carry no tier_mix "
                           "and cannot support a cell")
    else:
        worlds = len({r["world"] for r in supporters})
        if worlds < MIN_WORLDS:
            reasons.append(f"too_few_worlds: validated family measurements from {worlds} worlds, {MIN_WORLDS} "
                           "are required")
    return not reasons, ([] if reasons else sorted(r["id"] for r in supporters)), reasons


def _family_cells(records, protocols):
    patterns = {}
    for r in records:
        if None not in r["pattern"].values():
            patterns[r["cell"]] = r["pattern"]
    out = {}
    for protocol in protocols:
        out[protocol] = {}
        for key in sorted(patterns):
            ok, relied, reasons = _decide_family(records, protocol, patterns[key])
            out[protocol][key] = {"status": "validated" if ok else "refused:" + _codes(reasons),
                                  "relied_on": relied}
    return out


# -- M: the matrix ------------------------------------------------------------------------------------
def rules():
    return {"id": RULES_ID, "schema": SCHEMA, "classes": list(CLASSES), "uses": list(USES), "nominal": NOMINAL,
            "level": LEVEL, "bound": BOUND, "bound_10": BOUND_10, "mean_t": MEAN_T, "min_eligible": MIN_ELIGIBLE,
            "report_seed_min": REPORT_SEED_MIN, "octave": OCTAVE, "min_worlds": MIN_WORLDS, "quarters": QUARTERS}


@functools.lru_cache(maxsize=None)
def builder_sha256():
    """SHA-256 of this file with LF line ends; None if the source cannot be read (then nothing is usable)."""
    try:
        return sha256_hex(Path(__file__).read_bytes().replace(b"\r\n", b"\n"))
    except OSError:
        return None


def _derived(points, records, protocols):
    """Everything in a matrix that follows from the stored counts: judged points and records, cells."""
    points, records = _judge_points(copy.deepcopy(points)), _judge_family(copy.deepcopy(records))
    return points, records, {"single": _single_cells(points, protocols), "family": _family_cells(records, protocols)}


def build(files, unreadable=0):
    """The admissibility matrix (a JSON-safe dict) from the contents of measurement files.

    A function of the set of contents and of the rules only (M1): files are ordered by the SHA-256 of
    their bytes. Any invalid input voids the build (V): the result then has `status: "void"`, the
    errors and no evidence. `unreadable` counts inputs whose bytes could not be read at all."""
    entries = sorted((sha256_hex(bytes(raw)), bytes(raw)) for raw in files)
    errors = ["build: no measurement file"] if not entries and not unreadable else []
    errors += ["build: a measurement file could not be read"] * int(unreadable)
    if builder_sha256() is None:
        errors.append("build: the source of lab/stat04.py cannot be read, so the builder has no hash")
    docs, inputs = [], []
    for i, (sha, raw) in enumerate(entries):
        doc, found = parse_measurement(raw)
        errors += [f"input {sha[:12]}: {e}" for e in found]
        if i and entries[i - 1][0] == sha:
            errors.append(f"input {sha[:12]}: the same file is given twice")
        docs.append(doc)
        inputs.append({"sha256": sha, "bytes": len(raw), "valid": doc is not None})
        if doc is not None:
            inputs[-1].update(namespace=doc["namespace"], seed_block=list(doc["seed_block"]),
                              protocol_commit=doc["protocol_commit"], single=len(doc["single"]),
                              family=len(doc["family"]), reporting=doc["seed_block"][0] >= REPORT_SEED_MIN)
    good = [(i, d) for i, d in enumerate(docs) if d is not None]
    for field in ("method", "code_sha256"):
        if len({d[field] for _, d in good}) > 1:
            errors.append(f"build: the files disagree on {field}")
    for n, (i, a) in enumerate(good):                  # V8: one seed is one simulation
        for j, b in good[:n]:
            if a["namespace"] == b["namespace"] and a["seed_block"][0] <= b["seed_block"][1] \
                    and b["seed_block"][0] <= a["seed_block"][1]:
                errors.append(f"build: inputs {entries[j][0][:12]} and {entries[i][0][:12]} share seeds of "
                              f"namespace {a['namespace']}")
    body = {"format": FORMAT, "rules": rules(), "builder": {"module": "lab/stat04.py", "sha256": builder_sha256()},
            "inputs": inputs}
    if errors:
        body.update(status="void", errors=errors, binding=None, single={"points": []}, family={"records": []},
                    cells={"single": {}, "family": {}})
    else:
        points, records = [], []
        for f, doc in enumerate(docs):
            head = {"input": f, "protocol": doc["protocol_commit"], "reporting": inputs[f]["reporting"]}
            for i, r in enumerate(doc["single"]):
                points.append({"id": f"{f}:s{i}", "record": i, **head, "world": r["world"], "rule": r["rule"],
                               "class": r["class_assigned"], "class_true": r["class_true"],
                               "true_null": r["true_null"], "horizon": r["horizon"], "bars": r["bars"],
                               "tau": None if r["tau"] is None else float(r["tau"]), "seen": r["seen"],
                               "eligible": r["eligible"], "dropped": dict(r["dropped"]), "upper": r["upper"],
                               "lower": r["lower"], "two_sided": r["two_sided"], "sum_t": float(r["sum_t"]),
                               "sum_t2": float(r["sum_t2"])})
            for i, r in enumerate(doc["family"]):
                records.append({"id": f"{f}:f{i}", "record": i, **head,
                                **{k: (dict(r[k]) if k == "class_mix" else r[k]) for k in _FAMILY},
                                "tier_mix": dict(r["tier_mix"]) if "tier_mix" in r else None})
        protocols = sorted({d["protocol_commit"] for d in docs})
        points, records, cells = _derived(points, records, protocols)
        body.update(status="built", errors=[],
                    binding={"method": docs[0]["method"], "code_sha256": docs[0]["code_sha256"],
                             "protocol_commits": protocols},
                    single={"points": points}, family={"records": records}, cells=cells)
    body["sha256"] = digest(body)
    return body


def dump_matrix(matrix):
    """The bytes of a matrix file (M3): sorted keys, LF line ends."""
    return (json.dumps(matrix, indent=1, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def _verify(data):
    """M4: the reasons a parsed matrix is not usable; an empty list means usable."""
    if type(data) is not dict or data.get("format") != FORMAT:
        return [f"matrix_malformed: not a matrix of format {FORMAT}"]
    try:
        content = digest({k: v for k, v in data.items() if k != "sha256"})
    except (TypeError, ValueError, RecursionError):
        return ["matrix_malformed: the matrix is not canonical JSON"]
    if data.get("sha256") != content:
        return ["matrix_edited: the sha256 of the matrix does not match its content"]
    if data.get("rules") != rules():
        return [f"stale_rules: the matrix was not built under {RULES_ID} with the present constants"]
    builder = data.get("builder")
    if builder_sha256() is None or type(builder) is not dict or builder.get("sha256") != builder_sha256():
        return ["stale_builder: the matrix was built by another version of lab/stat04.py"]
    if data.get("status") != "built":
        shown = "; ".join(str(e) for e in list(data.get("errors") or [])[:3])
        return [f"matrix_void: the build was void ({shown})"]
    try:
        binding = data["binding"]
        protocols = list(binding["protocol_commits"])
        ok = type(binding["method"]) is str and type(binding["code_sha256"]) is str and bool(protocols) \
            and (data["single"]["points"], data["family"]["records"], data["cells"]) == \
            _derived(data["single"]["points"], data["family"]["records"], protocols)
    except Exception:                                  # any shape this code did not write
        ok = False
    return [] if ok else ["matrix_edited: the verdicts of the matrix do not follow from its stored counts"]


class Matrix:
    """A matrix as the lookups read it: verified once on loading, then never consulted as a dict again.
    One that is not usable keeps its reasons and admits nothing."""

    def __init__(self, data, reasons):
        self.reasons = list(reasons)
        self.usable = not self.reasons
        self.sha256 = data.get("sha256") if type(data) is dict and type(data.get("sha256")) is str else None
        self.method = self.code_sha256 = None
        self.protocols, self._single, self._family = (), {}, []
        if self.usable:
            self.method, self.code_sha256 = data["binding"]["method"], data["binding"]["code_sha256"]
            self.protocols = tuple(data["binding"]["protocol_commits"])
            self._single = _single_index(copy.deepcopy(data["single"]["points"]))
            self._family = copy.deepcopy(data["family"]["records"])


def load_matrix(source):
    """A `Matrix` from a path, the bytes of a file, a parsed dict, or None. Never raises: whatever is
    absent, unreadable, malformed, void, edited or stale becomes a matrix that admits nothing (M4)."""
    if isinstance(source, Matrix):
        return source
    if source is None:
        return Matrix(None, ["matrix_absent: no matrix was given"])
    if isinstance(source, (str, Path)):
        try:
            source = Path(source).read_bytes()
        except (OSError, ValueError) as e:
            return Matrix(None, [f"matrix_absent: the matrix file cannot be read ({type(e).__name__})"])
    if isinstance(source, (bytes, bytearray)):
        try:
            data = strict_loads(source)
        except (ValueError, TypeError):
            return Matrix(None, ["matrix_malformed: the matrix file is not strict UTF-8 JSON"])
    elif type(source) is dict:
        try:
            data = copy.deepcopy(source)
        except Exception:
            return Matrix(None, ["matrix_malformed: the matrix cannot be copied"])
    else:
        return Matrix(None, [f"matrix_malformed: a matrix cannot be read from {type(source).__name__}"])
    try:
        return Matrix(data, _verify(data))
    except Exception as e:                             # fail closed on anything unforeseen
        return Matrix(None, [f"matrix_malformed: {type(e).__name__} while verifying the matrix"])


# -- L: lookups ---------------------------------------------------------------------------------------
def _echo(x):
    """JSON-safe echo of a caller's argument."""
    if x is None or type(x) in (bool, int, str) or (type(x) is float and math.isfinite(x)):
        return x
    if type(x) is dict:
        return {str(k): _echo(v) for k, v in x.items()}
    if type(x) in (list, tuple):
        return [_echo(v) for v in x]
    return repr(x)[:80]


def _integer(x):
    """A positive integer from an int or a numpy integer; None for anything else, a boolean included."""
    if isinstance(x, numbers.Integral) and not isinstance(x, bool) and int(x) >= 1:
        return int(x)
    return None


def _positive(x):
    if isinstance(x, numbers.Real) and not isinstance(x, bool) and math.isfinite(float(x)) and float(x) > 0:
        return float(x)
    return None


def _result(kind, use, method_id, code_sha256, protocol_commit, **fields):
    return {"kind": kind, "admitted": False, "status": "refused" if kind == "single" else "eligible_not_validated",
            "use": _echo(use), "cell": None, "relied_on": [], "reasons": [], "matrix_sha256": None,
            "rules": RULES_ID, "binding": {"method": _echo(method_id), "code_sha256": _echo(code_sha256),
                                           "protocol_commit": _echo(protocol_commit)}, **fields}


def _binding_reasons(m, method_id, code_sha256, protocol_commit):
    """L1-L3."""
    if not m.usable:
        return list(m.reasons)
    out = []
    if type(method_id) is not str or method_id != m.method:
        out.append(f"stale_method: the matrix was built for method {m.method!r}, not for {_echo(method_id)!r}")
    if type(code_sha256) is not str or code_sha256 != m.code_sha256:
        out.append("stale_code: the code_sha256 of the matrix is not the one of the method asking")
    if protocol_commit is None:
        out.append("stale_protocol: the caller declared no protocol commit")
    elif type(protocol_commit) is not str or protocol_commit not in m.protocols:
        out.append("stale_protocol: the matrix holds no measurement of the declared protocol commit")
    return out


def admission(method_id, code_sha256, coords, cls, use, matrix, protocol_commit=None):
    """Validated admission of one single test for one declared use. Fails closed and never raises.

    coords: {"horizon", "bars", "tau"} as the method reports them, raw (ICD-H). `tau` is None for a
    statistic without a memory coordinate. The answer judges coordinates only: a caller must also
    require that the method reported the trial eligible (`admit_trial`)."""
    out = _result("single", use, method_id, code_sha256, protocol_commit,
                  **{"class": _echo(cls), "coords": _echo(coords)})
    try:
        m = load_matrix(matrix)
        out["matrix_sha256"] = m.sha256
        reasons = _binding_reasons(m, method_id, code_sha256, protocol_commit)
        if not reasons:                                # L4
            if type(use) is not str or use not in USES:
                reasons.append(f"bad_use: the use must be one of {list(USES)}")
            if type(cls) is not str or cls not in CLASSES:
                reasons.append(f"bad_class: the class must be one of {list(CLASSES)}")
            if type(coords) is not dict or set(coords) != {"horizon", "bars", "tau"}:
                reasons.append("bad_coords: coordinates must be exactly horizon, bars and tau")
            else:
                horizon, bars = _integer(coords["horizon"]), _integer(coords["bars"])
                tau = None if coords["tau"] is None else _positive(coords["tau"])
                if horizon is None or bars is None:
                    reasons.append("bad_coords: horizon and bars must be integers >= 1")
                if coords["tau"] is not None and tau is None:
                    reasons.append("bad_coords: tau must be None or a finite number > 0")
        if not reasons:                                # L5, L6
            ok, out["cell"], out["relied_on"], reasons = _decide_single(m._single, protocol_commit, cls, use,
                                                                         horizon, bars, tau)
            if ok:
                out.update(admitted=True, status="validated")
        out["reasons"] = reasons
    except Exception as e:                             # an unforeseen input is a refusal, not a crash
        out.update(admitted=False, status="refused", relied_on=[],
                   reasons=[f"internal_error: {type(e).__name__} during the lookup"])
    return out


FAMILY_COORDS = ("size", "horizon", "bars", "class_mix", "tier_mix", "admitted")


def _family_query(coords):
    """(pattern, errors) of the coordinates of a family lookup."""
    if type(coords) is not dict or set(coords) != set(FAMILY_COORDS):
        return None, [f"bad_coords: family coordinates must be exactly {list(FAMILY_COORDS)}"]
    size, horizon, bars = (_integer(coords[k]) for k in ("size", "horizon", "bars"))
    if size is None or horizon is None or bars is None:
        return None, ["bad_coords: size, horizon and bars must be integers >= 1"]
    errors = []
    mixes = {}
    for name, key_ok in (("class_mix", lambda k: k in CLASSES), ("tier_mix", tier_label)):
        mix = coords[name]
        if type(mix) is not dict or not all(type(k) is str and key_ok(k) for k in mix):
            errors.append(f"bad_coords: {name} must be an object with valid labels")
            continue
        if any(isinstance(v, bool) or not isinstance(v, numbers.Integral) or int(v) < 0 for v in mix.values()):
            errors.append(f"bad_coords: {name} must count members in integers >= 0")
            continue
        mixes[name] = {k: int(v) for k, v in mix.items()}
    admitted = coords["admitted"]
    if isinstance(admitted, bool) or not isinstance(admitted, numbers.Integral) or not 0 <= int(admitted) <= size:
        errors.append("bad_coords: admitted must be an integer between 0 and size")
    if "class_mix" in mixes and sum(mixes["class_mix"].values()) != size:
        errors.append("bad_coords: class_mix does not sum to size")
    if "tier_mix" in mixes and sum(mixes["tier_mix"].values()) > size:
        errors.append("bad_coords: tier_mix sums to more than size")
    if errors:
        return None, errors
    return family_pattern(size, horizon, bars, mixes["class_mix"], mixes["tier_mix"], int(admitted), size), []


def family_admission(method_id, code_sha256, coords, matrix, protocol_commit=None):
    """Validated admission of a family result as family-wise evidence. Fails closed and never raises.

    coords: {"size", "horizon", "bars", "class_mix", "tier_mix", "admitted"} of the family as run
    (`family_coords`). A family that is not validated is `eligible_not_validated`: it may be computed
    and recorded, and nothing may be promoted on it (P5)."""
    out = _result("family", "family", method_id, code_sha256, protocol_commit, coords=_echo(coords))
    try:
        m = load_matrix(matrix)
        out["matrix_sha256"] = m.sha256
        reasons = _binding_reasons(m, method_id, code_sha256, protocol_commit)
        if not reasons:
            pattern, reasons = _family_query(coords)
        if not reasons:
            out["cell"] = family_key(pattern)
            ok, out["relied_on"], reasons = _decide_family(m._family, protocol_commit, pattern)
            if ok:
                out.update(admitted=True, status="validated")
        out["reasons"] = reasons
    except Exception as e:
        out.update(admitted=False, status="eligible_not_validated", relied_on=[],
                   reasons=[f"internal_error: {type(e).__name__} during the lookup"])
    return out


def family_coords(horizons, bars, rows):
    """(coords, errors) of a family for `family_admission`, from the horizons of its members, the bars
    of its calendar and the per-member rows of an ICD-H `family_evaluation`
    ({"admitted", "rule_class", "tier_bars"}; a tier of 0 bars means the member is in no tier)."""
    try:
        horizons, rows = list(horizons), list(rows)
        if not rows or len(horizons) != len(rows):
            return None, ["bad_coords: a family needs one horizon and one row per member"]
        if len(set(horizons)) != 1:
            return None, ["family_mixed_horizon: the members differ in horizon and ICD-G/1 has no such cell"]
        class_mix, tier_mix, admitted = {}, {}, 0
        for row in rows:
            cls, tier = row["rule_class"], row.get("tier_bars")
            class_mix[cls] = class_mix.get(cls, 0) + 1
            if tier is not None and int(tier) != 0:
                tier_mix[str(int(tier))] = tier_mix.get(str(int(tier)), 0) + 1
            admitted += 1 if row["admitted"] is True else 0
        return {"size": len(rows), "horizon": horizons[0], "bars": bars, "class_mix": class_mix,
                "tier_mix": tier_mix, "admitted": admitted}, []
    except Exception as e:
        return None, [f"bad_coords: the family rows cannot be read ({type(e).__name__})"]


def admit_trial(result, use, matrix, method_id, code_sha256, protocol_commit=None):
    """L7 for an ICD-H `single_test` result: admitted only if the method reports the trial eligible
    and the lookup admits its coordinates. Eligibility alone is never admission."""
    eligible = type(result) is dict and result.get("eligible") is True
    out = admission(method_id, code_sha256, result.get("coords") if type(result) is dict else None,
                    result.get("class") if type(result) is dict else None, use, matrix, protocol_commit)
    out["eligible"] = eligible
    if not eligible:
        out.update(admitted=False, status="refused", relied_on=[])
        out["reasons"] = ["not_eligible: the method did not report the trial eligible"] + out["reasons"]
    return out


def admit_family(horizons, bars, rows, matrix, method_id, code_sha256, protocol_commit=None):
    """L7 for an ICD-H `family_evaluation`: the family lookup on the coordinates of the family as run."""
    coords, errors = family_coords(horizons, bars, rows)
    if errors:
        out = _result("family", "family", method_id, code_sha256, protocol_commit, coords=None)
        out["matrix_sha256"] = load_matrix(matrix).sha256
        out["reasons"] = errors
        return out
    return family_admission(method_id, code_sha256, coords, matrix, protocol_commit)


# -- assessment table and command line ----------------------------------------------------------------
def _tally(items):
    out = {}
    for item in items:
        out[item] = out.get(item, 0) + 1
    return out


def assess(matrix):
    """Markdown table of a matrix: what went in, how every measurement was judged and what is admitted
    at the measured coordinates. Derived from the matrix only; it decides nothing."""
    lines = ["# STAT-04 admissibility assessment", "",
             f"Rules `{matrix['rules']['id']}`. Matrix `{matrix['sha256']}`, status **{matrix['status']}**, "
             f"builder `{matrix['builder']['sha256']}`.", "",
             "Criteria (fixed by the assignment): one-sided use needs the upper bound of the two-sided 95% Wilson "
             "interval of each tail's 5% rejection rate at or below 7.5% on at least 2 000 eligible simulations and "
             "an absolute mean null t of at most 0.1. Two-sided use needs the same bound for the two-sided 5% "
             "rate; it is a separate use and is never reported as meeting criterion (b). A family needs the "
             "any-false-promotion bound at or below 7.5% at 5% and 15% at 10% on at least 2 000 searches.", "",
             "## Inputs", "", "| # | SHA-256 | bytes | valid | namespace | seed block | protocol commit | "
             "reporting | single | family |", "|---|---|---|---|---|---|---|---|---|---|"]
    for i, f in enumerate(matrix["inputs"]):
        lines.append(f"| {i} | `{f['sha256'][:16]}` | {f['bytes']} | {'yes' if f['valid'] else 'no'} | "
                     + (f"{f['namespace']} | {f['seed_block'][0]}-{f['seed_block'][1]} | "
                        f"`{f['protocol_commit'][:12]}` | {'yes' if f['reporting'] else 'no'} | {f['single']} | "
                        f"{f['family']} |" if f["valid"] else "| | | | | |"))
    if matrix["status"] != "built":
        lines += ["", "## The build is void: nothing is admitted", ""] + [f"- {e}" for e in matrix["errors"]]
        return "\n".join(lines) + "\n"
    binding = matrix["binding"]
    lines += ["", "## Binding", "", f"- method: `{binding['method']}`", f"- code_sha256: `{binding['code_sha256']}`",
              "- protocol commits: " + ", ".join(f"`{p}`" for p in binding["protocol_commits"]),
              "", "## Single-test measurements, as judged (S1-S4)", "",
              "| class | use | validated | failed | incomplete | minority | not a null |", "|---|---|---|---|---|---|---|"]
    points = matrix["single"]["points"]
    for cls in CLASSES:
        mine = [p for p in points if p["class"] == cls]
        for use in USES:
            t = _tally(p["contribution"][use] for p in mine if p["contribution"] is not None)
            lines.append(f"| {cls} | {use} | {t.get('validated', 0)} | {t.get('failed', 0)} | "
                         f"{t.get('incomplete', 0)} | {t.get('minority', 0)} | "
                         f"{sum(1 for p in mine if p['contribution'] is None)} |")
    nulls = [p for p in points if p["contribution"] is not None]
    lines += ["", f"Null records: {len(nulls)}; eligible simulations {sum(p['eligible'] for p in nulls)} of "
              f"{sum(p['seen'] for p in nulls)} seen; dropped by reason: "
              + (", ".join(f"{k} {v}" for k, v in sorted(_sum_dropped(nulls).items())) or "none") + ".",
              f"Records whose assigned class differs from the true class: "
              f"{sum(1 for p in nulls if p['class_true'] is not None and p['class_true'] != p['class'])} of "
              f"{sum(1 for p in nulls if p['class_true'] is not None)} with a known true class."]
    for protocol in binding["protocol_commits"]:
        rows = matrix["cells"]["single"][protocol]
        lines += ["", f"## Admission at the measured coordinates, protocol `{protocol}`", "",
                  "| class | horizon | use | coordinates | admitted | bars of admitted | tau of admitted | refused, by ground |",
                  "|---|---|---|---|---|---|---|---|"]
        for cls in CLASSES:
            for horizon in sorted({r["horizon"] for r in rows if r["class"] == cls}):
                mine = [r for r in rows if r["class"] == cls and r["horizon"] == horizon]
                for use in USES:
                    ok = [r for r in mine if r[use] == "validated"]
                    taus = [r["tau"] for r in ok if r["tau"] is not None]
                    refused = _tally(r[use].split(":", 1)[1] for r in mine if r[use] != "validated")
                    lines.append(
                        f"| {cls} | {horizon} | {use} | {len(mine)} | {len(ok)} | "
                        + (f"{min(r['bars'] for r in ok)}-{max(r['bars'] for r in ok)}" if ok else "-") + " | "
                        + (f"{min(taus):.4g}-{max(taus):.4g}" if taus else "-") + " | "
                        + (", ".join(f"{k} {v}" for k, v in sorted(refused.items())) or "-") + " |")
        cells = matrix["cells"]["family"][protocol]
        lines += ["", f"## Family cells, protocol `{protocol}`", "", "| cell | status | relied on |", "|---|---|---|"]
        lines += [f"| `{key}` | {c['status']} | {len(c['relied_on'])} |" for key, c in cells.items()] or ["| - | - | - |"]
    records = matrix["family"]["records"]
    t = _tally(r["verdict"] for r in records)
    lines += ["", "## Family measurements, as judged (F 6.2)", "",
              f"Records: {len(records)}; " + (", ".join(f"{k} {v}" for k, v in sorted(t.items())) or "none")
              + f"; without `tier_mix`: {sum(1 for r in records if r['tier_mix'] is None)}.", "",
              "A cell or a neighbourhood that is not listed as admitted is refused. Admission of a trial "
              "between measured coordinates is decided by the lookup, not by this table."]
    return "\n".join(lines) + "\n"


def _sum_dropped(points):
    out = {}
    for p in points:
        for reason, count in p["dropped"].items():
            out[reason] = out.get(reason, 0) + count
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.stat04", description=__doc__.split("\n")[0])
    ap.add_argument("--build", nargs="+", required=True, metavar="FILE", help="ICD-G measurement files")
    ap.add_argument("--out", help="write the matrix here")
    ap.add_argument("--assess", help="write the assessment table (Markdown) here")
    ap.add_argument("--check", help="an existing matrix that the rebuild must equal byte for byte")
    a = ap.parse_args(argv)
    names = []
    for name in a.build:                               # a shell that does not expand patterns (Windows)
        names += sorted(glob.glob(name)) if any(c in name for c in "*?[") and not Path(name).exists() else [name]
    raws, unreadable = [], 0
    for name in names:
        try:
            raws.append(Path(name).read_bytes())
        except OSError as e:
            unreadable += 1
            print(f"cannot read {name}: {type(e).__name__}", file=sys.stderr)
    matrix = build(raws, unreadable)
    data = dump_matrix(matrix)
    if a.out:
        Path(a.out).write_bytes(data)
    if a.assess:
        Path(a.assess).write_text(assess(matrix), encoding="utf-8", newline="\n")
    same = None
    if a.check:
        try:
            same = Path(a.check).read_bytes() == data
        except OSError:
            same = False
    points = matrix["single"]["points"]
    print(json.dumps({"status": matrix["status"], "sha256": matrix["sha256"], "inputs": len(matrix["inputs"]),
                      "errors": matrix["errors"][:10], "single_records": len(points),
                      "family_records": len(matrix["family"]["records"]),
                      "validated_coordinates": {p: {use: sum(1 for r in rows if r[use] == "validated") for use in USES}
                                                for p, rows in matrix["cells"]["single"].items()},
                      "validated_family_cells": {p: sum(1 for c in cells.values() if c["status"] == "validated")
                                                 for p, cells in matrix["cells"]["family"].items()},
                      "identical_to_check": same}, indent=1, sort_keys=True))
    return 0 if matrix["status"] == "built" and same is not False else 1


if __name__ == "__main__":
    sys.exit(main())
