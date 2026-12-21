# Stock (Instrument) Intelligence

Endpoints per instrument: overview (all sections + separate scores),
performance (1/5/21/63/126/252-session, total, YTD, drawdown), trend
(short/medium/long slope t-stats + SMAs), momentum (ROC 5/20/60, positive-day
share, acceleration), volatility (rolling-20 daily + annualised ×√252,
own-history percentile), relative-strength (aligned-date vs benchmark),
volume (relative volume, log-volume robust z, up-volume share),
price_structure is included inside overview (window extremes/range position;
"breakout" = at window extreme only, not a signal).
Analysis price = adj_close when provider-supplied else close (flagged in
limitations). Insufficient history → 422 INSUFFICIENT_DATA with counts.
