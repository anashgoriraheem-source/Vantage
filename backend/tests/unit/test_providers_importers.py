"""Provider registry / connector / importer tests. Network fully mocked."""

from datetime import date

import httpx
import pytest

from app.core.config import Settings
from app.data_engine.importers import parse_csv_text, parse_json_text, parse_parquet_bytes
from app.data_engine.providers.base import (
    ProviderUnavailableError,
    UnsupportedProviderOperation,
)
from app.data_engine.providers.official import NseOfficialProvider
from app.data_engine.providers.registry import build_provider_registry
from app.data_engine.providers.yahoo import YahooFinanceProvider
from app.domain.data import PriceRecord

SYNTHETIC_CSV = """date,open,high,low,close,volume,adj_close
2026-01-05,100,110,90,105,1000,105
2026-01-06,105,115,95,120,1500,120
bad-date,1,1,1,1,10,
2026-01-07,120,130,110,125,-5,
"""


def test_registry_priority_and_enabled():
    reg = build_provider_registry(
        Settings(_env_file=None, ENABLED_DATA_PROVIDERS=["manual_import"])
    )
    ids = [p.provider_id for p in reg.list_all()]
    assert ids[0] == "nse_official"  # priority 10 first
    assert reg.is_enabled("manual_import") is True
    assert reg.is_enabled("yahoo") is False
    assert reg.is_enabled("nse_official") is False
    report = {h.provider_id: h.status for h in reg.health_report()}
    assert report["nse_official"] == "unavailable"


def test_manual_import_fetch_is_honest_unsupported():
    reg = build_provider_registry(Settings(_env_file=None))
    with pytest.raises(UnsupportedProviderOperation):
        reg.get("manual_import").fetch_historical_daily("X", date(2026, 1, 1), date(2026, 1, 2))


def test_official_provider_never_fakes_success():
    provider = NseOfficialProvider()
    assert provider.health().status == "unavailable"
    with pytest.raises(ProviderUnavailableError):
        provider.fetch_historical_daily("^NSEI", date(2026, 1, 1), date(2026, 1, 2))


def _yahoo_payload() -> dict:
    return {
        "chart": {
            "error": None,
            "result": [
                {
                    "meta": {
                        "currency": "INR",
                        "exchangeName": "NSI",
                        "exchangeTimezoneName": "Asia/Kolkata",
                    },
                    "timestamp": [1767579000, 1767665400],
                    "indicators": {
                        "quote": [
                            {
                                "open": [100.0, 105.0],
                                "high": [110.0, 115.0],
                                "low": [90.0, 95.0],
                                "close": [105.0, 120.0],
                                "volume": [1000, 1500],
                            }
                        ],
                        "adjclose": [{"adjclose": [105.0, 120.0]}],
                    },
                }
            ],
        }
    }


def test_yahoo_connector_parses_mocked_response():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_yahoo_payload())

    provider = YahooFinanceProvider(transport=httpx.MockTransport(handler))
    records = provider.fetch_historical_daily("^NSEI", date(2026, 1, 5), date(2026, 1, 7))
    assert len(records) == 2
    assert all(isinstance(r, PriceRecord) for r in records)
    assert records[0].close.__class__.__name__ == "Decimal"
    assert provider.health().status == "available"


def test_yahoo_http_error_is_unavailable_not_fake():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={})

    provider = YahooFinanceProvider(transport=httpx.MockTransport(handler))
    with pytest.raises(ProviderUnavailableError):
        provider.fetch_historical_daily("^NSEI", date(2026, 1, 5), date(2026, 1, 7))
    assert provider.health().status == "unavailable"


def test_csv_importer_synthetic():
    result = parse_csv_text(SYNTHETIC_CSV, {"symbol": "TEST", "currency": "INR"})
    assert result.total_rows == 4
    assert len(result.records) == 3
    assert len(result.errors) == 1  # bad-date row


def test_json_importer_synthetic():
    text = '[{"date":"2026-01-05","open":100,"high":110,"low":90,"close":105,"volume":10}]'
    result = parse_json_text(text, {"symbol": "TEST", "currency": "INR"})
    assert len(result.records) == 1 and result.errors == []


def test_parquet_importer_reports_unavailable_or_invalid_clearly():
    # On machines where pyarrow loads, invalid bytes error; where the platform
    # blocks pyarrow's DLL, a clear unavailable error is returned. Either way
    # the importer must report, not crash.
    result = parse_parquet_bytes(b"not-a-parquet-file", {"symbol": "TEST"})
    assert result.records == []
    assert result.errors
