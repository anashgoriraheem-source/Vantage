"""Return calculations. Definitions: simple returns P_t/P_{t-1}-1."""

import numpy as np

from app.intelligence.core.types import PriceBar


def daily_returns(bars: list[PriceBar]) -> list[float]:
    closes = np.array([float(b.price) for b in bars], dtype=float)
    if len(closes) < 2:
        return []
    return list(closes[1:] / closes[:-1] - 1.0)


def period_returns(bars: list[PriceBar], sessions_list: tuple[int, ...]) -> dict[str, float | None]:
    """Return over last k sessions for each k (None when history too short)."""
    out: dict[str, float | None] = {}
    for k in sessions_list:
        if len(bars) <= k:
            out[f"last_{k}_sessions"] = None
        else:
            start = float(bars[-1 - k].price)
            out[f"last_{k}_sessions"] = float(bars[-1].price) / start - 1.0 if start else None
    return out


def total_return(bars: list[PriceBar]) -> float | None:
    if len(bars) < 2:
        return None
    start = float(bars[0].price)
    return float(bars[-1].price) / start - 1.0 if start else None


def current_drawdown(bars: list[PriceBar]) -> dict:
    """Drawdown from running peak to last close, plus max drawdown in window."""
    closes = np.array([float(b.price) for b in bars], dtype=float)
    if len(closes) == 0:
        return {"current_drawdown": None, "max_drawdown": None, "peak_date": None}
    running_max = np.maximum.accumulate(closes)
    drawdowns = closes / running_max - 1.0
    min_idx = int(np.argmin(drawdowns))
    return {
        "current_drawdown": float(drawdowns[-1]),
        "max_drawdown": float(drawdowns[min_idx]),
        "max_drawdown_date": bars[min_idx].trading_date.isoformat(),
        "peak_price_in_window": float(running_max[-1]),
    }


def ytd_return(bars: list[PriceBar]) -> float | None:
    """Return from last bar of previous year (or first bar) to last bar."""
    if not bars:
        return None
    last_year = bars[-1].trading_date.year
    prior = [b for b in bars if b.trading_date.year < last_year]
    base = prior[-1] if prior else bars[0]
    start = float(base.price)
    return float(bars[-1].price) / start - 1.0 if start else None
