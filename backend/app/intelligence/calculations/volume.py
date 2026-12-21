"""Volume/liquidity intelligence. Volume != order-book liquidity (no depth data)."""

import math

import numpy as np

from app.intelligence.calculations.returns import daily_returns
from app.intelligence.core.types import PriceBar


def _robust_z(value: float, series: list[float]) -> float | None:
    if len(series) < 3:
        return None
    arr = np.array(series, dtype=float)
    median = float(np.median(arr))
    mad = float(np.median(np.abs(arr - median)))
    if mad == 0:
        return None
    return float(0.6745 * (value - median) / mad)


def volume_profile(bars: list[PriceBar], window: int = 20) -> dict:
    volumes = [float(b.volume) for b in bars if b.volume is not None]
    if not volumes or bars[-1].volume is None:
        return {
            "available": False,
            "reason": "volume not present in stored bars",
            "observations": len(bars),
        }
    last = float(bars[-1].volume)
    trailing = volumes[-window:] if len(volumes) >= window else volumes
    avg = float(np.mean(trailing)) if trailing else None
    log_vols = [math.log1p(v) for v in volumes]
    z = _robust_z(math.log1p(last), log_vols[:-1]) if len(log_vols) > 3 else None
    rets = daily_returns(bars)
    vol_with_rets = [
        (float(b.volume), r) for b, r in zip(bars[1:], rets, strict=False) if b.volume is not None
    ]
    up_vol = sum(v for v, r in vol_with_rets if r > 0)
    down_vol = sum(v for v, r in vol_with_rets if r < 0)
    total = up_vol + down_vol
    return {
        "available": True,
        "last_volume": last,
        "rolling_average_volume": avg,
        "relative_volume": (last / avg) if avg else None,
        "log_volume_robust_z": z,
        "up_volume_share": (up_vol / total) if total > 0 else None,
        "window_sessions": window,
        "observations": len(volumes),
        "note": "volume activity only; no order-book depth/transaction-cost data available",
    }
