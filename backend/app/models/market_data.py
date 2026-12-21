"""Phase 2 financial data-engine ORM models.

Layered price storage: HistoricalPrice rows carry a `layer` (RAW provider
originals / STANDARDIZED normalised+validated). Raw rows are never mutated
after insert; promotion creates a new STANDARDIZED row linked via
source_record_id. Adjusted values are stored only when the provider supplies
them (adjustment_status), never invented.
"""

import uuid
from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

PRICE = Numeric(20, 6)


class Exchange(BaseModel):
    __tablename__ = "exchanges"

    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    calendar_source: Mapped[str] = mapped_column(String(64), default="weekday_estimate")
    calendar_version: Mapped[str] = mapped_column(String(64), default="estimated-weekday-1")
    calendar_estimated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class FinancialInstrument(BaseModel):
    __tablename__ = "instruments"
    __table_args__ = (
        UniqueConstraint("exchange_code", "primary_symbol", name="uq_instruments_exchange_symbol"),
        Index("ix_instruments_exchange_type", "exchange_code", "instrument_type"),
    )

    exchange_code: Mapped[str] = mapped_column(
        ForeignKey("exchanges.code"), nullable=False, index=True
    )
    primary_symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    instrument_type: Mapped[str] = mapped_column(String(32), nullable=False, default="EQUITY")
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    isin: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    sector: Mapped[str | None] = mapped_column(String(128), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(128), nullable=True)
    listing_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    delisting_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")

    identifiers: Mapped[list["InstrumentIdentifier"]] = relationship(
        back_populates="instrument", cascade="all, delete-orphan"
    )


class InstrumentIdentifier(BaseModel):
    __tablename__ = "instrument_identifiers"
    __table_args__ = (
        UniqueConstraint(
            "provider_id",
            "provider_symbol",
            "effective_from",
            name="uq_identifiers_provider_symbol_from",
        ),
    )

    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    provider_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    provider_symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    identifier_type: Mapped[str] = mapped_column(String(32), default="SYMBOL", nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    instrument: Mapped[FinancialInstrument] = relationship(back_populates="identifiers")


class InstrumentSymbolHistory(BaseModel):
    __tablename__ = "instrument_symbol_history"

    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    exchange_code: Mapped[str] = mapped_column(String(32), nullable=False)
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    reason: Mapped[str | None] = mapped_column(String(256), nullable=True)


class MarketIndex(BaseModel):
    __tablename__ = "market_indices"
    __table_args__ = (UniqueConstraint("exchange_code", "code", name="uq_indices_exchange_code"),)

    exchange_code: Mapped[str] = mapped_column(
        ForeignKey("exchanges.code"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    provider_symbol: Mapped[str | None] = mapped_column(String(64), nullable=True)


class IndexConstituent(BaseModel):
    __tablename__ = "index_constituents"
    __table_args__ = (
        UniqueConstraint(
            "index_id",
            "instrument_id",
            "effective_from",
            name="uq_constituents_index_instrument_from",
        ),
    )

    index_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("market_indices.id"), nullable=False, index=True
    )
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    weight_pct: Mapped[Decimal | None] = mapped_column(Numeric(12, 6), nullable=True)


class DataProviderRecord(BaseModel):
    __tablename__ = "data_providers"

    provider_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False, default="OTHER")
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    capabilities_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)


class HistoricalPrice(BaseModel):
    __tablename__ = "historical_prices"
    __table_args__ = (
        UniqueConstraint(
            "provider_id",
            "provider_symbol",
            "trading_date",
            "layer",
            name="uq_prices_provider_symbol_date_layer",
        ),
        Index("ix_prices_instrument_date", "instrument_id", "trading_date"),
        Index("ix_prices_provider_date", "provider_id", "trading_date"),
    )

    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    provider_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    provider_symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    trading_date: Mapped[date] = mapped_column(Date, nullable=False)
    timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    open: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    high: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    low: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    close: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    adj_close: Mapped[Decimal | None] = mapped_column(PRICE, nullable=True)
    volume: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    layer: Mapped[str] = mapped_column(String(32), nullable=False, default="STANDARDIZED")
    quality_flag: Mapped[str] = mapped_column(String(32), nullable=False, default="VALID")
    adjustment_status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNADJUSTED")
    source_record_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("historical_prices.id"), nullable=True
    )
    retrieval_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    raw_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class CorporateAction(BaseModel):
    __tablename__ = "corporate_actions"
    __table_args__ = (
        UniqueConstraint(
            "provider_id",
            "instrument_id",
            "action_type",
            "ex_date",
            name="uq_corporate_actions_provider_instrument_type_date",
        ),
    )

    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    provider_id: Mapped[str] = mapped_column(String(64), nullable=False)
    action_type: Mapped[str] = mapped_column(String(32), nullable=False)
    ex_date: Mapped[date] = mapped_column(Date, nullable=False)
    record_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    ratio: Mapped[Decimal | None] = mapped_column(Numeric(20, 6), nullable=True)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(20, 6), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(8), nullable=True)
    details_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class TradingCalendarDay(BaseModel):
    __tablename__ = "trading_calendar_days"
    __table_args__ = (
        UniqueConstraint("exchange_code", "day_date", name="uq_calendar_exchange_date"),
        Index("ix_calendar_exchange_date", "exchange_code", "day_date"),
    )

    exchange_code: Mapped[str] = mapped_column(ForeignKey("exchanges.code"), nullable=False)
    day_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_trading_day: Mapped[bool] = mapped_column(Boolean, nullable=False)
    session_start: Mapped[time | None] = mapped_column(Time, nullable=True)
    session_end: Mapped[time | None] = mapped_column(Time, nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="weekday_estimate")
    calendar_version: Mapped[str] = mapped_column(String(64), nullable=False)
    estimated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class DataIngestionJob(BaseModel):
    __tablename__ = "ingestion_jobs"

    provider_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    job_type: Mapped[str] = mapped_column(String(32), nullable=False, default="PROVIDER_FETCH")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING", index=True)
    params_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    result_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    checkpoint_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DataQualityIssue(BaseModel):
    __tablename__ = "data_quality_issues"
    __table_args__ = (Index("ix_quality_instrument_date", "instrument_id", "trading_date"),)

    instrument_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("instruments.id"), nullable=True, index=True
    )
    provider_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    provider_symbol: Mapped[str | None] = mapped_column(String(64), nullable=True)
    issue_type: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, default="warning")
    quality_flag: Mapped[str] = mapped_column(
        String(32), nullable=False, default="SUSPECTED_ANOMALY"
    )
    trading_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    message: Mapped[str] = mapped_column(String(1024), nullable=False)


class DatasetMetadata(BaseModel):
    __tablename__ = "dataset_metadata"
    __table_args__ = (
        UniqueConstraint(
            "instrument_id",
            "provider_id",
            "layer",
            name="uq_dataset_metadata_instrument_provider_layer",
        ),
    )

    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    provider_id: Mapped[str] = mapped_column(String(64), nullable=False)
    layer: Mapped[str] = mapped_column(String(32), nullable=False, default="STANDARDIZED")
    earliest_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    latest_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expected_observations: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actual_observations: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    missing_observations: Mapped[int | None] = mapped_column(Integer, nullable=True)
    coverage_pct: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
