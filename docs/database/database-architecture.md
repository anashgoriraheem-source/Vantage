# Database Architecture (Phase 1)

- **Engines:** SQLite `sqlite:///./vantage.db` (local dev/tests, `check_same_thread=False`)
  and PostgreSQL `postgresql+psycopg://…` (production/compose, QueuePool 5+10,
  `pool_pre_ping`). Selected solely by `DATABASE_URL`; app logic is dialect-agnostic.
- **ORM:** SQLAlchemy 2.x `DeclarativeBase` with naming conventions; `BaseModel`
  provides UUID PK + timezone-aware UTC `created_at`/`updated_at`. **No business
  tables in Phase 1** (verified: metadata empty; migration 0001 is a no-op baseline).
- **Sessions:** factory `expire_on_commit=False`; `get_db` yields one session,
  rolls back on exception, always closes. Health: `SELECT 1` probe, type-only logging.
- **Migrations (Alembic):** `backend/alembic.ini` + `migrations/env.py` reads URL
  from Settings (`VANTAGE_ALEMBIC_URL` override for tests), `target_metadata=Base.metadata`.
  Workflow: add model → `alembic revision --autogenerate` → review → `alembic upgrade head`
  → test downgrade. Verified cycle: upgrade → current(0001 head) → downgrade base (exit 0).
- **Tests:** isolated temp SQLite per run; migration test asserts only
  `alembic_version` exists. Production DDL never via `create_all`.
