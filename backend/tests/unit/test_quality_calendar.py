"""SYNTHETIC test fixtures only — no real market data in unit tests."""

from datetime import date
from decimal import Decimal

from app.data_engine.calendar import generate_weekday_calendar, is_trading_day
from app.data_engine.quality import (
    find_duplicates,
    overall_flag,
    validate_record,
    validate_series,
)
from app.domain.data import PriceRecord


def rec(day: int, close: str = "100", **kw) -> PriceRecord:
    base = {
        "provider_symbol": "TEST",
        "trading_date": date(2026, 1, day),
        "open": Decimal("100"),
        "high": Decimal("110"),
        "low": Decimal("90"),
        "close": Decimal(close),
        "currency": "INR",
    }
    base.update(kw)
    return PriceRecord(**base)


def test_valid_record_no_issues():
    assert validate_record(rec(5)) == []
    assert overall_flag([]) == "VALID"


def test_high_lt_low_invalid():
    issues = validate_record(rec(5, high=Decimal("80")))
    assert any(i.issue_type == "HIGH_LT_LOW" for i in issues)
    assert overall_flag(issues) == "INVALID"


def test_close_out_of_range_invalid():
    issues = validate_record(rec(5, close="120"))
    assert any(i.issue_type == "OHLC_OUT_OF_RANGE" for i in issues)


def test_nonpositive_and_negative_volume():
    issues = validate_record(rec(5, open=Decimal("0"), volume=-3))
    types = {i.issue_type for i in issues}
    assert "NONPOSITIVE_PRICE" in types and "NEGATIVE_VOLUME" in types


def test_large_move_flagged_not_invalid():
    issues = validate_record(
        rec(6, close="150", high=Decimal("160")), previous_close=Decimal("100")
    )
    assert any(i.issue_type == "LARGE_MOVE" for i in issues)
    assert overall_flag(issues) == "SUSPECTED_ANOMALY"


def test_future_date_flag():
    issues = validate_record(rec(5), as_of=date(2026, 1, 4))
    assert any(i.issue_type == "FUTURE_DATE" for i in issues)


def test_duplicates_and_repeated_streak():
    records = [rec(5), rec(5), rec(6), rec(7), rec(8), rec(9), rec(12)]
    assert find_duplicates(records) == [1]
    by_index = validate_series(records)
    assert any(
        i.issue_type == "REPEATED_CLOSE_STREAK" for issues in by_index.values() for i in issues
    )


def test_weekday_calendar_estimated_with_holiday():
    days = generate_weekday_calendar(
        "NSE", date(2026, 1, 5), date(2026, 1, 11), holidays={date(2026, 1, 6)}
    )
    by_date = {d.day_date: d for d in days}
    assert by_date[date(2026, 1, 5)].is_trading_day is True  # Monday
    assert by_date[date(2026, 1, 6)].is_trading_day is False  # holiday
    assert by_date[date(2026, 1, 10)].is_trading_day is False  # Saturday
    assert all(d.estimated and d.timezone == "Asia/Kolkata" for d in days)
    assert is_trading_day(days, date(2026, 1, 5)) is True
    assert is_trading_day(days, date(2026, 2, 2)) is None  # unknown, not False
