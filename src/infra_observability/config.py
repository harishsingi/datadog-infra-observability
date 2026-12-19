"""Load and validate the monitor configuration."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

AGGREGATIONS = {"avg", "max", "min", "sum", "last"}
SEVERITIES = {"low", "medium", "high", "critical"}


@dataclass
class Monitor:
    name: str
    metric: str
    aggregation: str
    warn_above: float
    alert_above: float
    severity: str = "medium"
    notify: list = field(default_factory=list)
    scope: str = "all"  # "all" or "per_host" (worst host wins)


@dataclass
class Config:
    monitors: list
    quarantine_rate_gate: float = 0.25
    slo_target_percent: float = 99.0
    slo_name: str = "pipeline_success_slo"
    log_warn_percent: float = 5.0
    log_alert_percent: float = 15.0
    dashboard_title: str = "Data Platform Infrastructure"
    dashboard_widgets: list = field(default_factory=list)


def load_config(path: str | Path) -> Config:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    monitors = []
    for m in raw.get("monitors", []):
        agg = m["aggregation"]
        if agg not in AGGREGATIONS:
            raise ValueError(f"monitor {m.get('name')}: unknown aggregation {agg!r}")
        sev = m.get("severity", "medium")
        if sev not in SEVERITIES:
            raise ValueError(f"monitor {m.get('name')}: unknown severity {sev!r}")
        if float(m["alert_above"]) < float(m["warn_above"]):
            raise ValueError(f"monitor {m.get('name')}: alert threshold below warn threshold")
        scope = m.get("scope", "all")
        if scope not in ("all", "per_host"):
            raise ValueError(f"monitor {m.get('name')}: unknown scope {scope!r}")
        monitors.append(Monitor(
            name=m["name"], metric=m["metric"], aggregation=agg,
            warn_above=float(m["warn_above"]), alert_above=float(m["alert_above"]),
            severity=sev, notify=list(m.get("notify", [])), scope=scope,
        ))
    if not monitors:
        raise ValueError("config defines no monitors")
    slo = raw.get("slo", {})
    logs = raw.get("log_error_rate", {})
    dash = raw.get("dashboard", {})
    return Config(
        monitors=monitors,
        quarantine_rate_gate=float(raw.get("quarantine_rate_gate", 0.25)),
        slo_target_percent=float(slo.get("target_percent", 99.0)),
        slo_name=slo.get("name", "pipeline_success_slo"),
        log_warn_percent=float(logs.get("warn_above_percent", 5.0)),
        log_alert_percent=float(logs.get("alert_above_percent", 15.0)),
        dashboard_title=dash.get("title", "Data Platform Infrastructure"),
        dashboard_widgets=list(dash.get("widgets", [])),
    )
