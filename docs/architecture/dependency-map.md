# Dependency Map (Phase 1)

Direct runtime pins (verified install 2026-12-21, full freeze in
`backend/requirements-lock.txt`): fastapi 0.168.3 · uvicorn[standard] 0.58.0 ·
pydantic 2.14.4 · pydantic-settings 2.16.4 · SQLAlchemy 2.1.10 ·
alembic 1.20.1 · psycopg[binary] 3.3.10.
Dev: pytest 9.2.0 · httpx 0.29.0 · pytest-cov 7.1.0 · ruff 0.17.8 · mypy 2.5.0.

```
app.main ──► core.config/logging/middleware/security/exceptions
         ──► api.v1.router ──► endpoints ──► services.system_service ──► schemas/domain
         ──► database.session/health ──► models.base (SQLAlchemy)
migrations/env.py ──► core.config.Settings + models.base.metadata
tests ──► app.main.create_app (isolated settings) + alembic API
```

ML/data-science stacks (pandas, sklearn, torch, …) are deliberately absent in
Phase 1 per directive; each later phase adds only what it verifies.
