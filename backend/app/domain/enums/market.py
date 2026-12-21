"""Shared financial-domain enumerations (Phase 1 foundation only).

These are stable identifiers/conventions for later phases. No market-data
fetching or calculations are implemented in Phase 1.
"""

from enum import StrEnum


class Market(StrEnum):
    NSE = "NSE"
    BSE = "BSE"
    INTERNATIONAL = "INTERNATIONAL"


class InstrumentCategory(StrEnum):
    EQUITY = "EQUITY"
    INDEX = "INDEX"
    ETF = "ETF"
    MUTUAL_FUND = "MUTUAL_FUND"
    BOND = "BOND"
    COMMODITY = "COMMODITY"
    CURRENCY = "CURRENCY"
    DERIVATIVE = "DERIVATIVE"


class MarketStatus(StrEnum):
    PRE_OPEN = "PRE_OPEN"
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    HOLIDAY = "HOLIDAY"
    UNKNOWN = "UNKNOWN"


class CurrencyCode(StrEnum):
    INR = "INR"
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    JPY = "JPY"
