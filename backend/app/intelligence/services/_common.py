"""Shared service helpers: validated loading + benchmark resolution."""

import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.intelligence.core.analysis_context import AnalysisConfig
from app.intelligence.core.analysis_errors import BenchmarkMissingError
from app.intelligence.core.types import InstrumentRef, PriceBar
from app.intelligence.repositories import analysis_repository as repo
from app.intelligence.utils.validation import quality_limitations, require_observations


def load_series(
    session: Session,
    instrument_id: uuid.UUID,
    config: AnalysisConfig,
    *,
    minimum: int | None = None,
) -> tuple[InstrumentRef, list[PriceBar]]:
    ref = repo.get_instrument(session, instrument_id)
    if ref is None:
        raise NotFoundError("Instrument not found.")
    bars = repo.load_bars(
        session,
        instrument_id,
        provider_id=config.provider_id,
        as_of=config.as_of,
        tail_limit=max(config.observation_window, config.long_window) + 300,
    )
    validated = require_observations(
        bars, minimum or config.min_observations, context=f"instrument {instrument_id}"
    )
    return ref, validated


def resolve_benchmark(
    session: Session, config: AnalysisConfig, *, exclude: uuid.UUID | None = None
) -> tuple[InstrumentRef, list[PriceBar]]:
    bench_id = config.benchmark_instrument_id
    ref: InstrumentRef | None = None
    if bench_id is not None:
        ref = repo.get_instrument(session, bench_id)
        if ref is None:
            raise BenchmarkMissingError("Configured benchmark instrument not found.")
    else:
        ref = repo.resolve_default_benchmark(session, config.as_of)
    if ref is None or (exclude is not None and ref.id == str(exclude)):
        raise BenchmarkMissingError(
            "No benchmark series available; supply benchmark_instrument_id."
        )
    bars = repo.load_bars(
        session,
        uuid.UUID(ref.id),
        provider_id=config.provider_id,
        as_of=config.as_of,
        tail_limit=max(config.observation_window, config.long_window) + 300,
    )
    validated = require_observations(bars, config.min_observations, context="benchmark")
    return ref, validated


def with_limitations(bars: list[PriceBar], extra: list[str] | None = None) -> list[str]:
    return quality_limitations(bars) + list(extra or [])
