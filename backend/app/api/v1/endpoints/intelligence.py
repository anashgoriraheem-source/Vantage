"""Market Intelligence API (Phase 3). Thin routes over intelligence services."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.intelligence.core.analysis_context import AnalysisConfig
from app.intelligence.core.analysis_registry import list_methodologies
from app.intelligence.repositories import analysis_repository as repo
from app.intelligence.schemas.analysis import (
    AnalysisEnvelope,
    AnalyzeRequest,
    MethodologyOut,
    envelope_from_result,
)

router = APIRouter(prefix="/intelligence", tags=["intelligence"])
DbDep = Annotated[Session, Depends(get_db)]


def _config(
    window: int | None = None,
    benchmark_id: uuid.UUID | None = None,
    as_of: date | None = None,
    provider_id: str | None = None,
    min_obs: int | None = None,
) -> AnalysisConfig:
    return AnalysisConfig(
        observation_window=window or 60,
        benchmark_instrument_id=benchmark_id,
        as_of=as_of,
        provider_id=provider_id,
        min_observations=min_obs or 10,
    )


def _run(
    request: Request, session: Session, analysis_type: str, instrument_id, config: AnalysisConfig
) -> AnalysisEnvelope:
    result = request.app.state.analysis_service.dispatch(
        session, analysis_type, instrument_id, config
    )
    return envelope_from_result(result)


# -- market ---------------------------------------------------------------------
@router.get("/market/overview", response_model=AnalysisEnvelope, summary="Market overview")
async def market_overview(
    request: Request,
    session: DbDep,
    instrument_id: uuid.UUID | None = None,
    benchmark_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(
        request, session, "market_overview", instrument_id, _config(window, benchmark_id, as_of)
    )


@router.get("/market/direction", response_model=AnalysisEnvelope, summary="Market direction")
async def market_direction(
    request: Request,
    session: DbDep,
    instrument_id: uuid.UUID | None = None,
    benchmark_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(
        request, session, "market_direction", instrument_id, _config(window, benchmark_id, as_of)
    )


@router.get("/market/breadth", response_model=AnalysisEnvelope, summary="Market breadth")
async def market_breadth(
    request: Request, session: DbDep, window: int | None = None, as_of: date | None = None
) -> AnalysisEnvelope:
    return _run(request, session, "breadth", None, _config(window, None, as_of))


@router.get("/market/conditions", response_model=AnalysisEnvelope, summary="Market conditions")
async def market_conditions(
    request: Request,
    session: DbDep,
    instrument_id: uuid.UUID | None = None,
    benchmark_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(
        request, session, "market_conditions", instrument_id, _config(window, benchmark_id, as_of)
    )


# -- instruments ------------------------------------------------------------------
@router.get(
    "/instruments/{instrument_id}/overview",
    response_model=AnalysisEnvelope,
    summary="Instrument intelligence overview",
)
async def instrument_overview(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    benchmark_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(
        request, session, "instrument_overview", instrument_id, _config(window, benchmark_id, as_of)
    )


@router.get("/instruments/{instrument_id}/performance", response_model=AnalysisEnvelope)
async def instrument_performance(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(request, session, "performance", instrument_id, _config(window, None, as_of))


@router.get("/instruments/{instrument_id}/trend", response_model=AnalysisEnvelope)
async def instrument_trend(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(request, session, "trend", instrument_id, _config(window, None, as_of))


@router.get("/instruments/{instrument_id}/momentum", response_model=AnalysisEnvelope)
async def instrument_momentum(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(request, session, "momentum", instrument_id, _config(window, None, as_of))


@router.get("/instruments/{instrument_id}/volatility", response_model=AnalysisEnvelope)
async def instrument_volatility(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    benchmark_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(request, session, "volatility", instrument_id, _config(window, benchmark_id, as_of))


@router.get("/instruments/{instrument_id}/relative-strength", response_model=AnalysisEnvelope)
async def instrument_relative(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    benchmark_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(
        request, session, "relative_strength", instrument_id, _config(window, benchmark_id, as_of)
    )


@router.get("/instruments/{instrument_id}/volume", response_model=AnalysisEnvelope)
async def instrument_volume(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(request, session, "volume", instrument_id, _config(window, None, as_of))


# -- sectors ------------------------------------------------------------------------
@router.get("/sectors/overview", response_model=AnalysisEnvelope)
async def sectors_overview(
    request: Request, session: DbDep, window: int | None = None, as_of: date | None = None
) -> AnalysisEnvelope:
    return _run(request, session, "sector_overview", None, _config(window, None, as_of))


@router.get("/sectors/performance", response_model=AnalysisEnvelope)
async def sectors_performance(
    request: Request, session: DbDep, window: int | None = None, as_of: date | None = None
) -> AnalysisEnvelope:
    return _run(request, session, "sector_performance", None, _config(window, None, as_of))


@router.get("/sectors/rotation", response_model=AnalysisEnvelope)
async def sectors_rotation(
    request: Request,
    session: DbDep,
    window: int | None = None,
    benchmark_id: uuid.UUID | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(request, session, "sector_rotation", None, _config(window, benchmark_id, as_of))


@router.get("/sectors/strength", response_model=AnalysisEnvelope)
async def sectors_strength(
    request: Request,
    session: DbDep,
    window: int | None = None,
    benchmark_id: uuid.UUID | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(request, session, "sector_strength", None, _config(window, benchmark_id, as_of))


@router.get("/sectors/correlation", response_model=AnalysisEnvelope)
async def sectors_correlation(
    request: Request, session: DbDep, window: int | None = None, as_of: date | None = None
) -> AnalysisEnvelope:
    return _run(request, session, "sector_correlation", None, _config(window, None, as_of))


# -- regimes --------------------------------------------------------------------------
@router.get("/regimes/current", response_model=AnalysisEnvelope)
async def regime_current(
    request: Request,
    session: DbDep,
    instrument_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(request, session, "regime", instrument_id, _config(window, None, as_of))


@router.get("/regimes/history", response_model=AnalysisEnvelope)
async def regime_history(
    request: Request,
    session: DbDep,
    instrument_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
    limit: Annotated[int, Query(ge=1, le=5000)] = 500,
) -> AnalysisEnvelope:
    result = request.app.state.regime_service.history(
        session, _config(window, None, as_of), instrument_id, limit
    )
    return envelope_from_result(result)


@router.get("/regimes/transitions", response_model=AnalysisEnvelope)
async def regime_transitions(
    request: Request,
    session: DbDep,
    instrument_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(request, session, "regime_transitions", instrument_id, _config(window, None, as_of))


# -- anomalies --------------------------------------------------------------------------
@router.get("/anomalies", response_model=AnalysisEnvelope)
async def anomalies_all(
    request: Request,
    session: DbDep,
    instrument_id: uuid.UUID,
    benchmark_id: uuid.UUID | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(request, session, "anomalies", instrument_id, _config(None, benchmark_id, as_of))


@router.get("/anomalies/price", response_model=AnalysisEnvelope)
async def anomalies_price(
    request: Request, session: DbDep, instrument_id: uuid.UUID, as_of: date | None = None
) -> AnalysisEnvelope:
    return _run(request, session, "anomalies_price", instrument_id, _config(None, None, as_of))


@router.get("/anomalies/volume", response_model=AnalysisEnvelope)
async def anomalies_volume(
    request: Request, session: DbDep, instrument_id: uuid.UUID, as_of: date | None = None
) -> AnalysisEnvelope:
    return _run(request, session, "anomalies_volume", instrument_id, _config(None, None, as_of))


@router.get("/anomalies/volatility", response_model=AnalysisEnvelope)
async def anomalies_volatility(
    request: Request, session: DbDep, instrument_id: uuid.UUID, as_of: date | None = None
) -> AnalysisEnvelope:
    return _run(request, session, "anomalies_volatility", instrument_id, _config(None, None, as_of))


# -- relationships --------------------------------------------------------------------------
@router.get("/relationships/correlation", response_model=AnalysisEnvelope)
async def relationship_correlation(
    request: Request,
    session: DbDep,
    instrument_id: uuid.UUID,
    other_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(request, session, "correlation", instrument_id, _config(window, other_id, as_of))


@router.get("/relationships/relative-performance", response_model=AnalysisEnvelope)
async def relationship_relative(
    request: Request,
    session: DbDep,
    instrument_id: uuid.UUID,
    benchmark_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> AnalysisEnvelope:
    return _run(
        request, session, "relative_strength", instrument_id, _config(window, benchmark_id, as_of)
    )


# -- analyze / persistence / methodologies ------------------------------------------------------
@router.post(
    "/analyze",
    response_model=AnalysisEnvelope,
    summary="Run + persist analysis (cached by config+fingerprint)",
)
async def analyze(request: Request, session: DbDep, payload: AnalyzeRequest) -> AnalysisEnvelope:
    as_of = date.fromisoformat(payload.as_of) if payload.as_of else None
    config = AnalysisConfig(
        observation_window=payload.observation_window,
        benchmark_instrument_id=payload.benchmark_instrument_id,
        as_of=as_of,
        provider_id=payload.provider_id,
        min_observations=payload.min_observations,
    )
    result, analysis_id, cached = request.app.state.analysis_service.analyze(
        session, payload.analysis_type, payload.instrument_id, config
    )
    return envelope_from_result(result, analysis_id=analysis_id, cached=cached)


@router.get(
    "/analysis/{analysis_id}",
    response_model=AnalysisEnvelope,
    summary="Retrieve persisted analysis",
)
async def get_analysis(
    session: DbDep, analysis_id: Annotated[uuid.UUID, Path()]
) -> AnalysisEnvelope:
    run = repo.get_run(session, analysis_id)
    if run is None:
        raise NotFoundError("Analysis run not found.")
    return AnalysisEnvelope(
        analysis_type=run.analysis_type,
        instrument_id=str(run.instrument_id) if run.instrument_id else None,
        benchmark=str(run.benchmark_id) if run.benchmark_id else None,
        result=run.result_json,
        interpretation=run.interpretation,
        data_quality=run.data_quality,
        limitations=list(run.limitations_json or []),
        methodology_version=run.methodology_version,
        calculated_at=run.created_at.isoformat() if run.created_at else "",
        config_hash=run.config_hash,
        analysis_id=str(run.id),
    )


@router.get(
    "/methodologies", response_model=list[MethodologyOut], summary="Implemented methodologies"
)
async def methodologies() -> list[MethodologyOut]:
    return [MethodologyOut(**m) for m in list_methodologies()]
