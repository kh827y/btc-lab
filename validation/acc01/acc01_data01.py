"""ACC-01 Part A, DATA-01: reproduce the selfcheck and re-measure it on fresh draws.

    python validation/acc01/acc01_data01.py [--out DIR] [--test]

Worker's seeds: `python -m lab.pit.selfcheck` (stream 2, 500 trials, 12 markets) and
`--stream 3 --trials 2000 --markets 24`, at the task commit and at BASE; each output must be
byte-identical to the committed file. Fresh draws, as the assignment prescribes:
`python -m lab.pit.selfcheck --stream 11 --trials 2000 --markets 24` at BASE.
`--test` runs the fresh-draw part on stream 12 with tiny counts into the work directory.
Writes results/data01.json. The agreement rule is applied by acc01_decide.py.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acc01_common as K  # noqa: E402
import acc01_parta as A  # noqa: E402

TASK = "DATA-01"
WORKER = {"stream2": ("lab/pit/selfcheck_result.json", ()),
          "stream3": ("lab/pit/selfcheck_stream3.json", ("--stream", "3", "--trials", "2000", "--markets", "24"))}
COORDINATOR = ("--stream", "11", "--trials", "2000", "--markets", "24")
TEST = ("--stream", "12", "--trials", "20", "--markets", "2")


def selfcheck(step, root, args, prefix=()):
    """stdout of `python -m lab.pit.selfcheck <args>` in a tree: (exit code, text)."""
    cmd = [*prefix, K.python(), "-m", "lab.pit.selfcheck", *args]

    def build():
        done = K.run(cmd, cwd=root, label=step, check=False)
        return {"exit": done.returncode, "text": done.stdout, "stderr_tail": done.stderr[-600:]}

    key = {"driver": K.sha256_file(__file__), "tree": A.tree_key(root), "cmd": [str(c) for c in cmd[len(prefix) + 1:]],
           "prefix": list(prefix)}
    return K.cached(step, build, key)


def sides(d, docs, crit, path, k, n):
    return [A.rate(A.get(doc["checks"], path)[k], A.get(doc["checks"], path)[n]) if doc else None for doc in docs]


def exact_statements(doc, anchors):
    c = doc["checks"]
    return {
        "a": A.exact(c["a_truncation"]["pass"] is True),
        "b": A.exact(c["b_latest_value_control"]["pass"] is True),
        "c": A.exact(all(c["c_permissions"][k] is True for k in ("pass", "nothing_written", "permitted_snapshot_written"))),
        "d": A.exact(c["d_hashes"]["hashes"] == anchors and all(c["d_hashes"]["matches_recorded"].values()),
                     c["d_hashes"]["hashes"]),
        "e": A.exact(c["e_gaps"]["pass"] is True),
        "f": A.exact(c["f_measurement"]["pass"] is True and c["f_measurement"]["outcome_like_keys"] == []
                     and c["f_measurement"]["times_after_as_of"] == 0,
                     {"outcome_like_keys": c["f_measurement"]["outcome_like_keys"],
                      "times_after_as_of": c["f_measurement"]["times_after_as_of"]}),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args(argv)
    decl = K.declaration()["agreement"]["comparisons"][TASK]
    base, task_tree = K.ROOT, K.tree(TASK)
    tag = "data01-test" if a.test else "data01"

    verification = {
        "tests_at_base": A.unittest_in(base, f"{tag} tests base", ["discover", "-s", "tests", "-p", "test_lab_pit*.py"]),
        "tests_at_task_commit": A.unittest_in(task_tree, f"{tag} tests task", ["discover", "-s", "tests", "-p", "test_lab_pit*.py"]),
    }
    reproduction, regenerated = {}, {}
    for name, (committed, args) in WORKER.items():
        text = (K.ROOT / committed).read_text("utf-8")
        doc = json.loads(text)
        entry = {"committed": committed, "command": "python -m lab.pit.selfcheck " + " ".join(args)}
        regenerated[name] = {"worker": doc}
        runs = {"task_commit": (task_tree, ()), "base": (base, ())}
        if name == "stream2":      # the handoff's determinism claim: other hash seed and time zone
            runs["base_other_hash_seed_and_time_zone"] = (base, ("env", "PYTHONHASHSEED=7", "TZ=Asia/Tokyo"))
        for label, (root, prefix) in runs.items():
            got = selfcheck(f"{tag}-{name}-{label}", root, args, prefix)
            new = json.loads(got["text"]) if got["exit"] in (0, 1) and got["text"].strip() else None
            regenerated[name][label] = new
            entry[label] = {"exit": got["exit"], "byte_identical": got["text"] == text,
                            **(A.summary(K.diff(doc, new)) if new else {"identical": False})}
        reproduction[name] = entry

    args = TEST if a.test else COORDINATOR
    got = selfcheck(f"{tag}-coordinator", base, args)
    coord = json.loads(got["text"])
    anchors = regenerated["stream2"]["worker"]["checks"]["d_hashes"]["hashes"]

    comparisons = []
    for name, (committed, _) in WORKER.items():
        r = regenerated[name]
        for crit, path, k, n in decl["rates"]:
            w, t, b, c = sides(decl, [r["worker"], r["task_commit"], r["base"], coord], crit, path, k, n)
            comparisons.append(A.comparison(f"{crit}/{path}.{k}@{name}", crit, "rate", f"{k} / {n}",
                                            f"{committed}: checks.{path}.{k} / {n}", w, t, b, c, worker_file=name))
    ex = {name: {label: exact_statements(doc, anchors) if doc else None for label, doc in r.items()
                 if label in ("worker", "task_commit", "base")} for name, r in regenerated.items()}
    ex_coord = exact_statements(coord, anchors)
    for crit, statement in decl["exact"]:
        for name, (committed, _) in WORKER.items():
            comparisons.append(A.comparison(
                f"{crit}/exact@{name}", crit, "exact", statement, f"{committed}: checks",
                ex[name]["worker"][crit], ex[name]["task_commit"] and ex[name]["task_commit"][crit],
                ex[name]["base"] and ex[name]["base"][crit], ex_coord[crit], worker_file=name))

    body = {
        "task": TASK, "test_run": a.test,
        "verification": verification, "reproduction": reproduction,
        "coordinator": {"command": "python -m lab.pit.selfcheck " + " ".join(args), "exit": got["exit"],
                        "seeds": coord["seeds"], "pass": coord["pass"], "code_sha256": coord["code_sha256"],
                        "checks": coord["checks"], "environment": coord["environment"]},
        "worker_code_sha256": {name: r["worker"]["code_sha256"] for name, r in regenerated.items()},
        "cross_os": {"status": "not verifiable here",
                     "reason": "one operating system (Linux x86-64) in this workspace; the three recorded snapshot "
                               "hashes are reproduced on it at the task commit and at BASE, see criterion d"},
        "comparisons": comparisons, "extra_support_sha256": A.support(),
    }
    path = K.write_result("data01", __file__, body, (K.WORK / "test") if a.test else a.out)
    bad = [n for n, e in reproduction.items() for label in ("task_commit", "base") if not e[label]["byte_identical"]]
    print(f"{TASK}: tests at BASE {verification['tests_at_base']['ran']} ran, ok={verification['tests_at_base']['ok']}; "
          f"regenerations not byte-identical: {bad or 'none'}; coordinator pass={coord['pass']}")
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
