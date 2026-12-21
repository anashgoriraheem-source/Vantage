"""Sector analytics from instrument.sector groups (equal-weight proxies).

No cap weights exist in Phase 2 data, so sector series are equal-weight
rebased-close averages — explicitly a proxy, documented in every output.
Sector-index instruments (if ingested) are handled by the stock endpoints.
"""

from decimal import Decimal

import numpy as np

from app.intelligence.calculations.volatility import rolling_volatility
from app.intelligence.core.types import PriceBar
from app.intelligence.utils.windows import period_return


def sector_daily_index(series_list: list[list[PriceBar]]) -> list[PriceBar]:
    """Illustrative equal-weight index bars from member series (common dates)."""
    by_date: dict = {}
    for bars in series_list:
        if len(bars) < 2:
            continue
        base = float(bars[0].price)
        if base == 0:
            continue
        for bar in bars:
            by_date.setdefault(bar.trading_date, []).append(float(bar.price) / base * 100.0)
    out: list[PriceBar] = []
    for d in sorted(by_date):
        values = by_date[d]
        avg = sum(values) / len(values)
        out.append(
            PriceBar(
                trading_date=d,
                open=Decimal(str(avg)),
                high=Decimal(str(avg)),
                low=Decimal(str(avg)),
                close=Decimal(str(avg)),
            )
        )
    return out


def sector_profile(name: str, series_list: list[list[PriceBar]], window: int) -> dict:
    member_returns = [r for bars in series_list if (r := period_return(bars, window)) is not None]
    positive = sum(
        1
        for bars in series_list
        if len(bars) > window and float(bars[-1].price) > float(bars[-1 - window].price)
    )
    vols = []
    for bars in series_list:
        rolls = rolling_volatility(bars, 20)
        if rolls:
            vols.append(rolls[-1])
    return {
        "sector": name,
        "instruments": len(series_list),
        "median_window_return": float(np.median(member_returns)) if member_returns else None,
        "participation_positive_share": (positive / len(series_list)) if series_list else None,
        "median_daily_volatility": float(np.median(vols)) if vols else None,
        "window_sessions": window,
        "method": "equal-weight proxy across stored instruments with sector tag",
    }
