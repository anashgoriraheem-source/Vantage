"""Quantitative application service: validated Phase-2 series -> calculations."""

import hashlib
import uuid

import numpy as np
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.intelligence.core.analysis_errors import BenchmarkMissingError
from app.intelligence.repositories import analysis_repository as intel_repo
from app.models.quantitative import QuantRun
from app.quantitative.calculations import benchmark as bench_calc
from app.quantitative.calculations import dispersion as disp_calc
from app.quantitative.calculations import portfolio as port_calc
from app.quantitative.calculations import returns as ret_calc
from app.quantitative.calculations import risk_metrics as risk_calc
from app.quantitative.calculations import timeseries as ts_calc
from app.quantitative.calculations import uncertainty as unc_calc
from app.quantitative.calculations.correlation_matrices import (
    common_matrix,
    pairwise_matrix,
)
from app.quantitative.calculations.drawdown import drawdown_analysis
from app.quantitative.calculations.ranking import rank_instruments
from app.quantitative.calculations.volatility import volatility_stats
from app.quantitative.core.config import QuantConfig
from app.quantitative.core.result import QuantResult
from app.quantitative.core.series import PriceSeries, aligned_returns, build_series


class QuantitativeService:
    def __init__(self, session: Session) -> None:
        self.session = session

    # -- loading ------------------------------------------------------------
    def load(self, instrument_id: uuid.UUID, config: QuantConfig) -> PriceSeries:
        ref = intel_repo.get_instrument(self.session, instrument_id)
        if ref is None:
            raise NotFoundError("Instrument not found.")
        bars = intel_repo.load_bars(
            self.session, instrument_id, provider_id=config.provider_id, as_of=config.as_of
        )
        if config.observation_window:
            bars = bars[-config.observation_window :]
        return build_series(ref.id, ref.primary_symbol, bars, minimum=config.min_observations)

    def benchmark(self, config: QuantConfig, *, exclude: uuid.UUID | None = None) -> PriceSeries:
        bench_id = config.benchmark_instrument_id
        if bench_id is not None:
            return self.load(bench_id, config)
        ref = intel_repo.resolve_default_benchmark(self.session, config.as_of)
        if ref is None or (exclude is not None and ref.id == str(exclude)):
            raise BenchmarkMissingError(
                "No benchmark series available; supply benchmark_instrument_id."
            )
        return self.load(uuid.UUID(ref.id), config)

    def _result(
        self,
        metric,
        result,
        series: PriceSeries,
        config: QuantConfig,
        *,
        benchmark_id=None,
        interpretation="",
        extra_warnings=None,
        annualization=None,
        sample_count=None,
    ) -> QuantResult:
        warnings = list(config.risk_free_warnings) + list(extra_warnings or [])
        return QuantResult(
            metric=metric,
            result=result,
            instrument_id=series.instrument_id,
            benchmark_id=str(benchmark_id) if benchmark_id else None,
            period_start=series.dates[0].isoformat() if series.dates else None,
            period_end=series.dates[-1].isoformat() if series.dates else None,
            sample_count=sample_count if sample_count is not None else series.n,
            methodology=config.methodology_version,
            annualization=annualization
            or f"trading_days_per_year={config.trading_days_per_year} (session-based)",
            interpretation=interpretation,
            warnings=warnings,
            limitations=list(series.limitations),
            config_hash=config.config_hash(),
        )

    def _fingerprint(self, series_list: list[PriceSeries]) -> str:
        raw = "|".join(
            f"{s.instrument_id}:{s.n}:{s.dates[0] if s.dates else '-'}:"
            f"{s.dates[-1] if s.dates else '-'}:{float(s.prices[-1]) if len(s.prices) else 0}"
            for s in series_list
        )
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def _persist(
        self,
        metric: str,
        quant: QuantResult,
        series_list: list[PriceSeries],
        config: QuantConfig,
        instrument_id,
        benchmark_id,
    ) -> QuantResult:
        run = QuantRun(
            metric=metric,
            instrument_id=instrument_id,
            benchmark_id=benchmark_id,
            config_json=config.model_dump(mode="json"),
            config_hash=config.config_hash(),
            data_fingerprint=self._fingerprint(series_list),
            methodology_version=config.methodology_version,
            result_json=quant.result,
        )
        self.session.add(run)
        self.session.commit()
        self.session.refresh(run)
        quant.calculation_id = str(run.id)
        return quant

    # -- single-instrument endpoints -------------------------------------------
    def returns(self, instrument_id: uuid.UUID, config: QuantConfig) -> QuantResult:
        s = self.load(instrument_id, config)
        rets = ret_calc.simple_returns(s.prices)
        logs = ret_calc.log_returns(s.prices)
        result = {
            "simple_returns_tail": [round(float(v), 8) for v in rets[-config.rolling_window :]],
            "log_returns_tail": [round(float(v), 8) for v in logs[-config.rolling_window :]],
            "period_returns": ret_calc.non_overlapping_period_returns(
                s.prices, config.trading_days_per_year
            ),
            "cumulative_return": ret_calc.cumulative_return(s.prices),
            "last_simple_return": float(rets[-1]) if len(rets) else None,
            "last_log_return": float(logs[-1]) if len(logs) else None,
            "note": "log returns additive over time; simple returns are multi-period P&L fractions",
        }
        return self._result(
            "returns",
            result,
            s,
            config,
            interpretation="Simple and log return series over stored sessions.",
            sample_count=len(rets),
        )

    def cumulative_performance(self, instrument_id: uuid.UUID, config: QuantConfig) -> QuantResult:
        s = self.load(instrument_id, config)
        growth = ret_calc.cumulative_growth(s.prices, 100.0)
        result = {
            "initial_notional": 100.0,
            "final_value": float(growth[-1]) if len(growth) else None,
            "cumulative_return": ret_calc.cumulative_return(s.prices),
            "growth_tail": [round(float(v), 4) for v in growth[-config.rolling_window :]],
            "growth_tail_sessions": int(min(config.rolling_window, len(growth))),
        }
        return self._result(
            "cumulative_performance",
            result,
            s,
            config,
            interpretation="Growth of 100 units over the stored window.",
        )

    def annualized_performance(self, instrument_id: uuid.UUID, config: QuantConfig) -> QuantResult:
        s = self.load(instrument_id, config)
        roll = ret_calc.rolling_cagr(s.prices, config.rolling_window, config.trading_days_per_year)
        result = {
            "cagr_session_based": ret_calc.annualized_return(
                s.prices, config.trading_days_per_year
            ),
            "elapsed_sessions": s.n - 1,
            "rolling_cagr_last": float(roll[-1]) if len(roll) else None,
            "rolling_window": config.rolling_window,
        }
        return self._result(
            "annualized_performance",
            result,
            s,
            config,
            interpretation="Geometric annualisation by session count (convention stated).",
        )

    def volatility(self, instrument_id: uuid.UUID, config: QuantConfig) -> QuantResult:
        s = self.load(instrument_id, config)
        bench = None
        bench_prices = None
        try:
            bench = self.benchmark(config, exclude=instrument_id)
            _, bench_aligned_dates = None, None
            common = sorted(set(s.dates) & set(bench.dates))
            bmap = {d: float(p) for d, p in zip(bench.dates, bench.prices, strict=False)}
            bench_prices = np.array([bmap[d] for d in common], dtype=float)
            s_prices_aligned = np.array(
                [float(p) for d, p in zip(s.dates, s.prices, strict=False) if d in set(common)],
                dtype=float,
            )
            _ = bench_aligned_dates
            stats = volatility_stats(
                s_prices_aligned,
                window=config.rolling_window,
                trading_days_per_year=config.trading_days_per_year,
                benchmark_prices=bench_prices,
            )
        except Exception:
            stats = volatility_stats(
                s.prices,
                window=config.rolling_window,
                trading_days_per_year=config.trading_days_per_year,
            )
        return self._result(
            "volatility",
            stats,
            s,
            config,
            benchmark_id=bench.instrument_id if bench else None,
            interpretation="Daily-data volatility; no intraday realised volatility claimed.",
        )

    def drawdown(self, instrument_id: uuid.UUID, config: QuantConfig) -> QuantResult:
        s = self.load(instrument_id, config)
        result = drawdown_analysis(list(s.dates), s.prices)
        interp = (
            f"Maximum drawdown {result['max_drawdown']:.2%} at {result['max_drawdown_date']}; "
            f"{result['episode_count']} episode(s); "
            + (
                "recovered from maximum."
                if result.get("recovered_from_max")
                else "maximum not recovered within data."
            )
            if result.get("max_drawdown") is not None
            else "Drawdown unavailable."
        )
        return self._result("drawdown", result, s, config, interpretation=interp)

    def risk_metrics(self, instrument_id: uuid.UUID, config: QuantConfig) -> QuantResult:
        s = self.load(instrument_id, config)
        result = risk_calc.risk_metrics(
            s.prices,
            risk_free_annual=config.risk_free_rate,
            mar=config.target_return_per_period,
            trading_days_per_year=config.trading_days_per_year,
        )
        rets = ret_calc.simple_returns(s.prices)
        result["uncertainty"] = {
            "mean_return": unc_calc.mean_confidence_interval(rets),
            "mean_t_test": unc_calc.mean_t_test(rets),
            "bootstrap_mean": unc_calc.bootstrap_mean_ci(rets),
        }
        return self._result(
            "risk_metrics",
            result,
            s,
            config,
            interpretation="Risk-adjusted ratios under stated rf/MAR conventions; historical only.",
        )

    def statistics(self, instrument_id: uuid.UUID, config: QuantConfig) -> QuantResult:
        s = self.load(instrument_id, config)
        rets = ret_calc.simple_returns(s.prices)
        stats = disp_calc.descriptive_stats(rets)
        warnings = disp_calc.distribution_warnings(stats)
        result = {
            "daily_returns": stats,
            "prices": disp_calc.descriptive_stats(s.prices),
            "extreme_frequency_3sigma": disp_calc.extreme_frequency(rets),
        }
        return self._result(
            "statistics",
            result,
            s,
            config,
            interpretation=disp_calc.shape_interpretation(stats),
            extra_warnings=warnings,
            sample_count=len(rets),
        )

    def distribution(self, instrument_id: uuid.UUID, config: QuantConfig) -> QuantResult:
        q = self.statistics(instrument_id, config)
        q.metric = "distribution"
        q.result = {
            "daily_returns": q.result["daily_returns"],
            "extreme_frequency_3sigma": q.result["extreme_frequency_3sigma"],
        }
        return q

    def time_series(self, instrument_id: uuid.UUID, config: QuantConfig) -> QuantResult:
        s = self.load(instrument_id, config)
        result = ts_calc.time_series_summary(
            s.prices,
            window=config.rolling_window,
            trading_days_per_year=config.trading_days_per_year,
        )
        result["log_return_autocorrelations_note"] = "autocorrelations on simple daily returns"
        return self._result(
            "time_series",
            result,
            s,
            config,
            interpretation="Trailing rolling statistics; no future values used.",
        )

    # -- benchmark --------------------------------------------------------------
    def _aligned(self, s: PriceSeries, bench: PriceSeries):
        common = sorted(set(s.dates) & set(bench.dates))
        smap = {d: float(p) for d, p in zip(s.dates, s.prices, strict=False)}
        bmap = {d: float(p) for d, p in zip(bench.dates, bench.prices, strict=False)}
        return (
            np.array([smap[d] for d in common], dtype=float),
            np.array([bmap[d] for d in common], dtype=float),
            common,
        )

    def benchmark_analysis(self, instrument_id: uuid.UUID, config: QuantConfig) -> QuantResult:
        s = self.load(instrument_id, config)
        bench = self.benchmark(config, exclude=instrument_id)
        sp, bp, common = self._aligned(s, bench)
        result = bench_calc.benchmark_analysis(
            sp,
            bp,
            trading_days_per_year=config.trading_days_per_year,
            rolling_window=config.rolling_window,
        )
        result["benchmark_symbol"] = bench.symbol
        result["aligned_start"] = common[0].isoformat() if common else None
        result["aligned_end"] = common[-1].isoformat() if common else None
        return self._result(
            "benchmark_analysis",
            result,
            s,
            config,
            benchmark_id=bench.instrument_id,
            interpretation="OLS single-factor estimates on aligned daily returns; historical only.",
            sample_count=result.get("aligned_observations", 0),
        )

    def beta_alpha(self, instrument_id: uuid.UUID, config: QuantConfig) -> QuantResult:
        q = self.benchmark_analysis(instrument_id, config)
        q.metric = "beta_alpha"
        q.result = {
            "beta": q.result.get("beta"),
            "alpha_daily": q.result.get("alpha_daily"),
            "alpha_annualized_geometric": q.result.get("alpha_annualized_geometric"),
            "beta_standard_error": q.result.get("beta_standard_error"),
            "model": q.result.get("model"),
            "rolling": q.result.get("rolling"),
            "uncertainty": unc_calc.beta_confidence_interval(
                q.result.get("beta"),
                q.result.get("beta_standard_error"),
                q.result.get("given") or q.sample_count,
            ),
        }
        return q

    def tracking_error(self, instrument_id: uuid.UUID, config: QuantConfig) -> QuantResult:
        s = self.load(instrument_id, config)
        bench = self.benchmark(config, exclude=instrument_id)
        xs, ys, _ = aligned_returns(s, bench)
        active = xs - ys
        result = {
            "tracking_error_annualized": risk_calc.tracking_error(
                active, config.trading_days_per_year
            ),
            "information_ratio": risk_calc.information_ratio(active, config.trading_days_per_year),
            "active_return_daily_mean": float(active.mean()) if len(active) else None,
            "capture": risk_calc.capture_ratios(xs, ys),
            "aligned_observations": len(active),
        }
        return self._result(
            "tracking_error",
            result,
            s,
            config,
            benchmark_id=bench.instrument_id,
            interpretation="Active-return dispersion vs the aligned benchmark.",
            sample_count=len(active),
        )

    # -- multi-instrument ---------------------------------------------------------
    def correlation_matrix(
        self, ids: list[uuid.UUID], config: QuantConfig, *, common_only: bool = False
    ) -> QuantResult:
        series_map: dict[str, PriceSeries] = {}
        loaded: list[PriceSeries] = []
        for iid in ids:
            s = self.load(iid, config)
            series_map[s.symbol] = s
            loaded.append(s)
        result = common_matrix(series_map) if common_only else pairwise_matrix(series_map)
        base = loaded[0]
        q = self._result(
            "correlation_matrix" if not common_only else "covariance_matrix",
            result,
            base,
            config,
            interpretation="Association only; pairwise n disclosed / common-observation n stated.",
            sample_count=result.get("common_observations") or 0,
        )
        return q

    def covariance_matrix(
        self, ids: list[uuid.UUID], config: QuantConfig, *, common_only: bool = False
    ) -> QuantResult:
        q = self.correlation_matrix(ids, config, common_only=common_only)
        q.metric = "covariance_matrix"
        return q

    def _metrics_bundle(
        self, s: PriceSeries, config: QuantConfig, bench: PriceSeries | None
    ) -> dict:
        rets = ret_calc.simple_returns(s.prices)
        dd = drawdown_analysis(list(s.dates), s.prices)
        vol = volatility_stats(
            s.prices,
            window=config.rolling_window,
            trading_days_per_year=config.trading_days_per_year,
        )
        metrics: dict[str, float | None] = {
            "cumulative_return": ret_calc.cumulative_return(s.prices),
            "annualized_return": ret_calc.annualized_return(s.prices, config.trading_days_per_year),
            "annualized_volatility": vol["annualized_volatility_full_sample"],
            "max_drawdown_abs": abs(dd["max_drawdown"])
            if dd.get("max_drawdown") is not None
            else None,
            "sharpe_ratio": risk_calc.sharpe_ratio(
                rets,
                risk_free_annual=config.risk_free_rate,
                trading_days_per_year=config.trading_days_per_year,
            ),
            "sortino_ratio": risk_calc.sortino_ratio(
                rets,
                risk_free_annual=config.risk_free_rate,
                trading_days_per_year=config.trading_days_per_year,
            ),
            "momentum_roc_20": ret_calc.period_returns(s.prices, (20,)).get("last_20_sessions"),
            "beta": None,
            "alpha_annualized": None,
            "relative_return": None,
        }
        if bench is not None:
            xs, ys, _ = aligned_returns(s, bench)
            if len(xs) >= 3:
                ba = bench_calc.beta_alpha(xs, ys, config.trading_days_per_year)
                metrics["beta"] = ba["beta"]
                metrics["alpha_annualized"] = ba["alpha_annualized_geometric"]
                metrics["relative_return"] = float(np.prod(1 + xs) - np.prod(1 + ys))
        return metrics

    def compare(
        self, ids: list[uuid.UUID], config: QuantConfig, *, persist: bool = False
    ) -> QuantResult:
        bench = None
        try:
            bench = self.benchmark(config)
        except Exception:
            bench = None
        series_list = [self.load(i, config) for i in ids]
        metrics = {
            s.symbol: self._metrics_bundle(
                s,
                config,
                bench
                if (bench and bench.instrument_id not in [x.instrument_id for x in series_list])
                else None,
            )
            for s in series_list
        }
        result = {
            "benchmark": bench.symbol if bench else None,
            "instruments": metrics,
            "note": "each metric independent; see /quantitative/rank for ordering",
        }
        q = self._result(
            "compare",
            result,
            series_list[0],
            config,
            benchmark_id=bench.instrument_id if bench else None,
            interpretation="Side-by-side descriptive metrics per stored window.",
        )
        if persist:
            q = self._persist(
                "compare",
                q,
                series_list,
                config,
                ids[0] if ids else None,
                uuid.UUID(bench.instrument_id) if bench else None,
            )
        return q

    def rank(
        self,
        ids: list[uuid.UUID],
        config: QuantConfig,
        primary_metric: str,
        weights: dict[str, float] | None = None,
        *,
        persist: bool = False,
    ) -> QuantResult:
        compared = self.compare(ids, config)
        result = rank_instruments(
            compared.result["instruments"], primary_metric=primary_metric, weights=weights
        )
        result["benchmark"] = compared.result.get("benchmark")
        q = self._result(
            "rank",
            result,
            self.load(ids[0], config),
            config,
            benchmark_id=compared.benchmark_id,
            interpretation=(
                "Descriptive ordering by primary metric; missing values unranked, never rewarded."
            ),
        )
        if persist:
            series_list = [self.load(i, config) for i in ids]
            q = self._persist(
                "rank",
                q,
                series_list,
                config,
                ids[0],
                uuid.UUID(compared.benchmark_id) if compared.benchmark_id else None,
            )
        return q

    # -- portfolio ------------------------------------------------------------------
    def portfolio(
        self,
        weights_by_id: dict[str, float],
        config: QuantConfig,
        *,
        benchmark_id: uuid.UUID | None = None,
        long_only: bool = True,
        persist: bool = False,
        backtest: bool = False,
    ) -> QuantResult:
        cfg = config.model_copy(
            update={"benchmark_instrument_id": benchmark_id or config.benchmark_instrument_id}
        )
        series_map: dict[str, PriceSeries] = {}
        weights: dict[str, float] = {}
        symbol_by_id: dict[str, str] = {}
        loaded: list[PriceSeries] = []
        for iid_str, w in weights_by_id.items():
            s = self.load(uuid.UUID(iid_str), cfg)
            series_map[s.symbol] = s
            weights[s.symbol] = float(w)
            symbol_by_id[s.symbol] = iid_str
            loaded.append(s)
        bench = None
        if cfg.benchmark_instrument_id is not None:
            bench = self.benchmark(cfg)
        result = port_calc.portfolio_analysis(
            series_map,
            weights,
            benchmark=bench,
            risk_free_annual=cfg.risk_free_rate,
            trading_days_per_year=cfg.trading_days_per_year,
            long_only=long_only,
        )
        if backtest and result.get("available"):
            labels = list(weights)
            dates = (
                port_calc.common_dates([series_map[lab] for lab in labels])
                if hasattr(port_calc, "common_dates")
                else None
            )
            result["backtest_note"] = (
                "historical simulation with fixed stated weights; "
                "daily-rebalanced vs buy-and-hold both reported; "
                "past simulation is not a prediction"
            )
            _ = dates
        q = self._result(
            "portfolio_backtest" if backtest else "portfolio_analyze",
            result,
            loaded[0],
            cfg,
            benchmark_id=bench.instrument_id if bench else None,
            interpretation="Hypothetical research portfolio; no execution/recommendation.",
        )
        if persist and result.get("available"):
            q = self._persist(
                q.metric,
                q,
                loaded,
                cfg,
                uuid.UUID(loaded[0].instrument_id),
                uuid.UUID(bench.instrument_id) if bench else None,
            )
        return q
