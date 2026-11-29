# Scientific lab — start here

This is an **inactive synthetic-only prototype**. Current research policy v6 remains in force; proposed v7 and PLAN-01 do not authorize real-outcome work.

- [Master development plan](MASTER_DEVELOPMENT_PLAN.md): architecture, file ownership, interfaces, 14 assignments and gates. Start with sections 5–7 for an assigned work package.
- [Workstreams](WORKSTREAMS.md): actual branch and integration status.
- [Handoff](HANDOFF.md): earlier implementation notes; PLAN-01 supplements its diagnosis, not its authorization.
- [Scientific rationale](SCIENTIFIC_RATIONALE.md), [benchmark](BENCHMARK.md), [contract and ledger](CONTRACT_AND_LEDGER.md), [evidence protection](EVIDENCE_PROTECTION.md): existing prototype.
- [Proposed policy](RESEARCH_POLICY_PROPOSED.md): inactive. [Active policy](../../RESEARCH_POLICY.md) governs.

Run `python -m pip install -r requirements-lab.txt` in an approved environment, then `python -m unittest discover -s tests -p 'test_lab_*.py'` and `python -m lab demo --out data/lab/demo-unique` from the root. Use a fresh output directory. Never run real market outcomes instead of a synthetic demo. PLAN-01 probes are diagnostic scripts; run only as part of an approved assignment. No new external API calls.
