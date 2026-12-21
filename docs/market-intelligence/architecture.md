# Market Intelligence Architecture (Phase 3)

`backend/app/intelligence/` on Phase-1/2 layers (no duplicate infra):
`core/` types/config/results/registry/errors/service-dispatch+persistence;
`calculations/` pure numpy functions (returns, trend, momentum, volatility,
volume, breadth, regimes, anomalies, correlation, sectors, scoring);
`repositories/` Phase-2 STANDARDIZED-bar access (as-of aware, tail-limited);
`services/` stock/market/sector/regime facades with validated loading;
`explainability.py` template interpretations bound to numeric fields;
`schemas/` Part-13 envelope; routes in `app/api/v1/endpoints/intelligence.py`.
Adjustment to the guide: schemas consolidated into `schemas/analysis.py`
(+ alias modules market/stock/sector/regime/anomaly per guide names) and a
single intelligence router file — documented deviation, same behaviour.
Guide's `tests/` under intelligence/ became repo-standard `backend/tests/`.
No Phase-4 indicators (RSI/MACD/ADX…), no ML, no frontend in this phase.
