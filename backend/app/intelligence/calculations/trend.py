"""Trend structure via OLS slope t-statistics (transparent, not predictive).

For closes y_t over a window, fit y = a + b*t. Trend direction uses the
slope t-statistic (b / SE(b)): |t|>=2 strong, 1<=|t|<2 weak, else flat.
This is a descriptive significance heuristic — documented, not validated
as a forecasting rule.
"""

import numpy as np

from app.intelligence.core.types import PriceBar
from app.intelligence.utils.windows import last_n


def slope_stats(bars: list[PriceBar]) -> dict:
    closes = np.array([float(b.price) for b in bars], dtype=float)
    n = len(closes)
    if n < 3:
        return {"slope": None, "t_stat": None, "direction": "INSUFFICIENT", "observations": n}
    if float(np.ptp(closes)) == 0.0:
        # Exactly flat: avoid 0/0 t-statistic from floating-point residue.
        return {
            "slope": 0.0,
            "slope_pct_per_session": 0.0,
            "t_stat": 0.0,
            "direction": "FLAT",
            "observations": n,
        }
    t = np.arange(n, dtype=float)
    slope, intercept = np.polyfit(t, closes, 1)
    fitted = intercept + slope * t
    residuals = closes - fitted
    dof = n - 2
    if dof <= 0:
        return {
            "slope": float(slope),
            "t_stat": None,
            "direction": "INSUFFICIENT",
            "observations": n,
        }
    sigma2 = float(np.sum(residuals**2) / dof)
    sxx = float(np.sum((t - t.mean()) ** 2))
    se_slope = float(np.sqrt(sigma2 / sxx)) if sxx > 0 else 0.0
    t_stat = float(slope / se_slope) if se_slope > 0 else (0.0 if slope == 0 else float("inf"))
    mean_close = float(closes.mean())
    slope_pct = float(slope / mean_close * 100.0) if mean_close else 0.0
    if t_stat >= 2:
        direction = "UP"
    elif t_stat <= -2:
        direction = "DOWN"
    elif abs(t_stat) >= 1:
        direction = "UP_WEAK" if t_stat > 0 else "DOWN_WEAK"
    else:
        direction = "FLAT"
    return {
        "slope": float(slope),
        "slope_pct_per_session": slope_pct,
        "t_stat": t_stat,
        "direction": direction,
        "observations": n,
    }


def sma(bars: list[PriceBar], window: int) -> float | None:
    if len(bars) < window:
        return None
    closes = np.array([float(b.price) for b in bars[-window:]], dtype=float)
    return float(closes.mean())


def trend_profile(bars: list[PriceBar], short: int, medium: int, long: int) -> dict:
    def horizon(window: int) -> dict:
        segment = last_n(bars, window)
        stats = slope_stats(segment)
        stats["sma"] = sma(bars, window)
        stats["window_sessions"] = window
        stats["available"] = len(bars) >= window
        return stats

    horizons = {
        "short": horizon(short),
        "medium": horizon(medium),
        "long": horizon(long),
    }
    # Consistency: share of available horizons whose direction sign agrees
    # with the medium horizon (FLAT counts as neither agreement nor conflict).
    signs = []
    for h in horizons.values():
        d = h["direction"]
        if d.startswith("UP"):
            signs.append(1)
        elif d.startswith("DOWN"):
            signs.append(-1)
        elif d == "FLAT":
            signs.append(0)
    nonzero = [s for s in signs if s != 0]
    consistency = None
    if nonzero:
        majority = 1 if sum(nonzero) > 0 else -1 if sum(nonzero) < 0 else 0
        consistency = (
            None
            if majority == 0
            else round(sum(1 for s in nonzero if s == majority) / len(nonzero), 4)
        )
    last_close = float(bars[-1].price) if bars else None
    above = {}
    for name, h in horizons.items():
        above[name] = (
            bool(last_close > h["sma"])
            if (last_close is not None and h["sma"] is not None)
            else None
        )
    return {"horizons": horizons, "consistency": consistency, "above_sma": above}
