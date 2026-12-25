"""Correlation/covariance matrices (Part 12): pairwise + common-observation.

Pairwise: each pair inner-joined on its own dates (n reported per pair).
Common: dates present in EVERY series (one n) — suitable as optimisation input.
Pandas alignment does the joining; numpy does the maths. No filling anywhere.
"""

from collections.abc import Sequence
from datetime import date

import numpy as np
import pandas as pd

from app.quantitative.core.series import PriceSeries, common_dates


def pearson_value(x: list[float], y: list[float]) -> float | None:
    if len(x) < 3 or len(x) != len(y):
        return None
    xa, ya = np.array(x, dtype=float), np.array(y, dtype=float)
    if xa.std() == 0 or ya.std() == 0:
        return None
    return float(np.corrcoef(xa, ya)[0, 1])


def _returns_frame(
    series_map: dict[str, PriceSeries], dates: Sequence[date] | None = None
) -> pd.DataFrame:
    columns: dict[str, pd.Series] = {}
    for label, series in series_map.items():
        rets = series.prices[1:] / series.prices[:-1] - 1.0
        columns[label] = pd.Series(rets, index=list(series.dates[1:]))
    frame = pd.DataFrame(columns)
    if dates is not None:
        frame = frame.reindex(list(dates))
    return frame


def pairwise_matrix(series_map: dict[str, PriceSeries]) -> dict:
    labels = list(series_map)
    corr: dict[str, dict] = {a: {} for a in labels}
    ns: dict[str, dict] = {a: {} for a in labels}
    cov: dict[str, dict] = {a: {} for a in labels}
    for a in labels:
        for b in labels:
            if a == b:
                corr[a][b] = 1.0
                cov[a][b] = None
                ns[a][b] = max(0, series_map[a].n - 1)
                continue
            frame = _returns_frame({a: series_map[a], b: series_map[b]}).dropna()
            ns[a][b] = len(frame)
            values = frame.to_numpy()
            if len(frame) >= 3 and values[:, 0].std() > 0 and values[:, 1].std() > 0:
                corr[a][b] = float(np.corrcoef(values[:, 0], values[:, 1])[0, 1])
                cov[a][b] = float(np.cov(values[:, 0], values[:, 1], ddof=1)[0, 1])
            else:
                corr[a][b] = None
                cov[a][b] = None
    return {
        "labels": labels,
        "method": "pairwise inner-join per pair (n differs by pair — disclosed)",
        "pearson": corr,
        "covariance_daily_returns": cov,
        "observations": ns,
    }


def common_matrix(series_map: dict[str, PriceSeries]) -> dict:
    labels = list(series_map)
    dates = common_dates(list(series_map.values()))
    # Return dates are the price dates from the second bar onward.
    return_dates = [d for d in dates]
    frame = _returns_frame(series_map, return_dates).dropna()
    n = len(frame)
    if n >= 3 and len(labels) >= 1:
        corr = frame.corr().to_dict()
        cov = frame.cov(ddof=1).to_dict()
        corr = {
            a: {b: (float(corr[a][b]) if pd.notna(corr[a][b]) else None) for b in labels}
            for a in labels
        }
        cov = {
            a: {b: (float(cov[a][b]) if pd.notna(cov[a][b]) else None) for b in labels}
            for a in labels
        }
    else:
        corr = {a: {b: None for b in labels} for a in labels}
        cov = {a: {b: None for b in labels} for a in labels}
    return {
        "labels": labels,
        "method": "common-observation (dates present in every series)",
        "common_observations": n,
        "pearson": corr,
        "covariance_daily_returns": cov,
    }


def rolling_correlation(x: list[float], y: list[float], window: int = 20) -> list[float | None]:
    xa, ya = np.array(x, dtype=float), np.array(y, dtype=float)
    out: list[float | None] = []
    for end in range(window, len(xa) + 1):
        out.append(pearson_value(list(xa[end - window : end]), list(ya[end - window : end])))
    return out
