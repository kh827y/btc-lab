# Data catalog and capture

This preparation is for measurement only, under the existing research policy. It does not activate v7 or calculate forward returns.

`data_catalog.py` resolves a single public upstream btc-market-data commit and reads fixed source paths at that SHA. It emits only metadata: source URL, byte SHA-256, retrieval time, adapter-defined coverage, frequency, unit, first/last valid timestamp and explicit unavailable rows. Missing FRED data is reported rather than substituted. Individual CVD venue counts distinguish source-marked completeness from the Coinbase ID proof; they do not assert complete trade coverage. L2 coverage uses the existing market/time/band-specific validator. No claims of original historical publication times.

Run `python data_catalog.py --out <new-report.json>` for a public coverage-only report. In the owner workspace, `run_data_catalog.bat` also inventories existing extended-history files and the rolling SQLite database (read-only), lists the presence of local research coverage reports, and stores raw public JSON snapshots by SHA-256 under ignored data/data_catalog/blobs. Older bytes are not replaced; each run gets a separate inventory report. Raw private/vendor files are not copied, provider keys are not read, local outcome tables are not opened. Research reports listed by name/size still need a separate coverage/provenance audit.

Current data preservation is split:
- Public upstream Git history retains the files its collectors commit, including past versions of rolling series, as long as that history remains available. A separate local raw capture adds redundancy but cannot retroactively create observations that were never collected.
- The existing local history.sqlite3 keeps latest revisions, not a complete vintage trail.
- The new capture is **manual**. Automatic recurring capture and new real-source collectors require separate approval/configuration; the existing autonomous runner cannot mount arbitrary local data or execute this command.
- First priorities for further coverage work: venue-separated spot trade flows; funding/OI across instruments; actual liquidation history, option IV/skew snapshots, and L2 with fixed source clocks; then macro release-vintage calendars and news/event archives. Do not download all tick-level history without a demonstrable need. Keep source licenses, exact timestamps and revision status distinct.

Cloud CI runs only public coverage measurement and synthetic tests. It uploads metadata, not market values or raw files. A successful run does not guarantee all sources are available.

## Recovering previous public revisions

`data_history_recovery.py` enumerates path commits at a pinned upstream SHA, with at most 12 API pages per path. It samples the first and last commit of each UTC day for FRED, spot CVD, derivatives and options archives. Existing adapters measure the union of valid timestamps and conflicting sampled values. The manifest records commit times, URLs, raw hashes, retrieval times and errors. Sampling can miss within-day versions, the list may be truncated and Git dates are not verified publication times. Run `run_data_recovery.bat` to retain these original public snapshots locally; without `--capture`, only coverage/provenance metadata is saved. No automatic schedule or protected-data access.
