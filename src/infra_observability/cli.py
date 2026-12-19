"""CLI: build the observability report from synthetic or supplied telemetry."""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from .config import load_config
from .pipeline import build_report
from .telemetry import generate_logs, generate_points

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "config" / "monitors.json"


def _load_json(path: str) -> list:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="infra_observability")
    sub = parser.add_subparsers(dest="command", required=True)
    report = sub.add_parser("report", help="build the observability report")
    report.add_argument("--config", default=str(DEFAULT_CONFIG))
    report.add_argument("--points", help="JSON file of metric points (default: synthetic)")
    report.add_argument("--logs", help="JSON file of log records (default: synthetic)")
    report.add_argument("--out", help="write the report JSON to this path")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    config = load_config(args.config)
    points = _load_json(args.points) if args.points else generate_points()
    logs = _load_json(args.logs) if args.logs else generate_logs()
    result = build_report(config, points, logs)
    text = json.dumps(result, indent=2, sort_keys=True)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
