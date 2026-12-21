"""Methodology registry: the public catalogue of implemented analyses."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MethodologyEntry:
    analysis_type: str
    title: str
    formula: str
    inputs: str
    limitations: str


METHODOLOGIES: tuple[MethodologyEntry, ...] = (
    MethodologyEntry(
        "performance",
        "Period returns",
        "P_t/P_{t-k}-1 over k trading sessions (analysis price = adj_close else close)",
        "STANDARDIZED closes",
        "Unadjusted unless provider supplied adj_close; "
        "sessions are trading observations, not calendar periods",
    ),
    MethodologyEntry(
        "trend",
        "OLS slope trend",
        "Linear regression of close on time; direction from slope t-stat (|t|>=2 strong, >=1 weak)",
        "Closes over window",
        "Descriptive heuristic; thresholds not predictively validated",
    ),
    MethodologyEntry(
        "momentum",
        "Rate of change",
        "ROC_k = P_t/P_{t-k}-1; positive-day share; acceleration = ROC20 minus prior-20 ROC",
        "Closes",
        "Backward-looking; no signal claim",
    ),
    MethodologyEntry(
        "volatility",
        "Rolling volatility",
        "Sample std of daily simple returns; annualised x sqrt(252); own-history percentile rank",
        "Daily returns",
        "252-day annualisation is a convention; percentile uses own history only",
    ),
    MethodologyEntry(
        "volume",
        "Relative volume",
        "last / mean trailing volume; log-volume robust MAD z; up-volume share",
        "Volumes",
        "Volume is activity, not order-book liquidity",
    ),
    MethodologyEntry(
        "relative_strength",
        "Relative performance",
        "Aligned-date cumulative instrument return minus benchmark return",
        "Instrument + benchmark closes",
        "Requires overlapping dates; unaligned fallback reported separately",
    ),
    MethodologyEntry(
        "breadth",
        "Market breadth",
        "Adv/Dec counts, AD ratio, % above SMA50, new highs/lows over stored universe",
        "All stored instruments",
        "Stored universe only — not the full listed market",
    ),
    MethodologyEntry(
        "regime",
        "Deterministic regime",
        "Rules on slope t-stat, vol percentile rank and drawdown (see regimes.py)",
        "Benchmark/instrument series",
        "Deterministic rules, not probabilities; thresholds are documented heuristics",
    ),
    MethodologyEntry(
        "anomalies",
        "Robust-z anomalies",
        "0.6745*(x-median)/MAD on returns/gaps/log-volume/rolling vol",
        "Series + threshold config",
        "Flags require investigation; no cause inferred",
    ),
    MethodologyEntry(
        "correlation",
        "Pearson/Spearman",
        "Pearson on aligned daily returns; Spearman via average ranks; rolling Pearson",
        "Aligned return pairs",
        "Association only; mismatched dates excluded, never filled",
    ),
    MethodologyEntry(
        "sector",
        "Sector proxy",
        "Equal-weight rebased member closes per sector tag; median member returns",
        "Instruments with sector",
        "Equal-weight proxy (no cap weights in Phase 2 data)",
    ),
    MethodologyEntry(
        "scoring",
        "Component scores",
        "100*tanh(statistic/scale) per component; "
        "composite = mean of available directional components",
        "Trend/momentum/relative/breadth inputs",
        "Scores are descriptive normalisations, not predictions",
    ),
)


def list_methodologies() -> list[dict]:
    return [entry.__dict__ for entry in METHODOLOGIES]
