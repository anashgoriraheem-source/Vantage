"""Sector intelligence over stored instrument.sector groups (equal-weight proxy)."""

from sqlalchemy.orm import Session

from app.intelligence.calculations.correlation import correlation_profile
from app.intelligence.calculations.sectors import sector_daily_index, sector_profile
from app.intelligence.core.analysis_context import AnalysisConfig
from app.intelligence.core.analysis_errors import InsufficientDataError
from app.intelligence.core.analysis_result import AnalysisResult
from app.intelligence.repositories import analysis_repository as repo
from app.intelligence.services._common import resolve_benchmark
from app.intelligence.utils.windows import period_return

LIMITATION = (
    "sector proxy is equal-weight over stored instruments carrying a sector tag; "
    "no cap weights in Phase 2 data"
)


class SectorIntelligenceService:
    def _groups(self, session: Session, config: AnalysisConfig):
        groups = repo.sector_groups(session, as_of=config.as_of)
        if not groups:
            raise InsufficientDataError(
                "No instruments with a sector classification and stored bars.",
                details={"hint": "tag instruments by sector (Phase 2) or ingest sector indices"},
            )
        return groups

    def _profiles(self, session: Session, config: AnalysisConfig) -> list[dict]:
        groups = self._groups(session, config)
        profiles = [
            sector_profile(name, [bars for _, bars in members], config.observation_window)
            for name, members in sorted(groups.items())
        ]
        return profiles

    def overview(self, session: Session, config: AnalysisConfig) -> AnalysisResult:
        profiles = self._profiles(session, config)
        ranked = sorted(
            profiles,
            key=lambda p: (
                p["median_window_return"]
                if p["median_window_return"] is not None
                else float("-inf")
            ),
            reverse=True,
        )
        return AnalysisResult(
            analysis_type="sector_overview",
            result={"sectors": ranked, "sector_count": len(ranked)},
            interpretation=(
                f"Leading sector by median {config.observation_window}-session "
                f"return: {ranked[0]['sector'] if ranked else 'none'}."
            ),
            limitations=[LIMITATION],
            observation_window=f"{config.observation_window}_trading_sessions",
        )

    def performance(self, session: Session, config: AnalysisConfig) -> AnalysisResult:
        return self.overview(session, config)

    def strength(self, session: Session, config: AnalysisConfig) -> AnalysisResult:
        profiles = self._profiles(session, config)
        bench_ref, bench_bars = resolve_benchmark(session, config)
        bench_return = (
            period_return(bench_bars, min(config.observation_window, len(bench_bars) - 1))
            if len(bench_bars) > 1
            else None
        )
        enriched = []
        for p in profiles:
            rel = None
            if p["median_window_return"] is not None and bench_return is not None:
                rel = p["median_window_return"] - bench_return
            enriched.append({**p, "relative_to_benchmark": rel})
        enriched.sort(
            key=lambda p: (
                p["relative_to_benchmark"]
                if p["relative_to_benchmark"] is not None
                else float("-inf")
            ),
            reverse=True,
        )
        return AnalysisResult(
            analysis_type="sector_strength",
            result={
                "benchmark": bench_ref.primary_symbol,
                "benchmark_return": bench_return,
                "sectors": enriched,
            },
            interpretation="Sectors ranked by median return minus benchmark return.",
            limitations=[LIMITATION],
            benchmark_id=bench_ref.id,
        )

    def rotation(self, session: Session, config: AnalysisConfig) -> AnalysisResult:
        groups = self._groups(session, config)
        bench_ref, bench_bars = resolve_benchmark(session, config)
        w = config.observation_window
        rows = []
        for name, members in sorted(groups.items()):
            current_rel = []
            prior_rel = []
            for _, bars in members:
                if len(bars) > 2 * w:
                    cur = float(bars[-1].price) / float(bars[-1 - w].price) - 1.0
                    prior = float(bars[-1 - w].price) / float(bars[-1 - 2 * w].price) - 1.0
                    current_rel.append(cur)
                    prior_rel.append(prior)
            bench_cur = period_return(bench_bars, w) if len(bench_bars) > w else None
            bench_prior = None
            if len(bench_bars) > 2 * w:
                bc = float(bench_bars[-1].price) / float(bench_bars[-1 - w].price) - 1.0
                bp = float(bench_bars[-1 - w].price) / float(bench_bars[-1 - 2 * w].price) - 1.0
                bench_prior = bp
                bench_cur = bc
            if current_rel and prior_rel and bench_cur is not None and bench_prior is not None:
                import statistics

                delta = (statistics.median(current_rel) - bench_cur) - (
                    statistics.median(prior_rel) - bench_prior
                )
                label = "IMPROVING" if delta > 0 else "DETERIORATING" if delta < 0 else "UNCHANGED"
            else:
                delta, label = None, "INSUFFICIENT_HISTORY"
            rows.append({"sector": name, "relative_delta": delta, "rotation_label": label})
        rows.sort(
            key=lambda r: r["relative_delta"] if r["relative_delta"] is not None else float("-inf"),
            reverse=True,
        )
        return AnalysisResult(
            analysis_type="sector_rotation",
            result={"benchmark": bench_ref.primary_symbol, "sectors": rows},
            interpretation=(
                "Rotation compares current vs prior window relative strength; "
                "no fixed cycle assumed."
            ),
            limitations=[LIMITATION, "requires 2x observation window of history per member"],
            benchmark_id=bench_ref.id,
        )

    def correlation(self, session: Session, config: AnalysisConfig) -> AnalysisResult:
        groups = self._groups(session, config)
        indexes = {
            name: sector_daily_index([bars for _, bars in members])
            for name, members in sorted(groups.items())
        }
        names = sorted(indexes)
        matrix: dict[str, dict[str, float | None]] = {}
        for a in names:
            matrix[a] = {}
            for b in names:
                prof = correlation_profile(indexes[a], indexes[b])
                matrix[a][b] = prof["pearson"]
        return AnalysisResult(
            analysis_type="sector_correlation",
            result={
                "sectors": names,
                "pearson_matrix": matrix,
                "aligned_note": "date-aligned daily returns of equal-weight sector proxies",
            },
            interpretation="Off-diagonal values are associations, not causation.",
            limitations=[LIMITATION],
        )
