"""Quantitative calculation configuration (validated, hashable, reproducible)."""

import hashlib
import json
import uuid
from datetime import date

from pydantic import BaseModel, Field

QUANT_METHODOLOGY_VERSION = "quant-1.0"


class QuantConfig(BaseModel):
    as_of: date | None = None
    provider_id: str | None = None
    observation_window: int | None = Field(default=None, ge=2, le=20000)
    benchmark_instrument_id: uuid.UUID | None = None
    # Annual (decimal, e.g. 0.06 = 6%). None -> 0.0 with explicit warning.
    risk_free_rate_annual: float | None = None
    # Per-period minimum acceptable return for Sortino (daily frequency here).
    target_return_per_period: float = 0.0
    trading_days_per_year: int = Field(default=252, ge=1, le=366)
    min_observations: int = Field(default=10, ge=2, le=20000)
    rolling_window: int = Field(default=20, ge=2, le=5000)
    methodology_version: str = QUANT_METHODOLOGY_VERSION

    def config_hash(self) -> str:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()[:16]

    @property
    def risk_free_rate(self) -> float:
        return float(self.risk_free_rate_annual or 0.0)

    @property
    def risk_free_warnings(self) -> list[str]:
        if self.risk_free_rate_annual is None:
            return [
                "risk_free_rate not supplied; 0.0 used (Sharpe/Treynor are "
                "relative to a zero risk-free assumption)"
            ]
        return []
