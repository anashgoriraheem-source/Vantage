"""Volatility intelligence. Annualisation: daily_vol * sqrt(trading_days).

Classification uses the instrument's OWN rolling-volatility percentile
(low <25th, normal 25–75th, elevated 75–90th, extreme >90th) — no universal
thresholds are asserted across markets.
"""

import math

import numpy as np

from app.intelligence.calculations.returns import daily_returns
from app.intelligence.core.types import PriceBar
from app.intelligence.utils.normalization import percentile_rank


def rolling_volatility(bars: list[PriceBar], window: int = 20) -> list[float]:
    rets = np.array(daily_returns(bars), dtype=float)
    out: list[float] = []
    for i in range(len(rets)):
        start = max(0, i - window + 1)
        segment = rets[start : i + 1]
        out.append(float(segment.std(ddof=1)) if len(segment) >= 2 else 0.0)
    return out


def volatility_profile(
    bars: list[PriceBar],
    *,
    window: int = 20,
    trading_days_per_year: int = 252,
    benchmark_bars: list[PriceBar] | None = None,
) -> dict:
    rolls = rolling_volatility(bars, window)
    daily = rolls[-1] if rolls else None
    factor = math.sqrt(trading_days_per_year)
    history = rolls[:-1] if len(rolls) > 1 else []
    rank = percentile_rank(history, daily) if (daily is not None and history) else None
    if rank is None:
        classification = "UNKNOWN"
    elif rank < 0.25:
        classification = "LOW"
    elif rank < 0.75:
        classification = "NORMAL"
    elif rank < 0.90:
        classification = "ELEVATED"
    else:
        classification = "EXTREME"
    expansion = None
    if len(rolls) >= 2 * window and window > 0:
        recent = float(np.mean(rolls[-window:]))
        prior = float(np.mean(rolls[-2 * window : -window]))
        expansion = recent / prior if prior > 0 else None
    bench_daily = bench_ann = None
    if benchmark_bars:
        bench_rolls = rolling_volatility(benchmark_bars, window)
        if bench_rolls:
            bench_daily = bench_rolls[-1]
            bench_ann = bench_daily * factor
    return {
        "window_sessions": window,
        "daily_volatility": daily,
        "annualized_volatility": daily * factor if daily is not None else None,
        "annualization": f"daily * sqrt({trading_days_per_year})",
        "percentile_rank_vs_own_history": rank,
        "classification": classification,
        "expansion_ratio_recent_vs_prior": expansion,
        "benchmark_daily_volatility": bench_daily,
        "benchmark_annualized_volatility": bench_ann,
        "observations": len(bars),
    }
