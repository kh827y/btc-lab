# Windows launcher index

Start with `btc_lab.bat` for the common actions. The menu calls existing launchers; no automatic jobs, journal issuance, paid calls, or research execution. Close the panel before updating. Use the specific script only when requested; a listed file is not permission to run it.

All 67 original launchers are retained at their original paths to preserve compatibility with existing instructions, tests, imports, protocols and owner workflows. The additional menu is the preferred entry point. Acquisition resumed by explicit owner instruction; source permission checks remain in force. Data-only tools may use network and local storage; never send keys or private archives.

## Daily navigation / transport

- `update.bat`
- `start_windows.bat`
- `hoplite_multi.bat`
- `sync_hoplite.bat`
- `import_hoplite.bat`
- `setup_local_runner.bat`
- `refresh_local_bridge.bat`

## Data-only tools (check current DATA.md and ROADMAP first)

- DATA-37: `btc_lab.bat` option S previews the supplemental batch and requires Y. Binance OI April–September 2026, OKX funding March 2022–October 2026 (56 file months), and OKX spot November 20–26 2026 only if all seven file days are not already verified in report inventory. Up to 516 source requests including cached files, bounded per-stage response bodies and a 256 MiB compressed spot archive cap (plus up to seven 1 MiB candle responses). No automatic retries; stop subsequent stages of a failed provider, continue independent providers. Reuses checked caches. Partial OI grids remain explicit; funding source-rate validation does not establish realized-rate semantics. No Bybit retries, minute downloads or repeat of options 7/9. Immutable stage checkpoints and metadata-only `summary.json` in `data/supplemental_history_batch/<UTC run>/`, including final coverage inventory. CLI `python collect_supplemental_history.py` previews; add `--download` only after explicit review. No research or runner permission changes.

- DATA-36: existing offline coverage inventory (menu 8) now includes timestamped spot archive pilot reports and content-addressed OKX local batch reports, per venue and date scope. Checks linked raw archive, hourly product and candle response hashes, counts file-day hours/trades and candle-volume reconciliation; does not read market outcomes or emit price/volume values, infer direction from total volume, or claim independent source verification. OKX file-day UTC+8, Bybit UTC; no automatic merge or cross-file continuity claim. Missing report does not imply missing archive. Existing bounded OKX owner acquisition retained; no new Bybit network route or repeated blocked requests.

- DATA-35: `python collect_okx_funding.py --start 2024-01-01 --end 2025-01-01` previews an OKX BTC-USDT-SWAP funding archive batch (one to twelve completed UTC+8 file months, earliest March 2022; split at Jan 2024). Add `--download` only after explicit review. Existing single-month mode unchanged. Reuse validated cache; max 24 requests and 24 MiB charged response-body bytes, 512 MiB free disk guard, one-second spacing. Stops on source error or unknown schema, preserving raw-only files; no automatic retries, reference API calls, constant interval assumptions or claim of realized-rate semantics. Writes local immutable batch metadata and existing monthly reports; older and recent monthly reports included in offline inventory. Personal research only, no redistribution or research eligibility.

- DATA-34: `python collect_market_history.py --oi-start 2026-04-01` previews six months of OI-only backfill (April–September 2026). Optional `--oi-months 1` through `6` allows earlier completed ranges from January 2024, ending before the already acquired October 2026 pilot. Add `--download` only after review. Reuses verified monthly futures/premium archive caches; no spot/minute download, no automatic retries, stops network stages on first source failure; coverage inventory and metadata summary retained in the existing market_history_batch location. Preview upper bound for default scope: 390 requests, 195*(2 MiB+4 KiB) response bytes, actual requests lower if caches verified. No new runner access or research eligibility.

- DATA-33: `btc_lab.bat` option 9 previews a fixed grouped market-history plan, then requires Y. Spot compact hourly Binance BTCUSDT from Aug 17 2017 through Nov 28 2026, monthly futures price/premium Jan 2024–Oct 2026, five-minute OI only Oct 2026, and two offline minute comparison months (June 2018 and January 2025). Recent stages first; existing verified cache reused, no minute downloads or automatic retries, provider failure stops remaining network stages; ordinary incomplete grids remain explicit and do not stop next stage. The preview lists request and response-body upper bounds; no hard disk quota. Summary and immutable stage checkpoints in `data/market_history_batch/<UTC run>/`, with offline coverage metadata from DATA-30 including compact spot batch hashes. Send only summary.json if requested, not raw files. CLI `python collect_market_history.py --compare-minutes` previews, add `--download` only for explicit execution. No runner or research permission changes.

- DATA-32: `python batch_binance_spot_hourly.py --start 2024-01-01 --end 2025-01-01` previews up to one calendar year (366 days), maximum 48 compact 1h archives, end exclusive, split at 2024-01-01. Add `--download` to acquire explicitly. For full history use separate consecutive annual ranges beginning 2017-08-17, with final partial month daily files. Uses original checksum-verified cache, at most 96 requests and 48*(1 MiB + 4 KiB) charged response bytes, one-second request spacing, 512 MiB free disk guard, no retries, explicit unattempted/partial entries, immutable `batch-*.json` report. No 1m network downloads. To independently derive complete hours from existing minute files and compare same-label cached compact archives, use the existing `run_binance_minute_hourly.bat` or `python binance_minute_hourly.py --start ... --end ...` offline; preserve both reports and discrepancies, do not select or fill one series with the other. Daily/minute versus monthly/compact comparisons require matching archive labels; no claim of independent venue confirmation or full trade history. No research eligibility.

