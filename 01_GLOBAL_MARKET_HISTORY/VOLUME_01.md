# Volume 01 — Global Financial Market History, 2001–2026

| Field | Value |
|---|---|
| Status | **IN PROGRESS — foundational draft (2026-12-21). Not complete.** |
| Coverage | 2001-01-01 – 2026-12-21 (2026 partial year; no complete-2026 annual claims) |
| Lead sources to pin | Federal Reserve (SRC-X-01), FRED/ALFRED (SRC-X-02), ECB (SRC-X-06), BoE (SRC-X-07), BoJ (SRC-X-08), BIS (SRC-X-09), IMF (SRC-X-10), OECD (SRC-X-12) — see SOURCE_REGISTER.csv |
| Claim register | CLM-0005 (periodisation — UNVERIFIED_PENDING_PRIMARY_PIN) in CLAIM_VERIFICATION_REGISTER.csv |
| Cross-references | Vol. 03 cycles, Vol. 05 crises, Vol. 06 policy, Vol. 17 events |

> **Evidence rule for this volume:** no market figure, date-specific claim, or causal
> assertion is presented as verified until pinned to a primary source document and
> entered in the claim register. Period labels below are a research framework;
> each must be confirmed (exact start/end, affected markets, measured reaction)
> before the status changes. Nothing in this draft is a calculated historical result.

## 1. Research objective

Explain how global financial markets evolved 2001–2026: equity cycles; structural
change (electronic trading, algorithmic/HFT, ETFs, derivatives growth, fintech,
AI-assisted finance); international capital flows and institutional/retail evolution;
globalisation and fragmentation. India is treated fully in Vol. 02; here India
appears as part of global integration/linkages.

## 2. Scope & periodisation framework (to be source-pinned)

| Period (working label) | Research questions | Primary-source pinning required |
|---|---|---|
| Dot-com aftermath (to early-2000s) | How did equity valuations, telecom/tech exposure, and monetary easing interact after the late-1990s bubble? | Fed/ECB/BoJ policy archives; BIS annual reports |
| September 2001 disruption | Market closure duration, liquidity, and policy response by venue; recovery path differed by asset/region — measure, don't assume | Exchange notices, Fed releases |
| Mid-2000s credit expansion | Credit growth, housing finance, structured products, global imbalances; transmission to equity/commodity markets | BIS credit statistics; IMF Article IVs |
| Global financial crisis 2007–2009 | Trigger chain, bank failures, guarantees/liquidity facilities, equity drawdowns by market, policy regime change | Central-bank facility docs; IMF/BIS chronologies |
| Euro-area sovereign-debt crisis | Sovereign-bank loop, ECB backstop, peripheral vs core divergence | ECB communications; Eurostat |
| 2013 taper tantrum | Communication shock, EM outflows, differentiation by external financing needs | Fed minutes/transcripts; IMF EM notes |
| 2014–2016 oil/commodity decline; 2015 China turbulence | Supply/demand drivers; margin/leveraged equity dynamics; spillovers | EIA (SRC-X-13); exchange/regulator notices |
| 2018 volatility episode | Tightening + trade tensions; vol-target/ETP feedback hypotheses — test, don't assert | Fed/ECB docs; exchange data (to acquire) |
| COVID-19 disruption & easing (2020) | Speed of drawdown/recovery, fiscal+monetary response scale, sector divergence (tech vs energy/travel) | Fed/Treasury/ECB/BoJ facilities; national accounts vintages |
| 2021–2022 inflation resurgence & tightening | Supply shock vs demand; fastest tightening cycles; gilt/LDI episode (UK, 2022) as case study | BoE/Fed/ECB releases; CPI vintages (ALFRED) |
| 2023 regional banking stress | Rate-beta in bank balance sheets; deposit flight; backstop design | Fed FDIC/BoE/ECB notices |
| 2024–2026 to cutoff (partial) | AI-related equity concentration questions; tariff/trade developments; index concentration & passive flows — each requires dated primary pinning; 2026 incomplete | Exchange filings, policy docs to 2026-12-21 only |

## 3. Structural-change research programme

Each theme: define event/study population → primary source (exchange rulebooks,
regulator reports, index-provider methodology changes) → measurable indicator →
limitation. Themes: electronic vs floor trading migration; algorithmic/HFT
participation and market-making obligations; ETF growth (assets, creations,
arbitrage); derivatives (futures/options volumes, central clearing reforms);
settlement cycles; retail access (mobile/brokerage, fractional products);
fintech (payments, robo-advice); AI in research/execution/fraud controls.
**No participation/volume figure is stated in this draft** — all require acquired,
licensed datasets (DATASET_REGISTER; exchange data typically NOT_REDISTRICTABLE
in raw form — store derived aggregates only where licence permits).

## 4. Capital flows & investor evolution — evidence plan

- Portfolio flows: IMF balance-of-payments/CPIS; BIS locational banking statistics.
- Institutional: pension/insurance allocation studies (OECD); index-provider factsheets.
- Retail: exchange/regulator participation reports per market (India detail in Vol. 02).
- Fragmentation vs globalisation: competing listings, dark pools/lit venues, geopolitical
  restrictions — document dated rule changes, not narrative alone.

## 5. Quantitative annex (planned, not yet computed)

When DS-004/DS-005-class public data are acquired & validated (22_DATA/PROCESSED +
24_ANALYSIS/SCRIPTS): rolling volatility, maximum drawdown/recovery, cross-market
correlations with vintage-correct macro data. Until then: **no statistics**.

## 6. Limitations

Identifier/licensing constraints on exchange data; index methodology & constituent
history breaks; macro revisions (use ALFRED vintages); 2026 partial; survivorship in
constituent-level studies; differing market calendars/holidays.

## 7. Conclusions (interim)

Framework established; evidence pinning and data acquisition are the binding
constraints (GAP-01/GAP-04). Volume remains IN PROGRESS until every dated claim
is primary-pinned, quantitative annexes are reproducible, and audit (26_VALIDATION) passes.

## Sources

Registered in `00_PROJECT_MANAGEMENT/SOURCE_REGISTER.csv` (SRC-X-01/02/06/07/08/09/10/12/13).
Bibliography stubs: `25_REFERENCES/OFFICIAL_SOURCES/` (to be populated as claims are pinned).

*Last updated: 2026-12-21. Next: pin CLM-0005 rows; acquire DS-004/DS-007.*
