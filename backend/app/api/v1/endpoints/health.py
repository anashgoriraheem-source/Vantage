"""Health endpoint — liveness only (no dependency checks)."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.schemas.health import HealthResponse
from app.services.system_service import SystemService, get_system_service

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Liveness check")
async def health(
    service: Annotated[SystemService, Depends(get_system_service)],
) -> HealthResponse:
    return service.health()
