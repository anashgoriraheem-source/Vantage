# Vantage — VANTAGE Research Intelligence

A comprehensive, evidence-based financial market research and historical intelligence
knowledge base covering Indian and international financial markets from 2001–2026.
Includes historical research, economic analysis, financial event databases,
quantitative methodologies, feature engineering, machine-learning research and
predictive intelligence architecture.

> **Repository:** https://github.com/anashgoriraheem-source/Vantage.git (branch `main`).
> The earlier working name "VANTAGE-RESEARCH-INTELLIGENCE" was superseded by this
> existing remote on 2026-12-21; no second repository was created. Remote initial
> commit (`be16308`, placeholder README) was merged — not overwritten — and its
> history preserved.
>
> **Current actual state (2026-12-21):** Project structure, management registers,
> and Volume 01 draft are being built incrementally (see
> `00_PROJECT_MANAGEMENT/PROJECT_PROGRESS.md` and `GITHUB_SYNC_STATUS.md`).
> Push requires owner GitHub authentication (`gh auth login`) if not already
> signed in — never claimed without remote verification. No research volume is
> marked complete until sourced, validated, committed, and remotely verified.

## 1. Project overview

VANTAGE is an evidence-based research programme on Indian and international
financial markets (2001–2026): historical narratives verified against primary
sources, structured event/feature datasets, quantitative methodology, and an
independent validation/audit function. The GitHub repository is the permanent
store: every completed volume, dataset, script, and validation report is
committed and pushed incrementally (§14), never held only in a chat/session.

## 2. Research objectives

- Reconstruct 2001–2026 Indian/international market history from primary sources.
- Maintain structured, reproducible historical event and feature datasets.
- Document quantitative/ML methodology so calculations can be re-run from committed scripts.
- Independently audit factual, numerical, dating, citation, methodological, and bias quality (§10).
- Preserve a resumable record: tracker + sync status identify the last completed task (§13).

## 3. Historical coverage

2001–2026 (intended programme scope). Actual coverage per volume is stated in
that volume and in `VALIDATION/RESEARCH_PROGRESS_TRACKER.md`; do not infer
coverage from this overview.

## 4. Geographic coverage

India and international markets, as scoped per volume. No volume currently in
the repository — see §12.

## 5. Repository structure

```
00_PROJECT_MANAGEMENT/   Sync status, tracker pointers, gap register, changelog
VALIDATION/              Independent audit reports + research progress tracker
README.md                This file
CONTRIBUTING.md          Documentation/source standards for contributors
.gitignore / .env.example  Secrets & noise exclusions; placeholders only
```

Research volumes, datasets (`*.csv`/`*.jsonl`), scripts, and architecture docs
are added under clearly named folders as milestones complete (one folder/namespace
per volume or dataset family; register externally-hosted datasets — §11).

## 6. Research volumes

Target: 20 volumes. **Completed and committed at initiation: 0.** The latest
completed volume has not yet been supplied to this repository (audit AUD-001,
HIGH blocker — `VALIDATION/AUDIT_INITIATION_2026-12-21.md`). Each volume, when
added, gets a tracker row (title/version/date, location, audit status, findings).

## 7. Data sources

Primary sources preferred: exchange/regulator filings, central-bank and
statistics-office releases, company filings, index-provider methodologies.
Every dataset/volume must carry a source register entry (publisher, series,
retrieval date, licence/permission, transformations). Secondary sources only
where primary is unavailable, with limitations stated. Agreement between AI
models is never verification.

## 8. Research methodology

For each volume: define scope/period → collect primary sources → build event/data
tables with source-per-row traceability → draft narrative strictly bounded by
sourced claims → independent audit (§10) → correct with documented changes →
commit/push (§14). Look-ahead and survivorship-bias controls are documented per
volume (as-of knowledge, index constituent history, delisted securities).

## 9. Quantitative analysis methodology

Committed scripts + formula documentation are the record: no number in a volume
without a reproducible calculation path (script, inputs, parameters). Rely on
committed code, stored outputs, and dataset versions — not chat arithmetic.
Method notes must state window, annualisation, fees/costs, and bias handling.

## 10. Validation standards

Independent audit (`VALIDATION/`): historical accuracy, numerical accuracy,
dates, source authenticity/relevance, citation completeness, methodological
consistency, terminology, causal claims, missing developments, market
interpretation, data-quality limits, look-ahead/survivorship bias. Findings
classified CRITICAL (incorrect/fabricated) / HIGH (material) / MEDIUM
(incomplete evidence) / LOW (editorial), each with evidence and recommended
correction. Verified historical data is never silently edited — every change
is logged in the tracker change-log.

