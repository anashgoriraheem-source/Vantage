"""ORM models. Importing this package registers all tables on Base.metadata."""

from app.models.base import Base, BaseModel
from app.models.intelligence import AnalysisRun
from app.models.market_data import (
    CorporateAction,
    DataIngestionJob,
    DataProviderRecord,
    DataQualityIssue,
    DatasetMetadata,
    Exchange,
    FinancialInstrument,
    HistoricalPrice,
    IndexConstituent,
    InstrumentIdentifier,
    InstrumentSymbolHistory,
    MarketIndex,
    TradingCalendarDay,
)
from app.models.quantitative import QuantRun

__all__ = [
    "AnalysisRun",
    "QuantRun",
    "Base",
    "BaseModel",
    "CorporateAction",
    "DataIngestionJob",
    "DataProviderRecord",
    "DataQualityIssue",
    "DatasetMetadata",
    "Exchange",
    "FinancialInstrument",
    "HistoricalPrice",
    "IndexConstituent",
    "InstrumentIdentifier",
    "InstrumentSymbolHistory",
    "MarketIndex",
    "TradingCalendarDay",
]
