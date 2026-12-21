# API Conventions (Phase 1)

- **Versioning:** prefix `/api/v1` (configurable via `API_PREFIX`); breaking changes bump major.
- **Endpoints:** `GET /api/v1/health` (liveness) · `/api/v1/system/status` (app vs DB health
  distinguished — DB down still 200 with `database.connected:false`) · `/system/version` ·
  `/system/capabilities` (implemented/planned/unavailable/disabled, honest).
- **Success:** resource schemas directly (`HealthResponse`, `SystemStatusResponse`,
  `VersionResponse`, `CapabilitiesResponse`); timestamps UTC ISO-8601 `Z`.
- **Errors:** `{success:false,error:{code,message,details},timestamp,request_id}` —
  validation 422 `VALIDATION_ERROR`, not-found 404 `RESOURCE_NOT_FOUND`,
  oversized 413 `REQUEST_TOO_LARGE`, DB 503 `DATABASE_ERROR`, unexpected 500 `INTERNAL_ERROR`.
  No stack traces or credentials in responses.
- **Request IDs:** send `X-Request-ID` to echo it, else server generates UUID;
  always returned as response header and embedded in error bodies/logs.
- **Security:** nosniff/DENY/no-referrer/no-store headers; content-length size cap
  (`MAX_REQUEST_SIZE_BYTES`); CORS & TrustedHost only when configured; docs gated by
  `ENABLE_DOCS`/environment. AuthN/AuthZ planned (Phase 9) — no fake auth in Phase 1.
