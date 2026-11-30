# GEN-01C: detectable effect per owner theme (planning values)

**Every number in this file is a planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.** Nothing here is measured or simulated, no data is read, and nothing says anything about any market.

Kind of test assumed: one-sided test of the declared sign at 5%, 80% power; one member: an efficient z-test; searched universe: maximum over the universe at a family-wise 5% with SEARCH-01's effective number of tests. Two-sided at 10% has the same critical values; how a declared direction is treated is STAT-03's decision.

Sources: `lab/conf01a.py` (imported) and SEARCH-01's size-effect table (`docs/lab/results/search01/report.json`, result `e74c7556d150`, 2500 rows, two-sided 10% (the critical values of one-sided 5%)). Daily volatility 0.03; 365 bars a year. Code `d59ec1528d92d72f`.

Reading the tables:

- *Timing Sharpe*: the annualised Sharpe ratio of the rule's own timing that an efficient test detects with 80% power. PLAN-01's planning range is 0.2-1.0; `C` confirmable (80% power at 1.0), `P` pooled (20-80%), `D` descriptive (below 20%), the classes of `lab.conf01a.triage`.
- *Gap*: the same effect as the difference in expected log return over the horizon between bars where the state holds and the others, for a state that holds 50% / 10% of the time.
- *SEARCH-01*: the annual Sharpe of the true signal that the lab's own reference rule needed in SEARCH-01's simulation, moved to the sample length by the square root of the rows and the degrees of freedom of the lab's batch rule. It is larger than the timing Sharpe because that rule is not an efficient test.
- *Searched universe*: the critical value of the maximum of as many independent tests as SEARCH-01 measured effective tests for a universe of the same shape. The correlation between members of the grammar was not measured: an assumption.

## Trend confirmation (`trend_confirmation`)

| Universe | Size | Features x variants | Effective tests | Targets | Horizons | No valid test yet (price-derived or return-responsive) | Hash |
|---|---|---|---|---|---|---|---|
| `theme_trend_confirmation_core` | 8 | 5 x 1.6 | 6.3 | reversal 3, trend_continuation 5 | 28: 8 | 8 of 8 | `49ed01e4e9ce` |
| `theme_trend_confirmation_ladder` | 56 | 5 x 11.2 | 24.0 | reversal 24, trend_continuation 32 | 28: 28, 90: 28 | 56 of 56 | `f7082cf879bb` |

Prespecified member taken as the example: "TRD-1 close:above_ma[w=200] h28" (`913bc64690da`, trend_continuation, 28 bars).

**Testable at a plausible effect size in the best case only (no variance inflation, the top of the planning range).** 80% power at a timing Sharpe of 1, the top of the planning range: one prespecified member from 2500 bars, searched universe theme_trend_confirmation_core from 4000 bars, searched universe theme_trend_confirmation_ladder at no length; the same with the variance of a persistent state: one prespecified member at no length, searched universe theme_trend_confirmation_core at no length, searched universe theme_trend_confirmation_ladder at no length.

Detectable timing Sharpe / gap over 28 bars at 50% and 10% / SEARCH-01 Sharpe of the true signal. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 1.80 P / 0.158, 0.263 / 3.10 | 1.37 P / 0.121, 0.201 / 2.32 | 0.95 C / 0.084, 0.139 / 1.60 | 0.75 C / 0.066, 0.110 / 1.26 |
| searched universe theme_trend_confirmation_core | 2.34 D / 0.206, 0.343 / 4.14 | 1.79 P / 0.157, 0.262 / 3.02 | 1.24 P / 0.109, 0.182 / 2.07 | 0.98 C / 0.086, 0.144 / 1.63 |
| searched universe theme_trend_confirmation_ladder | 2.67 D / 0.235, 0.391 / 4.38 | 2.04 D / 0.179, 0.299 / 3.14 | 1.41 P / 0.124, 0.207 / 2.13 | 1.12 P / 0.098, 0.164 / 1.68 |

