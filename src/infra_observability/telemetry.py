"""Deterministic synthetic infrastructure telemetry.

One synthetic window of metric points and log records for a small
Kubernetes-hosted data platform: ETL worker pods, a pipeline
scheduler, and the jobs they run. Everything is generated locally
from a fixed seed; no real hosts, services or log lines are used.
"""
from __future__ import annotations

import random

PODS = ["etl-worker-a", "etl-worker-b", "etl-worker-c", "scheduler-0"]
BASE_TS = 1_767_225_600  # fixed synthetic epoch anchor, not a real event time
STEP = 300  # 5-minute points


def generate_points(seed: int = 42, steps: int = 12) -> list[dict]:
    rng = random.Random(seed)
    points: list[dict] = []
    # One pod is deliberately hot so the CPU/memory monitors fire.
    hot = {"etl-worker-b": (88.0, 95.0)}
    for i in range(steps):
        ts = BASE_TS + i * STEP
        for pod in PODS:
            cpu_base, mem_base = hot.get(pod, (38.0, 52.0))
            points.append({"metric": "pod_cpu_percent", "source": "kubernetes",
                           "host": pod, "ts": ts,
                           "value": round(cpu_base + rng.uniform(-6, 8), 2)})
            points.append({"metric": "pod_memory_percent", "source": "kubernetes",
                           "host": pod, "ts": ts,
                           "value": round(mem_base + rng.uniform(-4, 5), 2)})
        points.append({"metric": "pod_restarts_total", "source": "kubernetes",
                       "host": "etl-worker-b", "ts": ts,
                       "value": 1.0 if i in (4, 7, 9) else 0.0})
        points.append({"metric": "etl_job_duration_seconds", "source": "etl",
                       "host": "etl-cluster", "ts": ts,
                       "value": round(rng.uniform(700, 2600), 1)})
        points.append({"metric": "etl_job_failures_total", "source": "etl",
                       "host": "etl-cluster", "ts": ts,
                       "value": 1.0 if i in (3, 8) else 0.0})
        points.append({"metric": "dag_task_failures_total", "source": "scheduler",
                       "host": "scheduler-0", "ts": ts,
                       "value": 1.0 if i == 6 else 0.0})
        points.append({"metric": "etl_job_runs_total", "source": "etl",
                       "host": "etl-cluster", "ts": ts, "value": 4.0})
        points.append({"metric": "etl_job_success_total", "source": "etl",
                       "host": "etl-cluster", "ts": ts,
                       "value": 3.0 if i in (3, 8) else 4.0})
    # Two deliberately invalid rows, to exercise quarantine.
    points.append({"metric": "pod_cpu_percent", "source": "kubernetes",
                   "host": "etl-worker-a", "ts": BASE_TS, "value": 41.0})
    points.append({"metric": "pod_cpu_percent", "source": "mystery",
                   "host": "etl-worker-a", "ts": BASE_TS + STEP, "value": 10.0})
    return points


def generate_logs(seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    services = ["etl-worker", "scheduler", "ingestion-api"]
    logs: list[dict] = []
    for i in range(120):
        service = services[i % len(services)]
        roll = rng.random()
        if service == "ingestion-api" and roll < 0.22:
            level = "ERROR"
            message = "upstream request failed with timeout"
        elif roll < 0.08:
            level = "ERROR"
            message = "task attempt failed, will retry"
        elif roll < 0.25:
            level = "WARN"
            message = "slow query detected on curated layer"
        else:
            level = "INFO"
            message = "batch completed"
        logs.append({"service": service, "level": level,
                     "message": message, "ts": BASE_TS + i * 60})
    logs.append({"service": "", "level": "INFO", "message": "orphan", "ts": BASE_TS})
    logs.append({"service": "etl-worker", "level": "LOUD", "message": "bad level",
                 "ts": BASE_TS})
    return logs
