# Testing (Phase 3)

Run (from `backend/`): `.venv\Scripts\python.exe -m pytest` (coverage gate 80%),
`-m ruff check app tests scripts`, `-m mypy app`, `scripts/verify_backend.py`,
`scripts/run_intelligence_demo.py` (real local DB demo).
Unit: hand-computed returns/volatility (statistics cross-check), slope/flat
guards, perfect/negative correlation, aligned-date handling, MAD anomalies,
scoring tanh values, regime UNKNOWN/bullish, explainability strings.
Integration/API: deterministic SYNTHETIC seeded DB (130 sessions × 4
instruments incl. short-history + spiked series) covering every endpoint,
422 insufficient, 404 missing, analyze persistence + cache-hit id reuse.
Edge cases covered: flat series, duplicates rejected at load validation,
zero decliners AD ratio null, MAD=0 fallback, missing benchmark, <30-bar regime.
Coverage at Phase-3 completion: 91.51% total (74 tests) — see commit report.
