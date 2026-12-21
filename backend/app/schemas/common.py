"""Shared response schemas, including the standard error envelope."""

from typing import Any

from pydantic import BaseModel, Field


class DatabaseHealthSchema(BaseModel):
    status: str = Field(description="up | down")
    connected: bool


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any = None


class ErrorEnvelope(BaseModel):
    success: bool = False
    error: ErrorDetail
    timestamp: str
    request_id: str | None = None
