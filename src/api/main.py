"""
FastAPI Ingestion Gateway (F1, F2, A4, D1, D5, D7).
Validates requests, handles quarantine, enqueues async tasks, and
exposes health/metrics.
"""
import json
import uuid
from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import ValidationError
import redis
from src.api.schemas import (
    BuildingProposalRequest,
    JobSubmissionResponse,
    ComplianceReport,
)
from src.api.quarantine import quarantine_bad_request
from src.api.guardrails import validate_input_text_safety
from src.worker.celery_worker import process_compliance_run, celery_app
from observability.metrics import REQUEST_COUNT, RUN_LATENCY, TOKEN_USAGE, ESTIMATED_COST
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

app = FastAPI(
    title="Building Plan Compliance Pre-Check Service",
    description="Asynchronous multi-agent compliance service for municipal bye-laws (F1)",
    version="1.0.0",
)

redis_client = redis.Redis(host="redis", port=6379, db=2, decode_responses=True)


@app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint for Docker Compose healthcheck (D3)."""
    return {"status": "healthy", "service": "api-gateway"}


@app.get("/metrics", tags=["Observability"])
def metrics():
    """Prometheus metrics scrape target (D5)."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/api/v1/proposals", status_code=status.HTTP_202_ACCEPTED, response_model=JobSubmissionResponse)
async def submit_proposal(request: Request):
    """
    Ingestion boundary (F1, F2, D1).
    Validates strictly before enqueuing. Quarantines rejects immediately.
    """
    correlation_id = str(uuid.uuid4())
    try:
        raw_body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    try:
        proposal = BuildingProposalRequest(**raw_body)
    except ValidationError as e:
        quarantine_id = quarantine_bad_request(raw_body, e.errors())
        REQUEST_COUNT.labels(status="rejected_quarantined").inc()
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "Cross-field or schema validation failed. Request quarantined.",
                "quarantine_id": quarantine_id,
                "field_errors": e.errors()
            }
        )

    is_safe, reason = validate_input_text_safety(proposal.free_text_notes)
    if not is_safe:
        quarantine_id = quarantine_bad_request(raw_body, [{"loc": ["free_text_notes"], "msg": reason}])
        REQUEST_COUNT.labels(status="rejected_injection").inc()
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error": f"Security Guardrail Triggered: {reason}", "quarantine_id": quarantine_id}
        )

    task = process_compliance_run.apply_async(
        args=[proposal.model_dump(mode="json"), correlation_id]
    )
    REQUEST_COUNT.labels(status="queued").inc()
    return JobSubmissionResponse(
        run_id=task.id,
        status="QUEUED",
        poll_endpoint=f"/api/v1/runs/{task.id}"
    )


@app.get("/api/v1/runs/{run_id}", tags=["Runs"])
def get_run_status(run_id: str):
    """Poll endpoint to check execution status and fetch findings (A4)."""
    task_result = celery_app.AsyncResult(run_id)
    if task_result.state == "PENDING":
        return {"run_id": run_id, "status": "PENDING"}
    elif task_result.state == "STARTED":
        return {"run_id": run_id, "status": "IN_PROGRESS"}
    elif task_result.state == "SUCCESS":
        result = task_result.result
        RUN_LATENCY.observe(result.get("latency_ms", 1500) / 1000.0)
        TOKEN_USAGE.labels(type="total").inc(result.get("total_tokens", 0))
        ESTIMATED_COST.inc(result.get("estimated_cost_usd", 0.0))
        return {"run_id": run_id, "status": "COMPLETED", "result": result}
    elif task_result.state == "FAILURE":
        return {"run_id": run_id, "status": "FAILED", "error": str(task_result.info)}
    return {"run_id": run_id, "status": task_result.state}


@app.post("/api/v1/runs/{run_id}/feedback", tags=["Feedback"])
def submit_feedback(run_id: str, payload: dict):
    """User feedback collection endpoint (L6)."""
    feedback_entry = {
        "run_id": run_id,
        "satisfactory": payload.get("satisfactory", True),
        "reason": payload.get("reason", "")
    }
    redis_client.rpush("agent_feedback_log", json.dumps(feedback_entry))
    return {"status": "feedback_recorded", "run_id": run_id}