- DATA-31: `python batch_recent_derivatives.py --start 2024-01-01 --end 2025-01-01` previews up to 12 completed months of Binance USD-M BTCUSDT hourly traded candles and premium; add `--download` to acquire explicitly. For OI, use `--start 2026-10-01 --end 2026-11-01 --include-oi` (up to 31 days, end exclusive, containing calendar months must be completed). Uses existing validated cache, 128 requests and 128 MiB charged response-body budget per run, 512 MiB free disk guard, one-second delay, stops on first source error with no retry. Source-specific partial grid and unattempted months are reported, never filled; no hard disk quota, no PIT or research eligibility. Retains prior pilot reports and writes compatible per-month reports plus `batch-*.json` in the existing recent derivatives folder. Preview is offline. No automatic runner or owner invocation.

- `btc_lab.bat` option 8 — offline DATA-30 metadata report for the reviewed recent archive groups; verifies content-addressed report and linked snapshot/raw/product hashes where available, lists reported coverage counts and vintages separately, does not read or export market values, does not perform network requests, and does not establish historical publication time or recompute completeness. Writes `data/local_acquisition_coverage/report-*.json`.

- `btc_lab.bat` option 7 — DATA-29 reviewed recent archive batch, shows the fixed plan before explicit confirmation. Downloads Coin Metrics pinned and gap pilot, Explore21, recent DVOL, Binance funding completed months through October 2026, plus limited Binance derivatives and OKX funding samples. Does not download complete OI or OKX spot history, run research, or change runner permissions. Fixed cutoff 28 Nov 2026. Stops later commands for a provider after command failure, continues independent providers. Local immutable checkpoints, logs and `summary.json` under `data/local_acquisition_batch/<UTC run>/`. Summary contains command status only, not proof of coverage; use source-specific audit reports for counts. Keep raw data and logs local. Macro archives and minute processing remain separate existing commands. No automatic dependency installation. CLI preview: `python collect_local_acquisition.py`; execute only with `--download`.

- `run_macro_archives.bat` — offline local retention inventory or explicit download of the verified macro archive groups; preserves existing paths. RUC download requires openpyxl==3.1.5 (install manually in .venv if missing).
- `run_bea_archive.bat` — complete BEA GDP/PCE archive acquisition, cache reuse and coverage report; no research authorization.

- `download_daily_usd.bat`
- `download_history.bat`
- `download_minutes.bat`
- `run_data_catalog.bat`
- `run_data_recovery.bat`
- `run_derivative_panel.bat`
- `run_derivative_sources.bat`
- `run_dvol_data.bat`
- `run_early_history.bat`
- `run_effr_data.bat`
- `run_h10_data.bat`
- `run_h41_data.bat`
- `run_live_derivatives.bat`
- `run_market_state.bat`
- `run_recent_board.bat`
- `run_recent_macro.bat`
- `run_recent_policy.bat`
- `run_spot_hourly_pilot.bat`
- `run_binance_minute_hourly.bat` — offline complete-hour taker-volume derivation from existing minute ZIPs; separate pre/post-2023 outputs.
- `run_okx_spot_batch.bat` — explicit seven-day OKX local pilot, 256 MiB compressed budget; no automatic research.
- `run_treasury_data.bat`

## Synthetic-only demonstration

- `run_lab_demo.bat`

## Independent journals (existing protocols only; no duplicate issuance)

- `run_buy_journal.bat`
- `run_risk_journal.bat`
- `run_forecast_journal.bat`

## Suspended source — DO NOT RUN

- `run_alfred.bat`

## Prior paid agent pilots — DO NOT RUN without new owner authorization

- `run_agent_protocol.bat`
- `run_agent_review.bat`
- `run_agent_smoke.bat`

## Retired one-off import

- `import_panel.bat`

## Legacy study launchers — retain for reproducibility; no reruns unless specifically authorized by the active policy and registry

- `prepare_cpi.bat`
- `run_absorb_outcomes.bat`
- `run_absorb_preflight.bat`
- `run_buy_audit.bat`
- `run_buy_development.bat`
- `run_buy_final.bat`
- `run_buy_risk.bat`
- `run_comb_development.bat`
- `run_cpi_calendar.bat`
- `run_cpi_coinbase.bat`
- `run_cpi_development.bat`
- `run_cpi_diagnostics.bat`
- `run_cpi_final.bat`
- `run_delever_outcomes.bat`
- `run_delever_preflight.bat`
- `run_drawdown.bat`
- `run_dvol.bat`
- `run_dvol_context.bat`
- `run_extended_description.bat`
- `run_flow_development.bat`
- `run_fomc_packages.bat`
- `run_fund_development.bat`
- `run_macro_development.bat`
- `run_oi_development.bat`
- `run_oi_gate.bat`
- `run_oi_readiness.bat`
- `run_risk_reference.bat`
- `run_synthetic_gate.bat`
- `run_trend_break_comparison.bat`
- `run_trend_break_preflight.bat`
- `run_trend_recovery.bat`
- `run_value_development.bat`

See [README](../README.md), [DATA](../DATA.md), [policy](../RESEARCH_POLICY.md), [registry](../RESEARCH_REGISTRY.json), [local runner](../LOCAL_RUNNER.md) and [transport](HOPLITE_MULTI.md). Historical usage is at the [original README](https://github.com/kh827y/btc-lab/blob/966725bcc783fc6108a1b7ee42069047bda70844/README.md). Before removing or relocating any launcher, inspect all path dependencies and frozen study locks and run a dedicated compatibility check.
