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
    python docs/lab/results/stat03/experiments/e10_scheme_decision.py
    python docs/lab/results/stat03/experiments/e13_tuning_summary.py

Code `3812a408a1b48485…` (commit `9adc707`), method `stat03/621c705ebba9`. Seeds: price-path
sections 2 100 000–2 100 299, 2 120 000–2 120 299, 2 140 000–2 140 299, 2 160 000–2 160 299,
2 180 000–2 180 299, 2 200 000–2 200 149 (300 worlds per world, 150 in the power worlds);
other sections the first 75–250 seeds of 2 000 000, 2 020 000, …, 2 360 000 and of
4 000 000, 4 010 000, …, 4 210 000 (exact ranges in `units[*].seeds` of both files). Runtime
73 minutes and about 75 minutes on two cores (the second partly beside other jobs and while the
sandbox was throttled); both runs were interrupted once and resumed
(`invocations` in the files). Under the reporting rule every tuning cell is `incomplete`
(`tuning_assessment.md`, `tuning_path_assessment.md`), so the tables below pool; they summarise
tuning seeds and decide no criterion.

**Decision of section 2 (`e10_scheme_decision.out.txt`).** Failing rows on asymmetric worlds:
sign flips 6 of 40, GJR recursion 9 of 40; on symmetric worlds 5 and 4 of 16. The GJR recursion
is not better, so **`SCHEME` stays `flip`**. Five of the six failing rows of the candidate are in
`endo` (mean t −0.18 to +0.17 at 2 500 rows on these 300 worlds; e05 had found −0.03 to +0.03
on 300 other worlds); in the BENCH-01 market, `skew`, `lev` and `svjump` one row of 32 fails.
The frozen STAT-02 randomisation fails 7 of its 14 rows in `endo` and the market.

**Batch test on price rules (`e12_price_batch`, seeds 1 120 000–1 120 999). Rejected.** It
needs no symmetry, and it is not at its level: at 700 rows mean t −0.15 to −0.44 for trend and
momentum rules and +0.19 to +0.31 for `dip_rank365` in every world, symmetric ones included; at
2 500 rows `dip_rank365` still has an upper tail of 7–8% in the symmetric worlds and 12% in
`endo` (`dip_ret30` 9.5%). Randomised paths remain the test of price rules.

**Symmetric control (`e11_symmetric`, seeds 1 110 000–1 110 999).** Started, stopped when the
sandbox was throttled, and not repeated; no output. The tails of 7.0–7.3% that `null_garch`
showed in the tuning suite were not followed up on tuning seeds. `garch`, the other symmetric
world, showed none, and pooled over its 21 cells with at least 95% eligible `null_garch` has
5.9% / 5.4% and a mean t of +0.004.

| Pooled over null records (`e13_tuning_summary.out.txt`) | Upper | Lower | Mean t |
|---|---|---|---|
| exogenous, at least 95% of simulations eligible: `s3` / `s2` / `i1` / `b1` | 5.03 / 4.96 / 4.95 / 5.78% | 4.96 / 5.09 / 5.04 / 5.73% | +0.005 / 0.000 / +0.001 / −0.001 |
| responsive, at least 95% eligible: `s3` / `s2` / `i1` / `b1` | 4.73 / 4.25 / 4.76 / 4.22% | 5.21 / 5.89 / 5.14 / 7.52% | −0.007 / −0.040 / −0.016 / −0.132 |
| responsive, 80–95% eligible: `s3` / `s2` | 4.49 / 4.00% | 5.36 / 6.49% | −0.022 / −0.081 |
| price rules, at least 95% eligible, by world (`s3`) | 5.05–5.94% | 4.65–6.01% | −0.017 to +0.054 |

By world, the candidate's responsive records with at least 95% eligible have pooled tails of
3.2–5.2% (upper) and 4.1–6.7% (lower) and a pooled mean t between −0.08 and +0.04; the widest
are the BENCH-01 market with drift regimes (3.2% / 6.7%, −0.08) and `drift400` / `drift1400`
(4.1–4.2% / 5.9–6.0%). Records with 80–95% eligible reach 7.1% in the lower tail (`drift400`).

- **Families**, 56 null cells, 100–150 searches each: any false promotion pooled 3.75% at 5%
  and 7.24% at 10% for `s3` (`tier` 3.62% / 7.07%, `i1` 5.71% / 10.57%, `b1` 10.31% / 16.97%);
  49.7% of members took part (`tier` 51.2%). Observed rate above the bound in 2 cells for `s3`
  and 6 for `tier`; at this size no cell is decided.
- **Power** against B1 on `linear`, one-sided 5%: `s3` 0.88 and 0.92 at 700 rows, 1.00–1.20
  from 1 200 rows (`s2` 0.80–0.99, `i1` 0.75–0.98). Families: a true member promoted at 10% in
  31.4% of searches for `s3`, 32.9% for `b1`, 29.6% for `tier`.
- **Positive control** (`effect/linear@3`, 100 worlds): `lab.stat03:pipeline` 95%, B1 91%,
  `lab.stat02:pipeline` 87%, `lab.stat03:pipeline_refuse` 0%, `i1_candidate` 0%.
- **Cost**: batch test below 1 ms; price rule 0.068 s and 123 recomputed paths per test
  (99 reference paths plus replacements); a family of 102 members at 2 500 rows 0.48 s.

After the tuning suite and before the freeze, two changes were made to the code that are not
changes of the method: results of the response scan and of the STAT-02 classifier are remembered
per dataset (the family search of 102 members then takes about half the time; 10 units of a
smoke run compared record by record with the earlier code: equal), and the reporting plan lost
comparators it did not need (`s3_rec`, `s2flip` in `garch`, B1 and I1 in six family sections)
and gained the supplements of `PROTOCOL.md` section 4.
