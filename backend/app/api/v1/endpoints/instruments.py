"""Instrument master endpoints."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.schemas.market_data import (
    CorporateActionOut,
    CoverageOut,
    InstrumentOut,
    PaginatedResponse,
    PriceOut,
)
from app.services.data_service import DataQueryService, get_data_query_service

router = APIRouter(prefix="/instruments", tags=["instruments"])
ServiceDep = Annotated[DataQueryService, Depends(get_data_query_service)]
DbDep = Annotated[Session, Depends(get_db)]
LimitQ = Annotated[int, Query(ge=1, le=1000)]
OffsetQ = Annotated[int, Query(ge=0)]


def _instrument_or_404(session: Session, service: DataQueryService, instrument_id: uuid.UUID):
    instrument = service.get_instrument(session, instrument_id)
    if instrument is None:
        raise NotFoundError("Instrument not found.")
    return instrument


@router.get("", response_model=PaginatedResponse[InstrumentOut], summary="List instruments")
async def list_instruments(
    session: DbDep,
    service: ServiceDep,
    q: str | None = None,
    exchange: str | None = None,
    instrument_type: str | None = None,
    limit: LimitQ = 100,
    offset: OffsetQ = 0,
) -> PaginatedResponse[InstrumentOut]:
    rows, total = service.list_instruments(
        session,
        q=q,
        exchange=exchange,
        instrument_type=instrument_type,
        limit=limit,
        offset=offset,
    )
    return PaginatedResponse(
        items=[InstrumentOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/search", response_model=PaginatedResponse[InstrumentOut], summary="Search instruments"
)
async def search_instruments(
    session: DbDep,
    service: ServiceDep,
    q: str,
    exchange: str | None = None,
    limit: LimitQ = 100,
    offset: OffsetQ = 0,
) -> PaginatedResponse[InstrumentOut]:
    return await list_instruments(
        session,
        service,
        q=q,
        exchange=exchange,
        instrument_type=None,
        limit=limit,
        offset=offset,
    )


@router.get("/{instrument_id}", response_model=InstrumentOut, summary="Get instrument")
async def get_instrument(
    session: DbDep,
    service: ServiceDep,
    instrument_id: Annotated[uuid.UUID, Path()],
) -> InstrumentOut:
    return InstrumentOut.model_validate(_instrument_or_404(session, service, instrument_id))


@router.get(
    "/{instrument_id}/history",
    response_model=PaginatedResponse[PriceOut],
    summary="Standardized historical prices",
)
async def instrument_history(
    session: DbDep,
    service: ServiceDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    start: date | None = None,
    end: date | None = None,
    limit: LimitQ = 100,
    offset: OffsetQ = 0,
) -> PaginatedResponse[PriceOut]:
    _instrument_or_404(session, service, instrument_id)
    rows, total = service.history(session, instrument_id, start, end, limit, offset)
    return PaginatedResponse(
        items=[PriceOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{instrument_id}/coverage",
    response_model=CoverageOut,
    summary="Dataset coverage vs trading calendar",
)
async def instrument_coverage(
    session: DbDep,
    service: ServiceDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    provider_id: str | None = None,
    start: date | None = None,
    end: date | None = None,
) -> CoverageOut:
    instrument = _instrument_or_404(session, service, instrument_id)
    result = service.coverage(session, instrument, provider_id, start, end)
    return CoverageOut(**{**result.__dict__})


@router.get(
    "/{instrument_id}/corporate-actions",
    response_model=PaginatedResponse[CorporateActionOut],
    summary="Corporate actions",
)
async def instrument_corporate_actions(
    session: DbDep,
    service: ServiceDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    limit: LimitQ = 100,
    offset: OffsetQ = 0,
) -> PaginatedResponse[CorporateActionOut]:
    _instrument_or_404(session, service, instrument_id)
    rows, total = service.corporate_actions(session, instrument_id, limit, offset)
    return PaginatedResponse(
        items=[CorporateActionOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
