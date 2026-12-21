"""Shared intelligence data types (provider-independent PriceBar)."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class PriceBar:
    trading_date: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    adj_close: Decimal | None = None
    volume: int | None = None
    currency: str = "INR"
    provider_id: str = ""
    quality_flag: str = "VALID"
    adjustment_status: str = "UNADJUSTED"

    @property
    def price(self) -> Decimal:
        """Analysis price: adjusted close when provider supplied it, else close."""
        return self.adj_close if self.adj_close is not None else self.close


@dataclass(frozen=True)
class InstrumentRef:
    id: str
    primary_symbol: str
    exchange_code: str
    instrument_type: str
    currency: str
    sector: str | None = None
    name: str | None = None
