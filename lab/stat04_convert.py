"""STAT-04: converter from STAT-02's `report.json` to ICD-G measurement files. A test of the builder.

    python -m lab.stat04_convert docs/lab/results/stat02/report.json --out-dir docs/lab/results/stat04/stat02_exercise

SPENT SEEDS, BUILDER DESIGNED AFTERWARDS, NOT BINDING. The reporting seeds of STAT-02 (namespace 121)
are spent, the rules of `lab.stat04` were written with STAT-02's report in view (DESIGN.md section 0),
and the result decides nothing: it only exercises the builder on a realistic file. Every file written
here carries that label in its `method` field, and no lookup for a real method can match it.

One ICD-G file is written per section of the report that `lab.stat02_matrix` built its matrix from,
because every section ran on its own seed block. What the report does not hold is not invented
silently; each such case is counted in the notes:

- a single section measured `block_test` on every rule; the candidate's statistic for a price-path
  rule is the recursive test, which those sections did not run. Such simulations are written as seen,
  not eligible, with that reason (ICD-G: a simulation that is seen and not eligible is in `dropped`);
- the report has no sum of squared t per class; it is exact when one class holds every eligible
  simulation of a design, otherwise the design's sum is apportioned by eligible simulations. No rule
  of `lab.stat04` uses it;
- `bars` is one number per design (DESIGN.md section 10): the mean over its eligible simulations, or
  the rows of the world when none is eligible; `tau` is the mean memory of the record's eligible
  simulations, or the design's mean memory when the record has none;
- STAT-02's rule classes are another taxonomy than `lab.stat02.CLASSES`, so `class_true` is null;
- the null labels are the ones `lab.stat02_matrix.true_null` used (its deviation 2);
- family cells cannot be written at all: the report holds neither the size of a family, nor one
  horizon, nor its class mix, nor its tiers. `family_table` gives their numbers for the report.
"""
import argparse
import json
import sys
from pathlib import Path

from . import stat02_matrix as M2
from . import stat04 as A

LABEL = "spent seeds, builder designed afterwards, not binding"
METHOD = f"lab.stat02 candidate, converted from report.json [{LABEL}]"
PROTOCOL_COMMIT = "b56df2a7014120994a056410f40d97cab6fd4a1b"     # STAT-02: the commit that declared its protocol
NAMESPACE = 121
NOT_RUN = "candidate statistic (recursive test) not run in this section"
FEW_BATCHES = "fewer than two batches fit"
NOT_ELIGIBLE = "not eligible: too few batches of the needed length, or a path reason"
UNUSABLE = "unusable before classification (counted with the most frequent class)"
FLIP_DROPPED = "rule not usable on a randomised path, or too few rows"
FAMILY_SECTIONS = ("family_null", "family_map", "family_resp", "family_slow_level", "family_slow_grid", "family_flip",
                   "family_power")


def _key(key):
    world, rule, horizon, rows = key.split("|")
    return world, rule, int(horizon[1:]), int(rows[4:])


def _squares(total, n, sum_t, notes):
    """Sum of squared t of a record: at least what its sum of t implies (the report rounds both)."""
    floor = sum_t * sum_t / n if n else 0.0
    if total < floor:
        notes["sum_t2_raised_to_its_lower_bound"] += 1
        total = floor * (1.0 + 1e-9)
    return float(total)


