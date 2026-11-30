"""Shared pieces of the three Part A drivers (DATA-01, DEC-01, MEM-01).

A Part A result file holds, for every declared comparison, the worker's number (with the file
and key it was read from), the same number regenerated with the worker's seeds at the task
commit and at BASE, and the number on the coordinator seeds at BASE. The agreement rule is not
applied here: acc01_decide.py applies it to these files.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acc01_common as K  # noqa: E402


def get(doc, dotted):
    for part in dotted.split("."):
        doc = doc[part]
    return doc


def rate(k, n):
    return {"k": int(k), "n": int(n)}


def rate_from(entry):
    """A task's own rate record: {k, n} or {rate, n}."""
    n = int(entry["n"])
    return rate(entry["k"] if "k" in entry else round(entry["rate"] * n), n)


def mean_from(entry):
    return {"mean": float(entry["mean"]), "se": float(entry["se"]), "n": int(entry["n"])}


def exact(holds, value=None):
    return {"holds": bool(holds), "value": value}


def comparison(cid, criterion, kind, label, source, worker, task_commit, base, coordinator, **extra):
    """One row. `kind`: rate, mean or exact. Sides that were not produced are None."""
    return {"id": cid, "criterion": criterion, "kind": kind, "label": label, "worker_source": source,
            "worker": worker, "worker_seeds_at_task_commit": task_commit, "worker_seeds_at_base": base,
            "coordinator": coordinator, **extra}


def support():
    return {"validation/acc01/acc01_parta.py": K.sha256_file(Path(__file__))}


def tree_key(root):
    return K.git("rev-parse", "HEAD", cwd=root).strip()


def regenerate(step, root, cmd, out_file, driver_file):
    """Run a task command that writes `out_file` (inside the ignored work directory) in the tree
    `root`; a finished regeneration is reused by a restarted run."""
    out_file = Path(out_file)

    def build():
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.unlink(missing_ok=True)
        done = K.run(cmd, cwd=root, label=step, check=False)
        if done.returncode != 0 or not out_file.is_file():
            return {"exit": done.returncode, "doc": None, "stderr_tail": done.stderr[-1500:]}
        return {"exit": 0, "doc": K.load(out_file)}

    key = {"driver": K.sha256_file(driver_file), "tree": tree_key(root), "cmd": [str(c) for c in cmd]}
    return K.cached(step, build, key)


def summary(d):
    """Compact form of acc01_common.diff for a result file."""
    return {"identical": d["equal"], "leaves_compared": d["leaves"], "differing_leaves": d["differing"],
            "only_in_committed": d["only_committed"], "only_in_regenerated": d["only_regenerated"],
            "max_abs_numeric_difference": d["max_abs_numeric_diff"], "first_differences": d["first"]}


def unittest_in(root, label, args):
    """Run unittest in a tree; counts only."""
    done = K.run([K.python(), "-m", "unittest", *args], cwd=root, label=label, check=False)
    return {"command": "python -m unittest " + " ".join(args), "exit": done.returncode,
            **K.unittest_counts(done.stderr), "failing": sorted(set(
                line.split(" ", 1)[1].strip() for line in done.stderr.splitlines()
                if line.startswith(("FAIL: ", "ERROR: "))))}
