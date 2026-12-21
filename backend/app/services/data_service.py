"""Read-side application services for Phase 2 APIs (queries only)."""

import uuid
from datetime import date

from fastapi import Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.data_engine.coverage import compute_coverage
from app.data_engine.ingestion import IngestionService
from app.data_engine.providers.registry import ProviderRegistry
from app.models.market_data import (
    DataQualityIssue,
    Exchange,
    FinancialInstrument,
    HistoricalPrice,
    MarketIndex,
)
from app.repositories.market_data import (
    list_calendar_days,
    list_corporate_actions,
    list_jobs,
    list_prices,
    list_quality_issues,
)


def get_data_query_service(request: Request) -> "DataQueryService":
    return request.app.state.data_query_service  # type: ignore[return-value]


def get_ingestion_service(request: Request) -> IngestionService:
    return request.app.state.ingestion_service  # type: ignore[return-value]


class DataQueryService:
    def __init__(self, registry: ProviderRegistry) -> None:
        self.registry = registry

    # instruments -----------------------------------------------------------
    def list_instruments(
        self,
        session: Session,
        *,
        q: str | None,
        exchange: str | None,
        instrument_type: str | None,
        limit: int,
        offset: int,
    ) -> tuple[list[FinancialInstrument], int]:
        conditions = []
        if exchange:
            conditions.append(FinancialInstrument.exchange_code == exchange.upper())
        if instrument_type:
            conditions.append(FinancialInstrument.instrument_type == instrument_type.upper())
        if q:
            like = f"%{q.upper()}%"
            conditions.append(
                FinancialInstrument.primary_symbol.like(like)
                | FinancialInstrument.name.like(f"%{q}%")
            )
        total = int(
            session.scalar(select(func.count()).select_from(FinancialInstrument).where(*conditions))
            or 0
        )
        rows = list(
            session.scalars(
                select(FinancialInstrument)
                .where(*conditions)
                .order_by(FinancialInstrument.exchange_code, FinancialInstrument.primary_symbol)
                .limit(limit)
                .offset(offset)
            ).all()
        )
        return rows, total

    def get_instrument(
        self, session: Session, instrument_id: uuid.UUID
    ) -> FinancialInstrument | None:
        return session.get(FinancialInstrument, instrument_id)

    def history(self, session: Session, instrument_id: uuid.UUID, start, end, limit, offset):
        return list_prices(session, instrument_id, start=start, end=end, limit=limit, offset=offset)

    def coverage(
        self,
        session: Session,
        instrument: FinancialInstrument,
        provider_id: str | None,
        start: date | None,
        end: date | None,
    ):
        return compute_coverage(
            session,
            instrument_id=instrument.id,
            exchange_code=instrument.exchange_code,
            provider_id=provider_id,
            start=start,
            end=end,
        )

    def corporate_actions(self, session: Session, instrument_id: uuid.UUID, limit, offset):
        return list_corporate_actions(session, instrument_id, limit, offset)

    # market ------------------------------------------------------------------
    def overview(self, session: Session) -> dict:
        instruments = int(
            session.scalar(select(func.count()).select_from(FinancialInstrument)) or 0
        )
        std_obs = int(
            session.scalar(
                select(func.count())
                .select_from(HistoricalPrice)
                .where(HistoricalPrice.layer == "STANDARDIZED")
            )
            or 0
        )
        raw_obs = int(
            session.scalar(
                select(func.count())
                .select_from(HistoricalPrice)
                .where(HistoricalPrice.layer == "RAW")
            )
            or 0
        )
        latest = session.scalar(
            select(func.max(HistoricalPrice.trading_date)).where(
                HistoricalPrice.layer == "STANDARDIZED"
            )
        )
        issues = int(session.scalar(select(func.count()).select_from(DataQualityIssue)) or 0)
        invalid = int(
            session.scalar(
                select(func.count())
                .select_from(HistoricalPrice)
                .where(
                    HistoricalPrice.layer == "STANDARDIZED",
                    HistoricalPrice.quality_flag == "INVALID",
                )
            )
            or 0
        )
        exchanges = list(session.scalars(select(Exchange).order_by(Exchange.code)).all())
        return {
            "instruments_count": instruments,
            "standardized_observations": std_obs,
            "raw_observations": raw_obs,
            "latest_trading_date": latest,
            "providers_enabled": len(self.registry.enabled_providers()),
            "quality_issues_total": issues,
            "invalid_observations": invalid,
            "exchanges": exchanges,
        }

    def list_indices(self, session: Session, exchange: str | None) -> list[MarketIndex]:
        conditions = []
        if exchange:
            conditions.append(MarketIndex.exchange_code == exchange.upper())
        return list(
            session.scalars(
                select(MarketIndex)
                .where(*conditions)
                .order_by(MarketIndex.exchange_code, MarketIndex.code)
            ).all()
        )

    def market_status(self, session: Session, exchange_code: str, on: date) -> dict:
        days = list_calendar_days(session, exchange_code, start=on, end=on)
        exchange = session.scalar(select(Exchange).where(Exchange.code == exchange_code.upper()))
        if not days:
            return {
                "exchange_code": exchange_code.upper(),
                "date": on.isoformat(),
                "status": "UNKNOWN",
                "detail": "no calendar coverage for this date (estimate not fabricated)",
                "timezone": exchange.timezone if exchange else None,
                "calendar_estimated": exchange.calendar_estimated if exchange else None,
            }
        day = days[0]
        return {
            "exchange_code": exchange_code.upper(),
            "date": on.isoformat(),
            "status": "OPEN" if day.is_trading_day else "HOLIDAY",
            "detail": f"calendar source={day.source} version={day.calendar_version}",
            "timezone": day.timezone,
            "calendar_estimated": day.estimated,
        }

    def calendars(self, session: Session, exchange_code: str, start, end, trading_only: bool):
        return list_calendar_days(
            session, exchange_code, start=start, end=end, trading_only=trading_only
        )

    # quality -------------------------------------------------------------------
    def quality_summary(self, session: Session) -> dict:
        def counts(column, conds=()):
            rows = session.execute(
                select(column, func.count()).where(*conds).group_by(column)
            ).all()
            return {str(k): int(v) for k, v in rows}

        std_conds = [HistoricalPrice.layer == "STANDARDIZED"]
        return {
            "total_issues": int(
                session.scalar(select(func.count()).select_from(DataQualityIssue)) or 0
            ),
            "by_flag": counts(DataQualityIssue.quality_flag),
            "by_severity": counts(DataQualityIssue.severity),
            "by_type": counts(DataQualityIssue.issue_type),
            "standardized_observations": int(
                session.scalar(select(func.count()).select_from(HistoricalPrice).where(*std_conds))
                or 0
            ),
            "valid_observations": int(
                session.scalar(
                    select(func.count())
                    .select_from(HistoricalPrice)
                    .where(
                        HistoricalPrice.layer == "STANDARDIZED",
                        HistoricalPrice.quality_flag == "VALID",
                    )
                )
                or 0
            ),
        }

    def quality_issues(self, session: Session, instrument_id, severity, limit, offset):
        return list_quality_issues(
            session, instrument_id=instrument_id, severity=severity, limit=limit, offset=offset
        )

    def jobs(self, session: Session, limit: int, offset: int):
        return list_jobs(session, limit, offset)
