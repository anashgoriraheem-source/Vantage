"""Rolling time-series statistics (Part 11). Trailing only — no look-ahead."""

import numpy as np

from app.quantitative.calculations.correlation_matrices import pearson_value
from app.quantitative.calculations.returns import simple_returns


def sma_series(prices: np.ndarray, window: int) -> np.ndarray:
    p = np.asarray(prices, dtype=float)
    if len(p) < window:
        return np.empty(0)
    return np.convolve(p, np.ones(window) / window, mode="valid")


def ema_series(prices: np.ndarray, window: int) -> np.ndarray:
    """EMA seeded at first price, alpha = 2/(window+1), full-length output."""
    p = np.asarray(prices, dtype=float)
    if len(p) == 0:
        return np.empty(0)
    alpha = 2.0 / (window + 1.0)
    out = np.empty_like(p)
    out[0] = p[0]
    for i in range(1, len(p)):
        out[i] = alpha * p[i] + (1 - alpha) * out[i - 1]
    return out


def rolling_median_series(values: np.ndarray, window: int) -> np.ndarray:
    v = np.asarray(values, dtype=float)
    if len(v) < window:
        return np.empty(0)
    return np.array([np.median(v[i : i + window]) for i in range(len(v) - window + 1)])


def rolling_quantile_series(values: np.ndarray, window: int, q: float) -> np.ndarray:
    v = np.asarray(values, dtype=float)
    if len(v) < window:
        return np.empty(0)
    return np.array([np.quantile(v[i : i + window], q) for i in range(len(v) - window + 1)])


def streaks(returns: np.ndarray) -> dict:
    r = np.asarray(returns, dtype=float)
    signs = np.sign(r)
    max_up = max_down = cur_up = cur_down = 0
    for s in signs:
        if s > 0:
            cur_up += 1
            cur_down = 0
        elif s < 0:
            cur_down += 1
            cur_up = 0
        else:
            cur_up = cur_down = 0
        max_up = max(max_up, cur_up)
        max_down = max(max_down, cur_down)
    current = 0
    if len(signs):
        last = signs[-1]
        for s in signs[::-1]:
            if s == last and s != 0:
                current += 1
            else:
                break
        if last == 0:
            current = 0
    return {
        "max_up_streak": int(max_up),
        "max_down_streak": int(max_down),
        "current_streak_signed": int(current if signs[-1] > 0 else -current) if len(signs) else 0,
    }


def autocorrelations(returns: np.ndarray, lags: tuple[int, ...] = (1, 2, 3, 5, 10)) -> dict:
    r = np.asarray(returns, dtype=float)
    out: dict[str, float | None] = {}
    for lag in lags:
        if len(r) <= lag + 2:
            out[f"lag_{lag}"] = None
        else:
            out[f"lag_{lag}"] = pearson_value(list(r[:-lag]), list(r[lag:]))
    return out


def time_series_summary(
    prices: np.ndarray,
    *,
    window: int = 20,
    trading_days_per_year: int = 252,
    tail_points: int = 50,
) -> dict:
    p = np.asarray(prices, dtype=float)
    rets = simple_returns(p)
    sma = sma_series(p, window)
    ema = ema_series(p, window)
    roll_vol = (
        np.array(
            [
                float(rets[i - window + 1 : i + 1].std(ddof=1)) if i + 1 >= window else np.nan
                for i in range(len(rets))
            ]
        )
        if len(rets) >= 2
        else np.empty(0)
    )
    persistence = None
    if len(sma) and len(p) >= window:
        aligned_sma = sma[-len(p[-len(sma) :]) :] if False else sma
        closes_aligned = p[window - 1 :]
        if len(closes_aligned) == len(aligned_sma):
            persistence = float(np.mean(closes_aligned > aligned_sma))
    return {
        "window": window,
        "sma_last": float(sma[-1]) if len(sma) else None,
        "ema_last": float(ema[-1]) if len(ema) else None,
        "rolling_median_return_last": (
            float(rolling_median_series(rets, window)[-1])
            if len(rolling_median_series(rets, window))
            else None
        ),
        "rolling_volatility_last_daily": float(roll_vol[-1]) if len(roll_vol) else None,
        "rolling_volatility_last_annualized": (
            float(roll_vol[-1] * np.sqrt(trading_days_per_year)) if len(roll_vol) else None
        ),
        "autocorrelations": autocorrelations(rets),
        "streaks": streaks(rets),
        "trend_persistence_above_sma_share": persistence,
        "tail": {
            "sma": [round(float(v), 6) for v in sma[-tail_points:]],
            "ema": [round(float(v), 6) for v in ema[-tail_points:]],
            "points": int(min(tail_points, len(sma))),
        },
        "note": "trailing windows only; SMA tail aligns to closes[window-1:]",
    }
