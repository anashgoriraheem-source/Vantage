"""Pipeline integration tests with SYNTHETIC records on an isolated DB.

Tables are created via metadata.create_all ONLY in this test-isolation path;
the production migration path is verified separately in
test_database_and_migrations.py (alembic upgrade/downgrade cycle).
"""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.core.config import Settings
from app.data_engine.ingestion import IngestionService
from app.data_engine.providers.base import BaseProvider, Capability
from app.data_engine.providers.registry import ProviderRegistry
from app.database.session import make_engine, make_session_factory
from app.domain.data import PriceRecord
from app.models.base import Base
from app.models.market_data import (
    CorporateAction,
    DataIngestionJob,
    DataQualityIssue,
    HistoricalPrice,
    InstrumentIdentifier,
    TradingCalendarDay,
)
from app.repositories.market_data import get_or_create_instrument


def synthetic(day: int, close: str = "105", **kw) -> PriceRecord:
    values = {
        "provider_symbol": "TESTCO",
        "trading_date": date(2026, 1, day),
        "open": Decimal("100"),
        "high": Decimal("110"),
        "low": Decimal("90"),
        "close": Decimal(close),
        "currency": "INR",
        "volume": 1000,
    }
    values.update(kw)
    return PriceRecord(**values)


@pytest.fixture()
def harness(tmp_path):
    url = f"sqlite:///{(tmp_path / 'pipe.db').as_posix()}"
    engine = make_engine(url)
    Base.metadata.create_all(engine)
    factory = make_session_factory(engine)
    settings = Settings(_env_file=None, APP_ENV="test", DATABASE_URL=url)
    yield factory, settings, engine
    engine.dispose()


def _service(factory, settings, extra_providers=()):
    registry = ProviderRegistry()
    from app.data_engine.providers.manual_import import ManualImportProvider

    registry.register(ManualImportProvider(), enabled=True)
    registry.register(extra_providers[0], enabled=True) if extra_providers else None
    return IngestionService(factory, registry, settings), registry


def test_ingest_raw_and_standardized_then_idempotent(harness):
    factory, settings, _ = harness
    service, _ = _service(factory, settings)
    records = [
        synthetic(5),
        synthetic(6, close="108"),
        synthetic(7, close="112", high=Decimal("120")),
    ]
    with factory() as session:
        instrument = get_or_create_instrument(
            session,
            exchange_code="NSE",
            symbol="TESTCO",
            provider_id="manual_import",
            provider_symbol="TESTCO",
        )
        first = service.ingest_records(
            session, records, provider_id="manual_import", instrument=instrument
        )
        assert first["raw_inserted"] == 3 and first["standardized_inserted"] == 3
        second = service.ingest_records(
            session, records, provider_id="manual_import", instrument=instrument
        )
        assert second["raw_inserted"] == 0 and second["standardized_inserted"] == 0
        assert second["duplicates_skipped"] >= 3
        layers = session.execute(
            select(HistoricalPrice.layer, func.count()).group_by(HistoricalPrice.layer)
        ).all()
        assert dict(layers) == {"RAW": 3, "STANDARDIZED": 3}


def test_invalid_record_raw_only_with_issue_and_duplicate_batch(harness):
    factory, settings, _ = harness
    service, _ = _service(factory, settings)
    records = [synthetic(5), synthetic(5), synthetic(6, high=Decimal("1"), low=Decimal("2"))]
    with factory() as session:
        instrument = get_or_create_instrument(
            session,
            exchange_code="NSE",
            symbol="TESTCO",
            provider_id="manual_import",
            provider_symbol="TESTCO",
        )
        result = service.ingest_records(
            session, records, provider_id="manual_import", instrument=instrument
        )
        assert result["standardized_inserted"] == 1  # only the clean record
        assert result["invalid"] == 1
        assert result["duplicates_skipped"] == 1
        issues = list(session.scalars(select(DataQualityIssue)).all())
        assert {i.issue_type for i in issues} >= {"HIGH_LT_LOW", "DUPLICATE_IN_BATCH"}


def test_instrument_identifier_mapping(harness):
    factory, settings, _ = harness
    with factory() as session:
        instrument = get_or_create_instrument(
            session,
            exchange_code="NSE",
            symbol="TESTCO",
            provider_id="yahoo",
            provider_symbol="TESTCO.NS",
        )
        ident = session.scalar(
            select(InstrumentIdentifier).where(InstrumentIdentifier.provider_id == "yahoo")
        )
        assert ident is not None and ident.provider_symbol == "TESTCO.NS"
        assert ident.instrument_id == instrument.id