def _single_section(name, section, notes):
    records, sims = [], int(section["sims"])
    for key in sorted(section["cells"]):
        cell = section["cells"][key]
        world, rule, horizon, rows = _key(key)
        null = M2.true_null(world, cell)
        notes["null_labels_changed_by_stat02_matrix"] += null != bool(cell["true_null"])
        by, seen = cell.get("by_class", {}), cell.get("seen", {})
        classes = [c for c in A.CLASSES if seen.get(c, 0) > 0]
        if not classes:
            notes["designs_without_a_usable_simulation"] += 1
            notes["simulations_in_no_record"] += sims
            continue
        eligible = sum(v[1] for v in by.values())
        if eligible:
            bars = max(1, int(round(sum(v[7] for v in by.values()) / eligible)))
        else:
            bars = rows
            notes["designs_with_bars_taken_from_rows"] += 1
        s2 = cell["methods"].get("s2") or [0] * 11
        holders = [c for c, v in by.items() if v[1] > 0]
        most = max(classes, key=lambda c: (seen[c], -A.CLASSES.index(c)))
        unclassified = sims - sum(seen.values())
        for cls in classes:
            v = by.get(cls) or [0] * 8
            record = {"world": world, "true_null": bool(null), "rule": rule, "class_true": None,
                      "class_assigned": cls, "horizon": horizon, "bars": bars, "tau": None, "eligible": 0,
                      "dropped": {}, "upper": 0, "lower": 0, "two_sided": 0, "sum_t": 0.0, "sum_t2": 0.0}
            if cls == "price_path":
                record["dropped"][NOT_RUN] = int(seen[cls])
                notes["price_path_simulations_not_run_in_single_sections"] += int(seen[cls])
            else:
                n = int(v[1])
                if seen[cls] - v[0] > 0:
                    record["dropped"][FEW_BATCHES] = int(seen[cls] - v[0])
                if v[0] - n > 0:
                    record["dropped"][NOT_ELIGIBLE] = int(v[0] - n)
                if n:
                    exact = holders == [cls] and s2[1] == n
                    notes["records_with_exact_sum_t2" if exact else "records_with_apportioned_sum_t2"] += 1
                    total = float(s2[3]) if exact else float(s2[3]) * n / s2[1]
                    record.update(eligible=n, upper=int(v[3]), lower=int(v[4]), two_sided=int(v[5]),
                                  sum_t=float(v[2]), sum_t2=_squares(total, n, float(v[2]), notes),
                                  tau=round(float(v[6]) / n, 6))
                else:
                    record["tau"] = float(cell["weight_memory_mean"])
                    notes["records_with_tau_taken_from_the_design"] += 1
            if cls == most and unclassified > 0:
                record["dropped"][UNUSABLE] = int(unclassified)
            record["seen"] = record["eligible"] + sum(record["dropped"].values())
            records.append(record)
    return records


def _flip_section(name, section, notes):
    records, sims = [], int(section["sims"])
    for key in sorted(section["cells"]):
        cell = section["cells"][key]
        v = cell["methods"].get("flip")
        if not v:
            continue
        world, rule, horizon, rows = _key(key)
        n = int(v[1])
        if not n:
            notes["designs_with_bars_taken_from_rows"] += 1
        records.append({"world": world, "true_null": bool(cell["true_null"]), "rule": rule, "class_true": None,
                        "class_assigned": "price_path", "horizon": horizon,
                        "bars": max(1, int(round(v[7] / n))) if n else rows, "tau": None, "seen": sims, "eligible": n,
                        "dropped": {FLIP_DROPPED: sims - n} if sims > n else {}, "upper": int(v[4]),
                        "lower": int(v[5]), "two_sided": int(v[6]), "sum_t": float(v[2]),
                        "sum_t2": _squares(float(v[3]), n, float(v[2]), notes)})
    return records


def convert(report):
    """({file name: ICD-G document}, notes) for the sections STAT-02's matrix was built from."""
    notes = {k: 0 for k in (
        "null_labels_changed_by_stat02_matrix", "designs_without_a_usable_simulation", "simulations_in_no_record",
        "designs_with_bars_taken_from_rows", "price_path_simulations_not_run_in_single_sections",
        "records_with_exact_sum_t2", "records_with_apportioned_sum_t2", "sum_t2_raised_to_its_lower_bound",
        "records_with_tau_taken_from_the_design")}
    out = {}
    for name in tuple(M2.SINGLE) + tuple(M2.FLIP):
        section = report["sections"].get(name)
        if not section:
            continue
        records = (_single_section if name in M2.SINGLE else _flip_section)(name, section, notes)
        out[f"stat02_{name}.json"] = {
            "schema": A.SCHEMA, "method": METHOD, "code_sha256": report["code_sha256"],
            "protocol_commit": PROTOCOL_COMMIT, "namespace": NAMESPACE,
            "seed_block": [int(section["seeds"][0]), int(section["seeds"][1])], "nominal": float(report["nominal"]),
            "single": records, "family": []}
    notes["files"] = {name: len(doc["single"]) for name, doc in out.items()}
    notes["label"] = LABEL
    notes["source_code_sha256"] = report["code_sha256"]
    notes["family_cells_not_convertible"] = sum(len(report["sections"].get(s, {}).get("cells", {}))
                                                for s in FAMILY_SECTIONS)
    return out, notes


