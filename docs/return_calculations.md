# Return Calculations

- Simple: P_t/P_{t-1}−1. Log: ln(P_t/P_{t-1}) — additive over time; use for
  aggregation/volatility work, convert back (exp−1) for multi-period P&L.
- Period returns over k sessions (1/5/21/63/252 labelled by sessions in API:
  `last_k_sessions`), cumulative return, growth-of-100 path, rolling returns,
  rolling CAGR (window sessions), CAGR = (P_end/P_start)^(td/n)−1 with n =
  return intervals and td configurable (default 252).
- Benchmark-relative: aligned-date cumulative difference preferred; unaligned
  own-window difference reported separately and labelled.
Endpoints: `.../instruments/{id}/returns|cumulative-performance|annualized-performance`.
Verified examples in tests: +10%/−10% sequence; 100→121 over 504 intervals
= 10% CAGR at td=252 (hand-computed).
