"""Data providers / ingestion jobs / local import / quality endpoints."""

import base64
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, NotFoundError
from app.data_engine.importers import (
    parse_csv_text,
    parse_json_text,
    parse_parquet_bytes,
)
from app.data_engine.providers.registry import ProviderNotFoundError
from app.database.session import get_db
from app.models.market_data import DataIngestionJob
from app.schemas.market_data import (
    ImportRequest,
    ImportResultOut,
    IngestionJobCreate,
    IngestionJobOut,
    PaginatedResponse,
    ProviderOut,
    ProviderStatusOut,
    QualityIssueOut,
    QualitySummaryOut,
)
from app.services.data_service import (
    DataQueryService,
    get_data_query_service,
    get_ingestion_service,
)

router = APIRouter(prefix="/data", tags=["data"])
ServiceDep = Annotated[DataQueryService, Depends(get_data_query_service)]
DbDep = Annotated[Session, Depends(get_db)]


# -- providers ---------------------------------------------------------------
@router.get("/providers", response_model=list[ProviderOut], summary="Registered providers")
async def list_providers(request: Request) -> list[ProviderOut]:
    registry = request.app.state.provider_registry
    return [
        ProviderOut(
            provider_id=p.provider_id,
            name=p.display_name,
            source_type=p.source_type,
            priority=p.priority,
            enabled=registry.is_enabled(p.provider_id),
            capabilities=sorted(str(c) for c in p.capabilities),
            limitations=list(p.limitations),
        )
        for p in registry.list_all()
    ]


@router.get(
    "/providers/{provider_id}/status",
    response_model=ProviderStatusOut,
    summary="Provider health/capabilities",
)
async def provider_status(request: Request, provider_id: str) -> ProviderStatusOut:
    registry = request.app.state.provider_registry
    try:
        provider = registry.get(provider_id)
    except ProviderNotFoundError:
        raise NotFoundError(f"Provider {provider_id} not found.") from None
    health = provider.health()
    return ProviderStatusOut(
        provider_id=provider.provider_id,
        name=provider.display_name,
        enabled=registry.is_enabled(provider.provider_id),
        health_status=health.status,
        health_detail=health.detail,
        capabilities=sorted(str(c) for c in provider.capabilities),
        limitations=list(provider.limitations),
    )


# -- ingestion jobs ------------------------------------------------------------
@router.post(
    "/ingestion/jobs",
    response_model=IngestionJobOut,
    summary="Create + execute provider fetch job (synchronous, local)",
)
async def create_ingestion_job(request: Request, payload: IngestionJobCreate) -> IngestionJobOut:
    if payload.end_date < payload.start_date:
        raise AppError("end_date must be >= start_date", code="VALIDATION_ERROR", status_code=422)
    registry = request.app.state.provider_registry
    try:
        registry.get(payload.provider_id)
    except ProviderNotFoundError:
        raise NotFoundError(f"Provider {payload.provider_id} not found.") from None
    params = {
        "provider_id": payload.provider_id,
        "provider_symbol": payload.provider_symbol,
        "instrument_symbol": payload.instrument_symbol or payload.provider_symbol,
        "exchange_code": payload.exchange_code.upper(),
        "instrument_type": payload.instrument_type.upper(),
        "currency": payload.currency.upper(),
        "instrument_name": payload.instrument_name,
        "start_date": payload.start_date.isoformat(),
        "end_date": payload.end_date.isoformat(),
    }
    service = get_ingestion_service(request)
    job = service.create_and_execute_provider_job(params)
    return IngestionJobOut.model_validate(job)


@router.get(
    "/ingestion/jobs",
    response_model=PaginatedResponse[IngestionJobOut],
    summary="List ingestion jobs",
)
async def list_ingestion_jobs(
    session: DbDep,
    service: ServiceDep,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PaginatedResponse[IngestionJobOut]:
    rows, total = service.jobs(session, limit, offset)
    return PaginatedResponse(
        items=[IngestionJobOut.model_validate(j) for j in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/ingestion/jobs/{job_id}",
    response_model=IngestionJobOut,
    summary="Get ingestion job",
)
async def get_ingestion_job(
    session: DbDep, job_id: Annotated[uuid.UUID, Path()]
) -> IngestionJobOut:
    job = session.get(DataIngestionJob, job_id)
    if job is None:
        raise NotFoundError("Ingestion job not found.")
    return IngestionJobOut.model_validate(job)


# -- local import ----------------------------------------------------------------
@router.post(
    "/import", response_model=ImportResultOut, summary="Import CSV/JSON/Parquet file content"
)
async def import_data(request: Request, payload: ImportRequest) -> ImportResultOut:
    provided = sum(
        x is not None for x in (payload.csv_text, payload.json_text, payload.parquet_base64)
    )
    if provided != 1:
        raise AppError(
            "Exactly one of csv_text, json_text, parquet_base64 must be provided",
            code="VALIDATION_ERROR",
            status_code=422,
        )
    settings = request.app.state.settings
    defaults = {
        "symbol": payload.instrument_symbol,
        "currency": payload.currency.upper(),
        "exchange": payload.exchange_code.upper(),
    }
    if payload.csv_text is not None:
        parsed = parse_csv_text(payload.csv_text, defaults)
    elif payload.json_text is not None:
        parsed = parse_json_text(payload.json_text, defaults)
    else:
        try:
            raw = base64.b64decode(payload.parquet_base64 or "", validate=True)
        except Exception:
            raise AppError(
                "parquet_base64 is not valid base64", code="VALIDATION_ERROR", status_code=422
            ) from None
        parsed = parse_parquet_bytes(raw, defaults)
    if parsed.total_rows > settings.DATA_IMPORT_MAX_ROWS:
        raise AppError(
            f"import exceeds DATA_IMPORT_MAX_ROWS={settings.DATA_IMPORT_MAX_ROWS}",
            code="VALIDATION_ERROR",
            status_code=422,
        )
    service = get_ingestion_service(request)
    result = service.execute_import(
        parsed.records,
        exchange_code=payload.exchange_code.upper(),
        instrument_symbol=payload.instrument_symbol.upper(),
        instrument_type=payload.instrument_type.upper(),
        currency=payload.currency.upper(),
        dry_run=payload.dry_run,
    )
    merged = {**result, "records_parsed": parsed.total_rows, "parse_errors": parsed.errors}
    return ImportResultOut(**merged)


# -- quality -----------------------------------------------------------------------
@router.get("/quality/summary", response_model=QualitySummaryOut, summary="Quality summary")
async def quality_summary(session: DbDep, service: ServiceDep) -> QualitySummaryOut:
    return QualitySummaryOut(**service.quality_summary(session))


@router.get(
    "/quality/issues",
    response_model=PaginatedResponse[QualityIssueOut],
    summary="Quality issues",
)
async def quality_issues(
    session: DbDep,
    service: ServiceDep,
    instrument_id: uuid.UUID | None = None,
    severity: str | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PaginatedResponse[QualityIssueOut]:
    rows, total = service.quality_issues(session, instrument_id, severity, limit, offset)
    return PaginatedResponse(
        items=[QualityIssueOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
