"""Numerical validation against hand-computed examples (SYNTHETIC series)."""

import math
import statistics
from datetime import date, timedelta
from decimal import Decimal

from app.intelligence.calculations import anomalies as anomaly_calc
from app.intelligence.calculations import scoring
from app.intelligence.calculations.breadth import breadth_profile
from app.intelligence.calculations.correlation import (
    align_returns,
    correlation_profile,
    pearson,
    spearman,
)
from app.intelligence.calculations.momentum import momentum_profile
from app.intelligence.calculations.regimes import classify_regime
from app.intelligence.calculations.returns import daily_returns, period_returns
from app.intelligence.calculations.trend import slope_stats
from app.intelligence.calculations.volatility import volatility_profile
from app.intelligence.core.types import PriceBar
from app.intelligence.explainability import interpret


def bars(closes: list[float], volumes: list[int] | None = None) -> list[PriceBar]:
    out = []
    start = date(2026, 1, 5)
    for i, close in enumerate(closes):
        out.append(
            PriceBar(
                trading_date=start + timedelta(days=i),
                open=Decimal(str(close)),
                high=Decimal(str(close * 1.01)),
                low=Decimal(str(close * 0.99)),
                close=Decimal(str(close)),
                volume=(volumes[i] if volumes else 1000),
            )
        )
    return out


def test_returns_hand_computed():
    series = bars([100, 110, 99])
    rets = daily_returns(series)
    assert abs(rets[0] - 0.10) < 1e-12
    assert abs(rets[1] - (-0.10)) < 1e-12
    assert abs(period_returns(series, (2,))["last_2_sessions"] - (-0.01)) < 1e-12
    assert period_returns(series, (5,))["last_5_sessions"] is None


def test_slope_flat_and_linear_up():
    flat = slope_stats(bars([100] * 30))
    assert flat["direction"] == "FLAT"
    up = slope_stats(bars([100 + i for i in range(30)]))
    assert up["direction"] == "UP"
    assert abs(up["slope"] - 1.0) < 1e-9


def test_volatility_matches_statistics_module():
    closes = [
        100,
        102,
        101,
        105,
        103,
        108,
        107,
        110,
        109,
        112,
        111,
        115,
        114,
        118,
        117,
        120,
        119,
        122,
        121,
        125,
        124,
        128,
        127,
        130,
        129,
    ]
    series = bars(closes)
    profile = volatility_profile(series, window=20)
    rets = daily_returns(series)
    expected_daily = statistics.stdev(rets[-20:])
    assert abs(profile["daily_volatility"] - expected_daily) < 1e-12
    assert abs(profile["annualized_volatility"] - expected_daily * math.sqrt(252)) < 1e-9


def test_correlation_perfect_and_aligned():
    # varying identical returns (+10%, +7.27%~) -> pearson exactly 1
    a = bars([100, 110, 118, 132])
    b = bars([200, 220, 236, 264])
    xs, ys, dates = align_returns(a, b)
    assert len(dates) == 3
    assert abs(pearson(xs, ys) - 1.0) < 1e-9
    assert abs(spearman(xs, ys) - 1.0) < 1e-9
    # mirrored returns -> pearson -1
    neg_closes = [200.0]
    for r in daily_returns(a):
        neg_closes.append(neg_closes[-1] * (1 - r))
    prof = correlation_profile(a, bars(neg_closes))
    assert abs(prof["pearson"] - (-1.0)) < 1e-9
    # mismatched calendars: drop last bar of b
    _, _, dates2 = align_returns(a, b[:-1])
    assert len(dates2) == 2


def test_momentum_and_breadth():
    mom = momentum_profile(bars([100 + i for i in range(30)]))
    assert mom["roc"]["roc_20"] is not None and mom["roc"]["roc_20"] > 0
    profile = breadth_profile(
        {
            "A": bars([100, 101, 102]),
            "B": bars([100, 99, 98]),
            "C": bars([100, 100, 100]),
        }
    )
    assert profile["advancing"] == 1 and profile["declining"] == 1 and profile["unchanged"] == 1
    assert profile["advance_decline_ratio"] == 1.0


def test_regime_unknown_and_bullish():
    short = classify_regime(bars([100 + i for i in range(10)]), 60)
    assert short["regime"] == "UNKNOWN"
    up = classify_regime(bars([100 + i * 0.5 for i in range(80)]), 60)
    assert up["regime"] == "BULLISH_TRENDING"


def test_anomaly_robust_z_flags_spike_only():
    closes = [100 * (1.002**i) * (1 + 0.01 * math.sin(i)) for i in range(40)]
    closes.append(closes[-1] * 2.0)  # synthetic spike on final bar
    flagged = anomaly_calc.price_anomalies(bars(closes), threshold=3.5)
    assert len(flagged) == 1
    assert flagged[0]["kind"] == "PRICE_MOVE"


def test_scoring_bounds_and_composite_rules():
    assert abs(scoring.trend_score(2.0) - 100 * math.tanh(1.0)) < 1e-3
    assert scoring.trend_score(None) is None
    assert scoring.composite_score({"trend_score": 50.0}) is None  # <2 components
    assert scoring.composite_score({"trend_score": 50.0, "momentum_score": -50.0}) == 0.0


def test_explainability_matches_numbers():
    text = interpret("relative_strength", {"relative_return_aligned_dates": 0.04})
    assert "outperformed" in text
    text_neg = interpret("correlation", {"pearson": -0.5})
    assert "not causation" in text_neg
