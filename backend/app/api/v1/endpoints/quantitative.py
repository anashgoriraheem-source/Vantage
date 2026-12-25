"""Quantitative Analysis API (Phase 4). Thin routes over QuantitativeService."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.database.session import get_db
from app.quantitative.calculations.catalog import list_catalog
from app.quantitative.core.config import QUANT_METHODOLOGY_VERSION, QuantConfig
from app.quantitative.core.result import QuantResult
from app.quantitative.schemas.quantitative import (
    CompareRequest,
    ConfigurationOut,
    MatrixRequest,
    MetricCatalogOut,
    PortfolioRequest,
    QuantEnvelope,
    RankRequest,
)

router = APIRouter(prefix="/quantitative", tags=["quantitative"])
DbDep = Annotated[Session, Depends(get_db)]


def _config(
    request: Request, window=None, benchmark_id=None, as_of=None, risk_free=None, mar=None
) -> QuantConfig:
    return QuantConfig(
        observation_window=window,
        benchmark_instrument_id=benchmark_id,
        as_of=as_of,
        risk_free_rate_annual=risk_free,
        target_return_per_period=mar or 0.0,
    )


def _service(request: Request, session: Session):
    from app.quantitative.services.quantitative_service import QuantitativeService

    return QuantitativeService(session)


def _env(quant: QuantResult) -> QuantEnvelope:
    data = quant.to_dict()
    return QuantEnvelope(**data)


def _common(request, session, fn, instrument_id, window, benchmark_id, as_of, risk_free, mar):
    cfg = _config(request, window, benchmark_id, as_of, risk_free, mar)
    return _env(fn(_service(request, session), instrument_id, cfg))


# -- single-instrument ---------------------------------------------------------
@router.get("/instruments/{instrument_id}/returns", response_model=QuantEnvelope)
async def get_returns(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    window: int | None = None,
    as_of: date | None = None,
) -> QuantEnvelope:
    return _common(
        request,
        session,
        lambda s, i, c: s.returns(i, c),
        instrument_id,
        window,
        None,
        as_of,
        None,
        None,
    )


@router.get("/instruments/{instrument_id}/cumulative-performance", response_model=QuantEnvelope)
async def get_cumulative(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    window: int | None = None,
    as_of: date | None = None,
) -> QuantEnvelope:
    return _common(
        request,
        session,
        lambda s, i, c: s.cumulative_performance(i, c),
        instrument_id,
        window,
        None,
        as_of,
        None,
        None,
    )


@router.get("/instruments/{instrument_id}/annualized-performance", response_model=QuantEnvelope)
async def get_annualized(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    window: int | None = None,
    as_of: date | None = None,
) -> QuantEnvelope:
    return _common(
        request,
        session,
        lambda s, i, c: s.annualized_performance(i, c),
        instrument_id,
        window,
        None,
        as_of,
        None,
        None,
    )


@router.get("/instruments/{instrument_id}/volatility", response_model=QuantEnvelope)
async def get_volatility(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    benchmark_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> QuantEnvelope:
    return _common(
        request,
        session,
        lambda s, i, c: s.volatility(i, c),
        instrument_id,
        window,
        benchmark_id,
        as_of,
        None,
        None,
    )


@router.get("/instruments/{instrument_id}/drawdown", response_model=QuantEnvelope)
async def get_drawdown(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    window: int | None = None,
    as_of: date | None = None,
) -> QuantEnvelope:
    return _common(
        request,
        session,
        lambda s, i, c: s.drawdown(i, c),
        instrument_id,
        window,
        None,
        as_of,
        None,
        None,
    )


@router.get("/instruments/{instrument_id}/risk-metrics", response_model=QuantEnvelope)
async def get_risk_metrics(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    risk_free_rate: float | None = None,
    mar: float | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> QuantEnvelope:
    return _common(
        request,
        session,
        lambda s, i, c: s.risk_metrics(i, c),
        instrument_id,
        window,
        None,
        as_of,
        risk_free_rate,
        mar,
    )


@router.get("/instruments/{instrument_id}/statistics", response_model=QuantEnvelope)
async def get_statistics(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    as_of: date | None = None,
) -> QuantEnvelope:
    cfg = _config(request, None, None, as_of)
    return _env(_service(request, session).statistics(instrument_id, cfg))


@router.get("/instruments/{instrument_id}/distribution", response_model=QuantEnvelope)
async def get_distribution(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    as_of: date | None = None,
) -> QuantEnvelope:
    cfg = _config(request, None, None, as_of)
    return _env(_service(request, session).distribution(instrument_id, cfg))


@router.get("/instruments/{instrument_id}/time-series", response_model=QuantEnvelope)
async def get_time_series(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    window: int | None = None,
    as_of: date | None = None,
) -> QuantEnvelope:
    return _common(
        request,
        session,
        lambda s, i, c: s.time_series(i, c),
        instrument_id,
        window,
        None,
        as_of,
        None,
        None,
    )


@router.get("/instruments/{instrument_id}/benchmark-analysis", response_model=QuantEnvelope)
async def get_benchmark_analysis(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    benchmark_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> QuantEnvelope:
    return _common(
        request,
        session,
        lambda s, i, c: s.benchmark_analysis(i, c),
        instrument_id,
        window,
        benchmark_id,
        as_of,
        None,
        None,
    )


@router.get("/instruments/{instrument_id}/beta-alpha", response_model=QuantEnvelope)
async def get_beta_alpha(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    benchmark_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> QuantEnvelope:
    return _common(
        request,
        session,
        lambda s, i, c: s.beta_alpha(i, c),
        instrument_id,
        window,
        benchmark_id,
        as_of,
        None,
        None,
    )


@router.get("/instruments/{instrument_id}/tracking-error", response_model=QuantEnvelope)
async def get_tracking_error(
    request: Request,
    session: DbDep,
    instrument_id: Annotated[uuid.UUID, Path()],
    benchmark_id: uuid.UUID | None = None,
    window: int | None = None,
    as_of: date | None = None,
) -> QuantEnvelope:
    return _common(
        request,
        session,
        lambda s, i, c: s.tracking_error(i, c),
        instrument_id,
        window,
        benchmark_id,
        as_of,
        None,
        None,
    )


# -- multi-instrument -------------------------------------------------------------
@router.post("/correlation-matrix", response_model=QuantEnvelope)
async def post_corr_matrix(
    request: Request, session: DbDep, payload: MatrixRequest
) -> QuantEnvelope:
    cfg = _body_config(payload)
    return _env(
        _service(request, session).correlation_matrix(
            payload.instrument_ids, cfg, common_only=payload.common_only
        )
    )


@router.post("/covariance-matrix", response_model=QuantEnvelope)
async def post_cov_matrix(
    request: Request, session: DbDep, payload: MatrixRequest
) -> QuantEnvelope:
    cfg = _body_config(payload)
    return _env(
        _service(request, session).covariance_matrix(
            payload.instrument_ids, cfg, common_only=payload.common_only
        )
    )


@router.post("/compare", response_model=QuantEnvelope)
async def post_compare(request: Request, session: DbDep, payload: CompareRequest) -> QuantEnvelope:
    cfg = _body_config(payload)
    return _env(_service(request, session).compare(payload.instrument_ids, cfg, persist=True))


@router.post("/rank", response_model=QuantEnvelope)
async def post_rank(request: Request, session: DbDep, payload: RankRequest) -> QuantEnvelope:
    cfg = _body_config(payload)
    try:
        quant = _service(request, session).rank(
            payload.instrument_ids, cfg, payload.primary_metric, payload.weights, persist=True
        )
    except ValueError as exc:
        raise AppError(str(exc), code="VALIDATION_ERROR", status_code=422) from None
    return _env(quant)


# -- portfolio ---------------------------------------------------------------------
@router.post("/portfolio/analyze", response_model=QuantEnvelope)
async def post_portfolio(
    request: Request, session: DbDep, payload: PortfolioRequest
) -> QuantEnvelope:
    return _portfolio(request, session, payload, backtest=False)


@router.post("/portfolio/backtest", response_model=QuantEnvelope)
async def post_portfolio_backtest(
    request: Request, session: DbDep, payload: PortfolioRequest
) -> QuantEnvelope:
    return _portfolio(request, session, payload, backtest=True)


@router.get("/portfolio/metrics", response_model=QuantEnvelope)
async def get_portfolio_metrics(
    request: Request,
    session: DbDep,
    instrument_ids: str = Query(description="comma-separated instrument UUIDs"),
    weights: str = Query(description="comma-separated weights aligned with instrument_ids"),
    benchmark_id: uuid.UUID | None = None,
    risk_free_rate: float | None = None,
) -> QuantEnvelope:
    ids = [x.strip() for x in instrument_ids.split(",") if x.strip()]
    ws = [x.strip() for x in weights.split(",") if x.strip()]
    if len(ids) != len(ws) or not ids:
        raise AppError(
            "instrument_ids and weights must align and be non-empty",
            code="VALIDATION_ERROR",
            status_code=422,
        )
    try:
        weight_map = {iid: float(w) for iid, w in zip(ids, ws, strict=True)}
        for iid in ids:
            uuid.UUID(iid)
    except (ValueError, TypeError):
        raise AppError(
            "invalid instrument id or weight value", code="VALIDATION_ERROR", status_code=422
        ) from None
    payload = PortfolioRequest(
        weights=weight_map,
        benchmark_instrument_id=benchmark_id,
        risk_free_rate_annual=risk_free_rate,
    )
    return _portfolio(request, session, payload, backtest=False)


def _portfolio(
    request: Request, session: Session, payload: PortfolioRequest, *, backtest: bool
) -> QuantEnvelope:
    cfg = _body_config(payload)
    try:
        quant = _service(request, session).portfolio(
            payload.weights,
            cfg,
            benchmark_id=payload.benchmark_instrument_id,
            long_only=payload.long_only,
            persist=True,
            backtest=backtest,
        )
    except ValueError as exc:  # InvalidWeightsError subclasses ValueError
        raise AppError(str(exc), code="VALIDATION_ERROR", status_code=422) from None
    return _env(quant)


def _body_config(payload) -> QuantConfig:
    as_of = date.fromisoformat(payload.as_of) if getattr(payload, "as_of", None) else None
    return QuantConfig(
        observation_window=getattr(payload, "observation_window", None),
        benchmark_instrument_id=getattr(payload, "benchmark_instrument_id", None),
        as_of=as_of,
        risk_free_rate_annual=getattr(payload, "risk_free_rate_annual", None),
    )


# -- catalog / configuration ---------------------------------------------------------
@router.get("/metrics/catalog", response_model=list[MetricCatalogOut])
async def metrics_catalog() -> list[MetricCatalogOut]:
    return [MetricCatalogOut(**m) for m in list_catalog()]


@router.get("/methodologies", response_model=list[MetricCatalogOut])
async def methodologies() -> list[MetricCatalogOut]:
    return [MetricCatalogOut(**m) for m in list_catalog()]


@router.get("/configuration", response_model=ConfigurationOut)
async def configuration(request: Request) -> ConfigurationOut:
    defaults = QuantConfig()
    return ConfigurationOut(
        methodology_version=QUANT_METHODOLOGY_VERSION,
        trading_days_per_year=defaults.trading_days_per_year,
        rolling_window=defaults.rolling_window,
        min_observations=defaults.min_observations,
        risk_free_rate_annual=defaults.risk_free_rate_annual,
        target_return_per_period=defaults.target_return_per_period,
        note="defaults; per-request overrides via query/body (risk_free_rate, mar, window)",
    )
