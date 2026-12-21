"""Persistence helpers for the Phase 2 data engine (session-scoped functions)."""

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.data_engine.calendar import EXCHANGE_TIMEZONES
from app.models.market_data import (
    CorporateAction,
    DataIngestionJob,
    DataQualityIssue,
    DatasetMetadata,
    Exchange,
    FinancialInstrument,
    HistoricalPrice,
    InstrumentIdentifier,
    TradingCalendarDay,
)


def ensure_exchange(
    session: Session, code: str, *, name: str | None = None, timezone: str | None = None
) -> Exchange:
    code = code.upper()
    exchange = session.scalar(select(Exchange).where(Exchange.code == code))
    if exchange is None:
        exchange = Exchange(
            code=code,
            name=name or code,
            timezone=timezone or EXCHANGE_TIMEZONES.get(code, "UTC"),
        )
        session.add(exchange)
        session.flush()
    return exchange


def get_or_create_instrument(
    session: Session,
    *,
    exchange_code: str,
    symbol: str,
    instrument_type: str = "EQUITY",
    currency: str = "INR",
    name: str | None = None,
    provider_id: str | None = None,
    provider_symbol: str | None = None,
) -> FinancialInstrument:
    exchange_code = exchange_code.upper()
    symbol = symbol.upper()
    instrument = session.scalar(
        select(FinancialInstrument).where(
            FinancialInstrument.exchange_code == exchange_code,
            FinancialInstrument.primary_symbol == symbol,
        )
    )
    if instrument is None:
        ensure_exchange(session, exchange_code)
        instrument = FinancialInstrument(
            exchange_code=exchange_code,
            primary_symbol=symbol,
            name=name,
            instrument_type=instrument_type.upper(),
            currency=currency.upper(),
        )
        session.add(instrument)
        session.flush()
    if provider_id:
        psym = (provider_symbol or symbol).upper()
        existing = session.scalar(
            select(InstrumentIdentifier).where(
                InstrumentIdentifier.instrument_id == instrument.id,
                InstrumentIdentifier.provider_id == provider_id,
                InstrumentIdentifier.provider_symbol == psym,
            )
        )
        if existing is None:
            session.add(
                InstrumentIdentifier(
                    instrument_id=instrument.id,
                    provider_id=provider_id,
                    provider_symbol=psym,
                    effective_from=date(2000, 1, 1),
                )
            )
            session.flush()
    return instrument


def price_exists(
    session: Session, *, provider_id: str, provider_symbol: str, trading_date: date, layer: str
) -> bool:
    found = session.scalar(
        select(HistoricalPrice.id).where(
            HistoricalPrice.provider_id == provider_id,
            HistoricalPrice.provider_symbol == provider_symbol.upper(),
            HistoricalPrice.trading_date == trading_date,
            HistoricalPrice.layer == layer,
        )
    )
    return found is not None


def list_prices(
    session: Session,
    instrument_id: uuid.UUID,
    *,
    start: date | None = None,
    end: date | None = None,
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[HistoricalPrice], int]:
    conditions = [
        HistoricalPrice.instrument_id == instrument_id,
        HistoricalPrice.layer == "STANDARDIZED",
    ]
    if start:
        conditions.append(HistoricalPrice.trading_date >= start)
    if end:
        conditions.append(HistoricalPrice.trading_date <= end)
    total = int(
        session.scalar(select(func.count()).select_from(HistoricalPrice).where(*conditions)) or 0
    )
    rows = list(
        session.scalars(
            select(HistoricalPrice)
            .where(*conditions)
            .order_by(HistoricalPrice.trading_date.asc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def upsert_dataset_metadata(session: Session, meta: DatasetMetadata) -> DatasetMetadata:
    existing = session.scalar(
        select(DatasetMetadata).where(
            DatasetMetadata.instrument_id == meta.instrument_id,
            DatasetMetadata.provider_id == meta.provider_id,
            DatasetMetadata.layer == meta.layer,
        )
    )
    if existing is None:
        session.add(meta)
        session.flush()
        return meta
    for field_name in (
        "earliest_date",
        "latest_date",
        "expected_observations",
        "actual_observations",
        "missing_observations",
        "coverage_pct",
        "computed_at",
    ):
        setattr(existing, field_name, getattr(meta, field_name))
    session.flush()
    return existing


def list_jobs(session: Session, limit: int, offset: int) -> tuple[list[DataIngestionJob], int]:
    total = int(session.scalar(select(func.count()).select_from(DataIngestionJob)) or 0)
    rows = list(
        session.scalars(
            select(DataIngestionJob)
            .order_by(DataIngestionJob.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def list_quality_issues(
    session: Session,
    *,
    instrument_id: uuid.UUID | None = None,
    severity: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[DataQualityIssue], int]:
    conditions = []
    if instrument_id:
        conditions.append(DataQualityIssue.instrument_id == instrument_id)
    if severity:
        conditions.append(DataQualityIssue.severity == severity)
    total = int(
        session.scalar(select(func.count()).select_from(DataQualityIssue).where(*conditions)) or 0
    )
    rows = list(
        session.scalars(
            select(DataQualityIssue)
            .where(*conditions)
            .order_by(DataQualityIssue.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def list_corporate_actions(
    session: Session, instrument_id: uuid.UUID, limit: int, offset: int
) -> tuple[list[CorporateAction], int]:
    conditions = [CorporateAction.instrument_id == instrument_id]
    total = int(
        session.scalar(select(func.count()).select_from(CorporateAction).where(*conditions)) or 0
    )
    rows = list(
        session.scalars(
            select(CorporateAction)
            .where(*conditions)
            .order_by(CorporateAction.ex_date.asc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def list_calendar_days(
    session: Session,
    exchange_code: str,
    *,
    start: date | None = None,
    end: date | None = None,
    trading_only: bool = False,
) -> list[TradingCalendarDay]:
    conditions = [TradingCalendarDay.exchange_code == exchange_code.upper()]
    if start:
        conditions.append(TradingCalendarDay.day_date >= start)
    if end:
        conditions.append(TradingCalendarDay.day_date <= end)
    if trading_only:
        conditions.append(TradingCalendarDay.is_trading_day.is_(True))
    return list(
        session.scalars(
            select(TradingCalendarDay).where(*conditions).order_by(TradingCalendarDay.day_date)
        ).all()
    )
