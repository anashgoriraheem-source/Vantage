"""Validated price-series container built from Phase-2 bars (pandas-backed)."""

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

from app.intelligence.core.analysis_errors import InsufficientDataError
from app.intelligence.core.types import PriceBar
from app.intelligence.utils.validation import quality_limitations


@dataclass(frozen=True)
class PriceSeries:
    """One instrument's analysis-price series (adj_close else close)."""

    instrument_id: str
    symbol: str
    dates: tuple[date, ...]
    prices: np.ndarray  # float64, finite, > 0, ascending dates
    volumes: np.ndarray | None
    sources: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

    @property
    def n(self) -> int:
        return len(self.prices)

    @property
    def frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "date": list(self.dates),
                "price": self.prices,
                "volume": self.volumes if self.volumes is not None else np.nan,
            }
        )


def build_series(
    instrument_id: str, symbol: str, bars: list[PriceBar], *, minimum: int = 10
) -> PriceSeries:
    """Validate (sorted unique finite positive) or raise structured errors."""
    if len(bars) < minimum:
        raise InsufficientDataError(
            f"Insufficient observations for {symbol}: have {len(bars)}, need >= {minimum}.",
            details={"actual": len(bars), "required": minimum, "symbol": symbol},
        )
    ordered = sorted(bars, key=lambda b: b.trading_date)
    dates = [b.trading_date for b in ordered]
    if len(set(dates)) != len(dates):
        raise InsufficientDataError(
            f"Duplicate trading dates in series for {symbol}.",
            details={"symbol": symbol},
        )
    prices = np.array([float(b.price) for b in ordered], dtype=float)
    if not np.all(np.isfinite(prices)) or np.any(prices <= 0):
        raise InsufficientDataError(
            f"Non-finite or non-positive prices in series for {symbol}.",
            details={"symbol": symbol},
        )
    volumes = None
    if all(b.volume is not None for b in ordered):
        volumes = np.array(
            [float(b.volume) if b.volume is not None else 0.0 for b in ordered], dtype=float
        )
    return PriceSeries(
        instrument_id=instrument_id,
        symbol=symbol,
        dates=tuple(dates),
        prices=prices,
        volumes=volumes,
        sources=tuple(sorted({b.provider_id for b in ordered if b.provider_id})),
        limitations=tuple(quality_limitations(ordered)),
    )


def aligned_returns(
    a: PriceSeries, b: PriceSeries
) -> tuple[np.ndarray, np.ndarray, tuple[date, ...]]:
    """Inner-join daily simple returns on common dates (never filled)."""
    ra = _return_map(a)
    rb = _return_map(b)
    common = sorted(set(ra) & set(rb))
    return (
        np.array([ra[d] for d in common], dtype=float),
        np.array([rb[d] for d in common], dtype=float),
        tuple(common),
    )


def _return_map(series: PriceSeries) -> dict[date, float]:
    rets = series.prices[1:] / series.prices[:-1] - 1.0
    return {d: float(r) for d, r in zip(series.dates[1:], rets, strict=False)}


def common_dates(series_list: list[PriceSeries]) -> tuple[date, ...]:
    common: set[date] | None = None
    for s in series_list:
        dates = set(s.dates)
        common = dates if common is None else common & dates
    return tuple(sorted(common or set()))
