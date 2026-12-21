"""Generate honest stub READMEs for VANTAGE directories (created 2026-12-21).

Idempotent: never overwrites an existing README.md. Run from repo root:
    py 23_DATA_PIPELINES/generate_directory_readmes.py
Volumes/datasets not yet created are labelled NOT STARTED — this script
creates no research content, data, or figures.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ENTRIES = {
    "01_GLOBAL_MARKET_HISTORY": ("Volume 01 — Global Financial Market History", "IN PROGRESS (draft VOLUME_01.md)"),
    "02_INDIAN_MARKET_HISTORY": ("Volume 02 — Indian Financial Market History", "NOT STARTED"),
    "03_GLOBAL_ECONOMIC_CYCLES": ("Volume 03 — Global Economic Cycles", "NOT STARTED"),
    "04_INDIAN_MACROECONOMICS": ("Volume 04 — Indian Macroeconomic Intelligence", "NOT STARTED"),
    "05_FINANCIAL_CRISIS_RESEARCH": ("Volume 05 — Financial Crises and Market Corrections", "NOT STARTED"),
    "06_MONETARY_POLICY": ("Volume 06 — Monetary Policy and Central Banking", "NOT STARTED"),
    "07_FOREX_INTELLIGENCE": ("Volume 07 — Currency and Foreign-Exchange Intelligence", "NOT STARTED"),
    "08_COMMODITY_INTELLIGENCE": ("Volume 08 — Commodity and Energy Markets", "NOT STARTED"),
    "09_EQUITY_MARKET_BEHAVIOUR": ("Volume 09 — Equity Market Behaviour", "NOT STARTED"),
    "10_SECTORAL_INTELLIGENCE": ("Volume 10 — Sectoral Market Intelligence", "NOT STARTED"),
    "11_CORPORATE_FINANCIAL_INTELLIGENCE": ("Volume 11 — Corporate Financial Intelligence", "NOT STARTED"),
    "12_INVESTOR_PSYCHOLOGY": ("Volume 12 — Investor Psychology and Market Sentiment", "NOT STARTED"),
    "13_TECHNICAL_INDICATORS": ("Volume 13 — Technical and Quantitative Indicators", "NOT STARTED"),
    "14_MARKET_REGIME_DETECTION": ("Volume 14 — Market Regime Detection", "NOT STARTED"),
    "15_MACHINE_LEARNING_RESEARCH": ("Volume 15 — Machine Learning for Financial Markets", "NOT STARTED"),
    "16_MODEL_VALIDATION": ("Volume 16 — Predictive Model Validation", "NOT STARTED"),
    "17_HISTORICAL_EVENT_DATABASE": ("Volume 17 — Historical Financial Event Database", "NOT STARTED (0 event records)"),
    "18_FEATURE_ENGINEERING": ("Volume 18 — Feature Engineering Encyclopedia", "NOT STARTED"),
    "19_RISK_INTELLIGENCE": ("Volume 19 — Risk and Uncertainty Intelligence", "NOT STARTED"),
    "20_VANTAGE_SYSTEM_ARCHITECTURE": ("Volume 20 — Integrated VANTAGE Intelligence Architecture", "NOT STARTED"),
    "21_CASE_STUDIES": ("21 Case Studies (India / Global / Cross-Market)", "NOT STARTED"),
    "22_DATA": ("22 Data (RAW / PROCESSED / FEATURES / EVENTS / METADATA / DATA_DICTIONARY)", "NOT STARTED — 0 datasets downloaded; see DATASET_REGISTER.csv"),
    "23_DATA_PIPELINES": ("23 Data Pipelines", "IN PROGRESS (this generator)"),
    "24_ANALYSIS": ("24 Analysis (NOTEBOOKS / SCRIPTS / REPORTS / CHARTS)", "NOT STARTED — no calculations from real data yet"),
    "25_REFERENCES": ("25 References (OFFICIAL_SOURCES / ACADEMIC_RESEARCH / INSTITUTIONAL_REPORTS)", "NOT STARTED — see SOURCE_REGISTER.csv"),
    "26_VALIDATION": ("26 Validation (DATA_QUALITY / CLAIM_VERIFICATION / STATISTICAL_VALIDATION / AUDIT_REPORTS)", "IN PROGRESS — audit initiation lives in ../../VALIDATION/"),
    "27_ARCHIVE": ("27 Archive (HISTORICAL_REVISIONS)", "NOT STARTED"),
}


def main() -> None:
    for rel, (title, status) in ENTRIES.items():
        path = ROOT / rel / "README.md"
        if path.exists():
            print(f"skip (exists): {rel}/README.md")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"# {title}\n\n"
            f"Status: **{status}** (2026-12-21). Coverage 2001–2026 (2026 partial to 2026-12-21).\n"
            f"Methodology: [RESEARCH_METHODOLOGY.md](../00_PROJECT_MANAGEMENT/RESEARCH_METHODOLOGY.md) · "
            f"Progress: [PROJECT_PROGRESS.md](../00_PROJECT_MANAGEMENT/PROJECT_PROGRESS.md) · "
            f"Index: [MASTER_INDEX.md](../00_PROJECT_MANAGEMENT/MASTER_INDEX.md)\n\n"
            f"No content is claimed complete until sourced, validated, committed, and "
            f"remote-verified. Gaps: [RESEARCH_GAPS.md](../00_PROJECT_MANAGEMENT/RESEARCH_GAPS.md).\n",
            encoding="utf-8",
        )
        print(f"created: {rel}/README.md")


if __name__ == "__main__":
    main()
