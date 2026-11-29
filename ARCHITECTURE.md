# BTC-Lab — project map

Current navigation, not a change in research policy. Read only the modules relevant to the assigned task. For scientific development use the exact scope and interface ownership in [PLAN-01](docs/lab/MASTER_DEVELOPMENT_PLAN.md). The plan is a proposal; real-outcome work remains blocked unless expressly authorized under the active policy.

| Area | Files / directories | Status |
|---|---|---|
| Scientific foundation | `lab/`, `tests/test_lab_*.py`, `docs/lab/`, `requirements-lab.txt` | Synthetic-only prototype; active development target |
| Statistical engine / policy | `lab/spec.py`, `lab/features.py`, `lab/evaluate.py`, `lab/engine.py`, `lab/comparators.py`, `lab/policy.py` | Protected scientific paths; changes only within reviewed assignments |
| Evidence and experiment records | `lab/access.py`, `lab/ledger.py`, `lab/ledger_tools.py` | Prototype; physical process isolation not yet verified |
| Benchmark and search | `lab/benchmark.py`, `lab/worlds.py`, `lab/search.py`, `docs/lab/plan01/` | Synthetic diagnostics; do not treat as market validation |
| Data acquisition / coverage | `collect_*.py`, `acquisition_dates.py`, `binance_daily.py`, `binance_minute.py`, `spot_archive_probe.py`, `spot_hourly_archive.py`, `data_catalog.py`, `data_history_recovery.py`, `extended_history.py` | Separate data-only workstream; DATA-22 checkpoint; current-date acquisition distinct from research eligibility; source rights gates |
| Shared data preparation and context | `research_prices.py`, `research_daily_usd.py`, `research_early_usd.py`, `research_derivative_sources.py`, `research_derivative_panel.py`, `live_derivatives.py`, `live_macro*.py`, `market_state.py`, `spot_breadth.py` | Existing tools; some paths pinned by studies; consult DATA.md and registry before changes |
| Market panel | `app.py`, `data_logic.py`, `history_*.py`, `depth_*.py`, `PANEL_README.md` | Existing independent local UI; not a research engine |
| Legacy studies / registered work | `research_cpi*.py`, `research_buy*.py`, `research_oi*.py`, `research_gate.py`, other study-specific `research_*.py`, root protocol/lock files | Historical record, closed or restricted to exact registry authorization; no general reruns, no edits to locked files |
| Prospective journals | `forecast_journal.py`, `buy_journal.py`, `risk_journal.py`, receipts and protocols, `research_decision_sheet.py` | Independent frozen operational protocols; no modification by lab workers |
| Earlier model pilots | `research_controller.py`, `research_provider.py`, `research_tools.py`, `research_metadata.py`, `research_protocol_design.py`, `research_credentials.py`, `AGENT_CONTROLLER.md` | Earlier bounded pilots, not autonomous laboratory; paid launches not authorized by the plan |
| Owner-side development | `hoplite_multi.py`, `hoplite_bridge.py`, `local_runner.py`, `local_docker.py`, `local_relay.py`, `docker_*_task.py`, `refresh_local_bridge.py`, `browser_bridge/`, `.github/workflows/` | Coordinator-owned; do not expand permissions, runner mounts, jobs or network without approval |
| Local artifacts | `data/` (see .gitignore) | Owner-local archives, keys, reports; never expose them to workers |
| Entry points | `btc_lab.bat`, `*.bat`, [LAUNCHERS.md](docs/LAUNCHERS.md) | Menu and compatibility launchers; old paths retained intentionally |

## Layout policy

Keep existing paths and public interfaces stable: locked protocols include exact filenames and Git blob hashes; tests, workflows, Windows launchers and local runner jobs can also depend on the root layout. Do not move/delete a legacy file merely because it is old. Add new scientific modules in `lab/` within task ownership; avoid new root-level scripts unless necessary. Changes to data paths require a dedicated migration with compatibility checks. Do not reorganize or rewrite a locked study. The independent monitor repository is out of scope.

[Historical architecture and detailed implementation notes](https://github.com/kh827y/btc-lab/blob/966725bcc783fc6108a1b7ee42069047bda70844/ARCHITECTURE.md) remain available at the original commit. They describe earlier stages, not a current task list.
