"""Settings of the sequential designs of CONF-01A, frozen after the tuning suite.

`SEQ_CHOICE` maps each design family of `lab.conf01a_sim.SEQ_CANDIDATES` to the setting that
`lab.conf01a_sim.select` picked on tuning seeds (docs/lab/results/conf01a/tuning.json). It is
written once, before the reporting suite is run, and is not changed after it. It is kept out
of the code hash of the result files so that the tuning and the reporting file carry the same
hash; the reporting file records the settings it used.
"""
SEQ_CHOICE = None