def test_coverage_uses_calendar_not_weekdays_assumption(harness):
    factory, settings, _ = harness
    service, _ = _service(factory, settings)
    with factory() as session:
        instrument = get_or_create_instrument(
            session,
            exchange_code="NSE",
            symbol="TESTCO",
            provider_id="manual_import",
            provider_symbol="TESTCO",
        )
        service.ingest_records(
            session,
            [synthetic(5), synthetic(7)],
            provider_id="manual_import",
            instrument=instrument,
        )
        for day in (5, 6, 7, 8):  # Mon..Thu trading; record missing 6th & 8th(outside range ok)
            session.add(
                TradingCalendarDay(
                    exchange_code="NSE",
                    day_date=date(2026, 1, day),
                    is_trading_day=True,
                    timezone="Asia/Kolkata",
                    source="test",
                    calendar_version="t1",
                    estimated=True,
                )
            )
        session.commit()
        service.refresh_coverage(session, instrument, "manual_import")
        session.commit()
        from app.services.data_service import DataQueryService

        cov = DataQueryService(service._registry).coverage(
            session, instrument, "manual_import", date(2026, 1, 5), date(2026, 1, 7)
        )
        assert cov.expected_observations == 3
        assert cov.actual_observations == 2
        assert cov.missing_observations == 1
        assert cov.missing_dates == [date(2026, 1, 6)]
        assert str(cov.coverage_pct) == "66.67"


class SyntheticProvider(BaseProvider):
    """Test-only provider returning SYNTHETIC records (clearly labelled)."""

    provider_id = "synthetic_test"
    display_name = "Synthetic test provider"
    priority = 5
    capabilities = frozenset({Capability.HISTORICAL_PRICES})

    def fetch_historical_daily(self, provider_symbol, start, end):
        return [synthetic(5), synthetic(6, close="108")]


def test_provider_job_lifecycle_and_retry_idempotency(harness):
    factory, settings, _ = harness
    service, _ = _service(factory, settings, extra_providers=(SyntheticProvider(),))
    job = service.create_and_execute_provider_job(
        {
            "provider_id": "synthetic_test",
            "provider_symbol": "TESTCO",
            "instrument_symbol": "TESTCO",
            "exchange_code": "NSE",
            "instrument_type": "EQUITY",
            "currency": "INR",
            "start_date": "2026-01-05",
            "end_date": "2026-01-06",
        }
    )
    assert job.status == "COMPLETED"
    assert job.result_json["standardized_inserted"] == 2
    # Re-run via a fresh job: idempotent, no duplicates created.
    job2 = service.create_and_execute_provider_job(
        {
            "provider_id": "synthetic_test",
            "provider_symbol": "TESTCO",
            "instrument_symbol": "TESTCO",
            "exchange_code": "NSE",
            "instrument_type": "EQUITY",
            "currency": "INR",
            "start_date": "2026-01-05",
            "end_date": "2026-01-06",
        }
    )
    assert job2.result_json["standardized_inserted"] == 0
    with factory() as session:
        total = session.scalar(
            select(func.count())
            .select_from(HistoricalPrice)
            .where(HistoricalPrice.layer == "STANDARDIZED")
        )
        assert total == 2
        assert session.get(DataIngestionJob, job.id).status == "COMPLETED"


def test_disabled_provider_job_fails_honestly(harness):
    factory, settings, _ = harness
    service, registry = _service(factory, settings)
    registry.register(SyntheticProvider(), enabled=False)
    job = service.create_and_execute_provider_job(
        {
            "provider_id": "synthetic_test",
            "provider_symbol": "TESTCO",
            "start_date": "2026-01-05",
            "end_date": "2026-01-06",
        }
    )
    assert job.status == "FAILED"
    assert "disabled" in (job.error_message or "")


def test_corporate_action_representation(harness):
    factory, settings, _ = harness
    with factory() as session:
        instrument = get_or_create_instrument(
            session,
            exchange_code="NSE",
            symbol="TESTCO",
            provider_id="manual_import",
            provider_symbol="TESTCO",
        )
        session.add(
            CorporateAction(
                instrument_id=instrument.id,
                provider_id="manual_import",
                action_type="SPLIT",
                ex_date=date(2026, 2, 2),
                ratio=Decimal("2"),
            )
        )
        session.commit()
        rows = list(session.scalars(select(CorporateAction)).all())
        assert rows[0].action_type == "SPLIT" and rows[0].ratio == Decimal("2")
