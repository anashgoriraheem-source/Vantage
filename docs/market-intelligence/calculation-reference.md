# Calculation Reference

| Quantity | Formula | Missing-data behaviour |
|---|---|---|
| Simple return | P_t/P_{t-1}−1 (analysis price) | needs ≥2 bars |
| Period return (k sessions) | P_last/P_{last−k}−1 | null if ≤k bars |
| SMA | mean of last w closes | null if <w bars |
| Trend slope/t | OLS close~t; t=b/SE(b); flat-series guard | INSUFFICIENT <3 bars |
| Daily vol | sample std (ddof=1) of returns, rolling 20 | 0.0 until 2 returns |
| Annualised vol | daily × √252 (configurable) | — |
| Momentum ROCk | period return k | null if short |
| Relative return | aligned cumulative inst. return − benchmark return | null <3 aligned |
| Pearson/Spearman/cov | aligned daily returns (inner join) | null <3 / zero variance |
| Breadth AD ratio | advancing/declining | null if decliners=0 |
| Drawdown | close/running-max −1 | needs ≥1 bar |
| Robust z | 0.6745(x−median)/MAD (std fallback MAD=0) | null if scale 0 |

Windows are trading sessions over stored observations, never calendar gaps
filled. Annualisation (252) is a stated convention in config; change
`trading_days_per_year` to reproduce alternatives. Unit tests verify these
against hand-computed values (statistics module cross-check for volatility).
