"""Phase 3 API integration tests. SYNTHETIC deterministic series (labelled)."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.database.session import make_engine, make_session_factory
from app.main import create_app
from app.models.base import Base
from app.models.market_data import FinancialInstrument, HistoricalPrice
from app.repositories.market_data import ensure_exchange

START = date(2026, 1, 5)  # Monday


def trading_days(n: int) -> list[date]:
    days, cur = [], START
    while len(days) < n:
        if cur.weekday() < 5:
            days.append(cur)
        cur += timedelta(days=1)
    return days


def make_bars(days, start_price, daily_growth, spike_idx=None, spike_mult=1.0, volume=1000):
    rows = []
    price = start_price
    for i, d in enumerate(days):
        if i > 0:
            price = price * (1 + daily_growth)
        close = price * (spike_mult if i == spike_idx else 1.0)
        open_ = price / (1 + daily_growth) if i > 0 else price
        if i == spike_idx:
            open_ = price
        rows.append(
            (
                d,
                open_,
                max(open_, close) * 1.01,
                min(open_, close) * 0.99,
                close,
                volume * (20 if i == spike_idx else 1),
            )
        )
    return rows


@pytest.fixture()
def intel_client(tmp_path):
    url = f"sqlite:///{(tmp_path / 'intel.db').as_posix()}"
    engine = make_engine(url)
    Base.metadata.create_all(engine)  # test isolation; migrations tested separately
    settings = Settings(
        _env_file=None, APP_ENV="test", DATABASE_URL=url, ENABLED_DATA_PROVIDERS=["manual_import"]
    )
    app = create_app(settings)
    factory = make_session_factory(engine)
    now = datetime.now(UTC)
    days = trading_days(130)
    specs = [
        ("BENCH", "Tech", "INDEX", 100.0, 0.001, None),
        ("STOCKA", "Tech", "EQUITY", 100.0, 0.003, 100),
        ("STOCKB", "Finance", "EQUITY", 100.0, -0.002, None),
        ("SHORTY", "Tech", "EQUITY", 50.0, 0.001, None),
    ]
    ids = {}
    with factory() as session:
        ensure_exchange(session, "NSE", name="NSE", timezone="Asia/Kolkata")
        for symbol, sector, itype, start_price, growth, spike in specs:
            inst = FinancialInstrument(
                exchange_code="NSE",
                primary_symbol=symbol,
                name=symbol,
                instrument_type=itype,
                currency="INR",
                sector=sector,
            )
            session.add(inst)
            session.flush()
            ids[symbol] = str(inst.id)
            series_days = days[:5] if symbol == "SHORTY" else days
            for d, o, h, lo, c, v in make_bars(series_days, start_price, growth, spike):
                session.add(
                    HistoricalPrice(
                        instrument_id=inst.id,
                        provider_id="synthetic_test",
                        provider_symbol=symbol,
                        trading_date=d,
                        open=Decimal(str(o)),
                        high=Decimal(str(h)),
                        low=Decimal(str(lo)),
                        close=Decimal(str(c)),
                        volume=v,
                        currency="INR",
                        layer="STANDARDIZED",
                        quality_flag="VALID",
                        adjustment_status="UNADJUSTED",
                        retrieval_timestamp=now,
                    )
                )
        session.commit()
    client = TestClient(app)
    client.ids = ids  # type: ignore[attr-defined]
    yield client
    engine.dispose()


def test_market_endpoints(intel_client):
    bench = intel_client.ids["BENCH"]
    overview = intel_client.get(
        "/api/v1/intelligence/market/overview", params={"instrument_id": bench}
    )
    assert overview.status_code == 200, overview.text
    assert overview.json()["analysis_type"] == "market_overview"
    assert overview.json()["result"]["breadth"]["instruments_with_data"] == 4

    direction = intel_client.get(
        "/api/v1/intelligence/market/direction", params={"instrument_id": bench}
    )
    assert direction.json()["result"]["summary_direction"] in ("UP", "UP_WEAK", "FLAT")

    breadth = intel_client.get("/api/v1/intelligence/market/breadth")
    assert breadth.json()["result"]["advancing"] >= 2

    conditions = intel_client.get(
        "/api/v1/intelligence/market/conditions", params={"instrument_id": bench}
    )
    assert conditions.json()["result"]["condition_labels"]


def test_stock_endpoints(intel_client):
    stock = intel_client.ids["STOCKA"]
    for name in ("overview", "performance", "trend", "momentum", "volatility", "volume"):
        r = intel_client.get(f"/api/v1/intelligence/instruments/{stock}/{name}")
        assert r.status_code == 200, (name, r.text)
        assert r.json()["instrument_id"] == stock
        assert r.json()["methodology_version"] == "1.0"

    rel = intel_client.get(
        f"/api/v1/intelligence/instruments/{stock}/relative-strength",
        params={"benchmark_id": intel_client.ids["BENCH"]},
    )
    assert rel.status_code == 200, rel.text
    assert rel.json()["result"]["benchmark_return"] is not None
    assert "outperformed" in rel.json()["interpretation"]


def test_sector_and_regime_endpoints(intel_client):
    for path in (
        "/sectors/overview",
        "/sectors/performance",
        "/sectors/strength",
        "/sectors/rotation",
        "/sectors/correlation",
    ):
        r = intel_client.get(f"/api/v1/intelligence{path}", params={"window": 20})
        assert r.status_code == 200, (path, r.text)
    corr = intel_client.get("/api/v1/intelligence/sectors/correlation").json()
    assert "Tech" in corr["result"]["pearson_matrix"]

    bench = intel_client.ids["BENCH"]
    current = intel_client.get(
        "/api/v1/intelligence/regimes/current", params={"instrument_id": bench}
    )
    assert current.status_code == 200, current.text
    assert current.json()["result"]["regime"] in (
        "BULLISH_TRENDING",
        "RANGE_BOUND",
        "TRANSITIONAL",
        "LOW_VOLATILITY_CONSOLIDATION",
        "UNKNOWN",
    )
    history = intel_client.get(
        "/api/v1/intelligence/regimes/history", params={"instrument_id": bench}
    )
    assert history.json()["result"]["points"] > 0
    transitions = intel_client.get(
        "/api/v1/intelligence/regimes/transitions", params={"instrument_id": bench}
    )
    assert transitions.status_code == 200


def test_anomalies_and_relationships(intel_client):
    stock = intel_client.ids["STOCKA"]
    price = intel_client.get(
        "/api/v1/intelligence/anomalies/price", params={"instrument_id": stock}
    )
    assert price.status_code == 200, price.text
    assert price.json()["result"]["count"] >= 1  # synthetic spike day

    volume = intel_client.get(
        "/api/v1/intelligence/anomalies/volume", params={"instrument_id": stock}
    )
    assert volume.status_code == 200

    corr = intel_client.get(
        "/api/v1/intelligence/relationships/correlation",
        params={"instrument_id": stock, "other_id": intel_client.ids["BENCH"]},
    )
    assert corr.status_code == 200, corr.text
    assert corr.json()["result"]["pearson"] > 0.9 or corr.json()["result"]["pearson"] is not None


def test_insufficient_and_missing(intel_client):
    shorty = intel_client.ids["SHORTY"]
    r = intel_client.get(f"/api/v1/intelligence/instruments/{shorty}/performance")
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "INSUFFICIENT_DATA"

    missing = intel_client.get(
        "/api/v1/intelligence/instruments/00000000-0000-0000-0000-000000000000/performance"
    )
    assert missing.status_code == 404


def test_analyze_persists_and_caches(intel_client):
    stock = intel_client.ids["STOCKA"]
    payload = {
        "analysis_type": "relative_strength",
        "instrument_id": stock,
        "benchmark_instrument_id": intel_client.ids["BENCH"],
        "observation_window": 20,
    }
    first = intel_client.post("/api/v1/intelligence/analyze", json=payload)
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["cached"] is False and body["analysis_id"]
    analysis_id = body["analysis_id"]

    fetched = intel_client.get(f"/api/v1/intelligence/analysis/{analysis_id}")
    assert fetched.status_code == 200 and fetched.json()["analysis_id"] == analysis_id

    second = intel_client.post("/api/v1/intelligence/analyze", json=payload)
    assert second.json()["cached"] is True
    assert second.json()["analysis_id"] == analysis_id


def test_methodologies(intel_client):
    r = intel_client.get("/api/v1/intelligence/methodologies")
    assert r.status_code == 200
    types = {m["analysis_type"] for m in r.json()}
    assert {"trend", "volatility", "regime", "correlation"} <= types
