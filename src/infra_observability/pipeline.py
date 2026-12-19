"""End-to-end observability report pipeline."""
from __future__ import annotations

import logging

from .config import Config
from .dashboard import render_dashboard
from .logs import aggregate_logs
from .metrics import custom_metrics, slo_report
from .monitors import evaluate_all
from .validation import validate_logs, validate_points

log = logging.getLogger(__name__)


def build_report(config: Config, points: list[dict], logs: list[dict]) -> dict:
    valid_points, quarantined_points = validate_points(points)
    valid_logs, quarantined_logs = validate_logs(logs)
    total_in = len(points) + len(logs)
    total_bad = len(quarantined_points) + len(quarantined_logs)
    quarantine_rate = round(total_bad / total_in, 4) if total_in else 0.0

    monitor_results = evaluate_all(config.monitors, valid_points)
    custom = custom_metrics(valid_points)
    slo = slo_report(custom, config.slo_target_percent, config.slo_name)
    log_report = aggregate_logs(valid_logs, config.log_warn_percent,
                                config.log_alert_percent)
    metric_aggs = {m.metric: m.aggregation for m in config.monitors}
    dashboard = render_dashboard(config.dashboard_title, config.dashboard_widgets,
                                 metric_aggs)

    alerts = [r for r in monitor_results if r["state"] in ("WARN", "ALERT")]
    gate_failed = quarantine_rate > config.quarantine_rate_gate
    log_alert = any(s["state"] == "ALERT" for s in log_report["services"].values())
    status = "fail" if (gate_failed or slo["state"] == "BREACHED") else \
        "alert" if (alerts or log_alert) else "ok"

    return {
        "status": status,
        "points_in": len(points), "points_valid": len(valid_points),
        "points_quarantined": len(quarantined_points),
        "logs_in": len(logs), "logs_valid": len(valid_logs),
        "logs_quarantined": len(quarantined_logs),
        "quarantine_rate": quarantine_rate,
        "quarantine_gate": config.quarantine_rate_gate,
        "gate_failed": gate_failed,
        "quarantined_points": quarantined_points,
        "quarantined_logs": quarantined_logs,
        "monitors": monitor_results,
        "alert_count": len(alerts),
        "custom_metrics": custom,
        "slo": slo,
        "logs": log_report,
        "dashboard": dashboard,
    }
