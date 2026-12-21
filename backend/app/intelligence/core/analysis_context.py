"""Validated analysis configuration (reproducibility: config hash)."""

import hashlib
import json
import uuid
from datetime import date

from pydantic import BaseModel, Field

METHODOLOGY_VERSION = "1.0"


class AnalysisConfig(BaseModel):
    """All parameters affecting a calculation, validated and hashable."""

    as_of: date | None = None
    provider_id: str | None = None
    observation_window: int = Field(default=60, ge=2, le=5000)
    short_window: int = Field(default=20, ge=2, le=5000)
    long_window: int = Field(default=126, ge=2, le=5000)
    benchmark_instrument_id: uuid.UUID | None = None
    trading_days_per_year: int = Field(default=252, ge=1, le=366)
    anomaly_threshold: float = Field(default=3.5, ge=1.0, le=20.0)
    min_observations: int = Field(default=10, ge=2, le=5000)
    methodology_version: str = METHODOLOGY_VERSION

    def config_hash(self) -> str:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()[:16]


def dataset_fingerprint(bars) -> str:
    """Changes whenever the underlying stored series changes (cache key part).

    Based on count + first/last date + last close: a new bar or a revision of
    the latest bar changes it. (Full-series hashing deferred; documented.)
    """
    if not bars:
        return "empty"
    first, last = bars[0], bars[-1]
    raw = f"{len(bars)}|{first.trading_date}|{last.trading_date}|{last.close}|{last.adj_close}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]
