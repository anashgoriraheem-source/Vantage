"""Dataset coverage: expected (calendar) vs actual (stored) observations."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.market_data import HistoricalPrice, TradingCalendarDay


@dataclass(frozen=True)
class CoverageResult:
    instrument_id: str
    provider_id: str | None
    earliest_date: date | None
    latest_date: date | None
    expected_observations: int | None
    actual_observations: int
    missing_observations: int | None
    missing_dates: list[date]
    coverage_pct: Decimal | None
    calendar_available: bool


def compute_coverage(
    session: Session,
    *,
    instrument_id,
    exchange_code: str,
    provider_id: str | None = None,
    start: date | None = None,
    end: date | None = None,
    missing_cap: int = 100,
) -> CoverageResult:
    conditions = [
        HistoricalPrice.instrument_id == instrument_id,
        HistoricalPrice.layer == "STANDARDIZED",
    ]
    if provider_id:
        conditions.append(HistoricalPrice.provider_id == provider_id)
    if start:
        conditions.append(HistoricalPrice.trading_date >= start)
    if end:
        conditions.append(HistoricalPrice.trading_date <= end)

    actual_dates = list(
        session.scalars(
            select(HistoricalPrice.trading_date)
            .where(*conditions)
            .order_by(HistoricalPrice.trading_date)
        ).all()
    )
    actual_set = set(actual_dates)

    cal_conditions = [
        TradingCalendarDay.exchange_code == exchange_code,
        TradingCalendarDay.is_trading_day.is_(True),
    ]
    if start:
        cal_conditions.append(TradingCalendarDay.day_date >= start)
    if end:
        cal_conditions.append(TradingCalendarDay.day_date <= end)
    expected_dates = list(
        session.scalars(
            select(TradingCalendarDay.day_date)
            .where(*cal_conditions)
            .order_by(TradingCalendarDay.day_date)
        ).all()
    )

    range_start = start or (actual_dates[0] if actual_dates else None)
    range_end = end or (actual_dates[-1] if actual_dates else None)
    # Restrict expectations to the effective range when bounds were implicit.
    if range_start and range_end and not (start and end):
        expected_dates = [d for d in expected_dates if range_start <= d <= range_end]

    calendar_available = len(expected_dates) > 0
    missing = [d for d in expected_dates if d not in actual_set] if calendar_available else []
    expected_count = len(expected_dates) if calendar_available else None
    coverage_pct = None
    if calendar_available and expected_count:
        covered = expected_count - len(missing)
        coverage_pct = (Decimal(covered) / Decimal(expected_count) * Decimal("100")).quantize(
            Decimal("0.01")
        )

    count_stmt = select(func.count()).select_from(HistoricalPrice).where(*conditions)
    actual_count = int(session.scalar(count_stmt) or 0)

    return CoverageResult(
        instrument_id=str(instrument_id),
        provider_id=provider_id,
        earliest_date=actual_dates[0] if actual_dates else None,
        latest_date=actual_dates[-1] if actual_dates else None,
        expected_observations=expected_count,
        actual_observations=actual_count,
        missing_observations=len(missing) if calendar_available else None,
        missing_dates=missing[:missing_cap],
        coverage_pct=coverage_pct,
        calendar_available=calendar_available,
    )
