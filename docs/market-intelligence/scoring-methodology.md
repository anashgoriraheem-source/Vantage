# Scoring Methodology

Component scores in [-100,100] via 100·tanh(statistic/scale): trend
(t-stat/2), momentum (ROC20/(daily_vol·√20)), relative strength
(relative return/(benchmark daily vol·√window)), breadth
(mean of advancing-share & above-SMA50-share mapped from [0,1]).
Volatility classification stays descriptive/separate. Composite =
equal-weight mean of AVAILABLE directional components (weights configurable
in code via `composite_score(weights=...)`), returned only with ≥2 components
else null with limitation. Missing inputs are explicit (null + reason).
Scores describe stored windows; they are not predictions and carry no
validated predictive claim.
