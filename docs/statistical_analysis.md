# Statistical Analysis

Descriptive module: mean/median/min/max/range, population+sample variance/std,
moment skewness, Fisher excess kurtosis, percentiles (linear interpolation),
IQR, MAD, sign frequencies, 3σ extreme frequency; <30 obs triggers warnings.
Time-series: SMA/EMA (α=2/(w+1), seeded at first price), rolling median/std/
quantiles, streaks, autocorrelations lags 1–10, trend persistence (share of
closes above trailing SMA). Benchmark: OLS beta/alpha (+SE, rolling beta
stability), active return, tracking error, capture ratios. Uncertainty:
normal-approx mean CI/t-test (H0: mean=0 stated), Fisher-z correlation CI,
beta CI, seeded bootstrap mean CI (deterministic). Assumptions (iid where
stated) travel with every result; significance ≠ persistence/economic meaning.
Endpoints: `.../statistics`, `.../distribution`, `.../time-series`,
`.../benchmark-analysis`, `.../beta-alpha`, `.../tracking-error`.
