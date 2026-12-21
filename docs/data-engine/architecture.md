# Data Engine Architecture (Phase 2)

Pipeline: SOURCE → PROVIDER CONNECTOR → RAW CAPTURE → SOURCE VALIDATION →
INSTRUMENT RECONCILIATION → NORMALISATION → DATA QUALITY → CORPORATE-ACTION-AWARE
PROCESSING (flags; no invented adjustments) → VALIDATED/STANDARDIZED STORAGE →
COVERAGE UPDATE → INGESTION REPORT (job row). Implemented in
`backend/app/data_engine/` (providers/, quality.py, calendar.py, coverage.py,
importers.py, ingestion.py, seed.py) on Phase-1 layers; routes stay thin,
persistence via `app/repositories/market_data.py`, queries via
`app/services/data_service.py`. Jobs execute synchronously (local practicality;
background execution is a later optimisation, job/checkpoint rows already support it).
Layers stored: RAW (provider originals + raw_payload, immutable) and
STANDARDIZED (normalised instrument/timestamp/currency, quality_flag,
adjustment_status). ANALYTICAL layer is Phase 4 — not implemented here.
