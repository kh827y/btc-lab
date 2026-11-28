"""Explicit, owner-operated Git transport between independent private Hoplite repositories.

Never check out or execute fetched code, force-push, or publish automatically.
No passwords/tokens in the registry. Credentials are handled by Git Credential Manager.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import hoplite_bridge as B

REGISTRY = B.ROOT / "data" / "hoplite_review" / "targets.json"
ALIAS = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
SHA = re.compile(r"[0-9a-f]{40}")
STAGED = "refs/hoplite/staged/"


def alias_name(value):
    if not ALIAS.fullmatch(value) or value == "all":
        raise ValueError("Alias: 1-40 lowercase ASCII letters, digits or hyphens; all is reserved.")
    return value


def exact_sha(value):
    if not SHA.fullmatch(value):
        raise ValueError("Expected exact 40-character lowercase commit SHA.")
    return value


def agent_branch(value):
    if not B.BRANCH_RE.fullmatch(value) or value in ("main", "master", "HEAD") or value.startswith("shared/"):
        raise ValueError("Use a separate agent development branch, not main/master/shared.")
    B.git("check-ref-format", "refs/heads/" + value)
    return value


def load_registry(path=None):
    path = Path(path or REGISTRY)
    if not path.exists():
        return {}
    obj = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict):
        raise ValueError("Invalid local target registry.")
    result = {}
    for key, url in obj.items():
        alias_name(key)
        if not isinstance(url, str):
            raise ValueError("Invalid local repository URL.")
        result[key] = B.target_url(url)[0]
    if len({v.lower() for v in result.values()}) != len(result):
        raise ValueError("Duplicate repository in local target registry.")
    return result


def save_registry(targets, path=None):
    path = Path(path or REGISTRY)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Local state only. The old file survives an interrupted write.
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix="targets-", suffix=".tmp", delete=False) as f:
            tmp = Path(f.name)
            json.dump(targets, f, indent=2, sort_keys=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp is not None and tmp.exists():
            tmp.unlink()


def get_target(targets, alias):
    alias_name(alias)
    if alias not in targets:
        raise ValueError("Unknown alias: " + alias)
    return B.target_url(targets[alias])


def select_targets(targets, names):
    if names == ["all"]:
        names = sorted(targets)
    if not names or "all" in names or len(set(names)) != len(names):
        raise ValueError("Select distinct aliases, or all by itself.")
    return [(alias, *get_target(targets, alias)) for alias in names]


def register(targets, alias, url):
    alias_name(alias)
    url, owner = B.target_url(url)
    if alias in targets or url.lower() in {v.lower() for v in targets.values()}:
        raise ValueError("Alias or repository already registered. Use a new alias for a new workspace.")
    print("Register", alias, url)
    if input("Confirm this is your intended PRIVATE repository (type PRIVATE): ").strip() != "PRIVATE":
        raise ValueError("Cancelled.")
    save_registry({**targets, alias: url})
    print("REGISTERED", alias)


def status(targets):
    for alias, url, owner in select_targets(targets, ["all"]):
        print("\n", alias, url)
        try:
            print(B.git("ls-remote", "--heads", url, account=owner) or "(no branches)")
        except (OSError, subprocess.CalledProcessError) as exc:
            print("UNAVAILABLE:", type(exc).__name__)


def verified_push(url, owner, head, ref):
    """Push only the explicit commit. Never force. Verify remote ref after the push."""
    exact_sha(head)
    B.git("check-ref-format", ref)
    old = B.remote_tip(url, ref, owner)
    if old == head:
        print("ALREADY CURRENT", ref, head)
        return
    # A fast-forward-only push is enforced by Git itself.
    B.push_tip(url, head, ref, owner)
    if B.remote_tip(url, ref, owner) != head:
        raise ValueError("Remote ref verification failed: " + ref)
    print("OK", ref, head)


def sync(targets, names):
    chosen = select_targets(targets, names)
    main = exact_sha(B.fetch_tip("origin", B.MAIN_REF))
    print("Official main snapshot:", main)
    for alias, url, _ in chosen:
        print(alias, url)
    if input("Sync only idle private main branches (type SYNC): ").strip() != "SYNC":
        raise ValueError("Cancelled.")
    return run_batch(chosen, lambda url, owner: verified_push(url, owner, main, B.MAIN_REF))


def run_batch(chosen, action):
    failures = []
    for alias, url, owner in chosen:
        print("\nTarget:", alias)
        try:
            action(url, owner)
        except (ValueError, OSError, subprocess.CalledProcessError) as exc:
            print("FAILED", alias, type(exc).__name__, str(exc))
            failures.append(alias)
    if failures:
        print("Failed targets:", ", ".join(failures))
        return 1
    return 0


def staged_ref(alias, branch):
    alias_name(alias)
    agent_branch(branch)
    ref = STAGED + alias + "/" + branch
    B.git("check-ref-format", ref)
    return ref


def staged_head(alias, branch):
    ref = staged_ref(alias, branch)
    head = B.git("show-ref", "--verify", "--hash", ref, check=False)
    if not head:
        raise ValueError("Collect this branch first.")
    return exact_sha(head)


def review_patch(head, main):
    exact_sha(head)
    exact_sha(main)
    base = B.git("merge-base", main, head)
    if base == head:
        raise ValueError("No new commits relative to official main.")
    span = main + ".." + head
    paths = B.git("log", "-m", "--format=", "--name-only", "--no-renames", "-z", span).split("\0")
    blocked = sorted({p.strip("\n") for p in paths if p.strip("\n") and B.blocked_path(p.strip("\n"))})
    out = B.ROOT / "data" / "hoplite_review"
    out.mkdir(parents=True, exist_ok=True)
    patch = out / (main[:12] + "-" + head + ".patch")
    with patch.open("wb") as stream:
        subprocess.run(["git", "log", "--full-history", "-m", "-p", "--binary",
                        "--no-ext-diff", "--no-textconv", span],
                       cwd=B.ROOT, stdout=stream, check=True)
    print("Base:", base, "Main:", main, "Head:", head)
    print(B.git("log", "--oneline", span))
    print(B.git("diff", "--no-ext-diff", "--no-textconv", "--stat", base, head))
    print("Review all incoming commit history locally:", patch)
    if blocked:
        print("Blocked paths (separate review needed):", *blocked, sep="\n")
    return patch, blocked


def collect(targets, alias, branch, expected):
    url, owner = get_target(targets, alias)
    ref = staged_ref(alias, branch)
    exact_sha(expected)
    head = B.fetch_tip(url, "refs/heads/" + branch, owner)
    if head != expected:
        raise ValueError("Agent branch SHA differs from the reported SHA; nothing staged.")
    main = exact_sha(B.fetch_tip("origin", B.MAIN_REF))
    review_patch(head, main)
    old = B.git("show-ref", "--verify", "--hash", ref, check=False)
    if old and old != head and B.git("merge-base", "--is-ancestor", old, head,
                                     capture=False, check=False) != 0:
        raise ValueError("Staged branch has diverged; use a new workspace alias or review manually.")
    B.git("update-ref", ref, head, old or "0" * 40)
    print("COLLECTED LOCALLY ONLY:", alias, branch, head)
    return head


def collect_many(targets, items):
    failures = []
    for item in items:
        try:
            parts = item.split(":")
            if len(parts) != 3:
                raise ValueError("Expected alias:branch:sha")
            collect(targets, *parts)
        except (ValueError, OSError, subprocess.CalledProcessError) as exc:
            print("FAILED", item, type(exc).__name__, str(exc))
            failures.append(item)
    return int(bool(failures))


def reviewed_head(targets, alias, branch, expected):
    get_target(targets, alias)
    head = staged_head(alias, branch)
    if head != exact_sha(expected):
        raise ValueError("Staged SHA differs from the requested SHA.")
    main = exact_sha(B.fetch_tip("origin", B.MAIN_REF))
    _, blocked = review_patch(head, main)
    if blocked:
        raise ValueError("Blocked paths require separate review; nothing pushed.")
    return head


def publish(targets, alias, branch, expected):
    head = reviewed_head(targets, alias, branch, expected)
    dest = "refs/heads/review/hoplite/" + alias + "/" + branch
    print("PUBLIC destination:", B.MAIN, dest, head)
    print("Inspect the complete patch for secrets, personal data and unsafe files first.")
    if input("Publish exact reviewed SHA (type PUBLISH): ").strip() != "PUBLISH":
        raise ValueError("Cancelled; local staged branch retained.")
    verified_push("origin", None, head, dest)
    print("IMPORT OK:", dest.removeprefix("refs/heads/"), head)


def transfer(targets, alias, branch, expected, destinations):
    chosen = select_targets(targets, destinations)
    if alias in {a for a, _, _ in chosen}:
        raise ValueError("Do not transfer a branch to its own source.")
    head = reviewed_head(targets, alias, branch, expected)
    dest = "refs/heads/shared/" + alias + "/" + branch
    for a, url, _ in chosen:
        print("PRIVATE destination:", a, url, dest, head)
    print("Review the complete patch. Do not distribute protected outcomes, credentials or private data.")
    if input("Transfer exact SHA (type TRANSFER): ").strip() != "TRANSFER":
        raise ValueError("Cancelled.")
    return run_batch(chosen, lambda url, owner: verified_push(url, owner, head, dest))


def menu():
    while True:
        print("\nMulti-Hoplite: 1 register | 2 status | 3 sync | 4 collect | 5 publish | 6 transfer | 0 exit")
        choice = input("Choice: ").strip()
        if choice == "0":
            return 0
        if choice == "1":
            args = ["register", input("Workspace alias: ").strip(), input("Private HTTPS URL: ").strip()]
        elif choice == "2":
            args = ["status"]
        elif choice == "3":
            args = ["sync", *input("Idle aliases, or all: ").split()]
        elif choice == "4":
            items = []
            print("Enter alias:branch:sha, one per line; blank line ends.")
            while (item := input("> ").strip()):
                items.append(item)
            if not items:
                continue
            args = ["collect", *items]
        elif choice in ("5", "6"):
            args = ["publish" if choice == "5" else "transfer", input("Source alias: ").strip(),
                    input("Agent branch: ").strip(), input("Exact SHA: ").strip()]
            if choice == "6":
                args += input("Destination aliases: ").split()
        else:
            continue
        try:
            dispatch(args)
        except (ValueError, OSError, subprocess.CalledProcessError) as exc:
            print("STOP:", exc)
        except SystemExit:
            print("Invalid arguments.")


def dispatch(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("register")
    p.add_argument("alias")
    p.add_argument("url")
    commands.add_parser("status")
    commands.add_parser("sync").add_argument("aliases", nargs="+")
    commands.add_parser("collect").add_argument("items", nargs="+")
    for name in ("publish", "transfer"):
        p = commands.add_parser(name)
        p.add_argument("alias")
        p.add_argument("branch")
        p.add_argument("sha")
        if name == "transfer":
            p.add_argument("destinations", nargs="+")
    args = parser.parse_args(argv)
    targets = load_registry()
    if args.command == "register":
        register(targets, args.alias, args.url)
    elif args.command == "status":
        status(targets)
    elif args.command == "sync":
        return sync(targets, args.aliases)
    elif args.command == "collect":
        return collect_many(targets, args.items)
    elif args.command == "publish":
        publish(targets, args.alias, args.branch, args.sha)
    else:
        return transfer(targets, args.alias, args.branch, args.sha, args.destinations)
    return 0


def main(argv=None):
    try:
        B.check_origin()
        argv = sys.argv[1:] if argv is None else argv
        return dispatch(argv) if argv else menu()
    except (ValueError, OSError, subprocess.CalledProcessError, EOFError, KeyboardInterrupt) as exc:
        print("STOP:", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
