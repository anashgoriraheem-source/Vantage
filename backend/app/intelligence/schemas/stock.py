"""Stock intelligence schemas (envelope alias)."""

from app.intelligence.schemas.analysis import AnalysisEnvelope

InstrumentOverviewResponse = AnalysisEnvelope
PerformanceResponse = AnalysisEnvelope
TrendResponse = AnalysisEnvelope
MomentumResponse = AnalysisEnvelope
VolatilityResponse = AnalysisEnvelope
RelativeStrengthResponse = AnalysisEnvelope
VolumeResponse = AnalysisEnvelope
