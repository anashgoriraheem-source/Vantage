# Market Regimes

Deterministic rules over trailing window (default 60 sessions): features =
slope t-stat, rolling-20 vol percentile rank (own history), drawdown.
Order: <30 obs → UNKNOWN; vol-rank≥0.90 & |t|<2 → HIGH_VOLATILITY_UNCERTAIN;
rank≥0.90 & |t|≥2 → HIGH_VOLATILITY_TRENDING; |t|≥2 → BULLISH/BEARISH_TRENDING;
|t|<1 & rank≤0.25 → LOW_VOLATILITY_CONSOLIDATION; |t|<1 → RANGE_BOUND;
else TRANSITIONAL. Direction reported separately. No probabilities are
fabricated (deterministic system). `/regimes/history` recomputes trailing
regimes per bar; `/transitions` derives changes + prior durations.
Live check (NIFTY 50, 61 bars): BULLISH_TRENDING, t=16.38, drawdown −2.25%.
Thresholds are documented heuristics, not predictively validated.
