"""Acquire the existing DVOL development snapshot only, never run research outcomes."""
from argparse import ArgumentParser
import json
from pathlib import Path
from research_dvol import ROOT, collect

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        _, quality = collect(args.root)
    except ValueError:
        # Report failure metadata without exposing market values.
        p = args.root / "coverage.json"
        if not p.is_file():
            raise
        quality = json.loads(p.read_bytes())
    print(json.dumps({k: quality.get(k) for k in ("source", "expected", "valid",
                     "by_year", "first", "last", "coverage_gate", "snapshot_sha256",
                     "errors")}, ensure_ascii=False, indent=2))
    return 0 if quality.get("coverage_gate") is True else 1

if __name__ == "__main__":
    raise SystemExit(main())
