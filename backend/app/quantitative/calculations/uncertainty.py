"""Statistical uncertainty utilities (Part 15). Assumptions stated per result.

Normal-approximation intervals are used where exact small-sample methods are
unavailable; bootstrap uses a fixed seed for reproducibility. Significance
is historical-sample description, not a persistence guarantee.
"""

import math

import numpy as np

Z_95 = 1.959963984540054


def mean_confidence_interval(values: np.ndarray, level: float = 0.95) -> dict:
    x = np.asarray(values, dtype=float)
    n = len(x)
    if n < 2:
        return {"estimate": None, "ci_low": None, "ci_high": None, "n": n}
    z = Z_95 if level == 0.95 else float(np.sqrt(2) * _erfcinv(1 - level))
    mean = float(x.mean())
    se = float(x.std(ddof=1) / math.sqrt(n))
    return {
        "estimate": mean,
        "ci_low": mean - z * se,
        "ci_high": mean + z * se,
        "standard_error": se,
        "n": n,
        "method": "normal approximation (mean ± z*SE)",
        "assumption": "iid returns for SE (autocorrelation ignored; see limitations)",
    }


def _erfcinv(p: float) -> float:  # pragma: no cover - only for level != 0.95
    # Rational approximation sufficient for the few levels we expose.
    from statistics import NormalDist

    return float(NormalDist().inv_cdf(1 - (1 - p) / 2)) / math.sqrt(2)


def mean_t_test(values: np.ndarray) -> dict:
    """H0: mean=0 vs H1: mean!=0. Normal-approx two-sided p-value."""
    x = np.asarray(values, dtype=float)
    n = len(x)
    if n < 2 or float(x.std(ddof=1)) == 0:
        return {"t_statistic": None, "p_value_approx": None, "n": n}
    t = float(x.mean() / (x.std(ddof=1) / math.sqrt(n)))
    # Two-sided normal approximation via erfc.
    p_value = float(math.erfc(abs(t) / math.sqrt(2)))
    return {
        "t_statistic": t,
        "p_value_approx_normal": p_value,
        "n": n,
        "hypotheses": "H0: population mean return = 0; H1: != 0",
        "assumption": "normal approximation; iid returns",
        "interpretation": (
            "historical sample only; significance does not imply "
            "persistence or economic significance"
        ),
    }


def correlation_confidence_interval(r: float | None, n: int, level: float = 0.95) -> dict:
    if r is None or n < 4 or not (-1 < r < 1):
        return {"ci_low": None, "ci_high": None, "n": n, "method": "Fisher z (needs |r|<1, n>=4)"}
    z = math.atanh(r)
    se = 1.0 / math.sqrt(n - 3)
    lo, hi = z - Z_95 * se, z + Z_95 * se
    return {
        "ci_low": float(math.tanh(lo)),
        "ci_high": float(math.tanh(hi)),
        "n": n,
        "method": "Fisher z-transformation, 95%",
    }


def bootstrap_mean_ci(
    values: np.ndarray, *, seed: int = 42, resamples: int = 1000, level: float = 0.95
) -> dict:
    x = np.asarray(values, dtype=float)
    n = len(x)
    if n < 2:
        return {"estimate": None, "ci_low": None, "ci_high": None, "n": n}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(resamples, n))
    means = x[idx].mean(axis=1)
    lo_q = (1 - level) / 2 * 100
    return {
        "estimate": float(x.mean()),
        "ci_low": float(np.percentile(means, lo_q)),
        "ci_high": float(np.percentile(means, 100 - lo_q)),
        "n": n,
        "resamples": resamples,
        "seed": seed,
        "method": "nonparametric bootstrap of the mean (deterministic seed)",
        "assumption": "resampling iid observations; serial dependence ignored",
    }


def beta_confidence_interval(beta: float | None, se: float | None, n: int) -> dict:
    if beta is None or se is None:
        return {"ci_low": None, "ci_high": None, "n": n}
    return {
        "ci_low": float(beta - Z_95 * se),
        "ci_high": float(beta + Z_95 * se),
        "n": n,
        "method": "beta ± 1.96*SE (OLS, normal approx)",
    }