def family_table(report):
    """Rows for the report: the candidate's family cells with the numbers criterion C3 reads. They are in
    no measurement file, because ICD-G needs coordinates the report does not hold."""
    rows = []
    for name in FAMILY_SECTIONS:
        for key in sorted(report["sections"].get(name, {}).get("cells", {})):
            cell = report["sections"][name]["cells"][key]
            design = "tier_flip" if "tier_flip" in cell else "tier"
            v = cell.get(design)
            if not v:
                continue
            n = int(v["sims"])
            record = {"eligible": n, "any_false_05": int(v["false05"]), "any_false_10": int(v["false10"]),
                      "true_null": name != "family_power"}
            rows.append({"section": name, "cell": key, "design": design, "searches": n,
                         "any_false_05": record["any_false_05"], "any_false_10": record["any_false_10"],
                         "upper_05": A.wilson(record["any_false_05"], n)[1],
                         "upper_10": A.wilson(record["any_false_10"], n)[1],
                         "mean_admitted_members": float(v["members"]) / n, "true_null": record["true_null"],
                         "c3": A._family_verdict(record)})
    return rows


def compare(matrix, theirs):
    """This builder's answer at every measured coordinate, against the status of the cell that
    `lab.stat02.cell_key` gives the same coordinate in STAT-02's matrix. Counts only."""
    from . import stat02 as S
    protocol = matrix["binding"]["protocol_commits"][0]
    cross, cells = {}, {}
    for row in matrix["cells"]["single"][protocol]:
        key = S.cell_key(row["class"], row["horizon"], row["bars"], row["tau"])
        cell = theirs["cells"].get(key) if key else None
        for use in A.USES:
            mine = "admitted" if row[use] == "validated" else "refused"
            other = "outside the grid" if key is None else "no cell" if cell is None else cell[use]
            slot = (row["class"], use, other)
            cross.setdefault(slot, {"admitted": 0, "refused": 0})[mine] += 1
            if cell is not None and cell[use] == "validated":
                found = cells.setdefault((key, use), {"coordinates": 0, "admitted": 0, "grounds": {}})
                found["coordinates"] += 1
                found["admitted"] += mine == "admitted"
                if mine == "refused":
                    ground = row[use].split(":", 1)[1]
                    found["grounds"][ground] = found["grounds"].get(ground, 0) + 1
    return cross, cells


