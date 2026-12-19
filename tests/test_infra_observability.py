import json
from pathlib import Path

import pytest

from infra_observability.config import load_config
from infra_observability.dashboard import render_dashboard
from infra_observability.logs import aggregate_logs
from infra_observability.metrics import custom_metrics, percentile, slo_report
from infra_observability.monitors import aggregate, evaluate_monitor
from infra_observability.pipeline import build_report
from infra_observability.telemetry import generate_logs, generate_points
from infra_observability.validation import validate_logs, validate_points

ROOT = Path(__file__).resolve().parents[1]
CONFIG = load_config(ROOT / "config" / "monitors.json")


def test_config_loads_six_monitors():
    assert len(CONFIG.monitors) == 6
    assert CONFIG.slo_target_percent == 99.0


def test_config_rejects_alert_below_warn(tmp_path):
    bad = {"monitors": [{"name": "x", "metric": "m", "aggregation": "avg",
                          "warn_above": 10, "alert_above": 5}]}
    p = tmp_path / "bad.json"
    p.write_text(json.dumps(bad))
    with pytest.raises(ValueError):
        load_config(p)


def test_validation_quarantines_bad_points():
    valid, bad = validate_points(generate_points())
    assert len(bad) == 2
    reasons = sorted(r for row in bad for r in row["reasons"])
    assert "duplicate_point" in reasons
    assert "unknown_source" in reasons
    assert len(valid) == len(generate_points()) - 2


def test_validation_quarantines_bad_logs():
    valid, bad = validate_logs(generate_logs())
    assert len(bad) == 2
    assert len(valid) == 120


def test_aggregate_modes():
    pts = [{"metric": "m", "value": v, "ts": i}
           for i, v in enumerate([1.0, 2.0, 9.0])]
    assert aggregate(pts, "m", "avg") == 4.0
    assert aggregate(pts, "m", "max") == 9.0
    assert aggregate(pts, "m", "sum") == 12.0
    assert aggregate(pts, "m", "last") == 9.0
    assert aggregate(pts, "absent", "avg") is None


def test_hot_pod_trips_cpu_and_memory_monitors():
    valid, _ = validate_points(generate_points())
    by_name = {m.name: m for m in CONFIG.monitors}
    cpu = evaluate_monitor(by_name["pod_cpu_high"], valid)
    mem = evaluate_monitor(by_name["pod_memory_high"], valid)
    assert cpu["state"] in ("WARN", "ALERT")
    assert mem["state"] == "ALERT"
    assert cpu["notify"] == ["platform-oncall"]


def test_restart_monitor_warns():
    valid, _ = validate_points(generate_points())
    mon = {m.name: m for m in CONFIG.monitors}["pod_restarts"]
    result = evaluate_monitor(mon, valid)
    assert result["value"] == 3.0
    assert result["state"] == "WARN"


def test_percentile_and_custom_metrics():
    assert percentile([1.0, 2.0, 3.0, 4.0], 50) == 2.5
    valid, _ = validate_points(generate_points())
    custom = custom_metrics(valid)
    assert custom["etl_job_runs"] == 48.0
    assert custom["etl_job_successes"] == 46.0
    assert custom["etl_success_rate_percent"] == 95.83
    assert custom["etl_duration_p95_seconds"] >= custom["etl_duration_p50_seconds"]


def test_slo_breached_with_budget_math():
    slo = slo_report({"etl_success_rate_percent": 95.83}, 99.0, "s")
    assert slo["state"] == "BREACHED"
    assert slo["error_budget_remaining_percent"] < 0  # budget fully spent and overdrawn
    ok = slo_report({"etl_success_rate_percent": 99.5}, 99.0, "s")
    assert ok["state"] == "OK"
    assert ok["error_budget_remaining_percent"] == 50.0


def test_log_aggregation_flags_ingestion_api():
    valid, _ = validate_logs(generate_logs())
    report = aggregate_logs(valid, CONFIG.log_warn_percent, CONFIG.log_alert_percent)
    assert report["total_logs"] == 120
    assert report["services"]["ingestion-api"]["state"] in ("WARN", "ALERT")
    assert report["services"]["etl-worker"]["top_messages"]


def test_dashboard_render_is_deterministic():
    aggs = {m.metric: m.aggregation for m in CONFIG.monitors}
    dash = render_dashboard(CONFIG.dashboard_title, CONFIG.dashboard_widgets, aggs)
    assert dash["widget_count"] == 6
    assert dash["widgets"][0]["query"].startswith("avg:{pod_cpu_percent}")
    assert render_dashboard(CONFIG.dashboard_title, CONFIG.dashboard_widgets, aggs) == dash


def test_full_report_shape_and_gate():
    report = build_report(CONFIG, generate_points(), generate_logs())
    assert report["gate_failed"] is False
    assert report["quarantine_rate"] < CONFIG.quarantine_rate_gate
    assert report["alert_count"] >= 2
    assert report["slo"]["state"] == "BREACHED"
    assert report["status"] == "fail"  # SLO breach fails the run by design
    assert report["dashboard"]["widget_count"] == 6
