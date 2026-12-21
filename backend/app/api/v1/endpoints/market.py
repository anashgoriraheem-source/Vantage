"""Market overview / indices / status / calendars endpoints."""

from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.schemas.market_data import (
    CalendarDayOut,
    ExchangeOut,
    IndexOut,
    MarketOverviewOut,
)
from app.services.data_service import DataQueryService, get_data_query_service
from app.utils.time_utils import utc_now

router = APIRouter(prefix="/market", tags=["market"])
ServiceDep = Annotated[DataQueryService, Depends(get_data_query_service)]
DbDep = Annotated[Session, Depends(get_db)]


@router.get("/overview", response_model=MarketOverviewOut, summary="Market/data overview")
async def market_overview(session: DbDep, service: ServiceDep) -> MarketOverviewOut:
    data: dict[str, Any] = service.overview(session)
    data["exchanges"] = [ExchangeOut.model_validate(e) for e in data["exchanges"]]
    return MarketOverviewOut(**data)


@router.get("/indices", response_model=list[IndexOut], summary="Registered indices")
async def market_indices(
    session: DbDep, service: ServiceDep, exchange: str | None = None
) -> list[IndexOut]:
    return [IndexOut.model_validate(i) for i in service.list_indices(session, exchange)]


@router.get("/status", summary="Exchange status for a date")
async def market_status(
    session: DbDep,
    service: ServiceDep,
    exchange: str = "NSE",
    on: date | None = None,
) -> dict[str, Any]:
    return service.market_status(session, exchange, on or utc_now().date())


@router.get("/calendars", response_model=list[CalendarDayOut], summary="Trading calendar days")
async def market_calendars(
    session: DbDep,
    service: ServiceDep,
    exchange: str = "NSE",
    start: date | None = None,
    end: date | None = None,
    trading_only: bool = False,
) -> list[CalendarDayOut]:
    days = service.calendars(session, exchange, start, end, trading_only)
    if not days and start is None and end is None:
        # Honest empty state: no calendar stored yet for this exchange.
        return []
    if not days and exchange.upper() not in {"NSE", "BSE", "XNYS", "XLON", "XETR", "XTKS"}:
        raise NotFoundError(f"Unknown exchange {exchange}.")
    return [CalendarDayOut.model_validate(d) for d in days]
