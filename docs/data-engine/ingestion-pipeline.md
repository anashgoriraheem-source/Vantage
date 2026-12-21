# Ingestion Pipeline & Jobs

`IngestionService` (`data_engine/ingestion.py`): provider fetch or file import →
resolve/create instrument (+provider identifier) → sort → quality validation →
RAW insert (immutable) → STANDARDIZED promotion unless INVALID → quality issues
recorded → batch commits every 500 rows with `last_trading_date` checkpoint →
coverage refresh (`dataset_metadata`) → job COMPLETED/FAILED with counts.
Idempotency key `(provider_id, provider_symbol, trading_date, layer)`: re-runs
insert 0 rows (live-verified: Yahoo ^NSEI re-run duplicates_skipped=122, inserted 0).
Jobs: `POST /data/ingestion/jobs` creates+executes (sync), `GET` list/detail;
`IngestionService.retry_job` re-executes FAILED/CANCELLED jobs (API retry endpoint
not exposed in Phase 2 — service-level only). Manual import:
`POST /data/import` (exactly one of csv_text/json_text/parquet_base64, `dry_run`
preview counts without writes). Partial failure mid-batch keeps committed batches;
job records FAILED + error type/message (truncated, secret-free).
Parquet: requires importable pyarrow; on the dev machine Windows Application
Control blocks pyarrow's DLL → importer returns a clear "parquet unavailable"
error and CSV/JSON path is used (documented limitation, not silent failure).
