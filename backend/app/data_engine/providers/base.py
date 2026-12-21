"""Unified provider interface. Unsupported operations raise, never fake success."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Literal

from app.domain.data import (
    CalendarDayRecord,
    CorporateActionRecord,
    PriceRecord,
    ProviderInstrumentMeta,
)

HealthStatus = Literal["available", "unavailable", "degraded"]


class Capability(StrEnum):
    HISTORICAL_PRICES = "HISTORICAL_PRICES"
    CURRENT_QUOTE = "CURRENT_QUOTE"
    INSTRUMENT_METADATA = "INSTRUMENT_METADATA"
    INDEX_DATA = "INDEX_DATA"
    CORPORATE_ACTIONS = "CORPORATE_ACTIONS"
    TRADING_CALENDAR = "TRADING_CALENDAR"
    FUNDAMENTALS = "FUNDAMENTALS"


class ProviderUnavailableError(RuntimeError):
    def __init__(self, provider_id: str, message: str) -> None:
        self.provider_id = provider_id
        super().__init__(f"[{provider_id}] {message}")


class UnsupportedProviderOperation(ProviderUnavailableError):
    def __init__(self, provider_id: str, operation: str, detail: str = "") -> None:
        msg = f"operation {operation} is not supported"
        if detail:
            msg = f"{msg}: {detail}"
        super().__init__(provider_id, msg)
        self.operation = operation


@dataclass(frozen=True)
class ProviderHealth:
    provider_id: str
    status: HealthStatus
    detail: str = ""


class BaseProvider(ABC):
    provider_id: str = "base"
    display_name: str = "Base provider"
    source_type: str = "OTHER"
    priority: int = 100
    capabilities: frozenset[Capability] = frozenset()
    limitations: tuple[str, ...] = ()

    def health(self) -> ProviderHealth:
        return ProviderHealth(self.provider_id, "available", "connector configured")

    def supports(self, capability: Capability) -> bool:
        return capability in self.capabilities

    @abstractmethod
    def fetch_historical_daily(
        self, provider_symbol: str, start: date, end: date
    ) -> list[PriceRecord]:
        """Fetch daily OHLCV for [start, end] inclusive."""
        raise UnsupportedProviderOperation(
            self.provider_id, "fetch_historical_daily", "not implemented by connector"
        )

    def fetch_instrument_meta(self, provider_symbol: str) -> ProviderInstrumentMeta:
        raise UnsupportedProviderOperation(
            self.provider_id, "fetch_instrument_meta", "metadata not available"
        )

    def fetch_corporate_actions(
        self, provider_symbol: str, start: date, end: date
    ) -> list[CorporateActionRecord]:
        raise UnsupportedProviderOperation(
            self.provider_id, "fetch_corporate_actions", "not available from this provider"
        )

    def fetch_calendar(self, exchange_code: str, start: date, end: date) -> list[CalendarDayRecord]:
        raise UnsupportedProviderOperation(
            self.provider_id, "fetch_calendar", "official calendar not available"
        )

    def fetch_current_quote(self, provider_symbol: str) -> PriceRecord:
        raise UnsupportedProviderOperation(
            self.provider_id, "fetch_current_quote", "real-time quotes not available"
        )
