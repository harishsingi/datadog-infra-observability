"""Render a deterministic dashboard specification as JSON.

The spec follows the shape a monitoring platform's dashboard export
uses (title, layout, widgets with a query per widget), so it can be
diffed in review and recreated through an API. Widget order and
queries come from config; nothing here calls a live API.
"""
from __future__ import annotations

QUERY_TEMPLATES = {
    "avg": "avg:{{{metric}}} by {{host}}",
    "max": "max:{{{metric}}} by {{host}}",
    "sum": "sum:{{{metric}}}",
}


def render_dashboard(title: str, widgets: list[dict],
                     monitor_metrics: dict[str, str]) -> dict:
    rendered = []
    for i, w in enumerate(widgets):
        agg = monitor_metrics.get(w["metric"], "avg")
        template = QUERY_TEMPLATES.get(agg, QUERY_TEMPLATES["avg"])
        rendered.append({
            "id": i + 1,
            "title": w["title"],
            "viz": w["viz"],
            "query": template.format(metric=w["metric"]),
            "layout": {"x": (i % 2) * 6, "y": (i // 2) * 3, "width": 6, "height": 3},
        })
    return {"title": title, "layout_type": "ordered", "widgets": rendered,
            "widget_count": len(rendered)}
