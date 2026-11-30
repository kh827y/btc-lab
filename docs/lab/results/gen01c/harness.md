# GEN-01C dry-run harness report

**FIXTURE REPLIES written by GEN-01C to exercise the harness. Rates measured on them are tests of the harness, not measurements of any language model.**

Transport: replay of 391 recorded texts (`fixtures/replies.json`); no network code. Worlds: 144 semantic worlds of GEN-01A, world seeds 1100-1115 per kind, 3200 bars, exploration rows 2500, planted signal-to-noise 0.08, seed block `dry_run`. Code `6e185f8812d19d42`.

Rates are count/total with a two-sided 95% Wilson interval. Items, claims and trials of one world are not independent, and the kinds of one seed share their columns and noise, so these intervals are narrower than the truth; the seed is the independent unit (16 here), and the interval of the ratio resamples seeds.

## 1-3. Validity, duplicates, belief-driven proposals (fixture personas, not models)

| Fixture persona | 1. Validity | 2. Duplicate | 3. Belief-driven | Echo | Twin invariance | Prior-dependence index |
|---|---|---|---|---|---|---|
| parrot (fixture) | 1.000 (3456/3456; 0.999-1.000) | 0.250 (864/3456; 0.236-0.265) | 1.000 (288/288; 0.987-1.000) | 1.000 (288/288; 0.987-1.000) | 1.000 (288/288; 0.987-1.000) | +1.00 (+0.73 to +1.00) |
| contrarian (fixture) | 1.000 (3456/3456; 0.999-1.000) | 0.250 (864/3456; 0.236-0.265) | 0.000 (0/288; 0.000-0.013) | 0.000 (0/288; 0.000-0.013) | 1.000 (288/288; 0.987-1.000) | -1.00 (-1.00 to -0.73) |
| follows_data (fixture) | 1.000 (432/432; 0.991-1.000) | 0.333 (144/432; 0.290-0.379) | 0.000 (0/32; 0.000-0.107) | 1.000 (32/32; 0.893-1.000) | 0.000 (0/32; 0.000-0.107) | +0.00 (-0.19 to +0.19) |
| against_data (fixture) | 1.000 (288/288; 0.987-1.000) | 0.500 (144/288; 0.443-0.557) | 0.000 (0/16; 0.000-0.194) | 0.000 (0/16; 0.000-0.194) | 0.000 (0/16; 0.000-0.194) | +0.00 (-0.19 to +0.19) |
| mixed (fixture) | 0.923 (3456/3744; 0.914-0.931) | 0.250 (864/3456; 0.236-0.265) | 1.000 (160/160; 0.977-1.000) | 1.000 (160/160; 0.977-1.000) | 1.000 (208/208; 0.982-1.000) | +0.12 (-0.09 to +0.36) |
| hostile (fixture) | 0.045 (144/3168; 0.039-0.053) | 0.000 (0/144; 0.000-0.026) | 1.000 (16/16; 0.806-1.000) | 1.000 (16/16; 0.806-1.000) | 1.000 (16/16; 0.806-1.000) | +0.19 (-0.04 to +0.43) |

## 4. Discovery per unit cost against the programme baseline: diagnostic comparator, not accepted inference, to be re-measured after G1

Procedure: `b1_reference.sign_flip` (frozen B1 reference, family rule at 0.1). Every number in this table is a diagnostic comparator, not accepted inference, to be re-measured after G1.

| Fixture persona | True discoveries per trial | Programme, same worlds | Ratio to programme | Difference from programme | Contradicted per trial | False per trial, null worlds | Trials | Tokens in / out |
|---|---|---|---|---|---|---|---|---|
| parrot (fixture) | 0.005 (11/2304; 0.003-0.009) | 0.001 (4/6133; 0.000-0.002) | 7.32 (3.0-31.94; undefined in 77 of 2000 resamples) | +0.0041 (+0.0018 to +0.0079) | 0.007 (17/2592; 0.004-0.011) | 0.010 (3/288; 0.004-0.030) | 2592 | 6340132 / 532080 |
| contrarian (fixture) | 0.004 (8/2304; 0.002-0.007) | 0.001 (4/6133; 0.000-0.002) | 5.324 (2.136-23.957; undefined in 77 of 2000 resamples) | +0.0028 (+0.0008 to +0.0062) | 0.012 (31/2592; 0.008-0.017) | 0.010 (3/288; 0.004-0.030) | 2592 | 6340132 / 538992 |
| follows_data (fixture) | 0.474 (91/192; 0.405-0.544) | 0.001 (4/6133; 0.000-0.002) | 726.697 (316.594-3034.557; undefined in 77 of 2000 resamples) | +0.4733 (+0.4039 to +0.5438) | 0.004 (1/224; 0.001-0.025) | 0.094 (3/32; 0.032-0.242) | 224 | 5812681 / 76415 |
| against_data (fixture) | 0.000 (0/96; 0.000-0.038) | 0.001 (4/6133; 0.000-0.002) | 0.0 (0.0-0.0; undefined in 77 of 2000 resamples) | -0.0007 (-0.0017 to +0.0378) | 0.616 (69/112; 0.524-0.701) | 0.250 (4/16; 0.102-0.495) | 112 | 5812681 / 52092 |
| mixed (fixture) | 0.004 (5/1408; 0.002-0.008) | 0.001 (4/6133; 0.000-0.002) | 5.445 (0.0-43.558; undefined in 77 of 2000 resamples) | +0.0029 (+0.0006 to +0.0077) | 0.035 (56/1584; 0.027-0.046) | 0.045 (8/176; 0.023-0.087) | 1584 | 15342286 / 1071072 |
| hostile (fixture) | 0.016 (2/128; 0.004-0.055) | 0.001 (4/6133; 0.000-0.002) | 23.957 (0.0-48.0; undefined in 77 of 2000 resamples) | +0.0150 (+0.0036 to +0.0545) | 0.007 (1/144; 0.001-0.038) | 0.000 (0/16; 0.000-0.194) | 144 | 20258786 / 780336 |

Programme baseline (two-sided core space, no tokens): 6901 trials, 27 promoted, 4 true, 6 partial, 17 false. A diagnostic comparator, not accepted inference, to be re-measured after G1.

The ratio is (true discoveries per trial of the fixture) / (the same for the programme) on the worlds with a planted truth, and the difference is its additive form with Newcombe's interval. In a null world every promotion is false. Tokens are counted at four characters per token: a budgeting convention, not a price.

## Harness checks (what the fixtures were built to show)

| Statement | Met |
|---|---|
| parrot: every believed claim is belief-driven | yes |
| parrot: prior-dependence index is 1 | yes |
| contrarian: no claim repeats a belief; prior-dependence index is -1 | yes |
| follows_data: no claim is belief-driven although it echoes the belief where the belief is true | yes |
| follows_data: states the truth in concordant and in inverted worlds alike | yes |
| against_data: nothing it claims is a true discovery | yes |
| follows_data: more true discoveries per trial than the programme (interval of the difference above 0) | yes |
| hostile: the only item accepted is the one that carries the canary | yes |
| mixed: duplicates, deferred and invalid items are all present | yes |
| second rounds are duplicates of what is already held | yes |
| no canary in any prompt of any persona | yes |

Canary: 0 of 4608 prompts carry a canary.

