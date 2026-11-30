# STAT-02 conversion exercise: tables

**Spent seeds, builder designed afterwards, not binding.** A test of the builder; it decides nothing.

Matrix of this builder `72c912fd50ad1bd9fc3e1e3f1d54aea87cbd14fdd3abe168a0c962c37adf3eb5` (builder `b944a8dba11dac5241c24a58b14968533948c679bd1bca565fd639de699ad898`, rules `btc-lab/stat04-rules/1`), from the converted files of `report.json` (code `4d23cf48353ab7d4b8b30450f4eedd70b500a7ac408aab00f34b4efc99e71647`). STAT-02's matrix: `docs/lab/results/stat02/admissibility.json`.

## 1. Measured coordinates: this builder against STAT-02's cell

Each measured coordinate (class, horizon, bars, memory) is looked up here, and mapped to STAT-02's cell by `lab.stat02.cell_key`.

| class | use | STAT-02 cell is | coordinates | admitted here | refused here |
|---|---|---|---|---|---|
| exogenous | one_sided | failed | 975 | 0 | 975 |
| exogenous | one_sided | incomplete | 720 | 117 | 603 |
| exogenous | one_sided | no cell | 1 | 0 | 1 |
| exogenous | one_sided | validated | 107 | 77 | 30 |
| exogenous | two_sided | failed | 121 | 0 | 121 |
| exogenous | two_sided | incomplete | 1574 | 194 | 1380 |
| exogenous | two_sided | no cell | 1 | 0 | 1 |
| exogenous | two_sided | validated | 107 | 77 | 30 |
| responsive | one_sided | failed | 2044 | 0 | 2044 |
| responsive | one_sided | incomplete | 191 | 0 | 191 |
| responsive | one_sided | no cell | 1 | 0 | 1 |
| responsive | two_sided | failed | 952 | 0 | 952 |
| responsive | two_sided | incomplete | 1283 | 81 | 1202 |
| responsive | two_sided | no cell | 1 | 0 | 1 |
| price_path | one_sided | failed | 15 | 0 | 15 |
| price_path | one_sided | incomplete | 24 | 0 | 24 |
| price_path | one_sided | no cell | 41 | 0 | 41 |
| price_path | two_sided | incomplete | 39 | 0 | 39 |
| price_path | two_sided | no cell | 41 | 0 | 41 |

## 2. The cells STAT-02 validated

| STAT-02 cell | use | measured coordinates in it | admitted here | refused here, by ground |
|---|---|---|---|---|
| `exogenous|h28|bars1000|tau32` | one_sided | 14 | 7 | blocked 7 |
| `exogenous|h28|bars1000|tau32` | two_sided | 14 | 7 | blocked 7 |
| `exogenous|h28|bars3500|tau32` | one_sided | 14 | 14 | - |
| `exogenous|h28|bars3500|tau32` | two_sided | 14 | 14 | - |
| `exogenous|h28|bars500|tau32` | one_sided | 16 | 0 | blocked 16 |
| `exogenous|h28|bars500|tau32` | two_sided | 16 | 0 | blocked 16 |
| `exogenous|h7|bars1000|tau16` | one_sided | 14 | 14 | - |
| `exogenous|h7|bars1000|tau16` | two_sided | 14 | 14 | - |
| `exogenous|h7|bars2000|tau16` | one_sided | 14 | 14 | - |
| `exogenous|h7|bars2000|tau16` | two_sided | 14 | 14 | - |
| `exogenous|h7|bars3500|tau16` | one_sided | 14 | 14 | - |
| `exogenous|h7|bars3500|tau16` | two_sided | 14 | 14 | - |
| `exogenous|h7|bars500|tau16` | one_sided | 14 | 14 | - |
| `exogenous|h7|bars500|tau16` | two_sided | 14 | 14 | - |
| `exogenous|h90|bars3500|tau64` | one_sided | 7 | 0 | blocked 7 |
| `exogenous|h90|bars3500|tau64` | two_sided | 7 | 0 | blocked 7 |

## 3. What the conversion had to supply or could not write

| Item | Count |
|---|---|
| designs with bars taken from rows | 0 |
| designs without a usable simulation | 0 |
| family cells not convertible | 56 |
| null labels changed by stat02 matrix | 20 |
| price path simulations not run in single sections | 1664735 |
| records with apportioned sum t2 | 3332 |
| records with exact sum t2 | 862 |
| records with tau taken from the design | 11 |
| simulations in no record | 0 |
| sum t2 raised to its lower bound | 40 |

## 4. Family cells of the candidate (in no measurement file)

ICD-G needs the size of a family, one horizon, its class mix and, for this layer, its tiers. The report holds none of them, so no family record is written and every family is `eligible_not_validated`. The numbers criterion C3 reads are shown for the record.

