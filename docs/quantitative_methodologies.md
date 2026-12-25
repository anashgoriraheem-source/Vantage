# Quantitative Methodologies

Live catalogue: `GET /api/v1/quantitative/metrics/catalog` (and
`/methodologies`, same list) — each entry: formula, inputs, min observations,
assumptions, limitations. Methodology version `quant-1.0` stamps every result.
Analysis price = provider adj_close when supplied else close (Phase-2 policy,
surfaced in limitations). Annualisation default 252 trading days/year,
configurable per request (`trading_days_per_year` in QuantConfig; API default
252). Risk-free default warning when unset (0.0 assumed, stated). Windows are
trading sessions over stored bars; missing sessions are never zero-filled.
Conventions that matter: sample (ddof=1) vs population (ddof=0) both returned
in dispersion; excess (Fisher) kurtosis; Sortino downside deviation over ALL
periods; Calmar null when max drawdown = 0; beta/alpha from single-factor OLS
on aligned daily returns with model stated in output.
