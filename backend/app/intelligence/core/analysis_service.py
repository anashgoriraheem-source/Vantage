"""Orchestration: dispatch, persistence and fingerprint-based cache (Part 15)."""

import hashlib
import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.intelligence.calculations import anomalies as anomaly_calc
from app.intelligence.calculations.correlation import correlation_profile
from app.intelligence.core.analysis_context import (
    AnalysisConfig,
    dataset_fingerprint,
)
from app.intelligence.core.analysis_errors import InsufficientDataError
from app.intelligence.core.analysis_result import AnalysisResult
from app.intelligence.explainability import interpret
from app.intelligence.repositories import analysis_repository as repo
from app.intelligence.services._common import load_series, resolve_benchmark, with_limitations
from app.intelligence.services.market_intelligence_service import MarketIntelligenceService
from app.intelligence.services.regime_service import RegimeService
from app.intelligence.services.sector_intelligence_service import SectorIntelligenceService
from app.intelligence.services.stock_intelligence_service import StockIntelligenceService
from app.models.intelligence import AnalysisRun


class AnalysisService:
    def __init__(self) -> None:
        self.stock = StockIntelligenceService()
        self.market = MarketIntelligenceService()
        self.sector = SectorIntelligenceService()
        self.regime = RegimeService()

    def dispatch(
        self,
        session: Session,
        analysis_type: str,
        instrument_id: uuid.UUID | None,
        config: AnalysisConfig,
    ) -> AnalysisResult:
        stock_map = {
            "performance": self.stock.performance,
            "trend": self.stock.trend,
            "momentum": self.stock.momentum,
            "volume": self.stock.volume,
            "relative_strength": self.stock.relative_strength,
            "price_structure": self.stock.price_structure,
            "instrument_overview": self.stock.overview,
        }
        if analysis_type in stock_map:
            if instrument_id is None:
                raise InsufficientDataError("instrument_id is required for this analysis.")
            return stock_map[analysis_type](session, instrument_id, config)
        if analysis_type == "volatility":
            if instrument_id is None:
                raise InsufficientDataError("instrument_id is required for this analysis.")
            return self.stock.volatility(
                session, instrument_id, config, config.benchmark_instrument_id
            )
        if analysis_type == "market_overview":
            return self.market.overview(session, config, instrument_id)
        if analysis_type == "market_direction":
            return self.market.direction(session, config, instrument_id)
        if analysis_type == "breadth":
            return self.market.breadth(session, config)
        if analysis_type == "market_conditions":
            return self.market.conditions(session, config, instrument_id)
        if analysis_type in ("sector_overview", "sector_performance"):
            return self.sector.overview(session, config)
        if analysis_type == "sector_rotation":
            return self.sector.rotation(session, config)
        if analysis_type == "sector_strength":
            return self.sector.strength(session, config)
        if analysis_type == "sector_correlation":
            return self.sector.correlation(session, config)
        if analysis_type == "regime":
            return self.regime.current(session, config, instrument_id)
        if analysis_type == "regime_history":
            return self.regime.history(session, config, instrument_id, limit=500)
        if analysis_type == "regime_transitions":
            return self.regime.transitions(session, config, instrument_id)
        if analysis_type == "correlation":
            if instrument_id is None:
                raise InsufficientDataError("instrument_id is required for correlation.")
            _, bars = load_series(session, instrument_id, config)
            bench_ref, bench_bars = resolve_benchmark(session, config, exclude=instrument_id)
            result = correlation_profile(bars, bench_bars)
            return AnalysisResult(
                analysis_type="correlation",
                result=result,
                interpretation=interpret("correlation", result),
                limitations=with_limitations(bars),
                instrument_id=str(instrument_id),
                benchmark_id=bench_ref.id,
            )
        if analysis_type.startswith("anomalies"):
            if instrument_id is None:
                raise InsufficientDataError(
                    "instrument_id query/body field is required for anomalies."
                )
            _, bars = load_series(session, instrument_id, config)
            found: list[dict] = []
            if analysis_type in ("anomalies", "anomalies_price"):
                found += anomaly_calc.price_anomalies(bars, config.anomaly_threshold)
                found += anomaly_calc.gap_anomalies(bars, config.anomaly_threshold)
            if analysis_type in ("anomalies", "anomalies_volume"):
                found += anomaly_calc.volume_anomalies(bars, config.anomaly_threshold)
            if analysis_type in ("anomalies", "anomalies_volatility"):
                found += anomaly_calc.volatility_anomalies(bars, config.anomaly_threshold)
            if analysis_type == "anomalies" and config.benchmark_instrument_id is not None:
                _, bench_bars = resolve_benchmark(session, config, exclude=instrument_id)
                found += anomaly_calc.relative_anomalies(bars, bench_bars, config.anomaly_threshold)
            found.sort(key=lambda f: f["date"])
            result = {
                "anomalies": found,
                "count": len(found),
                "threshold": config.anomaly_threshold,
            }
            return AnalysisResult(
                analysis_type="anomalies",
                result=result,
                interpretation=interpret("anomalies", result),
                limitations=with_limitations(bars)
                + ["anomalies are flags for investigation, not signals or causal claims"],
                instrument_id=str(instrument_id),
            )
        if analysis_type == "scoring":
            if instrument_id is None:
                raise InsufficientDataError("instrument_id is required for scoring.")
            overview = self.stock.overview(session, instrument_id, config)
            return AnalysisResult(
                analysis_type="scoring",
                result={"scores": overview.result.get("scores", {})},
                interpretation=(
                    "Component scores are documented normalisations of "
                    "trend/momentum/relative/breadth inputs; volatility stays separate."
                ),
                limitations=overview.limitations,
                instrument_id=str(instrument_id),
            )
        raise NotFoundError(f"Unknown analysis_type: {analysis_type}")

    def _fingerprint(
        self, session: Session, instrument_id: uuid.UUID | None, config: AnalysisConfig
    ) -> str:
        if instrument_id is not None:
            bars = repo.load_bars(
                session, instrument_id, provider_id=config.provider_id, as_of=config.as_of
            )
            return dataset_fingerprint(bars)
        series = repo.instruments_with_bars(session, as_of=config.as_of)
        raw = "|".join(
            f"{iid}:{len(bars)}:{bars[-1].trading_date if bars else '-'}"
            for iid, (_, bars) in sorted(series.items())
        )
        return hashlib.sha256(raw.encode()).hexdigest()[:16] if raw else "empty"

    def analyze(
        self,
        session: Session,
        analysis_type: str,
        instrument_id: uuid.UUID | None,
        config: AnalysisConfig,
    ) -> tuple[AnalysisResult, str, bool]:
        """Compute (or reuse cached run for same config+fingerprint); persist new runs."""
        result = self.dispatch(session, analysis_type, instrument_id, config)
        fingerprint = self._fingerprint(session, instrument_id, config)
        config_hash = config.config_hash()
        cached = repo.find_cached_run(session, config_hash, fingerprint)
        # Cache reuse only when the cached run is for the same analysis type too.
        if cached is not None and cached.analysis_type == analysis_type:
            cached_result = AnalysisResult(
                analysis_type=cached.analysis_type,
                result=cached.result_json,
                interpretation=cached.interpretation,
                limitations=list(cached.limitations_json or []),
                data_quality=cached.data_quality,
                instrument_id=str(cached.instrument_id) if cached.instrument_id else None,
                benchmark_id=str(cached.benchmark_id) if cached.benchmark_id else None,
                methodology_version=cached.methodology_version,
                calculated_at=cached.created_at.isoformat()
                if cached.created_at
                else result.calculated_at,
                config_hash=config_hash,
            )
            return cached_result, str(cached.id), True
        result.config_hash = config_hash
        run = AnalysisRun(
            analysis_type=analysis_type,
            instrument_id=instrument_id,
            benchmark_id=uuid.UUID(result.benchmark_id)
            if result.benchmark_id
            else config.benchmark_instrument_id,
            config_json=config.model_dump(mode="json"),
            config_hash=config_hash,
            data_fingerprint=fingerprint,
            methodology_version=result.methodology_version,
            result_json=result.result,
            interpretation=result.interpretation,
            limitations_json=result.limitations,
            data_quality=result.data_quality,
        )
        saved = repo.save_run(session, run)
        return result, str(saved.id), False
