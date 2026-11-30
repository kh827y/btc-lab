"""Shared helpers of the ACC-01 drivers: paths, hashes, intervals, the declared agreement
arithmetic, exact comparison of JSON documents, task trees and the declared sampler.

Nothing here knows a task. The rules themselves are in declaration.json; this module only
computes them. Result files are deterministic: no clock, no host name, no absolute path.
"""
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from fnmatch import fnmatchcase
from pathlib import Path
from statistics import NormalDist

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
WORK = ROOT / "data" / "ACC-01" / "work"          # ignored by Git (data/*)
RESULTS = HERE / "results"
DECLARATION = HERE / "declaration.json"
Z95 = 1.959963984540054
ALPHA_Z3 = 2.0 * (1.0 - NormalDist().cdf(3.0))    # two-sided level of |z| <= 3


def declaration():
    return json.loads(DECLARATION.read_text("utf-8"))


def sha256_file(path):
    """CRLF-insensitive hash of a file."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def stamp(driver_file):
    """Identity of the code that writes a result file."""
    driver = Path(driver_file).resolve()
    return {"driver": driver.relative_to(ROOT).as_posix(), "driver_sha256": sha256_file(driver),
            "support_sha256": {"validation/acc01/acc01_common.py": sha256_file(Path(__file__)),
                               "validation/acc01/declaration.json": sha256_file(DECLARATION)}}


def dump(obj):
    return json.dumps(obj, indent=1, sort_keys=True, allow_nan=True) + "\n"


def write_result(name, driver_file, body, out=None):
    out = Path(out) if out else RESULTS
    out.mkdir(parents=True, exist_ok=True)
    doc = {"format": "btc-lab/acc01-result/1", "result": name, "base": declaration()["base"],
           **stamp(driver_file), **body}
    path = out / f"{name}.json"
    path.write_text(dump(doc), encoding="utf-8", newline="\n")
    return path


def load(path):
    return json.loads(Path(path).read_text("utf-8"))


# -- intervals and the declared agreement arithmetic -----------------------------------------------
def wilson(k, n, z=Z95):
    if n <= 0:
        return [0.0, 1.0]
    p, zz = k / n, z * z
    centre, half = p + zz / (2 * n), z * math.sqrt(p * (1 - p) / n + zz / (4 * n * n))
    lo, hi = (centre - half) / (1 + zz / n), (centre + half) / (1 + zz / n)
    return [max(0.0, min(lo, p)), min(1.0, max(hi, p))]


def rate(k, n):
    k, n = int(k), int(n)
    return {"k": k, "n": n, "rate": (k / n if n else None), "ci95": wilson(k, n)}


def mean(m, se, n):
    return {"n": int(n), "mean": float(m), "se": float(se), "ci95": [m - Z95 * se, m + Z95 * se]}


def z_rates(a, b):
    """Pooled two-proportion z of two rate records; 0 when the pooled rate is 0 or 1."""
    n1, n2 = a["n"], b["n"]
    if not n1 or not n2:
        return None
    p = (a["k"] + b["k"]) / (n1 + n2)
    var = p * (1 - p) * (1 / n1 + 1 / n2)
    return 0.0 if var <= 0 else (a["k"] / n1 - b["k"] / n2) / math.sqrt(var)


def z_means(a, b):
    var = a["se"] ** 2 + b["se"] ** 2
    if not math.isfinite(var):
        return None
    if var <= 0:
        return 0.0 if a["mean"] == b["mean"] else math.copysign(math.inf, a["mean"] - b["mean"])
    return (a["mean"] - b["mean"]) / math.sqrt(var)


def z_limit(m):
    """Bonferroni threshold that keeps the level of a single |z| <= 3 over m comparisons."""
    return NormalDist().inv_cdf(1.0 - ALPHA_Z3 / (2.0 * max(1, int(m))))


def compare(kind, worker, coordinator, limit):
    z = z_rates(worker, coordinator) if kind == "rate" else z_means(worker, coordinator)
    return {"kind": kind, "worker": worker, "coordinator": coordinator, "z": z,
            "within_3": None if z is None else bool(abs(z) <= 3.0),
            "within_bonferroni": None if z is None else bool(abs(z) <= limit)}


# -- exact comparison of JSON documents ---------------------------------------------------------
def strip(obj, volatile):
    """Copy without the volatile keys (wall-clock fields), at any depth."""
    if isinstance(obj, dict):
        return {k: strip(v, volatile) for k, v in obj.items() if k not in volatile}
    if isinstance(obj, list):
        return [strip(v, volatile) for v in obj]
    return obj


def _same_leaf(a, b):
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    return type(a) is type(b) and a == b or (
        isinstance(a, (int, float)) and isinstance(b, (int, float))
        and not isinstance(a, bool) and not isinstance(b, bool) and a == b)


def diff(a, b, keep=12):
    """Exact comparison. Returns counts, the largest absolute numeric difference and the first
    differing paths. `a` is the committed side, `b` the regenerated side."""
    out = {"leaves": 0, "differing": 0, "only_committed": 0, "only_regenerated": 0,
           "max_abs_numeric_diff": 0.0, "first": []}

    def note(path, x, y):
        out["differing"] += 1
        if len(out["first"]) < keep:
            out["first"].append({"path": path, "committed": x, "regenerated": y})

    def walk(x, y, path):
        if isinstance(x, dict) and isinstance(y, dict):
            for k in sorted(set(x) | set(y)):
                if k not in y:
                    out["only_committed"] += 1
                    note(f"{path}/{k}", "<present>", "<absent>")
                elif k not in x:
                    out["only_regenerated"] += 1
                    note(f"{path}/{k}", "<absent>", "<present>")
                else:
                    walk(x[k], y[k], f"{path}/{k}")
        elif isinstance(x, list) and isinstance(y, list):
            if len(x) != len(y):
                note(f"{path}/<length>", len(x), len(y))
            for i, (p, q) in enumerate(zip(x, y)):
                walk(p, q, f"{path}/{i}")
        else:
            out["leaves"] += 1
            if not _same_leaf(x, y):
                numeric = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (x, y))
                if numeric and math.isfinite(x) and math.isfinite(y):
                    out["max_abs_numeric_diff"] = max(out["max_abs_numeric_diff"], abs(x - y))
                short = lambda v: v if not isinstance(v, (dict, list, str)) else str(v)[:80]
                note(path, short(x), short(y))

    walk(a, b, "")
    out["equal"] = out["differing"] == 0
    return out


# -- trees and processes ------------------------------------------------------------------------
def git(*args, cwd=ROOT):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def have_commit(sha):
    return subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"], cwd=ROOT,
                          capture_output=True).returncode == 0


def tree(task):
    """Detached worktree of the task commit under the ignored work directory; never edited."""
    commit = declaration()["tasks"][task]["commit"]
    path = WORK / "trees" / task
    if path.is_dir() and git("rev-parse", "HEAD", cwd=path).strip() == commit:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    git("worktree", "add", "--detach", str(path), commit)
    return path


def env_for(root):
    """Environment in which `lab` and `tests` resolve to the given tree, with a fixed hash seed."""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(root)
    env["PYTHONHASHSEED"] = "0"
    env["ACC01_TREE"] = str(root)
    return env


def log_runtime(label, seconds, returncode=0):
    WORK.mkdir(parents=True, exist_ok=True)
    with open(WORK / "runtimes.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"label": label, "seconds": round(seconds, 1), "returncode": returncode}) + "\n")


def run(cmd, cwd=ROOT, label=None, check=True):
    """Run a command in a tree; wall-clock time goes to the ignored runtime log only."""
    t0 = time.time()
    done = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env_for(cwd), capture_output=True, text=True)
    seconds = time.time() - t0
    log_runtime(label or " ".join(str(c) for c in cmd)[:200], seconds, done.returncode)
    if check and done.returncode != 0:
        raise RuntimeError(f"{label or cmd}: exit {done.returncode}\n{done.stdout[-2000:]}\n{done.stderr[-4000:]}")
    return done


def cached(name, build, key):
    """A finished step under the work directory is reused by a restarted run when its key (code
    hashes, tree, arguments) is unchanged, so an interrupted run loses one step."""
    path = WORK / "steps" / f"{name}.json"
    if path.is_file():
        saved = load(path)
        if saved.get("key") == key:
            return saved["value"]
    t0 = time.time()
    value = build()
    log_runtime(f"step {name}", time.time() - t0)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    tmp.write_text(json.dumps({"key": key, "value": value}, allow_nan=True), encoding="utf-8")
    tmp.replace(path)
    return value


def unittest_counts(text):
    """Counts from the tail of a unittest run: tests, failures, errors, skipped."""
    import re
    ran = re.search(r"Ran (\d+) tests?", text)
    out = {"ran": int(ran.group(1)) if ran else None, "failures": 0, "errors": 0, "skipped": 0,
           "ok": bool(re.search(r"^OK", text, re.M))}
    tail = re.search(r"^(?:OK|FAILED) \(([^)]*)\)", text, re.M)
    if tail:
        for part in tail.group(1).split(","):
            k, _, v = part.strip().partition("=")
            if k in out:
                out[k] = int(v)
    return out


# -- declared sampler ---------------------------------------------------------------------------
def inside(path, patterns):
    return any(path.startswith(p[:-2]) if p.endswith("/**") else fnmatchcase(path, p) for p in patterns)


def draw(units, stream, budget, seed=None):
    """The sampling rule of declaration.json. `units`: {id: cost}."""
    import numpy as np
    seed = declaration()["seeds"]["own_blocks"]["report"]["seeds"][0] if seed is None else seed
    ids = sorted(units)
    order = [ids[i] for i in np.random.default_rng([127, int(stream), int(seed)]).permutation(len(ids))]
    taken, total = [], 0.0
    for u in order:
        if total + units[u] <= budget:
            taken.append(u)
            total += units[u]
    return {"generator": [127, int(stream), int(seed)], "units": len(ids), "budget_s": budget,
            "total_cost_of_all_units_s": round(sum(units.values()), 1),
            "order": order, "sample": taken, "sample_cost_s": round(total, 1),
            "cost_s": {u: round(units[u], 1) for u in taken},
            "excluded_by_cost": sorted(u for u in ids if units[u] > budget),
            "determinism_unit": taken[0] if taken else None}


def python():
    return sys.executable
