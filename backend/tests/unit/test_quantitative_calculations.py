"""Phase 4 numerical verification vs independently computed expectations."""

import math
import statistics
from datetime import date, timedelta

import numpy as np
import pytest

from app.quantitative.calculations.benchmark import beta_alpha, rolling_beta_alpha
from app.quantitative.calculations.dispersion import descriptive_stats
from app.quantitative.calculations.drawdown import drawdown_analysis, drawdown_series
from app.quantitative.calculations.portfolio import (
    InvalidWeightsError,
    portfolio_analysis,
    validate_weights,
)
from app.quantitative.calculations.ranking import rank_instruments
from app.quantitative.calculations.returns import (
    annualized_return,
    log_returns,
    simple_returns,
)
from app.quantitative.calculations.risk_metrics import (
    calmar_ratio,
    downside_deviation,
    gain_to_pain,
    sharpe_ratio,
    sortino_ratio,
)
from app.quantitative.calculations.uncertainty import (
    bootstrap_mean_ci,
    correlation_confidence_interval,
    mean_confidence_interval,
)
from app.quantitative.core.series import PriceSeries


def days(n):
    start = date(2026, 1, 5)
    return [start + timedelta(days=i) for i in range(n)]


def series(prices, symbol="T"):
    return PriceSeries(
        instrument_id="x",
        symbol=symbol,
        dates=tuple(days(len(prices))),
        prices=np.array(prices, dtype=float),
        volumes=None,
    )


def test_simple_and_log_returns():
    p = np.array([100.0, 110.0, 99.0])
    assert np.allclose(simple_returns(p), [0.10, -0.10])
    assert np.allclose(log_returns(p), [math.log(1.1), math.log(0.9)])


def test_cagr_hand_computed():
    # 100 -> 121 over 504 intervals => (1.21)^(252/504)-1 = 0.10
    prices = np.concatenate([[100.0], np.full(503, 110.0), [121.0]])
    assert len(prices) - 1 == 504
    assert abs(annualized_return(prices, 252) - 0.10) < 1e-12
    # calendar convention documented: 252 intervals => 21% itself
    assert abs(annualized_return(np.array([100.0, 121.0]), 1) - 0.21) < 1e-12


def test_descriptive_moments_hand_computed():
    x = np.array([1.0, 2.0, 3.0, 4.0])
    stats = descriptive_stats(x)
    assert stats["mean"] == 2.5 and stats["median"] == 2.5
    assert stats["variance_population"] == 1.25
    assert abs(stats["variance_sample"] - 5.0 / 3.0) < 1e-12
    # symmetric series: skewness 0; excess kurtosis of [1,2,3,4] = -1.36 (compute independently)
    m2 = float(np.mean((x - 2.5) ** 2))
    m4 = float(np.mean((x - 2.5) ** 4))
    assert abs(stats["skewness_moment"]) < 1e-12
    assert abs(stats["kurtosis_excess_fisher"] - (m4 / m2**2 - 3.0)) < 1e-12
    assert stats["iqr"] == 1.5  # Q75 3.25 - Q25 1.75 via linear interpolation


def test_drawdown_episodes_hand_computed():
    prices = np.array([100.0, 120.0, 60.0, 90.0, 120.0, 130.0])
    dd = drawdown_series(prices)
    assert np.allclose(dd, [0, 0, -0.5, -0.25, 0.0, 0.0])
    result = drawdown_analysis(days(6), prices)
    assert result["max_drawdown"] == -0.5
    ep = result["episodes"]
    assert len(ep) == 1 and ep[0]["recovered"] is True
    assert ep[0]["peak_to_trough_sessions"] == 1
    assert ep[0]["trough_to_recovery_sessions"] == 2
    assert result["recovered_from_max"] is True
    # unrecovered variant
    result2 = drawdown_analysis(days(3), np.array([100.0, 120.0, 60.0]))
    assert result2["episodes"][0]["recovered"] is False
    assert result2["episodes"][0]["recovery_date"] is None


def test_sharpe_sortino_vs_statistics_module():
    rets = np.array([0.02, -0.01, 0.03, 0.0, 0.01, -0.02, 0.02, 0.01] * 4, dtype=float)
    expected_sharpe = statistics.mean(rets) / statistics.stdev(rets) * math.sqrt(252)
    assert abs(sharpe_ratio(rets) - expected_sharpe) < 1e-9
    # zero volatility -> None, not inf/nan
    assert sharpe_ratio(np.full(10, 0.01)) is None
    dd_expected = math.sqrt(float(np.mean(np.minimum(0.0, rets) ** 2)))
    assert abs(downside_deviation(rets) - dd_expected) < 1e-15
    expected_sortino = statistics.mean(rets) / dd_expected * math.sqrt(252)
    assert abs(sortino_ratio(rets) - expected_sortino) < 1e-9