def tables(matrix, theirs, notes, family_rows):
    """Markdown tables of the exercise. Derived from the converted files and the two matrices."""
    cross, cells = compare(matrix, theirs)
    lines = ["# STAT-02 conversion exercise: tables", "",
             f"**{LABEL.capitalize()}.** A test of the builder; it decides nothing.", "",
             f"Matrix of this builder `{matrix['sha256']}` (builder `{matrix['builder']['sha256']}`, rules "
             f"`{matrix['rules']['id']}`), from the converted files of `report.json` (code "
             f"`{notes['source_code_sha256']}`). STAT-02's matrix: `docs/lab/results/stat02/admissibility.json`.", "",
             "## 1. Measured coordinates: this builder against STAT-02's cell", "",
             "Each measured coordinate (class, horizon, bars, memory) is looked up here, and mapped to STAT-02's "
             "cell by `lab.stat02.cell_key`.", "",
             "| class | use | STAT-02 cell is | coordinates | admitted here | refused here |", "|---|---|---|---|---|---|"]
    for (cls, use, other), n in sorted(cross.items(), key=lambda kv: (A.CLASSES.index(kv[0][0]), kv[0][1], kv[0][2])):
        lines.append(f"| {cls} | {use} | {other} | {n['admitted'] + n['refused']} | {n['admitted']} | {n['refused']} |")
    lines += ["", "## 2. The cells STAT-02 validated", "",
              "| STAT-02 cell | use | measured coordinates in it | admitted here | refused here, by ground |",
              "|---|---|---|---|---|"]
    for (key, use), n in sorted(cells.items()):
        grounds = ", ".join(f"{k} {v}" for k, v in sorted(n["grounds"].items())) or "-"
        lines.append(f"| `{key}` | {use} | {n['coordinates']} | {n['admitted']} | {grounds} |")
    lines += ["", "## 3. What the conversion had to supply or could not write", "", "| Item | Count |", "|---|---|"]
    lines += [f"| {k.replace('_', ' ')} | {v} |" for k, v in sorted(notes.items()) if type(v) is int]
    lines += ["", "## 4. Family cells of the candidate (in no measurement file)", "",
              "ICD-G needs the size of a family, one horizon, its class mix and, for this layer, its tiers. The "
              "report holds none of them, so no family record is written and every family is "
              "`eligible_not_validated`. The numbers criterion C3 reads are shown for the record.", "",
              "| section | cell | design | searches | false at 5% | upper bound | false at 10% | upper bound | "
              "mean admitted members | null | C3 on these numbers |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in family_rows:
        lines.append(f"| {r['section']} | {r['cell']} | {r['design']} | {r['searches']} | {r['any_false_05']} | "
                     f"{100 * r['upper_05']:.3f}% | {r['any_false_10']} | {100 * r['upper_10']:.3f}% | "
                     f"{r['mean_admitted_members']:.1f} | {'yes' if r['true_null'] else 'no'} | {r['c3']} |")
    return "\n".join(lines) + "\n"


def dump(doc):
    """The bytes of a converted file: one record per line, sorted keys, LF line ends."""
    lines = ["{"]
    for key in ("schema", "method", "code_sha256", "protocol_commit", "namespace", "seed_block", "nominal"):
        lines.append(f" {json.dumps(key)}: {json.dumps(doc[key])},")
    for name in ("single", "family"):
        rows = [json.dumps(r, sort_keys=True, separators=(",", ":"), allow_nan=False) for r in doc[name]]
        body = "[\n  " + ",\n  ".join(rows) + "\n ]" if rows else "[]"
        lines.append(f" {json.dumps(name)}: {body}" + ("," if name == "single" else ""))
    lines.append("}")
    return ("\n".join(lines) + "\n").encode("utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.stat04_convert", description=__doc__.split("\n")[0])
    ap.add_argument("report", help="docs/lab/results/stat02/report.json")
    ap.add_argument("--out-dir", required=True, help="directory for the converted files and conversion_notes.json")
    ap.add_argument("--stat02-matrix", help="docs/lab/results/stat02/admissibility.json: also build this layer's "
                                            "matrix and write assessment_not_binding.md and tables_not_binding.md")
    a = ap.parse_args(argv)
    report = json.loads(Path(a.report).read_text("utf-8"))
    docs, notes = convert(report)
    target = Path(a.out_dir)
    target.mkdir(parents=True, exist_ok=True)
    for name, doc in docs.items():
        (target / name).write_bytes(dump(doc))
    rows = family_table(report)
    (target / "conversion_notes.json").write_text(
        json.dumps(dict(notes, family_table=rows), indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    said = dict(notes)
    if a.stat02_matrix:
        matrix = A.build([dump(doc) for doc in docs.values()])
        theirs = json.loads(Path(a.stat02_matrix).read_text("utf-8"))
        (target / "assessment_not_binding.md").write_text(A.assess(matrix), encoding="utf-8", newline="\n")
        (target / "tables_not_binding.md").write_text(tables(matrix, theirs, notes, rows), encoding="utf-8",
                                                      newline="\n")
        said.update(matrix_status=matrix["status"], matrix_sha256=matrix["sha256"])
    print(json.dumps(said, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
