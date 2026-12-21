# Data Engine Troubleshooting

| Symptom | Likely cause | Action |
|---|---|---|
| Provider status `unavailable` (nse_official) | Designed-only connector | Use manual_import with legally obtained files, or arrange authorised NSE channel |
| Yahoo job FAILED "disabled by configuration" | ENABLED_DATA_PROVIDERS lacks yahoo | Set `ENABLED_DATA_PROVIDERS=manual_import,yahoo` in backend/.env |
| Yahoo job FAILED HTTP 429/timeout | Unofficial endpoint rate/availability | Retry later; check /data/providers/yahoo/status; do not hammer |
| Import parse_errors list non-empty | Bad rows (date/number/missing cols) | Fix rows per error messages; dry_run=true to preview safely |
| Parquet import "parquet unavailable" | pyarrow DLL blocked (Windows App Control) or missing | Use CSV/JSON on that machine; `pip install pyarrow` where permitted |
| Coverage expected=null | No trading calendar rows stored | Import/generate calendar (estimated flag visible); never weekday-guess silently |
| /market/status UNKNOWN | No calendar for date | Same as above — status is honest, not an error |
| Duplicate rows after re-import | — | By design none: re-runs report duplicates_skipped; check provider+symbol+date key |
| Tables missing errors | Migrations not applied | `python -m alembic upgrade head` from backend/ |
