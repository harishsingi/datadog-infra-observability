"""Custom metrics derived from pipeline events, plus an SLO check.

Custom metrics are the handful of business-shaped series a platform
team submits on top of host metrics: job duration percentiles, run
success rate, and records processed. The SLO turns the success rate
into an error budget so an alert can say how much budget is left,
not just that something failed.
"""
from __future__ import annotations


def percentile(values: list[float], pct: float) -> float:
    if not values:
        raise ValueError("percentile of empty series")
    ordered = sorted(values)
    rank = (len(ordered) - 1) * (pct / 100.0)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    frac = rank - low
    return ordered[low] + (ordered[high] - ordered[low]) * frac


def custom_metrics(points: list[dict]) -> dict:
    durations = [float(p["value"]) for p in points
                 if p["metric"] == "etl_job_duration_seconds"]
    runs = sum(float(p["value"]) for p in points if p["metric"] == "etl_job_runs_total")
    successes = sum(float(p["value"]) for p in points
                    if p["metric"] == "etl_job_success_total")
    out: dict = {"etl_job_runs": runs, "etl_job_successes": successes}
    if durations:
        out["etl_duration_p50_seconds"] = round(percentile(durations, 50), 2)
        out["etl_duration_p95_seconds"] = round(percentile(durations, 95), 2)
        out["etl_duration_max_seconds"] = round(max(durations), 2)
    out["etl_success_rate_percent"] = (
        round(100.0 * successes / runs, 2) if runs else None)
    return out


def slo_report(custom: dict, target_percent: float, name: str) -> dict:
    rate = custom.get("etl_success_rate_percent")
    if rate is None:
        return {"name": name, "target_percent": target_percent,
                "observed_percent": None, "state": "NO_DATA",
                "error_budget_remaining_percent": None}
    budget_total = 100.0 - target_percent
    budget_used = max(0.0, 100.0 - rate)
    remaining = round(100.0 * (budget_total - budget_used) / budget_total, 2) \
        if budget_total > 0 else 0.0
    return {"name": name, "target_percent": target_percent,
            "observed_percent": rate,
            "state": "OK" if rate >= target_percent else "BREACHED",
            "error_budget_remaining_percent": remaining}
