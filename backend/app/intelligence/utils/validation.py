"""Series validation shared by every calculation (Part 17)."""

from app.intelligence.core.analysis_errors import InsufficientDataError
from app.intelligence.core.types import PriceBar


def require_observations(
    bars: list[PriceBar], minimum: int, *, context: str = "analysis"
) -> list[PriceBar]:
    """Return date-sorted bars or raise a structured insufficient-data error."""
    if len(bars) < minimum:
        raise InsufficientDataError(
            f"Insufficient observations for {context}: have {len(bars)}, need >= {minimum}.",
            details={"actual": len(bars), "required": minimum, "context": context},
        )
    ordered = sorted(bars, key=lambda b: b.trading_date)
    dates = [b.trading_date for b in ordered]
    if len(set(dates)) != len(dates):
        raise InsufficientDataError(
            f"Duplicate trading dates in series for {context}; resolve duplicates first.",
            details={"context": context},
        )
    if any(b.close <= 0 for b in ordered):
        raise InsufficientDataError(
            f"Non-positive close price in series for {context}.",
            details={"context": context},
        )
    return ordered


def quality_limitations(bars: list[PriceBar]) -> list[str]:
    """Human-readable caveats derived from stored quality/adjustment flags."""
    notes: list[str] = []
    flags = {b.quality_flag for b in bars}
    statuses = {b.adjustment_status for b in bars}
    if "SUSPECTED_ANOMALY" in flags:
        notes.append(
            "series contains SUSPECTED_ANOMALY flagged observations (retained, not removed)"
        )
    if "UNADJUSTED" in statuses and "PROVIDER_ADJUSTED" not in statuses:
        notes.append(
            "prices are unadjusted closes as stored (no corporate-action adjustment applied)"
        )
    if "PROVIDER_ADJUSTED" in statuses:
        notes.append("adjusted closes used where provider supplied them (provider methodology)")
    providers = {b.provider_id for b in bars if b.provider_id}
    if len(providers) > 1:
        notes.append(
            f"series mixes providers {sorted(providers)}; cross-provider consistency not verified"
        )
    return notes
