"""Explainable interpretations derived strictly from calculated fields."""

from typing import Any


def interpret(analysis_type: str, result: dict[str, Any]) -> str:
    if analysis_type == "relative_strength":
        rel = result.get("relative_return_aligned_dates")
        if rel is None:
            return "Relative performance could not be computed on aligned dates for this window."
        if rel > 0:
            return "The instrument outperformed its benchmark over the aligned observation window."
        if rel < 0:
            return (
                "The instrument underperformed its benchmark over the aligned observation window."
            )
        return "The instrument matched its benchmark over the aligned observation window."
    if analysis_type == "trend":
        direction = (result.get("medium") or {}).get("direction", "UNKNOWN")
        return (
            f"Medium-horizon trend classification is {direction} "
            "(slope t-statistic rule; descriptive only)."
        )
    if analysis_type == "volatility":
        return (
            f"Volatility relative to the instrument's own history is "
            f"{result.get('classification', 'UNKNOWN')} "
            f"(percentile rank {result.get('percentile_rank_vs_own_history')})."
        )
    if analysis_type == "regime":
        return (
            f"Deterministic regime classification is {result.get('regime', 'UNKNOWN')} "
            f"because {result.get('reason', 'features were insufficient')}."
        )
    if analysis_type == "momentum":
        roc = (result.get("roc") or {}).get("roc_20")
        if roc is None:
            return "Momentum over 20 sessions is unavailable for the stored history."
        return (
            "20-session momentum is positive."
            if roc > 0
            else "20-session momentum is negative."
            if roc < 0
            else "20-session momentum is zero for the stored history."
        )
    if analysis_type == "correlation":
        value = result.get("pearson")
        if value is None:
            return "Correlation could not be computed (insufficient aligned observations)."
        return (
            f"Daily returns show {'positive' if value > 0 else 'negative' if value < 0 else 'no'} "
            "linear association over aligned dates; association is not causation."
        )
    if analysis_type == "anomalies":
        count = result.get("count", 0)
        return (
            f"{count} observation(s) exceeded the robust-z threshold and require "
            "investigation; no cause is inferred."
        )
    return "See result fields for the calculated values and limitations."
