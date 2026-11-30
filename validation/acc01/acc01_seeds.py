"""ACC-01: confirmation that no imported task used the coordinator seeds.

    python validation/acc01/acc01_seeds.py [--out DIR]

Two checks, both declared in declaration.json (`seeds.confirmation_rule`):
1. no handoff, WORKSTREAMS.md entry or file a task changed contains an integer of the coordinator
   block 127000000-127099999, in any digit grouping;
2. the seed ranges each task declares (transcribed below, each with a pattern that must be found
   in the named file at BASE) do not meet the coordinator block, and DATA-01 did not use stream 11.
Reads committed text only. Writes results/seed_confirmation.json.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acc01_common as K  # noqa: E402

SEP = "[ ,_\u00a0\u2009\u202f]?"
NUMBER = re.compile(rf"(?<![\d.])127{SEP}0\d\d{SEP}\d\d\d(?![\d.])")
TEXT = (".py", ".md", ".json", ".txt", ".patch")

# Seed integers each task declares. `integers` bounds the block a constant opens (to the next
# declared base); it is a bound, not a count of what was drawn.
DECLARED = {
    "DATA-01": [
        {"what": "streams 1 (tests), 2 (report), 3 (confirmation) of namespace 105; seed integers "
                 "0..trials-1 and 1000000+seed", "streams": [1, 2, 3], "integers": [0, 1999999],
         "evidence": [["docs/lab/handoffs/DATA-01.md", r"streams 1, 2 and 3 are used"],
                      ["lab/pit/fixtures.py", r"STREAM_TEST, STREAM_REPORT = 1, 2"],
                      ["lab/pit/selfcheck.py", r"1_000_000 \+ seed"]]}],
    "DEC-01": [
        {"what": "development from 104000000, reporting from 104500000", "integers": [104000000, 104999999],
         "evidence": [["lab/decision.py", r'SEEDS = \{"dev": 104_000_000, "report": 104_500_000\}'],
                      ["docs/lab/handoffs/DEC-01.md", r"development from 104000000"]]},
        {"what": "selfcheck identity inputs, stream 99 seed 0", "integers": [0, 0],
         "evidence": [["lab/decision.py", r"default_rng\(\[NAMESPACE, 99, 0\]\)"]]}],
    "MEM-01": [
        {"what": "tuning 107000000, report 107500000, tests 107900000; streams add 10000",
         "integers": [107000000, 107999999],
         "evidence": [["tests/test_lab_memory_acceptance.py",
                       r"TUNING, REPORT, TEST = 107_000_000, 107_500_000, 107_900_000"]]}],
    "BENCH-01": [
        {"what": "tune 0-999, dev 1000-99999, oracle 100000-199999", "integers": [0, 199999],
         "evidence": [["docs/lab/handoffs/BENCH-01.md", r"`tune` 0.999, `dev` 1000.99.999, `oracle` 100.000.199.999"]]},
        {"what": "protected seeds derive from an owner key; the handoff states that no key exists and "
                 "that the protected suite was never run, so no such integer was drawn", "integers": None,
         "evidence": [["docs/lab/handoffs/BENCH-01.md", r"No owner key exists; the protected suite has never been run"]]}],
    "SEARCH-01": [
        {"what": "tuning from 106000000, reporting from 106500000", "integers": [106000000, 106999999],
         "evidence": [["lab/adaptive.py", r'SEEDS = \{"tune": 106_000_000, "report": 106_500_000\}']]}],
    "STAT-01": [
        {"what": "stress worlds tune 10000 / report 50000; lab.worlds tune 200000 / report 300000",
         "integers": [10000, 399999],
         "evidence": [["lab/sizemap.py", r'SEEDS = \{"stress": \{"tune": 10_000, "report": 50_000\},'],
                      ["lab/sizemap.py", r'"lab": \{"tune": 200_000, "report": 300_000\}\}']]}],
    "VAL-01": [
        {"what": "tuning from 0, reporting from 1000000, fixed inputs from 9000000", "integers": [0, 9999999],
         "evidence": [["validation/val01/worlds.py", r"TUNING_SEED0 = 0"],
                      ["validation/val01/worlds.py", r"REPORT_SEED0 = 1_000_000"],
                      ["validation/val01/worlds.py", r"FIXED_SEED0 = 9_000_000"]]}],
    "STAT-02": [
        {"what": "every range of the handoff table, 121000000-121854999", "integers": [121000000, 121854999],
         "evidence": [["lab/stat02.py", r'SEEDS = \{"tune": 121_000_000, "report": 121_600_000\}'],
                      ["docs/lab/handoffs/STAT-02.md", r"121 800 000.121 854 999"]]}],
    "CONF-01A": [
        {"what": "test 0-999, tune 10000-19999, report 50000-99999", "integers": [0, 99999],
         "evidence": [["lab/conf01a_worlds.py",
                       r'SEEDS = \{"test": \(0, 1_000\), "tune": \(10_000, 20_000\), "report": \(50_000, 100_000\)\}']]}],
    "GEN-01A": [
        {"what": "fixture seeds 0-39 and latent seed 51 (namespace 122, streams 0-5)", "integers": [0, 51],
         "evidence": [["docs/lab/handoffs/GEN-01B.md", r"tests use fixture seeds 0-39 and latent seed 51"]]}],
    "GEN-01B": [
        {"what": "fixture seeds 0-3 and 0-7 in artifacts, 0-39 and 51 in tests; stream 6 not drawn",
         "integers": [0, 51],
         "evidence": [["docs/lab/handoffs/GEN-01B.md", r"Artifacts use fixture seeds 0-3"],
                      ["docs/lab/handoffs/GEN-01B.md", r"has not been drawn from"]]}],
}


def scan(path):
    """Integers of the coordinator block written in a committed text file."""
    full = K.ROOT / path
    if not full.is_file() or full.suffix not in TEXT:
        return None
    text = full.read_text("utf-8", errors="replace")
    return sorted({re.sub(r"\D", "", m.group(0)) for m in NUMBER.finditer(text)})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    d = K.declaration()
    lo, hi = d["seeds"]["coordinator_block"]["integers"]
    tasks, ok = {}, True
    for name, task in d["tasks"].items():
        files = sorted(set(K.git("diff", "--name-only", f"{task['base']}..{task['commit']}").split())
                       | {task["handoff"], "docs/lab/WORKSTREAMS.md"})
        scanned, hits = 0, {}
        for f in files:
            found = scan(f)
            if found is None:
                continue
            scanned += 1
            if found:
                hits[f] = found
        ranges = []
        for r in DECLARED[name]:
            evidence = [{"file": f, "pattern": p,
                         "found": bool(re.search(p, (K.ROOT / f).read_text("utf-8", errors="replace")))}
                        for f, p in r["evidence"]]
            meets = bool(r["integers"]) and not (r["integers"][1] < lo or r["integers"][0] > hi)
            ranges.append({"what": r["what"], "integers": r["integers"], "evidence": evidence,
                           "meets_coordinator_block": meets})
        entry = {"namespace": task["namespace"], "files_scanned": scanned, "coordinator_integers_found": hits,
                 "declared_ranges": ranges,
                 "confirmed": not hits and all(e["found"] for r in ranges for e in r["evidence"])
                 and not any(r["meets_coordinator_block"] for r in ranges)}
        if name == "DATA-01":
            pat = re.compile(r"stream[ =]+11\b")
            used = [f for f in files if (K.ROOT / f).is_file() and (K.ROOT / f).suffix in TEXT
                    and pat.search((K.ROOT / f).read_text("utf-8", errors="replace"))]
            entry["stream_11_mentioned_in"] = used
            entry["streams_in_committed_results"] = sorted(
                K.load(K.ROOT / f)["seeds"]["stream"] for f in ("lab/pit/selfcheck_result.json",
                                                                "lab/pit/selfcheck_stream3.json"))
            entry["confirmed"] = entry["confirmed"] and not used and 11 not in entry["streams_in_committed_results"]
        ok = ok and entry["confirmed"]
        tasks[name] = entry
    path = K.write_result("seed_confirmation", __file__, {
        "coordinator_block": [lo, hi], "rule": d["seeds"]["confirmation_rule"], "tasks": tasks,
        "all_confirmed": ok}, a.out)
    for name, e in tasks.items():
        print(f"{name}: {'confirmed' if e['confirmed'] else 'NOT CONFIRMED'} "
              f"({e['files_scanned']} files scanned, {len(e['coordinator_integers_found'])} with a block integer)")
    print(path)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
