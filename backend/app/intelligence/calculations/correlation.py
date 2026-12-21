"""Cross-instrument relationships on date-aligned returns (inner join).

Correlation is association, never causation. Insufficient aligned pairs are
reported, not padded or forward-filled.
"""

import numpy as np

from app.intelligence.calculations.returns import daily_returns
from app.intelligence.core.types import PriceBar


def align_returns(a: list[PriceBar], b: list[PriceBar]) -> tuple[list[float], list[float], list]:
    ra = {bar.trading_date: r for bar, r in zip(a[1:], daily_returns(a), strict=False)}
    rb = {bar.trading_date: r for bar, r in zip(b[1:], daily_returns(b), strict=False)}
    common = sorted(set(ra) & set(rb))
    return [ra[d] for d in common], [rb[d] for d in common], common


def _ranks(values: list[float]) -> np.ndarray:
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(len(values), dtype=float)
    sorted_vals = [values[i] for i in order]
    i = 0
    while i < len(sorted_vals):
        j = i
        while j + 1 < len(sorted_vals) and sorted_vals[j + 1] == sorted_vals[i]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0  # 1-based average rank for ties
        for k in range(i, j + 1):
            ranks[order[k]] = avg_rank
        i = j + 1
    return ranks


def pearson(x: list[float], y: list[float]) -> float | None:
    if len(x) < 3:
        return None
    xa, ya = np.array(x, dtype=float), np.array(y, dtype=float)
    if xa.std() == 0 or ya.std() == 0:
        return None
    return float(np.corrcoef(xa, ya)[0, 1])


def spearman(x: list[float], y: list[float]) -> float | None:
    if len(x) < 3:
        return None
    return pearson(list(_ranks(x)), list(_ranks(y)))


def covariance(x: list[float], y: list[float]) -> float | None:
    if len(x) < 2:
        return None
    return float(np.cov(np.array(x, dtype=float), np.array(y, dtype=float), ddof=1)[0, 1])


def correlation_profile(a: list[PriceBar], b: list[PriceBar], *, rolling_window: int = 20) -> dict:
    xs, ys, dates = align_returns(a, b)
    rolling = None
    if len(xs) >= rolling_window:
        rolling = pearson(xs[-rolling_window:], ys[-rolling_window:])
    return {
        "aligned_observations": len(xs),
        "first_aligned_date": dates[0].isoformat() if dates else None,
        "last_aligned_date": dates[-1].isoformat() if dates else None,
        "pearson": pearson(xs, ys),
        "spearman": spearman(xs, ys),
        "covariance_daily_returns": covariance(xs, ys),
        f"rolling_pearson_{rolling_window}": rolling,
        "note": "association only; dates inner-joined, no filling",
    }


def relative_performance(a: list[PriceBar], b: list[PriceBar], *, sessions: int) -> dict:
    """Period returns on each series' own last `sessions`, plus aligned diff."""

    def _ret(bars):
        if len(bars) <= sessions:
            return None
        start = float(bars[-1 - sessions].price)
        return float(bars[-1].price) / start - 1.0 if start else None

    ra, rb = _ret(a), _ret(b)
    xs, ys, dates = align_returns(a, b)
    aligned_diff = None
    if len(xs) > sessions:
        aligned_diff = float(
            np.prod([1 + v for v in xs[-sessions:]]) - np.prod([1 + v for v in ys[-sessions:]])
        )
    return {
        "sessions": sessions,
        "instrument_return": ra,
        "benchmark_return": rb,
        "relative_return_unaligned": (ra - rb) if (ra is not None and rb is not None) else None,
        "relative_return_aligned_dates": aligned_diff,
        "aligned_observations": len(xs),
        "note": "prefer aligned_dates when calendars differ",
    }
