"""Reference-data seeding: exchanges, headline indices, provider rows.

Index/provider rows are identifiers only — no market values are seeded.
Only NIFTY 50's Yahoo symbol (^NSEI) was verified live (2026-12-21); other
provider_symbol fields are left null rather than guessed.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.logging import get_logger
from app.data_engine.calendar import EXCHANGE_TIMEZONES
from app.data_engine.providers.registry import ProviderRegistry
from app.models.market_data import DataProviderRecord, MarketIndex
from app.repositories.market_data import ensure_exchange

logger = get_logger(__name__)

EXCHANGES = [
    ("NSE", "National Stock Exchange of India"),
    ("BSE", "BSE India"),
    ("XNYS", "New York Stock Exchange"),
    ("XLON", "London Stock Exchange"),
]

INDICES = [
    ("NSE", "NIFTY 50", "NIFTY 50", "INR", "^NSEI"),
    ("NSE", "NIFTY 100", "NIFTY 100", "INR", None),
    ("NSE", "NIFTY 200", "NIFTY 200", "INR", None),
    ("NSE", "NIFTY 500", "NIFTY 500", "INR", None),
    ("NSE", "BANK NIFTY", "NIFTY Bank", "INR", None),
    ("BSE", "SENSEX", "BSE Sensex", "INR", None),
]


def seed_reference_data(session_factory: sessionmaker[Session], registry: ProviderRegistry) -> None:
    with session_factory() as session:
        for code, name in EXCHANGES:
            ensure_exchange(session, code, name=name, timezone=EXCHANGE_TIMEZONES.get(code, "UTC"))
        session.flush()
        for exchange_code, code, name, currency, provider_symbol in INDICES:
            existing = session.scalar(
                select(MarketIndex).where(
                    MarketIndex.exchange_code == exchange_code, MarketIndex.code == code
                )
            )
            if existing is None:
                session.add(
                    MarketIndex(
                        exchange_code=exchange_code,
                        code=code,
                        name=name,
                        currency=currency,
                        provider_symbol=provider_symbol,
                    )
                )
        for provider in registry.list_all():
            existing_provider = session.scalar(
                select(DataProviderRecord).where(
                    DataProviderRecord.provider_id == provider.provider_id
                )
            )
            capabilities = sorted(str(c) for c in provider.capabilities)
            if existing_provider is None:
                session.add(
                    DataProviderRecord(
                        provider_id=provider.provider_id,
                        name=provider.display_name,
                        source_type=provider.source_type,
                        priority=provider.priority,
                        enabled=registry.is_enabled(provider.provider_id),
                        capabilities_json=capabilities,
                    )
                )
            else:
                existing_provider.enabled = registry.is_enabled(provider.provider_id)
                existing_provider.capabilities_json = capabilities
        session.commit()
        logger.info("Reference data seeded (exchanges, indices, providers)")
