"""Beta/alpha & benchmark relationships (Part 9). OLS on aligned daily returns.

Model: r_i = alpha_daily + beta * r_bench + e. Annualised alpha reported
separately as (1+alpha_daily)^td - 1 with the model stated. Historical
estimates only — no future sensitivity claim.
"""

import math

import numpy as np

from app.quantitative.calculations.correlation_matrices import pearson_value
from app.quantitative.calculations.returns import simple_returns
from app.quantitative.calculations.risk_metrics import (
    capture_ratios,
    information_ratio,
    tracking_error,
)


def _ols(y: np.ndarray, x: np.ndarray) -> dict:
    n = len(x)
    if n < 3 or float(x.var(ddof=0)) == 0:
        return {"beta": None, "alpha_daily": None, "observations": n}
    var_x = float(np.cov(x, y, ddof=1)[0, 1])
    var_b = float(np.var(x, ddof=1))
    beta = var_x / var_b if var_b else None
    alpha = float(y.mean() - beta * x.mean()) if beta is not None else None
    # OLS standard error for beta (for uncertainty CIs).
    se_beta = None
    if beta is not None and n > 2:
        resid = y - (alpha + beta * x)
        s2 = float(np.sum(resid**2) / (n - 2))
        sxx = float(np.sum((x - x.mean()) ** 2))
        se_beta = float(math.sqrt(s2 / sxx)) if sxx > 0 else None
    return {
        "beta": float(beta) if beta is not None else None,
        "alpha_daily": alpha,
        "beta_standard_error": se_beta,
        "observations": n,
    }


def beta_alpha(
    inst_rets: np.ndarray, bench_rets: np.ndarray, trading_days_per_year: int = 252
) -> dict:
    y = np.asarray(inst_rets, dtype=float)
    x = np.asarray(bench_rets, dtype=float)
    fit = _ols(y, x)
    alpha_d = fit["alpha_daily"]
    active = y - x if len(y) == len(x) else np.empty(0)
    capture = capture_ratios(y, x) if len(y) == len(x) and len(y) else {}
    td = trading_days_per_year
    return {
        **fit,
        "alpha_annualized_geometric": (
            float((1.0 + alpha_d) ** td - 1.0) if alpha_d is not None else None
        ),
        "model": "r_inst = alpha + beta*r_bench + e (OLS daily aligned)",
        "correlation": pearson_value(list(y), list(x)),
        "active_return_annualized": (float(active.mean() * td) if len(active) else None),
        "tracking_error_annualized": (tracking_error(active, td) if len(active) else None),
        "information_ratio": (information_ratio(active, td) if len(active) else None),
        **capture,
    }


def rolling_beta_alpha(inst_rets: np.ndarray, bench_rets: np.ndarray, window: int = 60) -> dict:
    y = np.asarray(inst_rets, dtype=float)
    x = np.asarray(bench_rets, dtype=float)
    betas: list[float] = []
    alphas: list[float] = []
    for end in range(window, len(y) + 1):
        if end > len(x):
            break
        fit = _ols(y[end - window : end], x[end - window : end])
        if fit["beta"] is not None:
            betas.append(fit["beta"])
            alphas.append(fit["alpha_daily"])
    return {
        "window": window,
        "rolling_beta_last": betas[-1] if betas else None,
        "rolling_alpha_daily_last": alphas[-1] if alphas else None,
        "rolling_beta_mean": float(np.mean(betas)) if betas else None,
        "rolling_beta_std": float(np.std(betas, ddof=1)) if len(betas) > 1 else None,
        "points": len(betas),
        "stability_note": "beta_std over rolling windows; high values = unstable estimate",
    }


def benchmark_analysis(
    prices: np.ndarray,
    bench_prices: np.ndarray,
    *,
    inst_dates=None,
    trading_days_per_year: int = 252,
    rolling_window: int = 60,
) -> dict:
    """Prices must already be date-aligned by the caller (service layer)."""
    rets = simple_returns(np.asarray(prices, dtype=float))
    brets = simple_returns(np.asarray(bench_prices, dtype=float))
    n = min(len(rets), len(brets))
    base = beta_alpha(rets[:n], brets[:n], trading_days_per_year)
    rolling = rolling_beta_alpha(rets[:n], brets[:n], rolling_window)
    return {**base, "rolling": rolling, "aligned_observations": n}
