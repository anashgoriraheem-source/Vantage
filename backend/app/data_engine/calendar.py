"""Trading-calendar engine.

Only *estimated* weekday calendars are generated locally (clearly flagged).
Verified exchange calendars must come from an authorised provider/import —
never present estimates as official.
"""

from datetime import date, timedelta

from app.domain.data import CalendarDayRecord

EXCHANGE_TIMEZONES: dict[str, str] = {
    "NSE": "Asia/Kolkata",
    "BSE": "Asia/Kolkata",
    "XNYS": "America/New_York",
    "XLON": "Europe/London",
    "XETR": "Europe/Berlin",
    "XTKS": "Asia/Tokyo",
}


def generate_weekday_calendar(
    exchange_code: str,
    start: date,
    end: date,
    holidays: set[date] | None = None,
    *,
    version: str = "estimated-weekday-1",
) -> list[CalendarDayRecord]:
    """Weekdays are trading days except explicit holidays. ESTIMATED only."""
    if end < start:
        raise ValueError("end must be >= start")
    holidays = holidays or set()
    timezone = EXCHANGE_TIMEZONES.get(exchange_code.upper(), "UTC")
    days: list[CalendarDayRecord] = []
    cursor = start
    while cursor <= end:
        is_trading = cursor.weekday() < 5 and cursor not in holidays
        days.append(
            CalendarDayRecord(
                exchange_code=exchange_code.upper(),
                day_date=cursor,
                is_trading_day=is_trading,
                timezone=timezone,
                source="weekday_estimate",
                calendar_version=version,
                estimated=True,
            )
        )
        cursor += timedelta(days=1)
    return days


def is_trading_day(days: list[CalendarDayRecord], target: date) -> bool | None:
    """None when the date is not covered by the calendar (unknown, not False)."""
    for day in days:
        if day.day_date == target:
            return day.is_trading_day
    return None
