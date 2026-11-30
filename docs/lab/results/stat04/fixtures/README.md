# STAT-04 fixtures — fabricated, not measurements

The JSON files in this directory are ICD-G measurement files **invented** by
`lab/stat04_fixtures.py` to exercise the builder. No statistic was computed and no simulation was
run to produce them; their method id says so. A matrix built from them is not evidence of
anything and admits no method of the lab.

    python -m lab.stat04_fixtures docs/lab/results/stat04/fixtures      # rewrites the same bytes
    python -m lab.stat04 --build docs/lab/results/stat04/fixtures/*.json --out /tmp/matrix.json --assess /tmp/assess.md

`tests/test_lab_stat04.py` checks that the committed bytes are what the generator writes.

| File | Content |
|---|---|
| `fabricated_main.json` | A reporting file of one protocol: passing product designs of exogenous and price-path rules at horizons 7 and 28; a failing corner (slow weights, shortest sample, one world); responsive rules that pass two-sided and fail one tail; a design with nine simulations given another class; a short price-path design; one record that is not a null; family records in three cells and one without `tier_mix` |
| `fabricated_foreign.json` | A file of another protocol commit and namespace: one failing probe and one failing family. It can only refuse |
