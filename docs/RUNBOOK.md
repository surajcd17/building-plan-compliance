# Operational Runbook: Building Plan Compliance Service

## Failure Mode 1: Celery Worker Pool Exhaustion / High Queue Backlog

- **Symptom:** API Gateway returns 202 Accepted, but runs remain in `PENDING` state for > 30s. Redis queue length grows continuously.
- **Confirmation:** Run `docker exec -it compliance_redis redis-cli llen celery`. If length > 20, workers are overwhelmed.
- **Recovery:** Scale up worker containers dynamically:
```bash
docker compose up -d --scale agent-worker=3
```

## Failure Mode 2: Redis Broker Unreachable

- **Symptom:** API Gateway returns HTTP 500 on POST /api/v1/proposals.
- **Confirmation:** Check gateway logs: `docker logs compliance_api_gateway | grep redis.exceptions.ConnectionError`.
- **Recovery:** Restart Redis container and verify healthcheck:
```bash
docker compose restart redis
docker compose ps
```
