"""Provider-independent data-transfer objects for the data engine."""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal


@dataclass(frozen=True)
class PriceRecord:
    """One provider-reported daily OHLCV observation (original values)."""

    provider_symbol: str
    trading_date: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    currency: str
    adj_close: Decimal | None = None
    volume: int | None = None
    timestamp: datetime | None = None
    exchange: str | None = None

    def raw_payload(self) -> dict:
        return {
            "provider_symbol": self.provider_symbol,
            "trading_date": self.trading_date.isoformat(),
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "open": str(self.open),
            "high": str(self.high),
            "low": str(self.low),
            "close": str(self.close),
            "adj_close": str(self.adj_close) if self.adj_close is not None else None,
            "volume": self.volume,
            "currency": self.currency,
            "exchange": self.exchange,
        }


@dataclass(frozen=True)
class ProviderInstrumentMeta:
    provider_symbol: str
    name: str | None = None
    exchange: str | None = None
    currency: str | None = None
    instrument_type: str | None = None


@dataclass(frozen=True)
class CorporateActionRecord:
    provider_symbol: str
    action_type: str
    ex_date: date
    record_date: date | None = None
    ratio: Decimal | None = None
    amount: Decimal | None = None
    currency: str | None = None
    details: dict = field(default_factory=dict)


@dataclass(frozen=True)
class CalendarDayRecord:
    exchange_code: str
    day_date: date
    is_trading_day: bool
    timezone: str
    source: str = "weekday_estimate"
    calendar_version: str = "estimated-weekday-1"
    estimated: bool = True
