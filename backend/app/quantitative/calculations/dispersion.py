"""Descriptive statistics & distribution shape (Parts 6/10).

Conventions (documented, tested):
- variance/std: BOTH population (ddof=0) and sample (ddof=1) returned.
- skewness: moment coefficient g1 = m3 / m2^1.5 (population moments).
- kurtosis: EXCESS kurtosis g2 = m4 / m2^2 - 3 (population moments, Fisher).
- percentiles: linear interpolation (numpy default).
"""

import numpy as np


def _moments(x: np.ndarray) -> tuple[float, float]:
    mean = float(x.mean())
    m2 = float(np.mean((x - mean) ** 2))
    return mean, m2


def descriptive_stats(values: np.ndarray) -> dict:
    x = np.asarray(values, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n == 0:
        return {"count": 0}
    mean, m2 = _moments(x)
    m3 = float(np.mean((x - mean) ** 3))
    m4 = float(np.mean((x - mean) ** 4))
    skew = m3 / m2**1.5 if m2 > 0 else 0.0
    excess_kurt = m4 / m2**2 - 3.0 if m2 > 0 else 0.0
    median = float(np.median(x))
    mad = float(np.median(np.abs(x - median)))
    q25, q75 = (float(v) for v in np.percentile(x, [25, 75]))
    return {
        "count": n,
        "mean": mean,
        "median": median,
        "min": float(x.min()),
        "max": float(x.max()),
        "range": float(x.max() - x.min()),
        "variance_population": m2,
        "variance_sample": float(x.var(ddof=1)) if n > 1 else None,
        "std_population": float(x.std(ddof=0)),
        "std_sample": float(x.std(ddof=1)) if n > 1 else None,
        "skewness_moment": float(skew),
        "kurtosis_excess_fisher": float(excess_kurt),
        "percentile_5": float(np.percentile(x, 5)),
        "percentile_25": q25,
        "percentile_75": q75,
        "percentile_95": float(np.percentile(x, 95)),
        "iqr": q75 - q25,
        "mad": mad,
        "positive_frequency": float(np.mean(x > 0)) if n else None,
        "negative_frequency": float(np.mean(x < 0)) if n else None,
        "zero_frequency": float(np.mean(x == 0)) if n else None,
    }


def extreme_frequency(values: np.ndarray, k_sigma: float = 3.0) -> float | None:
    """Share of observations beyond k*sample-std from the mean."""
    x = np.asarray(values, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return None
    sd = float(x.std(ddof=1))
    if sd == 0:
        return 0.0
    return float(np.mean(np.abs(x - x.mean()) > k_sigma * sd))


def distribution_warnings(stats: dict, minimum_meaningful: int = 30) -> list[str]:
    warnings: list[str] = []
    n = stats.get("count", 0)
    if n < minimum_meaningful:
        warnings.append(
            f"sample size {n} < {minimum_meaningful}: distribution shape estimates are noisy"
        )
    if stats.get("std_sample") in (0, 0.0):
        warnings.append("zero dispersion: skewness/kurtosis-style ratios are degenerate")
    return warnings


def shape_interpretation(stats: dict) -> str:
    skew = stats.get("skewness_moment")
    if skew is None:
        return "Distribution shape unavailable."
    if skew > 0.5:
        shape = "positively skewed (long right tail)"
    elif skew < -0.5:
        shape = "negatively skewed (long left tail)"
    else:
        shape = "approximately symmetric by skewness"
    kurt = stats.get("kurtosis_excess_fisher")
    if kurt is not None:
        shape += (
            ", heavy-tailed vs normal (excess kurtosis > 0)"
            if kurt > 0.5
            else ", light-tailed vs normal (excess kurtosis < -0.5)"
            if kurt < -0.5
            else ", kurtosis near normal"
        )
    return f"Return distribution is {shape}."
