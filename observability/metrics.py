"""
Prometheus Metrics Registry (L5, A6).
Exposes latency, per-step counts, token usage, and costs.
"""
from prometheus_client import Counter, Histogram

REQUEST_COUNT = Counter(
    "compliance_requests_total",
    "Total building proposal submissions",
    ["status"]
)
RUN_LATENCY = Histogram(
    "compliance_run_duration_seconds",
    "End-to-end processing latency from queue to completion",
    buckets=[0.5, 1.0, 2.0, 3.0, 5.0, 10.0, 30.0]
)
TOKEN_USAGE = Counter(
    "llm_token_usage_total",
    "Estimated tokens consumed across agent runs",
    ["type"]
)
ESTIMATED_COST = Counter(
    "llm_estimated_cost_usd_total",
    "Estimated financial cost of LLM runs in USD"
)
