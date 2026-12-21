"""API tests for Phase 2 endpoints. SYNTHETIC CSV fixtures only."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.data_engine.providers.registry import build_provider_registry
from app.data_engine.seed import seed_reference_data
from app.database.session import make_engine
from app.main import create_app
from app.models.base import Base

SYNTHETIC_CSV = """date,open,high,low,close,volume
2026-01-05,100,110,90,105,1000
2026-01-06,105,125,95,120,1500
2026-01-07,120,130,110,125,2000
"""


@pytest.fixture()
def data_client(tmp_path):
    url = f"sqlite:///{(tmp_path / 'api.db').as_posix()}"
    engine = make_engine(url)
    Base.metadata.create_all(engine)  # test isolation; migrations tested separately
    settings = Settings(
        _env_file=None,
        APP_ENV="test",
        DATABASE_URL=url,
        ENABLED_DATA_PROVIDERS=["manual_import"],
    )
    app = create_app(settings)
    seed_reference_data(app.state.session_factory, build_provider_registry(settings))
    client = TestClient(app)
    yield client
    engine.dispose()


def _import(client, dry_run=False):
    return client.post(
        "/api/v1/data/import",
        json={
            "exchange_code": "NSE",
            "instrument_symbol": "TESTCO",
            "instrument_type": "EQUITY",
            "currency": "INR",
            "csv_text": SYNTHETIC_CSV,
            "dry_run": dry_run,
        },
    )


def test_providers_list_and_status(data_client):
    r = data_client.get("/api/v1/data/providers")
    assert r.status_code == 200
    providers = {p["provider_id"]: p for p in r.json()}
    assert providers["manual_import"]["enabled"] is True
    assert providers["nse_official"]["enabled"] is False  # designed, unavailable

    status = data_client.get("/api/v1/data/providers/nse_official/status")
    assert status.status_code == 200
    assert status.json()["health_status"] == "unavailable"

    assert data_client.get("/api/v1/data/providers/nope/status").status_code == 404


def test_import_dry_run_then_real_and_idempotent(data_client):
    dry = _import(data_client, dry_run=True)
    assert dry.status_code == 200
    assert dry.json()["dry_run"] is True and dry.json()["job_created"] is False
    assert data_client.get("/api/v1/instruments").json()["total"] == 0

    real = _import(data_client)
    assert real.status_code == 200
    body = real.json()
    assert body["standardized_inserted"] == 3 and body["raw_inserted"] == 3

    again = _import(data_client)
    assert again.json()["standardized_inserted"] == 0  # idempotent


def test_instrument_history_and_coverage(data_client):
    _import(data_client)
    listing = data_client.get("/api/v1/instruments").json()
    assert listing["total"] == 1
    instrument_id = listing["items"][0]["id"]

    searched = data_client.get("/api/v1/instruments/search", params={"q": "TEST"}).json()
    assert searched["total"] == 1

    one = data_client.get(f"/api/v1/instruments/{instrument_id}")
    assert one.status_code == 200 and one.json()["primary_symbol"] == "TESTCO"

    history = data_client.get(f"/api/v1/instruments/{instrument_id}/history").json()
    assert history["total"] == 3
    from decimal import Decimal

    assert Decimal(history["items"][0]["close"]) == Decimal("105")

    coverage = data_client.get(f"/api/v1/instruments/{instrument_id}/coverage").json()
    assert coverage["actual_observations"] == 3
    assert coverage["calendar_available"] is False  # no calendar seeded -> honest nulls
    assert coverage["expected_observations"] is None

    actions = data_client.get(f"/api/v1/instruments/{instrument_id}/corporate-actions").json()
    assert actions["total"] == 0

    assert (
        data_client.get("/api/v1/instruments/00000000-0000-0000-0000-000000000000").status_code
        == 404
    )


def test_market_endpoints(data_client):
    _import(data_client)
    overview = data_client.get("/api/v1/market/overview").json()
    assert overview["instruments_count"] == 1
    assert overview["standardized_observations"] == 3
    assert overview["latest_trading_date"] == "2026-01-07"

    indices = data_client.get("/api/v1/market/indices").json()
    assert any(i["code"] == "NIFTY 50" for i in indices)

    status = data_client.get(
        "/api/v1/market/status", params={"exchange": "NSE", "on": "2026-01-05"}
    ).json()
    assert status["status"] == "UNKNOWN"  # no calendar stored -> not invented

    calendars = data_client.get("/api/v1/market/calendars", params={"exchange": "NSE"}).json()
    assert calendars == []


def test_quality_and_jobs_endpoints(data_client):
    _import(data_client)
    summary = data_client.get("/api/v1/data/quality/summary").json()
    assert summary["total_issues"] == 0
    assert summary["standardized_observations"] == 3

    issues = data_client.get("/api/v1/data/quality/issues").json()
    assert issues["total"] == 0

    jobs = data_client.get("/api/v1/data/ingestion/jobs").json()
    assert jobs["total"] == 1 and jobs["items"][0]["status"] == "COMPLETED"
    job_id = jobs["items"][0]["id"]
    single = data_client.get(f"/api/v1/data/ingestion/jobs/{job_id}").json()
    assert single["id"] == job_id


def test_ingestion_job_disabled_provider_fails_honestly(data_client):
    r = data_client.post(
        "/api/v1/data/ingestion/jobs",
        json={
            "provider_id": "yahoo",
            "provider_symbol": "^NSEI",
            "instrument_symbol": "NIFTY50",
            "exchange_code": "NSE",
            "instrument_type": "INDEX",
            "currency": "INR",
            "start_date": "2026-01-01",
            "end_date": "2026-01-10",
        },
    )
    assert r.status_code == 200
    assert r.json()["status"] == "FAILED"
    assert "disabled" in r.json()["error_message"]


def test_import_requires_exactly_one_format(data_client):
    r = data_client.post(
        "/api/v1/data/import",
        json={
            "instrument_symbol": "TESTCO",
            "csv_text": SYNTHETIC_CSV,
            "json_text": "[]",
        },
    )
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"
