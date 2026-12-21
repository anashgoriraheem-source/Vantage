"""Explainable analysis envelope (Part 13 shape) + analyze request/response."""

import uuid
from typing import Any

from pydantic import BaseModel, Field


class AnalysisEnvelope(BaseModel):
    analysis_type: str
    instrument_id: str | None = None
    benchmark: str | None = None
    observation_window: str | None = None
    result: dict[str, Any]
    interpretation: str
    data_quality: str = "validated"
    limitations: list[str] = Field(default_factory=list)
    methodology_version: str = "1.0"
    calculated_at: str
    config_hash: str | None = None
    analysis_id: str | None = None
    cached: bool | None = None


class AnalyzeRequest(BaseModel):
    analysis_type: str
    instrument_id: uuid.UUID | None = None
    benchmark_instrument_id: uuid.UUID | None = None
    observation_window: int = Field(default=60, ge=2, le=5000)
    as_of: str | None = None
    provider_id: str | None = None
    min_observations: int = Field(default=10, ge=2, le=5000)


class MethodologyOut(BaseModel):
    analysis_type: str
    title: str
    formula: str
    inputs: str
    limitations: str


def envelope_from_result(
    result, analysis_id: str | None = None, cached: bool | None = None
) -> AnalysisEnvelope:
    return AnalysisEnvelope(
        analysis_type=result.analysis_type,
        instrument_id=result.instrument_id,
        benchmark=result.benchmark_id,
        observation_window=result.observation_window,
        result=result.result,
        interpretation=result.interpretation,
        data_quality=result.data_quality,
        limitations=result.limitations,
        methodology_version=result.methodology_version,
        calculated_at=result.calculated_at,
        config_hash=result.config_hash,
        analysis_id=analysis_id,
        cached=cached,
    )
