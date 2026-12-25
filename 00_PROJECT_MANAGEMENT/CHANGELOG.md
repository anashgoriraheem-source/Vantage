# VANTAGE — Changelog

## 2026-12-21 — Engineering Phase 3: market intelligence engine

- `backend/app/intelligence/` (core/calculations/repositories/services/schemas):
  returns, OLS-trend t-stats, momentum, volatility (own-history percentiles),
  volume, breadth, deterministic regimes + history/transitions, MAD-robust-z
  anomalies (std fallback MAD=0), aligned-date Pearson/Spearman, equal-weight
  sector proxies/rotation, tanh component scores, Part-13 explainable envelope.
  All §16 endpoints; POST /analyze persists AnalysisRun (migration
  7d063afe51dc) with config-hash + data-fingerprint cache.
- Live-verified on local NIFTY 50 DB (61 bars): total +9.57%, ann. vol 15.24%
  NORMAL, regime BULLISH_TRENDING (t=16.38); sectors 422 (none tagged).
  Bugs fixed via tests: flat-series slope guard, MAD=0 fallback.
  Docs `docs/market-intelligence/` (13 files). Phase 4 not started.

## 2026-12-25 — Engineering Phase 4: quantitative analysis engine

- `backend/app/quantitative/` pure calculations + service + APIs: simple/log
  returns, CAGR (session-based, configurable td), sample/population dispersion,
  moment skew/Fisher excess kurtosis, rolling vol, drawdown episodes,
  Sharpe/Sortino/Calmar/IR/Treynor/capture/gain-to-pain, OLS beta/alpha +
  rolling, tracking error, time-series (SMA/EMA/streaks/autocorr), pairwise +
  common-observation correlation/covariance matrices (pandas alignment),
  portfolio (daily-rebalanced vs buy-and-hold, Euler vol contributions),
  ranking (missing never rewarded), uncertainty (CIs, Fisher-z, seeded bootstrap).
  Migration 114a80c2287d (quant_runs). Zero-vol Sharpe guard fixed.
  Live-verified on local NIFTY data. Docs `docs/quantitative_*.md` (8 files).
  Phase 5 not started.

## 2026-12-21 — Engineering Phase 2: financial data engine

- Migration `586066533cf3` (13 tables: instruments/identifiers/history, indices/
  constituents, providers, layered historical_prices RAW→STANDARDIZED with
  NUMERIC prices, corporate_actions, calendars, jobs, quality issues, dataset
  metadata). Provider registry + connectors (manual import verified; Yahoo
  chart connector live-verified with 61 ^NSEI bars into local gitignored DB,
  idempotent re-run; NSE/BSE official designed-only unavailable; Stooq
  bot-check blocked, not integrated/circumvented). Quality engine (flagged,
  never deleted), estimated-calendar engine, coverage vs actual rows,
  synchronous idempotent ingestion jobs, CSV/JSON import (+Parquet code path;
  pyarrow DLL blocked by App Control on dev machine). APIs: instruments,
  market overview/indices/status/calendars, providers, ingestion jobs/import,
  quality. Docs: `docs/data-engine/` (11 files). Phase 3 not started.

## 2026-12-21 — Engineering Phase 1: core backend foundation

- Implemented `backend/` FastAPI foundation (config/logging/middleware/security,
  SQLAlchemy+Alembic SQLite/PostgreSQL, domain enums, system/health/version/
  capabilities APIs, structured errors + request IDs), 28 tests (coverage
  90.83%), Ruff/mypy clean, Alembic cycle + real uvicorn startup verified.
  Docker/compose + CI workflow added (Docker not available locally — unverified build).
  Exact dependency pins frozen (`requirements-lock.txt`). Docs in `docs/`.
  Phase 2 not started.

## 2026-12-21 — Repository connection, structure, registers, Vol 01 draft

- Connected workspace to existing remote `https://github.com/anashgoriraheem-source/Vantage.git`.
  Remote was **not empty**: `main@be16308` "Initial commit" (README placeholder only).
  Merged with `--allow-unrelated-histories` (`e0af34a`); README conflict resolved to expanded
  project README; remote history preserved, no force-push. Pushed and verified
  (`ls-remote` = local HEAD). Predecessor local commits `294f277`/`0311ccf`/`758bde7` retained.
- Working name VANTAGE-RESEARCH-INTELLIGENCE superseded by existing `Vantage` repository
  (no second repository created). GitHub CLI 2.108.0 installed via winget; `gh auth login`
  still outstanding (HTTPS push works via Git Credential Manager).
- Created §8 structure (01–27), `.gitattributes`, management set (MASTER_INDEX,
  PROJECT_OVERVIEW, RESEARCH_METHODOLOGY, PROJECT_PROGRESS, RESEARCH_GAPS, CHANGELOG,
  SOURCE/DATASET/CLAIM registers, GITHUB_SYNC_STATUS), per-directory READMEs.
- Begun Volume 01 draft (framework only; CLM-0005 UNVERIFIED pending primary pinning).
- No LICENSE added (owner/rights decision pending — GAP-06). No datasets downloaded yet.

## 2026-12-21 — Independent audit initiation (pre-structure)

- Created `VALIDATION/AUDIT_INITIATION_2026-12-21.md` + tracker (AUD-001 HIGH blocker:
  no volume existed; AUD-002 MEDIUM: no tracker/VALIDATION). No historical data existed
  or was changed. Local commits `294f277`, `0311ccf`, `758bde7`.
