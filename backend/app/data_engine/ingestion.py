"""Ingestion pipeline: provider -> RAW -> quality -> STANDARDIZED -> coverage.

Idempotent: uniqueness is (provider_id, provider_symbol, trading_date, layer);
re-running the same fetch/import inserts nothing twice. Raw rows are immutable
once written. Jobs execute synchronously (local practicality) with per-batch
commits/checkpoints so partial progress persists on failure.
"""

import uuid
from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.logging import get_logger
from app.data_engine.coverage import compute_coverage
from app.data_engine.providers.registry import ProviderRegistry, require_enabled
from app.data_engine.quality import (
    FLAG_DUPLICATE,
    QualityIssueDraft,
    find_duplicates,
    overall_flag,
    validate_series,
)
from app.domain.data import PriceRecord
from app.models.market_data import (
    DataIngestionJob,
    DataQualityIssue,
    DatasetMetadata,
    HistoricalPrice,
)
from app.repositories.market_data import (
    get_or_create_instrument,
    price_exists,
    upsert_dataset_metadata,
)

logger = get_logger(__name__)
BATCH_SIZE = 500


def _now() -> datetime:
    return datetime.now(UTC)


class IngestionService:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        registry: ProviderRegistry,
        settings: Settings,
    ) -> None:
        self._session_factory = session_factory
        self._registry = registry
        self._settings = settings

    # -- core pipeline -----------------------------------------------------
    def ingest_records(
        self,
        session: Session,
        records: list[PriceRecord],
        *,
        provider_id: str,
        instrument,
        commit_batches: bool = True,
    ) -> dict:
        counts: dict[str, Any] = {
            "received": len(records),
            "raw_inserted": 0,
            "standardized_inserted": 0,
            "duplicates_skipped": 0,
            "invalid": 0,
            "suspected": 0,
            "issues_created": 0,
            "last_trading_date": None,
        }
        ordered = sorted(records, key=lambda r: r.trading_date)
        duplicate_indexes = set(find_duplicates(ordered))
        issues_by_index = validate_series(
            ordered,
            anomaly_move_pct=self._settings.DATA_ANOMALY_MOVE_PCT,
            as_of=None,
        )
        retrieval = _now()

        def record_issues(idx: int, drafts: list[QualityIssueDraft]) -> None:
            for draft in drafts:
                session.add(
                    DataQualityIssue(
                        instrument_id=instrument.id,
                        provider_id=provider_id,
                        provider_symbol=ordered[idx].provider_symbol.upper(),
                        issue_type=draft.issue_type,
                        severity=draft.severity,
                        quality_flag=draft.quality_flag,
                        trading_date=draft.trading_date,
                        message=draft.message,
                    )
                )
                counts["issues_created"] += 1

        for idx, record in enumerate(ordered):
            symbol = record.provider_symbol.upper()
            if idx in duplicate_indexes:
                counts["duplicates_skipped"] += 1
                record_issues(
                    idx,
                    [
                        QualityIssueDraft(
                            "DUPLICATE_IN_BATCH",
                            "warning",
                            FLAG_DUPLICATE,
                            "duplicate (symbol, trading_date) within batch; first occurrence kept",
                            record.trading_date,
                        )
                    ],
                )
                continue
            issues = issues_by_index.get(idx, [])
            flag = overall_flag(issues)
            record_issues(idx, issues)
            if flag == "INVALID":
                counts["invalid"] += 1
            elif flag == "SUSPECTED_ANOMALY":
                counts["suspected"] += 1

            raw_exists = price_exists(
                session,
                provider_id=provider_id,
                provider_symbol=symbol,
                trading_date=record.trading_date,
                layer="RAW",
            )
            raw_row: HistoricalPrice | None = None
            if not raw_exists:
                raw_row = HistoricalPrice(
                    instrument_id=instrument.id,
                    provider_id=provider_id,
                    provider_symbol=symbol,
                    trading_date=record.trading_date,
                    timestamp=record.timestamp,
                    open=record.open,
                    high=record.high,
                    low=record.low,
                    close=record.close,
                    adj_close=record.adj_close,
                    volume=record.volume,
                    currency=record.currency.upper(),
                    layer="RAW",
                    quality_flag=flag,
                    adjustment_status=(
                        "PROVIDER_ADJUSTED" if record.adj_close is not None else "UNADJUSTED"
                    ),
                    retrieval_timestamp=retrieval,
                    raw_payload=record.raw_payload(),
                )
                session.add(raw_row)
                session.flush()  # assign id for link below
                counts["raw_inserted"] += 1
            else:
                counts["duplicates_skipped"] += 1

            if flag != "INVALID":
                std_exists = price_exists(
                    session,
                    provider_id=provider_id,
                    provider_symbol=symbol,
                    trading_date=record.trading_date,
                    layer="STANDARDIZED",
                )
                if not std_exists:
                    session.add(
                        HistoricalPrice(
                            instrument_id=instrument.id,
                            provider_id=provider_id,
                            provider_symbol=symbol,
                            trading_date=record.trading_date,
                            timestamp=record.timestamp,
                            open=record.open,
                            high=record.high,
                            low=record.low,
                            close=record.close,
                            adj_close=record.adj_close,
                            volume=record.volume,
                            currency=record.currency.upper(),
                            layer="STANDARDIZED",
                            quality_flag=flag,
                            adjustment_status=(
                                "PROVIDER_ADJUSTED"
                                if record.adj_close is not None
                                else "UNADJUSTED"
                            ),
                            source_record_id=raw_row.id if raw_row else None,
                            retrieval_timestamp=retrieval,
                            raw_payload=record.raw_payload(),
                        )
                    )
                    counts["standardized_inserted"] += 1
                else:
                    counts["duplicates_skipped"] += 1

            counts["last_trading_date"] = record.trading_date.isoformat()
            if commit_batches and (idx + 1) % BATCH_SIZE == 0:
                session.commit()

        if commit_batches:
            session.commit()
        else:
            session.flush()
        return counts

    def refresh_coverage(self, session: Session, instrument, provider_id: str) -> None:
        result = compute_coverage(
            session,
            instrument_id=instrument.id,
            exchange_code=instrument.exchange_code,
            provider_id=provider_id,
        )
        upsert_dataset_metadata(
            session,
            DatasetMetadata(
                instrument_id=instrument.id,
                provider_id=provider_id,
                layer="STANDARDIZED",
                earliest_date=result.earliest_date,
                latest_date=result.latest_date,
                expected_observations=result.expected_observations,
                actual_observations=result.actual_observations,
                missing_observations=result.missing_observations,
                coverage_pct=result.coverage_pct,
                computed_at=_now(),
            ),
        )

    # -- jobs ---------------------------------------------------------------
    def create_and_execute_provider_job(self, params: dict) -> DataIngestionJob:
        with self._session_factory() as session:
            job = DataIngestionJob(
                provider_id=params["provider_id"],
                job_type="PROVIDER_FETCH",
                status="PENDING",
                params_json=params,
            )
            session.add(job)
            session.commit()
            session.refresh(job)
            job_id = job.id
        return self._execute_job(job_id)

    def retry_job(self, job_id: uuid.UUID, params_override: dict | None = None) -> DataIngestionJob:
        with self._session_factory() as session:
            job = session.get(DataIngestionJob, job_id)
            if job is None:
                raise LookupError(f"ingestion job {job_id} not found")
            if job.status not in ("FAILED", "CANCELLED"):
                raise ValueError(
                    f"only FAILED/CANCELLED jobs can be retried (current: {job.status})"
                )
            if params_override:
                merged = {**(job.params_json or {}), **params_override}
                job.params_json = merged
            job.status = "PENDING"
            job.error_message = None
            session.commit()
        return self._execute_job(job_id)

    def _execute_job(self, job_id: uuid.UUID) -> DataIngestionJob:
        with self._session_factory() as session:
            job = session.get(DataIngestionJob, job_id)
            assert job is not None
            params = dict(job.params_json or {})
            provider_id = str(params.get("provider_id", ""))
            job.status = "RUNNING"
            job.started_at = _now()
            session.commit()
            try:
                provider = require_enabled(self._registry, provider_id)
                records = provider.fetch_historical_daily(
                    str(params["provider_symbol"]),
                    datetime.fromisoformat(str(params["start_date"])).date(),
                    datetime.fromisoformat(str(params["end_date"])).date(),
                )
                meta_name = params.get("instrument_name")
                try:
                    meta = provider.fetch_instrument_meta(str(params["provider_symbol"]))
                    meta_name = meta_name or meta.name
                except Exception:
                    meta_name = meta_name  # metadata is best-effort only
                instrument = get_or_create_instrument(
                    session,
                    exchange_code=str(params.get("exchange_code", "NSE")),
                    symbol=str(params.get("instrument_symbol", params["provider_symbol"])).upper(),
                    instrument_type=str(params.get("instrument_type", "EQUITY")),
                    currency=str(params.get("currency", "INR")),
                    name=meta_name,
                    provider_id=provider_id,
                    provider_symbol=str(params["provider_symbol"]),
                )
                counts = self.ingest_records(
                    session, records, provider_id=provider_id, instrument=instrument
                )
                self.refresh_coverage(session, instrument, provider_id)
                session.commit()
                job.status = "COMPLETED"
                job.result_json = counts
                job.checkpoint_json = {"last_trading_date": counts.get("last_trading_date")}
                job.finished_at = _now()
                session.commit()
                session.refresh(job)
                return job
            except Exception as exc:
                session.rollback()
                job.status = "FAILED"
                job.error_message = f"{type(exc).__name__}: {exc}"[:1024]
                job.finished_at = _now()
                session.commit()
                session.refresh(job)
                logger.warning(
                    "Ingestion job failed provider=%s err=%s", provider_id, type(exc).__name__
                )
                return job

    # -- manual import --------------------------------------------------------
    def execute_import(
        self,
        records: Iterable[PriceRecord],
        *,
        exchange_code: str,
        instrument_symbol: str,
        instrument_type: str,
        currency: str,
        dry_run: bool = False,
    ) -> dict:
        record_list = list(records)
        if dry_run:
            from app.data_engine.quality import validate_series

            per_index = validate_series(
                sorted(record_list, key=lambda r: r.trading_date),
                anomaly_move_pct=self._settings.DATA_ANOMALY_MOVE_PCT,
            )
            return {
                "dry_run": True,
                "records_parsed": len(record_list),
                "preview_issues": sum(len(v) for v in per_index.values()),
                "would_insert_standardized": len(record_list)
                - sum(1 for v in per_index.values() if any(i.severity == "error" for i in v)),
                "job_created": False,
            }
        with self._session_factory() as session:
            job = DataIngestionJob(
                provider_id="manual_import",
                job_type="MANUAL_IMPORT",
                status="RUNNING",
                params_json={
                    "exchange_code": exchange_code,
                    "instrument_symbol": instrument_symbol,
                    "instrument_type": instrument_type,
                    "currency": currency,
                    "records": len(record_list),
                },
                started_at=_now(),
            )
            session.add(job)
            session.flush()
            instrument = get_or_create_instrument(
                session,
                exchange_code=exchange_code,
                symbol=instrument_symbol,
                instrument_type=instrument_type,
                currency=currency,
                provider_id="manual_import",
                provider_symbol=instrument_symbol,
            )
            counts = self.ingest_records(
                session, record_list, provider_id="manual_import", instrument=instrument
            )
            self.refresh_coverage(session, instrument, "manual_import")
            job.status = "COMPLETED"
            job.result_json = counts
            job.checkpoint_json = {"last_trading_date": counts.get("last_trading_date")}
            job.finished_at = _now()
            session.commit()
            return {
                "dry_run": False,
                "job_id": str(job.id),
                "instrument_id": str(instrument.id),
                **counts,
            }
