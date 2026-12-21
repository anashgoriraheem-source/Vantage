"""Phase 2 data-engine API schemas."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PaginatedResponse[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int


class InstrumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    exchange_code: str
    primary_symbol: str
    name: str | None = None
    instrument_type: str
    currency: str
    isin: str | None = None
    sector: str | None = None
    industry: str | None = None
    listing_date: date | None = None
    delisting_date: date | None = None
    status: str


class PriceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    instrument_id: uuid.UUID
    provider_id: str
    provider_symbol: str
    trading_date: date
    timestamp: datetime | None = None
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    adj_close: Decimal | None = None
    volume: int | None = None
    currency: str
    quality_flag: str
    adjustment_status: str


class CoverageOut(BaseModel):
    instrument_id: str
    provider_id: str | None = None
    earliest_date: date | None = None
    latest_date: date | None = None
    expected_observations: int | None = None
    actual_observations: int
    missing_observations: int | None = None
    missing_dates: list[date] = Field(default_factory=list)
    coverage_pct: Decimal | None = None
    calendar_available: bool


class CorporateActionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    instrument_id: uuid.UUID
    provider_id: str
    action_type: str
    ex_date: date
    record_date: date | None = None
    ratio: Decimal | None = None
    amount: Decimal | None = None
    currency: str | None = None
    details_json: dict[str, Any] | None = None


class IndexOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    exchange_code: str
    code: str
    name: str
    currency: str
    provider_symbol: str | None = None


class ExchangeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    code: str
    name: str
    timezone: str
    calendar_source: str
    calendar_version: str
    calendar_estimated: bool


class CalendarDayOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    exchange_code: str
    day_date: date
    is_trading_day: bool
    timezone: str
    source: str
    calendar_version: str
    estimated: bool


class MarketOverviewOut(BaseModel):
    instruments_count: int
    standardized_observations: int
    raw_observations: int
    latest_trading_date: date | None = None
    providers_enabled: int
    quality_issues_total: int
    invalid_observations: int
    exchanges: list[ExchangeOut]


class ProviderOut(BaseModel):
    provider_id: str
    name: str
    source_type: str
    priority: int
    enabled: bool
    capabilities: list[str]
    limitations: list[str] = Field(default_factory=list)


class ProviderStatusOut(BaseModel):
    provider_id: str
    name: str
    enabled: bool
    health_status: str
    health_detail: str = ""
    capabilities: list[str]
    limitations: list[str] = Field(default_factory=list)


class IngestionJobCreate(BaseModel):
    provider_id: str
    provider_symbol: str
    instrument_symbol: str | None = None
    exchange_code: str = "NSE"
    instrument_type: str = "EQUITY"
    currency: str = "INR"
    instrument_name: str | None = None
    start_date: date
    end_date: date


class IngestionJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    provider_id: str
    job_type: str
    status: str
    params_json: dict[str, Any] | None = None
    result_json: dict[str, Any] | None = None
    checkpoint_json: dict[str, Any] | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime


class ImportRequest(BaseModel):
    """Local file import. Exactly one of csv_text/json_text/parquet_base64."""

    exchange_code: str = "NSE"
    instrument_symbol: str
    instrument_type: str = "EQUITY"
    currency: str = "INR"
    csv_text: str | None = None
    json_text: str | None = None
    parquet_base64: str | None = None
    dry_run: bool = False


class ImportResultOut(BaseModel):
    dry_run: bool
    records_parsed: int = 0
    parse_errors: list[str] = Field(default_factory=list)
    preview_issues: int | None = None
    would_insert_standardized: int | None = None
    job_created: bool = False
    job_id: str | None = None
    instrument_id: str | None = None
    received: int | None = None
    raw_inserted: int | None = None
    standardized_inserted: int | None = None
    duplicates_skipped: int | None = None
    invalid: int | None = None
    suspected: int | None = None
    issues_created: int | None = None


class QualityIssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    instrument_id: uuid.UUID | None = None
    provider_id: str
    provider_symbol: str | None = None
    issue_type: str
    severity: str
    quality_flag: str
    trading_date: date | None = None
    message: str
    created_at: datetime


class QualitySummaryOut(BaseModel):
    total_issues: int
    by_flag: dict[str, int]
    by_severity: dict[str, int]
    by_type: dict[str, int]
    standardized_observations: int
    valid_observations: int
