"""Infrastructure observability toolkit for data platforms.

Stdlib-only local runner that mirrors how a production monitoring
setup for Kubernetes-hosted data pipelines is usually organised:
metric monitors with warn/alert thresholds, log aggregation, custom
metrics derived from pipeline events, an availability SLO with an
error budget, and a deterministic dashboard specification.
"""

__version__ = "0.1.0"