Detectable timing Sharpe / gap over 28 bars at 50% and 10%, persistent state (variance inflated 1.8458 times: autocorrelation 0.98, drift regimes of 400 bars, as in CONF-01A). A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 2.44 P / 0.214, 0.357 | 1.86 P / 0.164, 0.273 | 1.29 P / 0.114, 0.189 | 1.02 P / 0.090, 0.150 |
| searched universe theme_trend_confirmation_core | 3.18 D / 0.280, 0.467 | 2.43 D / 0.214, 0.356 | 1.68 P / 0.148, 0.247 | 1.33 P / 0.117, 0.195 |
| searched universe theme_trend_confirmation_ladder | 3.63 D / 0.319, 0.532 | 2.77 D / 0.244, 0.406 | 1.92 D / 0.169, 0.281 | 1.52 P / 0.134, 0.223 |

## Corrections within a trend (`dip_in_uptrend`)

| Universe | Size | Features x variants | Effective tests | Targets | Horizons | No valid test yet (price-derived or return-responsive) | Hash |
|---|---|---|---|---|---|---|---|
| `theme_dip_in_uptrend_core` | 4 | 4 x 1.0 | 3.7 | expected_return 2, reversal 2 | 7: 3, 28: 1 | 4 of 4 | `65845b032e9e` |
| `theme_dip_in_uptrend_ladder` | 44 | 4 x 11.0 | 19.0 | expected_return 20, reversal 24 | 7: 12, 14: 12, 28: 16, 90: 4 | 44 of 44 | `e3724b5e7c07` |

Prespecified member taken as the example: "DIP-1 close:above_ma[w=200] close:sell_off[k=7,w=365] h28" (`19c4fcb4b21c`, expected_return, 28 bars).

**Testable at a plausible effect size in the best case only (no variance inflation, the top of the planning range).** 80% power at a timing Sharpe of 1, the top of the planning range: one prespecified member from 2500 bars, searched universe theme_dip_in_uptrend_core from 4000 bars, searched universe theme_dip_in_uptrend_ladder at no length; the same with the variance of a persistent state: one prespecified member at no length, searched universe theme_dip_in_uptrend_core at no length, searched universe theme_dip_in_uptrend_ladder at no length.

Detectable timing Sharpe / gap over 28 bars at 50% and 10% / SEARCH-01 Sharpe of the true signal. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 1.80 P / 0.158, 0.263 / 3.10 | 1.37 P / 0.121, 0.201 / 2.32 | 0.95 C / 0.084, 0.139 / 1.60 | 0.75 C / 0.066, 0.110 / 1.26 |
| searched universe theme_dip_in_uptrend_core | 2.20 P / 0.193, 0.322 / 3.94 | 1.68 P / 0.148, 0.246 / 2.90 | 1.16 P / 0.102, 0.171 / 1.99 | 0.92 C / 0.081, 0.135 / 1.57 |
| searched universe theme_dip_in_uptrend_ladder | 2.62 D / 0.230, 0.384 / 4.21 | 2.00 D / 0.176, 0.293 / 3.03 | 1.38 P / 0.122, 0.203 / 2.06 | 1.09 P / 0.096, 0.160 / 1.63 |

Detectable timing Sharpe / gap over 28 bars at 50% and 10%, persistent state (variance inflated 1.8458 times: autocorrelation 0.98, drift regimes of 400 bars, as in CONF-01A). A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 2.44 P / 0.214, 0.357 | 1.86 P / 0.164, 0.273 | 1.29 P / 0.114, 0.189 | 1.02 P / 0.090, 0.150 |
| searched universe theme_dip_in_uptrend_core | 2.99 D / 0.263, 0.438 | 2.28 D / 0.201, 0.334 | 1.58 P / 0.139, 0.232 | 1.25 P / 0.110, 0.183 |
| searched universe theme_dip_in_uptrend_ladder | 3.56 D / 0.313, 0.521 | 2.72 D / 0.239, 0.398 | 1.88 D / 0.165, 0.276 | 1.49 P / 0.131, 0.218 |

## Deep drawdowns (`deep_drawdown`)

