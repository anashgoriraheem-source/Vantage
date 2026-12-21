"""Manual/local import provider: data comes from user-supplied files only.

This connector has no network fetch; ingestion flows through
`app.data_engine.importers` (CSV/JSON/Parquet) with provider_id=manual_import.
"""

from datetime import date

from app.data_engine.providers.base import (
    BaseProvider,
    Capability,
    ProviderHealth,
    UnsupportedProviderOperation,
)
from app.domain.data import PriceRecord


class ManualImportProvider(BaseProvider):
    provider_id = "manual_import"
    display_name = "Manual / local file import"
    source_type = "MANUAL_IMPORT"
    priority = 30
    capabilities = frozenset({Capability.HISTORICAL_PRICES})
    limitations = (
        "No network fetching; user supplies legally obtained files via /data/import.",
        "Data quality depends entirely on the supplied file.",
    )

    def health(self) -> ProviderHealth:
        return ProviderHealth(
            self.provider_id,
            "available",
            "local import path ready (CSV/JSON; Parquet needs pyarrow importable)",
        )

    def fetch_historical_daily(
        self, provider_symbol: str, start: date, end: date
    ) -> list[PriceRecord]:
        raise UnsupportedProviderOperation(
            self.provider_id,
            "fetch_historical_daily",
            "use POST /api/v1/data/import with file content instead",
        )