## 11. Data licensing considerations

No open-source licence is applied by default (see `CONTRIBUTING.md`): ownership
and third-party rights must be reviewed first. **Never commit** API keys,
tokens, passwords, private keys, unauthorised proprietary datasets, restricted
exchange data, or licensed material without permission. Licence-restricted or
>GitHub-limit datasets stay external: record location, retrieval procedure, and
permission basis in the source register / sync status instead of committing copies.

## 12. Current completion status

| Item | Status (2026-12-21) |
|---|---|
| Remote GitHub repository | https://github.com/anashgoriraheem-source/Vantage.git — verified (`e0af34a` pushed & ls-remote confirmed 2026-12-21; `gh auth login` still outstanding for API use, HTTPS push works via credential manager) |
| Local repository | Branch `main`, tracking `origin/main`; structure in `00_PROJECT_MANAGEMENT/` + dirs 01–27 |
| Research volumes completed | 0 of 20 (Vol. 01 IN PROGRESS draft; 19 not started) |
| Datasets / scripts committed | 0 datasets downloaded (8 candidates registered); 1 pipeline script (directory-README generator) |
| Validation reports committed | Audit initiation + progress tracker (`VALIDATION/`) |
| Outstanding blocker | AUD-001: supply latest completed volume into this repo |

Detail and timestamps: `00_PROJECT_MANAGEMENT/GITHUB_SYNC_STATUS.md` and
`VALIDATION/RESEARCH_PROGRESS_TRACKER.md`.

## 13. Instructions for resuming research

1. Read this README §12, `GITHUB_SYNC_STATUS.md`, and the progress tracker —
   they state the last completed task and sync state. Do not reconstruct prior work.
2. `git status` / `git pull` (once remote exists); resolve/document any pending changes.
3. Continue from the tracker's next incomplete volume/task; commit each milestone (§14).

## 14. Version-control procedure

After every meaningful milestone: save files → `git status` → review diff →
stage relevant files → commit with a meaningful message (e.g.
`research: complete Indian financial market history`,
`validation: complete independent research audit`,
`data: add verified historical market event records`) → push → **verify the
remote branch contains the expected commit** → update
`00_PROJECT_MANAGEMENT/GITHUB_SYNC_STATUS.md`. A local commit is not cloud
storage. Never use messages like "update"/"changes". On failure: keep files
local, keep committing locally, mark sync pending, retry push, verify (§sync status).

## Backend — Phase 1 foundation (engineering)

FastAPI backend in `backend/` (Python ≥3.12, SQLAlchemy 2.x + Alembic, SQLite
local / PostgreSQL production). Endpoints: `GET /api/v1/health`,
`/api/v1/system/status|version|capabilities`; Swagger at `/docs` (dev).
Setup: see `docs/development/setup-guide.md`; architecture in `docs/architecture/`,
database in `docs/database/`, conventions in `docs/api/api-conventions.md`.
Phase 1 implements foundation only — market data/quant/ML are later phases and
are reported `planned`, never claimed operational. **Phase 2 (financial data
engine) is implemented:** provider registry (manual import verified; Yahoo
connector live-verified locally — datasets stay local/uncommitted per licence;
official NSE/BSE channels designed-only/unavailable), layered RAW→STANDARDIZED
storage, quality engine, calendars/coverage, ingestion jobs and the §18 APIs
(`/instruments`, `/market/*`, `/data/*`). See `docs/data-engine/`. Quant/ML
remain later phases. **Phase 3 (market intelligence engine) is implemented:**
deterministic, explainable analytics over Phase-2 data — market
overview/direction/breadth/conditions, per-instrument
performance/trend/momentum/volatility/volume/relative-strength, sector
proxies/rotation/correlation, rule-based regimes with history/transitions,
robust-z anomalies, aligned-date correlations, transparent component scores,
and persisted/cached `POST /intelligence/analyze` runs. See
`docs/market-intelligence/`. **Phase 4 (quantitative engine) is implemented:**
returns/CAGR, volatility/dispersion, drawdown episodes, Sharpe/Sortino/Calmar/
IR/Treynor/capture, beta/alpha + tracking error, distribution & time-series,
pairwise/common correlation & covariance matrices, research-only portfolio
mathematics (daily-rebalanced vs buy-and-hold labelled), transparent ranking,
uncertainty utilities — under `/api/v1/quantitative/*`. See `docs/quantitative_*.md`.
No `LICENSE` file yet:
owner/rights decision pending (see CONTRIBUTING.md) — deliberate adjustment to
the target tree, not an omission.
