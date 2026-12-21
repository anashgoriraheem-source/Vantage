# Historical Data & Coverage

Coverage (`data_engine/coverage.py` + GET /instruments/{id}/coverage) reports
earliest/latest, actual standardized observations, calendar-expected count,
missing dates (capped 100), coverage % — computed from ACTUAL rows and stored
calendar days. A 2001–2026 request range never implies 25 years of data.
Live Phase-2 verification (2026-12-21): Yahoo ^NSEI 90-day fetch → 61 received,
61 RAW, 61 STANDARDIZED, 0 invalid/suspected/issues, latest 2026-12-21;
idempotent re-run inserted 0. Stored only in local gitignored `backend/vantage.db`
(Yahoo licence — never commit datasets). Extending history = larger provider
fetch windows or manual import of legally obtained files (CSV schema in
importers.py: date,open,high,low,close[,adj_close,volume,currency,symbol]).
Listing-date/survivorship caveats: instruments carry listing_date/delisting_date
fields (nullable until sourced); constituent history is effective-dated.
