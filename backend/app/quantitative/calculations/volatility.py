"""Volatility subsystem (Part 6). Daily-data statistics only — no intraday claims."""

import math

import numpy as np

from app.quantitative.calculations.returns import simple_returns


def rolling_std(returns: np.ndarray, window: int, ddof: int = 1) -> np.ndarray:
    """Trailing rolling sample std; shorter than input until window fills."""
    r = np.asarray(returns, dtype=float)
    if len(r) < window:
        return np.empty(0)
    windows = np.lib.stride_tricks.sliding_window_view(r, window)
    return windows.std(axis=1, ddof=ddof)


def volatility_stats(
    prices: np.ndarray,
    *,
    window: int = 20,
    trading_days_per_year: int = 252,
    benchmark_prices: np.ndarray | None = None,
) -> dict:
    rets = simple_returns(np.asarray(prices, dtype=float))
    factor = math.sqrt(trading_days_per_year)
    rolls = rolling_std(rets, window, ddof=1)
    daily = float(rets.std(ddof=1)) if len(rets) > 1 else None
    last_roll = float(rolls[-1]) if len(rolls) else None
    rank = None
    if len(rolls) > 1 and last_roll is not None:
        rank = float(np.mean(rolls[:-1] <= last_roll))
    expansion = None
    if len(rolls) >= 2 * window and window > 0:
        recent = float(np.mean(rolls[-window:]))
        prior = float(np.mean(rolls[-2 * window : -window]))
        expansion = recent / prior if prior > 0 else None
    stability = None
    if len(rolls) > 1 and float(np.mean(rolls)) > 0:
        stability = float(np.std(rolls, ddof=1) / np.mean(rolls))
    bench = {}
    if benchmark_prices is not None:
        brets = simple_returns(np.asarray(benchmark_prices, dtype=float))
        b_daily = float(brets.std(ddof=1)) if len(brets) > 1 else None
        bench = {
            "benchmark_daily_volatility": b_daily,
            "benchmark_annualized_volatility": b_daily * factor if b_daily is not None else None,
            "volatility_ratio": (daily / b_daily) if (daily is not None and b_daily) else None,
            "volatility_difference_annualized": (
                (daily - b_daily) * factor if (daily is not None and b_daily is not None) else None
            ),
        }
    return {
        "daily_volatility_full_sample": daily,
        "annualized_volatility_full_sample": daily * factor if daily is not None else None,
        "rolling_daily_volatility_last": last_roll,
        "rolling_annualized_volatility_last": last_roll * factor if last_roll is not None else None,
        "window_sessions": window,
        "annualization": f"daily * sqrt({trading_days_per_year})",
        "percentile_rank_vs_own_rolling_history": rank,
        "expansion_ratio_recent_vs_prior": expansion,
        "volatility_stability_cv": stability,
        "return_observations": len(rets),
        **bench,
    }
