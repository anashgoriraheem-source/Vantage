from typing import Literal

from pydantic import BaseModel

from app.schemas.common import DatabaseHealthSchema

CapabilityStatus = Literal["implemented", "planned", "unavailable", "disabled"]


class SystemStatusResponse(BaseModel):
    application_status: str
    api_status: str
    database: DatabaseHealthSchema
    environment: str
    uptime_seconds: float
    version: str
    timestamp: str


class VersionResponse(BaseModel):
    application: str
    version: str
    api_version: str
    build_id: str


class CapabilitySchema(BaseModel):
    name: str
    status: CapabilityStatus
    description: str


class CapabilitiesResponse(BaseModel):
    capabilities: list[CapabilitySchema]
