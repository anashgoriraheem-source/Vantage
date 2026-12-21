# Anomaly Detection

Robust z = 0.6745·(x−median)/MAD (threshold default 3.5, configurable) with
documented std fallback when MAD=0 (constant series). Detectors: PRICE_MOVE
(daily returns), GAP (open vs prior close), VOLUME (log1p volume),
VOLATILITY (rolling-20 vol), RELATIVE_PERFORMANCE (return − benchmark,
aligned dates; only when benchmark configured). Endpoints:
`/intelligence/anomalies{,/price,/volume,/volatility}` (instrument_id required).
Flags are observations requiring investigation — never signals, never causal
claims, nothing is deleted from stored data.
