"""Market-wide overview/direction/breadth/conditions (Phase 3 Part 4)."""

import uuid

from sqlalchemy.orm import Session

from app.intelligence.calculations import breadth as breadth_calc
from app.intelligence.calculations.regimes import classify_regime
from app.intelligence.calculations.scoring import breadth_score
from app.intelligence.calculations.trend import trend_profile
from app.intelligence.calculations.volatility import volatility_profile
from app.intelligence.core.analysis_context import AnalysisConfig
from app.intelligence.core.analysis_result import AnalysisResult
from app.intelligence.explainability import interpret
from app.intelligence.repositories import analysis_repository as repo
from app.intelligence.services._common import load_series, resolve_benchmark, with_limitations


class MarketIntelligenceService:
    def _market_series(
        self, session: Session, config: AnalysisConfig, instrument_id: uuid.UUID | None
    ):
        if instrument_id is not None:
            return load_series(session, instrument_id, config)
        return resolve_benchmark(session, config)

    def direction(
        self, session: Session, config: AnalysisConfig, instrument_id: uuid.UUID | None = None
    ) -> AnalysisResult:
        ref, bars = self._market_series(session, config, instrument_id)
        profile = trend_profile(
            bars, config.short_window, config.observation_window, config.long_window
        )
        medium = profile["horizons"]["medium"]["direction"]
        result = {
            "instrument": ref.primary_symbol,
            "horizons": profile["horizons"],
            "consistency": profile["consistency"],
            "above_sma": profile["above_sma"],
            "summary_direction": medium,
        }
        return AnalysisResult(
            analysis_type="market_direction",
            result=result,
            interpretation=interpret("trend", profile),
            limitations=with_limitations(bars),
            instrument_id=ref.id,
            observation_window=(
                f"short={config.short_window},medium={config.observation_window},"
                f"long={config.long_window} sessions"
            ),
        )

    def breadth(self, session: Session, config: AnalysisConfig) -> AnalysisResult:
        series = repo.instruments_with_bars(session, as_of=config.as_of)
        profile = breadth_calc.breadth_profile({k: v[1] for k, v in series.items()})
        pct_adv = None
        eligible = profile["instruments_with_data"]
        if eligible:
            pct_adv = profile["advancing"] / eligible
        profile["scores"] = {
            "breadth_score": breadth_score(pct_adv, profile.get("pct_above_sma50"))
        }
        limitations = []
        if eligible < 10:
            limitations.append(
                f"breadth over only {eligible} stored instrument(s); not a broad-market census"
            )
        return AnalysisResult(
            analysis_type="breadth",
            result=profile,
            interpretation=(
                f"{profile['advancing']} advancing vs {profile['declining']} declining "
                f"among {eligible} instrument(s) with stored data."
            ),
            limitations=limitations,
            observation_window="latest stored session per instrument",
        )

    def conditions(
        self, session: Session, config: AnalysisConfig, instrument_id: uuid.UUID | None = None
    ) -> AnalysisResult:
        ref, bars = self._market_series(session, config, instrument_id)
        regime = classify_regime(bars, config.observation_window)
        vol = volatility_profile(
            bars, window=20, trading_days_per_year=config.trading_days_per_year
        )
        series = repo.instruments_with_bars(session, as_of=config.as_of)
        breadth = breadth_calc.breadth_profile({k: v[1] for k, v in series.items()})
        labels: list[str] = []
        if regime["regime"] == "BULLISH_TRENDING":
            labels.append("TRENDING_UP")
        elif regime["regime"] == "BEARISH_TRENDING":
            labels.append("TRENDING_DOWN")
        elif regime["regime"] == "RANGE_BOUND":
            labels.append("RANGE_BOUND")
        if vol["classification"] in ("ELEVATED", "EXTREME"):
            labels.append("HIGH_VOLATILITY")
        elif vol["classification"] == "LOW":
            labels.append("LOW_VOLATILITY")
        if breadth["instruments_with_data"] >= 10:
            share = breadth["advancing"] / max(1, breadth["instruments_with_data"])
            labels.append(
                "STRONG_PARTICIPATION"
                if share >= 0.6
                else "WEAK_PARTICIPATION"
                if share <= 0.4
                else "MIXED_PARTICIPATION"
            )
        else:
            labels.append("PARTICIPATION_UNKNOWN")
        result = {
            "regime": regime,
            "volatility": vol,
            "breadth": breadth,
            "condition_labels": labels,
        }
        return AnalysisResult(
            analysis_type="market_conditions",
            result=result,
            interpretation=interpret("regime", regime),
            limitations=with_limitations(bars)
            + ["condition labels are rule-derived summaries; see regime reason"],
            instrument_id=ref.id,
        )

    def overview(
        self, session: Session, config: AnalysisConfig, instrument_id: uuid.UUID | None = None
    ) -> AnalysisResult:
        ref, bars = self._market_series(session, config, instrument_id)
        direction = self.direction(session, config, instrument_id).result
        breadth = self.breadth(session, config).result
        conditions = self.conditions(session, config, instrument_id).result
        result = {
            "instrument": ref.primary_symbol,
            "direction": direction,
            "breadth": breadth,
            "conditions": conditions,
        }
        return AnalysisResult(
            analysis_type="market_overview",
            result=result,
            interpretation=interpret("regime", conditions["regime"]),
            limitations=with_limitations(bars),
            instrument_id=ref.id,
        )