| Universe | Size | Features x variants | Effective tests | Targets | Horizons | No valid test yet (price-derived or return-responsive) | Hash |
|---|---|---|---|---|---|---|---|
| `theme_deep_drawdown_core` | 6 | 6 x 1.0 | 5.4 | expected_return 5, reversal 1 | 28: 1, 90: 5 | 6 of 6 | `3f87df8b304d` |
| `theme_deep_drawdown_ladder` | 44 | 6 x 7.3 | 21.4 | expected_return 28, reversal 16 | 28: 8, 90: 22, 180: 14 | 44 of 44 | `ac6aafad9f84` |

Prespecified member taken as the example: "DDN-1 drawdown:deep[v=-0.5] h90" (`03e8fbf3f698`, expected_return, 90 bars).

**NOT TESTABLE at a plausible effect size.** At most 5.8 independent episodes are expected in 4000 bars and 12 are the least a test is run on; the timing tables of the theme do not apply to a state this rare.

Detectable timing Sharpe / gap over 90 bars at 50% and 10% / SEARCH-01 Sharpe of the true signal. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 1.80 P / 0.507, 0.846 / 3.10 | 1.37 P / 0.388, 0.646 / 2.32 | 0.95 C / 0.269, 0.448 / 1.60 | 0.75 C / 0.212, 0.354 / 1.26 |
| searched universe theme_deep_drawdown_core | 2.30 D / 0.651, 1.085 / 4.23 | 1.76 P / 0.497, 0.829 / 3.09 | 1.22 P / 0.344, 0.574 / 2.12 | 0.96 C / 0.272, 0.454 / 1.67 |
| searched universe theme_deep_drawdown_ladder | 2.64 D / 0.748, 1.246 / 4.44 | 2.02 D / 0.571, 0.952 / 3.19 | 1.40 P / 0.396, 0.659 / 2.17 | 1.11 P / 0.313, 0.521 / 1.71 |

Detectable timing Sharpe / gap over 90 bars at 50% and 10%, persistent state (variance inflated 2.229 times: autocorrelation 0.98, drift regimes of 400 bars, as in CONF-01A). A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 2.68 P / 0.758, 1.263 | 2.05 P / 0.579, 0.965 | 1.42 P / 0.401, 0.668 | 1.12 P / 0.317, 0.528 |
| searched universe theme_deep_drawdown_core | 3.44 D / 0.972, 1.620 | 2.63 D / 0.742, 1.237 | 1.82 P / 0.514, 0.857 | 1.44 P / 0.407, 0.678 |
| searched universe theme_deep_drawdown_ladder | 3.95 D / 1.116, 1.860 | 3.02 D / 0.852, 1.421 | 2.09 D / 0.591, 0.984 | 1.65 P / 0.467, 0.778 |

Independent episodes expected (a driftless Gaussian walk; one window of the drawdown, 365 bars, is one episode) / detectable mean excess return over 90 bars. A test is run on 12 episodes or more; a perfect record is significant from 5. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

| Threshold | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| drawdown < -0.5 | 0.4 / n/a | 0.7 / n/a | 1.6 / n/a | 2.5 / n/a |
| drawdown < -0.3 | 1.0 / n/a | 1.8 / n/a | 3.7 / 0.65 | 5.8 / 0.39 |

## Overheating (`overheating`)

| Universe | Size | Features x variants | Effective tests | Targets | Horizons | No valid test yet (price-derived or return-responsive) | Hash |
|---|---|---|---|---|---|---|---|
| `theme_overheating_core` | 10 | 9 x 1.1 | 8.5 | expected_return 7, reversal 1, volatility 2 | 7: 2, 28: 6, 90: 2 | 10 of 10 | `61d4c3be28cd` |
| `theme_overheating_ladder` | 54 | 9 x 6.0 | 27.3 | expected_return 34, reversal 8, volatility 12 | 7: 4, 14: 4, 28: 21, 90: 21, 180: 4 | 54 of 54 | `2cdd21b0fa5f` |

Prespecified member taken as the example: "OVH-1 funding_rate:high[w=90] h28" (`b904c4d1c829`, expected_return, 28 bars).

