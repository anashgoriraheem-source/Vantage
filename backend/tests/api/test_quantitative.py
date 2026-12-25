"""Phase 4 API tests on SYNTHETIC seeded series (labelled test fixtures)."""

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

START = date(2026, 1, 5)


def trading_days(n):
    days, cur = [], START
    while len(days) < n:
        if cur.weekday() < 5:
            days.append(cur)
        cur += timedelta(days=1)
    return days


@pytest.fixture()
def quant_client(tmp_path):
    url = f"sqlite:///{(tmp_path / 'quant.db').as_posix()}"
    engine = make_engine(url)
    Base.metadata.create_all(engine)
    settings = Settings(
        _env_file=None, APP_ENV="test", DATABASE_URL=url, ENABLED_DATA_PROVIDERS=["manual_import"]
    )
    app = create_app(settings)
    factory = make_session_factory(engine)
    now = datetime.now(UTC)
    days = trading_days(130)
    ids = {}
    # BENCH: varying daily returns; ALT: exactly 2x BENCH returns/day
    # (compounded, so beta=2 and correlation=1 up to storage rounding);
    # SHORTY: 4 bars.
    import math as _math

    bench_returns = [0.001 * (1 + 0.3 * _math.sin(i * 0.7)) for i in range(130)]
    series_specs = {
        "BENCH": (100.0, bench_returns, 130),
        "ALT": (100.0, [2 * r for r in bench_returns], 130),
        "SHORTY": (50.0, bench_returns[:4], 4),
    }
    with factory() as session:
        ensure_exchange(session, "NSE", name="NSE", timezone="Asia/Kolkata")
        for symbol, (start_price, daily_returns, count) in series_specs.items():
            inst = FinancialInstrument(
                exchange_code="NSE",
                primary_symbol=symbol,
                name=symbol,
                instrument_type="INDEX" if symbol == "BENCH" else "EQUITY",
                currency="INR",
            )
            session.add(inst)
            session.flush()
            ids[symbol] = str(inst.id)
            price = start_price
            for i, d in enumerate(days[:count]):
                growth = daily_returns[i] if i < len(daily_returns) else 0.0
                if i > 0:
                    price *= 1 + growth
                open_ = price / (1 + growth) if i > 0 else price
                session.add(
                    HistoricalPrice(
                        instrument_id=inst.id,
                        provider_id="synthetic_test",
                        provider_symbol=symbol,
                        trading_date=d,
                        open=Decimal(str(open_)),
                        high=Decimal(str(max(open_, price) * 1.01)),
                        low=Decimal(str(min(open_, price) * 0.99)),
                        close=Decimal(str(price)),
                        volume=1000 + i,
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


def test_single_instrument_endpoints(quant_client):
    alt = quant_client.ids["ALT"]
    for name in (
        "returns",
        "cumulative-performance",
        "annualized-performance",
        "volatility",
        "drawdown",
        "risk-metrics",
        "statistics",
        "distribution",
        "time-series",
    ):
        r = quant_client.get(f"/api/v1/quantitative/instruments/{alt}/{name}")
        assert r.status_code == 200, (name, r.text)
        body = r.json()
        assert body["metric"]
        assert body["period"]["start"] and body["sample_count"] > 0
        assert body["methodology"] == "quant-1.0"


def test_benchmark_endpoints(quant_client):
    alt, bench = quant_client.ids["ALT"], quant_client.ids["BENCH"]
    for name in ("benchmark-analysis", "beta-alpha", "tracking-error"):
        r = quant_client.get(
            f"/api/v1/quantitative/instruments/{alt}/{name}",
            params={"benchmark_id": bench},
        )
        assert r.status_code == 200, (name, r.text)
    ba = quant_client.get(
        f"/api/v1/quantitative/instruments/{alt}/beta-alpha",
        params={"benchmark_id": bench},
    ).json()
    # ALT returns are exactly 2x bench returns/day before storage rounding
    assert ba["result"]["beta"] == pytest.approx(2.0, abs=5e-3)


def test_matrix_compare_rank_endpoints(quant_client):
    ids = quant_client.ids
    payload = {"instrument_ids": [ids["BENCH"], ids["ALT"]]}
    corr = quant_client.post("/api/v1/quantitative/correlation-matrix", json=payload)
    assert corr.status_code == 200, corr.text
    assert corr.json()["result"]["pearson"]["BENCH"]["ALT"] == pytest.approx(1.0, abs=0.01)

    common = quant_client.post(
        "/api/v1/quantitative/covariance-matrix", json={**payload, "common_only": True}
    )
    assert common.json()["result"]["common_observations"] > 100

    compare = quant_client.post(
        "/api/v1/quantitative/compare",
        json={
            "instrument_ids": [ids["BENCH"], ids["ALT"]],
            "benchmark_instrument_id": ids["BENCH"],
        },
    )
    assert compare.status_code == 200, compare.text
    assert compare.json()["calculation_id"]  # persisted POST

    rank = quant_client.post(
        "/api/v1/quantitative/rank",
        json={
            "instrument_ids": [ids["BENCH"], ids["ALT"]],
            "primary_metric": "annualized_return",
        },
    )
    assert rank.status_code == 200, rank.text
    assert rank.json()["result"]["rows"][0]["label"] == "ALT"


def test_portfolio_endpoints_and_weight_validation(quant_client):
    ids = quant_client.ids
    ok = quant_client.post(
        "/api/v1/quantitative/portfolio/analyze",
        json={
            "weights": {ids["BENCH"]: 0.5, ids["ALT"]: 0.5},
            "benchmark_instrument_id": ids["BENCH"],
        },
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["result"]["weight_validation"]["sum"] == pytest.approx(1.0)

    bad_sum = quant_client.post(
        "/api/v1/quantitative/portfolio/analyze",
        json={
            "weights": {ids["BENCH"]: 0.5, ids["ALT"]: 0.4},
        },
    )
    assert bad_sum.status_code == 422
    assert bad_sum.json()["error"]["code"] == "VALIDATION_ERROR"

    negative = quant_client.post(
        "/api/v1/quantitative/portfolio/backtest",
        json={
            "weights": {ids["BENCH"]: 1.2, ids["ALT"]: -0.2},
        },
    )
    assert negative.status_code == 422

    via_get = quant_client.get(
        "/api/v1/quantitative/portfolio/metrics",
        params={"instrument_ids": f"{ids['BENCH']},{ids['ALT']}", "weights": "0.5,0.5"},
    )
    assert via_get.status_code == 200, via_get.text


def test_catalog_configuration_and_errors(quant_client):
    catalog = quant_client.get("/api/v1/quantitative/metrics/catalog")
    assert catalog.status_code == 200
    names = {m["name"] for m in catalog.json()}
    assert {"sharpe_ratio", "beta", "calmar_ratio"} <= names

    config = quant_client.get("/api/v1/quantitative/configuration")
    assert config.json()["trading_days_per_year"] == 252

    shorty = quant_client.ids["SHORTY"]
    r = quant_client.get(f"/api/v1/quantitative/instruments/{shorty}/returns")
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "INSUFFICIENT_DATA"

    missing = quant_client.get(
        "/api/v1/quantitative/instruments/00000000-0000-0000-0000-000000000000/returns"
    )
    assert missing.status_code == 404

    bad_rank = quant_client.post(
        "/api/v1/quantitative/rank",
        json={
            "instrument_ids": [quant_client.ids["BENCH"]],
            "primary_metric": "nope",
        },
    )
    assert bad_rank.status_code == 422
