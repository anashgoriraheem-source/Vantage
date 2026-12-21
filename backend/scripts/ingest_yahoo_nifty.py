"""Fetch recent ^NSEI daily history via the Yahoo connector into the LOCAL dev DB.

Prerequisites (from backend/):  python -m alembic upgrade head
Data licence: Yahoo terms restrict redistribution — the database file stays
local (gitignored); never commit fetched datasets. Re-running is idempotent.

Usage: .venv\\Scripts\\python.exe scripts/ingest_yahoo_nifty.py [days_back]
"""

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import func, select  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.data_engine.ingestion import IngestionService  # noqa: E402
from app.data_engine.providers.registry import build_provider_registry  # noqa: E402
from app.database.session import make_engine, make_session_factory  # noqa: E402
from app.models.market_data import DataQualityIssue, HistoricalPrice  # noqa: E402


def main() -> int:
    days_back = int(sys.argv[1]) if len(sys.argv) > 1 else 90
    settings = Settings()
    if "yahoo" not in [p.lower() for p in settings.ENABLED_DATA_PROVIDERS]:
        print("yahoo provider disabled by ENABLED_DATA_PROVIDERS — aborting")
        return 2
    engine = make_engine(settings.DATABASE_URL)
    factory = make_session_factory(engine)
    registry = build_provider_registry(settings)
    service = IngestionService(factory, registry, settings)
    today = datetime.now(UTC).date()
    job = service.create_and_execute_provider_job(
        {
            "provider_id": "yahoo",
            "provider_symbol": "^NSEI",
            "instrument_symbol": "NIFTY 50",
            "exchange_code": "NSE",
            "instrument_type": "INDEX",
            "currency": "INR",
            "instrument_name": "NIFTY 50",
            "start_date": (today - timedelta(days=days_back)).isoformat(),
            "end_date": today.isoformat(),
        }
    )
    print(f"job={job.id} status={job.status}")
    print(f"result={job.result_json}")
    if job.error_message:
        print(f"error={job.error_message}")
    with factory() as session:
        for layer in ("RAW", "STANDARDIZED"):
            count = session.scalar(
                select(func.count())
                .select_from(HistoricalPrice)
                .where(HistoricalPrice.layer == layer)
            )
            print(f"{layer}: {count}")
        issues = session.scalar(select(func.count()).select_from(DataQualityIssue))
        print(f"quality_issues: {issues}")
        latest = session.scalar(
            select(func.max(HistoricalPrice.trading_date)).where(
                HistoricalPrice.layer == "STANDARDIZED"
            )
        )
        print(f"latest_standardized_date: {latest}")
    engine.dispose()
    return 0 if job.status == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