**Testable at a plausible effect size for its risk targets; its return targets in the best case only.** 80% power at a timing Sharpe of 1, the top of the planning range: one prespecified member from 2500 bars, searched universe theme_overheating_core at no length, searched universe theme_overheating_ladder at no length; the same with the variance of a persistent state: one prespecified member at no length, searched universe theme_overheating_core at no length, searched universe theme_overheating_ladder at no length; a volatility ratio of 1.5 under heavy tails, for the risk targets: one prespecified member from 700 bars, searched universe theme_overheating_core from 700 bars, searched universe theme_overheating_ladder from 700 bars.

Detectable timing Sharpe / gap over 28 bars at 50% and 10% / SEARCH-01 Sharpe of the true signal. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 1.80 P / 0.158, 0.263 / 3.10 | 1.37 P / 0.121, 0.201 / 2.32 | 0.95 C / 0.084, 0.139 / 1.60 | 0.75 C / 0.066, 0.110 / 1.26 |
| searched universe theme_overheating_core | 2.42 D / 0.213, 0.355 / 4.47 | 1.85 P / 0.163, 0.271 / 3.25 | 1.28 P / 0.113, 0.188 / 2.22 | 1.01 P / 0.089, 0.148 / 1.75 |
| searched universe theme_overheating_ladder | 2.70 D / 0.237, 0.396 / 4.65 | 2.06 D / 0.181, 0.302 / 3.33 | 1.43 P / 0.126, 0.209 / 2.26 | 1.13 P / 0.099, 0.166 / 1.79 |

Detectable timing Sharpe / gap over 28 bars at 50% and 10%, persistent state (variance inflated 1.8458 times: autocorrelation 0.98, drift regimes of 400 bars, as in CONF-01A). A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 2.44 P / 0.214, 0.357 | 1.86 P / 0.164, 0.273 | 1.29 P / 0.114, 0.189 | 1.02 P / 0.090, 0.150 |
| searched universe theme_overheating_core | 3.29 D / 0.289, 0.482 | 2.51 D / 0.221, 0.368 | 1.74 P / 0.153, 0.255 | 1.38 P / 0.121, 0.202 |
| searched universe theme_overheating_ladder | 3.67 D / 0.323, 0.538 | 2.80 D / 0.246, 0.411 | 1.94 D / 0.171, 0.285 | 1.53 P / 0.135, 0.225 |

Detectable ratio of volatilities between two states, state on 50% of the time: Gaussian returns / kurtosis 9. Applies to the targets volatility. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 1.14 / 1.30 | 1.11 / 1.23 | 1.07 / 1.15 | 1.06 / 1.12 |
| searched universe theme_overheating_core | 1.20 / 1.43 | 1.15 / 1.31 | 1.10 / 1.21 | 1.08 / 1.16 |
| searched universe theme_overheating_ladder | 1.22 / 1.49 | 1.17 / 1.36 | 1.11 / 1.24 | 1.09 / 1.18 |

Detectable increase in the probability of a fall of 10% within 28 bars (base 0.53, non-overlapping windows), state on 50% / 20% of the windows; n/a: not detectable even at probability 1. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 0.42 / n/a | 0.34 / 0.41 | 0.25 / 0.30 | 0.20 / 0.25 |
| searched universe theme_overheating_core | n/a / n/a | 0.43 / n/a | 0.32 / 0.40 | 0.26 / 0.33 |
| searched universe theme_overheating_ladder | n/a / n/a | n/a / n/a | 0.35 / 0.44 | 0.29 / 0.36 |

## Regime transition (`regime_transition`)

| Universe | Size | Features x variants | Effective tests | Targets | Horizons | No valid test yet (price-derived or return-responsive) | Hash |
|---|---|---|---|---|---|---|---|
| `theme_regime_transition_core` | 10 | 9 x 1.1 | 8.5 | downside_risk 3, expected_return 6, volatility 1 | 7: 3, 28: 7 | 9 of 10 | `8ec29b872c0a` |
| `theme_regime_transition_ladder` | 70 | 9 x 7.8 | 32.8 | downside_risk 28, expected_return 36, volatility 6 | 7: 10, 14: 10, 28: 30, 90: 20 | 66 of 70 | `d5c2ffc29160` |

Prespecified member taken as the example: "REG-1 realized_vol:low[w=90] h7" (`3cd7bc5bd1e0`, volatility, 7 bars).

