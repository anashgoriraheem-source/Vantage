"""Momentum: rate-of-change, consistency and acceleration proxies."""

import numpy as np

from app.intelligence.calculations.returns import daily_returns
from app.intelligence.core.types import PriceBar
from app.intelligence.utils.windows import period_return


def momentum_profile(bars: list[PriceBar], windows: tuple[int, ...] = (5, 20, 60)) -> dict:
    rocs = {f"roc_{w}": period_return(bars, w) for w in windows}
    rets = daily_returns(bars)
    consistency = None
    if rets:
        consistency = round(float(np.mean([1.0 if r > 0 else 0.0 for r in rets])), 4)
    # Acceleration proxy: recent-window return minus prior equal-length window.
    accel = None
    w = 20
    if len(bars) > 2 * w:
        recent = float(bars[-1].price) / float(bars[-1 - w].price) - 1.0
        prior = float(bars[-1 - w].price) / float(bars[-1 - 2 * w].price) - 1.0
        accel = recent - prior
    return {
        "roc": rocs,
        "positive_day_share": consistency,
        "acceleration_20_vs_prior_20": accel,
        "observations": len(bars),
    }
