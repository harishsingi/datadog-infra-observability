"""Aggregate metric series and evaluate threshold monitors."""
from __future__ import annotations

from .config import Monitor


def aggregate(points: list[dict], metric: str, aggregation: str) -> float | None:
    values = [float(p["value"]) for p in points if p["metric"] == metric]
    if not values:
        return None
    if aggregation == "avg":
        return sum(values) / len(values)
    if aggregation == "max":
        return max(values)
    if aggregation == "min":
        return min(values)
    if aggregation == "sum":
        return sum(values)
    if aggregation == "last":
        ordered = sorted((p for p in points if p["metric"] == metric),
                         key=lambda p: p["ts"])
        return float(ordered[-1]["value"])
    raise ValueError(f"unknown aggregation {aggregation!r}")


def evaluate_monitor(monitor: Monitor, points: list[dict]) -> dict:
    worst_host = None
    if monitor.scope == "per_host":
        # Pod monitors are defined "by host" in production: evaluate the
        # aggregation per host and let the worst host decide the state,
        # otherwise one hot pod is diluted by every healthy pod.
        hosts = sorted({p["host"] for p in points if p["metric"] == monitor.metric})
        per_host = {h: aggregate([p for p in points if p["host"] == h],
                                 monitor.metric, monitor.aggregation)
                    for h in hosts}
        per_host = {h: v for h, v in per_host.items() if v is not None}
        if per_host:
            worst_host = max(per_host, key=lambda h: per_host[h])
            value = per_host[worst_host]
        else:
            value = None
    else:
        value = aggregate(points, monitor.metric, monitor.aggregation)
    if value is None:
        state = "NO_DATA"
    elif value > monitor.alert_above:
        state = "ALERT"
    elif value > monitor.warn_above:
        state = "WARN"
    else:
        state = "OK"
    return {"monitor": monitor.name, "metric": monitor.metric,
            "aggregation": monitor.aggregation, "scope": monitor.scope,
            "worst_host": worst_host, "value": value,
            "warn_above": monitor.warn_above, "alert_above": monitor.alert_above,
            "state": state, "severity": monitor.severity,
            "notify": list(monitor.notify) if state in ("WARN", "ALERT") else []}


def evaluate_all(monitors: list[Monitor], points: list[dict]) -> list[dict]:
    return [evaluate_monitor(m, points) for m in monitors]
