from app.core.config import Settings
from app.domain.enums.market import CurrencyCode, InstrumentCategory, Market, MarketStatus
from app.schemas.health import HealthResponse
from app.services.system_service import SystemService
from app.utils.time_utils import utc_now_iso


def test_domain_enums():
    assert Market.NSE.value == "NSE"
    assert InstrumentCategory.INDEX.value == "INDEX"
    assert MarketStatus.UNKNOWN.value == "UNKNOWN"
    assert CurrencyCode.INR.value == "INR"
    assert {m.value for m in Market} == {"NSE", "BSE", "INTERNATIONAL"}


class _FakeChecker:
    def __init__(self, result: bool) -> None:
        self.result = result

    def check(self) -> bool:
        return self.result


def test_service_health_and_version():
    svc = SystemService.create(Settings(_env_file=None, APP_ENV="test"), _FakeChecker(True))
    h = svc.health()
    assert isinstance(h, HealthResponse)
    assert h.status == "ok" and h.application == "VANTAGE API"
    v = svc.version()
    assert v.api_version == "v1" and v.version == "1.0.0"


def test_service_status_reflects_checker():
    svc = SystemService.create(Settings(_env_file=None, APP_ENV="test"), _FakeChecker(False))
    st = svc.status()
    assert st.database.connected is False
    assert st.database.status == "down"
    assert st.uptime_seconds >= 0.0


def test_capabilities_honest_about_future_ml():
    svc = SystemService.create(Settings(_env_file=None, APP_ENV="test"), _FakeChecker(True))
    caps = {c.name: c.status for c in svc.capabilities().capabilities}
    assert caps["backend_infrastructure"] == "implemented"
    assert caps["database"] == "implemented"
    assert caps["predictive_analytics"] == "planned"
    # Phase 2 implemented the data engine (local import + Yahoo connector).
    assert caps["market_data"] == "implemented"


def test_utc_iso_has_z_suffix():
    assert utc_now_iso().endswith("Z")
