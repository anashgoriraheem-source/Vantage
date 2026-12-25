"""System/health application service (no HTTP or ORM types leak into routes)."""

import time
from dataclasses import dataclass

from fastapi import Request

from app.core.config import Settings
from app.domain.interfaces.protocols import DatabaseHealthChecker
from app.schemas.common import DatabaseHealthSchema
from app.schemas.health import HealthResponse
from app.schemas.system import (
    CapabilitiesResponse,
    CapabilitySchema,
    SystemStatusResponse,
    VersionResponse,
)
from app.utils.time_utils import utc_now_iso

# Honest Phase-1 capability map: only foundation pieces are implemented.
CAPABILITIES: tuple[CapabilitySchema, ...] = (
    CapabilitySchema(
        name="backend_infrastructure",
        status="implemented",
        description="FastAPI app, config, logging, middleware, health endpoints (Phase 1).",
    ),
    CapabilitySchema(
        name="database",
        status="implemented",
        description="SQLAlchemy 2.x + Alembic; SQLite local, PostgreSQL configured.",
    ),
    CapabilitySchema(
        name="market_data",
        status="implemented",
        description=(
            "Phase 2 data engine: local import + Yahoo connector; "
            "official NSE/BSE channels unavailable (see /data/providers)."
        ),
    ),
    CapabilitySchema(
        name="market_intelligence",
        status="implemented",
        description=(
            "Phase 3 intelligence engine: overview/direction/breadth, "
            "stock/sector analytics, regimes, anomalies, correlations."
        ),
    ),
    CapabilitySchema(
        name="quantitative_analysis",
        status="implemented",
        description=(
            "Phase 4 quantitative engine: returns, volatility, drawdown, "
            "risk-adjusted metrics, beta/alpha, distribution, time-series, "
            "matrices, portfolio research, ranking, uncertainty."
        ),
    ),
    CapabilitySchema(
        name="historical_research",
        status="planned",
        description="Event database and event-study framework (Phase 5).",
    ),
    CapabilitySchema(
        name="predictive_analytics",
        status="planned",
        description="Machine-learning forecasting ecosystem (Phase 6). Not implemented.",
    ),
    CapabilitySchema(
        name="risk_analytics",
        status="planned",
        description="Model validation and risk intelligence (Phase 7).",
    ),
    CapabilitySchema(
        name="financial_education",
        status="planned",
        description="Beginner education backend (Phase 8).",
    ),
    CapabilitySchema(
        name="portfolio_analytics",
        status="planned",
        description="Unified portfolio API group (Phase 9).",
    ),
)


@dataclass
class SystemService:
    settings: Settings
    health_checker: DatabaseHealthChecker
    started_monotonic: float

    @classmethod
    def create(cls, settings: Settings, checker: DatabaseHealthChecker) -> "SystemService":
        return cls(settings=settings, health_checker=checker, started_monotonic=time.monotonic())

    def health(self) -> HealthResponse:
        return HealthResponse(
            status="ok",
            application=self.settings.APPLICATION_NAME,
            version=self.settings.APPLICATION_VERSION,
            timestamp=utc_now_iso(),
        )

    def status(self) -> SystemStatusResponse:
        connected = self.health_checker.check()
        return SystemStatusResponse(
            application_status="ok",
            api_status="ok",
            database=DatabaseHealthSchema(
                status="up" if connected else "down", connected=connected
            ),
            environment=self.settings.APP_ENV,
            uptime_seconds=max(0.0, time.monotonic() - self.started_monotonic),
            version=self.settings.APPLICATION_VERSION,
            timestamp=utc_now_iso(),
        )

    def version(self) -> VersionResponse:
        return VersionResponse(
            application=self.settings.APPLICATION_NAME,
            version=self.settings.APPLICATION_VERSION,
            api_version=self.settings.API_VERSION,
            build_id=self.settings.BUILD_ID,
        )

    def capabilities(self) -> CapabilitiesResponse:
        return CapabilitiesResponse(capabilities=list(CAPABILITIES))


def get_system_service(request: Request) -> SystemService:
    """FastAPI dependency: service instance stored on app.state by the factory."""
    return request.app.state.system_service  # type: ignore[return-value]
