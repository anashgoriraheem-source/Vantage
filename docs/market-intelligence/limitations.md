# Limitations (Phase 3)

- Live dev DB holds one real series (NIFTY 50, 61 bars via Yahoo): breadth is
  a 1-instrument census (labelled), sectors return 422 until sector-tagged
  instruments or sector indices are ingested, long-window (126+) horizons are
  unavailable, relative-strength needs a second series.
- Trend/regime thresholds (t≥2 etc.) are documented descriptive heuristics,
  NOT predictively validated; no regime probabilities are claimed.
- Prices are provider closes/adj_closes as stored (Phase-2 adjustment policy);
  corporate-action-adjusted research series await Phase 4.
- Sector proxies are equal-weight (no cap weights stored); point-in-time
  index constituents are not yet ingested, so membership-based breadth uses
  stored instruments with the survivorship caveat in every response.
- Calendar gaps: session windows use stored observations; holiday-aware
  expected-session counts belong to Phase-2 calendar data (currently estimated).
- Volume = activity only; no order-book/depth/cost liquidity claims.
- POST /analyze cache key = config hash + (count, first/last date, last close)
  fingerprint — a same-day revision to a non-latest bar would not change it.
