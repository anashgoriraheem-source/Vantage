"""Standard explainable analysis result container (Part 13)."""

from dataclasses import dataclass, field
from typing import Any

from app.intelligence.core.analysis_context import METHODOLOGY_VERSION
from app.utils.time_utils import utc_now_iso


@dataclass
class AnalysisResult:
    analysis_type: str
    result: dict[str, Any]
    interpretation: str
    limitations: list[str] = field(default_factory=list)
    data_quality: str = "validated"
    instrument_id: str | None = None
    benchmark_id: str | None = None
    observation_window: str | None = None
    methodology_version: str = METHODOLOGY_VERSION
    calculated_at: str = field(default_factory=utc_now_iso)
    config_hash: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "analysis_type": self.analysis_type,
            "instrument_id": self.instrument_id,
            "benchmark": self.benchmark_id,
            "observation_window": self.observation_window,
            "result": self.result,
            "interpretation": self.interpretation,
            "data_quality": self.data_quality,
            "limitations": self.limitations,
            "methodology_version": self.methodology_version,
            "calculated_at": self.calculated_at,
            "config_hash": self.config_hash,
        }
