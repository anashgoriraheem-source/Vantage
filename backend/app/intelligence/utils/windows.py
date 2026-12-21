"""Trading-session window helpers (sessions, not calendar days)."""

from app.intelligence.core.types import PriceBar


def last_n(bars: list[PriceBar], n: int) -> list[PriceBar]:
    return bars[-n:] if n < len(bars) else list(bars)


def period_return(bars: list[PriceBar], sessions: int) -> float | None:
    """Return over the last `sessions` intervals; None if history too short."""
    if len(bars) <= sessions:
        return None
    end = float(bars[-1].price)
    start = float(bars[-1 - sessions].price)
    if start == 0:
        return None
    return end / start - 1.0


def date_span(bars: list[PriceBar]) -> dict:
    return {
        "start": bars[0].trading_date.isoformat() if bars else None,
        "end": bars[-1].trading_date.isoformat() if bars else None,
        "observations": len(bars),
    }
