"""Market breadth across instruments with stored bars (coverage-labelled)."""

from app.intelligence.calculations.trend import sma
from app.intelligence.core.types import PriceBar


def breadth_profile(series_by_instrument: dict[str, list[PriceBar]]) -> dict:
    advancing = declining = unchanged = 0
    above_sma50 = 0
    sma50_eligible = 0
    new_highs = new_lows = 0
    eligible = 0
    for bars in series_by_instrument.values():
        if len(bars) < 2:
            continue
        eligible += 1
        closes = [float(b.price) for b in bars]
        if closes[-1] > closes[-2]:
            advancing += 1
        elif closes[-1] < closes[-2]:
            declining += 1
        else:
            unchanged += 1
        s50 = sma(bars, 50)
        if s50 is not None:
            sma50_eligible += 1
            if closes[-1] > s50:
                above_sma50 += 1
        window = closes[-252:] if len(closes) > 252 else closes
        if closes[-1] >= max(window):
            new_highs += 1
        if closes[-1] <= min(window):
            new_lows += 1
    ad_ratio = (advancing / declining) if declining > 0 else None
    return {
        "instruments_with_data": eligible,
        "advancing": advancing,
        "declining": declining,
        "unchanged": unchanged,
        "advance_decline_ratio": ad_ratio,
        "advance_decline_note": (
            "decliners=0; ratio undefined (not infinite)" if declining == 0 and eligible else None
        ),
        "pct_above_sma50": (above_sma50 / sma50_eligible) if sma50_eligible else None,
        "sma50_eligible": sma50_eligible,
        "new_highs_window": new_highs,
        "new_lows_window": new_lows,
        "coverage_note": "breadth over stored instruments only; not the full listed universe",
    }
