"""Official exchange providers (NSE/BSE) — designed integration, NOT operational.

NSE was unreachable from the research environment on 2026-12-21 and official
bulk-history access is licence/registration gated. Per directive we do NOT
scrape, bypass access controls, or fake success: these connectors report
`unavailable` with the exact blocker until an authorised channel is arranged.
"""

from datetime import date

from app.data_engine.providers.base import (
    BaseProvider,
    Capability,
    ProviderHealth,
    ProviderUnavailableError,
)
from app.domain.data import PriceRecord


class OfficialExchangeProvider(BaseProvider):
    """Base for NSE/BSE official sources (disabled until authorised access)."""

    capabilities = frozenset({Capability.HISTORICAL_PRICES, Capability.INDEX_DATA})
    _blocker = "official authorised bulk-history channel not arranged"

    def health(self) -> ProviderHealth:
        return ProviderHealth(
            self.provider_id, "unavailable", f"{self.display_name}: {self._blocker}"
        )

    def fetch_historical_daily(
        self, provider_symbol: str, start: date, end: date
    ) -> list[PriceRecord]:
        raise ProviderUnavailableError(
            self.provider_id,
            f"{self._blocker}; use manual_import with legally obtained exchange files",
        )


class NseOfficialProvider(OfficialExchangeProvider):
    provider_id = "nse_official"
    display_name = "NSE official"
    source_type = "EXCHANGE"
    priority = 10
    _blocker = (
        "nseindia.com unreachable from research environment 2026-12-21 "
        "(curl 000 / fetch timeout) and bulk history is licence-gated"
    )
    limitations = (
        "Requires authorised/licensed channel; no stealth scraping implemented.",
        "Index/data redistribution restricted without licence.",
    )


class BseOfficialProvider(OfficialExchangeProvider):
    provider_id = "bse_official"
    display_name = "BSE official"
    source_type = "EXCHANGE"
    priority = 11
    _blocker = (
        "authorised bulk-history channel not arranged (site reachable, integration not built)"
    )
    limitations = (
        "Requires authorised/licensed channel; no stealth scraping implemented.",
        "Index/data redistribution restricted without licence.",
    )
