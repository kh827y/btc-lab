"""ACC-01 step 1: ownership of every imported task against its declared row.

    python validation/acc01/acc01_ownership.py [--out DIR]

Reads Git history only (the task commits must be present: wave-1 commits live on the published
review/* branches). Writes results/ownership.json. It lists; it does not judge.
"""
import argparse
import ast
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acc01_common as K  # noqa: E402

HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def scopes(source):
    """(first line, last line, qualified name) of every def, class and method."""
    out = []

    def visit(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                first = min([child.lineno] + [d.lineno for d in child.decorator_list])
                name = f"{prefix}{child.name}"
                out.append((first, child.end_lineno, name, isinstance(child, ast.ClassDef)))
                visit(child, f"{name}." if isinstance(child, ast.ClassDef) else f"{name}.<local>.")
    visit(ast.parse(source), "")
    return out


def owner(table, line):
    """Innermost def or Class.method that contains the line; nested functions count as their
    enclosing def; a line directly in a class body is `Class.<body>`."""
    best = None
    for first, last, name, is_class in table:
        if first <= line <= last and ".<local>." not in name:
            if best is None or first >= best[0]:
                best = (first, last, name, is_class)
    if best is None:
        return "<module>"
    return f"{best[2]}.<body>" if best[3] else best[2]


def show(commit, path):
    done = K.subprocess.run(["git", "show", f"{commit}:{path}"], cwd=K.ROOT, capture_output=True, text=True)
    return done.stdout if done.returncode == 0 else None


def core_hunks(base, commit, path, allowed):
    old, new = show(base, path), show(commit, path)
    if old is None:
        return {"new_file": True, "hunks": []}
    t_old, t_new = scopes(old), scopes(new)
    names_old = {n for _, _, n, _ in t_old}
    added = sorted(n for _, _, n, _ in t_new if n not in names_old and ".<local>." not in n)
    hunks = []
    for line in K.git("diff", "-U0", f"{base}..{commit}", "--", path).splitlines():
        m = HUNK.match(line)
        if not m:
            continue
        o0, on, n0, nn = int(m[1]), int(m[2] or 1), int(m[3]), int(m[4] or 1)
        if nn:
            where = sorted({owner(t_new, i) for i in range(n0, n0 + nn)})
        else:
            where = sorted({owner(t_old, i) for i in range(o0, o0 + on)})
        ok = "*" in allowed or all(w in allowed for w in where)
        hunks.append({"old": [o0, on], "new": [n0, nn], "in": where, "inside_named_functions": ok})
    return {"new_file": False, "allowed": allowed, "hunks": hunks, "definitions_added": added,
            "hunks_total": len(hunks), "hunks_outside": sum(not h["inside_named_functions"] for h in hunks)}


def task_finding(name, task, own, base_head):
    base, commit = task["base"], task["commit"]
    paths = K.git("diff", "--name-only", f"{base}..{commit}").split()
    core = own.get("core_patch", {})
    outside = [p for p in paths if not K.inside(p, own["owns"]) and p not in core]
    out = {"base": base, "commit": commit, "commits": int(K.git("rev-list", "--count", f"{base}..{commit}")),
           "base_is_ancestor": K.subprocess.run(["git", "merge-base", "--is-ancestor", base, commit],
                                                cwd=K.ROOT).returncode == 0,
           "paths_changed": len(paths), "paths_inside_owned": sum(K.inside(p, own["owns"]) for p in paths),
           "paths_outside": outside, "core_files_changed": sorted(p for p in paths if p in core),
           "core": {}, "note": own.get("note")}
    for p in out["core_files_changed"]:
        out["core"][p] = core_hunks(base, commit, p, core[p])
    # is the core patch a separate, final commit?
    log = K.git("log", "--reverse", "--format=%H", f"{base}..{commit}").split()
    touching = []
    for sha in log:
        files = K.git("show", "--name-only", "--format=", sha).split()
        if any(f in core for f in files):
            touching.append({"commit": sha, "subject": K.git("log", "-1", "--format=%s", sha).strip(),
                             "core_files": sorted(f for f in files if f in core),
                             "other_paths": sorted(f for f in files if f not in core)})
    out["core_patch_commits"] = touching
    if touching:
        after = log[log.index(touching[-1]["commit"]) + 1:]
        out["commits_after_last_core_patch"] = [
            {"commit": sha, "subject": K.git("log", "-1", "--format=%s", sha).strip(),
             "paths": K.git("show", "--name-only", "--format=", sha).split()} for sha in after]
    # what the integrated candidate changed in the task's files after the task commit
    changed = []
    for line in K.git("diff", "--numstat", commit, base_head, "--", *paths).splitlines():
        add, rem, path = line.split("\t")
        changed.append({"path": path, "added": add, "removed": rem})
    out["task_paths_differing_at_base"] = changed
    out["task_commit_is_ancestor_of_base"] = K.subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, base_head], cwd=K.ROOT).returncode == 0
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    d = K.declaration()
    missing = [t for t, v in d["tasks"].items() if not (K.have_commit(v["commit"]) and K.have_commit(v["base"]))]
    if missing:
        raise SystemExit(f"commits not in this clone for {missing}: fetch full history of integration/p1-prep "
                         "and the review/* branches named in docs/lab/handoffs/ACC-01.md")
    tasks = {t: task_finding(t, v, d["ownership"]["tasks"][t], d["base"]) for t, v in d["tasks"].items()}
    path = K.write_result("ownership", __file__, {"rule": d["ownership"]["rule"], "tasks": tasks}, a.out)
    for t, f in tasks.items():
        hunks = sum(c.get("hunks_outside", 0) for c in f["core"].values())
        print(f"{t}: {f['paths_changed']} paths, {len(f['paths_outside'])} outside the row, "
              f"{hunks} core hunks outside the named functions, "
              f"{len(f['task_paths_differing_at_base'])} task paths differ at BASE")
    print(path)


if __name__ == "__main__":
    main()