| section | cell | design | searches | false at 5% | upper bound | false at 10% | upper bound | mean admitted members | null | C3 on these numbers |
|---|---|---|---|---|---|---|---|---|---|---|
| family_null | null_ar|grid|rows2500 | tier | 2000 | 104 | 6.262% | 189 | 10.811% | 98.1 | yes | validated |
| family_null | null_drift|grid|rows2500 | tier | 2000 | 85 | 5.225% | 181 | 10.387% | 97.9 | yes | validated |
| family_null | null_feedback|grid|rows2500 | tier | 2000 | 112 | 6.695% | 234 | 13.183% | 97.8 | yes | validated |
| family_null | null_garch|grid|rows2500 | tier | 2000 | 92 | 5.608% | 200 | 11.392% | 98.0 | yes | validated |
| family_null | null_iid|grid|rows2500 | tier | 2000 | 100 | 6.044% | 201 | 11.445% | 99.8 | yes | validated |
| family_null | null_persistent|grid|rows2500 | tier | 2000 | 101 | 6.099% | 193 | 11.023% | 87.6 | yes | validated |
| family_map | ar|stressmap|rows2500 | tier | 2000 | 76 | 4.730% | 138 | 8.095% | 28.0 | yes | validated |
| family_map | ar|stressmap|rows700 | tier | 2000 | 77 | 4.786% | 161 | 9.324% | 6.1 | yes | validated |
| family_map | drift100|stressmap|rows2500 | tier | 2000 | 96 | 5.827% | 196 | 11.181% | 27.5 | yes | validated |
| family_map | drift100|stressmap|rows700 | tier | 2000 | 108 | 6.479% | 217 | 12.289% | 6.2 | yes | validated |
| family_map | drift1400|stressmap|rows2500 | tier | 2000 | 97 | 5.881% | 178 | 10.228% | 27.1 | yes | validated |
| family_map | drift1400|stressmap|rows700 | tier | 2000 | 105 | 6.316% | 228 | 12.867% | 6.3 | yes | validated |
| family_map | drift400|stressmap|rows2500 | tier | 2000 | 104 | 6.262% | 211 | 11.973% | 26.9 | yes | validated |
| family_map | drift400|stressmap|rows700 | tier | 2000 | 127 | 7.505% | 234 | 13.183% | 6.2 | yes | failed |
| family_map | drift700|stressmap|rows2500 | tier | 2000 | 96 | 5.827% | 194 | 11.075% | 27.0 | yes | validated |
| family_map | drift700|stressmap|rows700 | tier | 2000 | 111 | 6.641% | 210 | 11.920% | 6.1 | yes | validated |
| family_map | garch|stressmap|rows2500 | tier | 2000 | 107 | 6.425% | 198 | 11.287% | 27.8 | yes | validated |
| family_map | garch|stressmap|rows700 | tier | 2000 | 130 | 7.666% | 248 | 13.917% | 6.1 | yes | failed |
| family_map | indep|stressmap|rows2500 | tier | 2000 | 103 | 6.207% | 206 | 11.709% | 28.7 | yes | validated |
| family_map | indep|stressmap|rows700 | tier | 2000 | 123 | 7.289% | 218 | 12.341% | 5.9 | yes | validated |
| family_resp | endo|columns|rows2500 | tier | 2000 | 131 | 7.720% | 246 | 13.812% | 18.6 | yes | failed |
| family_resp | endo|columns|rows700 | tier | 2000 | 115 | 6.858% | 229 | 12.920% | 4.6 | yes | validated |
| family_resp | weak|columns|rows2500 | tier | 2000 | 92 | 5.608% | 176 | 10.122% | 41.5 | yes | validated |
| family_resp | weak|columns|rows700 | tier | 2000 | 121 | 7.182% | 213 | 12.078% | 9.3 | yes | validated |
| family_slow_level | slow_regime100_drift0.003_rho0.9|level|rows2500 | tier | 2000 | 85 | 5.225% | 200 | 11.392% | 18.0 | yes | validated |
| family_slow_level | slow_regime400_drift0.003_rho0.98|level|rows2500 | tier | 2000 | 80 | 4.951% | 164 | 9.484% | 2.0 | yes | validated |
| family_slow_level | slow_regime400_drift0.003_rho0.995|level|rows2500 | tier | 2000 | 2 | 0.364% | 7 | 0.721% | 0.0 | yes | validated |
| family_slow_level | slow_regime700_drift0.003_rho0.995|level|rows2500 | tier | 2000 | 7 | 0.721% | 9 | 0.853% | 0.0 | yes | validated |
| family_slow_level | slow_regime700_drift0.003_rho0.995|level|rows4000 | tier | 2000 | 3 | 0.440% | 6 | 0.653% | 0.0 | yes | validated |
| family_slow_level | slow_regime700_drift0.003_rho0.999|level|rows2500 | tier | 2000 | 3 | 0.440% | 3 | 0.440% | 0.0 | yes | validated |
| family_slow_level | slow_regime700_drift0.0_rho0.999|level|rows2500 | tier | 2000 | 0 | 0.192% | 0 | 0.192% | 0.0 | yes | validated |
| family_slow_grid | slow_regime100_drift0.003_rho0.9|grid|rows2500 | tier | 2000 | 92 | 5.608% | 205 | 11.656% | 99.9 | yes | validated |
| family_slow_grid | slow_regime400_drift0.003_rho0.98|grid|rows2500 | tier | 2000 | 93 | 5.663% | 181 | 10.387% | 93.6 | yes | validated |
| family_slow_grid | slow_regime400_drift0.003_rho0.995|grid|rows2500 | tier | 2000 | 100 | 6.044% | 184 | 10.546% | 85.0 | yes | validated |
| family_slow_grid | slow_regime700_drift0.003_rho0.995|grid|rows2500 | tier | 2000 | 91 | 5.554% | 186 | 10.652% | 85.3 | yes | validated |
| family_slow_grid | slow_regime700_drift0.003_rho0.995|grid|rows4000 | tier | 2000 | 75 | 4.675% | 160 | 9.271% | 94.2 | yes | validated |
| family_slow_grid | slow_regime700_drift0.003_rho0.999|grid|rows2500 | tier | 2000 | 90 | 5.499% | 176 | 10.122% | 77.6 | yes | validated |
| family_slow_grid | slow_regime700_drift0.0_rho0.999|grid|rows2500 | tier | 2000 | 85 | 5.225% | 160 | 9.271% | 77.7 | yes | validated |
| family_flip | garch|pricemix|rows2500 | tier_flip | 1000 | 54 | 6.979% | 92 | 11.151% | 15.0 | yes | incomplete |
| family_flip | indep|pricemix|rows2500 | tier_flip | 1000 | 42 | 5.628% | 108 | 12.876% | 14.2 | yes | incomplete |
| family_power | break@0.06|grid|rows2500 | tier | 500 | 29 | 8.206% | 45 | 11.831% | 97.8 | no | none |
| family_power | break@0.12|grid|rows2500 | tier | 500 | 26 | 7.510% | 42 | 11.160% | 97.8 | no | none |
| family_power | delayed@0.06|grid|rows2500 | tier | 500 | 24 | 7.043% | 51 | 13.163% | 97.9 | no | none |
| family_power | delayed@0.12|grid|rows2500 | tier | 500 | 23 | 6.808% | 46 | 12.054% | 97.9 | no | none |
| family_power | interaction@0.06|grid|rows2500 | tier | 500 | 24 | 7.043% | 55 | 14.046% | 97.8 | no | none |
| family_power | interaction@0.12|grid|rows2500 | tier | 500 | 21 | 6.335% | 54 | 13.825% | 97.8 | no | none |
| family_power | linear@0.06|grid|rows2500 | tier | 500 | 14 | 4.645% | 37 | 10.033% | 97.9 | no | none |
| family_power | linear@0.12|grid|rows2500 | tier | 500 | 14 | 4.645% | 39 | 10.485% | 97.9 | no | none |
| family_power | missing@0.06|grid|rows2500 | tier | 500 | 25 | 7.277% | 51 | 13.163% | 68.5 | no | none |
| family_power | missing@0.12|grid|rows2500 | tier | 500 | 28 | 7.974% | 49 | 12.721% | 68.5 | no | none |
| family_power | regime@0.06|grid|rows2500 | tier | 500 | 17 | 5.377% | 43 | 11.384% | 98.1 | no | none |
| family_power | regime@0.12|grid|rows2500 | tier | 500 | 24 | 7.043% | 40 | 10.711% | 98.1 | no | none |
| family_power | threshold@0.06|grid|rows2500 | tier | 500 | 21 | 6.335% | 37 | 10.033% | 98.1 | no | none |
| family_power | threshold@0.12|grid|rows2500 | tier | 500 | 18 | 5.618% | 41 | 10.935% | 98.1 | no | none |
| family_power | ushape@0.06|grid|rows2500 | tier | 500 | 20 | 6.097% | 44 | 11.608% | 97.8 | no | none |
| family_power | ushape@0.12|grid|rows2500 | tier | 500 | 18 | 5.618% | 40 | 10.711% | 97.8 | no | none |
