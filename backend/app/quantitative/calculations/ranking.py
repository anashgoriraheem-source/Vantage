"""Transparent multi-instrument comparison & ranking (Part 14).

Every metric stays visible; an optional composite is min-max normalised
per metric across the compared set with stated direction (higher/lower
better). Instruments missing a metric are excluded from that metric (never
rewarded) and the contributing metric set is reported per instrument.
"""

# direction: +1 higher is better, -1 lower is better
METRIC_DIRECTIONS = {
    "cumulative_return": 1,
    "annualized_return": 1,
    "annualized_volatility": -1,
    "max_drawdown_abs": -1,
    "sharpe_ratio": 1,
    "sortino_ratio": 1,
    "beta": None,  # neutral descriptor, not ranked by default
    "alpha_annualized": 1,
    "relative_return": 1,
    "momentum_roc_20": 1,
}


def rank_instruments(
    metrics_by_label: dict[str, dict[str, float | None]],
    *,
    primary_metric: str,
    weights: dict[str, float] | None = None,
) -> dict:
    if primary_metric not in METRIC_DIRECTIONS:
        raise ValueError(f"unknown ranking metric: {primary_metric}")
    labels = list(metrics_by_label)
    # Per-metric min-max normalisation (direction-aware) for composite.
    normalised: dict[str, dict[str, float]] = {}
    for metric in METRIC_DIRECTIONS:
        direction = METRIC_DIRECTIONS[metric]
        if direction is None:
            continue
        values: dict[str, float] = {}
        for lab in labels:
            raw = metrics_by_label[lab].get(metric)
            if raw is not None:
                values[lab] = float(raw)
        if len(values) < 2:
            continue
        lo, hi = min(values.values()), max(values.values())
        normalised[metric] = {}
        for lab, v in values.items():
            frac = 0.5 if hi == lo else (v - lo) / (hi - lo)
            normalised[metric][lab] = frac * 100.0 if direction > 0 else (1 - frac) * 100.0
    weights = weights or {}
    rows = []
    for lab in labels:
        contributed = {m: normalised[m][lab] for m in normalised if lab in normalised[m]}
        if contributed and len(contributed) >= 2:
            total_w = sum(weights.get(m, 1.0) for m in contributed)
            composite = (
                sum(v * weights.get(m, 1.0) for m, v in contributed.items()) / total_w
                if total_w > 0
                else None
            )
        else:
            composite = None
        rows.append(
            {
                "label": lab,
                "metrics": metrics_by_label[lab],
                "primary_metric_value": metrics_by_label[lab].get(primary_metric),
                "composite_score": composite,
                "contributing_metrics": sorted(contributed),
            }
        )
    direction = METRIC_DIRECTIONS[primary_metric]
    present = [r for r in rows if r["primary_metric_value"] is not None]
    absent = [r for r in rows if r["primary_metric_value"] is None]

    def _primary(row: dict) -> float:
        value = row["primary_metric_value"]
        return float(value) if value is not None else 0.0

    if direction and direction > 0:
        present.sort(key=_primary, reverse=True)
    elif direction:
        present.sort(key=_primary)
    ranked = present + absent  # missing primary metric ranks last, flagged
    for i, row in enumerate(ranked, start=1):
        row["rank"] = i if row in present else None
        row["rank_note"] = (
            None if row in present else "missing primary metric — unranked, placed last"
        )
    return {
        "primary_metric": primary_metric,
        "direction_higher_better": True
        if direction and direction > 0
        else False
        if direction
        else None,
        "rows": ranked,
        "normalised_metrics": sorted(normalised),
        "note": "descriptive ranking only; not a recommendation or prediction",
    }
