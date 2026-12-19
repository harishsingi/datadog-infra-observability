"""Validate metric points and log records; quarantine bad rows with reasons."""
from __future__ import annotations

KNOWN_SOURCES = {"kubernetes", "etl", "scheduler"}
LOG_LEVELS = {"DEBUG", "INFO", "WARN", "ERROR", "CRITICAL"}


def validate_points(points: list[dict]) -> tuple[list[dict], list[dict]]:
    valid, quarantined, seen = [], [], set()
    for p in points:
        reasons = []
        key = (p.get("metric"), p.get("host"), p.get("ts"))
        if not p.get("metric"):
            reasons.append("missing_metric")
        if p.get("source") not in KNOWN_SOURCES:
            reasons.append("unknown_source")
        if not p.get("host"):
            reasons.append("missing_host")
        if p.get("ts") is None:
            reasons.append("missing_ts")
        value = p.get("value")
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            reasons.append("non_numeric_value")
        elif value < 0:
            reasons.append("negative_value")
        if key in seen and p.get("metric"):
            reasons.append("duplicate_point")
        seen.add(key)
        if reasons:
            quarantined.append({"point": p, "reasons": reasons})
        else:
            valid.append(p)
    return valid, quarantined


def validate_logs(logs: list[dict]) -> tuple[list[dict], list[dict]]:
    valid, quarantined = [], []
    for row in logs:
        reasons = []
        if not row.get("service"):
            reasons.append("missing_service")
        if row.get("level") not in LOG_LEVELS:
            reasons.append("unknown_level")
        if not row.get("message"):
            reasons.append("missing_message")
        if row.get("ts") is None:
            reasons.append("missing_ts")
        if reasons:
            quarantined.append({"log": row, "reasons": reasons})
        else:
            valid.append(row)
    return valid, quarantined
