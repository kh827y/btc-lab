# STAT-04 admissibility assessment

Rules `btc-lab/stat04-rules/1`. Matrix `72c912fd50ad1bd9fc3e1e3f1d54aea87cbd14fdd3abe168a0c962c37adf3eb5`, status **built**, builder `b944a8dba11dac5241c24a58b14968533948c679bd1bca565fd639de699ad898`.

Criteria (fixed by the assignment): one-sided use needs the upper bound of the two-sided 95% Wilson interval of each tail's 5% rejection rate at or below 7.5% on at least 2 000 eligible simulations and an absolute mean null t of at most 0.1. Two-sided use needs the same bound for the two-sided 5% rate; it is a separate use and is never reported as meeting criterion (b). A family needs the any-false-promotion bound at or below 7.5% at 5% and 15% at 10% on at least 2 000 searches.

## Inputs

| # | SHA-256 | bytes | valid | namespace | seed block | protocol commit | reporting | single | family |
|---|---|---|---|---|---|---|---|---|---|
| 0 | `24775cacd4045dc1` | 6928 | yes | 121 | 121650000-121651999 | `b56df2a70141` | yes | 22 | 0 |
| 1 | `3307ab79f4cc1416` | 322180 | yes | 121 | 121610000-121612999 | `b56df2a70141` | yes | 1016 | 0 |
| 2 | `7efa53141b7ad59a` | 12507 | yes | 121 | 121640000-121641999 | `b56df2a70141` | yes | 42 | 0 |
| 3 | `9a83320b3b30d349` | 1191731 | yes | 121 | 121600000-121602999 | `b56df2a70141` | yes | 3645 | 0 |
| 4 | `bb04d0c9a65670a4` | 7373 | yes | 121 | 121660000-121661999 | `b56df2a70141` | yes | 23 | 0 |
| 5 | `c3aa10f661da1894` | 40865 | yes | 121 | 121620000-121622999 | `b56df2a70141` | yes | 120 | 0 |
| 6 | `ea36bfe185962919` | 7271 | yes | 121 | 121670000-121671999 | `b56df2a70141` | yes | 23 | 0 |

## Binding

- method: `lab.stat02 candidate, converted from report.json [spent seeds, builder designed afterwards, not binding]`
- code_sha256: `4d23cf48353ab7d4b8b30450f4eedd70b500a7ac408aab00f34b4efc99e71647`
- protocol commits: `b56df2a7014120994a056410f40d97cab6fd4a1b`

## Single-test measurements, as judged (S1-S4)

| class | use | validated | failed | incomplete | minority | not a null |
|---|---|---|---|---|---|---|
| exogenous | one_sided | 1247 | 40 | 334 | 183 | 4 |
| exogenous | two_sided | 1268 | 7 | 339 | 190 | 4 |
| responsive | one_sided | 268 | 403 | 371 | 1199 | 156 |
| responsive | two_sided | 539 | 38 | 452 | 1212 | 156 |
| price_path | one_sided | 29 | 7 | 322 | 0 | 328 |
| price_path | two_sided | 36 | 0 | 322 | 0 | 328 |

Null records: 4403; eligible simulations 6259735 of 8080000 seen; dropped by reason: candidate statistic (recursive test) not run in this section 727265, fewer than two batches fit 33650, not eligible: too few batches of the needed length, or a path reason 880858, rule not usable on a randomised path, or too few rows 52086, unusable before classification (counted with the most frequent class) 126406.
Records whose assigned class differs from the true class: 0 of 0 with a known true class.

## Admission at the measured coordinates, protocol `b56df2a7014120994a056410f40d97cab6fd4a1b`

