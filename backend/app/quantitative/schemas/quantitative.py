"""Quantitative API schemas (Part 19 envelope + request bodies)."""

import uuid
from typing import Any

from pydantic import BaseModel, Field


class PeriodOut(BaseModel):
    start: str | None = None
    end: str | None = None


class QuantEnvelope(BaseModel):
    metric: str
    instrument_id: str | None = None
    benchmark_id: str | None = None
    period: PeriodOut
    observation_frequency: str
    sample_count: int
    methodology: str
    annualization: str | None = None
    data_quality: str = "validated"
    result: dict[str, Any]
    interpretation: str = ""
    warnings: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    config_hash: str | None = None
    calculation_id: str | None = None
    calculated_at: str


class MetricCatalogOut(BaseModel):
    name: str
    unit: str
    formula: str
    inputs: str
    min_observations: int
    assumptions: str
    limitations: str


class ConfigurationOut(BaseModel):
    methodology_version: str
    trading_days_per_year: int
    rolling_window: int
    min_observations: int
    risk_free_rate_annual: float | None = None
    target_return_per_period: float = 0.0
    note: str


class MatrixRequest(BaseModel):
    instrument_ids: list[uuid.UUID] = Field(min_length=1, max_length=100)
    common_only: bool = False
    observation_window: int | None = Field(default=None, ge=2, le=20000)
    as_of: str | None = None


class CompareRequest(BaseModel):
    instrument_ids: list[uuid.UUID] = Field(min_length=1, max_length=100)
    benchmark_instrument_id: uuid.UUID | None = None
    risk_free_rate_annual: float | None = None
    observation_window: int | None = Field(default=None, ge=2, le=20000)
    as_of: str | None = None


class RankRequest(CompareRequest):
    primary_metric: str = "annualized_return"
    weights: dict[str, float] | None = None


class PortfolioRequest(BaseModel):
    weights: dict[str, float] = Field(min_length=1)
    benchmark_instrument_id: uuid.UUID | None = None
    risk_free_rate_annual: float | None = None
    long_only: bool = True
    observation_window: int | None = Field(default=None, ge=2, le=20000)
    as_of: str | None = None
