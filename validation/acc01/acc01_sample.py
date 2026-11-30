"""ACC-01: the declared random samples of committed cells (Part B and Part C).

    python validation/acc01/acc01_sample.py [--out DIR]

Applies `sampling.rule` of declaration.json to the committed result files. Costs are the workers'
own committed timings, so the samples do not depend on this machine. Writes results/samples.json,
which is committed before any sampled cell is run.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acc01_common as K  # noqa: E402


def units_bench01(doc):
    return {cid: float(doc["cost"]["cells"][cid]["wall_s"]) for cid in doc["cells"]}


def units_search01(doc):
    out, sec, el = {}, doc["sections"], doc["elapsed_s"]
    for name in ("size", "power"):
        for cid in sec[name]:
            out[f"{name}/{cid}"] = el[name] / len(sec[name])
    for name in ("mde_null", "mde_power"):
        for beta in sec[name]["betas"]:
            out[f"{name}/{beta}"] = el[name] / len(sec[name]["betas"])
    return out


def units_stat01(doc):
    return {name: float(seconds) for name, seconds in doc["timing"]}


def units_val01(doc):
    return {cid: float(c["seconds"]) for cid, c in doc["cells"].items()}


def stat02_section_units():
    """{unit id: (section index, section name, index of the world kind)} from the task's PLAN."""
    sys.path.insert(0, str(K.ROOT))
    from lab import stat02_run as R
    out = {}
    for index, (name, _kind, cfg, _tune, _report) in enumerate(R.PLAN):
        for k, world_kind in enumerate(cfg["kinds"]):
            out[f"{name}/{k}:{R.kind_name(cfg['source'], world_kind)}"] = (index, name, k)
    return out


def units_stat02(doc):
    out = {}
    per_section = {}
    for uid, (_, name, _) in stat02_section_units().items():
        per_section.setdefault(name, []).append(uid)
    for name, ids in per_section.items():
        for uid in ids:
            out[uid] = doc["sections"][name]["elapsed_s"] / len(ids)
    for cid, entry in doc["tournament"].items():
        out[f"tournament/{cid}"] = sum(p["elapsed_s"] for p in entry["pipelines"].values())
    return out


def units_conf01a(doc):
    return {k: float(v) for k, v in doc["seconds"].items() if k != "total"}


UNITS = {"BENCH-01": units_bench01, "SEARCH-01": units_search01, "STAT-01": units_stat01,
         "VAL-01": units_val01, "STAT-02": units_stat02, "CONF-01A": units_conf01a}


def sample(task, seed=None):
    rule = K.declaration()["sampling"]["tasks"][task]
    units = UNITS[task](K.load(K.ROOT / rule["file"]))
    return {"file": rule["file"], "file_sha256": K.sha256_file(K.ROOT / rule["file"]),
            **K.draw(units, rule["stream"], rule["budget_s"], seed)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    d = K.declaration()
    tasks = {t: sample(t) for t in d["sampling"]["tasks"]}
    path = K.write_result("samples", __file__, {"rule": d["sampling"]["rule"], "tasks": tasks}, a.out)
    for t, s in tasks.items():
        print(f"{t}: {len(s['sample'])} of {s['units']} units, {s['sample_cost_s']} of "
              f"{s['total_cost_of_all_units_s']} s (budget {s['budget_s']} s); "
              f"{len(s['excluded_by_cost'])} excluded by cost")
        for u in s["sample"]:
            print(f"    {u}  {s['cost_s'][u]} s")
    print(path)


if __name__ == "__main__":
    main()
