"""ACC-01 runner: every result file under validation/acc01/results from one command.

    python validation/acc01/run.py --all --out validation/acc01/results
    python validation/acc01/run.py --only data01 dec01 --out validation/acc01/results
    python validation/acc01/run.py --list

Each step is one driver, run as its own process from the repository root; the driver's own
command line is the one-command reproduction of its result file. Finished parts of a step are
kept under data/ACC-01/work/ (ignored) and reused by a restarted run, so a tool time limit or an
interruption loses at most the part that was running. Wall-clock times go to
data/ACC-01/work/runtimes.jsonl, never into a result file.

Needs: the lab environment of requirements-lab.txt, full history of integration/p1-prep and the
seven wave-1 review branches (see docs/lab/handoffs/ACC-01.md, "Commands").
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import acc01_common as K  # noqa: E402

# (step, driver, extra arguments, result files it writes)
STEPS = (
    ("ownership", "acc01_ownership.py", (), ("ownership",)),
    ("seeds", "acc01_seeds.py", (), ("seed_confirmation",)),
    ("samples", "acc01_sample.py", (), ("samples",)),
    ("data01", "acc01_data01.py", (), ("data01",)),
    ("dec01", "acc01_dec01.py", (), ("dec01",)),
    ("mem01", "acc01_mem01.py", (), ("mem01", "mem01_unresolved")),
    ("bench01", "acc01_partb.py", ("--task", "BENCH-01"), ("bench01",)),
    ("search01", "acc01_partb.py", ("--task", "SEARCH-01"), ("search01",)),
    ("stat01", "acc01_partb.py", ("--task", "STAT-01"), ("stat01",)),
    ("val01", "acc01_partb.py", ("--task", "VAL-01"), ("val01",)),
    ("stat02", "acc01_partc.py", ("--task", "STAT-02"), ("stat02",)),
    ("conf01a", "acc01_partc.py", ("--task", "CONF-01A"), ("conf01a",)),
    ("gen01", "acc01_partc.py", ("--task", "GEN-01"), ("gen01",)),
    ("decide", "acc01_decide.py", (), ("agreement",)),
    ("tables", "acc01_tables.py", (), ("tables.md",)),
)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--all", action="store_true", help="every step, in order")
    ap.add_argument("--only", nargs="*", help="these steps only")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--out", default=str(K.RESULTS))
    a = ap.parse_args(argv)
    if a.list:
        for step, driver, extra, files in STEPS:
            print(f"{step}\tpython validation/acc01/{driver} {' '.join(extra)}\t-> {', '.join(files)}")
        return 0
    if not (a.all or a.only):
        ap.error("--all or --only STEP ...")
    unknown = set(a.only or ()) - {s[0] for s in STEPS}
    if unknown:
        ap.error(f"unknown steps: {sorted(unknown)}")
    out = str(Path(a.out).resolve())
    for step, driver, extra, _ in STEPS:
        if a.only and step not in a.only:
            continue
        if not (HERE / driver).is_file():
            print(f"[{step}] driver {driver} is not in this checkout", flush=True)
            return 1
        t0 = time.time()
        print(f"[{step}] python validation/acc01/{driver} {' '.join(extra)}", flush=True)
        done = subprocess.run([sys.executable, str(HERE / driver), *extra, "--out", out], cwd=K.ROOT)
        K.log_runtime(f"run.py {step}", time.time() - t0, done.returncode)
        print(f"[{step}] exit {done.returncode}, {time.time() - t0:.0f} s", flush=True)
        if done.returncode not in (0, 1):          # 1 = ran and found a mismatch; recorded in the file
            return done.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
