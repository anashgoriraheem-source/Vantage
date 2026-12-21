"""Phase 02 data access for intelligence calculations (no fabricated fallback)."""

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.intelligence.core.types import InstrumentRef, PriceBar
from app.models.intelligence import AnalysisRun
from app.models.market_data import FinancialInstrument, HistoricalPrice


def _ref(row: FinancialInstrument) -> InstrumentRef:
    return InstrumentRef(
        id=str(row.id),
        primary_symbol=row.primary_symbol,
        exchange_code=row.exchange_code,
        instrument_type=row.instrument_type,
        currency=row.currency,
        sector=row.sector,
        name=row.name,
    )


def get_instrument(session: Session, instrument_id: uuid.UUID) -> InstrumentRef | None:
    row = session.get(FinancialInstrument, instrument_id)
    return _ref(row) if row else None


def load_bars(
    session: Session,
    instrument_id: uuid.UUID,
    *,
    provider_id: str | None = None,
    as_of: date | None = None,
    tail_limit: int | None = None,
) -> list[PriceBar]:
    """STANDARDIZED bars ascending. tail_limit loads only the recent tail."""
    conditions = [
        HistoricalPrice.instrument_id == instrument_id,
        HistoricalPrice.layer == "STANDARDIZED",
    ]
    if provider_id:
        conditions.append(HistoricalPrice.provider_id == provider_id)
    if as_of:
        conditions.append(HistoricalPrice.trading_date <= as_of)
    stmt = select(HistoricalPrice).where(*conditions).order_by(HistoricalPrice.trading_date.desc())
    if tail_limit:
        stmt = stmt.limit(tail_limit)
    rows = list(session.scalars(stmt).all())
    rows.reverse()
    return [
        PriceBar(
            trading_date=r.trading_date,
            open=r.open,
            high=r.high,
            low=r.low,
            close=r.close,
            adj_close=r.adj_close,
            volume=r.volume,
            currency=r.currency,
            provider_id=r.provider_id,
            quality_flag=r.quality_flag,
            adjustment_status=r.adjustment_status,
        )
        for r in rows
    ]


def resolve_default_benchmark(session: Session, as_of: date | None = None) -> InstrumentRef | None:
    """Prefer a NIFTY-50-like index instrument, else the series with most bars."""
    rows = list(session.scalars(select(FinancialInstrument)).all())
    for row in rows:
        if "NIFTY 50" in row.primary_symbol.upper() and row.instrument_type.upper() == "INDEX":
            return _ref(row)
    best: tuple[int, FinancialInstrument] | None = None
    for row in rows:
        conditions = [
            HistoricalPrice.instrument_id == row.id,
            HistoricalPrice.layer == "STANDARDIZED",
        ]
        if as_of:
            conditions.append(HistoricalPrice.trading_date <= as_of)
        count = int(
            session.scalar(select(func.count()).select_from(HistoricalPrice).where(*conditions))
            or 0
        )
        if best is None or count > best[0]:
            best = (count, row)
    return _ref(best[1]) if best and best[0] > 0 else None


def instruments_with_bars(
    session: Session, *, as_of: date | None = None, tail: int = 260
) -> dict[str, tuple[InstrumentRef, list[PriceBar]]]:
    out: dict[str, tuple[InstrumentRef, list[PriceBar]]] = {}
    for row in session.scalars(select(FinancialInstrument)).all():
        bars = load_bars(session, row.id, as_of=as_of, tail_limit=tail)
        if bars:
            out[str(row.id)] = (_ref(row), bars)
    return out


def sector_groups(
    session: Session, *, as_of: date | None = None
) -> dict[str, list[tuple[InstrumentRef, list[PriceBar]]]]:
    groups: dict[str, list[tuple[InstrumentRef, list[PriceBar]]]] = {}
    for row in session.scalars(
        select(FinancialInstrument).where(FinancialInstrument.sector.is_not(None))
    ).all():
        bars = load_bars(session, row.id, as_of=as_of, tail_limit=600)
        if bars and row.sector:
            groups.setdefault(row.sector, []).append((_ref(row), bars))
    return groups


def find_cached_run(session: Session, config_hash: str, fingerprint: str) -> AnalysisRun | None:
    return session.scalar(
        select(AnalysisRun)
        .where(
            AnalysisRun.config_hash == config_hash,
            AnalysisRun.data_fingerprint == fingerprint,
        )
        .order_by(AnalysisRun.created_at.desc())
    )


def save_run(session: Session, run: AnalysisRun) -> AnalysisRun:
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


def get_run(session: Session, run_id: uuid.UUID) -> AnalysisRun | None:
    return session.get(AnalysisRun, run_id)
