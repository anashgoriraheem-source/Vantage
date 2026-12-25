"""Consistent quantitative result envelope (Part 19 shape)."""

from dataclasses import dataclass, field
from typing import Any

from app.quantitative.core.config import QUANT_METHODOLOGY_VERSION
from app.utils.time_utils import utc_now_iso


@dataclass
class QuantResult:
    metric: str
    result: dict[str, Any]
    instrument_id: str | None = None
    benchmark_id: str | None = None
    period_start: str | None = None
    period_end: str | None = None
    sample_count: int = 0
    observation_frequency: str = "daily sessions (stored bars)"
    methodology: str = QUANT_METHODOLOGY_VERSION
    annualization: str | None = None
    interpretation: str = ""
    warnings: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    data_quality: str = "validated"
    config_hash: str | None = None
    calculation_id: str | None = None
    calculated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric": self.metric,
            "instrument_id": self.instrument_id,
            "benchmark_id": self.benchmark_id,
            "period": {"start": self.period_start, "end": self.period_end},
            "observation_frequency": self.observation_frequency,
            "sample_count": self.sample_count,
            "methodology": self.methodology,
            "annualization": self.annualization,
            "data_quality": self.data_quality,
            "result": self.result,
            "interpretation": self.interpretation,
            "warnings": self.warnings,
            "limitations": self.limitations,
            "config_hash": self.config_hash,
            "calculation_id": self.calculation_id,
            "calculated_at": self.calculated_at,
        }
