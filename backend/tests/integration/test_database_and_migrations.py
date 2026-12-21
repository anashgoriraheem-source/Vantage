"""Database lifecycle + Alembic migration verification on isolated SQLite."""

import os

from sqlalchemy import inspect, text

from app.database.health import SqlDatabaseHealthChecker
from app.database.session import get_db, make_engine, make_session_factory
from app.models.base import Base


def test_engine_session_and_health(settings):
    engine = make_engine(settings.DATABASE_URL)
    try:
        factory = make_session_factory(engine)
        checker = SqlDatabaseHealthChecker(factory)
        assert checker.check() is True
        with factory() as session:
            assert session.execute(text("SELECT 1")).scalar() == 1
    finally:
        engine.dispose()


def test_phase2_tables_registered():
    expected = {
        "exchanges",
        "instruments",
        "instrument_identifiers",
        "instrument_symbol_history",
        "market_indices",
        "index_constituents",
        "data_providers",
        "historical_prices",
        "corporate_actions",
        "trading_calendar_days",
        "ingestion_jobs",
        "data_quality_issues",
        "dataset_metadata",
    }
    assert expected.issubset(set(Base.metadata.tables))


def test_get_db_dependency_yields_and_closes(settings):
    engine = make_engine(settings.DATABASE_URL)
    factory = make_session_factory(engine)
    try:
        from app.main import create_app

        app = create_app(settings)
        app.state.session_factory = factory

        class _FakeRequest:
            pass

        req = _FakeRequest()
        req.app = app
        gen = get_db(req)  # type: ignore[arg-type]
        session = next(gen)
        assert session.execute(text("SELECT 1")).scalar() == 1
        try:
            next(gen)
            raise AssertionError("generator should finish after close")
        except StopIteration:
            pass
    finally:
        engine.dispose()


def test_alembic_upgrade_downgrade_cycle(tmp_path, monkeypatch):
    from alembic import command
    from alembic.config import Config

    url = f"sqlite:///{(tmp_path / 'mig.db').as_posix()}"
    monkeypatch.setenv("VANTAGE_ALEMBIC_URL", url)
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")
    engine = make_engine(url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert "alembic_version" in tables
        assert "historical_prices" in tables and "instruments" in tables
    finally:
        engine.dispose()
    command.downgrade(cfg, "base")
    engine = make_engine(url)
    try:
        assert "alembic_version" in set(inspect(engine).get_table_names())
    finally:
        engine.dispose()
    os.environ.pop("VANTAGE_ALEMBIC_URL", None)


def test_app_lifespan_startup_shutdown(settings):
    from fastapi.testclient import TestClient

    from app.main import create_app

    app = create_app(settings)
    with TestClient(app) as client:  # enters lifespan
        assert client.get("/api/v1/health").status_code == 200
    # exited cleanly (engine disposed in lifespan finally)
