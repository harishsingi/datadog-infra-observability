# Design notes

## Why infra observability, separately from data observability

Data-level checks (freshness, volume, schema drift on tables) answer
"is the data right". Infrastructure observability answers "is the
platform healthy enough to produce that data at all": are the pods
that run the ETL close to their memory ceiling, is a worker crash
looping, are scheduler task failures stacking up before anyone
notices a missing table. The two layers alert different people and
fire on different evidence, so they live in different toolkits.

## Shape of the setup

- **Host and container metrics** are the base layer: CPU, memory and
  restart counts per pod, aggregated the way the monitor that watches
  them aggregates them (avg for CPU, max for memory, sum for
  restarts), because a monitor is only honest if it is evaluated on
  the same aggregation it will use in production.
- **Monitors carry two thresholds.** Warn pages nobody; it opens a
  ticket-shaped notification so a trend gets looked at in working
  hours. Alert pages the owning on-call, and the monitor names which
  on-call that is (platform for pods, data for jobs and DAGs).
- **Custom metrics** are submitted from the jobs themselves: run
  counts, successes, durations. Percentiles, not averages, are what
  get dashboarded, because one slow job in twenty is exactly the case
  an average hides.
- **The SLO converts failures into a budget.** A 99% success target
  over 48 runs allows roughly half a failed run; when the observed
  rate breaches, the report says how much budget remains instead of
  just turning red, which is what decides whether the response is
  "fix now" or "watch it".
- **Logs are aggregated, not eyeballed.** Per-service error rate with
  the same warn/alert shape as the metric monitors, plus the top
  messages, so the first question in an incident ("which service, and
  what is it saying") is answered by the report.
- **Dashboards are code.** The dashboard is rendered from config into
  a deterministic JSON spec that can be diffed in review; queries are
  built from the monitor aggregations so a widget never disagrees
  with the monitor under it.

## Local runner

Everything runs on the Python standard library against deterministic
synthetic telemetry, with validation and quarantine in front of the
evaluation: a point from an unknown source or a log with an unknown
level is quarantined with a reason and never reaches a monitor, and a
quarantine-rate gate can fail the run, because silent bad telemetry
is how monitors end up green over a broken platform.
