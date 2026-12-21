"""Bounded score normalisation helpers (documented, tanh-based)."""

import math


def bounded_score(statistic: float, scale: float) -> float:
    """Map a statistic to [-100, 100] via 100*tanh(statistic/scale).

    Monotonic and bounded; scale is a documented normaliser (see scoring.py).
    """
    if scale <= 0:
        raise ValueError("scale must be positive")
    return round(100.0 * math.tanh(statistic / scale), 4)


def percentile_rank(values: list[float], current: float) -> float | None:
    """Fraction of history <= current (0..1); None when history empty."""
    if not values:
        return None
    below = sum(1 for v in values if v <= current)
    return below / len(values)
