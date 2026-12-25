# Risk Metrics

Definitions (see catalog endpoint for the machine-readable version):
Sharpe = mean(excess)/std_sample(excess)·√td, rf converted geometrically
(per-period rf = (1+rf_ann)^(1/td)−1); near-zero vol (≤1e-12) → null, never inf.
Sortino uses downside deviation √mean(min(0,r−MAR)²) over ALL periods.
Calmar = CAGR/|maxDD|, null when maxDD=0. Information ratio =
mean(active)/std(active)·√td on aligned returns. Treynor only with valid beta.
Plus tracking error, upside/downside capture (compounded over benchmark
up/down days), gain-to-pain, return-to-volatility.
Live check (NIFTY 50 local, rf=0 assumed + warned): Sharpe 2.499, Sortino
4.249, Calmar 9.034, maxDD −5.18%. All historical measurements, not forecasts.
Endpoints: `.../volatility`, `.../drawdown`, `.../risk-metrics` (+uncertainty block).
