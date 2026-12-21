# Provider System

`BaseProvider` (`providers/base.py`): capabilities enum (HISTORICAL_PRICES,
CURRENT_QUOTE, INSTRUMENT_METADATA, INDEX_DATA, CORPORATE_ACTIONS,
TRADING_CALENDAR, FUNDAMENTALS), `health()`, `fetch_historical_daily` (abstract),
best-effort meta, default UnsupportedProviderOperation for the rest — unsupported
operations always raise clearly, never fake success. `ProviderRegistry`:
register/list (priority order)/enabled/health_report; selection via
`ENABLED_DATA_PROVIDERS` (default `manual_import,yahoo`); no credentials in code —
Yahoo needs none; future keyed providers must read env via Settings.

Connectors: `ManualImportProvider` (local files only, priority 30),
`YahooFinanceProvider` (chart API, priority 20, mock-tested + live-verified),
`NseOfficialProvider`/`BseOfficialProvider` (priorities 10/11, registered but
**disabled/unavailable** — authorised channels not arranged; no scraping).
Retry/backoff: provider HTTP uses configured timeout (`PROVIDER_HTTP_TIMEOUT_SECONDS`);
job-level retry = re-execute same idempotent job (see ingestion-pipeline.md).
Rate limiting beyond timeout is not yet implemented (documented limitation).
