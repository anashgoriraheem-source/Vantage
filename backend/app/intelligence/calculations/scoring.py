"""Transparent component scoring [-100, 100]. Components stay separate.

- trend_score: tanh(t_stat / 2) — slope significance scaled.
- momentum_score: tanh(ROC20 / (daily_vol*sqrt(20))) — vol-standardised move.
- relative_score: tanh(relative_return / (bench_vol*sqrt(window))).
- breadth_score: (pct_advancing + pct_above_sma50)/2 mapped to [-100,100].
Composite = equal-weight mean of AVAILABLE directional components (weights
configurable); reported only with >=2 components, else None. The volatility
classification is descriptive and is NOT blended into the directional score.
"""

import math

from app.intelligence.utils.normalization import bounded_score


def trend_score(t_stat: float | None) -> float | None:
    return None if t_stat is None or math.isinf(t_stat) else bounded_score(t_stat, 2.0)


def momentum_score(roc_20: float | None, daily_vol: float | None) -> float | None:
    if roc_20 is None or not daily_vol:
        return None
    return bounded_score(roc_20, daily_vol * math.sqrt(20))


def relative_score(
    rel_return: float | None, bench_daily_vol: float | None, window: int
) -> float | None:
    if rel_return is None or not bench_daily_vol:
        return None
    return bounded_score(rel_return, bench_daily_vol * math.sqrt(window))


def breadth_score(pct_advancing: float | None, pct_above_sma50: float | None) -> float | None:
    parts = [v for v in (pct_advancing, pct_above_sma50) if v is not None]
    if not parts:
        return None
    return round((sum(parts) / len(parts) - 0.5) * 200.0, 4)


def composite_score(
    components: dict[str, float | None], weights: dict[str, float] | None = None
) -> float | None:
    weights = weights or {}
    present = {k: v for k, v in components.items() if v is not None}
    if len(present) < 2:
        return None
    total_w = sum(weights.get(k, 1.0) for k in present)
    if total_w <= 0:
        return None
    return round(sum(v * weights.get(k, 1.0) for k, v in present.items()) / total_w, 4)