| class | horizon | use | coordinates | admitted | bars of admitted | tau of admitted | refused, by ground |
|---|---|---|---|---|---|---|---|
| exogenous | 7 | one_sided | 442 | 153 | 530-3998 | 8.461-22.19 | blocked 233, blocked+not_bracketed 53, not_bracketed 3 |
| exogenous | 7 | two_sided | 442 | 153 | 530-3998 | 8.461-22.19 | blocked 235, blocked+not_bracketed 51, not_bracketed 3 |
| exogenous | 28 | one_sided | 478 | 41 | 1109-3998 | 27.33-32.7 | blocked 371, blocked+not_bracketed 66 |
| exogenous | 28 | two_sided | 478 | 41 | 1109-3998 | 27.33-32.7 | blocked 372, blocked+not_bracketed 65 |
| exogenous | 56 | one_sided | 441 | 0 | - | - | blocked 376, blocked+not_bracketed 65 |
| exogenous | 56 | two_sided | 441 | 77 | 2409-3998 | 45.43-64.01 | blocked 299, blocked+not_bracketed 64, not_bracketed 1 |
| exogenous | 90 | one_sided | 442 | 0 | - | - | blocked 295, blocked+not_bracketed 146, blocked+not_bracketed+too_few_worlds 1 |
| exogenous | 90 | two_sided | 442 | 0 | - | - | blocked 295, blocked+not_bracketed 146, blocked+not_bracketed+too_few_worlds 1 |
| responsive | 7 | one_sided | 546 | 0 | - | - | blocked 290, blocked+no_support 49, blocked+not_bracketed 156, blocked+not_bracketed+too_few_worlds 49, blocked+too_few_worlds 2 |
| responsive | 7 | two_sided | 546 | 81 | 2409-3998 | 18.5-38.44 | blocked 271, blocked+no_support 12, blocked+not_bracketed 127, blocked+not_bracketed+too_few_worlds 2, no_support 37, not_bracketed 15, not_bracketed+too_few_worlds 1 |
| responsive | 28 | one_sided | 595 | 0 | - | - | blocked 307, blocked+not_bracketed 202, blocked+not_bracketed+too_few_worlds 59, blocked+too_few_worlds 27 |
| responsive | 28 | two_sided | 595 | 0 | - | - | blocked 395, blocked+not_bracketed 200 |
| responsive | 56 | one_sided | 548 | 0 | - | - | blocked 257, blocked+not_bracketed 203, blocked+not_bracketed+too_few_worlds 58, blocked+too_few_worlds 30 |
| responsive | 56 | two_sided | 548 | 0 | - | - | blocked 340, blocked+not_bracketed 208 |
| responsive | 90 | one_sided | 547 | 0 | - | - | blocked 150, blocked+not_bracketed 58, blocked+not_bracketed+too_few_worlds 294, blocked+too_few_worlds 45 |
| responsive | 90 | two_sided | 547 | 0 | - | - | blocked 274, blocked+not_bracketed 273 |
| price_path | 7 | one_sided | 20 | 0 | - | - | blocked 3, blocked+no_support 9, blocked+not_bracketed 7, blocked+not_bracketed+too_few_worlds 1 |
| price_path | 7 | two_sided | 20 | 0 | - | - | blocked 3, blocked+no_support 9, blocked+not_bracketed 7, blocked+not_bracketed+too_few_worlds 1 |
| price_path | 28 | one_sided | 20 | 0 | - | - | blocked 3, blocked+no_support 9, blocked+not_bracketed 7, blocked+not_bracketed+too_few_worlds 1 |
| price_path | 28 | two_sided | 20 | 0 | - | - | blocked 3, blocked+no_support 9, blocked+not_bracketed 7, blocked+not_bracketed+too_few_worlds 1 |
| price_path | 56 | one_sided | 20 | 0 | - | - | blocked+no_support 20 |
| price_path | 56 | two_sided | 20 | 0 | - | - | blocked+no_support 20 |
| price_path | 90 | one_sided | 20 | 0 | - | - | blocked 3, blocked+no_support 9, blocked+not_bracketed 7, blocked+not_bracketed+too_few_worlds 1 |
| price_path | 90 | two_sided | 20 | 0 | - | - | blocked 3, blocked+no_support 9, blocked+not_bracketed 7, blocked+not_bracketed+too_few_worlds 1 |

## Family cells, protocol `b56df2a7014120994a056410f40d97cab6fd4a1b`

| cell | status | relied on |
|---|---|---|
| - | - | - |

## Family measurements, as judged (F 6.2)

Records: 0; none; without `tier_mix`: 0.

A cell or a neighbourhood that is not listed as admitted is refused. Admission of a trial between measured coordinates is decided by the lookup, not by this table.
