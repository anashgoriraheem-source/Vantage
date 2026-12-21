# VANTAGE — Research Gaps Register

Updated: 2026-12-21. A gap is recorded, never filled with invented data.

| Gap ID | Area | Gap | Impact | Next action | Status |
|---|---|---|---|---|---|
| GAP-01 | Vol 01 claims | Periodisation claims registered (CLM-0005) but not yet pinned to specific primary-source documents/dates | Vol 01 remains DRAFT; no figures asserted | Pin each dated claim to Fed/ECB/BIS/IMF primary pages; update claim register | OPEN |
| GAP-02 | NSE data (SRC-IN-02/DS-001) | NSE site unreachable from research environment 2026-12-21 (curl 000, fetch timeout) | NIFTY history not acquired | Manual/browser acquisition by owner or alternate official channel; record licence | OPEN |
| GAP-03 | IMF/WorldBank/BLS automated access | Root checks: IMF 404, World Bank 403, BLS 403 (bot protection) | Portal URLs/download paths unpinned | Pin per-dataset URLs manually; document access method | OPEN |
| GAP-04 | Datasets | 0 datasets downloaded/validated (8 candidates registered) | No quantitative results yet (Phase 5 blocked) | Test-acquire DS-004 (Treasury yields) + DS-007 (EIA oil) first — public sources | OPEN |
| GAP-05 | GitHub CLI auth | `gh auth status` = not logged in, though git HTTPS push works via credential manager | `gh` API operations unavailable | Owner: `gh auth login` (exact steps in GITHUB_SYNC_STATUS.md) | OPEN |
| GAP-06 | Licence decision | No LICENSE committed (deliberate — rights review pending) | Reuse terms undefined | Owner records licence decision; then add LICENSE | OPEN |
| GAP-07 | Vol 02–20 | 19 volumes not started; event DB empty; feature dictionary absent | Programme incomplete — do not report as complete | Work Phases 3–7 in batches per PROJECT_PROGRESS.md | OPEN |
| GAP-08 | Git identity | Commits carry machine placeholder `OpenJarvis User <user@localhost>` | Attribution incorrect | Owner sets real `user.name`/`user.email` (local or global) | OPEN |