def test_calmar_and_gain_to_pain():
    prices = np.array([100.0, 110.0, 99.0, 121.0])
    assert calmar_ratio(prices, 0.0) is None  # zero drawdown undefined, not inf
    cagr = annualized_return(prices, 252)
    assert abs(calmar_ratio(prices, -0.1) - cagr / 0.1) < 1e-12
    assert gain_to_pain(np.array([0.03, -0.01, 0.02])) == pytest.approx(5.0)
    assert gain_to_pain(np.array([0.01, 0.02])) is None


def test_beta_alpha_exact_regression():
    x = np.array([0.01, -0.02, 0.03, 0.005, -0.01, 0.02] * 6)
    y = 2.0 * x + 0.001
    fit = beta_alpha(y, x)
    assert abs(fit["beta"] - 2.0) < 1e-9
    assert abs(fit["alpha_daily"] - 0.001) < 1e-9
    assert fit["correlation"] > 0.999
    roll = rolling_beta_alpha(y, x, window=20)
    assert abs(roll["rolling_beta_last"] - 2.0) < 1e-9
    # zero-variance benchmark -> None beta
    assert beta_alpha(y, np.zeros_like(x))["beta"] is None


def test_portfolio_math_hand_verified():
    a = series([100, 110, 121, 133.1], "A")  # +10% daily constant
    b = series([100, 90, 81, 72.9], "B")  # -10% daily constant
    result = portfolio_analysis({"A": a, "B": b}, {"A": 0.5, "B": 0.5})
    assert result["available"] is True
    # daily-rebalanced return per day = 0.5*0.1 + 0.5*(-0.1) = 0
    assert abs(result["cumulative_return_daily_rebalanced"]) < 1e-12
    # buy-and-hold: 0.5*1.331 + 0.5*0.729 - 1 = 0.03
    assert abs(result["cumulative_return_buy_and_hold"] - 0.03) < 1e-9
    assert abs(result["concentration"]["hhi"] - 0.5) < 1e-12
    assert abs(result["concentration"]["effective_n"] - 2.0) < 1e-12
    contrib_sum = sum(result["volatility_contributions_euler"].values())
    assert abs(contrib_sum - result["daily_volatility"]) < 1e-9


def test_weight_validation_rules():
    with pytest.raises(InvalidWeightsError):
        validate_weights({"A": 0.5, "B": 0.4})  # sums to 0.9 — not normalised
    with pytest.raises(InvalidWeightsError):
        validate_weights({"A": 1.2, "B": -0.2})  # negative in long-only
    ok = validate_weights({"A": 0.5, "B": 0.5})
    assert ok["sum"] == 1.0
    with pytest.raises(InvalidWeightsError):
        validate_weights({"A": float("inf")})


def test_ranking_missing_metric_not_rewarded():
    ranked = rank_instruments(
        {
            "GOOD": {"annualized_return": 0.20, "sharpe_ratio": 1.0},
            "MID": {"annualized_return": 0.10, "sharpe_ratio": 0.5},
            "MISSING": {"annualized_return": None, "sharpe_ratio": 2.0},
        },
        primary_metric="annualized_return",
    )
    rows = {r["label"]: r for r in ranked["rows"]}
    assert rows["GOOD"]["rank"] == 1
    assert rows["MISSING"]["rank"] is None
    assert rows["MISSING"]["primary_metric_value"] is None
    assert "annualized_return" in rows["GOOD"]["contributing_metrics"]


def test_uncertainty_utilities():
    values = np.array([0.01, -0.005, 0.02, 0.0, 0.015] * 10)
    ci = mean_confidence_interval(values)
    assert ci["ci_low"] < ci["estimate"] < ci["ci_high"]
    boot1 = bootstrap_mean_ci(values, resamples=200)
    boot2 = bootstrap_mean_ci(values, resamples=200)
    assert boot1 == boot2  # deterministic seed
    corr_ci = correlation_confidence_interval(0.5, 50)
    assert corr_ci["ci_low"] < 0.5 < corr_ci["ci_high"]
    assert correlation_confidence_interval(1.0, 50)["ci_low"] is None
