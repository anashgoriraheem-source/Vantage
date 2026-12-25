# Quantitative API

Base `/api/v1/quantitative`. Envelope every response: metric, instrument_id,
benchmark_id, period{start,end}, observation_frequency, sample_count,
methodology, annualization, data_quality, result{…}, interpretation,
warnings[], limitations[], config_hash, calculation_id (POSTs), calculated_at.
Errors use Phase-1 envelope: 404 unknown instrument/provider, 422
INSUFFICIENT_DATA / BENCHMARK_MISSING / VALIDATION_ERROR (weights, metric).

GET instruments/{id}/returns|cumulative-performance|annualized-performance|
volatility|drawdown|risk-metrics|statistics|distribution|time-series|
benchmark-analysis|beta-alpha|tracking-error
(?window=&benchmark_id=&as_of=&risk_free_rate=&mar=)
POST correlation-matrix|covariance-matrix {instrument_ids, common_only}
POST compare {instrument_ids, benchmark_instrument_id?, risk_free_rate_annual?} (persisted)
POST rank {…, primary_metric, weights?} (persisted; missing primary metric unranked-last)
POST portfolio/analyze|backtest {weights{instrument_id: w}, benchmark_instrument_id?, long_only} (persisted)
GET portfolio/metrics?instrument_ids=&weights=&benchmark_id=
GET metrics/catalog · methodologies · configuration
Demo: `backend/scripts/run_quant_demo.py` (local DB, real ingested series).
