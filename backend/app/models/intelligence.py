"""Phase 3 analysis-run persistence (reproducibility + cache invalidation)."""

import uuid

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class AnalysisRun(BaseModel):
    __tablename__ = "analysis_runs"

    analysis_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    instrument_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("instruments.id"), nullable=True, index=True
    )
    benchmark_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("instruments.id"), nullable=True, index=True
    )
    config_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    config_hash: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    data_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    methodology_version: Mapped[str] = mapped_column(String(32), nullable=False)
    result_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    interpretation: Mapped[str] = mapped_column(String(2048), nullable=False, default="")
    limitations_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    data_quality: Mapped[str] = mapped_column(String(32), nullable=False, default="validated")
