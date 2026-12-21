"""VANTAGE API application factory (Phase 1 foundation).

Lifespan owns startup/shutdown logging and engine disposal. Schema creation
is NEVER done here — Alembic migrations own DDL (see migrations/).
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.logging import get_logger, setup_logging
from app.core.middleware import (
    RequestIDMiddleware,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
    error_body,
)
from app.core.security import cors_origins, trusted_hosts
from app.data_engine.ingestion import IngestionService
from app.data_engine.providers.registry import build_provider_registry
from app.data_engine.seed import seed_reference_data
from app.database.health import SqlDatabaseHealthChecker
from app.database.session import make_engine, make_session_factory
from app.domain.exceptions.errors import DomainError, DomainNotFoundError
from app.intelligence.core.analysis_service import AnalysisService
from app.intelligence.services.market_intelligence_service import (
    MarketIntelligenceService,
)
from app.intelligence.services.regime_service import RegimeService
from app.intelligence.services.sector_intelligence_service import (
    SectorIntelligenceService,
)
from app.intelligence.services.stock_intelligence_service import (
    StockIntelligenceService,
)
from app.services.data_service import DataQueryService
from app.services.system_service import SystemService

logger = get_logger(__name__)

HTTP_CODE_MAP = {
    404: "RESOURCE_NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    413: "REQUEST_TOO_LARGE",
}


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        logger.warning("AppError %s: %s", exc.code, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(DomainNotFoundError)
    async def domain_not_found_handler(_: Request, exc: DomainNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content=error_body(exc.code, exc.message))

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=422, content=error_body(exc.code, exc.message))

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {
                "loc": list(err.get("loc", ())),
                "msg": err.get("msg", ""),
                "type": err.get("type", ""),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content=error_body("VALIDATION_ERROR", "Request validation failed.", details),
        )

    @app.exception_handler(SQLAlchemyError)
    async def db_error_handler(_: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.error("Database error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content=error_body("DATABASE_ERROR", "Database operation failed."),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = HTTP_CODE_MAP.get(exc.status_code, "HTTP_ERROR")
        message = exc.detail if isinstance(exc.detail, str) else "HTTP error."
        return JSONResponse(status_code=exc.status_code, content=error_body(code, message))

    @app.exception_handler(Exception)
    async def unexpected_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unexpected error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content=error_body("INTERNAL_ERROR", "Internal server error."),
        )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging(settings.LOG_LEVEL, json_mode=settings.LOG_JSON)
    docs = settings.docs_enabled

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "Starting %s v%s env=%s db=%s",
            settings.APPLICATION_NAME,
            settings.APPLICATION_VERSION,
            settings.APP_ENV,
            settings.DATABASE_URL.split("://")[0],  # scheme only, never credentials
        )
        # Seed reference data (exchanges/indices/providers; identifiers only).
        # Failure here (e.g. migrations not yet applied) is logged, not fatal:
        # /system/status will report the database as down accurately.
        try:
            seed_reference_data(app.state.session_factory, app.state.provider_registry)
        except Exception as exc:  # noqa: BLE001 - startup must stay diagnosable
            logger.warning(
                "Reference-data seeding skipped (%s); run alembic upgrade head?",
                type(exc).__name__,
            )
        try:
            yield
        finally:
            engine = getattr(app.state, "engine", None)
            if engine is not None:
                engine.dispose()
            logger.info("Shutdown complete; database engine disposed.")

    app = FastAPI(
        title=settings.APPLICATION_NAME,
        description="Financial Intelligence and Quantitative Analytics Backend.",
        version=settings.APPLICATION_VERSION,
        docs_url="/docs" if docs else None,
        redoc_url="/redoc" if docs else None,
        openapi_url="/openapi.json" if docs else None,
        lifespan=lifespan,
    )

    engine = make_engine(settings.DATABASE_URL, echo=settings.DATABASE_ECHO)
    session_factory = make_session_factory(engine)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.system_service = SystemService.create(
        settings, SqlDatabaseHealthChecker(session_factory)
    )
    provider_registry = build_provider_registry(settings)
    app.state.provider_registry = provider_registry
    app.state.data_query_service = DataQueryService(provider_registry)
    app.state.ingestion_service = IngestionService(session_factory, provider_registry, settings)
    app.state.stock_intelligence_service = StockIntelligenceService()
    app.state.market_intelligence_service = MarketIntelligenceService()
    app.state.sector_intelligence_service = SectorIntelligenceService()
    app.state.regime_service = RegimeService()
    app.state.analysis_service = AnalysisService()

    origins = cors_origins(settings)
    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=False,
            allow_methods=["GET", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Accept", "Content-Type", "X-Request-ID"],
            expose_headers=["X-Request-ID"],
        )
    hosts = trusted_hosts(settings)
    if hosts:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestSizeLimitMiddleware, max_bytes=settings.MAX_REQUEST_SIZE_BYTES)
    app.add_middleware(RequestIDMiddleware)  # outermost: sets correlation ID first

    _register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.API_PREFIX)
    return app


app = create_app()

if __name__ == "__main__":  # pragma: no cover - manual run helper
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)
    logging.getLogger(__name__).info("manual run finished")
