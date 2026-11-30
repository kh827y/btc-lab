# STAT-03 tuning record

Everything here was measured on tuning seeds of namespace 124 (blocks `tune_scratch`,
`tune_suite`, `tune_tournament` of `SEEDS.md`). Synthetic worlds only. No number in this file is
an acceptance result: the criteria are decided on reporting seeds by `lab/stat03_assess.py`.
Rejected approaches are kept with their output.

## 1. Exploratory scripts (`experiments/`, block `tune_scratch`)

Each script prints its table; the output is beside it as `<script>.out.txt`.

| Script | Seeds | Question | Outcome |
|---|---|---|---|
| `e01_clock` | 1 010 000–1 010 399 | Do batches of equal predictable variance (a variance clock) remove the skew of the batch t-statistic of responsive rules? | **Rejected.** `vc` and `vcw` are no better than the calendar batches of STAT-02 (pooled mean t within 0.01 of `s2`, worst cells unchanged). The skew is not in the batch boundaries |
| `e02_scaled` | 1 020 000–1 020 399 | Is it in the size of the weights? Rescaled weights (`sgn`, `nrm`, `rawv`) and per-return allocation (`sgnz`, `rawz`) | Rescaled weights reduce the pooled mean t of responsive rules in `endo` (`s2` −0.13 / −0.10 at 700 / 2 500 rows; sign weights −0.10 / −0.05; `nrm` −0.12 / −0.06). The zero-sum allocation is **rejected** (`rawz` −0.16 / −0.11, no gain) |
| `e03_power_selection` | 1 030 000–1 030 399 | Power of the rescaled statistics; what does eligibility select? | Sign weights lose power against B1; `nrm` does not. With any number of batches allowed (`*any`) the mean t of slow responsive rules is far from zero: eligibility selects paths. **Not repaired**, see section 3 |
| `e04_scaled_2000` | 1 040 000–1 041 999 | 2 000 simulations: which rescaling holds criterion (b)? | Responsive: `nrm90` 52 of 58 cells, `s2` 40 of 58. **Dividing by the volatility alone breaks rules whose weights go with the volatility** (`vol_raw`: both tails 8–9.6%) |
| `e05_schemes` | 1 050 000–1 050 299 | Which randomisation of the price path holds when returns are skewed (`endo`, BENCH-01 market)? Sign flips (`rf`), with the rescaled statistic (`rfs`), permutation of standardised returns (`rps`), GJR recursion regenerated from permuted shocks (`rgs`) | The rescaled statistic removes most of the mean shift of sign flips (worst cell 0.21 → 0.18, pooled 0.17 → 0.12 or less). `rgs` has the smallest mean shift (worst cell 0.10) and tails of 6.1–7.8% in five rows; `rfs` has tails of 6.1–6.6% in four. Not decided on 300 simulations: section 2 |
| `e05_schemes` (`rss`, `rls`), output `e05_schemes_signs.out.txt` | the same | Redraw the sign of every return with the share of falls among returns of like size (and like next size) | **Rejected.** Lower tail 16–17% and mean t −0.6 in `endo` at 2 500 rows |
| `e06_centred` | 1 060 000–1 060 999 | Re-centre the rescaled weights by the mean of the earlier ones | Repairs `vol_raw`. `nrm90c` (the candidate): worst tail 6.8% / 7.2% / 6.7% and worst mean t 0.08 / 0.08 / 0.09 for exogenous / price / responsive cells with at least 90% eligible, against 7.1% / 7.9% / 10.1% and 0.14 / 0.21 / 0.25 for `s2`. Power 0.88–0.89 of B1 at 700 rows, 1.06–1.14 from 1 200 rows |
| `e07_batches` | 1 070 000–1 070 999 | Can fewer than six batches be required, to admit slower rules? | **Rejected.** With 2–4 batches the worst mean t of responsive cells grows to 0.17–0.69 and single cells of exogenous rules explode (2.2, 12.1). `Q_MIN` stays 6 |
| `e08_family` | 1 080 000–1 080 599 | Null family cells of the kinds STAT-02 failed (stress map, price mix, `weak` and `endo` columns) and controls: the tiers of STAT-02 with the candidate's per-bar terms (`s3_batch`) | Any-false rate at 5% between 1.2% and 5.8% in the nine cells, where `tier` gave up to 6.7% (`endo` columns at 2 500 rows 3.7% against 6.7%, `indep` price mix 4.8% against 6.7%, stress map `garch` 5.0% against 6.0%). Members admitted about as many as `tier`. 600 searches per cell: no cell is decided here |
| `e09_scan` | 1 090 000–1 090 299 | Detection by the extended response scan at thresholds 4, 5, 6; false "responsive" on exogenous columns | Threshold 5: a linear response of strength 0.2 at lags 10–40 is seen in 46–48% of 700-row and 100% of 2 500-row datasets (STAT-02: 3–4% and 0.7%); strength 0.1 at lag 10 in 4% and 37–38% (STAT-02: 3% and 0.7%); exogenous columns are called responsive as often as by STAT-02 itself (3.0–3.7% at 700 rows, 0.7–2.0% at 2 500), threshold 4 adds up to 2.7 points. **Threshold 5 kept** |

## 2. Decision rule for the randomisation of price paths

Written before the tuning suite was run; the suite measures the candidate `s3` (sign flips with
the rescaled statistic) and the alternative `rgs` (GJR recursion regenerated from permuted
standardised shocks, same statistic) on the same worlds and seeds.

- Rows of the comparison: (world, rule, rows) of the null price-path sections, pooled over the
  horizons 7, 28, 90. A row *fails* if a one-sided 5% tail is above 7.0% or the absolute mean t
  is above 0.10.
- Asymmetric worlds: `endo`, the BENCH-01 market, `skew`, `lev`, `svjump`. Symmetric worlds:
  `garch`, `null_garch`.
- `rgs` replaces sign flips as `SCHEME` if it has at least two failing rows fewer on the
  asymmetric worlds and at most one failing row more on the symmetric worlds. Otherwise sign
  flips stay: they need no fitted model, are exact under conditional symmetry and are cheaper.
- Whatever the outcome, both columns are kept in `tuning_path.json` and the scheme that is not
  chosen is reported as an alternative that was measured.

## 3. Tuning suite

    python -m lab.stat03_run --suite tune --only path_ --out docs/lab/results/stat03/tuning_path.json
    python -m lab.stat03_run --suite tune --scale 0.5 --only map power family cell tour --out docs/lab/results/stat03/tuning.json

Results and the decision of section 2 are added below once the runs have finished.
