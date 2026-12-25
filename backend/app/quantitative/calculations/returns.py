"""Return mathematics (Part 5). Simple = P_t/P_{t-1}-1; log = ln ratio."""

import math

import numpy as np


def simple_returns(prices: np.ndarray) -> np.ndarray:
    p = np.asarray(prices, dtype=float)
    if len(p) < 2:
        return np.empty(0)
    return p[1:] / p[:-1] - 1.0


def log_returns(prices: np.ndarray) -> np.ndarray:
    p = np.asarray(prices, dtype=float)
    if len(p) < 2:
        return np.empty(0)
    return np.log(p[1:] / p[:-1])


def cumulative_growth(prices: np.ndarray, initial: float = 100.0) -> np.ndarray:
    """Growth-of-notional path aligned to prices (first point = initial)."""
    p = np.asarray(prices, dtype=float)
    if len(p) == 0:
        return np.empty(0)
    return initial * p / p[0]


def cumulative_return(prices: np.ndarray) -> float | None:
    p = np.asarray(prices, dtype=float)
    if len(p) < 2 or p[0] == 0:
        return None
    return float(p[-1] / p[0] - 1.0)


def period_returns(prices: np.ndarray, sessions: tuple[int, ...]) -> dict[str, float | None]:
    p = np.asarray(prices, dtype=float)
    out: dict[str, float | None] = {}
    for k in sessions:
        if len(p) <= k or p[-1 - k] == 0:
            out[f"last_{k}_sessions"] = None
        else:
            out[f"last_{k}_sessions"] = float(p[-1] / p[-1 - k] - 1.0)
    return out


def non_overlapping_period_returns(
    prices: np.ndarray, per_year_sessions: int
) -> dict[str, float | None]:
    """Weekly(5)/monthly(21)/quarterly(63)/annual(252) session-labelled proxies.

    Labels are session counts on the stored daily series — they are NOT
    calendar week/month aggregations and are named accordingly by callers.
    """
    return period_returns(prices, (5, 21, 63, max(1, per_year_sessions)))


def annualized_return(prices: np.ndarray, trading_days_per_year: int = 252) -> float | None:
    """Geometric annualisation from session count: (P_end/P_start)^(td/n)-1.

    n = number of return intervals. None when <2 prices.
    """
    p = np.asarray(prices, dtype=float)
    if len(p) < 2 or p[0] <= 0 or p[-1] <= 0:
        return None
    intervals = len(p) - 1
    exponent = trading_days_per_year / intervals
    return float((p[-1] / p[0]) ** exponent - 1.0)


def rolling_returns(prices: np.ndarray, window: int) -> np.ndarray:
    """Trailing window simple returns; leading entries NaN-free (shorter)."""
    p = np.asarray(prices, dtype=float)
    if len(p) <= window:
        return np.empty(0)
    return p[window:] / p[:-window] - 1.0


def rolling_cagr(prices: np.ndarray, window: int, trading_days_per_year: int = 252) -> np.ndarray:
    p = np.asarray(prices, dtype=float)
    if len(p) <= window:
        return np.empty(0)
    ratios = p[window:] / p[:-window]
    return np.power(ratios, trading_days_per_year / window) - 1.0


def aggregate_returns(returns: np.ndarray) -> float:
    """Compound a return series: prod(1+r)-1 (0.0 for empty)."""
    r = np.asarray(returns, dtype=float)
    if len(r) == 0:
        return 0.0
    return float(np.prod(1.0 + r) - 1.0)


def safe_float(value: float | None) -> float | None:
    if value is None:
        return None
    value = float(value)
    return value if math.isfinite(value) else None
