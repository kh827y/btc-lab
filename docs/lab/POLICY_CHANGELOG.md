# Research policy changelog

The verbatim text of every earlier version stays in `RESEARCH_POLICY.md`. Policy v7 is a
proposal (`RESEARCH_POLICY_PROPOSED.md`); it does not edit that file. When the owner activates
v7, `RESEARCH_POLICY.md` is to be kept unchanged under the name `RESEARCH_POLICY_HISTORY.md`.

This working copy is at `498a2c4`, which contains v2–v5. Version v6 was added in the official
repository at `797fbab`…`78e5daf` and is summarised here from the review of that commit; its
verbatim text arrives with the import and must be preserved the same way.

## History

| Version | Date | Trigger | What it established |
|---|---|---|---|
| v2 | 27 Nov 2026 | Fable review of `a7cf7a7` | Decisions D1–D3 instead of generic factor scores. Initial factor screening closed. Registration before confirmation: one primary comparison, baseline, horizon, useful effect, stopping rule. Mandatory synthetic gate. At most three confirmatory studies per quarter. Retrospective registry, append-only future. |
| v3 | 28 Nov 2026 | Fable 5.2 audit of `e353aeb` | Halt to new fitted logistic families, factor screens, historical OI confirmation, OI gates and paid agent pilots. Synthetic gate no longer required for descriptive work. Count distinct episodes; no mechanical independence claims. Decision-support priority. |
| v4 | 28 Nov 2026 | Astra audit of `a1c7b91` | Decision-first: one real purchase decision (now, +7 days, split) on equal budget and common end date. DECISION-PILOT-v1. Next historical study must be a distinct question, not a retune. Event pilot with publication, receipt and execution times. |
| v5 | 28 Nov 2026 | Fable 5.2 synthesis at `bb2295e` | Market-state sheet, competing readings, dated falsifiers, evidence grouped by mechanism, qualitative confidence only. Earlier failures are failures of specific methods, not proof that forecasting is impossible. No broad historical acquisition or forward-return screens. |
| v6 | 28 Nov 2026 | Fable 5.2 Extra High review of `498a2c4` | Practical-use pilot: weekly shadow review for six weeks, capital commitment separated from timing and size, provisional spot-age tiers, deferral of new factors, fitted models, generic order-book work and agent infrastructure. |
| v7 (proposed) | 28 Nov 2026 | Owner decision to build an autonomous research laboratory; this implementation | Five evidence levels with enforced zones. Free, automatically recorded exploration. Family-level selection adjustment admitted by benchmark. Freeze, independence grades and additive error accounting for confirmation. Protected core. Reopening conditions. |

## What v7 keeps, changes and retires

| Earlier provision | In v7 | Reason |
|---|---|---|
| Decisions D1–D3, equal budget, common end date, owner sets tolerances (v2, v4) | Kept (§1, §7) | They define practical usefulness. |
| Frozen BUY/RISK journals, DECISION-PILOT-v1, weekly shadow reviews (v2–v6) | Kept unchanged (§12) | Prospective commitments. |
| Negative results preserved; no retroactive registration claims (v2) | Kept (§3.6, §12) | — |
| Distinguish measurement, association, causal attribution and actionable forecast (v5) | Kept and formalised as five levels (§2) | — |
| Count episodes and clusters, no mechanical effective sample size (v3, v5) | Kept (§4); overlap is now removed by construction for return targets (§5.1) | Measured: tests on overlapping labels with estimated long-run variance over-reject. |
| No LLM arithmetic, probabilities or code execution (v2–v6) | Kept (§11) | — |
| "No mass search", "no autonomous factor discovery", halt to factor screens and fitted models (v2, v3, v5, v6) | **Replaced** by free exploration inside zones with automatic accounting (§3) | The prohibitions protected against unaccounted search. The ledger, zones and grades now provide that protection directly, so the search itself no longer needs to be forbidden. |
| Mandatory synthetic gate per study (v2), suspended for descriptive work (v3) | **Replaced** by method admission on a shared benchmark (§5.6) | One measured method serves every study; per-study gates were costly and both attempts failed for lack of power. |
| At most three confirmatory studies per quarter (v2) | **Retired** as a scientific rule (§6.5) | A count does not control error. Replaced by declared α, its running sum and fresh-data requirements. |
| No reopening of 2024+ outcomes for confirmation (v4) | Kept and enforced: 2024 onward is the restricted reserve (§8) | Now a mounted-snapshot boundary instead of an instruction. |
| Closed families (FLOW, VALUE, FUND, OI, MACRO, COMB, CPI rule) "stop" (v2) | **Changed** to explicit reopening conditions (§10) | Individual failures do not close data categories. |
| No paid agent pilots (v3–v6) | Moved to administrative limits (§9, §11) | Spending is a resource decision, not a validity rule. Still requires an owner budget. |
| Deferral of agent infrastructure and new data (v6) | Unaffected by v7 | Sequencing decisions for the owner; v7 defines evidence rules only. |
