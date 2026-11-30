"""Scratch: tournament tuning cells for further pipelines, on the seeds of the tuning run.

    python tourcheck.py tuning_v2.json pipeline[,pipeline...] cell-prefix[,cell-prefix...]
"""
import json
import sys

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[5]))
from lab import tournament as T


def main():
    saved = json.load(open(sys.argv[1]))["tournament"]
    pipelines = sys.argv[2].split(",")
    prefixes = sys.argv[3].split(",")
    cells = {c["id"]: c for c in T.dev_cells()}
    pool = T._pool(2)
    try:
        for cid, entry in saved.items():
            if not any(cid.startswith(p) for p in prefixes):
                continue
            seed0, last = entry["seeds"]
            cell = dict(cells[cid], sims=last - seed0 + 1, seed0=seed0, reference=None)
            print(cid, entry["seeds"])
            for name in pipelines:
                s = T.run_cell(cell, name, "dev", None, pool)[0]
                row = "   " + name.replace("lab.stat02:", "").ljust(22)
                for level in ("own", "0.05"):
                    lv = s["levels"][level]
                    row += (f" {level}: true {lv['any_true']['k']:3d}/{lv['any_true']['n']}"
                            f" false {lv['any_false']['k']:3d} ({100 * lv['any_false']['rate']:.1f}%)")
                print(row, flush=True)
    finally:
        pool.shutdown()


if __name__ == "__main__":
    main()
