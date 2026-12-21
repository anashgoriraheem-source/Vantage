"""Deterministic data-quality rules. Anomalies are flagged, never deleted."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.data import PriceRecord

FLAG_VALID = "VALID"
FLAG_SUSPECTED = "SUSPECTED_ANOMALY"
FLAG_INVALID = "INVALID"
FLAG_DUPLICATE = "DUPLICATE"
FLAG_UNVERIFIED = "UNVERIFIED"
FLAG_CORPORATE_ACTION_REVIEW = "CORPORATE_ACTION_REVIEW"


@dataclass(frozen=True)
class QualityIssueDraft:
    issue_type: str
    severity: str  # error | warning
    quality_flag: str
    message: str
    trading_date: date | None = None


def validate_record(
    record: PriceRecord,
    *,
    previous_close: Decimal | None = None,
    anomaly_move_pct: float = 25.0,
    as_of: date | None = None,
) -> list[QualityIssueDraft]:
    """Single-record checks. Empty list means clean."""
    issues: list[QualityIssueDraft] = []
    d = record.trading_date

    def add(issue_type: str, severity: str, flag: str, message: str) -> None:
        issues.append(QualityIssueDraft(issue_type, severity, flag, message, d))

    prices = {
        "open": record.open,
        "high": record.high,
        "low": record.low,
        "close": record.close,
    }
    for field_name, value in prices.items():
        if value is None or value <= 0:
            add("NONPOSITIVE_PRICE", "error", FLAG_INVALID, f"{field_name} price must be > 0")
    if record.high is not None and record.low is not None and record.high < record.low:
        add("HIGH_LT_LOW", "error", FLAG_INVALID, "high is below low")
    elif None not in (record.low, record.high):
        for field_name, value in (("open", record.open), ("close", record.close)):
            if value is not None and not (record.low <= value <= record.high):
                add(
                    "OHLC_OUT_OF_RANGE",
                    "error",
                    FLAG_INVALID,
                    f"{field_name} outside [low, high] range",
                )
    if record.volume is not None and record.volume < 0:
        add("NEGATIVE_VOLUME", "error", FLAG_INVALID, "volume must be non-negative")
    if not record.currency:
        add("MISSING_CURRENCY", "error", FLAG_INVALID, "currency is required")
    if as_of is not None and d > as_of:
        add("FUTURE_DATE", "warning", FLAG_SUSPECTED, "trading_date is after as-of date")
    if previous_close is not None and previous_close > 0 and record.close is not None:
        move_pct = abs((record.close / previous_close) - Decimal("1")) * Decimal("100")
        if move_pct > Decimal(str(anomaly_move_pct)):
            add(
                "LARGE_MOVE",
                "warning",
                FLAG_SUSPECTED,
                f"close moved {move_pct:.2f}% vs previous close (>{anomaly_move_pct}%)",
            )
    return issues


def overall_flag(issues: list[QualityIssueDraft]) -> str:
    if any(i.severity == "error" for i in issues):
        return FLAG_INVALID
    if issues:
        return FLAG_SUSPECTED
    return FLAG_VALID


def validate_series(
    records: list[PriceRecord],
    *,
    anomaly_move_pct: float = 25.0,
    as_of: date | None = None,
    repeated_streak: int = 5,
) -> dict[int, list[QualityIssueDraft]]:
    """Validate a date-sorted series; returns issues keyed by record index."""
    issues_by_index: dict[int, list[QualityIssueDraft]] = {}
    previous_close: Decimal | None = None
    streak = 1
    previous_value: Decimal | None = None
    for idx, record in enumerate(records):
        issues = validate_record(
            record,
            previous_close=previous_close,
            anomaly_move_pct=anomaly_move_pct,
            as_of=as_of,
        )
        if previous_value is not None and record.close == previous_value:
            streak += 1
            if streak == repeated_streak:
                issues.append(
                    QualityIssueDraft(
                        "REPEATED_CLOSE_STREAK",
                        "warning",
                        FLAG_CORPORATE_ACTION_REVIEW,
                        f"close unchanged for {streak} consecutive observations",
                        record.trading_date,
                    )
                )
        else:
            streak = 1
        previous_value = record.close
        previous_close = record.close
        if issues:
            issues_by_index[idx] = issues
    return issues_by_index


def find_duplicates(records: list[PriceRecord]) -> list[int]:
    """Indexes (after the first) whose (symbol, trading_date) already appeared."""
    seen: set[tuple[str, date]] = set()
    duplicates: list[int] = []
    for idx, record in enumerate(records):
        key = (record.provider_symbol, record.trading_date)
        if key in seen:
            duplicates.append(idx)
        else:
            seen.add(key)
    return duplicates
