# Portfolio Mathematics (research only)

`POST /quantitative/portfolio/analyze|backtest`, `GET .../portfolio/metrics`
(comma-separated ids/weights). Weights validated: finite, long-only by default
(negatives rejected), must sum to 1 within 1e-6 — NEVER silently normalised.
Two labelled paths: daily-rebalanced (r_p,t = Σ w_i·r_i,t on common dates) and
buy-and-hold (weights drift: Σ w_i0·P_i,t/P_i,0). Outputs: cumulative/annualised
returns both conventions, variance w′Σw, volatility, Euler vol contributions,
return contributions, drawdown, Sharpe/Sortino, beta/correlation vs benchmark,
HHI/effective-N concentration. Hand-verified test: +10%/−10% pair at 50/50 →
daily-rebalanced 0.0%, buy-and-hold +3.0%, HHI 0.5, contributions sum to vol.
No execution, no recommendations; historical simulation only.
