"""Command line: python -m lab {demo,benchmark,adaptive,tables,verify,ledger}. Offline; no paid calls."""
import argparse
import json
import sys
from pathlib import Path
from datetime import datetime, timezone


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m lab", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="end-to-end prototype on synthetic data")
    demo.add_argument("--out", help="new output directory; defaults to a unique timestamped directory")
    for name in ("benchmark", "adaptive"):
        p = sub.add_parser(name, help="measure procedures on synthetic worlds")
        p.add_argument("--suite", choices=("dev", "protected"), default="dev")
        p.add_argument("--sims", type=int, default=200)
        p.add_argument("--workers", type=int, default=1)
        p.add_argument("--key-file", help="owner secret for the protected suite (never in Git)")
        p.add_argument("--out", help="write the JSON report here")
        if name == "benchmark":
            p.add_argument("--null-sims", type=int)
            p.add_argument("--kinds", nargs="*")
            p.add_argument("--rows-explore", type=int, help="rows a search may use (default 2500)")
            p.add_argument("--rows-reserve", type=int, help="reserve rows after them (default 700)")
            p.add_argument("--horizons", type=int, nargs="+", help="label horizons (default 7 28)")
            p.add_argument("--family", help="grid (default) or windows, which needs --family-size")
            p.add_argument("--family-size", type=int, help="configurations in the family")
    verify = sub.add_parser("verify", help="check a ledger's hash chain")
    verify.add_argument("path")
    ledger = sub.add_parser("ledger", help="read-only owner ledger tools")
    ledger_sub = ledger.add_subparsers(dest="ledger_command", required=True)
    ledger_sub.add_parser("summary").add_argument("path")
    ledger_sub.add_parser("head").add_argument("path")
    centring = sub.add_parser("centring", help="diagnostic: sample-mean versus true-drift centring")
    centring.add_argument("--kind", default="null_iid")
    centring.add_argument("--sims", type=int, default=2000)
    centring.add_argument("--skip", type=int, default=0, help="development worlds to skip")
    centring.add_argument("--workers", type=int, default=1)
    centring.add_argument("--out", help="write the JSON report here")
    tables = sub.add_parser("tables", help="markdown tables for saved benchmark reports")
    tables.add_argument("reports", nargs="+")
    args = parser.parse_args(argv)

    if args.command == "tables":
        from . import report as R
        for path in args.reports:
            saved = json.loads(Path(path).read_text(encoding="utf-8"))
            text = R.tables(saved) if "cells" in saved else R.centring_table(saved) \
                if saved.get("experiment", "").startswith("centring") else R.adaptive_table(saved)
            sys.stdout.buffer.write((text + "\n").encode("utf-8"))
        return 0

    if args.command == "demo":
        from .demo import run_demo
        out = args.out or ('data/lab/demo-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
        report = run_demo(out)
        report['output_dir'] = str(Path(out))
    elif args.command == "ledger":
        from .ledger_tools import head_receipt, summary
        report = summary(args.path) if args.ledger_command == "summary" else head_receipt(args.path)
    elif args.command == "verify":
        from .ledger import Ledger
        report = Ledger(args.path, writer=False).verify()
    else:
        from . import benchmark
        key_file = getattr(args, "key_file", None)
        key = Path(key_file).read_bytes().strip() if key_file else None
        if args.command == "centring":
            report = benchmark.centring_experiment(args.sims, args.kind, args.skip, args.workers)
        elif args.command == "benchmark":
            # Only what was given is passed on, so run() keeps the one copy of the defaults.
            given = {k: getattr(args, k) for k in ("rows_explore", "rows_reserve", "horizons",
                                                   "family", "family_size")
                     if getattr(args, k) is not None}
            report = benchmark.run(args.suite, args.sims, args.null_sims, args.kinds, key=key,
                                   workers=args.workers, **given)
        else:
            report = benchmark.adaptive_experiment(args.sims, workers=args.workers,
                                                   suite=args.suite, key=key)
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps(report, indent=1, sort_keys=True) + "\n",
                                      encoding="utf-8", newline="\n")
    json.dump(report, sys.stdout, indent=1, sort_keys=True)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
