# Development outputs before M1 (exploratory)

Outputs of `scan.py` on **development seeds 0–799** of namespace 129 (`../../SEEDS.md`), produced
while `lab/stat05.py` was still being written. They chose the direction and showed its limit; they
are kept as a record of what was tried, including what failed. They are **not** reproducible
bit for bit from the committed module (its options and defaults changed between runs) and no
number in them is a measurement of the method.

`scan.py SOURCE KIND ROWS SIMS REPS [OPTIONS-JSON] [FIRST-SEED]`, environment `ONLY` = rule prefixes.
Columns: `el` eligible simulations (at the first horizon), `up` / `lo` one-sided 5% rejection in
percent at horizons 7/28/56/90, `mt` mean standardised statistic, `sd` its standard deviation at
the first horizon, `sh` mean share of the column's innovations that returns do not explain.

| File | What | Finding |
|---|---|---|
| `d1_garch700.txt` | first prototype, stress world `garch`, 700 rows | responsive rules near nominal; `x999_raw` 7% in both tails |
| `d2_garch700.txt` | reference set restricted to surrogates on which the rule is usable | the excess of slow exogenous rules disappears |
| `d3.txt` | causal statistic instead of the correlation | centre of `fb995_raw` closer to zero; twice the time |
| `d4_market.txt` | market null world, 2 500 rows | `brk raw>0` 8% (definition break); `rvol raw>0` mean +0.23 (hidden function of the price that passes the share gate); price, value, macro and event rules refused |
| `d5_endo700.txt` | `endo`, 700 rows | `cum` mean −0.3 to −0.5, `absr_raw` −0.15 to −0.23; delayed responses (`lag3`, `lag10`) near nominal |
| `d6_drift400.txt` | stress world `drift400`, 2 500 rows | exogenous rules near nominal up to persistence 0.999; **feedback rules reject 64–80% in the lower tail** |
| `d7_weak700.txt` | `weak`, 700 rows | |
| `e1.txt` | drift repair: slow sums of earlier returns, later returns given the same weights (`sides: mirror`) | overshoots (22–65% in the upper tail) and damages `x98_raw` |
| `e2.txt` | drift repair: local mean of ±250 bars taken out of the label (`detrend`) | 25–44% |
| `e3.txt` | drift repair: slow sums of earlier returns only | 13–53% |
| `e4.txt`–`e6.txt` | slow sums over earlier and later returns in one fit (`sides: both`), without re-projection | centre repaired to about +0.3; exogenous rule conservative (sd 0.73–0.80) |
| `e7.txt`–`e9.txt` | the same with the sign-changed innovations projected off the return terms (`project`) | exogenous rule back to nominal; slow feedback rules 10–13% in the upper tail |
| `f1.txt`–`f4.txt` | after the rewrite of the module: projection on and off, half the Kendall correction | projection hurts `fb995_raw` when the response has lags only; half the correction centres it |

The options `sides`, `slow`, `detrend`, `project`, `kendall` and `stat` of `lab.stat05.OPTIONS`
exist so that these variants stay runnable.
