# Market Calendars

`trading_calendar_days` (unique exchange+date; timezone, session bounds,
source, version, estimated flag). Seed reference data registers NSE/BSE
(Asia/Kolkata), XNYS, XLON as estimated. `calendar.generate_weekday_calendar`
produces ESTIMATED weekday calendars (explicit holidays parameter) — estimates
are always flagged `estimated=true, source=weekday_estimate` and never presented
as official exchange calendars. No verified NSE/BSE holiday lists are hardcoded
(none verified during Phase 2). `/market/status` returns UNKNOWN when no calendar
covers the date; `/market/calendars` returns stored rows only (empty = empty).
Coverage expectations use stored trading days only — if no calendar exists,
expected/coverage are null, not weekday-guessed.
