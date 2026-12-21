# Data Sources Registry (Phase 2 status)

Integration states are exact — a connector class existing ≠ operational.

| Provider | Type | Official site | Categories | Historical | Current | Auth | Rate limits | Licence notes | Integration status |
|---|---|---|---|---|---|---|---|---|---|
| manual_import | Local files | n/a (user-supplied) | Daily OHLCV via import | File-dependent | n/a | none | DATA_IMPORT_MAX_ROWS | User must hold rights to file | **VERIFIED** (CSV/JSON paths tested; Parquet blocked on dev machine by App Control DLL policy) |
| yahoo | Aggregator | https://finance.yahoo.com | Daily OHLCV, indices | Symbol-dependent (^NSEI verified live 2026-12-21) | Delayed/end-of-day bars only via chart API | none (UA header) | Unofficial endpoint; timeout only | Personal/research use; do NOT redistribute/commit data | **TESTED + LIVE-VERIFIED** (61 bars ingested locally) |
| nse_official | Exchange | https://www.nseindia.com | Indices, equities | Licence-gated | Registration-gated | varies | varies | Redistribution restricted | **DESIGNED ONLY — unavailable** (unreachable 2026-12-21: curl 000/timeout) |
| bse_official | Exchange | https://www.bseindia.com | Indices, equities | Licence-gated | varies | varies | varies | Redistribution restricted | **DESIGNED ONLY — unavailable** (authorised channel not arranged) |
| stooq (investigated, not integrated) | Aggregator | https://stooq.com | Daily OHLCV | varies | varies |none| Bot-check JS wall blocks automated fetch; circumvention prohibited → not integrated |

Research-register cross-reference: `00_PROJECT_MANAGEMENT/SOURCE_REGISTER.csv`
(SRC-IN-01..06, SRC-X-01..14) and `DATASET_REGISTER.csv` (DS-001..008).
Update frequency/licence fields there as authorised channels are arranged.