**Testable at a plausible effect size.** 80% power at a timing Sharpe of 1, the top of the planning range: one prespecified member from 2500 bars, searched universe theme_regime_transition_core at no length, searched universe theme_regime_transition_ladder at no length; the same with the variance of a persistent state: one prespecified member from 4000 bars, searched universe theme_regime_transition_core at no length, searched universe theme_regime_transition_ladder at no length; a volatility ratio of 1.5 under heavy tails, for the risk targets: one prespecified member from 700 bars, searched universe theme_regime_transition_core from 700 bars, searched universe theme_regime_transition_ladder from 1200 bars.

Detectable timing Sharpe / gap over 7 bars at 50% and 10% / SEARCH-01 Sharpe of the true signal. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 1.80 P / 0.040, 0.066 / 3.10 | 1.37 P / 0.030, 0.050 / 2.32 | 0.95 C / 0.021, 0.035 / 1.60 | 0.75 C / 0.017, 0.028 / 1.26 |
| searched universe theme_regime_transition_core | 2.42 D / 0.053, 0.089 / 4.47 | 1.85 P / 0.041, 0.068 / 3.25 | 1.28 P / 0.028, 0.047 / 2.22 | 1.01 P / 0.022, 0.037 / 1.75 |
| searched universe theme_regime_transition_ladder | 2.74 D / 0.060, 0.101 / 4.71 | 2.09 D / 0.046, 0.077 / 3.35 | 1.45 P / 0.032, 0.053 / 2.27 | 1.15 P / 0.025, 0.042 / 1.80 |

Detectable timing Sharpe / gap over 7 bars at 50% and 10%, persistent state (variance inflated 1.6721 times: autocorrelation 0.98, drift regimes of 400 bars, as in CONF-01A). A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 2.32 P / 0.051, 0.085 | 1.77 P / 0.039, 0.065 | 1.23 P / 0.027, 0.045 | 0.97 C / 0.021, 0.036 |
| searched universe theme_regime_transition_core | 3.13 D / 0.069, 0.115 | 2.39 D / 0.053, 0.088 | 1.66 P / 0.036, 0.061 | 1.31 P / 0.029, 0.048 |
| searched universe theme_regime_transition_ladder | 3.55 D / 0.078, 0.130 | 2.71 D / 0.059, 0.099 | 1.88 D / 0.041, 0.069 | 1.48 P / 0.033, 0.054 |

Detectable ratio of volatilities between two states, state on 50% of the time: Gaussian returns / kurtosis 9. Applies to the targets downside_risk, volatility. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 1.14 / 1.30 | 1.11 / 1.23 | 1.07 / 1.15 | 1.06 / 1.12 |
| searched universe theme_regime_transition_core | 1.20 / 1.43 | 1.15 / 1.31 | 1.10 / 1.21 | 1.08 / 1.16 |
| searched universe theme_regime_transition_ladder | 1.23 / 1.50 | 1.17 / 1.36 | 1.11 / 1.24 | 1.09 / 1.19 |

Detectable increase in the probability of a fall of 10% within 7 bars (base 0.21, non-overlapping windows), state on 50% / 20% of the windows; n/a: not detectable even at probability 1. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 0.23 / 0.28 | 0.17 / 0.21 | 0.12 / 0.14 | 0.09 / 0.11 |
| searched universe theme_regime_transition_core | 0.32 / 0.38 | 0.24 / 0.29 | 0.16 / 0.20 | 0.12 / 0.15 |
| searched universe theme_regime_transition_ladder | 0.36 / 0.43 | 0.27 / 0.33 | 0.18 / 0.22 | 0.14 / 0.17 |

## Risk (`decline_risk`)

| Universe | Size | Features x variants | Effective tests | Targets | Horizons | No valid test yet (price-derived or return-responsive) | Hash |
|---|---|---|---|---|---|---|---|
| `theme_decline_risk_core` | 11 | 11 x 1.0 | 9.5 | downside_risk 8, expected_return 3 | 7: 5, 28: 6 | 9 of 11 | `719a342b8d84` |
| `theme_decline_risk_ladder` | 66 | 11 x 6.0 | 33.1 | downside_risk 54, expected_return 12 | 7: 10, 14: 10, 28: 28, 90: 18 | 58 of 66 | `e499f48d80b2` |

