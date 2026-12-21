"""Local file importers (CSV/JSON/Parquet) -> PriceRecords with row errors.

Dry-run parsing never touches the database. Parquet requires pyarrow to be
importable; where the platform blocks it, a clear ImportPreview error is
returned instead of failing obscurely.
"""

import csv
import io
import json
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from app.domain.data import PriceRecord

REQUIRED_COLUMNS = ("date", "open", "high", "low", "close")


@dataclass
class ImportParseResult:
    records: list[PriceRecord] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    total_rows: int = 0


def _parse_decimal(
    value: object, field_name: str, row_no: int, errors: list[str]
) -> Decimal | None:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        errors.append(f"row {row_no}: invalid {field_name} value {value!r}")
        return None


def _parse_date(value: object, row_no: int, errors: list[str]) -> date | None:
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    errors.append(f"row {row_no}: invalid date {value!r} (expected YYYY-MM-DD)")
    return None


def _record_from_row(
    row: dict, row_no: int, defaults: dict, errors: list[str]
) -> PriceRecord | None:
    if any(row.get(col) in (None, "") for col in REQUIRED_COLUMNS):
        errors.append(f"row {row_no}: missing required columns {REQUIRED_COLUMNS}")
        return None
    trading_date = _parse_date(row.get("date"), row_no, errors)
    values = {
        name: _parse_decimal(row.get(name), name, row_no, errors)
        for name in ("open", "high", "low", "close")
    }
    if trading_date is None or any(v is None for v in values.values()):
        return None
    adj = None
    if row.get("adj_close") not in (None, ""):
        adj = _parse_decimal(row.get("adj_close"), "adj_close", row_no, errors)
        if adj is None:
            return None
    volume = None
    if row.get("volume") not in (None, ""):
        try:
            volume = int(float(str(row["volume"])))
        except ValueError:
            errors.append(f"row {row_no}: invalid volume {row.get('volume')!r}")
            return None
    return PriceRecord(
        provider_symbol=str(row.get("symbol") or defaults.get("symbol") or ""),
        trading_date=trading_date,
        open=values["open"],  # type: ignore[arg-type]
        high=values["high"],  # type: ignore[arg-type]
        low=values["low"],  # type: ignore[arg-type]
        close=values["close"],  # type: ignore[arg-type]
        adj_close=adj,
        volume=volume,
        currency=str(row.get("currency") or defaults.get("currency") or "INR"),
        exchange=row.get("exchange") or defaults.get("exchange"),
    )


def parse_csv_text(text: str, defaults: dict) -> ImportParseResult:
    result = ImportParseResult()
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        result.errors.append("empty CSV: no header row")
        return result
    missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
    if missing:
        result.errors.append(f"missing required columns: {', '.join(missing)}")
        return result
    for row_no, row in enumerate(reader, start=2):
        result.total_rows += 1
        record = _record_from_row(row, row_no, defaults, result.errors)
        if record is not None:
            result.records.append(record)
    return result


def parse_json_text(text: str, defaults: dict) -> ImportParseResult:
    result = ImportParseResult()
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        result.errors.append(f"invalid JSON: {exc.msg}")
        return result
    if not isinstance(payload, list):
        result.errors.append("JSON import expects a top-level array of row objects")
        return result
    for idx, row in enumerate(payload, start=1):
        result.total_rows += 1
        if not isinstance(row, dict):
            result.errors.append(f"row {idx}: expected object, got {type(row).__name__}")
            continue
        record = _record_from_row(row, idx, defaults, result.errors)
        if record is not None:
            result.records.append(record)
    return result


def parse_parquet_bytes(data: bytes, defaults: dict) -> ImportParseResult:
    result = ImportParseResult()
    try:
        import pyarrow.parquet as pq  # noqa: PLC0415 - lazy optional dependency
    except Exception as exc:  # ImportError/OSError (platform DLL policies)
        result.errors.append(
            f"parquet unavailable: pyarrow could not be imported ({type(exc).__name__}). "
            "Use CSV/JSON import on this machine."
        )
        return result
    try:
        table = pq.read_table(io.BytesIO(data))
    except Exception as exc:
        result.errors.append(f"invalid parquet file: {type(exc).__name__}")
        return result
    rows = table.to_pylist()
    result.total_rows = len(rows)
    for idx, row in enumerate(rows, start=1):
        record = _record_from_row(row, idx, defaults, result.errors)
        if record is not None:
            result.records.append(record)
    return result
