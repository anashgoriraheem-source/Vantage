"""Portfolio research mathematics (Part 13). No execution, no recommendations.

Conventions (explicit):
- Daily-rebalanced return: r_p,t = sum(w_i * r_i,t) on common dates.
- Buy-and-hold path: sum(w_i0 * P_i,t / P_i,start) — weights drift.
Both are reported and labelled; they are different portfolios.
Weights must sum to 1 within tolerance; long-only rejects negatives.
Nothing is silently normalised.
"""

import math

import numpy as np

from app.quantitative.calculations.drawdown import drawdown_series
from app.quantitative.calculations.returns import aggregate_returns, annualized_return
from app.quantitative.calculations.risk_metrics import sharpe_ratio, sortino_ratio
from app.quantitative.core.series import PriceSeries, common_dates


class InvalidWeightsError(ValueError):
    pass


def validate_weights(
    weights: dict[str, float], *, long_only: bool = True, tol: float = 1e-6
) -> dict:
    if not weights:
        raise InvalidWeightsError("weights must be non-empty")
    for label, w in weights.items():
        if not math.isfinite(w):
            raise InvalidWeightsError(f"weight for {label} is not finite")
        if long_only and w < 0:
            raise InvalidWeightsError(f"negative weight for {label} in long-only mode")
    total = float(sum(weights.values()))
    if abs(total - 1.0) > tol:
        raise InvalidWeightsError(
            f"weights sum to {total:.10f}, not 1.0 (tolerance {tol}); not normalised"
        )
    return {"sum": total, "long_only": long_only}


def _aligned_prices(series_map: dict[str, PriceSeries], labels: list[str]):
    dates = common_dates([series_map[lab] for lab in labels])
    index = {
        lab: {
            d: float(p) for d, p in zip(series_map[lab].dates, series_map[lab].prices, strict=False)
        }
        for lab in labels
    }
    matrix = np.array([[index[lab][d] for d in dates] for lab in labels], dtype=float)
    return dates, matrix


def portfolio_analysis(
    series_map: dict[str, PriceSeries],
    weights: dict[str, float],
    *,
    benchmark: PriceSeries | None = None,
    risk_free_annual: float = 0.0,
    trading_days_per_year: int = 252,
    long_only: bool = True,
) -> dict:
    validation = validate_weights(weights, long_only=long_only)
    labels = list(weights)
    missing = [lab for lab in labels if lab not in series_map]
    if missing:
        raise InvalidWeightsError(f"missing series for weights: {missing}")
    if len(labels) < 1:
        raise InvalidWeightsError("at least one instrument required")
    dates, prices = _aligned_prices(series_map, labels)
    if len(dates) < 3:
        return {
            "available": False,
            "reason": f"only {len(dates)} common trading dates across portfolio instruments",
            "weight_validation": validation,
        }
    w = np.array([weights[lab] for lab in labels], dtype=float)
    rets = prices[:, 1:] / prices[:, :-1] - 1.0  # assets x periods
    port_rets = w @ rets
    cov = np.cov(rets, ddof=1) if len(labels) > 1 else np.array([[float(np.var(rets[0], ddof=1))]])
    if cov.ndim == 0:
        cov = cov.reshape(1, 1)
    port_var_daily = float(w @ cov @ w)
    port_vol_daily = math.sqrt(max(port_var_daily, 0.0))
    factor = math.sqrt(trading_days_per_year)
    port_prices = 100.0 * np.cumprod(1.0 + port_rets)
    port_prices = np.concatenate([[100.0], port_prices])
    buyhold_path = np.sum(w[:, None] * (prices / prices[:, :1]), axis=0) * 100.0
    total_rets = {lab: aggregate_returns(rets[i]) for i, lab in enumerate(labels)}
    return_contrib = {lab: float(w[i] * total_rets[lab]) for i, lab in enumerate(labels)}
    if port_vol_daily > 0:
        marginal = cov @ w
        vol_contrib = {
            lab: float(w[i] * marginal[i] / port_vol_daily) for i, lab in enumerate(labels)
        }
    else:
        vol_contrib = {lab: 0.0 for lab in labels}
    dd = drawdown_series(port_prices)
    result = {
        "available": True,
        "convention": "daily-rebalanced weighted returns on common dates",
        "common_dates": len(dates),
        "period": {"start": dates[0].isoformat(), "end": dates[-1].isoformat()},
        "weight_validation": validation,
        "cumulative_return_daily_rebalanced": aggregate_returns(port_rets),
        "cumulative_return_buy_and_hold": float(buyhold_path[-1] / 100.0 - 1.0),
        "annualized_return_daily_rebalanced": annualized_return(port_prices, trading_days_per_year),
        "daily_volatility": port_vol_daily,
        "annualized_volatility": port_vol_daily * factor,
        "variance_daily": port_var_daily,
        "max_drawdown_daily_rebalanced": float(np.min(dd)) if len(dd) else None,
        "current_drawdown_daily_rebalanced": float(dd[-1]) if len(dd) else None,
        "sharpe_ratio": sharpe_ratio(
            port_rets,
            risk_free_annual=risk_free_annual,
            trading_days_per_year=trading_days_per_year,
        ),
        "sortino_ratio": sortino_ratio(
            port_rets,
            risk_free_annual=risk_free_annual,
            trading_days_per_year=trading_days_per_year,
        ),
        "return_contributions": return_contrib,
        "volatility_contributions_euler": vol_contrib,
        "concentration": {
            "hhi": float(np.sum(w**2)),
            "effective_n": float(1.0 / np.sum(w**2)) if np.sum(w**2) > 0 else None,
            "max_weight": float(np.max(w)),
        },
        "method_note": (
            "buy-and-hold weights drift with prices; "
            "daily-rebalanced path resets weights each period"
        ),
    }
    if benchmark is not None:
        bench_by_date = {
            d: float(p) for d, p in zip(benchmark.dates, benchmark.prices, strict=False)
        }
        common_bench = [d for d in dates if d in bench_by_date]
        if len(common_bench) >= 3:
            b_prices = np.array([bench_by_date[d] for d in common_bench], dtype=float)
            b_rets = b_prices[1:] / b_prices[:-1] - 1.0
            idx = [dates.index(d) for d in common_bench]
            # Portfolio returns for bench periods: recompute from aligned subset.
            sub_prices = prices[:, idx]
            sub_rets = sub_prices[:, 1:] / sub_prices[:, :-1] - 1.0
            sub_port = w @ sub_rets
            var_b = float(np.var(b_rets, ddof=1)) if len(b_rets) > 1 else 0.0
            beta = float(np.cov(sub_port, b_rets, ddof=1)[0, 1] / var_b) if var_b > 0 else None
            corr = float(np.corrcoef(sub_port, b_rets)[0, 1]) if len(b_rets) > 2 else None
            result["benchmark"] = {
                "symbol": benchmark.symbol,
                "beta": beta,
                "correlation": corr,
                "benchmark_cumulative_return": float(b_prices[-1] / b_prices[0] - 1.0),
                "excess_cumulative_return": float(
                    aggregate_returns(sub_port) - (b_prices[-1] / b_prices[0] - 1.0)
                ),
            }
    return result
