# VANTAGE — System Architecture (Phase 1)

Research corpus (repo dirs 01–27, `00_PROJECT_MANAGEMENT/`) feeds the engineering
system under `backend/`. Phase 1 = backend foundation only; market data,
quant, ML, education, portfolio are later phases and are reported as
`planned` by `/api/v1/system/capabilities` — never claimed operational early.

```
HTTP client ──► FastAPI (presentation: api/v1)
                  │  Depends → services (application)
                  ▼              │            │
             schemas (API)   domain enums/   repositories (Phase 2+)
                             exceptions/     database (SQLAlchemy/Alembic)
                             protocols       core: config/logging/middleware/security
SQLite (local) / PostgreSQL (production) via DATABASE_URL; Alembic owns DDL.
```

Research-to-implementation traceability (Phase 1 items): source/dataset/claim
registers → capabilities honesty + no-fabrication rule (Rule 1); methodology in
`00_PROJECT_MANAGEMENT/RESEARCH_METHODOLOGY.md` → domain enums (Part 12) and
error/logging standards. No research figures are used by Phase-1 code.
