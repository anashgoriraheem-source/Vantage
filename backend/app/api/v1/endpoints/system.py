"""System information endpoints (status / version / capabilities)."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.schemas.system import (
    CapabilitiesResponse,
    SystemStatusResponse,
    VersionResponse,
)
from app.services.system_service import SystemService, get_system_service

router = APIRouter(prefix="/system", tags=["system"])

ServiceDep = Annotated[SystemService, Depends(get_system_service)]


@router.get("/status", response_model=SystemStatusResponse, summary="System + DB status")
async def system_status(service: ServiceDep) -> SystemStatusResponse:
    return service.status()


@router.get("/version", response_model=VersionResponse, summary="Versions")
async def system_version(service: ServiceDep) -> VersionResponse:
    return service.version()


@router.get("/capabilities", response_model=CapabilitiesResponse, summary="Capabilities")
async def system_capabilities(service: ServiceDep) -> CapabilitiesResponse:
    return service.capabilities()
