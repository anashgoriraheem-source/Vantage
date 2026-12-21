"""Deterministic regime rules (documented thresholds; NOT probabilities).

Features: slope t-stat over window, rolling-vol percentile rank,
current drawdown. Order: insufficient → high-vol uncertain (rank>=0.90 & |t|<2)
→ high-vol trending (rank>=0.90 & |t|>=2) → strong trend (|t|>=2) →
low-vol consolidation (|t|<1 & rank<=0.25) → range-bound (|t|<1) →
transitional (1<=|t|<2). Direction reported separately.
"""

from app.intelligence.calculations.returns import current_drawdown
from app.intelligence.calculations.trend import slope_stats
from app.intelligence.calculations.volatility import rolling_volatility
from app.intelligence.core.types import PriceBar


def classify_regime(bars: list[PriceBar], window: int = 60) -> dict:
    segment = bars[-window:] if len(bars) > window else list(bars)
    stats = slope_stats(segment)
    t_stat = stats.get("t_stat")
    rolls = rolling_volatility(segment, 20)
    rank = None
    if len(rolls) > 5 and rolls[-1] is not None:
        history = rolls[:-1]
        rank = sum(1 for v in history if v <= rolls[-1]) / len(history)
    dd = current_drawdown(segment)
    features = {
        "window_sessions": len(segment),
        "slope_t_stat": t_stat,
        "trend_direction": stats.get("direction"),
        "volatility_percentile_rank": rank,
        "current_drawdown": dd.get("current_drawdown"),
        "observations": len(bars),
    }
    if t_stat is None or len(segment) < 30:
        return {
            **features,
            "regime": "UNKNOWN",
            "direction": None,
            "reason": "fewer than 30 observations in regime window",
        }
    at = abs(t_stat)
    direction = "UP" if t_stat > 0 else "DOWN" if t_stat < 0 else "FLAT"
    if rank is not None and rank >= 0.90 and at < 2:
        regime, reason = "HIGH_VOLATILITY_UNCERTAIN", "vol rank>=0.90 with |t|<2"
    elif rank is not None and rank >= 0.90 and at >= 2:
        regime, reason = "HIGH_VOLATILITY_TRENDING", "vol rank>=0.90 with |t|>=2"
    elif at >= 2:
        regime = "BULLISH_TRENDING" if t_stat > 0 else "BEARISH_TRENDING"
        reason = "|t|>=2"
    elif at < 1 and rank is not None and rank <= 0.25:
        regime, reason = "LOW_VOLATILITY_CONSOLIDATION", "|t|<1 and vol rank<=0.25"
    elif at < 1:
        regime, reason = "RANGE_BOUND", "|t|<1"
    else:
        regime, reason = "TRANSITIONAL", "1<=|t|<2 without extreme volatility"
    return {**features, "regime": regime, "direction": direction, "reason": reason}


def regime_history(bars: list[PriceBar], window: int = 60, limit: int = 500) -> list[dict]:
    """Trailing-window regime per bar (only where a full window exists)."""
    out: list[dict] = []
    for end_idx in range(window, len(bars) + 1):
        segment = bars[:end_idx]
        result = classify_regime(segment, window)
        out.append(
            {
                "date": bars[end_idx - 1].trading_date.isoformat(),
                "regime": result["regime"],
                "direction": result.get("direction"),
            }
        )
    return out[-limit:] if limit else out


def regime_transitions(history: list[dict]) -> list[dict]:
    transitions: list[dict] = []
    durations: dict[str, int] = {}
    current = None
    count = 0
    for point in history:
        regime = point["regime"]
        if regime != current:
            if current is not None:
                durations[current] = durations.get(current, 0) + count
                transitions.append(
                    {
                        "from": current,
                        "to": regime,
                        "transition_date": point["date"],
                        "prior_duration_sessions": count,
                    }
                )
            current, count = regime, 1
        else:
            count += 1
    if current is not None:
        durations[current] = durations.get(current, 0) + count
    return transitions
