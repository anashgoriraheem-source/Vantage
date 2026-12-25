# Quantitative Engine (Phase 4)

`backend/app/quantitative/`: pure `calculations/` (returns, dispersion,
volatility, drawdown, risk_metrics, benchmark, correlation_matrices,
timeseries, portfolio, ranking, uncertainty, catalog) ← `core/` (validated
PriceSeries via pandas alignment, QuantConfig, QuantResult envelope) ←
`services/quantitative_service.py` (loads Phase-2 STANDARDIZED bars through
the Phase-3 repository, validates, dispatches) ← `schemas/` + routes in
`app/api/v1/endpoints/intelligence.py`-style `quantitative.py`.
No network in calculations; no ML/prediction; no execution. Persistence:
`quant_runs` (migration 114a80c2287d) for POST compare/rank/portfolio runs
only (GETs compute ephemerally) — config hash + data fingerprint recorded.
Deviation from guide: scipy/statsmodels not introduced (normal-approx and
Fisher methods implemented and documented in uncertainty.py); pandas used
for date alignment, numpy for maths.
