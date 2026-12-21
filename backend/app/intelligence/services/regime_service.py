"""Regime service: current / history / transitions for a chosen series."""

import uuid
from collections import Counter

from sqlalchemy.orm import Session

from app.intelligence.calculations.regimes import (
    classify_regime,
    regime_history,
    regime_transitions,
)
from app.intelligence.core.analysis_context import AnalysisConfig
from app.intelligence.core.analysis_result import AnalysisResult
from app.intelligence.explainability import interpret
from app.intelligence.services._common import load_series, resolve_benchmark, with_limitations


class RegimeService:
    def _series(self, session: Session, config: AnalysisConfig, instrument_id: uuid.UUID | None):
        if instrument_id is not None:
            return load_series(session, instrument_id, config)
        return resolve_benchmark(session, config)

    def current(
        self, session: Session, config: AnalysisConfig, instrument_id: uuid.UUID | None = None
    ) -> AnalysisResult:
        ref, bars = self._series(session, config, instrument_id)
        result = classify_regime(bars, config.observation_window)
        result["instrument"] = ref.primary_symbol
        return AnalysisResult(
            analysis_type="regime",
            result=result,
            interpretation=interpret("regime", result),
            limitations=with_limitations(bars)
            + [
                "deterministic rule-based classification; not a probability",
                "thresholds are documented heuristics, not predictively validated",
            ],
            instrument_id=ref.id,
            observation_window=f"{config.observation_window}_trading_sessions",
        )

    def history(
        self, session: Session, config: AnalysisConfig, instrument_id: uuid.UUID | None, limit: int
    ) -> AnalysisResult:
        ref, bars = self._series(session, config, instrument_id)
        hist = regime_history(bars, config.observation_window, limit=limit)
        counts = Counter(h["regime"] for h in hist)
        result = {
            "instrument": ref.primary_symbol,
            "history": hist,
            "distribution": dict(counts),
            "points": len(hist),
        }
        return AnalysisResult(
            analysis_type="regime_history",
            result=result,
            interpretation=(f"{len(hist)} trailing-window regime observations from stored bars."),
            limitations=with_limitations(bars) + ["history begins only after a full window exists"],
            instrument_id=ref.id,
        )

    def transitions(
        self, session: Session, config: AnalysisConfig, instrument_id: uuid.UUID | None
    ) -> AnalysisResult:
        current = self.current(session, config, instrument_id)
        ref_id = uuid.UUID(current.instrument_id) if current.instrument_id else None
        _, bars = self._series(session, config, ref_id)
        hist = regime_history(bars, config.observation_window)
        trans = regime_transitions(hist)
        return AnalysisResult(
            analysis_type="regime_transitions",
            result={"transitions": trans, "count": len(trans)},
            interpretation=(f"{len(trans)} regime transition(s) in trailing-window history."),
            limitations=with_limitations(bars),
            instrument_id=current.instrument_id,
        )
