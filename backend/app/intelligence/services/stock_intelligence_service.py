"""Individual instrument intelligence (Phase 3 Part 5)."""

import uuid

from sqlalchemy.orm import Session

from app.intelligence.calculations import momentum as momentum_calc
from app.intelligence.calculations import returns as returns_calc
from app.intelligence.calculations import scoring
from app.intelligence.calculations import trend as trend_calc
from app.intelligence.calculations import volatility as vol_calc
from app.intelligence.calculations import volume as volume_calc
from app.intelligence.calculations.correlation import relative_performance
from app.intelligence.core.analysis_context import AnalysisConfig
from app.intelligence.core.analysis_result import AnalysisResult
from app.intelligence.explainability import interpret
from app.intelligence.services._common import (
    load_series,
    resolve_benchmark,
    with_limitations,
)
from app.intelligence.utils.windows import date_span, last_n


def _finish(
    analysis_type,
    result,
    bars,
    *,
    instrument_id,
    benchmark_id=None,
    window=None,
    extra_limitations=None,
):
    return AnalysisResult(
        analysis_type=analysis_type,
        result=result,
        interpretation=interpret(analysis_type, result),
        limitations=with_limitations(bars, extra_limitations),
        instrument_id=str(instrument_id),
        benchmark_id=str(benchmark_id) if benchmark_id else None,
        observation_window=window,
    )