Prespecified member taken as the example: "RSK-1 realized_vol:high[w=90] h7" (`ae82efbd576d`, downside_risk, 7 bars).

**Testable at a plausible effect size.** 80% power at a timing Sharpe of 1, the top of the planning range: one prespecified member from 2500 bars, searched universe theme_decline_risk_core at no length, searched universe theme_decline_risk_ladder at no length; the same with the variance of a persistent state: one prespecified member from 4000 bars, searched universe theme_decline_risk_core at no length, searched universe theme_decline_risk_ladder at no length; a volatility ratio of 1.5 under heavy tails, for the risk targets: one prespecified member from 700 bars, searched universe theme_decline_risk_core from 700 bars, searched universe theme_decline_risk_ladder from 1200 bars.

Detectable timing Sharpe / gap over 7 bars at 50% and 10% / SEARCH-01 Sharpe of the true signal. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 1.80 P / 0.040, 0.066 / 3.10 | 1.37 P / 0.030, 0.050 / 2.32 | 0.95 C / 0.021, 0.035 / 1.60 | 0.75 C / 0.017, 0.028 / 1.26 |
| searched universe theme_decline_risk_core | 2.45 D / 0.054, 0.090 / 4.58 | 1.87 P / 0.041, 0.069 / 3.33 | 1.30 P / 0.029, 0.048 / 2.27 | 1.02 P / 0.022, 0.037 / 1.79 |
| searched universe theme_decline_risk_ladder | 2.74 D / 0.060, 0.101 / 4.78 | 2.10 D / 0.046, 0.077 / 3.41 | 1.45 P / 0.032, 0.053 / 2.31 | 1.15 P / 0.025, 0.042 / 1.83 |

Detectable timing Sharpe / gap over 7 bars at 50% and 10%, persistent state (variance inflated 1.6721 times: autocorrelation 0.98, drift regimes of 400 bars, as in CONF-01A). A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 2.32 P / 0.051, 0.085 | 1.77 P / 0.039, 0.065 | 1.23 P / 0.027, 0.045 | 0.97 C / 0.021, 0.036 |
| searched universe theme_decline_risk_core | 3.17 D / 0.070, 0.116 | 2.42 D / 0.053, 0.089 | 1.68 P / 0.037, 0.061 | 1.32 P / 0.029, 0.049 |
| searched universe theme_decline_risk_ladder | 3.55 D / 0.078, 0.130 | 2.71 D / 0.060, 0.099 | 1.88 D / 0.041, 0.069 | 1.48 P / 0.033, 0.054 |

Detectable ratio of volatilities between two states, state on 50% of the time: Gaussian returns / kurtosis 9. Applies to the targets downside_risk. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 1.14 / 1.30 | 1.11 / 1.23 | 1.07 / 1.15 | 1.06 / 1.12 |
| searched universe theme_decline_risk_core | 1.20 / 1.44 | 1.15 / 1.32 | 1.10 / 1.21 | 1.08 / 1.16 |
| searched universe theme_decline_risk_ladder | 1.23 / 1.50 | 1.17 / 1.36 | 1.11 / 1.24 | 1.09 / 1.19 |

Detectable increase in the probability of a fall of 10% within 7 bars (base 0.21, non-overlapping windows), state on 50% / 20% of the windows; n/a: not detectable even at probability 1. A planning value: assumes a valid test of the stated kind, which does not exist yet for price-derived and return-responsive rules.

|  | 700 bars | 1200 bars | 2500 bars | 4000 bars |
|---|---|---|---|---|
| one prespecified member | 0.23 / 0.28 | 0.17 / 0.21 | 0.12 / 0.14 | 0.09 / 0.11 |
| searched universe theme_decline_risk_core | 0.32 / 0.39 | 0.24 / 0.29 | 0.16 / 0.20 | 0.13 / 0.15 |
| searched universe theme_decline_risk_ladder | 0.36 / 0.43 | 0.27 / 0.33 | 0.18 / 0.22 | 0.14 / 0.17 |

