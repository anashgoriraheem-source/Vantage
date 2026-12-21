# Data Quality Engine

Pure deterministic rules (`data_engine/quality.py`), synthetic-tested:
NONPOSITIVE_PRICE, HIGH_LT_LOW, OHLC_OUT_OF_RANGE (open/close outside
[low,high]), NEGATIVE_VOLUME, MISSING_CURRENCY → severity error, flag INVALID
(RAW kept, no STANDARDIZED promotion). Warnings (standardized but flagged):
FUTURE_DATE, LARGE_MOVE (>DATA_ANOMALY_MOVE_PCT=25% vs previous close →
SUSPECTED_ANOMALY), REPEATED_CLOSE_STREAK (≥5 identical closes →
CORPORATE_ACTION_REVIEW), DUPLICATE_IN_BATCH/DUPLICATE. Flags enum: VALID,
SUSPECTED_ANOMALY, MISSING (reserved/coverage), DUPLICATE, INVALID, UNVERIFIED
(reserved), CORPORATE_ACTION_REVIEW. Anomalies are NEVER deleted — genuine
crashes/failed-series remain stored RAW with issues in `data_quality_issues`
(inspect via GET /data/quality/issues, summary via /quality/summary).
Live Yahoo ingest: 61 bars, 0 issues (real result, not a rule guarantee).
