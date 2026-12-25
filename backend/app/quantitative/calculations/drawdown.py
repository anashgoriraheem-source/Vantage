"""Drawdown & capital-path analysis (Part 7). Negative-return convention."""

import numpy as np


def drawdown_series(prices: np.ndarray) -> np.ndarray:
    """dd_t = P_t / max_{s<=t} P_s - 1  (<= 0)."""
    p = np.asarray(prices, dtype=float)
    if len(p) == 0:
        return np.empty(0)
    running_max = np.maximum.accumulate(p)
    return p / running_max - 1.0


def drawdown_analysis(dates: list, prices: np.ndarray) -> dict:
    p = np.asarray(prices, dtype=float)
    n = len(p)
    if n == 0:
        return {"episodes": [], "max_drawdown": None, "current_drawdown": None}
    dd = drawdown_series(p)

    episodes: list[dict] = []
    i = 0
    while i < n:
        if dd[i] < 0:
            peak_idx = int(np.argmax(p[: i + 1]))
            # trough: minimum close until recovery (close >= peak value)
            peak_value = p[peak_idx]
            j = i
            trough_idx = i
            recovery_idx = None
            while j < n:
                if p[j] < p[trough_idx]:
                    trough_idx = j
                if p[j] >= peak_value:
                    recovery_idx = j
                    break
                j += 1
            end_idx = recovery_idx if recovery_idx is not None else n - 1
            episodes.append(
                {
                    "peak_date": dates[peak_idx].isoformat(),
                    "peak_value": float(peak_value),
                    "trough_date": dates[trough_idx].isoformat(),
                    "trough_value": float(p[trough_idx]),
                    "depth": float(dd[trough_idx]),
                    "recovery_date": dates[recovery_idx].isoformat()
                    if recovery_idx is not None
                    else None,
                    "recovered": recovery_idx is not None,
                    "peak_to_trough_sessions": int(trough_idx - peak_idx),
                    "trough_to_recovery_sessions": (
                        int(recovery_idx - trough_idx) if recovery_idx is not None else None
                    ),
                    "time_under_water_sessions": int(end_idx - peak_idx),
                }
            )
            i = (recovery_idx + 1) if recovery_idx is not None else n
        else:
            i += 1

    max_idx = int(np.argmin(dd))
    years = n / 252.0
    return {
        "current_drawdown": float(dd[-1]),
        "max_drawdown": float(dd[max_idx]),
        "max_drawdown_date": dates[max_idx].isoformat(),
        "average_drawdown": float(np.mean(dd)),
        "median_drawdown": float(np.median(dd)),
        "episodes": episodes,
        "episode_count": len(episodes),
        "episodes_per_year": (len(episodes) / years) if years > 0 else None,
        "recovered_from_max": (
            bool(min(episodes, key=lambda e: e["depth"])["recovered"]) if episodes else None
        ),
        "underwater_sessions_current": int(n - 1 - int(np.argmax(p))),
        "convention": "drawdown expressed as negative return fraction (0 = at peak)",
        "observations": n,
    }
