"""Risk-adjusted performance metrics (Part 8). All conventions documented.

- Risk-free conversion: rf_per_period = (1+rf_annual)^(1/td) - 1.
- Sharpe = mean(excess)/std_sample(excess) * sqrt(td). Zero vol -> None.
- Sortino: downside deviation = sqrt(mean(min(0, r-MAR)^2)) over ALL periods
  (population over full sample); annualised x sqrt(td) in the ratio.
- Calmar = CAGR / |max_drawdown|; max_dd == 0 -> None (undefined, not inf).
- Information ratio = mean(active)/std_sample(active) * sqrt(td).
- Treynor = (CAGR - rf_annual)/beta; beta None/0 -> None.
- Capture: compounded instrument return over benchmark-up (down) days divided
  by compounded benchmark return over the same days.
- Gain-to-pain: sum(positive returns) / |sum(negative returns)|.
"""

import math

import numpy as np

from app.quantitative.calculations.returns import annualized_return, simple_returns


def _rf_per_period(rf_annual: float, td: int) -> float:
    if rf_annual <= -1:
        return float(rf_annual)
    return float((1.0 + rf_annual) ** (1.0 / td) - 1.0)


def downside_deviation(returns: np.ndarray, mar: float = 0.0) -> float | None:
    r = np.asarray(returns, dtype=float)
    if len(r) == 0:
        return None
    downside = np.minimum(0.0, r - mar)
    return float(np.sqrt(np.mean(downside**2)))


def sharpe_ratio(
    returns: np.ndarray, *, risk_free_annual: float = 0.0, trading_days_per_year: int = 252
) -> float | None:
    r = np.asarray(returns, dtype=float)
    if len(r) < 2:
        return None
    excess = r - _rf_per_period(risk_free_annual, trading_days_per_year)
    sd = float(excess.std(ddof=1))
    if sd <= 1e-12 or not math.isfinite(sd):
        return None  # zero/near-zero volatility: ratio undefined, not infinite
    return float(excess.mean() / sd * math.sqrt(trading_days_per_year))


def sortino_ratio(
    returns: np.ndarray,
    *,
    mar: float = 0.0,
    risk_free_annual: float = 0.0,
    trading_days_per_year: int = 252,
) -> float | None:
    r = np.asarray(returns, dtype=float)
    if len(r) < 2:
        return None
    dd = downside_deviation(r, mar)
    if not dd:
        return None
    excess_mean = float(r.mean() - _rf_per_period(risk_free_annual, trading_days_per_year))
    return float(excess_mean / dd * math.sqrt(trading_days_per_year))


def calmar_ratio(
    prices: np.ndarray, max_drawdown: float, trading_days_per_year: int = 252
) -> float | None:
    cagr = annualized_return(np.asarray(prices, dtype=float), trading_days_per_year)
    if cagr is None or max_drawdown == 0:
        return None
    return float(cagr / abs(max_drawdown))


def tracking_error(active_returns: np.ndarray, trading_days_per_year: int = 252) -> float | None:
    a = np.asarray(active_returns, dtype=float)
    if len(a) < 2:
        return None
    return float(a.std(ddof=1) * math.sqrt(trading_days_per_year))


def information_ratio(active_returns: np.ndarray, trading_days_per_year: int = 252) -> float | None:
    te = tracking_error(active_returns, trading_days_per_year)
    a = np.asarray(active_returns, dtype=float)
    if not te or len(a) < 2:
        return None
    # IR = mean(active)/std(active) * sqrt(td); te = std(active)*sqrt(td).
    return float(a.mean() * trading_days_per_year / te)


def treynor_ratio(
    prices: np.ndarray,
    beta: float | None,
    *,
    risk_free_annual: float = 0.0,
    trading_days_per_year: int = 252,
) -> float | None:
    if not beta:
        return None
    cagr = annualized_return(np.asarray(prices, dtype=float), trading_days_per_year)
    if cagr is None:
        return None
    return float((cagr - risk_free_annual) / beta)


def capture_ratios(inst_rets: np.ndarray, bench_rets: np.ndarray) -> dict:
    up = bench_rets > 0
    down = bench_rets < 0

    def _compound(values: np.ndarray) -> float:
        return float(np.prod(1.0 + values) - 1.0) if len(values) else 0.0

    def _capture(mask: np.ndarray) -> float | None:
        if mask.sum() == 0:
            return None
        b = _compound(bench_rets[mask])
        if b == 0:
            return None
        return float(_compound(inst_rets[mask]) / b)

    return {
        "upside_capture": _capture(up),
        "downside_capture": _capture(down),
        "up_days": int(up.sum()),
        "down_days": int(down.sum()),
    }


def gain_to_pain(returns: np.ndarray) -> float | None:
    r = np.asarray(returns, dtype=float)
    neg = float(np.sum(r[r < 0]))
    if neg == 0:
        return None
    return float(np.sum(r[r > 0]) / abs(neg))


def risk_metrics(
    prices: np.ndarray,
    *,
    dates=None,
    risk_free_annual: float = 0.0,
    mar: float = 0.0,
    trading_days_per_year: int = 252,
    max_drawdown: float | None = None,
) -> dict:
    p = np.asarray(prices, dtype=float)
    rets = simple_returns(p)
    cagr = annualized_return(p, trading_days_per_year)
    if max_drawdown is None:
        from app.quantitative.calculations.drawdown import drawdown_series

        max_drawdown = float(np.min(drawdown_series(p))) if len(p) else 0.0
    dd_dev = downside_deviation(rets, mar)
    ann_vol = float(rets.std(ddof=1) * math.sqrt(trading_days_per_year)) if len(rets) > 1 else None
    return {
        "annualized_return_cagr": cagr,
        "sharpe_ratio": sharpe_ratio(
            rets, risk_free_annual=risk_free_annual, trading_days_per_year=trading_days_per_year
        ),
        "sortino_ratio": sortino_ratio(
            rets,
            mar=mar,
            risk_free_annual=risk_free_annual,
            trading_days_per_year=trading_days_per_year,
        ),
        "downside_deviation_daily": dd_dev,
        "downside_deviation_annualized": dd_dev * math.sqrt(trading_days_per_year)
        if dd_dev is not None
        else None,
        "calmar_ratio": calmar_ratio(p, max_drawdown, trading_days_per_year),
        "return_to_volatility": (cagr / ann_vol) if (cagr is not None and ann_vol) else None,
        "gain_to_pain_ratio": gain_to_pain(rets),
        "max_drawdown": max_drawdown,
        "conventions": {
            "sharpe": "mean(excess)/std_sample(excess)*sqrt(td); rf converted geometrically",
            "sortino": (
                "mean excess / downside_dev * sqrt(td); "
                "downside dev = sqrt(mean(min(0,r-MAR)^2)) over all periods"
            ),
            "calmar": "CAGR/|max drawdown|; None when max drawdown is 0",
        },
    }
