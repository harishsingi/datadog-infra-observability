"""Log aggregation: per-service volume, error rate and top messages."""
from __future__ import annotations

ERROR_LEVELS = {"ERROR", "CRITICAL"}


def aggregate_logs(logs: list[dict], warn_percent: float, alert_percent: float) -> dict:
    by_service: dict[str, dict] = {}
    for row in logs:
        bucket = by_service.setdefault(row["service"], {
            "total": 0, "errors": 0, "by_level": {}, "messages": {}})
        bucket["total"] += 1
        bucket["by_level"][row["level"]] = bucket["by_level"].get(row["level"], 0) + 1
        if row["level"] in ERROR_LEVELS:
            bucket["errors"] += 1
        bucket["messages"][row["message"]] = bucket["messages"].get(row["message"], 0) + 1
    services = {}
    for service, b in sorted(by_service.items()):
        rate = round(100.0 * b["errors"] / b["total"], 2) if b["total"] else 0.0
        state = "ALERT" if rate > alert_percent else "WARN" if rate > warn_percent else "OK"
        top = sorted(b["messages"].items(), key=lambda kv: (-kv[1], kv[0]))[:3]
        services[service] = {"total": b["total"], "errors": b["errors"],
                             "error_rate_percent": rate, "state": state,
                             "by_level": dict(sorted(b["by_level"].items())),
                             "top_messages": [{"message": m, "count": c} for m, c in top]}
    return {"services": services,
            "total_logs": sum(b["total"] for b in by_service.values()),
            "total_errors": sum(b["errors"] for b in by_service.values())}
