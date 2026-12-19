# Datadog Infrastructure Observability for Data Pipelines

Metric monitors, log aggregation, custom metrics, an SLO with an
error budget, and a dashboard-as-code spec for a Kubernetes-hosted
data platform: ETL worker pods, pipeline jobs and a DAG scheduler,
as a dependency-light local runner with a validation and quarantine
gate.

Built from hands-on production monitoring work: dashboards, infra
monitoring, custom metrics, log aggregation and alerting for
Kubernetes pods, ETL workloads and Airflow DAGs. Data-level checks
(freshness, volume, schema drift on tables) live in a companion
project; this one answers the platform question underneath them:
is the infrastructure healthy enough to produce the data at all.

## Pipeline at a glance

```
synthetic telemetry (pod / job / DAG metrics + service logs)
  -> validation -> quarantine (with reasons) + quarantine-rate gate
  -> monitors: per-metric aggregation -> OK / WARN / ALERT + owning on-call
  -> custom metrics: duration p50/p95, run success rate
  -> SLO: success target -> error budget remaining, breach fails the run
  -> logs: per-service error rate + top messages
  -> dashboard: deterministic JSON spec rendered from config
```

## What it does

- **Monitors evaluated the way they will run** - each monitor from
  config aggregates its metric the way the real monitor would (avg
  CPU, max memory, summed restarts and failures) and is judged
  against warn and alert thresholds, with the owning on-call named
  on anything that fires: platform for pods, data for jobs and DAGs.
- **A deliberately hot pod** - the synthetic window runs one worker
  hot on CPU and memory with repeated restarts, so the pod monitors
  fire exactly the way they would in production.
- **Custom metrics from the jobs themselves** - run and success
  counts plus duration percentiles (p50/p95/max), because one slow
  job in twenty is the case an average hides.
- **An SLO with a budget, not just a colour** - a 99% pipeline
  success target becomes an error budget; a breach reports how much
  budget is left and fails the run, which is what decides between
  "fix now" and "watch it".
- **Log aggregation** - per-service volume, error rate with the same
  warn/alert shape as the metric monitors, and top messages, so the
  first incident question (which service, saying what) is answered
  by the report.
- **Dashboard as code** - the dashboard is rendered from config into
  a deterministic JSON spec (title, widgets, queries, layout) that
  can be diffed in review; widget queries reuse the monitor
  aggregations so a widget never disagrees with its monitor.
- **Validation and quarantine** - points from unknown sources,
  duplicate points, and logs with unknown levels are quarantined
  with reasons and never reach a monitor; a quarantine-rate gate
  can fail the run.

## Quick start

```bash
pip install -e .
python -m infra_observability report
python -m infra_observability report --points examples/telemetry.json --logs examples/logs.json
pytest -q
```

The report command exits non-zero when the run status is `fail`
(an SLO breach or a tripped quarantine gate), so it can sit in a
CI step as-is. The synthetic window breaches the 99% SLO on
purpose (46 of 48 runs succeed), so a first run shows that path.

## Layout

```
config/monitors.json             monitors, thresholds, SLO, log rates, dashboard widgets
examples/                        two small hand-written telemetry/log files
src/infra_observability/
  config.py                      config loading + threshold sanity checks
  validation.py                  point/log validation + quarantine reasons
  telemetry.py                   deterministic synthetic metrics + logs
  monitors.py                    aggregation + warn/alert evaluation
  metrics.py                     custom metrics, percentiles, SLO budget
  logs.py                        per-service log aggregation
  dashboard.py                   deterministic dashboard spec rendering
  pipeline.py                    end-to-end report assembly + gates
  cli.py                         report command
docs/design.md                   why infra and data observability are separate layers
tests/                           pytest suite
```

## Notes

- Synthetic data only, generated locally from a fixed seed. No real
  hosts, services, log lines or credentials appear anywhere.
- Standard library only at runtime; the monitoring-platform API is
  represented by the dashboard spec and monitor definitions, which
  are the parts worth reviewing as code.
- Original work, written for this portfolio.
