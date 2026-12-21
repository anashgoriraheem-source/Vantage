# VANTAGE — Research Methodology

Last updated: 2026-12-21 · Applies to all volumes, datasets, and scripts.

## 1. Evidence hierarchy

1. Official government · 2. Central bank · 3. Exchange · 4. Securities regulator ·
5. International financial institutions · 6. Academic · 7. Reputable research ·
8. Established financial journalism. Lower-tier sources fill gaps only, labelled as such.

## 2. Non-negotiables

- Never fabricate prices, indicators, rates, results, events, relationships, papers, or URLs.
- Unverifiable ⇒ label `UNAVAILABLE` / `UNVERIFIED` in the claim register; do not estimate silently.
- Distinguish facts / reported observations / calculations / interpretations / associations / hypotheses.
- Historical context: do not apply modern definitions retrospectively without noting the change.
- Revisions/vintages preserved (observation date ≠ publication date ≠ revision date); classify as-of knowledge to avoid look-ahead bias.

## 3. Per-volume workflow

Scope & period → source discovery (SOURCE_REGISTER) → data acquisition with DATASET_REGISTER
entry (licence, access method, limitations; status DOWNLOADED only if file exists & validated) →
draft narrative bounded by sourced claims (claim IDs in CLAIM_VERIFICATION_REGISTER) →
quantitative work only from real data via committed scripts (formula, window, assumptions,
missing-data handling recorded) → data-quality checks (§5) → independent audit (26_VALIDATION) →
documented corrections → commit/push/remote-verify (GITHUB_SYNC_STATUS).

## 4. Quantitative standards

Record dataset, range, frequency, formula, assumptions, missing observations, validation,
and output location for every calculation. Label illustrative examples `ILLUSTRATIVE — NOT HISTORICAL`.
2026 is partial (to 2026-12-21). State raw vs adjusted, price vs total return, EOD vs intraday,
exchange-reported vs third-party for price series.

## 5. Data-quality checks

Date ranges, missing/duplicates, invalid values, currency/unit/frequency consistency,
outliers/discontinuities, corporate-action adjustment, index-methodology changes, revisions.
A DATA_QUALITY report per significant dataset (26_VALIDATION/DATA_QUALITY).

## 6. Bias controls

Look-ahead: features use only data published by the decision time (publication lags in Vol. 18).
Survivorship: constituent/delisting history preserved; results on surviving securities labelled.
No evaluation of forecasts by directional accuracy alone (Vol. 16 metrics).

## 7. GitHub discipline

Meaningful milestone commits; secrets never committed (`.gitignore`, `.env.example` placeholders
only); licensed/restricted data external with retrieval procedure registered; push verified on
remote (`ls-remote`/remote hash) before claiming SYNCED/REMOTE VERIFIED. No force-push.
