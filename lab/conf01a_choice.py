"""Settings of the sequential designs of CONF-01A, frozen after the tuning suite.

`SEQ_CHOICE` maps each design family of `lab.conf01a_sim.SEQ_CANDIDATES` to the setting that
`lab.conf01a_sim.select` picked on tuning seeds (docs/lab/results/conf01a/tuning.json). It is
written once, before the reporting suite is run, and is not changed after it. It is kept out
of the code hash of the result files so that the tuning and the reporting file carry the same
hash; the reporting file records the settings it used.

Each setting is (family, bars per batch, variance source or mixture scale tau^2).
Frozen from tuning.json with code hash 988756cdd081dd54..., tuning seeds 15000-17999. Two
families did not hold their level by the predeclared rule and carry the fallback setting:
`gs_obf` (worst null rate 174/3000 against a limit of 173.9/3000) and `naive` (31.1%).
"""
SEQ_CHOICE = {
    "fixed": ("fixed", 182, "prospective"),
    "naive": ("naive", 28, "prospective"),
    "gs_obf": ("gs_obf", 182, "prospective"),
    "gs_pocock": ("gs_pocock", 182, "prospective"),
    "mix_plugin": ("mix_plugin", 56, 0.08),
    "mix_selfnorm": ("mix_selfnorm", 14, 0.02),
}
