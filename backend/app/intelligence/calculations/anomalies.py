"""Anomaly detection via robust (MAD) z-scores. Flagged ≠ signal ≠ cause."""

import math

import numpy as np

from app.intelligence.calculations.correlation import align_returns
from app.intelligence.calculations.returns import daily_returns
from app.intelligence.calculations.volatility import rolling_volatility
from app.intelligence.core.types import PriceBar


def robust_z_scores(values: list[float]) -> list[float | None]:
    """0.6745*(x-median)/MAD; None where scale is 0 or too few points.

    Degenerate MAD=0 (e.g. constant returns) falls back to the sample
    standard deviation as scale — documented, still flag-only.
    """
    if len(values) < 5:
        return [None] * len(values)
    arr = np.array(values, dtype=float)
    median = float(np.median(arr))
    mad = float(np.median(np.abs(arr - median)))
    scale = mad if mad > 0 else float(arr.std(ddof=1)) if len(arr) > 1 else 0.0
    if scale == 0:
        return [None] * len(values)
    return [float(0.6745 * (v - median) / scale) for v in values]


def _flagged(dates, values, zs, threshold, kind, detail_key):
    out = []
    for d, v, z in zip(dates, values, zs, strict=False):
        if z is not None and abs(z) >= threshold:
            out.append(
                {
                    "date": d.isoformat() if hasattr(d, "isoformat") else str(d),
                    "kind": kind,
                    detail_key: v,
                    "robust_z": round(z, 4),
                    "threshold": threshold,
                    "note": "observation requiring investigation; no cause inferred",
                }
            )
    return out


def price_anomalies(bars: list[PriceBar], threshold: float = 3.5) -> list[dict]:
    rets = daily_returns(bars)
    dates = [b.trading_date for b in bars[1:]]
    return _flagged(dates, rets, robust_z_scores(rets), threshold, "PRICE_MOVE", "daily_return")


def gap_anomalies(bars: list[PriceBar], threshold: float = 3.5) -> list[dict]:
    gaps = []
    dates = []
    for prev, cur in zip(bars[:-1], bars[1:], strict=False):
        gaps.append(float(cur.open) / float(prev.price) - 1.0 if prev.price else 0.0)
        dates.append(cur.trading_date)
    return _flagged(dates, gaps, robust_z_scores(gaps), threshold, "GAP", "gap_return")


def volume_anomalies(bars: list[PriceBar], threshold: float = 3.5) -> list[dict]:
    pairs = [(b.trading_date, b.volume) for b in bars if b.volume is not None]
    if len(pairs) < 5:
        return []
    logs = [math.log1p(float(v)) for _, v in pairs]
    dates = [d for d, _ in pairs]
    return _flagged(dates, logs, robust_z_scores(logs), threshold, "VOLUME", "log1p_volume")


def volatility_anomalies(bars: list[PriceBar], threshold: float = 3.5) -> list[dict]:
    rolls = rolling_volatility(bars, 20)
    dates = [b.trading_date for b in bars]
    # Alignment: rolling vol for bar i uses returns up to i; lengths differ by
    # one (returns start at bar 1) — align to bars[1:].
    aligned_dates = dates[1:] if len(dates) == len(rolls) + 1 else dates[: len(rolls)]
    return _flagged(
        aligned_dates,
        rolls,
        robust_z_scores(rolls),
        threshold,
        "VOLATILITY",
        "rolling_daily_volatility",
    )


def relative_anomalies(
    bars: list[PriceBar], benchmark_bars: list[PriceBar], threshold: float = 3.5
) -> list[dict]:
    xs, ys, dates = align_returns(bars, benchmark_bars)
    diffs = [x - y for x, y in zip(xs, ys, strict=False)]
    return _flagged(
        dates,
        diffs,
        robust_z_scores(diffs),
        threshold,
        "RELATIVE_PERFORMANCE",
        "return_minus_benchmark",
    )
