# Data Reconciliation

Policy (implemented as storage/provenance guarantees; automated cross-provider
comparison reports are a Phase-4+ refinement): every provider's observation is
preserved as its own RAW row keyed by provider — a second provider never
overwrites the first. STANDARDIZED rows are per-provider too, linked to their
RAW source_record, so discrepancies remain visible side-by-side via
/instruments/{id}/history (filterable by date; provider_id in each row).
Comparability checklist before drawing any cross-provider conclusion: timestamp/
session definition, instrument mapping (instrument_identifiers), adjustment
convention (adjustment_status), currency, trading-date. No "primary provider
wins" auto-merge exists in Phase 2 — deliberate, to avoid silently privileging
one vendor. Reconciliation history = ingestion jobs + quality issues + raw_payload.
