# Data Model (Phase 2, migration 586066533cf3)

Tables: `exchanges` (code PK-ish unique, timezone, calendar source/version/estimated),
`instruments` (stable internal UUID — Phase-1 BaseModel — exchange+primary_symbol
unique, type/currency/ISIN/sector/listing/delisting/status), `instrument_identifiers`
(per-provider symbol mappings with effective dates), `instrument_symbol_history`,
`market_indices` + `index_constituents` (effective-dated, weight NUMERIC),
`data_providers` (registry mirror), `historical_prices` (NUMERIC(20,6) OHLC/adj,
BigInteger volume, currency, layer RAW|STANDARDIZED, quality_flag,
adjustment_status, source_record_id→RAW, retrieval_timestamp, raw_payload JSON;
unique provider+symbol+date+layer; indexes instrument+date, provider+date),
`corporate_actions` (typed, ratio/amount NUMERIC), `trading_calendar_days`
(unique exchange+date), `ingestion_jobs` (status PENDING→COMPLETED/FAILED,
params/result/checkpoint JSON), `data_quality_issues`, `dataset_metadata`
(coverage snapshot per instrument+provider). Decimals used for all money/price
fields — no floats. Future fundamentals tables are NOT created (Phase 2 has no
fundamental data; architecture note only).