class StockIntelligenceService:
    def performance(
        self, session: Session, instrument_id: uuid.UUID, config: AnalysisConfig
    ) -> AnalysisResult:
        _, bars = load_series(session, instrument_id, config)
        window_bars = last_n(bars, config.observation_window + 1)
        result = {
            "span": date_span(bars),
            "total_return": returns_calc.total_return(bars),
            "ytd_return": returns_calc.ytd_return(bars),
            "period_returns": returns_calc.period_returns(bars, (1, 5, 21, 63, 126, 252)),
            "window_return": returns_calc.period_returns(window_bars, (config.observation_window,))[
                f"last_{config.observation_window}_sessions"
            ],
            "daily_return_last": returns_calc.daily_returns(bars)[-1] if len(bars) > 1 else None,
            "drawdown": returns_calc.current_drawdown(bars),
        }
        return _finish(
            "performance",
            result,
            bars,
            instrument_id=instrument_id,
            window=f"{config.observation_window}_trading_sessions",
        )

    def trend(
        self, session: Session, instrument_id: uuid.UUID, config: AnalysisConfig
    ) -> AnalysisResult:
        _, bars = load_series(session, instrument_id, config)
        profile = trend_calc.trend_profile(
            bars, config.short_window, config.observation_window, config.long_window
        )
        t_stat = profile["horizons"]["medium"].get("t_stat")
        result = {**profile, "scores": {"trend_score": scoring.trend_score(t_stat)}}
        return _finish(
            "trend",
            result,
            bars,
            instrument_id=instrument_id,
            window=(
                f"short={config.short_window},medium={config.observation_window},"
                f"long={config.long_window} sessions"
            ),
            extra_limitations=[
                "trend horizons with insufficient history are marked unavailable, not estimated"
            ],
        )

    def momentum(
        self, session: Session, instrument_id: uuid.UUID, config: AnalysisConfig
    ) -> AnalysisResult:
        _, bars = load_series(session, instrument_id, config)
        profile = momentum_calc.momentum_profile(bars)
        daily_vol = None
        rolls = vol_calc.rolling_volatility(bars, 20)
        if rolls:
            daily_vol = rolls[-1]
        result = {
            **profile,
            "scores": {
                "momentum_score": scoring.momentum_score(profile["roc"].get("roc_20"), daily_vol)
            },
            "daily_volatility_20": daily_vol,
        }
        return _finish("momentum", result, bars, instrument_id=instrument_id)

    def volatility(
        self,
        session: Session,
        instrument_id: uuid.UUID,
        config: AnalysisConfig,
        benchmark_id: uuid.UUID | None = None,
    ) -> AnalysisResult:
        _, bars = load_series(session, instrument_id, config)
        bench_ref, bench_bars = (None, None)
        if benchmark_id is not None:
            cfg = config.model_copy(update={"benchmark_instrument_id": benchmark_id})
            bench_ref, bench_bars = resolve_benchmark(session, cfg, exclude=instrument_id)
        profile = vol_calc.volatility_profile(
            bars,
            window=20,
            trading_days_per_year=config.trading_days_per_year,
            benchmark_bars=bench_bars,
        )
        return _finish(
            "volatility",
            profile,
            bars,
            instrument_id=instrument_id,
            benchmark_id=bench_ref.id if bench_ref else None,
            window="rolling_20_sessions",
        )

    def volume(
        self, session: Session, instrument_id: uuid.UUID, config: AnalysisConfig
    ) -> AnalysisResult:
        _, bars = load_series(session, instrument_id, config)
        profile = volume_calc.volume_profile(bars, window=20)
        if not profile.get("available"):
            profile["scores"] = {"liquidity_condition": None}
        return _finish("volume", profile, bars, instrument_id=instrument_id)

    def relative_strength(
        self, session: Session, instrument_id: uuid.UUID, config: AnalysisConfig
    ) -> AnalysisResult:
        _, bars = load_series(session, instrument_id, config)
        bench_ref, bench_bars = resolve_benchmark(session, config, exclude=instrument_id)
        result = relative_performance(bars, bench_bars, sessions=config.observation_window)
        bench_rolls = vol_calc.rolling_volatility(bench_bars, 20)
        bench_vol = bench_rolls[-1] if bench_rolls else None
        result["scores"] = {
            "relative_strength_score": scoring.relative_score(
                result.get("relative_return_aligned_dates"), bench_vol, config.observation_window
            )
        }
        result["benchmark_symbol"] = bench_ref.primary_symbol
        return _finish(
            "relative_strength",
            result,
            bars,
            instrument_id=instrument_id,
            benchmark_id=bench_ref.id,
            window=f"{config.observation_window}_trading_sessions",
        )

    def price_structure(
        self, session: Session, instrument_id: uuid.UUID, config: AnalysisConfig
    ) -> AnalysisResult:
        _, bars = load_series(session, instrument_id, config)
        closes = [float(b.price) for b in bars]
        window = closes[-252:] if len(closes) > 252 else closes
        last = closes[-1]
        result = {
            "historical_high": max(closes),
            "historical_low": min(closes),
            "window_high": max(window),
            "window_low": min(window),
            "distance_from_window_high_pct": last / max(window) - 1.0 if window else None,
            "distance_from_window_low_pct": last / min(window) - 1.0 if window else None,
            "is_window_high": last >= max(window),
            "is_window_low": last <= min(window),
            "range_position": (
                (last - min(window)) / (max(window) - min(window))
                if window and max(window) > min(window)
                else None
            ),
            "note": "at window extreme; not a trading signal",
        }
        return _finish("price_structure", result, bars, instrument_id=instrument_id)

    def overview(
        self, session: Session, instrument_id: uuid.UUID, config: AnalysisConfig
    ) -> AnalysisResult:
        parts = {
            "performance": self.performance(session, instrument_id, config).result,
            "trend": self.trend(session, instrument_id, config).result,
            "momentum": self.momentum(session, instrument_id, config).result,
            "volatility": self.volatility(session, instrument_id, config).result,
            "volume": self.volume(session, instrument_id, config).result,
            "price_structure": self.price_structure(session, instrument_id, config).result,
        }
        trend_t = parts["trend"]["horizons"]["medium"].get("t_stat")
        components = {
            "trend_score": scoring.trend_score(trend_t),
            "momentum_score": parts["momentum"]["scores"]["momentum_score"],
        }
        parts["scores"] = {
            **components,
            "composite_score": scoring.composite_score(components),
            "volatility_condition": parts["volatility"]["classification"],
            "note": "components remain separate; composite needs >=2 directional components",
        }
        _, bars = load_series(session, instrument_id, config)
        extra = ["composite absent when fewer than two directional components are computable"]
        try:
            relative = self.relative_strength(session, instrument_id, config)
            parts["relative_strength"] = relative.result
            components["relative_strength_score"] = relative.result["scores"][
                "relative_strength_score"
            ]
            parts["scores"]["relative_strength_score"] = components["relative_strength_score"]
            parts["scores"]["composite_score"] = scoring.composite_score(components)
            extra = []
        except Exception:
            parts["relative_strength"] = {
                "available": False,
                "reason": "no benchmark series available",
            }
        result = AnalysisResult(
            analysis_type="instrument_overview",
            result=parts,
            interpretation=interpret("trend", parts["trend"]),
            limitations=with_limitations(bars, extra),
            instrument_id=str(instrument_id),
            observation_window=f"{config.observation_window}_trading_sessions",
        )
        return result
